#!/usr/bin/env python3
"""Recover the locked E038 publisher objects without altering the failed attempt."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import http.client
import json
import os
from pathlib import Path
import shutil
import sys
import threading
import time
import urllib.error
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parent))
from e021_control_json import publish
from e038_metabuli_reference import EXP, GIB, MAX_DATABASE, RESERVE, binding, time_left

RANGE = 128 * 1024 ** 2
CHUNK = 2 * 1024 ** 2
OVERLAP = 64 * 1024
PROBE_RANGES = 4
LARGE = ('diffIdx.gz', 'info.gz')
SEALED = ('acc2taxid.map', 'database_report.tsv', 'db.parameters')
TRANSIENT = {408, 425, 429, 500, 502, 503, 504}


class ShortBody(OSError):
    """The request had valid headers but did not return the entire range."""


def check_budget(path, deadline, reserve, extra=0, cancel=None):
    """Refuse expired work, interrupted siblings or writes through the reserve."""
    time_left(deadline)
    if cancel is not None and cancel.is_set():
        raise RuntimeError('Sibling E038 transfer closed with a failure')
    if shutil.disk_usage(path).free < reserve + extra:
        raise ValueError('E038 transfer would cross its device reserve')


def fetch_range(spec, start, end, stream, deadline, reserve, path, cancel=None):
    """Write only an exact response for the requested closed byte interval."""
    size = end - start + 1
    if not 0 <= start <= end < spec['bytes']:
        raise ValueError('Requested range outside locked object')
    check_budget(path, deadline, reserve, size, cancel)
    request = urllib.request.Request(spec['url'], headers={
        'Range': f'bytes={start}-{end}', 'Accept-Encoding': 'identity'})
    expected = f'bytes {start}-{end}/{spec["bytes"]}'
    sha = hashlib.sha256()
    count = 0
    with urllib.request.urlopen(request, timeout=min(45, time_left(deadline))) as response:
        if response.status != 206:
            raise ValueError(f'HTTP status {response.status} for Range {expected}. Expected 206')
        actual_range = response.headers.get('Content-Range')
        if actual_range != expected:
            raise ValueError(f'Content-Range {actual_range!r} differs from {expected!r}')
        if response.headers.get('Content-Encoding', 'identity') != 'identity':
            raise ValueError('Range body is not identity encoded')
        if response.headers.get('Content-Length') != str(size):
            raise ValueError(f'Range Content-Length {response.headers.get("Content-Length")!r} differs from {size}')
        while count < size:
            check_budget(path, deadline, reserve, min(CHUNK, size - count), cancel)
            data = response.read(min(CHUNK, size - count))
            if not data:
                raise ShortBody(f'Range {expected} ended after {count} of {size} bytes')
            stream.write(data)
            sha.update(data)
            count += len(data)
        if response.read(1):
            raise ValueError(f'Range {expected} exceeds {size} bytes')
    return dict(start=start, end=end, total=spec['bytes'], bytes=count, sha256=sha.hexdigest())


def digest(path, deadline, offset=0, length=None):
    """Hash an entire regular file or exact subsection with the phase deadline."""
    if path.is_symlink() or not path.is_file():
        raise ValueError(f'Expected regular E038 file: {path}')
    sha, md5 = hashlib.sha256(), hashlib.md5()
    with path.open('rb') as stream:
        size = os.fstat(stream.fileno()).st_size
        count = size - offset if length is None else length
        if not 0 <= offset <= offset + count <= size:
            raise ValueError('Invalid subsection of retained file')
        stream.seek(offset)
        left = count
        while left:
            time_left(deadline)
            data = stream.read(min(left, CHUNK))
            if not data:
                raise ValueError('Retained file shortened while hashing')
            sha.update(data)
            md5.update(data)
            left -= len(data)
        if os.fstat(stream.fileno()).st_size != size:
            raise ValueError('Retained file size changed while hashing')
    return dict(bytes=count, sha256=sha.hexdigest(), md5=md5.hexdigest())


def copy_exact(source, destination, count, deadline, reserve, hashes=(), offset=0):
    """Copy a bounded prefix or chunk and sync the destination before journaling."""
    left = count
    with source.open('rb') as stream:
        stream.seek(offset)
        while left:
            check_budget(source, deadline, reserve, min(CHUNK, left))
            data = stream.read(min(CHUNK, left))
            if not data:
                raise ValueError('Retained chunk shortened during copy')
            destination.write(data)
            for h in hashes:
                h.update(data)
            left -= len(data)
    destination.flush()
    os.fsync(destination.fileno())


def begin(spec, path, journal, deadline, reserve, prefix=None):
    """Bind a new attempt to the exact stopped prefix without changing its bytes."""
    import io

    journal.mkdir()
    first = dict(publisher=spec, prefix=None, bytes=0, sha256=hashlib.sha256(b'').hexdigest())
    if prefix is not None:
        proof = digest(prefix, deadline)
        size = proof['bytes']
        if not 0 < size < spec['bytes']:
            raise ValueError('Stopped prefix has invalid length for this object')
        ranges = []
        # The second check also fetches the first unreceived bytes past the exact boundary.
        for start, end in [(0, min(size, OVERLAP) - 1),
                           (max(0, size - OVERLAP), min(spec['bytes'], size + OVERLAP) - 1)]:
            with io.BytesIO() as buffer:
                proof_range = fetch_range(spec, start, end, buffer, deadline, reserve, path.parent)
                kept = min(size, end + 1) - start
                check = digest(prefix, deadline, start, kept)
                if hashlib.sha256(buffer.getvalue()[:kept]).hexdigest() != check['sha256']:
                    raise ValueError('Stopped prefix differs from publisher overlap')
                ranges.append(dict(response=proof_range, retained_overlap=check))
        with path.open('xb') as target:
            sha, md5 = hashlib.sha256(), hashlib.md5()
            copy_exact(prefix, target, size, deadline, reserve, (sha, md5))
        if sha.hexdigest() != proof['sha256'] or md5.hexdigest() != proof['md5'] or prefix.stat().st_size != size:
            raise ValueError('Stopped prefix changed while copying')
        first.update(prefix=dict(path=str(prefix), identity=proof, sampled_ranges=ranges,
                                 original_preserved=True),
                     bytes=size, sha256=proof['sha256'])
    else:
        path.touch(exist_ok=False)
    publish(first, journal / 'prefix.json')


def commit_ready(spec, path, journal, count, deadline, reserve):
    """Prove and complete a staged range even if its previous append was interrupted."""
    ready = journal / f'ready-{count:012d}.json'
    if not ready.exists():
        return count
    state = json.loads(ready.read_text())
    proof, filename = state['range'], state['scratch']
    length = proof['bytes']
    if (Path(filename).name != filename or not filename.startswith(f'attempt-{count:012d}-')
            or proof['start'] != count or proof['total'] != spec['bytes']
            or proof['end'] != count + length - 1
            or not 0 < length <= RANGE or count + length > spec['bytes']):
        raise ValueError('Staged range identity differs from the journal frontier')
    scratch = journal / filename
    actual = digest(scratch, deadline)
    if actual['bytes'] != length or actual['sha256'] != proof['sha256']:
        raise ValueError('Staged range bytes changed before append')
    appended = path.stat().st_size - count
    if (not 0 <= appended <= length or
            digest(path, deadline, count, appended) != digest(scratch, deadline, 0, appended)):
        raise ValueError('Unsealed range tail differs from its verified staged bytes')
    with path.open('ab') as target:
        copy_exact(scratch, target, length - appended, deadline, reserve, offset=appended)
    if digest(path, deadline, count, length)['sha256'] != proof['sha256']:
        raise ValueError('Appended range checksum differs')
    publish(proof, journal / f'range-{count:012d}.json')
    ready.unlink()
    scratch.unlink()
    return count + length


def resume_position(spec, path, journal, deadline, reserve):
    """Rehash all accepted intervals and reject an unsealed tail or altered prefix."""
    first = json.loads((journal / 'prefix.json').read_text())
    count = first['bytes']
    if first['publisher'] != spec or not 0 <= count < spec['bytes']:
        raise ValueError('Range journal publisher or initial prefix length differs')
    if digest(path, deadline, 0, count)['sha256'] != first['sha256']:
        raise ValueError('Admitted prefix checksum differs')
    for entry in sorted(journal.glob('range-*.json')):
        proof = json.loads(entry.read_text())
        size = proof['bytes']
        if (entry.name != f'range-{count:012d}.json' or proof['total'] != spec['bytes']
                or proof['start'] != count or proof['end'] != count + size - 1
                or not 0 < size <= RANGE or count + size > spec['bytes']
                or digest(path, deadline, count, size)['sha256'] != proof['sha256']):
            raise ValueError('Retained range offset or checksum differs')
        count += size
    count = commit_ready(spec, path, journal, count, deadline, reserve)
    if path.stat().st_size != count:
        raise ValueError('Unsealed range tail remains in the preserved destination')
    return count


def download(spec, path, journal, deadline, reserve, *, prefix=None, maximum_ranges=None, cancel=None):
    """Resume contiguous covered bytes with bounded transport retries and final publisher proof."""
    if not journal.exists():
        begin(spec, path, journal, deadline, reserve, prefix)
    count = resume_position(spec, path, journal, deadline, reserve)
    initial_count = count
    initial_time = time.monotonic()
    maximum = spec['bytes'] if maximum_ranges is None else min(spec['bytes'], count + maximum_ranges * RANGE)
    while count < maximum:
        end = min(count + RANGE, maximum) - 1
        length = end - count + 1
        for attempt in range(3):
            serial = time.time_ns()
            scratch = journal / f'attempt-{count:012d}-{serial}.part'
            try:
                check_budget(path.parent, deadline, reserve, 2 * length, cancel)
                with scratch.open('xb') as target:
                    proof = fetch_range(spec, count, end, target, deadline, reserve, path.parent, cancel)
                    target.flush()
                    os.fsync(target.fileno())
                break
            except (urllib.error.URLError, http.client.HTTPException, ShortBody, TimeoutError,
                    ConnectionError) as error:
                if isinstance(error, urllib.error.HTTPError) and error.code not in TRANSIENT:
                    raise
                publish(dict(start=count, end=end, error=repr(error), attempt=attempt + 1,
                             received_bytes=scratch.stat().st_size if scratch.exists() else 0),
                        journal / f'failed-{count:012d}-{serial}.json')
                if attempt == 2 or len(list(journal.glob('failed-*.json'))) >= 12:
                    raise
                check_budget(path.parent, deadline, reserve, 2 * length, cancel)
                time.sleep(1 + attempt)
        publish(dict(range=proof, scratch=scratch.name), journal / f'ready-{count:012d}.json')
        count = commit_ready(spec, path, journal, count, deadline, reserve)
        print('E038_RANGE_COMMITTED', path.name, count, spec['bytes'], flush=True)
    elapsed = time.monotonic() - initial_time
    if count == spec['bytes']:
        proof = digest(path, deadline)
        if proof['bytes'] != spec['bytes']:
            raise ValueError(f'Final object size differs: {proof["bytes"]} != {spec["bytes"]}')
        if proof['md5'] != spec['md5']:
            raise ValueError(f'Final publisher MD5 differs: {proof["md5"]} != {spec["md5"]}')
        if 'sha256' in spec and proof['sha256'] != spec['sha256']:
            raise ValueError('Final publisher SHA256 differs')
        receipt = path.with_name(path.name + '.download.json')
        if not receipt.exists():
            publish(dict(publisher=spec, file={k: proof[k] for k in ('bytes', 'sha256')},
                         publisher_md5=proof['md5'], source='exact bounded HTTP ranges'), receipt)
    return dict(bytes=count, newly_committed=count - initial_count, seconds=elapsed,
                remaining=spec['bytes'] - count)


def guarded_wire(measured):
    """Project the slower of the two concurrent object downloads with 20% headroom."""
    return 1.2 * max(r['remaining'] * r['seconds'] / r['newly_committed']
                     for r in measured.values())


def restore_probed(probed, publisher, specs, deadline, reserve, expected):
    """Verify the refused probe and copy its admitted contiguous ranges into a fresh run."""
    old = probed / 'reference/publisher'
    schedule = probed / 'reference/range-schedule.json'
    if binding(schedule) != expected['schedule']:
        raise ValueError('Preserved native range schedule differs')
    measured = json.loads(schedule.read_text())['measured']
    if set(measured) != set(expected['range_receipts']) or set(measured) != set(LARGE):
        raise ValueError('Retained range objective differs')
    for name, receipts in expected['range_receipts'].items():
        spec = specs[name]
        origin = old / name
        prior = old / (name + '.ranges')
        new = publisher / prior.name
        if (set(receipts) != {p.name for p in prior.glob('*.json')}
                or any(binding(prior / key) != proof for key, proof in receipts.items())):
            raise ValueError('Retained probe range journals differ: ' + name)
        size = resume_position(spec, origin, prior, deadline, reserve)
        if size != measured[name]['bytes'] or spec['bytes'] - size != measured[name]['remaining']:
            raise ValueError('Measured probe byte accounting differs: ' + name)
        new.mkdir()
        for item in receipts:
            (new / item).hardlink_to(prior / item)
        with (publisher / name).open('xb') as stream:
            copy_exact(origin, stream, size, deadline, reserve)
        if resume_position(spec, publisher / name, new, deadline, reserve) != size:
            raise ValueError('Copied admitted range bytes differ: ' + name)
    return measured


def acquire(stopped, root, deadline, probed=None):
    """Reuse sealed small members, measure parallel ranges and finish the compressed bank."""
    from e038_metabuli_reference import fetch

    specs = json.loads((EXP / 'reference-lock.json').read_text())['publisher_files']
    publisher = root / 'publisher'
    publisher.mkdir(parents=True)
    cancel = threading.Event()
    reserve = RESERVE + MAX_DATABASE
    prefix = stopped / 'diffIdx.gz'
    still_needed = sum(s['bytes'] for n, s in specs.items() if n not in SEALED)
    check_budget(publisher, deadline, reserve, still_needed + 4 * GIB)
    for name in SEALED:
        old = stopped / (name + '.download.json')
        receipt = json.loads(old.read_text())
        actual = digest(stopped / name, deadline)
        spec = specs[name]
        if (receipt['publisher'] != spec or actual.pop('md5') != spec['md5']
                or actual != receipt['file'] or actual['bytes'] != spec['bytes']):
            raise ValueError(f'Sealed stopped source member differs: {name}')
        (publisher / name).hardlink_to(stopped / name)
        (publisher / old.name).hardlink_to(old)

    def pair(ranges):
        output = {}
        with ThreadPoolExecutor(max_workers=len(LARGE)) as pool:
            futures = {pool.submit(download, specs[name], publisher / name,
                                   publisher / (name + '.ranges'), deadline, reserve,
                                   prefix=prefix if name == LARGE[0] else None,
                                   maximum_ranges=ranges, cancel=cancel): name for name in LARGE}
            try:
                for f in as_completed(futures):
                    output[futures[f]] = f.result()
            except BaseException:
                cancel.set()
                raise
        return output

    measured = (restore_probed(Path(probed['root']), publisher, specs, deadline, reserve, probed)
                if probed is not None else pair(PROBE_RANGES))
    forecast = guarded_wire(measured)
    remaining = time_left(deadline)
    # Reserve time for small companions and their closed receipts.
    admissible = forecast + 600 < remaining
    schedule = dict(status='PASS' if admissible else 'REFUSED', measured=measured,
                    forecast_guarded_seconds=forecast, available_seconds=remaining,
                    small_member_reserve_seconds=600, workers=len(LARGE),
                    prior_completed_probe_bytes_reused=probed is not None)
    publish(schedule, root / 'range-schedule.json')
    print('E038_RANGE_SCHEDULE', json.dumps(schedule), flush=True)
    if not admissible:
        raise TimeoutError('Native measured remaining wire transfer does not fit the complete schedule')
    pair(None)
    for name in sorted(set(specs) - set(SEALED) - set(LARGE)):
        fetch(specs[name], publisher / name, deadline, reserve)
    publish(dict(status='PASS', members=sorted(specs)), root / 'compressed-complete.json')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--stopped', type=Path, required=True)
    cli.add_argument('--output', type=Path, required=True)
    cli.add_argument('--deadline', type=float, required=True)
    cli.add_argument('--probe', type=Path)
    args = cli.parse_args()
    acquire(args.stopped, args.output, args.deadline,
            json.loads(args.probe.read_text()) if args.probe else None)

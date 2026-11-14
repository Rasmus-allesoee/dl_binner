#!/usr/bin/env python3
"""Admit the frozen GTDB source and bound its serial build/storage lifecycle.

The installed E035 parser, reference population, native commands and database
writer are unchanged. Only verified regenerable archive/FASTA lifetimes differ.
Every release records exact bytes and the remaining reconstruction dependency.
No reference subset, query labels or alternate database can enter this path.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tarfile
import time
import urllib.request

ROOT = Path(__file__).absolute().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from e024_coverage import binding, write


def source_gate(output):
    """Check current publisher checksum, HEAD and the actual bounded GET reader."""
    lock = json.loads((ROOT / 'experiments/E035-confidence-taxonomy/reference-lock.json').read_text())
    info = lock['proteins']; url = info['url']; expected = info['bytes']; rows = {}
    with urllib.request.urlopen(urllib.request.Request(url, method='HEAD'), timeout=60) as f:
        if f.status != 200 or int(f.headers.get('Content-Length', -1)) != expected:
            raise ValueError('Current whole reference HEAD differs')
        rows['HEAD'] = dict(status=f.status, headers=dict(f.headers))
    with urllib.request.urlopen(urllib.request.Request(url, headers={'Range': 'bytes=0-4095'}), timeout=60) as f:
        body = f.read(4097)
        if f.status != 206 or len(body) != 4096 or f.headers.get('Content-Range') != 'bytes 0-4095/' + str(expected):
            raise ValueError('Current actual bounded source GET differs')
        sha = hashlib.sha256(body).hexdigest()
        if sha != info['bounded_range']['sha256']: raise ValueError('Publisher first-range bytes changed')
        rows['GET'] = dict(status=f.status, headers=dict(f.headers), bytes=len(body), sha256=sha)
    checksum_url = url.split('/genomic_files_reps/')[0] + '/MD5SUM.txt'
    with urllib.request.urlopen(checksum_url, timeout=60) as f:
        checksum = f.read(1024 ** 2 + 1)
        if len(checksum) > 1024 ** 2: raise ValueError('Publisher checksum metadata unexpectedly large')
    matched = [line.split() for line in checksum.decode().splitlines() if line.split() and line.split()[-1].endswith('/' + Path(url).name)]
    if len(matched) != 1 or matched[0][0] != info['publisher_MD5']:
        raise ValueError('Current publisher MD5 record differs')
    value = dict(status='PASS_CURRENT_PUBLISHER_AND_BOUNDED_READER', url=url, expected_bytes=expected,
                 publisher_MD5=matched[0][0], publisher_checksum_metadata=dict(bytes=len(checksum), sha256=hashlib.sha256(checksum).hexdigest()),
                 transports=rows, checked_epoch=time.time(), bulk_acquired=False)
    write(output, value); return value


def download(url, output, expected_bytes, md5=None, sha256=None):
    """Fetch one declared payload once, with progress and no alternate transport.

    A partial is retained on failure. Completed bytes are resumed only through
    the exact closed receipt; absence or corruption never triggers a re-download.
    """
    output = Path(output); receipt = output.with_name(output.name + '.receipt.json')
    if receipt.exists():
        r = json.loads(receipt.read_text())
        if r['url'] != url or r['binding'] != binding(output) or r['binding']['bytes'] != expected_bytes:
            raise ValueError('Retained acquisition differs; no recopy fallback')
        if (md5 and r['md5'] != md5) or (sha256 and r['binding']['sha256'] != sha256):
            raise ValueError('Retained publisher identity differs')
        return r
    if output.exists(): raise ValueError('Unsealed acquisition exists; preserve and investigate')
    output.parent.mkdir(parents=True, exist_ok=True)
    h = hashlib.sha256(); m = hashlib.md5(); size = 0; started = time.time(); last = started
    request = urllib.request.Request(url, headers={'User-Agent': 'dl-binner-E037-reference-admission'})
    with urllib.request.urlopen(request, timeout=180) as source, output.open('xb') as target:
        headers = dict(source.headers)
        if source.status != 200 or int(source.headers.get('Content-Length', -1)) != expected_bytes:
            raise ValueError('Declared source status/length differs')
        for block in iter(lambda: source.read(1024 ** 2), b''):
            target.write(block); h.update(block); m.update(block); size += len(block)
            if size > expected_bytes: raise ValueError('Publisher payload exceeds declared length')
            if time.time() - last >= 15:
                print('E037_ACQUISITION', output.name, size, expected_bytes, 'bytes', flush=True); last = time.time()
            if shutil.disk_usage(output.parent).free < 25 * 1024 ** 3:
                raise ValueError('Reference acquisition crossed task reserve')
        target.flush(); os.fsync(target.fileno())
    if size != expected_bytes or (md5 and m.hexdigest() != md5) or (sha256 and h.hexdigest() != sha256):
        raise ValueError('Whole publisher checksum/size differs')
    r = dict(status='PASS', url=url, binding=dict(bytes=size, sha256=h.hexdigest()), md5=m.hexdigest(),
             headers=headers, started_epoch=started, finished_epoch=time.time(), fallback=False)
    write(receipt, r); return r


def resume_download(url, output, expected_bytes, md5, prefix, prefix_receipt, sha256=None):
    """Resume one explicitly admitted stopped prefix into a new file, once.

    Preserve the failed original prefix. Require exact bound bytes, a genuine
    HTTP range starting at that byte count and the same final publisher MD5.
    This is manual verified operational recovery, never an automatic fallback.
    """
    prefix, output = Path(prefix), Path(output)
    proof = json.loads(Path(prefix_receipt).read_text())
    if proof['kind'] != 'E037 verified stopped-source prefix' or proof['url'] != url or proof['binding'] != binding(prefix):
        raise ValueError('Verified stopped acquisition prefix differs')
    count = prefix.stat().st_size
    if not 0 < count < expected_bytes: raise ValueError('Prefix is not a partial source')
    receipt = output.with_name(output.name + '.receipt.json')
    if receipt.exists(): return download(url, output, expected_bytes, md5, sha256)
    if output.exists(): raise ValueError('Partial recovery exists; investigate without recopy')
    h, m = hashlib.sha256(), hashlib.md5(); started = time.time(); last = started
    request = urllib.request.Request(url, headers={'Range': 'bytes=' + str(count) + '-', 'User-Agent': 'dl-binner-E037-verified-resume'})
    with urllib.request.urlopen(request, timeout=180) as source:
        if (source.status != 206 or source.headers.get('Content-Range') != 'bytes ' + str(count) + '-' + str(expected_bytes - 1) + '/' + str(expected_bytes)
                or int(source.headers.get('Content-Length', -1)) != expected_bytes - count):
            raise ValueError('Exact remaining HTTP source range differs')
        with output.open('xb') as target:
            with prefix.open('rb') as old:
                for block in iter(lambda: old.read(1024 ** 2), b''): target.write(block); h.update(block); m.update(block)
            for block in iter(lambda: source.read(1024 ** 2), b''):
                target.write(block); h.update(block); m.update(block); count += len(block)
                if count > expected_bytes: raise ValueError('Resumed source exceeds declared size')
                if shutil.disk_usage(output.parent).free < 25 * 1024 ** 3: raise ValueError('Resume reserve failed')
                if time.time() - last >= 15:
                    print('E037_RESUMED_ACQUISITION', count, expected_bytes, 'bytes', flush=True); last = time.time()
            target.flush(); os.fsync(target.fileno())
    if count != expected_bytes or m.hexdigest() != md5 or (sha256 and h.hexdigest() != sha256) or binding(prefix) != proof['binding']:
        raise ValueError('Final whole checksum or preserved prefix differs')
    value = dict(status='PASS', url=url, binding=dict(bytes=count, sha256=h.hexdigest()), md5=m.hexdigest(),
                 resumed_from=proof['binding'], prefix_receipt=binding(prefix_receipt), original_prefix_preserved=True,
                 started_epoch=started, finished_epoch=time.time(), fallback=False)
    write(receipt, value); return value


def release(path, expected, receipt, reconstruction):
    """Delete only one explicitly bound regenerable regular file, after proof.

    The immutable release intent precedes unlink. A later result proves absence;
    unique member inventories, source/accession joins and native DBs are retained.
    """
    path = Path(path); receipt = Path(receipt)
    if path.is_symlink() or binding(path) != expected or not reconstruction:
        raise ValueError('Cleanup identity/reconstruction contract differs')
    write(receipt, dict(status='VERIFIED_RELEASE_INTENT', path=str(path), binding=expected,
                        reconstruction=reconstruction, epoch=time.time()))
    path.unlink()
    if path.exists(): raise ValueError('Regenerable release did not complete')
    write(receipt.with_name(receipt.stem + '-absent.json'),
          dict(status='PASS_ABSENT', intent=binding(receipt), epoch=time.time()))


def build(binary, archive, taxonomy, output, engineering=False, serial_cleanup=True):
    """Run the exact E035 build with tested archive/FASTA phase boundaries.

    Full member/accession count closes before releasing the recoverable source.
    The native target's complete hashed members and row count close before FASTA
    release. Subsequent binding of the intentionally released archive is explicitly
    satisfied by its pre-release SHA receipt, never by fabricated remaining bytes.
    """
    from dl_binner.taxonomy import database as original
    archive = Path(archive).absolute(); output = Path(output).absolute()
    before = binding(archive); saved_command = original.command; saved_binding = original.binding
    source_receipt = archive.with_name(archive.name + '.receipt.json')
    if not engineering:
        r = json.loads(source_receipt.read_text())
        if r['binding'] != before or r['md5'] != original.GTDB_PROTEINS_MD5:
            raise ValueError('Whole downloaded source receipt required')
    releases = []
    import threading
    stopped = threading.Event()
    def progress():
        """Report actual converted/native bytes and input descriptor positions."""
        while not stopped.wait(15):
            paths = [output / 'proteins.faa', output / 'reference-sources.tsv', output / 'target']
            values = {p.name: p.stat().st_size for p in paths if p.is_file()}
            positions = []
            descriptors = Path('/proc/self/fd')
            if descriptors.exists() and archive.exists():
                for fd in list(descriptors.iterdir()):
                    try:
                        if fd.resolve() == archive:
                            info = Path('/proc/self/fdinfo') / fd.name
                            positions += [int(x.split(':', 1)[1]) for x in info.read_text().splitlines() if x.startswith('pos:')]
                    except (OSError, ValueError): pass
            print('E037_REFERENCE_PROGRESS', json.dumps(dict(epoch=time.time(), actual_bytes=values,
                  archive_read_positions=positions, full_archive_bytes=before['bytes'])), flush=True)
    watcher = threading.Thread(target=progress, daemon=True); watcher.start()

    def artifact(path):
        """Preserve the explicit historic source identity after recorded release."""
        if Path(path).absolute() == archive and not archive.exists():
            if not releases or releases[0] != 'archive': raise ValueError('Unrecorded source loss')
            return before
        return saved_binding(path)

    def command(executable, args, folder, name):
        """Inject only serial lifetime checks around the unchanged native command."""
        if name == 'createdb':
            genomes = set(); proteins = 0; count = 0
            with (output / 'members.jsonl').open() as f:
                for line in f:
                    row = json.loads(line); count += 1
                    if row['protein']:
                        if row['accession'] in genomes or not row['proteins']:
                            raise ValueError('Reference member/accession closure differs')
                        genomes.add(row['accession']); proteins += row['proteins']
            if (not engineering and len(genomes) != 113104) or not proteins:
                raise ValueError('Incomplete provided reference population')
            converted = binding(output / 'proteins.faa')
            joins = {n: binding(output / n) for n in ['members.jsonl', 'mapping.tsv', 'reference-sources.tsv', 'tree.json']}
            write(output / 'conversion-admission.json', dict(status='PASS', archive=before,
                  converted=converted, joins=joins, members=count, genomes=len(genomes), proteins=proteins,
                  full_reference=True, truth_accessed=False))
            if serial_cleanup:
                release(archive, before, output / 'release-archive.json',
                        dict(publisher_receipt=binding(source_receipt) if source_receipt.exists() else None,
                             url=None if engineering else json.loads(source_receipt.read_text())['url'],
                             converted_FASTA=converted, joins=joins))
                releases.append('archive')
            # Exact target expansion is not known in advance. Refuse before the
            # builder if the validated 170 GiB target cap plus reserve cannot fit.
            if not engineering and shutil.disk_usage(output).free < (170 + 25) * 1024 ** 3:
                raise ValueError('Native target peak needs a prospectively assessed larger task disk')
        result = saved_command(executable, args, folder, name)
        if name == 'createdb':
            expected = json.loads((output / 'conversion-admission.json').read_text())
            with (output / 'target.index').open() as f: actual = sum(1 for _ in f)
            if actual != expected['proteins'] or (output / 'target.dbtype').read_bytes()[:1] != b'\x00':
                raise ValueError('Created protein target row/type closure differs')
            target = {p.name: binding(p) for p in output.iterdir() if p.is_file() and p.name.startswith('target')}
            write(output / 'createdb-member-admission.json', dict(status='PASS', proteins=actual, target=target,
                                                            command=binding(output / 'createdb.exit.json')))
            if serial_cleanup:
                release(output / 'proteins.faa', expected['converted'], output / 'release-fasta.json',
                        dict(target_admission=binding(output / 'createdb-member-admission.json'),
                             source=before, exact_converter_source=binding(ROOT / 'src/dl_binner/taxonomy/database.py')))
                releases.append('fasta')
        return result

    original.command = command; original.binding = artifact
    try: result = original.build(binary, archive, taxonomy, output, engineering)
    finally:
        original.command = saved_command; original.binding = saved_binding
        stopped.set(); watcher.join(timeout=2)
    if any(binding(output / n) != b for n, b in result['files'].items()):
        raise ValueError('Complete native database changed after construction')
    write(output / 'lifecycle-completed.json', dict(status='PASS', database=binding(output / 'database.json'),
          original_builder=binding(ROOT / 'src/dl_binner/taxonomy/database.py'), serial_cleanup=serial_cleanup,
          released=releases, source=before, unique_joins_retained=True, scientific_parser_commands_unchanged=True,
          whole_native_database_bytes=sum(b['bytes'] for b in result['files'].values()), epoch=time.time()))
    return result


def main():
    """Expose only explicit acquisition/build operations inside a guarded parent."""
    p = argparse.ArgumentParser(description=__doc__); sub = p.add_subparsers(dest='action', required=True)
    g = sub.add_parser('gate'); g.add_argument('--output', type=Path, required=True)
    d = sub.add_parser('download'); d.add_argument('--url', required=True); d.add_argument('--output', type=Path, required=True)
    d.add_argument('--bytes', type=int, required=True); d.add_argument('--md5'); d.add_argument('--sha256')
    d.add_argument('--verified-prefix', type=Path); d.add_argument('--prefix-receipt', type=Path)
    b = sub.add_parser('build')
    for n in ['binary', 'archive', 'output']: b.add_argument('--' + n, type=Path, required=True)
    b.add_argument('--taxonomy', action='append', type=Path, required=True); b.add_argument('--engineering', action='store_true')
    a = p.parse_args()
    if a.action == 'gate': source_gate(a.output)
    elif a.action == 'download':
        if a.verified_prefix:
            if not a.prefix_receipt or not a.md5: raise ValueError('Explicit prefix receipt and publisher MD5 required')
            resume_download(a.url, a.output, a.bytes, a.md5, a.verified_prefix, a.prefix_receipt, a.sha256)
        else: download(a.url, a.output, a.bytes, a.md5, a.sha256)
    else: build(a.binary, a.archive, a.taxonomy, a.output, a.engineering)


if __name__ == '__main__': main()

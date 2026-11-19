#!/usr/bin/env python3
"""Materialize the pinned publisher index and executable within explicit local limits."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import tarfile
import time
import urllib.request

from dl_binner.context.tokens import binding
from dl_binner.io import write_json
from dl_binner.taxonomy.metabuli import VERSION, run
from dl_binner.taxonomy.metabuli_tree import read_dump

EXP = Path(__file__).resolve().parents[1] / 'experiments/E038-indexed-taxonomy'
GIB = 1024 ** 3
CHUNK = 4 * 1024 ** 2
RESERVE = 25 * GIB
MAX_DATABASE = 128 * GIB
FILES = {'diffIdx', 'info', 'split', 'taxonomyDB', 'taxID_list', 'db.parameters'}
DUMPS = ('taxonomyDB_nodes.dmp', 'taxonomyDB_names.dmp', 'taxonomyDB_merged.dmp')


def time_left(deadline):
    """Use one absolute caller-owned deadline across all local operations."""
    seconds = deadline - time.time()
    if not 0 < seconds < 48 * 3600:
        raise TimeoutError('Missing or expired E038 bounded clock')
    return seconds


def transfer(stream, target, maximum, deadline, reserve):
    """Stream to a fresh path with byte, clock, digest and filesystem guards."""
    count = 0
    sha, md5 = hashlib.sha256(), hashlib.md5()
    with Path(target).open('xb') as out:
        while data := stream.read(CHUNK):
            time_left(deadline)
            count += len(data)
            if count > maximum or shutil.disk_usage(target).free - len(data) < reserve:
                raise ValueError('Index transfer exceeded its byte or free-space guard')
            out.write(data)
            sha.update(data)
            md5.update(data)
    return dict(bytes=count, sha256=sha.hexdigest(), md5=md5.hexdigest())


def fetch(spec, dest, deadline, reserve):
    """Use an exact-length publisher GET. Reuse only a complete byte-proven file."""
    path = Path(dest)
    receipt = path.with_name(path.name + '.download.json')
    if receipt.exists():
        value = json.loads(receipt.read_text())
        if value['publisher'] != spec or binding(path) != value['file']:
            raise ValueError('Retained publisher file drift')
        return value
    if path.exists():
        raise ValueError('Retained incomplete download needs a separate recovery decision')
    request = urllib.request.Request(spec['url'], headers={'Accept-Encoding': 'identity'})
    start = time.monotonic()
    with urllib.request.urlopen(request, timeout=min(45, time_left(deadline))) as response:
        if (response.status != 200 or response.headers.get('Content-Encoding', 'identity') != 'identity'
                or int(response.headers.get('Content-Length', '-1')) != spec['bytes']):
            raise ValueError('Publisher GET failed size/transport admission')
        actual = transfer(response, path, spec['bytes'], deadline, reserve)
    if any(actual[k] != spec[k] for k in ['bytes', 'md5', 'sha256'] if k in spec):
        raise ValueError('Publisher file checksum or size differs')
    value = dict(publisher=spec, file={k: actual[k] for k in ['bytes', 'sha256']},
                 elapsed_seconds=time.monotonic() - start)
    write_json(receipt, value)
    return value


def install(archive, output, platform):
    """Install only the pinned native executable from its verified release asset."""
    lock = json.loads((EXP / 'reference-lock.json').read_text())['executables'][platform]
    if binding(archive) != lock['archive']:
        raise ValueError('Metabuli release archive differs')
    target = Path(output)
    with tarfile.open(archive, 'r:gz') as src:
        members = [m for m in src if m.name == lock['member']]
        if len(members) != 1 or not members[0].isfile() or members[0].size != lock['binary']['bytes']:
            raise ValueError('Pinned executable member differs')
        with src.extractfile(members[0]) as data, target.open('xb') as dest:
            shutil.copyfileobj(data, dest)
    if binding(target) != lock['binary']:
        raise ValueError('Metabuli executable bytes differ')
    target.chmod(0o755)
    return lock['binary']


def seal(binary, db, output, deadline, publisher=None, materialized=None):
    """Verify native index structure and convert the actual hierarchy only once."""
    output, db = Path(output).absolute(), Path(db).absolute()
    output.mkdir(parents=True, exist_ok=False)
    for name in FILES:
        path = db / name
        if path.is_symlink() or not path.is_file() or path.stat().st_size <= 0:
            raise ValueError('Native index member must exist and be regular: ' + name)
    run(binary, ['--help'], output, 'version', min(30, time_left(deadline)))
    if 'metabuli Version: ' + VERSION not in (output / 'version.log').read_text():
        raise ValueError('Native Metabuli source identity differs')
    run(binary, ['validatedb', db], output, 'validatedb', time_left(deadline))
    if 'Database validation completed successfully.' not in (output / 'validatedb.log').read_text():
        raise ValueError('Native index consistency confirmation is missing')
    # taxdump writes next to its input. Use a phase-owned hard link to the
    # immutable taxonomy member on the same filesystem.
    prefix = output / 'taxonomyDB'
    prefix.hardlink_to(db / 'taxonomyDB')
    run(binary, ['taxdump', prefix], output, 'taxdump', time_left(deadline))
    tree, projected, _ = read_dump(prefix)
    tree.save(output / 'tree.json')
    if materialized is None:
        members = {n: binding(db / n) for n in sorted(FILES)}
    else:
        if set(materialized) != FILES or any((db / n).stat().st_size != b['bytes']
                                             for n, b in materialized.items()):
            raise ValueError('Streamed materialization member identity differs')
        members = materialized
    report = dict(kind='metabuli_native_index', version=1, source=VERSION, binary=binding(binary),
                  files=members, dumps={n: binding(output / n) for n in DUMPS},
                  tree=binding(output / 'tree.json'), external_nodes=len(projected),
                  ranked_nodes=len(tree.nodes) - 2, synthetic_reference=publisher is None,
                  publisher=publisher)
    write_json(output / 'database.json', report)
    return report


def verify(binary, db, admission):
    """Verify all cached native/dump bytes without doing another native scan or build."""
    p = Path(admission)
    r = json.loads(p.read_text())
    if (r['kind'] != 'metabuli_native_index' or r['version'] != 1 or r['source'] != VERSION
            or r['binary'] != binding(binary) or set(r['files']) != FILES or set(r['dumps']) != set(DUMPS)):
        raise ValueError('Native index admission schema or executable differs')
    for directory, inventory in [(Path(db), r['files']), (p.parent, r['dumps'])]:
        for name, expected in inventory.items():
            f = directory / name
            if f.is_symlink() or binding(f) != expected:
                raise ValueError('Native index or hierarchy cache drift: ' + name)
    if binding(p.parent / 'tree.json') != r['tree']:
        raise ValueError('Native projected hierarchy cache drift')
    if not r['synthetic_reference']:
        lock = json.loads((EXP / 'reference-lock.json').read_text())
        if (r['binary'] != lock['executables']['linux_x86_64_avx2']['binary']
                or r['publisher']['lock'] != binding(EXP / 'reference-lock.json')
                or set(r['publisher']['downloads']) != set(lock['publisher_files'])
                or r['files']['taxonomyDB']['sha256'] != lock['publisher_files']['taxonomyDB']['sha256']
                or r['files']['db.parameters']['sha256'] != lock['publisher_files']['db.parameters']['sha256']):
            raise ValueError('Full index publisher/runtime binding differs')
    return r


def acquire(binary, output, deadline):
    """Acquire a new publisher index or reuse exact completed compressed members.

    Do not invoke a native database downloader or change the database on a miss.
    Compressed inputs coexist with the verified unpacked index. A failed material-
    ization is retained under its original name and never consumed.
    """
    lock = json.loads((EXP / 'reference-lock.json').read_text())
    if binding(binary) != lock['executables']['linux_x86_64_avx2']['binary']:
        raise ValueError('Publisher index route requires the pinned Linux binary')
    root = Path(output).absolute()
    root.mkdir(parents=True, exist_ok=True)
    admission = root / 'admission/database.json'
    if admission.exists():
        return verify(binary, root / 'index', admission)
    if (root / 'index').exists() or (root / 'admission').exists():
        raise ValueError('Partial index retained. Recover from a fresh explicit attempt.')
    compressed = root / 'publisher'
    compressed.mkdir(exist_ok=True)
    need = sum(spec['bytes'] for name, spec in lock['publisher_files'].items()
               if not (compressed / (name + '.download.json')).exists())
    if shutil.disk_usage(root).free < RESERVE + need + MAX_DATABASE:
        raise ValueError('Publisher/index coexistence does not fit the reserved device')
    ledger = {}
    for name, spec in lock['publisher_files'].items():
        ledger[name] = fetch(spec, compressed / name, deadline, RESERVE + MAX_DATABASE)
        print('E038_PUBLISHER_MEMBER_VERIFIED', name, spec['bytes'], flush=True)
    db = root / 'index'
    db.mkdir()
    remaining = MAX_DATABASE
    materialized = {}
    for name in sorted(FILES):
        time_left(deadline)
        zipped = compressed / (name + '.gz')
        if zipped.is_file():
            with gzip.open(zipped, 'rb') as src:
                proof = transfer(src, db / name, remaining, deadline, RESERVE)
            proof.pop('md5')
        else:
            original = compressed / name
            (db / name).hardlink_to(original)
            proof = binding(db / name)
            if proof != ledger[name]['file']:
                raise ValueError('Native index companion changed during installation')
        remaining -= proof['bytes']
        materialized[name] = proof
        if remaining < 0:
            raise ValueError('Unpacked native index byte cap exceeded')
    return seal(binary, db, root / 'admission', deadline,
                publisher=dict(lock=binding(EXP / 'reference-lock.json'), downloads=ledger),
                materialized=materialized)


def main():
    """Expose only separately authorized reference operations, no VM or billing calls."""
    p = argparse.ArgumentParser(description=__doc__)
    cmd = p.add_subparsers(dest='action', required=True)
    ins = cmd.add_parser('install')
    ins.add_argument('--archive', type=Path, required=True)
    ins.add_argument('--output', type=Path, required=True)
    ins.add_argument('--platform', choices=['linux_x86_64_avx2', 'macos_universal'], required=True)
    acq = cmd.add_parser('acquire')
    acq.add_argument('--binary', type=Path, required=True)
    acq.add_argument('--output', type=Path, required=True)
    acq.add_argument('--deadline', type=float, required=True)
    a = p.parse_args()
    if a.action == 'install':
        install(a.archive, a.output, a.platform)
    else:
        acquire(a.binary, a.output, a.deadline)


if __name__ == '__main__':
    main()

"""Screen E043 isolate chromosomes against byte-verified local reference sources."""

import argparse
from collections import Counter, defaultdict
from contextlib import nullcontext
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path, PurePosixPath
import subprocess
import sys
import tarfile
from time import monotonic

from acquire import records
from metadata import binding, write_json

REPO = Path(__file__).resolve().parents[3]
RC = bytes.maketrans(b'ACGTRYSWKMBDHVN', b'TGCAYRSWMKVHDBN')
CATALOGS = {
    'Oral': 'artifacts/e014-multiview-reconstruction/source-validation-v2/references.json',
    'reserved': 'artifacts/e021-frozen-sequence-hybrid/admission-v2/references.json',
    'E009': 'artifacts/e009-gcp-data/20261014/preflight/source-catalog.json',
}
ARCHIVES = {
    'Oral': ('artifacts/e014-multiview-reconstruction/oral/setup.tar.gz',
             1906532721, 'd77c558eee4e9bb0e02b6f35c477f3f07476fa3b4def32e366beee8b263f68fa'),
    'reserved': ('artifacts/e021-frozen-sequence-hybrid/skin/setup.tar.gz',
                 2467407842, '4f6c2ed29c796907ac60d1d2be6432d0e717d62a613536964f9c4d20d609b3d7'),
    'E009': (None, 3202310417, '9a0373b6a42f7322583b1c091059b513d8d62bd5be2e57244ac19b50b1f4f69a'),
}
MAP = ('-x','asm20','-s','80','-m','40','-n','2','-f','0.0001','-p','0.10',
       '-N','50','--secondary=yes','-c','--eqx','-K','64M','-t','4')


def verified_chromosomes(root):
    """Return normalized chromosome content after independently checking the earlier package receipt."""
    for entry in json.loads((root/'isolate-packages.json').read_text())['packages']:
        accession = entry['candidate']['accession']
        fasta = root/'isolates'/accession/'chromosomes.fna'
        if binding(fasta) != entry['chromosome_FASTA']:
            raise ValueError(f'Isolate FASTA changed for {accession}')
        with fasta.open('rb') as stream:
            existing = dict(records(stream))
        if set(existing) != set(entry['chromosomes']):
            raise ValueError(f'Isolate chromosome axis differs for {accession}')
        for name, seq in existing.items():
            if (len(seq) != entry['chromosomes'][name]['bp']
                    or hashlib.sha256(seq).hexdigest() != entry['chromosomes'][name]['sha256']):
                raise ValueError(f'Isolate chromosome DNA differs for {accession}')
        yield entry, existing


def prepare(root, binary):
    """Exclude exact duplicate families and record a prospective split stratified by domain."""
    output = root/'screen-index'
    output.mkdir(exist_ok=False)
    start = monotonic()
    assemblies = list(verified_chromosomes(root))
    fingerprints = defaultdict(list)
    duplicate_families = set()
    duplicates = []
    # Check circular rotations and reverse complements for equal-length records.
    for entry, chromosomes in assemblies:
        candidate = entry['candidate']
        for name, seq in chromosomes.items():
            rc = seq.translate(RC)[::-1]
            for other, other_name, other_seq in fingerprints[len(seq)]:
                if other['accession'] != candidate['accession'] and (seq in other_seq+other_seq or rc in other_seq+other_seq):
                    duplicates.append([other['accession'], other_name, candidate['accession'], name])
                    duplicate_families.update((candidate['family'], other['family']))
            fingerprints[len(seq)].append((candidate, name, seq))
    domain_families = defaultdict(set)
    for entry, _ in assemblies:
        candidate = entry['candidate']
        if candidate['family'] not in duplicate_families:
            domain_families[candidate['lineage'][0]].add(candidate['family'])
    folds = {}
    for domain, families in sorted(domain_families.items()):
        if len(families) < 3:
            raise ValueError(f'{domain} lacks enough families for all three folds')
        order = sorted(families, key=lambda f: hashlib.sha256(f'R226.0:{f}'.encode()).digest())
        folds.update(dict(zip(order, ['train']*(len(order)-2)+['calibration','test'])))
    axis = {}
    fasta = output/'isolates.fa'
    with fasta.open('xb') as stream:
        for entry, chrom in assemblies:
            candidate = entry['candidate']
            if candidate['family'] not in folds:
                continue
            for record, seq in chrom.items():
                key = f'T{len(axis):04d}'
                axis[key] = dict(assembly=candidate['accession'], family=candidate['family'], record=record,
                                 fold=folds[candidate['family']], bp=len(seq))
                stream.write(b'>'+key.encode()+b'\n'+seq+b'\n')
    cmd = [str(binary), '-k','15','-w','7','-I','500M','-t','4','-d',str(output/'isolates.mmi'),str(fasta)]
    with (output/'index.log').open('xb') as log:
        subprocess.run(cmd, stderr=log, check=True)
    result = dict(status='SCREEN_PENDING', axis=axis, folds=folds, exact_duplicates=duplicates,
                  excluded_families=sorted(duplicate_families), input=binding(root/'isolate-packages.json'),
                  binary=binding(binary), version=subprocess.check_output([binary,'--version'],text=True).strip(),
                  source_release='v2.30', build_source=binding(binary.parent.parent/'minimap2-2.30.tar.bz2'),
                  index=binding(output/'isolates.mmi'), fasta=binding(fasta),
                  index_command=cmd, map_options=MAP, seconds=monotonic()-start)
    write_json(output/'index.json', result)


class HashedReader:
    """Count and hash exactly the bytes consumed from a binary stream."""

    def __init__(self, raw):
        self.raw = raw
        self.sha = hashlib.sha256()
        self.n = 0

    def read(self, size=-1):
        data = self.raw.read(size)
        self.sha.update(data)
        self.n += len(data)
        return data

    def __iter__(self):
        for data in self.raw:
            self.sha.update(data)
            self.n += len(data)
            yield data


def reference_rows(name, path, stream=None):
    """Stream the original archive and every cataloged FASTA record with byte checks."""
    catalog = json.loads((REPO/CATALOGS[name]).read_text())
    if name == 'E009':
        groups = {z['name']:{r['replicon_id']:dict(bp=r['length'], sha256=r['DNA_sha256'], genomes=[z['name']])
                              for r in z['replicons']} for z in catalog['files']}
        members = {r['name']:r['file'] for r in catalog['files']}
    else:
        groups = defaultdict(dict)
        for row in catalog:
            if row['record'] in groups[row['source']]:
                raise ValueError('Duplicate retained record')
            groups[row['source']][row['record']] = row
        members = {}
    seen = set()
    if (path is None) == (stream is None):
        raise ValueError('Expected exactly one archive path or binary stream')
    reader = path.open('rb') if path is not None else nullcontext(stream)
    with reader as raw:
        counted_archive = HashedReader(raw)
        with tarfile.open(fileobj=counted_archive, mode='r|gz', bufsize=1024**2) as archive:
            for item in archive:
                member = PurePosixPath(item.name)
                if member.is_absolute() or '..' in member.parts or item.issym() or item.islnk():
                    raise ValueError('Unsafe retained archive path')
                if member.name not in groups or not item.isfile():
                    continue
                if member.name in seen:
                    raise ValueError('Repeated source basename in reference archive')
                seen.add(member.name)
                counted_file = HashedReader(archive.extractfile(item))
                found = set()
                for record, sequence in records(counted_file):
                    expected = groups[member.name].get(record)
                    if (expected is None or record in found or expected['bp'] != len(sequence)
                            or expected['sha256'] != hashlib.sha256(sequence).hexdigest()):
                        raise ValueError(f'Catalog sequence bytes differ for {member.name}/{record}')
                    found.add(record)
                    yield member.name, record, expected['genomes'], sequence
                if found != groups[member.name].keys():
                    raise ValueError('Reference FASTA record axis incomplete')
                if name == 'E009' and dict(bytes=counted_file.n, sha256=counted_file.sha.hexdigest()) != members[member.name]:
                    raise ValueError('E009 source member hash differs')
        while counted_archive.read(1024**2):
            pass
    _, expected_bytes, expected_sha = ARCHIVES[name]
    if seen != groups.keys() or counted_archive.n != expected_bytes or counted_archive.sha.hexdigest() != expected_sha:
        raise ValueError(f'Incomplete or changed whole reference archive for {name}')


def map_rows(root, binary, name, external, stdin=False):
    """Align all verified reference sequences against the compact isolate index."""
    start = monotonic()
    directory = root/'screen-index'
    frozen = json.loads((directory/'index.json').read_text())
    index = directory/'isolates.mmi'
    if (binding(binary) != frozen['binary'] or binding(index) != frozen['index']
            or list(MAP) != frozen['map_options']):
        raise ValueError('Alignment runtime or index changed')
    output = root/f'screen-{name}'
    output.mkdir(exist_ok=False)
    if name == 'panel':
        scope = (('panel', key, [value['assembly']], seq) for key, seq, value in panel_rows(directory, frozen))
    else:
        rel, size, sha = ARCHIVES[name]
        path = None if stdin else Path(external) if external else REPO/rel
        if path is not None and path.stat().st_size != size:
            raise ValueError(f'Archive size differs for {name}')
        scope = reference_rows(name, path, sys.stdin.buffer if stdin else None)
    cmd = [str(binary), *MAP, str(index), '-']
    counts = Counter()
    with (output/'mapper.log').open('xb') as log, (output/'alignment.paf').open('xb') as paf, \
            (output/'query-axis.jsonl').open('x') as axis:
        with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=paf, stderr=log) as process:
            try:
                for source, record, genomes, seq in scope:
                    key = f'Q{counts["rows"]:07d}'
                    counts.update(rows=1, bp=len(seq))
                    axis.write(json.dumps(dict(q=key, source=source, record=record, genomes=genomes, bp=len(seq)))+'\n')
                    process.stdin.write(b'>'+key.encode()+b'\n')
                    process.stdin.write(seq)
                    process.stdin.write(b'\n')
                    if counts['rows'] % 250 == 0:
                        print(name, dict(counts), flush=True)
                process.stdin.close()
                if process.wait() != 0:
                    raise ValueError(f'Minimap2 exited {process.returncode}')
            except BaseException:
                process.terminate()
                raise
    result = dict(status='ALIGNMENTS_COMPLETE_FOR_REVIEW', panel=name, counts=dict(counts), command=cmd,
                  inputs=binding(directory/'index.json'), seconds=monotonic()-start,
                  completed_utc=datetime.now(timezone.utc).isoformat(),
                  files={filename:binding(output/filename) for filename in ('alignment.paf','query-axis.jsonl','mapper.log')})
    if name != 'panel':
        result['transport'] = 'binary stream' if stdin else 'local archive'
        result['catalog'] = binding(REPO/CATALOGS[name])
        result['archive'] = dict(bytes=size,sha256=sha)
    write_json(output/'mapped.json', result)


def panel_rows(directory, frozen):
    """Yield source-panel rows bound to the exact canonical axis."""
    fasta = directory/'isolates.fa'
    if binding(fasta) != frozen['fasta']:
        raise ValueError('Screening FASTA differs')
    with fasta.open('rb') as stream:
        for key, seq in records(stream):
            yield key, seq, frozen['axis'][key]


def main():
    """Run a single verified alignment stage with exclusive evidence outputs."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('minimap2', type=Path)
    parser.add_argument('stage', choices=['prepare','panel','Oral','reserved','E009'])
    transport = parser.add_mutually_exclusive_group()
    transport.add_argument('--E009-local', type=Path)
    transport.add_argument('--E009-stdin', action='store_true')
    args = parser.parse_args()
    if args.stage == 'prepare':
        prepare(args.root, args.minimap2)
    else:
        if (args.stage == 'E009') != (args.E009_local is not None or args.E009_stdin):
            parser.error('E009 requires the admitted publisher archive on disk or standard input')
        map_rows(args.root, args.minimap2, args.stage, args.E009_local, args.E009_stdin)


if __name__ == '__main__':
    main()

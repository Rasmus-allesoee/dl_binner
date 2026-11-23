"""Acquire the prospectively chosen E043 isolate packages with version and molecule checks."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
from urllib.parse import urlencode
from zipfile import ZipFile

from metadata import API, binding, download, write_json


def pick(catalog, choices):
    """Build a metadata-only acquisition manifest with a deterministic whole-family split."""
    families = catalog['families']
    with choices.open() as stream:
        requests = list(csv.DictReader(stream, delimiter='\t'))
    identities = [r['gtdb_family'] for r in requests]
    if len(identities) != 12 or len(set(identities)) != 12:
        raise ValueError('Pilot requires twelve distinct planned families')
    order = sorted(identities, key=lambda family: hashlib.sha256(f'R226.0:{family}'.encode()).digest())
    folds = dict(zip(order, ['train']*8 + ['calibration']*2 + ['test']*2))
    chosen, used = [], set()
    for row in requests:
        family = row['gtdb_family']
        by_acc = {v['accession']: v for v in families[family]}
        accessions = [row[f'conspecific_isolate_{i}'] for i in (1, 2)] + [row['rival']]
        trio = [by_acc[a] for a in accessions]
        if (trio[0]['lineage'][6] != trio[1]['lineage'][6] or trio[0]['lineage'][6] == trio[2]['lineage'][6]
                or len({v['strain'].casefold() for v in trio}) != 3
                or len({v['bioproject'] for v in trio}) != 3):
            raise ValueError(f'Independent paired and alternate isolates required for {family}')
        for rec, role in zip(trio, ['conspecific', 'conspecific', 'different_species']):
            if not rec['sample_source'] or rec['biosample'] in used or rec['assembly_bp'] < 200_000:
                raise ValueError(f'Missing origin or ambiguous isolate {rec["accession"]}')
            used.add(rec['biosample'])
            chosen.append(dict(rec, family=family, fold=folds[family], draw_role=role,
                               basis=row['review_basis']))
    total = sum(r['assembly_bp'] for r in chosen)
    if len(chosen) != 36 or len({r['accession'] for r in chosen}) != 36 or total > 500_000_000:
        raise ValueError('Candidate source panel exceeds scope or contains repeats')
    return dict(status='METADATA_ELIGIBLE_PENDING_SEQUENCE_AND_OVERLAP', release='R226.0',
                total_reported_assembly_bp=total, fold_hash_key='SHA256 of R226.0: followed by f__ name',
                folds=folds, choices=binding(choices), genomes=chosen)


def records(stream):
    """Yield uppercased FASTA members, keeping the provider's first token intact."""
    name, chunks = None, []
    for line in stream:
        line = line.strip()
        if line.startswith(b'>'):
            if name is not None:
                yield name, b''.join(chunks).upper()
            name, chunks = line[1:].split()[0].decode('ascii'), []
        elif name is not None and line:
            chunks.append(line)
        elif line:
            raise ValueError('FASTA sequence precedes the first header')
    if name is not None:
        yield name, b''.join(chunks).upper()


def md5s(archive):
    """Verify the package's complete checksum manifest and safe member axis."""
    names = [m.filename for m in archive.infolist() if not m.is_dir()]
    if (len(set(names)) != len(names) or any(PurePosixPath(n).is_absolute()
            or '..' in PurePosixPath(n).parts for n in names)):
        raise ValueError('Unsafe or duplicate dataset archive member')
    checked = {}
    for line in archive.read('md5sum.txt').decode().splitlines():
        md5, path = line.split(maxsplit=1)
        path = str(PurePosixPath(path))
        if path in checked:
            raise ValueError('Duplicate dataset checksum entry')
        with archive.open(path) as stream:
            actual = hashlib.file_digest(stream, 'md5').hexdigest()
        if actual != md5:
            raise ValueError(f'NCBI checksum mismatch for {path}')
        checked[path] = actual
    return checked


def one(root, row):
    """Audit accession, BioSample, sequence enumeration, lengths, and all consumed ZIP members."""
    accession = row['accession']
    where = root / accession
    where.mkdir(exist_ok=True)
    seq_url = f'{API}/genome/accession/{accession}/sequence_reports'
    seq_report = where / 'sequence-report.json'
    download(seq_url, seq_report, 500_000)
    parameters = urlencode({'include_annotation_type': ['GENOME_FASTA','GENOME_GFF','SEQUENCE_REPORT']},
                           doseq=True)
    zip_url = f'{API}/genome/accession/{accession}/download?{parameters}'
    package = where / 'assembly.zip'
    # Fixed version and documented dataset types. The wire cap exceeds the
    # declared assembly length to accommodate the compressed GFF.
    transport = download(zip_url, package, row['assembly_bp'] * 2 + 1_000_000, expect_json=False)
    report = json.loads(seq_report.read_text())
    by_id = {r['refseq_accession']: r for r in report['reports']}
    if (len(by_id) != report['total_count'] or report.get('next_page_token')
            or any(r['assembly_accession'] != accession for r in by_id.values())):
        raise ValueError(f'Incomplete independent sequence inventory for {accession}')
    chrom = {key: r for key, r in by_id.items() if str(r.get('assigned_molecule_location_type')).lower() == 'chromosome'
             and r['role'] == 'assembled-molecule' and r.get('assembly_unit') == 'Primary Assembly'}
    if not chrom:
        raise ValueError(f'No verified primary chromosome for {accession}')
    with ZipFile(package) as archive:
        checked = md5s(archive)
        fasta, = [n for n in checked if n.startswith(f'ncbi_dataset/data/{accession}/') and n.endswith('_genomic.fna')]
        gff, = [n for n in checked if n.startswith(f'ncbi_dataset/data/{accession}/') and n.endswith('.gff')]
        assembly_name = 'ncbi_dataset/data/assembly_data_report.jsonl'
        file_report, = [n for n in checked if n.startswith(f'ncbi_dataset/data/{accession}/')
                         and n.endswith('/sequence_report.jsonl')]
        if assembly_name not in checked:
            raise ValueError('Unhashed assembly report')
        detail, = list(map(json.loads, archive.read(assembly_name).splitlines()))
        if (detail['accession'] != accession or detail['pairedAccession'] != row['genbank']
                or detail['assemblyInfo']['biosample']['accession'] != row['biosample']):
            raise ValueError(f'BioSample or paired assembly differs for {accession}')
        file_axis = {r['refseqAccession']: int(r['length'])
                     for r in map(json.loads, archive.read(file_report).splitlines())}
        api_axis = {name: int(r['length']) for name, r in by_id.items()}
        if file_axis != api_axis or sum(api_axis.values()) != row['assembly_bp']:
            raise ValueError(f'Assembly sequence reports disagree for {accession}')
        captured = {}
        with archive.open(fasta) as stream:
            for name, bases in records(stream):
                if name in captured or len(bases) != api_axis.get(name) or not re.fullmatch(b'[ACGTRYSWKMBDHVN]+', bases):
                    raise ValueError(f'Unexpected genomic record {name} in {accession}')
                captured[name] = bases
        if set(captured) != set(api_axis):
            raise ValueError(f'Incomplete complete-assembly FASTA for {accession}')
        features = archive.read(gff)
        annotation = where / 'annotation.gff'
        chromosomes = where / 'chromosomes.fna'
        payload = b''.join(b'>' + name.encode() + b'\n' + bases + b'\n' for name, bases in captured.items() if name in chrom)
        for path, data in ((annotation, features), (chromosomes, payload)):
            if path.exists():
                if path.read_bytes() != data:
                    raise ValueError(f'Resume artifact differs: {path}')
            else:
                with path.open('xb') as out:
                    out.write(data)
    topology = {}
    for line in features.splitlines():
        if line.startswith(b'#'):
            continue
        fields = line.decode().split('\t')
        if len(fields) == 9 and fields[2] == 'region' and fields[0] in chrom:
            topology[fields[0]] = 'circular' if 'Is_circular=true' in fields[8].split(';') else 'unreported'
    summary = {'candidate': row, 'transport': transport, 'package_MD5': checked, 'sequence_report': binding(seq_report),
               'annotation': binding(annotation), 'chromosome_FASTA': binding(chromosomes),
               'chromosomes': {name:{'bp': len(captured[name]), 'topology': topology.get(name,'unreported'),
                                    'genbank': report['genbank_accession'],
                                    'sha256': hashlib.sha256(captured[name]).hexdigest()} for name, report in chrom.items()},
               'excluded_sequences': {name: api_axis[name] for name in set(api_axis) - set(chrom)}}
    print(accession, sum(v['bp'] for v in summary['chromosomes'].values()), flush=True)
    return summary


def main():
    """Freeze the metadata choices before downloading version-qualified candidate DNA."""
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('pilot', type=Path)
    cli.add_argument('--metadata-only', action='store_true')
    options = cli.parse_args()
    root = options.pilot
    metadata = root / 'metadata' / 'candidate-catalog.json'
    path = root / 'selection.json'
    selected = pick(json.loads(metadata.read_text()), Path(__file__).with_name('candidates.tsv'))
    selected['catalog'] = binding(metadata)
    if not path.exists():
        write_json(path, selected)
    elif json.loads(path.read_text()) != selected:
        raise ValueError('Prospective selection changed')
    if options.metadata_only:
        return
    sequence_root = root / 'isolates'
    sequence_root.mkdir(exist_ok=True)
    with ThreadPoolExecutor(max_workers=2) as executor:
        receipts = list(executor.map(lambda row: one(sequence_root, row), selected['genomes']))
    totals = Counter()
    for item in receipts:
        totals['chromosome_bp'] += sum(r['bp'] for r in item['chromosomes'].values())
        totals['excluded_bp'] += sum(item['excluded_sequences'].values())
        totals['zip_bytes'] += item['transport']['file']['bytes']
    if totals['chromosome_bp'] + totals['excluded_bp'] != selected['total_reported_assembly_bp']:
        raise ValueError('Incomplete isolate DNA accounting')
    evidence = root / 'isolate-packages.json'
    result = dict(status='IDENTITY_VERIFIED_OVERLAP_PENDING', selection=binding(path),
                  totals=dict(totals), packages=receipts)
    if evidence.exists():
        if json.loads(evidence.read_text()) != result:
            raise ValueError('Package verification changed on replay')
    else:
        write_json(evidence, result)


if __name__ == '__main__':
    main()

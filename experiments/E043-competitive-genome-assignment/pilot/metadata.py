"""Collect and join versioned lineage and isolate metadata for the local E043 pilot."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from collections import Counter, defaultdict
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import re
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

GTDB = 'https://data.gtdb.ecogenomic.org/releases/release226/226.0/'
API = 'https://api.ncbi.nlm.nih.gov/datasets/v2'
TAXA = (
    'Halorubrum', 'Haloferax', 'Halobacterium salinarum', 'Haloarcula',
    'Natrinema', 'Thermococcus', 'Pyrococcus', 'Sulfolobus acidocaldarius',
    'Saccharolobus solfataricus', 'Methanosarcina', 'Methanococcus maripaludis',
    'Bacillus subtilis', 'Bacillus velezensis', 'Paenibacillus polymyxa',
    'Streptomyces albidoflavus', 'Streptomyces coelicolor', 'Streptomyces griseus',
    'Bradyrhizobium', 'Rhizobium leguminosarum', 'Rhizobium etli',
    'Alteromonas', 'Pseudoalteromonas haloplanktis', 'Pseudoalteromonas luteoviolacea',
    'Sphingobium japonicum', 'Sphingobium yanoikuyae', 'Cupriavidus necator',
    'Thermus', 'Deinococcus radiodurans', 'Synechococcus elongatus', 'Zymomonas mobilis',
    'Azotobacter vinelandii', 'Marinobacter hydrocarbonoclasticus', 'Idiomarina',
    'Chlorobaculum', 'Gluconobacter oxydans', 'Komagataeibacter', 'Geobacillus',
    'Rhodobacter capsulatus', 'Rhodobacter sphaeroides', 'Roseobacter denitrificans',
    'Nitrosomonas', 'Nitrobacter', 'Nitrosospira', 'Nitrosococcus',
    'Shewanella baltica', 'Flavobacterium johnsoniae', 'Corynebacterium glutamicum',
    'Pseudomonas putida', 'Propionibacterium freudenreichii', 'Lactococcus cremoris',
)
ASSEMBLY = re.compile(r'GC[AF]_\d+\.\d+')
BIO_SAMPLE = re.compile(r'SAM[NED][A-Z]?\d+')
EXCLUDE = re.compile(
    r'\b(?:clinical|patient|infection|mutant|engineered|derivative|recombinant|knockout|'
    r'lab(?:oratory)? strain|metagenome|unclassified|symbiont|uncultur\w*)\b', re.I
)
MISSING = {'', 'missing', 'not collected', 'not provided', 'unknown', 'n/a', 'none', 'not applicable'}


def binding(path):
    """Bind a byte-exact file without retaining its contents in memory."""
    with Path(path).open('rb') as stream:
        return {'bytes': path.stat().st_size, 'sha256': hashlib.file_digest(stream, 'sha256').hexdigest()}


def write_json(path, value):
    """Write deterministic data to a fresh artifact path."""
    with path.open('x') as out:
        json.dump(value, out, indent=2, sort_keys=True, allow_nan=False)
        out.write('\n')


def download(url, path, limit, expected_md5=None, expect_json=True):
    """Retrieve a bounded metadata response. Resume with verified, URL-bound bytes."""
    receipt = path.with_suffix(path.suffix + '.receipt.json')
    if receipt.exists():
        saved = json.loads(receipt.read_text())
        if saved['url'] != url or saved['file'] != binding(path):
            raise ValueError(f'Cached metadata changed: {path}')
        return saved
    for attempt in range(4):
        try:
            with urlopen(Request(url, headers={'User-Agent': 'dl-binner E043 metadata review'}), timeout=65) as response:
                raw = response.read(limit + 1)
                stamp = {k: response.headers.get(k) for k in ('ETag', 'Last-Modified', 'Date', 'Content-Type')}
            break
        except (HTTPError, URLError, TimeoutError) as exc:
            if attempt == 3 or isinstance(exc, HTTPError) and exc.code not in (429, 500, 502, 503, 504):
                raise
            time.sleep(2 ** (attempt + 1))
    if not raw or len(raw) > limit:
        raise ValueError(f'Metadata response outside declared bounds: {url}')
    if expected_md5 and hashlib.md5(raw).hexdigest() != expected_md5:
        raise ValueError(f'GTDB publisher checksum differs: {url}')
    if expect_json and url.startswith(API):
        json.loads(raw)
    if path.exists():
        if path.read_bytes() != raw:
            raise ValueError(f'Metadata bytes changed in interrupted attempt: {path}')
    else:
        with path.open('xb') as out:
            out.write(raw)
    result = dict(url=url, file=binding(path), publisher_md5=expected_md5, headers=stamp,
                  acquired_utc=datetime.now(timezone.utc).isoformat())
    write_json(receipt, result)
    return result


def get_taxon(root, taxon):
    """Obtain the first 100 current, complete RefSeq assembly reports for a declared taxon."""
    params = urlencode({'filters.assembly_source': 'refseq', 'filters.assembly_level': 'complete_genome',
                        'filters.assembly_version': 'current', 'page_size': 100})
    url = f'{API}/genome/taxon/{quote(taxon, safe="")}/dataset_report?{params}'
    path = root / (taxon.replace(' ', '_') + '.json')
    try:
        download(url, path, 2_500_000)
    except HTTPError as error:
        if error.code == 404:
            return taxon, {'reported': 0, 'found': 0, 'more_pages': False, 'http': 404}, []
        raise
    data = json.loads(path.read_text())
    reports = data.get('reports', [])
    return taxon, dict(reported=data.get('total_count', 0), found=len(reports),
                       more_pages=bool(data.get('next_page_token')), artifact=path.name), reports


def taxonomy(root, wanted):
    """Read the GTDB R226.0 accession and family mapping against the publisher's MD5."""
    for filename in ('MD5SUM.txt', 'VERSION.txt', 'RELEASE_NOTES.txt'):
        download(GTDB + filename, root / filename, 100_000)
    checksums = {}
    for row in (root / 'MD5SUM.txt').read_text().splitlines():
        line = row.split()
        if len(line) == 2 and re.fullmatch(r'[a-f0-9]{32}', line[0]):
            checksums[Path(line[1]).name] = line[0]
    joined = {}
    for filename in ('bac120_taxonomy_r226.tsv.gz', 'ar53_taxonomy_r226.tsv.gz'):
        download(GTDB + filename, root / filename, 12_000_000, checksums[filename])
        with gzip.open(root / filename, 'rt') as stream:
            for line in stream:
                accession, lineage = line.rstrip('\n').split('\t')
                key = accession[3:]
                if key in wanted:
                    fields = lineage.split(';')
                    if len(fields) != 7 or key in joined:
                        raise ValueError(f'Invalid/repeated GTDB lineage for {key}')
                    joined[key] = fields
    return joined


def eligible(row, lineages):
    """Use only screened metadata fields, with isolate identity and exact GTDB joins required."""
    accession = row['accession']
    paired = row.get('paired_accession', '')
    info = row['assembly_info']
    organism = row['organism']
    sample = info.get('biosample', {})
    stat = row['assembly_stats']
    isolates = organism.get('infraspecific_names', {})
    strain = sample.get('strain') or isolates.get('strain') or sample.get('isolate') or isolates.get('isolate') or ''
    attributes = {a['name'].lower(): a['value'] for a in sample.get('attributes', [])}
    source = {k: v for k, v in attributes.items()
              if k in ('isolation_source', 'geo_loc_name', 'env_medium', 'host', 'collection_date',
                       'env_broad_scale', 'env_local_scale', 'culture_collection', 'sample_name')
              and v.strip().lower() not in MISSING}
    report_evidence = ' '.join((organism['organism_name'], info.get('description', ''), strain,
                                sample.get('description', {}).get('title', ''),
                                ' '.join(attributes.values()),
                                ' '.join(p.get('title', '') for b in info.get('bioproject_lineage', [])
                                         for p in b.get('bioprojects', []))))
    if (not accession.startswith('GCF_') or not ASSEMBLY.fullmatch(accession)
            or row.get('current_accession') != accession or info.get('assembly_status') != 'current'
            or row.get('source_database') != 'SOURCE_DATABASE_REFSEQ' or info.get('assembly_level') != 'Complete Genome'
            or not ASSEMBLY.fullmatch(paired) or not BIO_SAMPLE.fullmatch(sample.get('accession', ''))
            or strain.strip().lower() in MISSING or EXCLUDE.search(report_evidence)
            or sample.get('status', {}).get('status') != 'live' or int(stat['total_number_of_chromosomes']) < 1):
        return 'incomplete_or_disallowed_isolate_metadata', None
    lineage = lineages.get(accession) or lineages.get(paired)
    if lineage is None:
        return 'no_exact_R226_assembly_mapping', None
    if accession in lineages and paired in lineages and lineages[accession] != lineages[paired]:
        return 'discordant_GCF_GCA_R226_mapping', None
    if any(len(lineage[i]) < 4 for i in (0, 4, 6)):
        return 'missing_R226_family_or_species', None
    return 'eligible_metadata', dict(
        accession=accession, genbank=paired, biosample=sample['accession'], strain=strain.strip(),
        organism=organism['organism_name'], taxonomy_id=organism['tax_id'],
        gtdb_assembly=accession if accession in lineages else paired, lineage=lineage,
        bioproject=info.get('bioproject_accession'), sample_source=source,
        assembly_bp=int(stat['total_sequence_length']), assembly_name=info['assembly_name'],
        release_date=info.get('release_date'),
    )


def main():
    """Retain a bounded candidate catalog, not a screened training manifest."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    out = parser.parse_args().out
    out.mkdir(parents=True, exist_ok=True)
    candidates = {}
    summaries = {}
    with ThreadPoolExecutor(max_workers=2) as pool:
        for taxon, summary, reports in pool.map(lambda n: get_taxon(out, n), TAXA):
            summaries[taxon] = summary
            for row in reports:
                candidates.setdefault(row['accession'], row)
            print(taxon, summary['found'], flush=True)
    # Match both versioned identifiers. RefSeq and GenBank technical copies
    # represent one biological source and never count as separate isolates.
    wanted = set(candidates)
    wanted.update(r.get('paired_accession') for r in candidates.values())
    lineages = taxonomy(out, wanted)
    counts = Counter()
    families = defaultdict(list)
    for accession in sorted(candidates):
        status, record = eligible(candidates[accession], lineages)
        counts[status] += 1
        if record is not None:
            families[record['lineage'][4]].append(record)
    write_json(out / 'candidate-catalog.json', dict(
        status='METADATA_ONLY', gtdb_release='R226.0',
        metadata_counts=dict(counts), queries=summaries, families=dict(families),
    ))


if __name__ == '__main__':
    main()

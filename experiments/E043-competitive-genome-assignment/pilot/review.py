"""Review E043 source coverage and conservative shortlist evidence without fitting."""

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
from urllib.request import Request, urlopen

from metadata import binding, write_json
from screen import ARCHIVES, CATALOGS, REPO, RC, verified_chromosomes

E009_URL = 'https://s3.bi.denbi.de/swift/v1/cami3__human-gut-toy/short/source_genomes.tar.gz'
E009_ETAG = '0e6a3c89846e95c7b952e01d3cd630e7-6'
ACCESSION = re.compile(r'(?:NZ_)?(?:GC[AF]_\d+|[A-Z]{1,6}_?\d{5,})(?:\.\d+)?')


def aliases(s):
    """Normalize provider technical aliases and flag version-stem coincidences."""
    return {v.removeprefix('NZ_').split('.')[0] for v in ACCESSION.findall(s)}


def inventory(root, probe):
    """Bind the retained catalogs, verify available E009 source files, and find exact overlap."""
    pools = {}
    digests = {}
    known = {}
    for name, rel in CATALOGS.items():
        catalog = REPO/rel
        data = json.loads(catalog.read_text())
        rows = []
        if name == 'E009':
            proof = REPO/'artifacts/e009-gcp-data/20261014/preflight/source-stage-done.json'
            if binding(catalog) != json.loads(proof.read_text())['files']['catalog.json']:
                raise ValueError('Retained E009 catalog differs')
            for g in data['files']:
                for r in g['replicons']:
                    rows.append((g['name'], r['replicon_id'], r['length'], r['canonical_sha256']))
            retained = {}
            local = REPO/'artifacts/e009-gcp-review/20261015/returned/data-stage-v1/parts/sources/unpacked/source_genomes'
            for entry in data['files']:
                path = local/entry['name']
                if path.exists():
                    if binding(path) != entry['file']:
                        raise ValueError('Retained E009 source bytes differ')
                    retained[entry['name']] = entry['file']
            local_status = dict(cataloged_source_members=len(data['files']), local_DNA_members=len(retained),
                                local_DNA_bytes=sum(z['bytes'] for z in retained.values()),
                                missing_cataloged_members=len(data['files'])-len(retained),
                                missing_uncompressed_member_bytes=sum(z['file']['bytes'] for z in data['files']
                                                                      if z['name'] not in retained))
        else:
            rows = [(r['source'], r['record'], r['bp'], r['canonical_sha256']) for r in data]
            loc, size, _ = ARCHIVES[name]
            local_status = dict(retained_archive=loc, size_matches=(REPO/loc).stat().st_size == size)
        pools[name] = dict(catalog=binding(catalog), records=len(rows), bp=sum(r[2] for r in rows), **local_status)
        digests[name] = defaultdict(set)
        known[name] = defaultdict(set)
        for member, record, _, sha in rows:
            digests[name][sha].add((member, record))
            for alias in aliases(member) | aliases(record):
                known[name][alias].add((member, record))
    hits = {}
    for entry, chrom in verified_chromosomes(root):
        c = entry['candidate']
        names = aliases(c['accession']) | aliases(c['genbank'])
        seq_report = root/'isolates'/c['accession']/'sequence-report.json'
        if binding(seq_report) != entry['sequence_report']:
            raise ValueError('Changed sequence report')
        for seq in json.loads(seq_report.read_text())['reports']:
            names |= aliases(seq['refseq_accession']) | aliases(seq['genbank_accession'])
        matches = {}
        for label in pools:
            accession_match = {h for tag in names for h in known[label].get(tag, ())}
            exact_dna = {h for bases in chrom.values() for h in digests[label].get(
                hashlib.sha256(min(bases, bases.translate(RC)[::-1])).hexdigest(), ())}
            if accession_match or exact_dna:
                matches[label] = dict(accession_matches=sorted(accession_match), exact_DNA_matches=sorted(exact_dna))
        if matches:
            hits[c['accession']] = matches
    if probe:
        limit = 65536
        request = Request(E009_URL, headers={'Range': f'bytes=0-{limit-1}', 'Accept-Encoding':'identity'})
        with urlopen(request, timeout=20) as response:
            _, size, sha = ARCHIVES['E009']
            raw = response.read(limit)
            if (response.status != 206 or response.headers.get('ETag') != E009_ETAG
                    or response.headers.get('Content-Range') != f'bytes 0-{limit-1}/{size}'
                    or not raw.startswith(b'\x1f\x8b') or len(raw) != limit):
                raise ValueError('CAMI bounded probe response differs')
            pools['E009']['public_archive_probe'] = dict(
                url=E009_URL, http=response.status, header_range=response.headers['Content-Range'],
                archive_bytes=size, locked_full_sha256=sha, multipart_etag=E009_ETAG, prefix_bytes=len(raw),
                prefix_sha256=hashlib.sha256(raw).hexdigest())
    return dict(status='EXACT_CATALOG_COMPARISON', pools=pools, matching_isolates=hits,
                near_overlap_proved_absent=False)


def union_bp(axis):
    """Summarize occupied bp once per chromosome, including overlapping HSPs."""
    count = 0
    for ranges in axis.values():
        right = 0
        for lo, hi in sorted(ranges):
            count += max(0, hi - max(lo, right))
            right = max(right, hi)
    return count


def alignments(paf, queries, targets):
    """Validate the PAF coordinate/length contract before evaluating anything."""
    with paf.open() as stream:
        for line in stream:
            f = line.rstrip('\n').split('\t')
            q, t = queries[f[0]], targets[f[5]]
            qlen, start, end = map(int, f[1:4])
            tlen, lo, hi, matches, called_span = map(int, f[6:11])
            tags = {tag[:2]: tag[5:] for tag in f[12:]}
            # minimap2 2.30 align.c omits ambiguous columns from PAF's block
            # length and logs their exact count in nn:i. NM includes them.
            span = called_span + int(tags['nn'])
            if (qlen != q['bp'] or tlen != t['bp'] or not 0 <= start < end <= qlen
                    or not 0 <= lo < hi <= tlen or not 0 <= matches <= span
                    or span < max(end-start, hi-lo) or f[4] not in ('+', '-') or 'cg' not in tags
                    or int(tags['NM']) != span-matches):
                raise ValueError('PAF coordinate, identity or CIGAR disagrees with source axis')
            yield f, q, t, start, end, lo, hi, matches, span


def shortlist(root, name):
    """Get a conservative whole-genome coverage upper screen and record its actual limits."""
    out = root/f'screen-{name}'
    meta = json.loads((out/'mapped.json').read_text())
    targets_file = root/'screen-index/index.json'
    if binding(targets_file) != meta['inputs']:
        raise ValueError('Changed screen index manifest')
    targets = json.loads(targets_file.read_text())['axis']
    for file, expected in meta['files'].items():
        if binding(out/file) != expected:
            raise ValueError(f'Changed mapper output {file}')
    rows = [json.loads(line) for line in (out/'query-axis.jsonl').read_text().splitlines()]
    qmap = {r['q']:r for r in rows}
    qbp, tbp = Counter(), Counter()
    for row in rows:
        for g in row['genomes']:
            qbp[g] += row['bp']
    for row in targets.values():
        tbp[row['assembly']] += row['bp']
    if len(qmap) != meta['counts']['rows'] or sum(r['bp'] for r in rows) != meta['counts']['bp']:
        raise ValueError('Incomplete alignment query axis')
    groups = {}
    alignment_counts = Counter()
    for f, q, t, start, end, lo, hi, match, span in alignments(out/'alignment.paf',qmap,targets):
        alignment_counts['returned'] += 1
        if span < 200 or match < .85*span:
            continue
        if name == 'panel' and t['assembly'] in q['genomes']:
            continue
        alignment_counts['screen_eligible'] += 1
        for genome in q['genomes']:
            key = (genome, t['assembly'])
            both = groups.setdefault(key, (defaultdict(list),defaultdict(list),[]))
            both[0][f[0]].append((start,end))
            both[1][f[5]].append((lo,hi))
            both[2].append((match,span))
    candidates = []
    largest = None
    for (genome, iso), (qaxis,taxis,scores) in groups.items():
        # Every reported alignment can participate in this permissive upper
        # screen. Repeats or discordant chains can increase its coverage.
        qb, tb = union_bp(qaxis), union_bp(taxis)
        smaller_covered = qb/qbp[genome] if qbp[genome] < tbp[iso] else tb/tbp[iso]
        row = dict(reference=genome,isolate=iso,reference_bp=qbp[genome],isolate_bp=tbp[iso],
                   reference_aligned_union=qb,isolate_aligned_union=tb,
                   smaller_axis_covered=smaller_covered,returned_segments=len(scores),
                   length_weighted_segment_identity=sum(a for a,b in scores)/sum(b for a,b in scores))
        if largest is None or smaller_covered > largest['smaller_axis_covered']:
            largest = row
        if smaller_covered >= .55:
            candidates.append(row)
    return dict(status='CANDIDATE_OVERLAP_REVIEW' if candidates else 'NO_WHOLE_GENOME_HIT_IN_MAPPED_CATALOG',
                panel=name, query_rows=len(rows), source_genomes=len(qbp), examined_pairs=len(groups),
                counts=dict(alignment_counts), shortlist=candidates, largest_smaller_axis_coverage=largest,
                rules='PAF spans >=200 columns and >=85% identity, merged over intervals on smaller genome axis. Shortlist at >=55%. Positive threshold review at >=95% ANI and >=65% of smaller genome.',
                limitation='Union coverage bounds returned segments only. Preliminary segment identity includes overlapping alignments and is not accepted ANI.')


def main():
    """Write reviewed stage evidence without creating an admission receipt."""
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    cli.add_argument('phase',choices=['inventory','panel','Oral','reserved','E009'])
    cli.add_argument('output',type=Path)
    cli.add_argument('--probe',action='store_true')
    a = cli.parse_args()
    result = inventory(a.root,a.probe) if a.phase == 'inventory' else shortlist(a.root,a.phase)
    write_json(a.output,result)


if __name__ == '__main__':
    main()

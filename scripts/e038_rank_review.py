#!/usr/bin/env python3
"""Recount named-rank agreement from retained E037/E038 pilot bytes alone."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

from dl_binner.taxonomy.metabuli import parse
from dl_binner.taxonomy.metabuli_tree import read_dump
from dl_binner.taxonomy.tree import RANKS

sys.path.insert(0, str(Path(__file__).resolve().parent))
from e024_coverage import binding, write
from e038_metabuli import LENGTH_BOUNDS
from e038_phase import QUALIFIED_CLOSURE

PREFIX = dict(zip(RANKS, ('d__', 'p__', 'c__', 'o__', 'f__', 'g__', 's__'), strict=True))


def canonical_label(rank, name):
    """Remove one agreeing GTDB rank prefix. Retain every other character."""
    return name.removeprefix(PREFIX[rank])


def review(prior, pilot, dump, native_match, output):
    """Verify the real matched populations and compare names without using truth."""
    closed = json.loads(QUALIFIED_CLOSURE.read_text())
    old = closed['E037_closed_pilot']
    qualification = closed['matched_Metabuli_pilot']
    native = json.loads(native_match.read_text())['matched_pilot']
    old_sample, raw_old = prior / 'sample.json', prior / 'taxonomy.tsv'
    sample, raw = pilot / 'sample.json', pilot / 'warm/native/parent_classifications.tsv'
    for path, wanted in [(old_sample, old['files']['sample.json']), (raw_old, old['files']['taxonomy.tsv']),
                         (sample, qualification['sample']), (raw, qualification['warm']['raw'])]:
        if binding(path) != wanted:
            raise ValueError(f'Retained pilot member differs: {path}')
    if (native['status'] != 'PASS' or native['E037_raw'] != binding(raw_old)
            or native['Metabuli_raw'] != binding(raw) or native['rows'] != old['full_rows']
            or native['E037_raw_queries'] != old['raw_rows'] or not native['E037_completion']):
        raise ValueError('Exact native reducer diagnostic is required')
    database = closed['native_reuse']['files']
    for suffix in ('nodes', 'names', 'merged'):
        name = dump.name + '_' + suffix + '.dmp'
        if binding(dump.with_name(name)) != database['reference/admission/' + name]:
            raise ValueError(f'Retained native hierarchy differs: {name}')

    axes = json.loads(sample.read_text())
    previous = json.loads(old_sample.read_text())
    rows = axes['rows']
    axis = {row['query']: row for row in rows}
    if (len(axis) != len(rows) or axis != {row['query']: row for row in previous['rows']}
            or axes['source_index'] != previous['full_query_index']):
        raise ValueError('Paired pilot DNA populations differ')
    old_calls = {}
    with raw_old.open() as stream:
        for line in stream:
            query, node, rank, name, *_ = line.rstrip('\n').split('\t')
            if query in old_calls or query not in axis:
                raise ValueError('Duplicate or foreign E037 query')
            old_calls[query] = (rank, name) if int(node) > 1 and rank in PREFIX else None
    absent = set(axis) - old_calls.keys()
    if (absent != set(native['E037_no_retained_ORF_queries'])
            or absent != {row['query'] for row in old['raw_absent']}):
        raise ValueError('E037 raw complement lacks exact native proof')

    hierarchy = read_dump(dump)
    values = parse(raw, rows, hierarchy)
    tree = hierarchy[0]
    by_rank = {rank: Counter() for rank in RANKS}
    by_length = {start: Counter() for start in LENGTH_BOUNDS[:-1]}
    for row, lineage in zip(rows, values['paths'], strict=True):
        length = row['length']
        stratum = max(x for x in by_length if x <= length)
        counts = by_length[stratum]
        counts.update(rows=1, bp=length)
        if row['query'] in absent:
            counts['E037_no_retained_ORF'] += 1
        call = old_calls.get(row['query'])
        if call is None:
            continue
        rank, old_name = call
        node = lineage[RANKS.index(rank)]
        counters = (counts, by_rank[rank])
        for c in counters:
            c['E037_named_terminal'] += 1
        if not node:
            for c in counters:
                c['Metabuli_lacks_rank'] += 1
            continue
        new_name = tree.nodes[node]['name']
        same = canonical_label(rank, old_name) == canonical_label(rank, new_name)
        for c in counters:
            c.update(paired=1, paired_bp=length, literal_agree=int(old_name == new_name),
                     normalized_agree=int(same), normalized_differ=int(not same))
    for rank, counts in by_rank.items():
        raw_counts = native['old_terminal_rank'][rank]
        if (counts['literal_agree'] != raw_counts.get('agree', 0)
                or counts['paired'] - counts['literal_agree'] != raw_counts.get('disagree', 0)):
            raise ValueError('Independent literal name recount differs at ' + rank)
    result = dict(status='PASS_PREFIX_NORMALIZED_PILOT_NAME_REVIEW', rows=len(rows),
                  prior_raw=binding(raw_old), metabuli_raw=binding(raw),
                  native_reducer_completion=native['E037_completion'],
                  E037_original_rows_missing=len(absent), E037_original_missing_bp=sum(axis[q]['length'] for q in absent),
                  by_old_terminal_rank=by_rank, by_length_lower_bp=by_length,
                  scope='Name agreement at the E037 terminal rank after removing only its matching rank prefix. Distinct releases and no taxon-ID equivalence.',
                  truth_accessed=False, training_or_native_execution_changed=False,
                  diagnostic_source=binding(Path(__file__)))
    write(output, result)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ['prior', 'pilot', 'dump', 'native-match', 'output']:
        cli.add_argument('--' + name, type=Path, required=True)
    args = cli.parse_args()
    review(args.prior, args.pilot, args.dump, args.native_match, args.output)

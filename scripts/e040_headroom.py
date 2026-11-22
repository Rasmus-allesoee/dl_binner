#!/usr/bin/env python3
"""Localize E009's unrecovered confirmed loci using admitted, fixed partitions."""
import argparse
from bisect import bisect_right
from collections import Counter, defaultdict
import csv
from itertools import groupby
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from e024_coverage import binding, write
from e040_evaluate import native_labels, verified_member
from e040_scope import ROOT, read

LENGTHS = (0, 500, 1000, 1500, 2000, 2500, 4000, 5000, 10000)
LEARNING = ROOT / 'experiments/E031-bootstrap-preserving-learning'
CACHE = ROOT / 'artifacts/e031-bootstrap-preserving-learning/learning-inspection-20261103'
MODE = 'E009-GLM'
PARTITION = MODE + '/e023/science/result/selected-partition.json'
FEATURES = ROOT / 'artifacts/e011-cached-grouping-reference/restore-local/candidate/features/features.npz'


def covered_segments(carriers):
    """Yield disjoint reference lengths and active contig indices after merging overlaps."""
    events = [(p, i, step) for lo, hi, i in carriers for p, step in ((lo, 1), (hi, -1))]
    counts = Counter()
    previous = 0
    for point, changes in groupby(sorted(events), key=lambda event: event[0]):
        if counts and point > previous:
            yield point - previous, tuple(counts)
        for _, i, step in changes:
            counts[i] += step
            if counts[i] == 0:
                del counts[i]
        previous = point
    if counts:
        raise ValueError('Unbalanced reference interval sweep')


def interval_diagnostics(contigs, references, rows, native_rows, part, eligible,
                         native_labels_now, native_states, qualifying):
    """Count each target locus once and track which contigs and existing bins support it."""
    ids, labels = part['ids'], part['assignment']
    lengths = [contigs[q]['length'] for q in ids]
    if not len(ids) == len(labels) == len(eligible) == len(native_labels_now) == len(native_states):
        raise ValueError('Complete retained partition and eligibility axes differ')
    loci = defaultdict(list)
    for i, query in enumerate(ids):
        for rid, intervals in contigs[query]['source_intervals'].items():
            ref = references[rid]
            if ref['genome'] in rows:
                for lo, hi in intervals:
                    if not 0 <= lo < hi <= ref['length']:
                        raise ValueError('Admitted interval is outside its reference')
                    loci[rid].append((lo, hi, i))
    targets = {g: Counter() for g in rows}
    strata = defaultdict(Counter)
    status = Counter()
    for rid, spans in loci.items():
        target = references[rid]['genome']
        anchor, native = rows[target], native_rows[target]
        anchor_bin, native_bin = anchor['best_bin'], native['best_bin']
        current = targets[target]
        alternate = qualifying.get(target, set())
        for bp, active in covered_segments(spans):
            longest = max(lengths[i] for i in active)
            group = strata[LENGTHS[bisect_right(LENGTHS, longest) - 1]]
            in_anchor = anchor_bin is not None and any(labels[i] == anchor_bin for i in active)
            in_native = native_bin is not None and any(native_labels_now[i] == native_bin for i in active)
            ours = any(eligible[i] for i in active)
            theirs = any(native_states[i] != 'excluded' for i in active)
            for c in (group, current):
                c['represented_bp'] += bp
                c['represented_E031_eligible_bp'] += bp * ours
                c['represented_SemiBin2_eligible_bp'] += bp * theirs
                c['anchor_recovered_bp'] += bp * in_anchor
                c['semibin_recovered_bp'] += bp * in_native
                if not in_anchor:
                    c['anchor_missing_bp'] += bp
                    c['semibin_recovers_anchor_missing_bp'] += bp * in_native
            if in_anchor:
                current['anchor_recovers_semibin_missing_bp'] += bp * (not in_native)
                continue
            mapped = ('eligible' if ours else 'excluded', 'eligible' if theirs else 'excluded')
            status['E031 ' + mapped[0] + ' / SemiBin2 ' + mapped[1]] += bp
            group['anchor_missing_E031_eligible_bp'] += bp * ours
            group['anchor_missing_SemiBin2_eligible_bp'] += bp * theirs
            if any(labels[i] in alternate for i in active):
                where = 'in_a_different_qualifying_anchor_bin'
            elif any(labels[i] >= 0 for i in active):
                where = 'assigned_only_to_nonqualifying_anchor_bins'
            elif ours:
                where = 'eligible_but_unassigned_by_anchor'
            else:
                where = 'excluded_by_anchor'
            group[where + '_bp'] += bp
            current[where + '_bp'] += bp
            if any(lengths[i] >= 2500 and (20 * contigs[ids[i]]['confirmed_query_bp'].get(target, 0)
                                           >= 19 * lengths[i]) for i in active):
                group['anchor_missing_on_2500bp_and_95pct_supported_contig_bp'] += bp
                current['anchor_missing_on_2500bp_and_95pct_supported_contig_bp'] += bp
    for target, c in targets.items():
        if (c['represented_bp'] != rows[target]['assembly_confirmed_bp']
                or c['represented_bp'] != native_rows[target]['assembly_confirmed_bp']
                or c['anchor_recovered_bp'] != rows[target]['recovered_bp']
                or c['semibin_recovered_bp'] != native_rows[target]['recovered_bp']):
            raise ValueError('Disjoint-locus totals disagree with admitted recovery for ' + target)
    return dict(strata), status, targets


def run(returned, evaluation, output):
    """Bind old E031 and new native final results before diagnosing their exact locus unions."""
    from dl_binner.multiview.views import load
    from e012_marker_audit import verify_truth
    from e022_review import admission_contract

    returned, evaluation = Path(returned).absolute(), Path(evaluation).absolute()
    admission_contract(returned / 'admission.json')
    verified = read(returned / 'inventory.json')['all_work_members']
    native_file = verified_member(returned / 'restored/work', verified, 'post-full-assignments.tsv')
    new = read(evaluation / 'review.json')
    if new['unit'] != 'semibin-e009':
        raise ValueError('E009 SemiBin2 post-reclustering review required')
    frozen = read(LEARNING / 'learning-review.json')
    anchor_path, = [p for p in frozen['raw_review_bindings'] if p.endswith('review-E009-GLM-learning-E023/review.json')]
    anchor_path = ROOT / anchor_path
    if binding(anchor_path) != frozen['raw_review_bindings'][str(anchor_path.relative_to(ROOT))]:
        raise ValueError('Retained E031 review differs')
    anchor = read(anchor_path)['arms']['selected']
    part_path = CACHE / 'verified/work' / PARTITION
    if binding(part_path) != anchor['partition'] or anchor['partition'] != frozen['actors'][MODE]['arms']['E023/selected']['partition']:
        raise ValueError('Retained E031/E023 selected partition differs')
    part = read(part_path)
    lock = read(ROOT / 'experiments/E013-marker-quality/review-lock.json')
    v2 = verify_truth(lock)
    truth, target_info = read(v2 / 'truth.json'), read(v2 / 'targets.json')
    data, _ = load(FEATURES)
    ids, lengths = data['ids'].tolist(), data['lengths'].tolist()
    if (part['parent_features_sha256'] != binding(FEATURES)['sha256']
            or ids != part['ids'] or ids != truth['ordered_contig_ids']
            or any(truth['contigs'][q]['length'] != n for q, n in zip(ids, lengths, strict=True))):
        raise ValueError('Exact retained feature, assembly and truth axes differ')
    new_labels, states = native_labels(native_file, ids, lengths)
    native_targets = evaluation / 'post-target-recovery.json'
    native_rows = {r['genome']: r for r in read(native_targets)}
    old_rows = {}
    for r in anchor['grouping']['recovery']:
        label = r['best_bin']
        old_rows[r['genome']] = {**r, 'best_bin': int(label.removeprefix('bin_')) - 1 if label is not None else None}
    reference_bp = sum(r['reference_bp'] for r in old_rows.values())
    if (set(old_rows) != set(native_rows) or set(old_rows) != set(target_info['targets'])
            or len(old_rows) != 156 or reference_bp != 554_661_890
            or sum(r['recovered_bp'] for r in native_rows.values()) != new['arms']['post']['primary']['recovered_bp']):
        raise ValueError('Full E009 target scope and native recovery records differ')
    qualifying = defaultdict(set)
    for row in anchor['grouping']['bins']:
        if row['all_bp'] >= 200_000 and row['dominant_confirmed_bp'] * 20 >= row['all_bp'] * 19:
            qualifying[row['dominant_genome']].add(int(row['bin_id'].removeprefix('bin_')) - 1)
    strata, status, targets = interval_diagnostics(truth['contigs'], truth['reference_axis'], old_rows,
        native_rows, part, data['eligible'], new_labels, states, qualifying)
    totals = sum(strata.values(), Counter())
    if sum(status.values()) != totals['anchor_missing_bp']:
        raise ValueError('Residual eligibility counts do not close')
    t90_ceiling = {key: sum(10 * r[key] >= 9 * old_rows[g]['reference_bp'] for g, r in targets.items())
                   for key in ('represented_bp', 'represented_E031_eligible_bp', 'represented_SemiBin2_eligible_bp')}
    output.mkdir(parents=True, exist_ok=False)
    keys = sorted(set().union(*(row.keys() for row in targets.values())))
    table = output / 'E009-headroom-targets.tsv'
    with table.open('x') as f:
        writer = csv.writer(f, delimiter='\t', lineterminator='\n')
        writer.writerow(['genome', 'provided_reference_bp', *keys])
        for genome, row in sorted(targets.items()):
            writer.writerow([genome, old_rows[genome]['reference_bp'], *(row[key] for key in keys)])
    summary = dict(provided_reference_bp=reference_bp, target_count=len(targets),
        N_quarantine_percent=3.3034, totals=dict(totals), target_T90_ceiling_by_support=t90_ceiling,
        by_longest_supporting_contig_bp={str(k): dict(strata.get(k, {})) for k in LENGTHS},
        residual_by_any_eligible_carrier=dict(status),
        anchor='E031/E023 selected, E009 GLM on', native='E040 native SemiBin2 final, E009',
        method='Reference/replicon coordinate union. Every locus goes into its longest contig length stratum. '
               'Eligibility and bin status use any confirmed carrier. The 2,500 bp / 95% carrier count describes '
               'sequence support and does not assume a method can identify those carriers blind.',
        bindings={str(p.relative_to(ROOT)): binding(p) for p in
                  (anchor_path, part_path, native_file, native_targets, v2 / 'truth.json', FEATURES)},
        per_target=binding(table), truth_used_only_after_fitting=True, baselines_rescored=False)
    write(output / 'E009-headroom.json', summary)
    return summary


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('returned', 'evaluation', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    run(args.returned, args.evaluation, args.output)

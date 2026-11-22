#!/usr/bin/env python3
"""Compare E040 target recovery with exact retained anchors without rescoring them."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from e024_coverage import binding, write
from e040_evaluate import ORAL_ORACLE, metric
from e040_scope import ROOT, read

ORAL_ANCHOR = ROOT / 'artifacts/e032-biological-candidate-selection/inspection'
E009_SUMMARY = ROOT / 'experiments/E031-bootstrap-preserving-learning/learning-targets.tsv'


def paired(before, after, old_sizes=None, new_sizes=None):
    """Match target IDs and denominators, then compare integer recovery and T90 sets."""
    a, b = [{row['genome']: row for row in rows} for rows in (before, after)]
    if len(a) != len(before) or len(b) != len(after) or a.keys() != b.keys():
        raise ValueError('Duplicate or different paired target axes')
    for g in a:
        if any(a[g][k] != b[g][k] for k in ('reference_bp', 'assembly_confirmed_bp')):
            raise ValueError('Paired truth/representation denominator differs: ' + g)
    delta = {g: b[g]['recovered_bp'] - a[g]['recovered_bp'] for g in a}
    s = sorted(delta, key=lambda g: (-delta[g], g))
    ref = sum(r['reference_bp'] for r in before)
    represented = sum(r['assembly_confirmed_bp'] for r in before)

    def t90(rows, sizes):
        """Return successful whole targets and, when present, their fragmented subset."""
        all_t90 = {g for g, r in rows.items() if 10 * r['recovered_bp'] >= 9 * r['reference_bp']}
        multi = None if sizes is None else {g for g in all_t90 if sizes[rows[g]['best_bin']] > 1}
        return all_t90, multi

    old_t90, old_multi = t90(a, old_sizes)
    new_t90, new_multi = t90(b, new_sizes)
    result = dict(delta_reference_bp=sum(delta.values()), provided_reference_bp=ref, represented_bp=represented,
        delta_R95_pp=100 * sum(delta.values()) / ref,
        delta_assembly_conditional_R95_pp=100 * sum(delta.values()) / represented,
        gains=sum(x > 0 for x in delta.values()), losses=sum(x < 0 for x in delta.values()),
        unchanged=sum(x == 0 for x in delta.values()),
        largest_gains=[dict(genome=g, bp=delta[g]) for g in s if delta[g] > 0][:10],
        largest_losses=[dict(genome=g, bp=delta[g]) for g in reversed(s) if delta[g] < 0][:10],
        gained_T90=sorted(new_t90 - old_t90), lost_T90=sorted(old_t90 - new_t90))
    if old_multi is not None and new_multi is not None:
        result.update(old_multi_T90=len(old_multi), new_multi_T90=len(new_multi),
                      gained_multi_T90=sorted(new_multi-old_multi), lost_multi_T90=sorted(old_multi-new_multi))
    return result


def load_oral(unit, evaluation, returned):
    """Read only closed new target rows and the already evaluated bin cardinalities."""
    result, bins = {}, {}
    for arm in ('pre', 'post'):
        label_path = evaluation / f'{arm}-oracle-partition.json'
        if unit == 'oral-taxonomy':
            label_path = returned / f'{unit}/restored/work/work/oral-noGLM/select/result/{arm}-partition.json'
            inv = read(returned / unit / 'inventory.json')['all_work_members']
            if binding(label_path) != inv[f'work/oral-noGLM/select/result/{arm}-partition.json']:
                raise ValueError('Returned taxonomy partition drift')
        labels = read(label_path)['assignment']
        bins[arm] = Counter(b for b in labels if b >= 0)
        result[arm] = read(evaluation / f'{arm}-oracle/evaluation.json')
        summary = read(evaluation / f'{arm}-summary.json')['primary']
        if any(metric(value['recovery'], labels) != summary[mode] for mode, value in result[arm].items()):
            raise ValueError('New Oral target rows differ from admitted review')
    return result, bins


def oral_recluster_evidence(review, old_part, old_rows, new):
    """Localize native fragmented-genome gains and test split-only support in E032 bins."""
    from e009_truth import union
    from e014_oral_truth import validate_row

    native = review / 'semibin-oral'
    after = read(native / 'post-oracle-partition.json')
    before = read(native / 'pre-oracle-partition.json')
    ids = after['ids']
    sizes = Counter(b for b in after['assignment'] if b >= 0)
    parents = defaultdict(set)
    for a, b in zip(before['assignment'], after['assignment'], strict=True):
        if b >= 0:
            parents[b].add(a)
    if ids != before['ids'] or ids != old_part['ids'] or any(len(x) != 1 or -1 in x for x in parents.values()):
        raise ValueError('Native final output is not nested in the frozen pre-reclustering bins')
    children = Counter(next(iter(vals)) for vals in parents.values())
    old_sizes = Counter(b for b in old_part['assignment'] if b >= 0)
    old = {row['genome']: row for row in old_rows}
    new_multi = [r for r in new if r['recovered_bp']*10 >= r['reference_bp']*9 and sizes[r['best_bin']] > 1]
    gains = {r['genome']: r for r in new_multi if not (
        old[r['genome']]['recovered_bp']*10 >= r['reference_bp']*9 and old_sizes[old[r['genome']]['best_bin']] > 1)}
    bins = defaultdict(list)
    native_supported = defaultdict(list)
    meta = read(ORAL_ORACLE / 'manifest.json')
    oracle_rows = ORAL_ORACLE / 'rows.jsonl.gz'
    if binding(oracle_rows) != {k: meta['rows'][k] for k in ('bytes','sha256')}:
        raise ValueError('Oral diagnostic truth bytes drift')
    with gzip.open(oracle_rows, 'rt') as stream:
        for ident, old_b, new_b, line in zip(ids, old_part['assignment'], after['assignment'], stream, strict=True):
            row = json.loads(line)
            if row['id'] != ident:
                raise ValueError('Oral source axis drift')
            genome, rid = row['genome'], row['reference']
            if genome not in gains:
                continue
            validate_row(row, meta['references'])
            bins[genome, old_b, rid].extend(row['source_intervals'])
            if new_b == gains[genome]['best_bin']:
                native_supported[genome, rid].extend(row['source_intervals'])
    old_supported = defaultdict(Counter)
    for (genome, label, _), spans in bins.items():
        old_supported[genome][label] += sum(b-a for a,b in union(spans))
    final_supported = Counter()
    for (genome, _), spans in native_supported.items():
        final_supported[genome] += sum(b-a for a,b in union(spans))
    rows = []
    for genome, r in sorted(gains.items()):
        if final_supported[genome] != r['recovered_bp']:
            raise ValueError('Reference union for admitted native T90 differs')
        inside = max((v for b, v in old_supported[genome].items() if b >= 0), default=0)
        rows.append(dict(genome=genome, reference_bp=r['reference_bp'], native_final_bp=r['recovered_bp'],
            best_E032_recovered_bp=old[genome]['recovered_bp'], any_E032_bin_support_bp=inside,
            confirmed_support_outside_E032_bins_bp=old_supported[genome][-1],
            at_least_90pct_support_in_single_E032_bin=10*inside >= 9*r['reference_bp'],
            native_parent=next(iter(parents[r['best_bin']]))))
    return dict(nested_final_bins=len(parents), number_of_split_parents=sum(n > 1 for n in children.values()),
                gained_fragmented_T90_over_E032=len(rows),
                gained_targets_already_E032_T90_as_singleton=sum(
                    10*r['best_E032_recovered_bp']>=9*r['reference_bp'] for r in rows),
                gained_targets_with_sufficient_support_in_one_E032_bin=sum(
                    r['at_least_90pct_support_in_single_E032_bin'] for r in rows), rows=rows,
                scope='Provided-origin diagnostic over the existing final assignments. A single-bin '
                      'support ceiling permits perfect within-bin selection but does not establish it.')


def compare(review, returned, output):
    """Apply the frozen Oral transfer decision and publish reproducible paired summaries."""
    frozen = read(ROOT / 'experiments/E032-biological-candidate-selection/comparison-review.json')
    baseline_review = ORAL_ANCHOR / 'review-oral-noGLM/review.json'
    baseline_part = ORAL_ANCHOR / 'verified/work/oral-noGLM/select/result/post-partition.json'
    if binding(baseline_review) != frozen['raw_reviews']['oral-noGLM']:
        raise ValueError('Retained E032 Oral review drift')
    anchor = read(baseline_review)['arms']['post']
    if binding(baseline_part) != anchor['partition']:
        raise ValueError('Retained E032 assignment bytes differ')
    baseline = read(baseline_part)
    old_part = {k: baseline[k] for k in ('ids', 'assignment')}
    del baseline
    old_sizes = Counter(b for b in old_part['assignment'] if b >= 0)
    tax, tax_sizes = load_oral('oral-taxonomy', review / 'oral-taxonomy', returned)
    native, native_sizes = load_oral('semibin-oral', review / 'semibin-oral', returned)
    values = {}
    for m, retained in anchor['evaluation'].items():
        def compare_parts(j, k, x, y):
            """Apply the same target comparison to an existing audited pair."""
            return paired(j[m]['recovery'], k[m]['recovery'], x, y)

        values[m] = dict(
            taxonomy_pre_vs_E032=paired(retained['recovery'], tax['pre'][m]['recovery'], old_sizes, tax_sizes['pre']),
            taxonomy_post_vs_E032=paired(retained['recovery'], tax['post'][m]['recovery'], old_sizes, tax_sizes['post']),
            taxonomy_post_vs_pre=compare_parts(tax['pre'], tax['post'], tax_sizes['pre'], tax_sizes['post']),
            native_post_vs_E032=paired(retained['recovery'], native['post'][m]['recovery'], old_sizes, native_sizes['post']),
            native_post_vs_pre=compare_parts(native['pre'], native['post'], native_sizes['pre'], native_sizes['post']))
    a, b = (values[m]['taxonomy_post_vs_E032'] for m in ('origin', 'known_shared_mask'))
    improvement = 200 * a['delta_reference_bp'] >= a['provided_reference_bp'] or a['new_multi_T90'] - a['old_multi_T90'] >= 2
    decision = dict(practical_gain=improvement, no_existing_multi_T90_loss=not a['lost_multi_T90'],
                    positive_known_shared=b['delta_reference_bp'] > 0)
    decision['retain_as_optional_transfer_evidence'] = all(decision.values())
    e031 = read(ROOT / 'experiments/E031-bootstrap-preserving-learning/learning-review.json')
    if binding(E009_SUMMARY) != e031['target_table']:
        raise ValueError('Retained E031 per-target table drift')
    with E009_SUMMARY.open() as f:
        old = [r for r in csv.DictReader(f, delimiter='\t') if r['unit'] == 'E009-GLM']
    e009 = read(review / 'semibin-e009/post-target-recovery.json')
    e009_pairs = {}
    for label, key in [('E031_E023_GLM_on', 'E023_selected_bp'), ('MetaBAT2', 'retained_MetaBAT2_bp')]:
        rows = [dict(genome=r['genome'], recovered_bp=int(r[key]), reference_bp=int(r['reference_bp']),
                     assembly_confirmed_bp=int(r['assembly_confirmed_bp'])) for r in old]
        e009_pairs[label] = paired(rows, e009)
    native_parents = oral_recluster_evidence(
        review, old_part, anchor['evaluation']['origin']['recovery'], native['post']['origin']['recovery'])
    write(output, dict(oral=values, oral_taxonomy_criteria=decision, semibin_E009_vs=e009_pairs,
                       semibin_Oral_parent_evidence=native_parents,
                       E032_review=binding(baseline_review), E009_target_table=binding(E009_SUMMARY),
                       no_replayed_baseline=True))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('review', 'returned', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    a = parser.parse_args()
    compare(a.review, a.returned, a.output)

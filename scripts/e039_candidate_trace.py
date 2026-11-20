#!/usr/bin/env python3
"""Localize E009 GLM-on T90 misses in the retained E032 pool and outputs."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).absolute().parent))
from e024_coverage import binding, write
from e012_marker_audit import verify_truth
from e038_summarize import frozen, REPO


def trace(base, output):
    """Audit existing memberships; never select candidates or score new outputs."""
    import numpy as np
    from e009_truth import union

    review = REPO / 'experiments/E032-biological-candidate-selection'
    frozen(review / 'comparison-review.json', '536cf39')
    inv = json.loads((base / 'inventory.json').read_text())['all_work_members']
    root = base / 'work/E009-GLM/select/result'
    paths = {}
    for name in ['membership.npz', 'candidates.json', 'choices.json', 'pre-partition.json', 'post-partition.json']:
        paths[name] = root / name
        if binding(paths[name]) != inv['E009-GLM/select/result/' + name]:
            raise ValueError('Retained candidate member differs: ' + name)
    pre, post = [json.loads(paths[name].read_text()) for name in ['pre-partition.json', 'post-partition.json']]
    lock = json.loads((REPO / 'experiments/E013-marker-quality/review-lock.json').read_text())
    truth_root = verify_truth(lock)
    truth, targets = [json.loads((truth_root / name).read_text()) for name in ['truth.json', 'targets.json']]
    rows = truth['contigs']
    if pre['ids'] != post['ids'] or pre['ids'] != truth['ordered_contig_ids'] or pre['valid'] != post['valid']:
        raise ValueError('Candidate full ID/valid axis differs')
    qids = sorted(q for q, valid in zip(pre['ids'], pre['valid']) if valid)
    refs = truth['reference_axis']
    scope = set(targets['targets'])
    sizes = targets['genome_lengths']
    interval_map = [rows[q]['source_intervals'] for q in qids]
    confirmed = [rows[q]['confirmed_query_bp'] for q in qids]
    lengths = np.array([rows[q]['length'] for q in qids])
    geom = {q: i for i, q in enumerate(qids)}

    def bounds(members, catalog, sizes_by_candidate, mass_check=True):
        best = defaultdict(dict)
        for indexes, key, expected in zip(members, catalog, sizes_by_candidate, strict=True):
            if mass_check and lengths[indexes].sum() != expected:
                raise ValueError('Candidate member size differs: ' + key)
            if expected < 200000:
                continue
            counts = defaultdict(int)
            for j in indexes:
                for genome, bp in confirmed[j].items():
                    if genome in scope:
                        counts[genome] += bp
            dominant = [g for g, bp in counts.items() if 20*bp >= 19*expected]
            if not dominant:
                continue
            genome, = dominant
            loci = defaultdict(list)
            for j in indexes:
                for ref, spans in interval_map[j].items():
                    if refs[ref]['genome'] == genome:
                        loci[ref].extend(spans)
            recovered = sum(b-a for spans in loci.values() for a,b in union(spans))
            if recovered > best[genome].get('bp', 0):
                best[genome] = dict(bp=recovered, key=key, purity=counts[genome]/expected)
        return best

    pool = json.loads(paths['candidates.json'].read_text())
    choices = json.loads(paths['choices.json'].read_text())
    with np.load(paths['membership.npz'], allow_pickle=False) as archive:
        orders = {int(k.removeprefix('order_')): archive[k] for k in archive.files}
    for order in orders.values():
        if not np.array_equal(np.sort(order), np.arange(len(qids))):
            raise ValueError('Retained membership fails eligible-axis bijection')
    whole = bounds((orders[r['view']][r['lo']:r['hi']] for r in pool),
                   [r['key'] for r in pool], [r['bp'] for r in pool])
    pre_bins, post_bins = [], []
    for part, bins in [(pre, pre_bins), (post, post_bins)]:
        groups = defaultdict(list)
        for q, b in zip(part['ids'], part['assignment']):
            if b >= 0:
                groups[b].append(geom[q])
        bins.extend(np.array(groups[k], dtype=np.int64) for k in range(len(groups)))
    pre_best, post_best = [bounds(bins, [f'bin_{k+1:06d}' for k in range(len(bins))],
                                  [int(lengths[rows].sum()) for rows in bins])
                           for bins in (pre_bins, post_bins)]
    actual = json.loads((base.parents[0] / 'review-E009-GLM/review.json').read_text())
    old = {r['genome']: r for r in actual['arms']['post']['grouping']['recovery']}
    result = []
    for genome in sorted(scope):
        prior = old[genome]
        if 10*prior['assembly_confirmed_bp'] < 9*sizes[genome]:
            continue
        if post_best[genome].get('bp', 0) != prior['recovered_bp']:
            raise ValueError('Post-candidate audit differs from retained score: ' + genome)
        result.append(dict(genome=genome, full_reference_bp=sizes[genome],
                           represented_bp=prior['assembly_confirmed_bp'], best_whole=whole[genome],
                           selected_pre=pre_best[genome], selected_post=post_best[genome]))
    value = dict(status='PASS_DIAGNOSTIC_ONLY', unit='E009-GLM', original_whole_candidates=len(pool),
                 selected_whole=sum(x['reason']=='selected_whole' for x in choices),
                 selected_residual=sum(x['reason']=='selected_residual' for x in choices),
                 truth_for_diagnosis_only=True, full_targets=len(scope), full_reference_bp=sum(sizes[g] for g in scope),
                 size_bp=200000, purity=.95, member_bindings={name: binding(p) for name,p in paths.items()},
                 note='Best retained complete candidate is a diagnostic upper bound on this pool; never used to pick bins.',
                 represented_T90=result)
    write(output, value)
    return value


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('base', type=Path)
    cli.add_argument('output', type=Path)
    args = cli.parse_args()
    trace(args.base, args.output)

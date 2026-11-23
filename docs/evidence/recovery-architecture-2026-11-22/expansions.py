"""Audit E042's observable score on selected expansions of initially pure target anchors.

Reads sealed E032/E042 reviews and choices from the repository root. Reports
descriptive concordance only. No threshold fitting, reassignment or model runs.
"""
import csv
import json
from statistics import median

from scipy.stats import rankdata

from packing import EXP, NEW, OLD, bound_bytes, files, read


def concordance(scores, outcomes):
    """Probability a retained-pure expansion outranks a failed one, giving ties half credit."""
    good = sum(outcomes)
    bad = len(outcomes) - good
    if not good or not bad:
        return None
    ranks = rankdata(scores)
    return (ranks[outcomes].sum() - good * (good + 1) / 2) / (good * bad)


def audit(unit, before_receipt, after_receipt):
    """Join each selected anchor to its old and final dominant origin and purity."""
    folder = NEW / 'inspection/restored/work' / unit / 'selection'
    proof = read(folder / 'done.json')
    rows = read(folder / 'choices.json', proof['files']['choices.json'])
    old = read(OLD / ('review-' + unit) / 'review.json', before_receipt)['arms']['post']
    new = read(NEW / 'review' / ('review-' + unit) / 'review.json', after_receipt)['arms']['post']
    assert proof['inputs']['E032_post'] == old['partition']
    assert proof['files']['post-partition.json'] == new['partition']
    truth = 'provided_origin' if unit.startswith('oral') else 'conservative_sequence'
    before, after = [{r['bin_id']: r for r in side['secondary'][truth]['bins']} for side in (old, new)]
    scores, normalized, passes = [], [], []
    for r in rows:
        if r['decision'] != 'selected':
            continue
        parent, result = before[r['anchor']], after[r['output_label']]
        assert (parent['bp'], result['bp']) == (r['anchor_bp'], r['mass_bp'])
        assert r['added_bp'] == result['bp'] - parent['bp'] > 0
        if not parent['target'] or parent['bp'] < 200000 or parent['confirmed_purity'] < .95:
            continue
        passes.append(result['dominant_origin'] == parent['dominant_origin'] and result['confirmed_purity'] >= .95)
        scores.append(r['gain'])
        normalized.append(r['gain'] / r['added_bp'])
    return dict(proposals=len(rows), selected=sum(r['decision']=='selected' for r in rows),
                qualifying_original_anchors=len(passes), passed=sum(passes), failed=len(passes)-sum(passes),
                gain_concordance=concordance(scores, passes), gain_per_added_bp_concordance=concordance(normalized, passes))


def opportunity(new):
    """Reconcile focal failure stages, complementarity and net changes from closed tables."""
    e042 = EXP / 'E042-whole-anchor-completion'
    focal = read(e042 / 'oral-fragment-audit.json', new['oral_locus_audit'])
    adequate = sum(10 * row['max_candidate_support_bp'] >= 9 * row['reference_bp']
                   for row in focal['targets'].values())
    contacted = [row for row in focal['targets'].values() if row['candidates_containing_target']]
    underfilled = [row['max_candidate_support_bp'] / row['reference_bp'] for row in contacted
                   if 10 * row['max_candidate_support_bp'] < 9 * row['reference_bp']]
    checks = (len(focal['targets']), len(contacted), len(underfilled), adequate)
    assert checks == (32, 27, 18, 9)
    assert adequate == focal['has_T90_95pure_candidate'] == focal['has_T90_95pure_selected']
    winners = {name: set(v['targets']) for name, v in focal['T90_fragment_dependence'].items()}
    fragmented = {name: {g for g, row in v['targets'].items() if row['class'] == 'multi_contig_required'}
                  for name, v in focal['T90_fragment_dependence'].items()}
    own, native = fragmented['E042'], fragmented['SemiBin2_2500']
    # A different category of T90 in the other source would change this interpretation.
    assert own - native == own - winners['SemiBin2_2500']
    assert native - own == native - winners['E042']

    target_rows = csv.DictReader(bound_bytes(e042 / 'targets.tsv', new['per_target']).decode().splitlines(),
                                 delimiter='\t')
    churn = {}
    for row in target_rows:
        delta = int(row['delta_confirmed_bp'])
        result = churn.setdefault(row['unit'], dict(gained_targets=0, lost_targets=0, gained_bp=0, lost_bp=0))
        if delta > 0:
            result['gained_targets'] += 1
            result['gained_bp'] += delta
        elif delta < 0:
            result['lost_targets'] += 1
            result['lost_bp'] -= delta

    e040 = EXP / 'E040-taxonomy-and-native-references'
    summary = read(e040 / 'comparison-review.json')
    headroom = read(e040 / 'E009-headroom.json', summary['E009_headroom'])
    table = bound_bytes(e040 / 'E009-headroom-targets.tsv', headroom['per_target'])
    rows = list(csv.DictReader(table.decode().splitlines(), delimiter='\t'))
    assert len({r['genome'] for r in rows}) == len(rows) == headroom['target_count']
    anchor_bp = [int(r['anchor_recovered_bp']) for r in rows]
    native_bp = [int(r['semibin_recovered_bp']) for r in rows]
    pairs = list(zip(anchor_bp, native_bp, strict=True))
    return dict(oral_focal=dict(targets=checks[0], absent=checks[0]-checks[1], underfilled=checks[2],
                                underfilled_best_fraction=[min(underfilled), median(underfilled), max(underfilled)],
                                adequate_and_selected=adequate),
                oral_fragmented=dict(overlap=len(own & native), only_E042=len(own-native),
                                     only_SemiBin2=len(native-own)), paired_changes=churn,
                e009_whole_winner_envelope=dict(anchor_bp=sum(anchor_bp), native_bp=sum(native_bp),
                    native_better_targets=sum(b > a for a, b in pairs),
                    per_target_maximum_bp=sum(max(a, b) for a, b in pairs)))


def main():
    """Write compact reproducible summaries for the three distinct information modes."""
    old = read(EXP / 'E032-biological-candidate-selection/comparison-review.json')
    new = read(EXP / 'E042-whole-anchor-completion/comparison-review.json')
    results = {unit: audit(unit, old['raw_reviews'][unit], row['raw_review']) for unit, row in new['modes'].items()}
    print(json.dumps(dict(results=results, opportunity=opportunity(new), inputs=files), indent=2))


if __name__ == '__main__':
    main()

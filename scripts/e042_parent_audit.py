"""Trace credited sequence losses through the retained complete E032 parents."""
import argparse
from collections import Counter
from pathlib import Path
import sys

import dl_binner as _owned_product

sys.path.insert(0, str(Path(__file__).resolve().parent))
from e041_review import E032, OLD, UNITS, target_rows
from e022_review import admission_contract
from e024_coverage import binding, write
from e039_cached import read


def metric_rows(arm, unit):
    """Use the conservative sequence or provided-origin paired review rows."""
    kind = 'conservative_sequence' if unit.startswith('E009') else 'provided_origin'
    return ({r['genome']:r for r in target_rows(arm, unit)},
            {r['bin_id']:r for r in arm['secondary'][kind]['bins']})


def destinations(original, candidate):
    """Resolve each original bin to one exact result without loss or splitting."""
    if original['ids'] != candidate['ids'] or original['valid'] != candidate['valid']:
        raise ValueError('The complete contig or eligibility axes differ')
    mapping = {}
    for old_label, new_label in zip(original['assignment'], candidate['assignment'], strict=True):
        if old_label >= 0:
            if new_label < 0 or mapping.setdefault(old_label, new_label) != new_label:
                raise ValueError('An old assigned contig or whole bin was lost')
    return mapping


def diagnose(base, review):
    """Check atomicity independently and diagnose losses without scoring a new output."""
    admission = admission_contract(base/'admission.json')
    if admission.get('experiment') != 'e042':
        raise ValueError('E042 review scope required')
    pair = read(review/'comparison-review.json')
    e032 = read(E032/'comparison-review.json')
    out = {}
    for unit in UNITS:
        before = OLD/('review-'+unit)/'review.json'
        after = review/('review-'+unit)/'review.json'
        if (binding(before) != e032['raw_reviews'][unit]
                or binding(after) != pair['modes'][unit]['raw_review']):
            raise ValueError('Closed raw review changed')
        parent = OLD/'verified-all/work'/unit/'select/result/post-partition.json'
        current = base/'restored/work'/unit/'selection/post-partition.json'
        old, new = [read(p)['arms']['post'] for p in (before, after)]
        if new['partition'] != binding(current) or old['partition'] != binding(parent):
            raise ValueError('Mismatched reviewed partition and complete axes')
        by_parent = destinations(read(parent), read(current))
        a, ac = metric_rows(old, unit)
        b, bc = metric_rows(new, unit)
        losses, reasons = [], Counter()
        for g, origin in a.items():
            difference = b[g]['recovered_bp']-origin['recovered_bp']
            if difference >= 0:
                continue
            old_bin = origin['best_bin']
            new_bin = by_parent[old_bin]
            x, y = ac[old_bin], bc[new_bin]
            if x['dominant_origin'] != g:
                raise ValueError('Original R95 winning bin has a different dominant target')
            if y['confirmed_purity'] >= .95 and y['dominant_origin'] == g:
                raise ValueError('Atomic retained parent still passes purity despite reported loss')
            reason = ('same_target_below_purity' if y['dominant_origin'] == g
                      else 'different_dominant_origin')
            reasons[reason] += 1
            names = ('dominant_origin','bp','confirmed_purity','completeness',
                     'confirmed_other_origin_bp','unconfirmed_bp')
            losses.append(dict(genome=g, delta_R95_bp=difference, reason=reason,
                before=dict(bin_id=old_bin, **{k:x[k] for k in names}),
                retained_parent_destination=dict(bin_id=new_bin,**{k:y[k] for k in names})))
        losses.sort(key=lambda r:(r['delta_R95_bp'],r['genome']))
        if len(losses) != pair['modes'][unit]['paired']['losses']:
            raise ValueError('Paired losses and retained-parent audit disagree')
        out[unit] = dict(atomic_parents=len(by_parent), losses=losses, reasons=dict(reasons),
                         lost_T90_targets=pair['modes'][unit]['paired']['lost_T90'],
                         source_partitions=dict(E032=binding(parent),E042=binding(current)))
    return dict(status='PASS',scope='post-outcome diagnosis of existing conservative/provided-origin reviews',
                no_refit_or_rescore=True, examined_native_assembly_and_eligibility=True, modes=out)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, required=True)
    parser.add_argument('--review', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    write(args.output, diagnose(args.base, args.review))

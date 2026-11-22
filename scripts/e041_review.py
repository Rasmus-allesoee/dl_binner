#!/usr/bin/env python3
"""Evaluate newly delivered E041 outputs with the unchanged, admitted truth readers."""
import argparse
from collections import Counter
import csv
from pathlib import Path
from statistics import median
import sys

import dl_binner as _owned_product

sys.path.insert(0, str(Path(__file__).absolute().parent))
from cached_completion_scope import E041, SCOPES
from e024_control import verify_seal
from e024_coverage import binding, write
from e040_evaluate import metric
from e040_pairs import paired
from e041_cached import EXP, ROOT, UNITS, read

E032 = ROOT/'experiments/E032-biological-candidate-selection'
OLD = ROOT/'artifacts/e032-biological-candidate-selection/inspection'


def contract(base, staged, unit, role, features, comparison):
    """Bind full axes, the received partition/seal, unchanged parent and exact export."""
    from dl_binner.information.export import validate_partition
    from dl_binner.multiview.views import load
    from e014_review import manifest_bindings
    from e022_review import admission_contract

    adm = admission_contract(base/'admission.json')
    scope = SCOPES[adm.get('experiment', 'e041')]
    if role != 'student' or unit not in UNITS or comparison != scope.key.upper():
        raise ValueError('Only the newly admitted cached post result may be evaluated')
    if not adm['exact_source_schedule_axes_verified']:
        raise ValueError('Native scientific source and axes not verified')
    inventory = read(base/'inventory.json')['all_work_members']
    folder = staged/'work'/unit
    group = folder/'selection'
    proof = read(folder/'audit.json')
    seal = verify_seal(group)
    if unit.startswith('oral'):
        # The feature bytes already passed the native checks. Avoid
        # materializing TNF and per-sequence hashes for a truth-only reader.
        import numpy as np
        meta = read(features.with_suffix('.json'))
        names = ('ids','lengths','eligible','depth','exclusion_reason')
        with np.load(features,allow_pickle=False) as arrays:
            data = {field:arrays[field] for field in names}
        if data['depth'].shape != (len(data['ids']),len(meta['samples'])):
            raise ValueError('Exact Oral depth/scoring axes differ')
    else:
        data, meta = load(features)
    axis = dict(rows=len(data['ids']), bp=int(data['lengths'].sum()),
                eligible=int(data['eligible'].sum()), samples=meta['samples'])
    expected = read(E032/'reuse-lock.json')['axes'][unit]
    frozen = read(E032/'comparison-review.json')['modes'][unit]['arms']['post']
    if (proof['status'] != 'PASS' or not proof['exact_alternatives_and_decisions']
            or proof['truth_accessed'] or seal['truth_accessed'] or proof['axis'] != axis
            or seal['axis'] != axis or axis != expected or not seal['unchanged_learning']
            or seal['inputs'] != proof['inputs'] or seal['inputs']['features'] != binding(features)
            or seal['inputs']['feature_metadata'] != binding(features.with_suffix('.json'))
            or seal['inputs']['E032_post'] != frozen['partition']
            or seal['policy'] != read(scope.experiment/'policy.json')):
        raise ValueError('Retained learning, exact output actions, or E032 parent differs')
    for file in (folder/'audit.json', group/'done.json', group/'post-partition.json'):
        if binding(file) != inventory[str(file.relative_to(staged/'work'))]:
            raise ValueError('Returned E041 science member differs')
    validate_partition(data, group/'post-partition.json', features)
    manifest_bindings(read(group/'export/post/manifest.json'),unit+'/selection/export/post',inventory)
    return data, meta, group, group/'export', ['post'], dict(status='PASS', axes=axis,
        original_learning_and_parent_verified=True, exact_native_candidate_audit=True,
        archive_admission=binding(base/'admission.json'), original_Mac_portability_tolerance_unchanged=True)


def unit_review(base, unit, output, scope=E041):
    """Run just the frozen new-output scorer, with no selector or baseline recomputation."""
    import e031_review
    import e017_review
    from e039_oral_resume_review import streamed_export
    cfg = read(OLD/'local-review-inputs.json')
    marker = cfg['E009_marker_clean' if unit.startswith('E009') else 'oral_marker_clean']
    old_contract, old_export = e031_review.contract, e017_review.export_contract
    try:
        e031_review.contract = contract
        if unit.startswith('oral'):
            e017_review.export_contract = streamed_export
        return e031_review.review(base, base/'restored', unit, 'student',
                                   ROOT/cfg['features'][unit], scope.key.upper(), ROOT/marker,
                                   ROOT/cfg['truth_root'], output)
    finally:
        e031_review.contract = old_contract
        e017_review.export_contract = old_export


def target_rows(arm, unit, masked=False):
    """Use exact recovered counts and reconcile the older E009 textual bin IDs."""
    if not unit.startswith('E009'):
        return arm['evaluation']['known_shared_mask' if masked else 'origin']['recovery']
    return [dict(r, best_bin=int(r['best_bin'].rsplit('_',1)[1])-1 if r['best_bin'] else None)
            for r in arm['grouping']['recovery']]


def t90(rows, labels):
    """Split genuine new recovery from changes in the best bin's contig count."""
    counts = Counter(n for n in labels if n >= 0)
    one, multi = set(), set()
    for row in rows:
        if 10*row['recovered_bp'] >= 9*row['reference_bp']:
            (one if counts[row['best_bin']] == 1 else multi).add(row['genome'])
    return one, multi


def quality(arm, folder):
    """Summarize each independently saved per-bin quality table and all tier counts."""
    values = {}
    for name, table in arm['secondary'].items():
        bins = table['bins']
        summary = {}
        for field in ('completeness', 'impurity_upper_bound', 'confirmed_other_origin_fraction'):
            observed = [r[field] for r in bins if r[field] is not None]
            summary[field] = dict(median=median(observed) if observed else None, bins=len(observed))
        values[name] = dict(bin_count=len(bins), counts=table['counts'], medians=summary,
                            table=binding(folder/f'bin-quality-post-{name}.tsv'))
    return values


def paired_modes(base, output, identifier='E041'):
    """Summarize only closed new target outcomes against the byte-bound E032 rows."""
    baseline = read(E032/'comparison-review.json')
    anchor = read(ROOT/'experiments/E031-bootstrap-preserving-learning/learning-review.json')
    anchor = anchor['primary_integer_metrics']['E023']['E009-GLM']
    modes, rows = {}, []
    for unit in UNITS:
        target = output/('review-'+unit)
        old_part = OLD/'verified-all/work'/unit/'select/result/post-partition.json'
        old_review = OLD/('review-'+unit)/'review.json'
        new_part = base/'restored/work'/unit/'selection/post-partition.json'
        if (binding(old_part) != baseline['modes'][unit]['arms']['post']['partition']
                or binding(old_review) != baseline['raw_reviews'][unit]):
            raise ValueError('Original E032 science or review changed')
        original, updated = read(old_part), read(new_part)
        if original['ids'] != updated['ids'] or original['valid'] != updated['valid']:
            raise ValueError('Paired full contig or eligibility axis differs')
        prior, new = read(old_review)['arms']['post'], read(target/'review.json')['arms']['post']
        a, b = target_rows(prior,unit), target_rows(new,unit)
        ab, bb = original['assignment'], updated['assignment']
        old_one, old_many = t90(a, ab)
        new_one, new_many = t90(b, bb)
        compare_ = paired(a,b,Counter(ab),Counter(bb))
        new_recovered_multi = new_many-(old_one|old_many)
        info = dict(before=metric(a,ab), after=metric(b,bb), paired=compare_,
                    newly_recovered_multi_T90=sorted(new_recovered_multi),
                    old_intact_now_multicontig=sorted(old_one & new_many),
                    lost_old_singleton_T90=sorted(old_one-(new_one|new_many)),
                    quality=quality(new,target), full_DNA=new['export_contract'],
                    generation=binding(new_part.parent/'generation.json'),
                    raw_review=binding(target/'review.json'))
        if unit.startswith('oral'):
            x, y = target_rows(prior,unit,True), target_rows(new,unit,True)
            info['known_shared'] = dict(before=metric(x,ab),after=metric(y,bb),paired=paired(x,y))
        modes[unit] = info
        before = {r['genome']:r for r in a}
        for row in b:
            genome = row['genome']
            x, y = before[genome]['recovered_bp'], row['recovered_bp']
            rows.append(dict(unit=unit, genome=genome, reference_bp=row['reference_bp'],
                represented_bp=row['assembly_confirmed_bp'], E032_confirmed_bp=x, delta_confirmed_bp=y-x,
                newly_recovered_multicontig_T90=genome in new_recovered_multi,
                **{identifier+'_confirmed_bp': y}))
    return modes, rows, anchor


def compare(base, output):
    """Apply E041's unchanged predeclared development criteria."""
    modes, rows, anchor = paired_modes(base, output)
    glm = modes['E009-GLM']['after']
    gates = dict(all_no_R95_or_T90_decline=all(
                      all(v['after'][k]>=v['before'][k] for k in ('weighted_R95','target_T90','multi_contig_T90'))
                      and not v['lost_old_singleton_T90'] for v in modes.values()),
                 oral_known_shared_nonnegative=modes['oral-noGLM']['known_shared']['paired']['delta_reference_bp'] >= 0,
                 two_genuine_new_fragmented_targets=any(len(v['newly_recovered_multi_T90'])>=2 for v in modes.values()),
                 stronger_GLM_anchor=glm['recovered_bp']>=anchor['recovered_bp']
                     and glm['provided_reference_bp']==anchor['reference_bp']
                     and glm['multi_contig_T90']>=anchor['target_90'])
    gain = any(v['paired']['delta_reference_bp']>0 or v['newly_recovered_multi_T90'] for v in modes.values())
    disposition = 'KEEP_PROVISIONALLY' if all(gates.values()) else 'MODIFY' if gain else 'DEFER_EXACT_RULE'
    table = output/'targets.tsv'
    with table.open('x') as stream:
        writer = csv.DictWriter(stream,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    value = dict(status='COMPLETE', frozen_disposition=disposition, criteria=gates, modes=modes,
                 E031_E023_GLM_anchor=anchor, target_table=binding(table),
                 E009_N_quarantine_percent=3.3034, retained_baseline_rescored=False,
                 formal_MIMAG_or_RNA_checks=False)
    write(output/'comparison-review.json', value)
    return value


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--base',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--unit',choices=UNITS)
    p.add_argument('--experiment', choices=SCOPES, default=E041.key)
    a = p.parse_args()
    if a.unit:
        unit_review(a.base.absolute(), a.unit, a.output.absolute()/('review-'+a.unit), SCOPES[a.experiment])
    elif a.experiment == E041.key:
        compare(a.base.absolute(), a.output.absolute())
    else:
        p.error('Use e042_review.py to finalize E042')

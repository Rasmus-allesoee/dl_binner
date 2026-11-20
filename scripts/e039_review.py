#!/usr/bin/env python3
"""Score only the verified new E039 partitions with the unchanged evaluators."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

import dl_binner as _owned_product
sys.path.insert(0,str(Path(__file__).absolute().parent))
from e039_cached import EXP, ROOT, UNITS, read
from e024_coverage import binding, write
from e038_summarize import arm_summary, frozen


def contract(base, staged, unit, role, features, comparison, engineering=False):
    """Admit the exact full-pool and output geometry before the truth reader."""
    from e014_review import manifest_bindings
    from e022_review import admission_contract
    from e024_control import verify_seal
    from dl_binner.information.export import validate_partition
    from dl_binner.multiview.views import load
    from dl_binner.selection.reassignment import POLICY
    base,staged=Path(base),Path(staged)
    adm=admission_contract(base/'admission.json')
    if unit not in UNITS or role!='student' or comparison!='learning' or engineering:
        raise ValueError('New E039 post output only')
    inv=read(base/'inventory.json')['all_work_members']
    d=staged/'work'/unit
    group=d/'selection'
    proof, check=read(d/'audit.json'),verify_seal(group)
    data,meta=load(features)
    axis=dict(rows=len(data['ids']),bp=int(data['lengths'].sum()),eligible=int(data['eligible'].sum()),samples=meta['samples'])
    expected=read(ROOT/'experiments/E032-biological-candidate-selection/reuse-lock.json')['axes'][unit]
    if (axis!=expected or not adm['exact_source_schedule_axes_verified'] or proof['status']!='PASS'
            or proof['axes']!=axis or check['axes']!=axis or check['policy']!=POLICY
            or check['truth_accessed'] or binding(features) not in check['inputs'].values()):
        raise ValueError('Exact E039 source and evidence axes not admitted')
    for f in [d/'audit.json',group/'done.json',group/'post-partition.json']:
        if binding(f)!=inv[str(f.relative_to(staged/'work'))]:
            raise ValueError('Changed E039 output')
    validate_partition(data,group/'post-partition.json',features)
    manifest_bindings(read(group/'export/post/manifest.json'),unit+'/selection/export/post',inv)
    return data,meta,group,group/'export',['post'],dict(status='PASS',axes=axis,core_count=check['anchors'],
        movements=check['reasons'],native_numeric_audit_verified=True,independent_archive_admission=adm,
        original_Mac_portability_tolerance_unchanged=True,local_model_inference=False)


def review(base, unit, features, marker, truth, output):
    """Reuse frozen evaluator and preserve published alternatives unchanged."""
    import e031_review
    prior=e031_review.contract
    try:
        e031_review.contract=contract
        value=e031_review.review(base,base/'restored',unit,'student',features,'learning',marker,truth,output)
    finally:
        e031_review.contract=prior
    arm=value['arms']['post']
    part=read(base/'restored/work'/unit/'selection/post-partition.json')
    if unit.startswith('E009'):
        summary,_=arm_summary(arm,part)
    else:
        primary=arm['evaluation']['origin']
        r=primary['recovery']
        summary=dict(primary=primary['recovery_summary'],
                     known_shared_sensitivity=arm['evaluation']['known_shared_mask']['recovery_summary'],
                     full_DNA=arm['export_contract'],reported_bin_populations=arm['grouping'],
                     represented_confirmed_bp=sum(t['assembly_confirmed_bp'] for t in r),
                     recovered_bp=sum(t['recovered_bp'] for t in r))
        summary['assembly_conditional_R95']=summary['recovered_bp']/summary['represented_confirmed_bp']
        count=Counter(a for a in part['assignment'] if a>=0)
        summary['multi_contig_T90']=sum(t['recovered_bp']*10>=t['reference_bp']*9 and count[t['best_bin']]>1 for t in r)
        summary['singleton_T90']=summary['primary']['at_least_90_percent']-summary['multi_contig_T90']
    source='536cf39'
    baseline=frozen(ROOT/'experiments/E032-biological-candidate-selection/comparison-review.json',source)
    report=dict(unit=unit,new=summary,retained_E032=baseline['modes'][unit]['arms']['post'],
                original_bases_and_outputs_never_rescored=True,movements=value['contract']['movements'],
                protected_core_contigs=value['contract']['core_count'],review=binding(output/'review.json'))
    write(output/'summary.json',report)
    return report


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ['base','features','marker','truth','output']:cli.add_argument('--'+name,type=Path,required=True)
    cli.add_argument('--unit',choices=UNITS,required=True)
    a=cli.parse_args()
    review(a.base,a.unit,a.features,a.marker,a.truth,a.output)

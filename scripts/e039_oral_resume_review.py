#!/usr/bin/env python3
"""Resume the sealed E039 Oral review with streamed assignments and less RAM."""
import argparse
from collections import Counter
import csv
from functools import partial
from pathlib import Path
import shutil
import sys

import dl_binner as _owned_product
sys.path.insert(0,str(Path(__file__).absolute().parent))
from e024_control import verify_seal
from e024_coverage import binding, write
from e039_cached import ROOT, read


def compact_contract(base, staged, unit, role, features, comparison, engineering=False):
    """Prove the retained feature bytes and only load arrays used by the evaluator."""
    import numpy as np
    from e014_review import manifest_bindings
    from e022_review import admission_contract
    from dl_binner.information.export import validate_partition
    from dl_binner.selection.reassignment import POLICY

    if (unit,role,comparison,engineering)!=('oral-noGLM','student','learning',False):
        raise ValueError('Compact continuation is limited to the single admitted Oral output')
    base,staged=Path(base),Path(staged)
    adm=admission_contract(base/'admission.json')
    inv=read(base/'inventory.json')['all_work_members']
    d=staged/'work'/unit
    out=d/'selection'
    check=verify_seal(out)
    audit=read(d/'audit.json')
    released=read(staged/'evidence/gates/before.json')
    lock=read(ROOT/'experiments/E032-biological-candidate-selection/reuse-lock.json')
    expected=lock['axes'][unit]
    native=next(n for n in lock['external_files'] if n.endswith('/rebound/features.npz'))
    meta_path=features.with_suffix('.json')
    if (binding(features)!=released['external'][native] or binding(meta_path)!=released['external'][native[:-4]+'.json']
            or check['axes']!=expected or check['policy']!=POLICY or check['truth_accessed'] is not False
            or audit['status']!='PASS' or audit['axes']!=expected or not adm['exact_source_schedule_axes_verified']):
        raise ValueError('Admitted source, DNA or policy differs')
    meta=read(meta_path)
    names=['ids','lengths','eligible','depth','exclusion_reason']
    with np.load(features,allow_pickle=False) as load:
        data={k:load[k] for k in names}
    axis=dict(rows=len(data['ids']),bp=int(data['lengths'].sum()),eligible=int(data['eligible'].sum()),samples=meta['samples'])
    if axis!=expected or data['depth'].shape!=(axis['rows'],len(axis['samples'])):
        raise ValueError('Original complete feature/sample axes differ')
    for f in [d/'audit.json',out/'done.json',out/'post-partition.json']:
        if binding(f)!=inv[str(f.relative_to(staged/'work'))]:
            raise ValueError('Returned member changed')
    validate_partition(data,out/'post-partition.json',features)
    manifest_bindings(read(out/'export/post/manifest.json'),unit+'/selection/export/post',inv)
    return data,meta,out,out/'export',['post'],dict(status='PASS',axes=axis,core_count=check['anchors'],
        movements=check['reasons'],native_numeric_audit_verified=True,independent_archive_admission=adm,
        original_Mac_portability_tolerance_unchanged=True,local_model_inference=False,
        compact_proven_feature_members=names)


def streamed_export(part,data,folder):
    """Use the identical expected rows as E017, without a massive intermediate list."""
    m=read(folder/'manifest.json')
    rows=len(part['ids'])
    totals={k:dict(contigs=0,bp=0) for k in ('assigned','unassigned','excluded')}
    path=folder/'assignments.tsv'
    if binding(path)!=m['files']['assignments.tsv']:
        raise ValueError('Archived assignment checksum differs')
    with path.open() as handle:
        header=handle.readline().rstrip('\n').split('\t')
        if header!=['contig_id','length','bin_id','status','reason']:
            raise ValueError('Archived assignment schema differs')
        for i,row in enumerate(csv.reader(handle, delimiter='\t')):
            if i>=rows:
                raise ValueError('Extra archived assignment row')
            q=part['ids'][i]
            n=int(data['lengths'][i])
            b=part['assignment'][i]
            status='excluded' if not data['eligible'][i] else 'assigned' if b>=0 else 'unassigned'
            reason=str(data['exclusion_reason'][i]) if status=='excluded' else '' if b>=0 else part['reason'][i]
            if row!=[q,str(n),f'bin_{b+1:06d}' if b>=0 else '',status,reason]:
                raise ValueError('Full archived DNA axis/reason differs')
            totals[status]['contigs']+=1
            totals[status]['bp']+=n
    if (sum(x['contigs'] for x in totals.values())!=rows or rows!=m['contigs']
            or m['bp']!=int(data['lengths'].sum()) or totals!=m['populations']):
        raise ValueError('Archived DNA totals differ')
    return None,dict(contigs=rows,bp=m['bp'],populations=totals,full_DNA_manifest=m['includes_full_DNA'])


def retained_primary(prior, features, truth, partition, output, exit_receipt):
    """Admit the complete already computed two-mode oracle output before reusing it."""
    proof=read(exit_receipt)
    arg=proof['command']
    if (proof['exit_code']==0 or 'disk reserve violated' not in proof['stop_reason']
            or arg[arg.index('--unit')+1]!='oral-noGLM'
            or Path(arg[arg.index('--features')+1])!=features
            or Path(arg[arg.index('--truth')+1])!=truth
            or Path(arg[arg.index('--base')+1])/'restored/work/oral-noGLM/selection/post-partition.json'!=partition):
        raise ValueError('Incomplete original review binding')
    native_manifest=read(partition.parent/'export/post/manifest.json')
    manifest=read(truth/'manifest.json')
    result=read(prior)
    if (set(result)!= {'origin','known_shared_mask'} or len(manifest['targets'])!=799
            or binding(truth/'rows.jsonl.gz')!={k:manifest['rows'][k] for k in ('bytes','sha256')}
            or native_manifest['partition_sha256']!=binding(partition)['sha256']):
        raise ValueError('Retained primary input/output axes differ')
    for v in result.values():
        rows=v['recovery'];meta=v['recovery_summary']
        if ({r['genome']:r['reference_bp'] for r in rows}!=manifest['targets']
                or len(rows)!=799 or meta['reference_bp']!=2083072211 or meta['targets']!=799
                or any(not 0<=t['recovered_bp']<=t['assembly_confirmed_bp']<=t['reference_bp'] for t in rows)
                or sum(t['recovered_bp'] for t in rows)/meta['reference_bp']!=meta['bp_weighted_R95']
                or sum(t['whole_reference_R95']>=.9 for t in rows)!=meta['at_least_90_percent']
                or sum(t['whole_reference_R95']>=.5 for t in rows)!=meta['at_least_50_percent']
                or v['accounting']['contigs']!=native_manifest['contigs']
                or v['accounting']['bp']!=native_manifest['bp']
                or sum(v['bin_DNA_bp'].values())!=native_manifest['populations']['assigned']['bp']):
            raise ValueError('Retained primary reference/assignment/accounting differs')
    output.mkdir()
    shutil.copyfile(prior,output/'evaluation.json')
    if binding(prior)!=binding(output/'evaluation.json'):
        raise ValueError('Copied complete primary did not preserve exact bytes')
    write(output/'verified-reuse.json',dict(status='PASS',evaluation=binding(prior),prior_exit=binding(exit_receipt),
         partition=binding(partition),truth=binding(truth/'manifest.json'),both_primary_modes_closed=True))
    return result


def review(base, features, marker, truth, out, prior, exit_receipt):
    """Run unchanged diagnostic math with the completed primary and streamed reader."""
    import e039_review
    import e017_review
    import e014_oral_truth
    funcs=e039_review.contract,e017_review.export_contract,e014_oral_truth.evaluate
    try:
        e039_review.contract=compact_contract
        e017_review.export_contract=streamed_export
        e014_oral_truth.evaluate=partial(retained_primary,prior,features,exit_receipt=exit_receipt)
        return e039_review.review(base,'oral-noGLM',features,marker,truth,out)
    finally:
        e039_review.contract,e017_review.export_contract,e014_oral_truth.evaluate=funcs


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ['base','features','marker','truth','out','prior','exit-receipt']:
        cli.add_argument('--'+name,type=Path,required=True)
    a=cli.parse_args()
    review(a.base,a.features,a.marker,a.truth,a.out,a.prior,a.exit_receipt)

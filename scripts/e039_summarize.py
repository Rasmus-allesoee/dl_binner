#!/usr/bin/env python3
"""Summarize new E039 reviews against already accepted, never rescored outputs."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).absolute().parent))
from e024_coverage import binding, write
from e039_cached import EXP, ROOT, UNITS, read

OLD='artifacts/e032-biological-candidate-selection/inspection'
E032=ROOT/'experiments/E032-biological-candidate-selection'


def recovery(arm, unit):
    """Use the declared per-community truth semantics for target rows."""
    return arm['grouping']['recovery'] if unit.startswith('E009') else arm['evaluation']['origin']['recovery']


def bin_origin(arm, unit):
    """Map each old bin ID to its dominant source solely for move diagnostics."""
    if unit.startswith('E009'):
        return {int(b['bin_id'].rsplit('_',1)[1])-1:b['dominant_genome'] for b in arm['grouping']['bins']}
    return {b['bin']:b['dominant_source'] for b in arm['grouping']['bins']}


def accountability(base, unit, original, old, truth):
    """Account for moves by full bp, confirmed old dominant origins and ambiguity.

    Each row is evaluated after grouping. Partial or mixed attribution stays
    explicit, so a contig's majority label is never treated as unique proof.
    """
    folder=base/'restored/work'/unit/'selection'
    moves=read(folder/'moves.json')
    post=read(folder/'post-partition.json')
    ids=post['ids']
    if ids!=original['ids'] or post['valid']!=original['valid']:
        raise ValueError('Old and new committed full axes differ')
    destinations=bin_origin(old,unit)
    table=defaultdict(Counter)
    selected={}
    for r in moves:
        i=r['row']
        if original['assignment'][i]!=r['source']:
            raise ValueError('Move source differs from accepted E032 post')
        after=post['assignment'][i]
        is_move=r['decision'] in ('released','reassigned','recruited')
        if after!=(r['destination'] if is_move else r['source']):
            raise ValueError('Move disposition differs from emitted membership')
        if is_move:
            selected[i]=r
    if len(selected)!=sum(x!=y for x,y in zip(post['assignment'],original['assignment'])):
        raise ValueError('Unaccounted emitted membership changes')
    if unit.startswith('E009'):
        from e012_marker_audit import verify_truth
        scope=verify_truth(read(ROOT/'experiments/E013-marker-quality/review-lock.json'))
        admitted=read(scope/'truth.json')
        if ids!=admitted['ordered_contig_ids']:
            raise ValueError('E009 v2 contig axis drift')
        queries=((i,admitted['contigs'][ids[i]]) for i in selected)
        for i,row in queries:
            r=selected[i]
            summaries(table,r,row['length'],row['confirmed_query_bp'],destinations)
    else:
        checked=read(truth/'manifest.json')
        if binding(truth/'rows.jsonl.gz')!={k:checked['rows'][k] for k in ('bytes','sha256')}:
            raise ValueError('Oral provided-origin row file drift')
        with gzip.open(truth/'rows.jsonl.gz','rt') as rows:
            n=0
            for i, line in enumerate(rows):
                n=i+1
                if i in selected:
                    q= json.loads(line)
                    if q['id']!=ids[i]:
                        raise ValueError('Oral origin contig axis drift')
                    summaries(table,selected[i],q['length'],{q['genome']:q['length']-q['quarantined_bp']},destinations)
            if n!=len(ids):
                raise ValueError('Oral provided-origin row count differs')
    return dict(moved_population={k:dict(v) for k,v in table.items()},
                truth_role='Diagnostic confirmed query bp for E009; provided-origin minus quarantined bp for Oral.',
                exact_row_move_accounting=True, dominant_origins_are_not_genome_membership_truth=True)


def summaries(table,r,bp,counts,bins):
    """Keep old-source, old-destination, other and unconfirmed query DNA separate."""
    home, dest=bins.get(r['source']),bins.get(r['destination'])
    a,b=counts.get(home,0),counts.get(dest,0)
    same=a if home==dest else 0
    known=sum(counts.values())
    table[r['decision']].update(rows=1,bp=bp,old_source_only_bp=a-same,
       old_destination_only_bp=b-same,same_dominant_origin_bp=same,other_confirmed_bp=known-a-b+same,
       unresolved_bp=bp-known,short_lt_1000_bp=bp if bp<1000 else 0)


def summarize(base, truth, output):
    """Bind the previous raw reviews and reapply the single prospective rule."""
    old_summary=read(E032/'comparison-review.json')
    old_trace=read(E032/'trace-audit-reviewed.json')
    anchor=read(ROOT/'experiments/E031-bootstrap-preserving-learning/learning-review.json')['primary_integer_metrics']['E023']['E009-GLM']
    meta=read(ROOT/'experiments/E038-indexed-taxonomy/comparison-review.json')
    output.mkdir()
    target_rows=[]
    modes={}
    for unit in UNITS:
        folder=base/('review-'+unit)
        retained=ROOT/OLD/('review-'+unit)/'review.json'
        if binding(retained)!=old_summary['raw_reviews'][unit]:
            raise ValueError('Retained E032 evaluated artifact differs')
        old=read(retained)['arms']['post']
        review=read(folder/'review.json')
        summary=read(folder/'summary.json')
        part=ROOT/OLD/'verified-all/work'/unit/'select/result/post-partition.json'
        if binding(part)!=old_summary['modes'][unit]['arms']['post']['partition']:
            raise ValueError('Retained E032 partition differs')
        stats=accountability(base,unit,read(part),old,truth)
        before,after=summary['retained_E032']['primary'],summary['new']['primary']
        old_multi=before['at_least_90_percent']-old_trace['modes'][unit]['T90_single_contig']
        new_multi=summary['new']['multi_contig_T90']
        delta=after['bp_weighted_R95']-before['bp_weighted_R95']
        history={t['genome']:t for t in recovery(old,unit)}
        changed=Counter()
        for q in recovery(review['arms']['post'],unit):
            prior=history[q['genome']]
            if any(prior[k]!=q[k] for k in ['reference_bp','assembly_confirmed_bp']):
                raise ValueError('Matched full reference/represented denominator drift')
            diff=q['recovered_bp']-prior['recovered_bp']
            changed.update(gained=int(diff>0),lost=int(diff<0),unchanged=int(diff==0),
                           bp_gained=max(0,diff),bp_lost=max(0,-diff))
            target_rows.append(dict(unit=unit,genome=q['genome'],full_reference_bp=q['reference_bp'],
                                    represented_bp=q['assembly_confirmed_bp'],old_E032_bp=prior['recovered_bp'],
                                    new_E039_bp=q['recovered_bp'],delta_bp=diff))
        modes[unit]=dict(E032=before,E039=after,delta_R95_fraction=delta,
            E032_multi_contig_T90=old_multi,E039_multi_contig_T90=new_multi,
            delta_multi_contig_T90=new_multi-old_multi,
            E039_singleton_T90=summary['new']['singleton_T90'],
            E039_conditional_R95=summary['new']['assembly_conditional_R95'],
            E039_represented_bp=summary['new']['represented_confirmed_bp'],
            E039_known_shared=summary['new'].get('known_shared_sensitivity'),
            DNA_accounting=summary['new']['full_DNA'],
            protected_anchors=summary['protected_core_contigs'],proposal_reasons=summary['movements'],
            paired_targets=dict(changed),move_diagnostics=stats,complete_review=binding(folder/'review.json'))
    glm=modes['E009-GLM']
    gate=all(v['delta_R95_fraction']>=0 and v['delta_multi_contig_T90']>=0 for v in modes.values())
    anchored=glm['E039']['bp_weighted_R95']>=anchor['recovered_bp']/anchor['reference_bp'] and glm['E039_multi_contig_T90']>=anchor['target_90']
    practical=any(v['delta_R95_fraction']>=.005 or v['delta_multi_contig_T90']>=2 for v in modes.values())
    any_gain=any(v['delta_R95_fraction']>0 or v['delta_multi_contig_T90']>0 for v in modes.values())
    disposition='KEEP_PROVISIONALLY' if gate and anchored and practical else 'MODIFY' if any_gain else 'DEFER_EXACT_RULE'
    table=output/'targets.tsv'
    with table.open('x') as handle:
        writer=csv.DictWriter(handle,fieldnames=list(target_rows[0]),delimiter='\t',lineterminator='\n')
        writer.writeheader()
        writer.writerows(target_rows)
    result=dict(status='COMPLETED_REVIEWS',modes=modes,frozen_disposition=disposition,
        keep_checks=dict(no_matched_loss=gate,meets_strong_GLM_anchor=anchored,practical_gain=practical),
        E031_E023_GLM=anchor,E038_GLM=meta['arms']['post']['primary'],E023=meta['original_E023'],
        MetaBAT2_E009=meta['retained_MetaBAT2'],targets=binding(table),denominators_preserved=True,
        E009_N_quarantine_percent=3.3034,all_baselines_reused_never_rescored=True)
    write(output/'comparison.json',result)
    return result


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ['base','truth','output']:cli.add_argument('--'+name,type=Path,required=True)
    a=cli.parse_args()
    summarize(a.base,a.truth,a.output)

#!/usr/bin/env python3
"""Qualify the resource-only native correction on retained real tiny query DNA.

No training or community inference occurs. Consume the accepted synthetic
reference and original tiny classifier, run only the new 40 GiB classifier, and
compare actual raw/completed annotations and native queryDB readback. This tiny
equality is not a guarantee of full-corpus automatic split/k invariance.
"""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).absolute().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from e024_coverage import binding,write


def run(binary,original,output,finish=False):
    """Emit exact tiny semantic, unchanged-source and real query-reader evidence."""
    import numpy as np
    from dl_binner.taxonomy import classifier
    from e037_classify import classify
    from e037_native_budget import memory_policy,options
    from e037_pilot_reuse import querydb_readback
    original,output=Path(original),Path(output)
    if not finish:output.mkdir(parents=True,exist_ok=False)
    elif (output/'completed.json').exists():raise ValueError('Completed tiny gate cannot be replayed')
    plan=json.loads((original/'candidate/plan.json').read_text());e=plan['units']['E009-noGLM']
    old=original/'query-reuse-native';db=original/'reference-lifecycle/serial/database.json'
    prior=json.loads((old/'completed.json').read_text())
    if prior['status']!='PASS' or not prior['engineering'] or prior['options']!=classifier.OPTIONS:
        raise ValueError('Passed original native tiny comparator required')
    source=Path(classifier.__file__);before=binding(source);original_options=list(classifier.OPTIONS)
    if not finish:
        with memory_policy():
            classify(binary,db,e['fasta'],e['features'],original/'query-cache',output/'classified',engineering=True)
    new=output/'classified'
    closed=json.loads((new/'completed.json').read_text())
    if (closed['status']!='PASS' or closed['options']!=options(original_options)
            or closed['database']!=binding(db) or closed['binary']!=binding(binary)
            or closed['query_index']!=binding(original/'query-cache/index.json')):
        raise ValueError('Actual resource-only tiny classification not closed')
    for name in ['taxonomy.tsv','complete.tsv']:
        if binding(old/name)!=binding(new/name):raise ValueError('Resource correction changed tiny raw annotations: '+name)
    a=np.load(old/'annotations/annotations.npz',allow_pickle=False);b=np.load(new/'annotations/annotations.npz',allow_pickle=False)
    if a.files!=b.files or any(not np.array_equal(a[k],b[k]) for k in a.files):
        raise ValueError('Resource correction changed tiny normalized annotations')
    attempt=1
    while (output/('readback-'+str(attempt))).exists():attempt+=1
    back=output/('readback-'+str(attempt));back.mkdir();read=querydb_readback(binary,old,back,old/'query/queries.fna')
    if original_options!=classifier.OPTIONS or binding(source)!=before:
        raise ValueError('Operational resource context changed installed scientific source/options')
    result=dict(status='PASS_ACTUAL_NATIVE_RESOURCE_ONLY_TINY',old_options=original_options,
        new_options=options(original_options),raw_and_normalized_exact=True,queryDB_readback=read,
        installed_source=before,source_unchanged=True,training_repeated=False,
        actual_full_reference_qualified=False,full_corpus_result_invariance_claimed=False,
        exact_new_options=json.loads((new/'completed.json').read_text())['options'])
    write(output/'completed.json',result);return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ['binary','original','output']:p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--finish',action='store_true');a=p.parse_args();run(a.binary,a.original,a.output,a.finish)

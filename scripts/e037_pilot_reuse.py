#!/usr/bin/env python3
"""Admit passed E037 reference/probe/query artifacts after the failed pilot.

Only exact closed metadata and native bytes are reused. The new namespace stays
on the original canonical mount. No reference conversion, native compilation,
synthetic training, successful classification or community fit is repeated.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT=Path(__file__).absolute().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from e024_coverage import binding,write
EXP=ROOT/'experiments/E037-native-taxonomy'


def lock():
    """Read the prospective exact old-phase admission and sole resource correction."""
    return json.loads((EXP/'pilot-reuse-lock.json').read_text())


def checked(path,expected):
    """Refuse a missing, linked or byte-different prerequisite without fallback."""
    p=Path(path)
    if p.is_symlink()or not p.is_file()or binding(p)!=expected:raise ValueError('Passed pilot prerequisite differs: '+str(p))
    print('E037_PILOT_REUSE_VERIFIED',str(p),expected['bytes'],flush=True)


def admit(c):
    """Rehash and hard-link the completed full DB, probe and E009 full queries."""
    l=lock();old=Path(l['passed_task']);root=Path(c['root']);task=Path(c['task_filesystem'])
    checked(Path(l['passed_root'])/'config.json',l['passed_config'])
    for name,key in [('full-reference-ordered-compiler','compiler_stage_exit'),('native-full-tree-loss-and-state','tree_stage_exit')]:
        p=Path(l['passed_root'])/'logs'/(name+'.exit.json');checked(p,l[key])
        r=json.loads(p.read_text())
        if r['exit_code']!=0 or r['stop_reason']is not None:raise ValueError('Only passed independent stages may be reused')
    db=old/'database'
    for name,b in l['database_metadata'].items():checked(db/name,b)
    m=json.loads((db/'database.json').read_text());done=json.loads((db/'completed.json').read_text())
    if (done['status']!='PASS'or done['proteins']!=333384550 or done['reference_genomes']!=113104
            or done['database']!=l['database_metadata']['database.json']or m['synthetic_reference']):
        raise ValueError('Complete retained native reference is not admitted')
    for name,b in m['files'].items():checked(db/name,b)
    checked(db/'reference-sources.tsv',l['source_map'])
    target=task/'database'
    if target.exists():raise ValueError('Fresh verified-reuse namespace required')
    target.mkdir()
    names=set(m['files'])|set(l['database_metadata'])|{'mapping.tsv','reference-sources.tsv'}
    converted=json.loads((db/'conversion-admission.json').read_text())
    checked(db/'mapping.tsv',converted['joins']['mapping.tsv'])
    for name in sorted(names):os.link(db/name,target/name)
    probe=old/'full-tree-probe/completed.json';checked(probe,l['tree_probe'])
    q=json.loads(probe.read_text())
    if q['status']!='PASS_FULL_TREE_SYNTHETIC_SHAPE_ONLY'or q['tree']!=m['files']['tree.json']:raise ValueError('Passed hierarchy/probe binding differs')
    (task/'full-tree-probe').mkdir();os.link(probe,task/'full-tree-probe/completed.json')
    index=old/'query-cache/E009/index.json';checked(index,l['E009_query_index']);q=json.loads(index.read_text())
    checked(old/'query-cache/E009/queries.fna',q['query'])
    (task/'query-cache/E009').mkdir(parents=True)
    for name in ['index.json','queries.fna']:os.link(old/'query-cache/E009'/name,task/'query-cache/E009'/name)
    write(root/'gates/passed-reference-reuse.json',dict(status='PASS_VERIFIED_REUSE_NO_RECOMPILE',
          original_phase=l['passed_root'],database=l['database_metadata']['database.json'],
          full_native_members=m['files'],source_map=l['source_map'],tree_probe=l['tree_probe'],
          E009_query_index=l['E009_query_index'],original_compiler_exit=l['compiler_stage_exit'],
          original_tree_exit=l['tree_stage_exit'],recompiled=False,regenerated_query=False,
          original_directories_preserved=True,epoch=time.time()))


def canonical_fasta(path):
    """Hash complete bounded per-record FASTA identities independent of wrapping."""
    h=hashlib.sha256();seen=set();name=None;seq=[];count=0;size=0
    def finish():
        nonlocal count
        if name is None:return
        if name in seen:raise ValueError('Duplicate native query header')
        seen.add(name);dna=b''.join(seq).upper()
        if not dna or len(dna)>16*1024**2 or set(dna)-set(b'ACGTN'):raise ValueError('Malformed/oversized query DNA')
        h.update(b'>'+name+b'\n'+dna+b'\n');count+=1
    with Path(path).open('rb')as stream:
        for line in stream:
            if line.startswith(b'>'):
                finish();name=line[1:].strip();seq=[];size=0
                if not name or len(name)>4096:raise ValueError('Malformed query header')
            else:
                if name is None:raise ValueError('Sequence before query header')
                part=line.strip();size+=len(part)
                if size>16*1024**2:raise ValueError('Oversized query DNA')
                seq.append(part)
    finish();return dict(rows=count,canonical_sha256=h.hexdigest())


def querydb_readback(binary,old,out,expected_fasta):
    """Read the real native database and hard-link its exact complete member set."""
    old,out=Path(old),Path(out)
    required={'queryDB','queryDB.index','queryDB.dbtype','queryDB_h','queryDB_h.index','queryDB_h.dbtype','queryDB.lookup','queryDB.source'}
    candidates=[f for f in old.iterdir()if f.name.startswith('queryDB')]
    if any(f.is_symlink()or not f.is_file() for f in candidates)or {f.name for f in candidates}!=required:
        raise ValueError('Native queryDB exact regular member set differs')
    members={f.name:binding(f)for f in candidates}
    # The failed taxonomy's queryDB was not independently sealed. Read it through
    # the real pinned native converter before admitting any of its bytes.
    from dl_binner.taxonomy.classifier import command
    readback=out/'old-query-readback.fna'
    # This pinned converter is serial and has no --threads option.
    command(binary,['convert2fasta',old/'queryDB',readback],out,'query-readback')
    if canonical_fasta(readback)!=canonical_fasta(expected_fasta):raise ValueError('Retained query DB DNA/ID readback differs')
    if any(binding(old/name)!=b for name,b in members.items()):raise ValueError('Native queryDB changed during readback')
    for name in sorted(members):os.link(old/name,out/name)
    result=dict(members=members,readback=canonical_fasta(readback))
    readback.unlink();return result


def reuse_pilot_query(binary,old,out,index,sample):
    """Verify the old selection and actual queryDB DNA before reusing createdb."""
    old,out=Path(old),Path(out);l=lock()
    checked(old/'sample.json',l['E009_sample']);checked(old/'createdb.exit.json',l['E009_createdb_exit'])
    prior=json.loads((old/'createdb.exit.json').read_text())
    if prior['exit_code']!=0 or json.loads((old/'sample.json').read_text())!=sample:
        raise ValueError('Exact source-blind pilot sample/createdb exit differs')
    if binding(out/'queries.fna')!=binding(old/'queries.fna'):raise ValueError('Pilot DNA differs from the admitted original sample')
    verified=querydb_readback(binary,old,out,out/'queries.fna')
    r=dict(status='REUSED_ACCEPTED_NATIVE_QUERY_DB_NOT_RECREATED',source=str(old),
           original_createdb_exit=l['E009_createdb_exit'],**verified,full_query_index=l['E009_query_index'],
           failed_taxonomy_internal_ORFs_not_admitted=True,epoch=time.time())
    write(out/'createdb.reuse.json',r);return r


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',type=Path,required=True)
    admit(json.loads(p.parse_args().config.read_text()))

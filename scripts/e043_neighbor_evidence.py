#!/usr/bin/env python3
"""Reuse verified old neighbor and marker masks for post-seal E043 diagnostics."""

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from e024_coverage import binding, write
from e033_launch import SSH
from e039_cached import read
from e041_cached import EXP as E041, UNITS
from e043_native import BASE, EXP, GIB

CAP = GIB//2


def project(output):
    """Export just accepted index axes and reliable-marker availability from the Linux cache."""
    import numpy as np

    old = Path(read(E041/'reuse-lock.json')['runtime_and_cache'])/'bootstrap'
    inventory = read(old/'inventory.json')['all_work_members']
    axes = read(EXP/'input-lock.json')['modes']
    locations = read(ROOT/'experiments/E032-biological-candidate-selection/runtime-plan.json')['units']
    sources = {}
    for unit in UNITS:
        paths = {
            'E030':f'{unit}/forest/result/retrieval/neighbors.npz',
            'E023':f'{unit}/e023/science/result/hierarchy.npz',
        }
        found = {}
        for name, loc in paths.items():
            p = old/'work'/loc
            digest = binding(p)
            if digest != inventory[loc]:
                raise ValueError('Old accepted neighbor file differs')
            with np.load(p,allow_pickle=False) as a:
                indices,neighbors = a['selected'],a['neighbors']
            if (len(indices)!=axes[unit]['axis']['eligible'] or len(np.unique(indices))!=len(indices)
                    or np.any(indices<0) or np.any(indices>=axes[unit]['axis']['rows'])
                    or neighbors.ndim!=2 or neighbors.shape[0]!=len(indices)
                    or np.any(neighbors<0) or np.any(neighbors>=len(indices))):
                raise ValueError('Retained old nearest-neighbor axes differ')
            nameout = output/f'{unit}-{name}.npz'
            np.savez_compressed(nameout,selected=indices.astype(np.int32),neighbors=neighbors.astype(np.int32))
            found[name] = dict(original=digest,projection=binding(nameout))
        location = locations[unit]
        markers,features = (Path(location[k]) for k in ('marker_evidence','features'))
        if binding(markers)!=axes[unit]['files']['markers'] or binding(features)!=axes[unit]['files']['features']:
            raise ValueError('Exact physical marker/feature input differs')
        calls = read(markers)['calls']
        with np.load(features,allow_pickle=False) as arrays:
            ids = arrays['ids']
        flags = np.fromiter((any(max(vals)>=.75 for vals in calls.get(q,{}).values()) for q in ids),bool,len(ids))
        path = output/f'{unit}-markers.npy'
        np.save(path,flags,allow_pickle=False)
        found['markers'] = dict(projection=binding(path),reliable_rows=int(flags.sum()),
                                original=axes[unit]['files']['markers'],features=axes[unit]['files']['features'])
        sources[unit] = found
    write(output/'bindings.json',sources)


def transfer(launch, output):
    """Run a bounded cache projection in the owned phase and verify its private transfer."""
    source = Path(__file__).read_text()
    c = read(launch/'identity.json')
    cache = read(E041/'reuse-lock.json')['runtime_and_cache']
    dest = Path(c['root'])/'diagnostic-inputs'
    values = dict(DEST=str(dest),REPO=c['repo'],CACHE=cache,SOURCE=source,LIMIT=CAP)
    code = ''.join(f'{k}={v!r}\n' for k,v in values.items())+r'''from pathlib import Path
import json,subprocess,tarfile,sys
d=Path(DEST)
d.mkdir()
payload=d/'payload'
payload.mkdir()
repo=Path(REPO)
script=d/'e043_neighbor_evidence.py'
script.write_text(SOURCE)
# Supply the admitted repository for helper imports without installing anything.
cmd = [str(Path(CACHE)/'env/bin/python'),'-I','-B','-c',
       "import sys;base=sys.argv[1];sys.path.insert(0,base);p=sys.argv[2];sys.argv=[p,'--project',sys.argv[3]];"
       "exec(compile(open(p).read(),p,'exec'),{'__name__':'__main__','__file__':base+'/e043_neighbor_evidence.py'})",
       str(repo/'scripts'),str(script),str(payload)]
subprocess.run(cmd,check=True)
items=list(payload.iterdir())
archive=d/'projected.tar'
with tarfile.open(archive,'x') as stream:
 for f in sorted(items): stream.add(f,arcname=f.name,recursive=False)
sys.path.insert(0,str(repo/'scripts'))
from e024_coverage import binding
proof=binding(archive)
if proof['bytes']>LIMIT:
 raise ValueError('Diagnostic transfer exceeds its bounded allowance')
print('E043_PROJECTED',json.dumps(proof),flush=True)
'''
    compile(code,'E043 diagnostic reuse','exec')
    output.mkdir()
    (output/'submitted.py').write_text(code)
    build = subprocess.run(SSH+['/usr/bin/python3 -I -B -'],input=code,text=True,capture_output=True,timeout=600)
    (output/'build.log').write_text(build.stdout+build.stderr)
    build.check_returncode()
    line, = [x for x in build.stdout.splitlines() if x.startswith('E043_PROJECTED ')]
    expected = json.loads(line.split(' ',1)[1])
    if not 0<expected['bytes']<=CAP or shutil.disk_usage(output).free<expected['bytes']*2+GIB:
        raise ValueError('Staged old-axis projection cannot fit the approved transport')
    local = output/'projected.tar'
    with local.open('xb') as payload,(output/'transfer.stderr').open('xb') as err:
        subprocess.run(SSH+['/usr/bin/cat',str(dest/'projected.tar')],stdout=payload,stderr=err,timeout=900,check=True)
    if binding(local)!=expected:
        raise ValueError('Retained-index transport bytes differ')
    allowed = {'bindings.json',*(f'{u}-{v}.npz' for u in UNITS for v in ('E030','E023')),
               *(f'{u}-markers.npy' for u in UNITS)}
    with tarfile.open(local) as f:
        members = f.getmembers()
        if len(members)!=len(allowed) or {m.name for m in members}!=allowed or not all(m.isfile() for m in members):
            raise ValueError('Unexpected transported projection members')
        f.extractall(output/'data',members=members,filter='data')
    proofs = read(output/'data/bindings.json')
    for u in UNITS:
        for v in ('E030','E023','markers'):
            path = output/'data'/f"{u}-{v}.{'npy' if v=='markers' else 'npz'}"
            if binding(path)!=proofs[u][v]['projection']:
                raise ValueError('Projected old diagnostic input bytes differ')
    write(output/'receipt.json',dict(status='PASS',archive=expected,bindings=binding(output/'data/bindings.json'),
                                    private_cache_reused=True,contains_sequence=False))
    print('Verified old graph axes and marker masks',expected,flush=True)


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--project',type=Path)
    cli.add_argument('--launch',type=Path)
    cli.add_argument('--output',type=Path)
    a = cli.parse_args()
    if a.project:
        project(a.project)
    else:
        transfer(a.launch,a.output)

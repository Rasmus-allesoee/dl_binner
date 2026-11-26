#!/usr/bin/env python3
"""Follow one armed allocation through native shutdown, delivery and local evaluation."""

import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from e021_portable_cloud import Cloud, CPU, CPU_ZONE
from e024_coverage import write
from e039_cached import read
from e043_inspect import receive


def follow(launch, out, interval):
    """Poll the exact allocation and independently close it before reading benchmark truth."""
    c = read(launch/'identity.json')
    live = read(launch/'provider-start.json')
    out.mkdir()
    cloud = Cloud(out/'control')
    last = None
    with (out/'monitor.jsonl').open('x') as journal:
        while True:
            try:
                status = cloud.state()
                if status['id']!=live['id'] or status['lastStartTimestamp']!=live['lastStartTimestamp']:
                    raise ValueError('Different allocation appeared during E043 monitoring')
                row = dict(timestamp=datetime.now().astimezone().isoformat(),provider=status['status'])
                if status['status']=='TERMINATED':
                    journal.write(json.dumps(row)+'\n')
                    print('E043 allocation TERMINATED. Verifying exact private outputs.',flush=True)
                    break
                if time.time() > c['provider_deadline_epoch']+120:
                    cloud.stop()
                    raise TimeoutError('Independent provider deadline missed; exact allocation stopped')
                response = cloud.call(['compute','instances','get-guest-attributes',CPU,
                                       '--query-path=e043/status'],CPU_ZONE)
                items = response if isinstance(response,list) else response.get('queryValue',{}).get('items',[])
                for item in items:
                    if item.get('key')=='status':
                        observed = json.loads(item['value'])
                        if observed['root']==c['root'] and observed['source']==c['source_commit']:
                            row['guest']=observed
                message = (row['provider'],row.get('guest',{}).get('status'),row.get('guest',{}).get('stage'))
                if message!=last:
                    print('E043 transition',message,flush=True)
                    last = message
            except (RuntimeError,ConnectionError,subprocess.TimeoutExpired) as exc:
                row = dict(error=repr(exc),epoch=time.time())
            journal.write(json.dumps(row)+'\n')
            journal.flush()
            time.sleep(interval)
    inspection = out/'inspection'
    receive(launch,inspection)
    return inspection


def evaluate(inspection, out, runtime, neighbors):
    """Evaluate only the independently verified outputs using the isolated Mac review prefix."""
    admitted = read(inspection/'admission.json')
    if admitted['status'] != 'SUCCESS_VERIFIED':
        raise ValueError('E043 diagnostics require all three modes to finish and seal')
    cmd = [str(runtime),'-IB',str(ROOT/'scripts/e043_review.py'),
           str(out/'review'),str(inspection)]
    if neighbors:
        cmd.extend(('--neighbors',str(neighbors)))
    env = dict(os.environ)
    for var in ('PYTHONPATH','PYTHONHOME','PYTHONUSERBASE'):
        env.pop(var,None)
    cache = out/'local-numba'
    cache.mkdir()
    env.update(dict(PYTHONNOUSERSITE='1',NUMBA_CACHE_DIR=str(cache.resolve()),
                    OPENBLAS_NUM_THREADS='4',OMP_NUM_THREADS='4',MKL_NUM_THREADS='4'))
    started = time.monotonic()
    with (out/'review.log').open('xb') as log:
        result = subprocess.run(cmd,cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
    write(out/'review-exit.json',dict(command=cmd,exit_code=result.returncode,wall_seconds=time.monotonic()-started))
    result.check_returncode()


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('launch',type=Path)
    cli.add_argument('output',type=Path)
    cli.add_argument('--runtime',type=Path)
    cli.add_argument('--neighbors',type=Path)
    cli.add_argument('--receive-only',action='store_true',
                     help='Stop after verified admission (recovery attempts are reviewed jointly)')
    a = cli.parse_args()
    path = follow(a.launch.absolute(),a.output.absolute(),60)
    if not a.receive_only:
        evaluate(path,a.output.absolute(),a.runtime.absolute(),a.neighbors.absolute() if a.neighbors else None)

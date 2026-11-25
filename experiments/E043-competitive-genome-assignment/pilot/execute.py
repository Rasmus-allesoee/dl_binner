"""Execute the single source-admitted fit using the frozen E043 scientific entry point."""

import argparse
from collections import Counter
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
from time import monotonic


REPO = Path(__file__).resolve().parents[3]
EXPERIMENT = Path(__file__).resolve().parents[1]


def describe_episodes(panel):
    """Read the frozen episodes to record actual query lengths and support sizes, without fitting."""
    sys.path.insert(0,str(REPO/'src'))
    import numpy as np
    from threadpoolctl import threadpool_limits
    from dl_binner.competitive.training import episodes, reference_loci

    with threadpool_limits(1):
        folds = episodes(reference_loci(panel))
    report = {}
    for fold,(examples,bins,counters) in folds.items():
        exposures = np.concatenate([x for x,_ in examples])
        offered = np.rint(np.expm1(exposures[:,6]*3)).astype(int)
        query_bp = np.rint(np.expm1(np.array([x[0,4] for x,_ in examples])*12)).astype(int)
        sizes = np.rint(np.expm1(np.array([stats[5] for stats,_ in bins])*6)).astype(int)
        report[fold] = dict(
            counters={k:v for k,v in counters.items() if k not in ('episode_families','bin_families')},
            query_lengths={'500_to_1499':int((query_bp < 1500).sum()),
                           '1500_to_4999':int(((query_bp >= 1500) & (query_bp < 5000)).sum()),
                           '5000_to_11999':int(((query_bp >= 5000) & (query_bp < 12000)).sum()),
                           '12000':int((query_bp == 12000).sum())},
            comparisons=len(offered), offered_support_size=dict(Counter(map(int,offered))),
            whole_bin_size=dict(Counter(map(int,sizes))))
    print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False))


def execute(root, runtime):
    """Verify frozen source and time the one fit. Preserve preflight and actual child exits."""
    from metadata import binding, write_json

    lock = EXPERIMENT/'source-lock.json'
    pinned = json.loads(lock.read_text())['inputs_and_source']
    panel = root/'admitted-panel.json'
    for filename, expected in pinned.items():
        if binding(REPO/filename) != expected:
            raise ValueError(f'Frozen E043 science source changed: {filename}')
    admission = root/'admission-screen.json'
    if json.loads(admission.read_text())['status'] != 'PASS':
        raise ValueError('External sources require a reviewed admission')
    attempt = root/'fit-pilot-1'
    attempt.mkdir()
    command = [str(runtime),'-IB','scripts/e043.py','fit',str(panel),str(attempt/'checkpoint.json')]
    write_json(attempt/'source-before-fit.json',dict(
        science=binding(lock), frozen_files=len(pinned), panel=binding(panel), admission=binding(admission),
        parent=subprocess.check_output(['git','rev-parse','HEAD'],text=True,cwd=REPO).strip(),
        runtime=binding(root/'fit-runtime.json'), interpreter=binding(runtime), command=command,
        provider={p.name:binding(p) for p in sorted(Path(__file__).parent.glob('*.py'))}))
    env = dict(os.environ)
    for var in ('PYTHONPATH','PYTHONHOME','PYTHONUSERBASE'):
        env.pop(var,None)
    env.update(dict(PYTHONNOUSERSITE='1',NUMBA_CACHE_DIR=str((root/'numba-cache').resolve()),
                    OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',
                    VECLIB_MAXIMUM_THREADS='1'))
    with (attempt/'episodes.json').open('xb') as data, (attempt/'episode-preflight.stderr').open('xb') as err:
        preflight = subprocess.run([str(runtime),'-IB',__file__,str(panel),'--describe'],
                                   cwd=REPO,env=env,stdout=data,stderr=err)
    (attempt/'episode-preflight.exit').write_text(f'{preflight.returncode}\n')
    preflight.check_returncode()
    start = monotonic()
    stamp = datetime.now(timezone.utc)
    with (attempt/'fit.stdout').open('xb') as log, (attempt/'fit.stderr').open('xb') as error:
        result = subprocess.run(command, cwd=REPO, env=env, stdout=log, stderr=error)
    use = resource.getrusage(resource.RUSAGE_CHILDREN)
    write_json(attempt/'process.resource',dict(started_utc=stamp.isoformat(),
                        completed_utc=datetime.now(timezone.utc).isoformat(),wall_seconds=monotonic()-start,
                        peak_RSS_bytes_macOS=max(use.ru_maxrss,0),
                        rss_scope='maximum across the source episode preflight and the actual fit child'))
    (attempt/'exit').write_text(f'{result.returncode}\n')
    result.check_returncode()


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root_or_panel',type=Path)
    cli.add_argument('--runtime',type=Path)
    cli.add_argument('--describe',action='store_true')
    args = cli.parse_args()
    if args.describe:
        describe_episodes(args.root_or_panel)
    elif args.runtime is None:
        cli.error('Supply the verified numerical runtime')
    else:
        execute(args.root_or_panel,args.runtime)

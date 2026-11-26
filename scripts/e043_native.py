#!/usr/bin/env python3
"""Run the unchanged E043 worker on the existing Linux cache under one owned service."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))

from e009_controls import PhaseGuard
from e009_exit_watchdog import identity
from e009_owner import supervisor
from e021_control_json import publish
from e021_portable_node import storage_upload
from e024_coverage import binding, write
from e037_exit import record
from e038_phase import MOUNT
from e041_cached import EXP as E041, UNITS, admit_cache, installed, read
import e033_collect

EXP = ROOT/'experiments/E043-competitive-genome-assignment'
BASE = Path('/srv/dl_binner')
BOOT = Path('/proc/sys/kernel/random/boot_id')
BUCKET = 'gs://dl-binner-archive-167650584170/e043/'
GIB = 1024**3
RESERVE = 25*GIB
GROWTH = 16*GIB
EXPORT = 2*GIB
LOGICAL = 4*GIB
WORK_HOURS = 54
STOP_HOURS = 55
PHASE_SIZES = (6000, 12000)
# The E043 freeze bound AGENTS.md as provenance. Its exact bytes stay in Git at the
# freeze commit; later guidance edits are checked there instead of in the worktree.
GUIDANCE_COMMIT = 'bd63d92bb81e0783f4dc40df4183e25e6968457d'


def frozen_science(root=ROOT):
    """Verify every frozen E043 science byte and return the unchanged lock mapping.

    Scientific files must match the checkout. AGENTS.md is historical guidance:
    its locked bytes must match the freeze commit in Git, so maintaining current
    guidance cannot alter or block the frozen treatment. Raises on any difference.
    """
    frozen = read(EXP/'source-lock.json')['inputs_and_source']
    for name, expected in frozen.items():
        if name == 'AGENTS.md':
            raw = subprocess.check_output(['git','show',GUIDANCE_COMMIT+':AGENTS.md'],cwd=root)
            actual = dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
        else:
            actual = binding(root/name)
        if actual != expected:
            raise ValueError('Frozen science bytes changed: '+name)
    return frozen


def selected_modes(c):
    """Return the configured community modes; the original attempt ran all three."""
    modes = tuple(c.get('modes',UNITS))
    if not modes or len(set(modes)) != len(modes) or not set(modes) <= set(UNITS):
        raise ValueError('Invalid E043 mode selection')
    return modes


def status(c, state, stage):
    """Publish the latest read-only polling state using the owned guest namespace."""
    value = dict(status=state, stage=stage, root=c['root'], source=c['source_commit'], epoch=time.time())
    print('E043', json.dumps(value), flush=True)
    request = urllib.request.Request(
        'http://metadata.google.internal/computeMetadata/v1/instance/guest-attributes/e043/status',
        json.dumps(value).encode(), method='PUT', headers={'Metadata-Flavor': 'Google'})
    try:
        with urllib.request.urlopen(request,timeout=6) as response:
            response.read(1024)
    except OSError as error:
        print('Guest status unavailable',repr(error),flush=True)


def layout(c):
    """Restrict guest operations to a single, newly owned phase."""
    root = Path(c['root'])
    if (root.parent != MOUNT/'e043' or root.name != c['phase']
            or not root.name.startswith('competitive-') or c['archive_prefix'] != BUCKET+root.name+'/'
            or not root.name.endswith(c['source_commit'][:7]) or c['repo'] != str(BASE/'repo')):
        raise ValueError('Invalid E043 native identity')
    return root


def filesystem(c):
    """Recheck the actual mounted volumes, remaining space and growth."""
    root = layout(c)
    disk, source = shutil.disk_usage(root), shutil.disk_usage(BASE)
    if (not os.path.ismount(MOUNT) or not os.path.ismount(BASE)
            or os.stat(root).st_dev != c['device'] or os.stat(BASE).st_dev != c['source_device']
            or min(disk.free, source.free) < RESERVE or disk.used-c['used'] > GROWTH):
        raise ValueError('E043 measured filesystem headroom or device changed')
    return dict(task=disk._asdict(),source=source._asdict(),growth=disk.used-c['used'])


def cache_paths(c, name):
    """Resolve the only accepted inference files and verify their current bindings."""
    loc = read(ROOT/'experiments/E032-biological-candidate-selection/runtime-plan.json')['units'][name]
    cache = Path(read(E041/'reuse-lock.json')['runtime_and_cache'])
    labels = cache/'bootstrap/work'/name
    paths = dict(features=loc['features'],fasta=loc['fasta'],markers=loc['marker_evidence'],
                 embeddings=str(labels/'embed/embeddings.npz'),
                 E023=str(labels/'e023/science/result/selected-partition.json'),
                 E032=str(cache/'baseline/work'/name/'select/result/post-partition.json'),
                 model=str(layout(c)/'payload/model.json'))
    bindings = {k:binding(v) for k,v in paths.items() if k != 'model'}
    for name_ in ('features','embeddings'):
        bindings[name_+'_metadata'] = binding(Path(paths[name_]).with_suffix('.json'))
    if bindings != read(EXP/'input-lock.json')['modes'][name]['files']:
        raise ValueError(f'{name} does not match every frozen feature/FASTA/parent binding')
    return paths, bindings


def admit(c, output):
    """Bind the full native restore, module sources and exact portable checkpoint."""
    root = layout(c)
    frozen = frozen_science()
    if binding(root/'payload/model.json') != c['checkpoint']:
        raise ValueError('External checkpoint changed')
    cache = admit_cache()
    inputs = {k:cache_paths(c,k)[1] for k in UNITS}
    write(output,dict(cache=cache,inputs=inputs,checkpoint=c['checkpoint'],frozen_science=frozen,
                      filesystem_devices=[c['device'],c['source_device']]))


def runtime(out):
    """Verify the inherited Linux installation before loading the frozen checkout worker."""
    installed()
    expects = {'numpy':'1.26.4','scipy':'1.13.1','torch':'2.2.2','igraph':'0.11.8',
               'leidenalg':'0.10.2','numba':'0.60.0','threadpoolctl':'3.5.0'}
    if sys.platform != 'linux' or sys.version_info[:2] != (3,10):
        raise ValueError('Pinned Linux CPython 3.10 required')
    observed = {}
    for name, version in expects.items():
        dist = importlib.metadata.distribution(name)
        actual = dist.version
        # The qualified CPU PyTorch wheel carries a version-local build tag on Linux.
        if actual.split('+',1)[0] != version:
            raise ValueError(f'{name} differs: {actual}')
        observed[name] = dict(version=actual,location=str(Path(dist.locate_file('')).resolve()))
    write(out,dict(python=sys.version,prefix=sys.prefix,distributions=observed))


def pack(c, name, work, evidence):
    """Seal and immediately return a complete independent output archive."""
    root = layout(c)
    filesystem(c)
    e033_collect.CAP,e033_collect.LOGICAL = EXPORT,LOGICAL
    folder = root/'return'/name
    proof = e033_collect.pack(work,evidence,folder)
    files = {}
    for p in sorted(folder.iterdir()):
        files[p.name] = storage_upload(p,c['archive_prefix']+name+'/'+p.name)
        publish(files[p.name],root/'delivery'/f'{name}-{p.name}.json')
    return dict(proof=proof,files=files)


def run(path):
    """Hold until supervision is verified, qualify and compare under the renewed clock."""
    c = read(path)
    root = layout(c)
    born = dict(identity=identity(os.getpid()),boot_id=BOOT.read_text().strip(),epoch=time.time())
    publish(born,root/'started.json')
    journal = dict(status='FAILED',source=c['source_commit'],config=binding(path),phase=c['phase'],
                   archive_prefix=c['archive_prefix'],modes={},truth_accessed=False)
    sup = supervisor()
    env = sup.isolated_env(1)
    env.update(NUMBA_CACHE_DIR=str(root/'numba'),NUMBA_NUM_THREADS='1',TMPDIR=str(root/'tmp'),
               HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
    python = Path(read(E041/'reuse-lock.json')['runtime_and_cache'])/'env/bin/python'
    deadline = c['work_deadline_epoch']
    evidence = root/'evidence'
    e043 = ROOT/'scripts/e043.py'

    def execute(tag, program, args, cap=None, interpreter=python):
        """Run one supervised child and preserve its actual exit, resources and log."""
        filesystem(c)
        remaining = deadline-time.time()-600
        if remaining <= 0:
            raise TimeoutError('E043 return reserve reached')
        return sup.supervise([interpreter,'-I','-B',program,*args],root/'logs'/f'{tag}.log',
                             min(cap or remaining, remaining),36_000_000_000,env,
                             sample_root=os.getpid())

    def compare(mode):
        """Consume one locked unit and independently verify its finished export."""
        dest = root/'work'/mode
        paths,_ = cache_paths(c,mode)
        path_in = root/'paths'/f'{mode}.json'
        write(path_in,paths)
        comparison = execute(mode+'-compare',e043,['compare',path_in,dest,'--mode',mode])
        verify = execute(mode+'-readback',e043,['verify',dest])
        return dict(compare=comparison,readback=verify,seal=binding(dest/'completed.json'))

    try:
        status(c,'HELD','current-boot supervision')
        while not (root/'release.json').is_file():
            if time.time() > c['setup_deadline_epoch']:
                raise TimeoutError('No current-boot release')
            time.sleep(.3)
        release = read(root/'release.json')
        watch = read(root/'logs/watchdog-live.json')
        if (release['config'] != binding(path) or release['process'] != born['identity']
                or release['boot_id'] != born['boot_id'] or watch['decision'] != 'workflow alive'
                or watch['observed_process'] != born['identity'] or watch['boot_id'] != born['boot_id']
                or release['provider_start_epoch'] != c['vm_start_epoch']):
            raise ValueError('Release does not bind the current process, boot and provider start')
        head = subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
        if head != c['source_commit'] or subprocess.check_output(['git','status','--porcelain'],cwd=ROOT):
            raise ValueError('Exact clean native source checkout required')
        # Disk guard watches the whole allocation independently of stage supervision.
        with PhaseGuard(root,deadline-time.time()-30,RESERVE,GROWTH) as guard:
            status(c,'QUALIFYING','native cache and frozen runtime')
            execute('cache-before',__file__,['--config',path,'--admit',evidence/'cache-before.json'],
                    cap=1200,interpreter='/usr/bin/python3')
            execute('runtime',__file__,['--runtime',evidence/'runtime.json'],cap=120)
            fixture = root/'qualification'
            execute('fixture',e043,['compare',root/'payload/paths.json',fixture,'--mode','fixture'],cap=1200)
            execute('fixture-readback',e043,['verify',fixture],cap=1200)
            shutil.copyfile(fixture/'completed.json',evidence/'fixture-seal.json')
            local = c['local_fixture']
            actual = read(fixture/'completed.json')
            if actual['axes'] != local['axes'] or actual['inputs'] != local['inputs']:
                raise ValueError('Linux fixture and local fixture used different inputs')
            status(c,'QUALIFYING','source-blind 6000 and 12000 row workloads')
            scale = root/'scale'
            scale.mkdir()
            os.link(root/'payload/model.json',scale/'model.json')
            rates = {}
            for n in PHASE_SIZES:
                execute(f'scale-{n}',EXP/'fixture.py',[scale,'--stage',f'scale-{n}'],cap=5400)
                for t in (scale/f'scale-{n}-resources.json',scale/f'scale-{n}'/'times.json',
                          scale/f'scale-{n}'/'summary.json'):
                    shutil.copyfile(t,evidence/f'{n}-{t.name}')
                rates[n] = read(scale/f'scale-{n}-resources.json')['wall_seconds']/n
            # The protected allocation accommodates each independent mode in parallel.
            # A 2x allowance over the slower measured rate covers native input/output
            # and nonlinear candidate growth. Retain the measured result for review.
            upper = 2*max(rates.values())*508763+1800
            admission = dict(seconds_per_row=rates,parallel_critical_path_upper_seconds=upper,
                             available_seconds=deadline-time.time(),scope='same frozen worker; 136/64/10 numeric axes')
            write(evidence/'scale-admission.json',admission)
            if upper >= admission['available_seconds']:
                raise TimeoutError('Measured native scale requires a revised covered runtime envelope')
            modes = selected_modes(c)
            status(c,'COMPARING',' '.join(modes))
            with ThreadPoolExecutor(max_workers=len(modes)) as pool:
                jobs = {mode:pool.submit(compare,mode) for mode in modes}
                for mode, future in jobs.items():
                    try:
                        journal['modes'][mode] = future.result()
                        status(c,'COLLECTING',mode)
                        journal['modes'][mode]['delivery'] = pack(c,mode,root/'work'/mode,root/'empty')
                        publish(journal['modes'][mode],root/'delivery'/f'{mode}-closed.json')
                    except Exception as error:
                        journal['modes'].setdefault(mode,{})['error'] = repr(error)
            status(c,'VERIFYING','post-run original cache')
            execute('cache-after',__file__,['--config',path,'--admit',evidence/'cache-after.json'],
                    cap=1200,interpreter='/usr/bin/python3')
            if binding(evidence/'cache-after.json') != binding(evidence/'cache-before.json'):
                raise ValueError('Accepted original inputs changed during inference')
            if any('delivery' not in journal['modes'][mode] for mode in modes):
                raise ValueError('One or more independent modes did not seal and deliver')
            write(evidence/'disk.json',dict(final=filesystem(c),observations=guard.observations))
            journal['status'] = 'SCIENCE_SEALED'
    except BaseException as error:
        journal['error'] = repr(error)
        print('E043_NATIVE_FAILURE',repr(error),flush=True)
    for p in [path,root/'started.json',root/'release.json',root/'host.json']:
        if p.is_file():
            shutil.copyfile(p,evidence/p.name)
    shutil.copytree(root/'logs',evidence/'logs')
    shutil.copytree(root/'gates',evidence/'host-gates')
    publish(journal,evidence/'science.json')
    journal['delivery'] = pack(c,'evidence',root/'empty',evidence)
    passed = journal['status'] == 'SCIENCE_SEALED'
    journal['status'] = 'SUCCESS' if passed else 'FAILED'
    publish(journal,root/'completion.json')
    storage_upload(root/'completion.json',c['archive_prefix']+'completion.json')
    status(c,journal['status'],'completion uploaded and read back')
    return 0 if passed else 1


def finish(path):
    """Deliver systemd's actual closed parent exit for independent shutdown readback."""
    c = read(path)
    root = layout(c)
    value = record(c,os.environ)
    value.update(boot_id=BOOT.read_text().strip(),started=read(root/'started.json'),config=binding(path))
    publish(value,root/'parent-exit.json')
    done = storage_upload(root/'parent-exit.json',c['archive_prefix']+'parent-exit.json')
    publish(done,root/'parent-exit-delivery.json')
    storage_upload(root/'parent-exit-delivery.json',c['archive_prefix']+'parent-exit-delivery.json')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--config',type=Path)
    cli.add_argument('--admit',type=Path)
    cli.add_argument('--runtime',type=Path)
    cli.add_argument('--finish',action='store_true')
    a = cli.parse_args()
    if a.runtime:
        runtime(a.runtime)
    elif a.admit:
        admit(read(a.config),a.admit)
    elif a.finish:
        finish(a.config)
    else:
        sys.exit(run(a.config))

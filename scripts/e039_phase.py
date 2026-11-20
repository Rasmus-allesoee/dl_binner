#!/usr/bin/env python3
"""Supervise the authorized E039 cached consumers and separately sealed return."""
import argparse
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).absolute().parent))
from e009_controls import PhaseGuard
from e009_exit_watchdog import identity
from e009_owner import supervisor
from e021_control_json import publish
from e021_portable_node import storage_upload
from e024_coverage import binding, write
from e037_exit import record
from e038_phase import MOUNT, linked_files, clock
from e039_cached import EXP, ROOT, UNITS, GIB, read, verify_restore, verify_sources

BUCKET = 'gs://dl-binner-archive-167650584170/e039/'
REVIEW_END = clock('2026-11-26T00:00:00+01:00')
TAIL_END = clock('2026-12-03T00:00:00+01:00')
LIMIT = 75 * 60
STOP = 90 * 60
RSS = 26_000_000_000
RESERVE = 25 * GIB
GROWTH = 12 * GIB
EXPORT = 512 * 1024**2
LOGICAL = 1024**3
CEILING = 2.
BASE = Path('/srv/dl_binner')
BOOT = Path('/proc/sys/kernel/random/boot_id')
STAGES = ('install', 'runtime', 'tiny', 'bootstrap', 'baseline', 'inputs',
          *(f'{unit}-{step}' for unit in UNITS for step in ('select', 'audit')), 'reuse-after', 'collection')


def finance(value, now):
    """Verify fresh price and Welcome-credit coverage over the complete interval."""
    by = value
    if (by['status'] != 'PASS_E039_CREDIT_ONLY' or not 0 <= now - by['observed_epoch'] < 7200
            or not 0 <= now - by['billing_epoch'] < 7200 or by['ceiling_USD'] != CEILING
            or not 0 < by['new_upper_USD'] <= CEILING or by['delayed_reserve_USD'] < 35
            or by['real_money_authorized'] is not False
            or by['review_end_epoch'] != REVIEW_END or by['tail_end_epoch'] != TAIL_END
            or by['credit_expires_epoch'] <= TAIL_END
            or min(by['protected_storage_USD'], by['credit_remaining_USD']) <= 0
            or by['credit_remaining_USD'] <= CEILING + by['protected_storage_USD'] + by['delayed_reserve_USD']
            or not all(math.isfinite(by[k]) for k in ['new_upper_USD','credit_remaining_USD','protected_storage_USD','delayed_reserve_USD'])):
        raise ValueError('Current E039 credit, eligibility or full-cost protection refused')


def layout(c):
    """Validate identifiers without using a clock, including after parent exit."""
    root = Path(c['root'])
    if (root.parent != MOUNT/'e039' or not root.name.startswith('reassign-')
            or c['archive_prefix'] != BUCKET + root.name + '/' or c['repo'] != str(ROOT)
            or c['service_name'] != 'e039-' + root.name
            or len(c['source_commit']) != 40 or c['source_commit'] != c['operations_source']):
        raise ValueError('Foreign E039 phase layout')
    return root


def validate(c, now=None):
    """Refuse expired coverage, mixed schedules and incorrect phase paths."""
    now = time.time() if now is None else now
    root = layout(c)
    finance(c['financial'], now)
    original = c.get('recovery', {}).get('original_start_epoch', c['vm_start_epoch'])
    if (not original <= c['vm_start_epoch'] <= now < c['review_deadline_epoch']
            or c['review_deadline_epoch'] != original + LIMIT
            or c['provider_deadline_epoch'] != c['vm_start_epoch'] + c['provider_seconds']
            or c['provider_deadline_epoch'] > original + STOP
            or c['review_deadline_epoch'] >= c['provider_deadline_epoch']
            or c['setup_deadline_epoch'] != c['vm_start_epoch'] + 15*60
            or c['provider_deadline_epoch'] >= REVIEW_END
            or c['user'] != 'rasmus_allesoee_gmail_com'):
        raise ValueError('Native E039 schedule, source or retention differs')
    return root


def status(c, state, stage):
    """Publish small progress state separately from exit and delivery proof."""
    import urllib.request
    payload = dict(status=state, stage=stage, root=c['root'], source=c['source_commit'], epoch=time.time())
    print('E039', json.dumps(payload), flush=True)
    url = 'http://metadata.google.internal/computeMetadata/v1/instance/guest-attributes/e039-candidate/status'
    req = urllib.request.Request(url, json.dumps(payload).encode(), method='PUT',
                                 headers={'Metadata-Flavor': 'Google', 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=3) as response:
            response.read(1024)
    except OSError as err:
        print('E039_GUEST_ATTRIBUTE_UNAVAILABLE', repr(err), flush=True)


def release_proof(c, path, release, watch, process, boot):
    """Bind the release to actual running parent, watcher and provider STOP."""
    if (release['config'] != binding(path) or release['process'] != process
            or release['boot_id'] != boot or watch['boot_id'] != boot
            or watch['expected_process'] != process or watch['observed_process'] != process
            or watch['decision'] != 'workflow alive' or release['source'] != c['source_commit']
            or release['provider_action'] != 'STOP' or release['provider_status'] != 'RUNNING'
            or release['provider_deadline_epoch'] != c['provider_deadline_epoch']
            or release['supervision'] != binding(Path(c['root'])/'logs/supervision.json')):
        raise ValueError('E039 held release does not bind current boot/process/provider STOP')


def source_inputs(root):
    """Hash the immutable approved external FASTA, features and marker axes."""
    lock = read(ROOT/'experiments/E032-biological-candidate-selection/reuse-lock.json')
    for name, wanted in lock['external_files'].items():
        if binding(name) != wanted:
            raise ValueError('Missing/changed original E031/E032 external bytes: ' + name)
    return dict(source_lock=verify_sources(), external=lock['external_files'], truth_accessed=False,
                restores={k: verify_restore(k, root/k) for k in ('bootstrap', 'baseline')})


def reused_setup(c, current):
    """Bind the successful stopped setup/runtime and cache receipts to this boot."""
    repair = c['recovery']
    previous = Path(repair['root'])
    root = layout(c)
    if (previous.parent != root.parent or previous == root
            or repair['prior_seconds'] + c['provider_seconds'] > STOP):
        raise ValueError('Foreign E039 recovery root or combined allocation')
    for name, expected in repair['closed_files'].items():
        if binding(previous/name) != expected:
            raise ValueError('Stopped setup member drift: '+name)
    done = read(previous/'completion.json')
    if (done['source'] != repair['source'] or done['status'] != 'FAILED' or done['science_completed']
            or any((previous/'work'/u/'selection/done.json').exists() for u in UNITS)):
        raise ValueError('Earlier attempt differs or already closed science exists')
    original_program = read(EXP/'runtime-lock.json')
    observed = read(previous/'gates/runtime.json')
    runtime = previous/'env'
    code = runtime/'lib/python3.10/site-packages/dl_binner'
    if (observed['prefix'] != str(runtime) or observed['package_files'] != original_program['package_files']
            or any(binding(code/n) != b for n,b in observed['package_files'].items())):
        raise ValueError('Previously installed exact runtime package differs')
    before = read(previous/'gates/before.json')
    if before['external'] != current['external'] or before['restores'] != current['restores']:
        raise ValueError('Earlier admitted native input/restore bindings differ')
    prior = [s for s in done['stages'] if s['stage'] in STAGES[:6]]
    if [s['stage'] for s in prior] != list(STAGES[:6]) or any(s['actual_exit']['exit_code'] != 0 for s in prior):
        raise ValueError('Incomplete native setup stages cannot be reused')
    return runtime/'bin/python', prior


def bounded_return(root, outcome, guard):
    """Pack every closed result, explicitly excluding reusable original archives."""
    from e033_collect import pack
    import e033_collect
    evidenced = root/'evidence'
    evidenced.mkdir()
    for name in ['config.json','host.json','started.json','release.json','plan.json','science.json','filesystem-science.json']:
        p = root/name
        if p.is_file():
            (evidenced/name).hardlink_to(p)
    for name in ['gates','logs']:
        linked_files(root/name, evidenced/name, compact_copy=True)
    source = read(EXP/'source-lock.json')['files']
    source['experiments/E039-genome-core-reassignment/source-lock.json'] = binding(EXP/'source-lock.json')
    write(evidenced/'source-members.json', source)
    for name, expected in source.items():
        loc = evidenced/'source'/name
        loc.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT/name, loc)
        if binding(loc) != expected:
            raise ValueError('Native executed source changed')
    archived = root/'return'
    e033_collect.CAP = EXPORT
    e033_collect.LOGICAL = LOGICAL
    result = pack(root/'work', evidenced, archived)
    delivered = {}
    for p in sorted(archived.iterdir()):
        (guard or (lambda: None))()
        delivered[p.name] = storage_upload(p, outcome['archive_prefix']+p.name)
        publish(delivered[p.name], root/('delivery-'+p.name+'.json'))
    result.update(status='PASS', deliveries=delivered)
    return result


def run(path):
    """Use bounded verified setup, a serial cache-only schedule and complete return."""
    c = read(path)
    root = validate(c)
    (root/'work').mkdir()
    gates, logs = root/'gates', root/'logs'
    sup = supervisor()
    env = sup.isolated_env(4)
    env.update(NUMBA_NUM_THREADS='4', NUMBA_CACHE_DIR=str(root/'numba'), TMPDIR=str(root/'tmp'),
               HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', XDG_CACHE_HOME=str(root/'xdg'))
    deadline = c['review_deadline_epoch']
    boot = BOOT.read_text().strip()
    process = identity(os.getpid())
    publish(dict(pid=os.getpid(), identity=process, boot_id=boot, epoch=time.time()), root/'started.json')
    outcome = dict(status='FAILED', science_completed=False, stages=[], phase=root.name,
                   source=c['source_commit'], archive_prefix=c['archive_prefix'], config=binding(path),
                   truth_accessed=False, new_fits=0, new_retrieval=0, external_or_taxonomy_runs=0)

    def guard():
        task, source = shutil.disk_usage(root), shutil.disk_usage(BASE)
        if (os.stat(root).st_dev != c['device'] or min(task.free, source.free) < RESERVE
                or task.used-c['used'] > GROWTH):
            raise ValueError('E039 native filesystem headroom or growth differs')

    def command(stage, exe, script, *args, cap=900, reserve=600):
        guard()
        status(c, 'RUNNING', stage)
        remaining = min(cap, deadline-time.time()-reserve)
        if remaining < 5:
            raise TimeoutError('E039 paid clock cannot cover this stage and collection')
        argv = [str(p) for p in [exe, '-I', '-B', ROOT/'scripts'/script, *args]]
        log = logs/(stage+'.log')
        try:
            prov = sup.supervise(argv, log, remaining, RSS, env, sample_root=os.getpid())
        except BaseException:
            exit_path = log.with_suffix('.exit.json')
            outcome['stages'].append(dict(stage=stage, actual_exit=read(exit_path) if exit_path.exists() else None))
            raise
        outcome['stages'].append(dict(stage=stage, actual_exit=prov))
        guard()

    try:
        status(c, 'HELD', 'controls')
        while not (root/'release.json').is_file():
            if time.time() > c['setup_deadline_epoch']:
                raise TimeoutError('E039 held release did not arrive')
            time.sleep(.2)
        release_proof(c, path, read(root/'release.json'), read(logs/'watchdog-live-before-release.json'), process, boot)
        if subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip() != c['source_commit'] or subprocess.check_output(
                ['git','status','--porcelain'],cwd=ROOT,text=True).strip():
            raise ValueError('Clean exact native source differs')
        verify_sources()
        runtime = read(EXP/'runtime-lock.json')
        base = Path(runtime['base'])
        pysam = runtime['pysam_wheel_path']
        ref = runtime['reference']
        cache = Path(c.get('recovery', {}).get('root', root))
        python = cache/'env/bin/python'
        wheel = root/'payload'/runtime['wheel_name']
        plan = root/'plan.json'
        with PhaseGuard(root, max(.001,deadline-time.time()-600), RESERVE, GROWTH) as disk:
            if 'recovery' in c:
                begin = time.monotonic()
                observed = source_inputs(cache)
                python, reused = reused_setup(c, observed)
                write(gates/'before.json', observed)
                write(gates/'verified-reuse.json',dict(status='PASS',closed_files=c['recovery']['closed_files'],
                      prior_source=c['recovery']['source'],original_cap=STOP,checked_runtime=str(python),
                      exact_old_outputs_preserved=True,elapsed_seconds=time.monotonic()-begin))
                outcome['stages'].extend(dict(s,reused=True) for s in reused)
                command('isolated-repair-probe',python,'e039_cached.py','--action','probe',
                        '--path',cache/'tiny/fixture','--output',root/'gates/isolated-tiny',cap=90)
            else:
                command('install', base/'bin/python', 'e033_install.py', '--base',base,'--destination',root/'env',
                        '--wheel',wheel,'--pysam-wheel',pysam,'--lock',EXP/'runtime-lock.json','--output',gates/'install.json',cap=180)
                command('runtime', python, 'e035_pool_runtime.py','--base',base,'--reference',ref,
                        '--candidate-lock',EXP/'runtime-lock.json','--pysam-wheel',pysam,'--output',gates/'runtime.json',cap=300)
                command('tiny', python, 'e039_tiny.py', root/'tiny',cap=240)
                for kind in ('bootstrap','baseline'):
                    command(kind,'/usr/bin/python3','e039_cached.py','--action',kind,'--path',root/kind,cap=900)
                command('inputs','/usr/bin/python3','e039_phase.py','--config',path,'--check-inputs','--output',gates/'before.json',cap=240)
            before = read(gates/'before.json')
            publish(dict(root=str(root), cache=str(cache), source_lock=before['source_lock'],
                         restore_admission=before['restores']),plan)
            if deadline-time.time() < 30*60:
                raise TimeoutError('Less than the guarded 30-minute science and collection window remains')
            for unit in UNITS:
                for step in ('select','audit'):
                    command(f'{unit}-{step}',python,'e039_cached.py','--action',step,'--unit',unit,'--path',plan,cap=660)
            command('reuse-after','/usr/bin/python3','e039_phase.py','--config',path,'--check-inputs','--output',gates/'after.json',cap=240)
            if binding(gates/'before.json') != binding(gates/'after.json'):
                raise ValueError('Original retained inputs mutated')
        write(root/'filesystem-science.json',dict(min_free=min(d['free'] for d in disk.observations),
              peak_growth=max(d['growth'] for d in disk.observations), observations=len(disk.observations)))
        outcome.update(status='SCIENCE_SEALED',science_completed=True)
    except BaseException as exc:
        outcome['error'] = repr(exc)
        print('E039_NATIVE_FAILURE',repr(exc),flush=True)
    if outcome['science_completed'] and deadline-time.time()>780:
        at = len(outcome['stages'])
        try:
            command('semibin-input-availability','/usr/bin/python3','e039_semibin.py',
                    '--output',gates/'semibin-BAMs.json',cap=150)
        except Exception as exc:
            outcome['semibin_input_error'] = repr(exc)
        finally:
            outcome['separate_reference_checks'] = outcome['stages'][at:]
            del outcome['stages'][at:]
    publish(outcome,root/'science.json')
    status(c,'COLLECTING','native return')
    try:
        with PhaseGuard(root, max(.001, deadline-time.time()-30), RESERVE, GROWTH):
            outcome['collection'] = bounded_return(root,outcome,guard)
        outcome['stages'].append(dict(stage='collection',actual_exit=dict(exit_code=0,stop_reason=None)))
    except BaseException as exc:
        outcome['collection_error'] = repr(exc)
        outcome['stages'].append(dict(stage='collection',actual_exit=dict(exit_code=1,stop_reason=repr(exc))))
    success = outcome['science_completed'] and outcome.get('collection',{}).get('status') == 'PASS'
    outcome['status'] = 'SUCCESS' if success else 'FAILED'
    publish(outcome,root/'completion.json')
    storage_upload(root/'completion.json',c['archive_prefix']+'completion.json')
    status(c,outcome['status'],'completion delivered')
    return 0 if success else 1


def finish(path):
    """Preserve actual systemd parent exit plus independent closed terminal delivery."""
    c=read(path)
    root=layout(c)
    value=record(c,os.environ)
    value.update(boot_id=BOOT.read_text().strip(), config=binding(path),
                 started=read(root/'started.json') if (root/'started.json').exists() else None)
    publish(value,root/'parent-exit.json')
    proof=storage_upload(root/'parent-exit.json',c['archive_prefix']+'parent-exit.json')
    terminal=root/'terminal.log'
    snapshot=root/'parent-terminal.snapshot.log'
    if terminal.exists():
        shutil.copyfile(terminal,snapshot)
        proof=dict(parent=proof, terminal=storage_upload(snapshot,c['archive_prefix']+'parent-terminal.log'))
    publish(proof,root/'parent-exit-delivery.json')
    storage_upload(root/'parent-exit-delivery.json',c['archive_prefix']+'parent-exit-delivery.json')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--config',type=Path,required=True)
    cli.add_argument('--parent-exit',action='store_true')
    cli.add_argument('--check-inputs',action='store_true')
    cli.add_argument('--output',type=Path)
    a=cli.parse_args()
    if a.parent_exit:
        finish(a.config)
    elif a.check_inputs:
        c=read(a.config)
        root=validate(c)
        write(a.output,source_inputs(Path(c.get('recovery', {}).get('root', root))))
    else:
        sys.exit(run(a.config))

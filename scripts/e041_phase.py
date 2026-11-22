#!/usr/bin/env python3
"""Supervise the E041 cached comparison, with no fit, retrieval or acquisition."""
import argparse
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import urllib.request

sys.path.insert(0, str(Path(__file__).absolute().parent))
from cached_completion_scope import E041, configured
from e009_controls import PhaseGuard
from e009_exit_watchdog import identity
from e009_owner import supervisor
from e021_control_json import publish
from e021_portable_node import storage_upload
from e024_coverage import binding, write
from e037_exit import record
from e038_phase import MOUNT, linked_files, clock
from e039_phase import release_proof
from e041_cached import ROOT, EXP, UNITS, read, sources, admit_cache

GIB = 1024**3
LIMIT = 120*60
STOP = 135*60
RESERVE = 25*GIB
GROWTH = 8*GIB
EXPORT = 1536*1024**2
LOGICAL = 5*GIB
RSS = 36_000_000_000
CEILING = 3.
REVIEW_END = clock('2026-11-26T00:00:00+01:00')
TAIL_END = clock('2026-12-03T00:00:00+01:00')
BUCKET = 'gs://dl-binner-archive-167650584170/e041/'
BASE = Path('/srv/dl_binner')
BOOT = Path('/proc/sys/kernel/random/boot_id')
USER = 'rasmus_allesoee_gmail_com'
STAGES = ('reuse-before', 'runtime-tiny',
          *(f'{unit}-{action}' for unit in UNITS for action in ('select', 'audit')),
          'reuse-after', 'collection')


def archive_base(scope):
    """Isolate each experiment's private object prefix."""
    return BUCKET.removesuffix('e041/')+scope.key+'/'


def finance(value, now, scope=E041):
    """Require fresh coverage for the complete paid allocation and protected data."""
    if (value['status'] != f'PASS_{scope.key.upper()}_CREDIT_ONLY'
            or value['real_money_authorized'] is not False
            or value['retention'] != [REVIEW_END, TAIL_END]
            or value['credit_expires_epoch'] <= TAIL_END
            or not 0 <= now-value['observed_epoch'] < 7200
            or not 0 <= now-value['billing_epoch'] < 7200
            or not all(math.isfinite(value[k]) for k in ['total_upper_USD', 'protected_storage_USD',
                         'delayed_reserve_USD', 'remaining_USD'])
            or not 0 < value['total_upper_USD'] <= CEILING
            or value['protected_storage_USD'] <= 0 or value['delayed_reserve_USD'] < 35
            or value['remaining_USD'] <= CEILING+value['protected_storage_USD']+value['delayed_reserve_USD']):
        raise ValueError('Fresh complete Free Trial-credit-only admission required')


def layout(config):
    """Check the owned native path, source commit, and role without an active clock."""
    root = Path(config['root'])
    source = config['source_commit']
    scope = configured(config)
    if (root.parent != MOUNT/scope.key
            or not re.fullmatch(rf'{scope.phase}-\d{{8}}T\d{{6}}Z-[0-9a-f]{{7}}', root.name)
            or not re.fullmatch(r'[0-9a-f]{40}', source)
            or not root.name.endswith(source[:7])
            or config['repo'] != str(BASE/'repo') or config['archive_prefix'] != archive_base(scope)+root.name+'/'
            or config['service_name'] != scope.key+'-'+root.name or config['user'] != USER):
        raise ValueError('Current exact native E041 layout required')
    return root


def validate(config, now=None, mounted=True):
    """Admit the original provider-start clock and an independently earlier deadline."""
    now = time.time() if now is None else now
    root = layout(config)
    finance(config['financial'], now, configured(config))
    start = config['vm_start_epoch']
    if (not start <= now < config['review_deadline_epoch']
            or config['review_deadline_epoch'] != start+LIMIT
            or config['provider_deadline_epoch'] != start+STOP
            or config['setup_deadline_epoch'] != start+900
            or config['provider_deadline_epoch'] >= REVIEW_END
            or (mounted and (type(config['device']) is not int or config['used'] <= 0
                             or type(config['source_device']) is not int
                             or config['source_device'] == config['device']))):
        raise ValueError('Invalid native E041 start, storage or STOP schedule')
    return root


def status(c, state, stage):
    """Write compact current status independently of completion and exit receipts."""
    import json
    value = dict(status=state, stage=stage, root=c['root'],
                 source=c['source_commit'], epoch=time.time())
    print('E041', json.dumps(value), flush=True)
    namespace = configured(c).namespace
    url = f'http://metadata.google.internal/computeMetadata/v1/instance/guest-attributes/{namespace}/status'
    request = urllib.request.Request(url, json.dumps(value).encode(), method='PUT',
                                      headers={'Metadata-Flavor': 'Google'})
    try:
        with urllib.request.urlopen(request, timeout=4) as stream:
            stream.read(1024)
    except OSError as exc:
        print('E041_GUEST_STATUS_UNAVAILABLE', repr(exc), flush=True)


def check_filesystems(c):
    """Check new growth from original launch and both separately mounted reserves."""
    root = layout(c)
    task, source = shutil.disk_usage(root), shutil.disk_usage(BASE)
    if (os.stat(root).st_dev != c['device'] or os.stat(BASE).st_dev != c['source_device']
            or os.stat(BASE).st_dev == os.stat(root).st_dev
            or min(task.free, source.free) < RESERVE or task.used-c['used'] > GROWTH):
        raise ValueError('Original task or source headroom, device or growth limit failed')
    return dict(task=task._asdict(), source=source._asdict(), growth=task.used-c['used'])


def collect(c):
    """Pack and verify all closed new science members and independently delivered controls."""
    import e033_collect
    root = layout(c)
    evidence = root/'evidence'
    evidence.mkdir()
    for name in ('config.json', 'host.json', 'started.json', 'release.json', 'science.json'):
        source = root/name
        if source.is_file():
            shutil.copyfile(source, evidence/name)
    for name in ('logs', 'gates'):
        linked_files(root/name, evidence/name, compact_copy=True)
    scope = configured(c)
    lock = scope.experiment/'source-lock.json'
    locked = read(lock)['files'].copy()
    locked[str(lock.relative_to(ROOT))] = sources(scope)
    write(evidence/'source-members.json', locked)
    for name, expected in locked.items():
        target = evidence/'source'/name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT/name, target)
        if binding(target) != expected:
            raise ValueError('Executed source changed during collection: '+name)
    e033_collect.CAP, e033_collect.LOGICAL = EXPORT, LOGICAL
    output = root/'return'
    packed = e033_collect.pack(root/'work', evidence, output)
    deliveries = {}
    for path in sorted(output.iterdir()):
        check_filesystems(c)
        deliveries[path.name] = storage_upload(path, c['archive_prefix']+path.name)
        publish(deliveries[path.name], root/('delivery-'+path.name+'.json'))
    return dict(status='PASS', packed=packed, deliveries=deliveries)


def run(path):
    """Run exactly the serial cache-only phases and seal actual exit evidence."""
    c = read(path)
    root = validate(c)
    (root/'work').mkdir(exist_ok=False)
    logs, gates = root/'logs', root/'gates'
    deadline = c['review_deadline_epoch']
    start = identity(os.getpid())
    boot = BOOT.read_text().strip()
    publish(dict(pid=os.getpid(), identity=start, boot_id=boot, epoch=time.time()), root/'started.json')
    outcome = dict(status='FAILED', stages=[], phase=root.name, source=c['source_commit'],
                   config=binding(path), archive_prefix=c['archive_prefix'], science_completed=False,
                   truth_accessed=False, fits=0, new_retrieval=0, external_or_taxonomy_runs=0)
    sup = supervisor()
    env = sup.isolated_env(4)
    env.update(NUMBA_NUM_THREADS='4', NUMBA_CACHE_DIR=str(root/'numba'), TMPDIR=str(root/'tmp'),
               HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', XDG_CACHE_HOME=str(root/'xdg'))

    def command(name, python, script, arguments, cap):
        check_filesystems(c)
        status(c, 'RUNNING', name)
        remaining = min(cap, deadline-time.time()-840)
        if remaining < 10:
            raise TimeoutError('Insufficient time for stage and verified return')
        argv = [str(p) for p in (python, '-I', '-B', ROOT/'scripts'/script, *arguments)]
        log = logs/(name+'.log')
        try:
            result = sup.supervise(argv, log, remaining, RSS, env, sample_root=os.getpid())
        except BaseException:
            closed = log.with_suffix('.exit.json')
            outcome['stages'].append(dict(stage=name, actual_exit=read(closed) if closed.exists() else None))
            raise
        outcome['stages'].append(dict(stage=name, actual_exit=result))
        check_filesystems(c)

    try:
        status(c, 'HELD', 'release controls')
        while not (root/'release.json').is_file():
            if time.time() >= c['setup_deadline_epoch']:
                raise TimeoutError('No verified current-boot release')
            time.sleep(.2)
        release_proof(c, path, read(root/'release.json'),
                      read(logs/'watchdog-live-before-release.json'), start, boot)
        actual = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
        clean = not subprocess.check_output(['git', 'status', '--porcelain'], cwd=ROOT, text=True).strip()
        if not clean or actual != c['source_commit'] or str(ROOT) != c['repo']:
            raise ValueError('Expected clean frozen native source')
        sources(configured(c))
        old = Path(read(EXP/'reuse-lock.json')['runtime_and_cache'])
        python = old/'env/bin/python'
        with PhaseGuard(root, deadline-time.time()-840, RESERVE, GROWTH) as disk:
            command('reuse-before', '/usr/bin/python3', 'e041_phase.py',
                    ['--config', path, '--cache-proof', gates/'before.json'], 600)
            command('runtime-tiny', python, 'e041_tiny.py', [root/'native-tiny', '--native-runtime', '--experiment', configured(c).key], 360)
            for unit in UNITS:
                args = ['--config', path, '--unit', unit]
                command(unit+'-select', python, 'e041_cached.py', args, 1800)
                command(unit+'-audit', python, 'e041_cached.py', [*args, '--audit'], 1800)
            command('reuse-after', '/usr/bin/python3', 'e041_phase.py',
                    ['--config', path, '--cache-proof', gates/'after.json'], 600)
            if binding(gates/'before.json') != binding(gates/'after.json'):
                raise ValueError('Original cache changed during comparison')
        proof = dict(peak_growth=max(d['used']-c['used'] for d in disk.observations),
                     min_task_free=min(d['free'] for d in disk.observations),
                     final=check_filesystems(c))
        write(gates/'filesystem.json', proof)
        shutil.copyfile(root/'native-tiny/result.json', gates/'tiny-result.json')
        outcome.update(status='SCIENCE_SEALED', science_completed=True)
    except BaseException as exc:
        outcome['error'] = repr(exc)
        print('E041_NATIVE_FAILURE', repr(exc), flush=True)
    publish(outcome, root/'science.json')
    status(c, 'COLLECTING', 'return')
    try:
        with PhaseGuard(root, deadline-time.time()-30, RESERVE, GROWTH):
            outcome['collection'] = collect(c)
        outcome['stages'].append(dict(stage='collection', actual_exit=dict(exit_code=0)))
    except BaseException as exc:
        outcome['stages'].append(dict(stage='collection', actual_exit=dict(exit_code=1, error=repr(exc))))
        print('E041_COLLECTION_FAILURE', repr(exc), flush=True)
    success = outcome['science_completed'] and outcome.get('collection', {}).get('status') == 'PASS'
    outcome['status'] = 'SUCCESS' if success else 'FAILED'
    publish(outcome, root/'completion.json')
    storage_upload(root/'completion.json', c['archive_prefix']+'completion.json')
    status(c, outcome['status'], 'completion uploaded and read back')
    return 0 if success else 1


def finish(path):
    """Deliver the closed actual service exit separately from workflow completion."""
    c = read(path)
    root = layout(c)
    value = record(c, os.environ)
    value.update(boot_id=BOOT.read_text().strip(), config=binding(path),
                 started=read(root/'started.json') if (root/'started.json').exists() else None)
    publish(value, root/'parent-exit.json')
    terminal = root/'parent-terminal.snapshot.log'
    shutil.copyfile(root/'terminal.log', terminal)
    deliveries = {}
    for filename, location in [('parent-exit.json', root/'parent-exit.json'), ('parent-terminal.log', terminal)]:
        deliveries[filename] = storage_upload(location, c['archive_prefix']+filename)
    publish(deliveries, root/'parent-exit-delivery.json')
    storage_upload(root/'parent-exit-delivery.json', c['archive_prefix']+'parent-exit-delivery.json')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', type=Path, required=True)
    p.add_argument('--parent-exit', action='store_true')
    p.add_argument('--cache-proof', type=Path)
    a = p.parse_args()
    if a.parent_exit:
        finish(a.config)
    elif a.cache_proof:
        validate(read(a.config))
        write(a.cache_proof, admit_cache())
    else:
        sys.exit(run(a.config))

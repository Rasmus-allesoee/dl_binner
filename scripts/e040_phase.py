#!/usr/bin/env python3
"""One held allocation with independently sealed Oral taxonomy and SemiBin2 blocks."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import traceback
import urllib.request

sys.path.insert(0, str(Path(__file__).absolute().parent))
from e009_exit_watchdog import identity
from e009_owner import supervisor
from e021_control_json import publish
from e021_portable_node import storage_upload
from e024_coverage import binding, write
from e033_recovery import DiskHistory
from e037_exit import record
from e039_phase import release_proof
from e040_scope import BASE, EXP, GIB, MOUNT, RESERVE, ROOT, SCOPE, read, scope

BOOT = Path('/proc/sys/kernel/random/boot_id')
SYSTEM = '/usr/bin/python3'
TAX_PYTHON = MOUNT / 'e038/indexed-20261119T172917Z-2a4ee16/env/bin/python'
TAX_LOADER = MOUNT / 'e038/indexed-20261119T174507Z-859ee03/metabuli-libs/usr/lib/x86_64-linux-gnu'
TAX_STAGES = ('barrier', 'view-cache', 'student', 'student-embed', 'student-graph',
              'retrieve', 'forest', 'construct', 'e023', 'select', 'audit')


def lock_sources():
    """Verify every new executed source and the exact retained scientific locks."""
    files = read(EXP / 'source-lock.json')['files']
    for n, wanted in files.items():
        if binding(ROOT / n) != wanted:
            raise ValueError('Prepared execution source differs: ' + n)
    return files


def guest(c, unit, stage, state='RUNNING'):
    """Publish one live pointer whose value cannot substitute for stage exits."""
    payload = dict(unit=unit, stage=stage, status=state, root=c['root'],
                   source=c['source_commit'], archive_prefix=c['archive_prefix'], epoch=time.time())
    print('E040', json.dumps(payload), flush=True)
    url = 'http://metadata.google.internal/computeMetadata/v1/instance/guest-attributes/e040-candidate/status'
    q = urllib.request.Request(url, json.dumps(payload).encode(), method='PUT',
                               headers={'Metadata-Flavor': 'Google', 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(q, timeout=4) as response:
            response.read(1024)
    except OSError as err:
        print('E040_GUEST_UNAVAILABLE', repr(err), flush=True)


class DiskGuard(DiskHistory):
    """Track the current block and the original allocation's filesystem growth."""
    def sample(self):
        """Refuse reserve or canonical-device drift during child or collection work."""
        c = self.c
        task, source = shutil.disk_usage(MOUNT), shutil.disk_usage(BASE)
        if os.stat(MOUNT).st_dev != c['device']:
            raise ValueError('Task mount identity changed')
        self.record(dict(epoch=time.time(), task_used=task.used, task_free=task.free,
                         source_free=source.free, boot_free=shutil.disk_usage('/').free))
        if (min(task.free, source.free) < RESERVE
                or shutil.disk_usage('/').free < 2 * GIB
                or task.used - c['block_used'] > c['growth']):
            raise ValueError('Task, source or boot storage guard failed')


def run_block(c, unit, deadline):
    """Run the selected science once, keeping collection independent of its exit."""
    root = Path(c['root'])
    here = root / unit
    here.mkdir()
    logs = here / 'logs'
    logs.mkdir()
    conf = SCOPE[unit]
    sup = supervisor()
    env = sup.isolated_env(4)
    for n in ('tmp', 'cache', 'numba'):
        (here / n).mkdir()
    env.update(NUMBA_NUM_THREADS='4', NUMBA_CACHE_DIR=str(here / 'numba'), TMPDIR=str(here / 'tmp'),
               XDG_CACHE_HOME=str(here / 'cache'), HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1',
               E034_HASH_CONFIG=str(here / 'tmp/hash-cli-config'))
    begin = time.time()
    result = dict(unit=unit, start_epoch=begin, deadline_epoch=deadline, stages=[],
                  status='FAILED', science_completed=False, truth_accessed=False)
    current = dict(c, root=str(here), review_deadline_epoch=deadline,
                   block_used=shutil.disk_usage(MOUNT).used, growth=conf['growth'])
    shared = root / 'semibin-runtime'

    def stage(name, python, script, *args, cap=None, reserve=conf['delivery'], lib=None, cores=4):
        remaining = deadline - time.time() - reserve
        if cap is not None:
            remaining = min(cap, remaining)
        if remaining < 5:
            raise TimeoutError('Cumulative block cannot cover ' + name)
        affinity = ','.join(map(str, sorted(os.sched_getaffinity(0))[:cores]))
        argv = ['/usr/bin/taskset', '-c', affinity, python, '-I', '-B', ROOT / 'scripts' / script, *args]
        guest(c, unit, name)
        logfile = logs / (name + '.log')
        context = dict(env, LD_LIBRARY_PATH=str(lib)) if lib is not None else env
        try:
            sup.supervise(argv, logfile, remaining, conf['rss'], context, sample_root=os.getpid())
        finally:
            receipt = logfile.with_suffix('.exit.json')
            result['stages'].append(dict(stage=name, actual_exit=read(receipt) if receipt.is_file() else None))

    d = DiskGuard(current)
    try:
        if shutil.disk_usage(MOUNT).free < RESERVE + conf['growth']:
            raise ValueError('Full prospective block and reserve do not fit the mounted task disk')
        d.start()
        if unit.startswith('semibin-'):
            def native(name, *args, **kwargs):
                stage(name, SYSTEM, 'e040_semibin.py', *args, '--shared', shared, **kwargs)

            if not shared.exists():
                if c.get('recovery'):
                    native('runtime-reuse-qualification', 'reuse-setup',
                           '--earlier', c['recovery']['earlier_root'], cap=1800)
                else:
                    native('runtime-setup', 'setup', cap=1800)
            if not (shared / 'tiny').exists():
                native('actual-ten-BAM-tiny', 'tiny', '--out', shared / 'tiny', cap=1200)
            if not (shared / 'tiny/completed.json').is_file():
                raise ValueError('Native ten-BAM writer and reader gate required before community BAM work')
            for i in range(10):
                native(f'verify-BAM-{i:02}', 'bam', '--unit', unit,
                       '--index', str(i), '--out', here / f'bam-{i:02}', cap=2700)
            native('native-fit-and-independent-export-audit', 'fit', '--unit', unit,
                   '--out', here, '--deadline', str(deadline))
        else:
            def tax(name, *args, **kwargs):
                stage(name, TAX_PYTHON, 'e040_taxonomy.py', *args, '--root', here, **kwargs)

            tax('retained-index-inputs-and-Oral-pilot', 'qualify', '--deadline', str(deadline),
                cap=5400, lib=TAX_LOADER, cores=8)
            tax('full-Oral-annotation', 'annotate', '--deadline', str(deadline - conf['delivery']),
                lib=TAX_LOADER, cores=8)
            for name in TAX_STAGES:
                tax(name, 'stage', '--stage', name)
                if name == 'view-cache':
                    tax('view-schedule-and-fit-gate', 'fit-gate', '--deadline', str(deadline), cap=900)
            tax('original-inputs-after-all-seals', 'after', cap=1200)
        result['science_completed'] = read(here / 'audit.json')['status'] == 'PASS'
    except Exception as error:
        result['error'] = repr(error)
        traceback.print_exc()
    finally:
        if d.file:
            result['filesystem_science'] = d.close()
            if result['filesystem_science']['monitor_error']:
                result['science_completed'] = False
    write(here / 'science.json', result)
    collection_disk = DiskGuard(current)
    collection_disk.path = logs / 'filesystem-collection.jsonl'
    try:
        collection_disk.start()
        stage('collect-verify-private-readback', SYSTEM, 'e040_phase.py',
              '--config', root / 'config.json', '--collect', unit, reserve=120)
        result['collection'] = read(here / 'collection-delivery.json')
    except Exception as error:
        result['collection_error'] = repr(error)
        traceback.print_exc()
    finally:
        if collection_disk.file:
            result['filesystem_collection'] = collection_disk.close()
    result['status'] = ('SUCCESS' if result['science_completed'] and result.get('collection')
                        and not result['filesystem_collection']['monitor_error'] else 'FAILED')
    result['end_epoch'] = time.time()
    publish(result, here / 'completion.json')
    storage_upload(here / 'completion.json', c['archive_prefix'] + unit + '/completion.json')
    return result


def collection(c, unit):
    """Pack verified outputs and explicitly identified source-bound intermediates."""
    import e035_collect as collector
    root = Path(c['root'])
    here = root / unit
    retained = here / 'collection-input'
    work, evidence = retained / 'work', retained / 'evidence'
    work.mkdir(parents=True)
    evidence.mkdir()
    skipped = {}

    def copy_closed(source, destination):
        """Copy closed controls across the source/task mount boundary."""
        if source.is_symlink() or source.stat().st_size > 4 * 1024 ** 2:
            raise ValueError('Unbounded or linked source control')
        shutil.copyfile(source, destination)
        if binding(source) != binding(destination):
            raise ValueError('Closed evidence copy differs')

    for name in ('config.json', 'host.json', 'started.json', 'release.json'):
        f = root / name
        (evidence / name).hardlink_to(f)
    for name in ('supervision.json', 'watchdog-live-before-release.json', 'actual-child-oom.log',
                 'watchdog-native-tests.log'):
        f = root / 'logs' / name
        if f.is_file():
            copy_closed(f, evidence / name)
    sources = lock_sources()
    for name in sources:
        dest = evidence / 'source' / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        copy_closed(ROOT / name, dest)
        if binding(dest) != sources[name]:
            raise ValueError('Executed source copy differs')
    copy_closed(EXP / 'source-lock.json', evidence / 'source-lock.json')
    if c.get('recovery'):
        previous = Path(c['recovery']['earlier_root'])
        for name in ('completion.json', 'parent-exit.json', 'semibin-e009/completion.json',
                     'semibin-e009/logs/runtime-setup.log', 'semibin-e009/logs/runtime-setup.exit.json',
                     'semibin-e009/logs/runtime-reuse-qualification.exit.json',
                     'semibin-e009/logs/actual-ten-BAM-tiny.log',
                     'semibin-e009/logs/actual-ten-BAM-tiny.exit.json',
                     'semibin-e009/logs/collect-verify-private-readback.log',
                     'oral-taxonomy/operational-pause.json', 'oral-taxonomy/completion.json'):
            p = previous / name
            if p.is_file():
                dest = evidence / 'prior' / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                copy_closed(p, dest)
    allow_runtime = {'runtime.json', 'tiny/completed.json', 'tiny/audit.json'}

    def stage_file(p, rel):
        dest = work / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.hardlink_to(p)

    if unit.startswith('semibin-'):
        for name in allow_runtime:
            f = root / 'semibin-runtime' / name
            if f.is_file():
                stage_file(f, 'native-runtime/' + name)
    for f in sorted(here.rglob('*')):
        if not f.is_file() or f.is_relative_to(retained):
            continue
        rel = f.relative_to(here)
        if rel.parts[0] in ('tmp', 'cache', 'numba', 'return') or '.snakemake' in rel.parts:
            continue
        if f.name.startswith(('collect-verify-private-readback.', 'filesystem-collection.')):
            continue
        if (f.suffix in ('.bam', '.csi', '.bai') or rel.as_posix() in
                ('query/queries.fna', 'pilot/queries.fna', 'tree-shape/state.pt')):
            skipped[rel.as_posix()] = dict(bytes=f.stat().st_size,
                reason='Verified source-bound or partial intermediate stays on the task disk; excluded from export')
            continue
        if f.is_symlink():
            raise ValueError('Unexpected scientific artifact symlink')
        stage_file(f, rel)
    write(work / 'return-scope.json', dict(status='PASS', outside_archive=skipped,
          index_and_original_DNA_are_external=True, complete_new_result_outputs=True,
          no_fallback_to_larger_export=True))
    collector.AGGREGATE = SCOPE[unit]['export'] - 2 * 1024 ** 2
    returns = here / 'return'
    collector.pack(work, evidence, returns)
    files = [p for p in returns.rglob('*') if p.is_file() and not any(
        n.startswith('stage-') for n in p.relative_to(returns).parts)]
    cap = SCOPE[unit]['export']
    if sum(f.stat().st_size for f in files) > cap:
        raise ValueError('Complete returned evidence exceeds the predeclared export scope')
    deliveries = {}
    for f in files:
        name = f.relative_to(returns).as_posix()
        deliveries[name] = storage_upload(f, c['archive_prefix'] + unit + '/return/' + name)
    publish(dict(status='PASS', all_members_and_aliases_verified=True, deliveries=deliveries,
                 aggregate_bytes=sum(f.stat().st_size for f in files)),
            here / 'collection-delivery.json')


def close_parent(path):
    """Deliver actual systemd main-process exit and independent closed terminal."""
    c = read(path)
    root = Path(c['root'])
    value = record(c, os.environ)
    value.update(boot_id=BOOT.read_text().strip(), config=binding(path), started=read(root / 'started.json'))
    publish(value, root / 'parent-exit.json')
    proof = storage_upload(root / 'parent-exit.json', c['archive_prefix'] + 'parent-exit.json')
    terminal = root / 'terminal.log'
    snapshot = root / 'parent-terminal.snapshot.log'
    shutil.copyfile(terminal, snapshot)
    proof = dict(parent=proof, terminal=storage_upload(snapshot, c['archive_prefix'] + 'parent-terminal.log'))
    publish(proof, root / 'parent-exit-delivery.json')
    storage_upload(root / 'parent-exit-delivery.json', c['archive_prefix'] + 'parent-exit-delivery.json')


def run(path):
    """Wait held, verify current release, execute and close separately priced blocks."""
    c = read(path)
    root = scope(c)
    process, boot = identity(os.getpid()), BOOT.read_text().strip()
    publish(dict(pid=os.getpid(), identity=process, boot_id=boot, epoch=time.time()), root / 'started.json')
    guest(c, 'controller', 'waiting for current-boot supervision', 'HELD')
    release = root / 'release.json'
    while not release.is_file():
        if time.time() >= c['setup_deadline_epoch']:
            raise TimeoutError('Current setup/release clock expired')
        time.sleep(.25)
    release_proof(c, path, read(release), read(root / 'logs/watchdog-live-before-release.json'), process, boot)
    got = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    dirty = subprocess.check_output(['git', 'status', '--porcelain'], cwd=ROOT, text=True)
    if got != c['source_commit'] or dirty:
        raise ValueError('Exact clean source changed before release')
    lock_sources()
    first = True
    results = {}
    for unit in c['units']:
        origin = c['vm_start_epoch'] if first else time.time()
        deadline = min(c['review_deadline_epoch'], origin + SCOPE[unit]['seconds'])
        try:
            summary = run_block(c, unit, deadline)
            results[unit] = dict(status=summary['status'], start_epoch=origin,
               end_epoch=time.time(), science_completed=summary['science_completed'],
               output=binding(root / unit / 'completion.json'))
        except Exception as err:
            traceback.print_exc()
            results[unit] = dict(status='FAILED_WITHOUT_DELIVERY', error=repr(err), start_epoch=origin,
                                 end_epoch=time.time(), science_completed=False)
        first = False
    success = all(s['status'] == 'SUCCESS' for s in results.values())
    outcome = dict(status='SUCCESS' if success else 'PARTIAL_OR_FAILED', runs=results,
                   source=c['source_commit'], archive_prefix=c['archive_prefix'],
                   vm_start_epoch=c['vm_start_epoch'], epoch=time.time(), config=binding(path))
    publish(outcome, root / 'completion.json')
    storage_upload(root / 'completion.json', c['archive_prefix'] + 'completion.json')
    guest(c, 'controller', 'closed and delivered', outcome['status'])
    return 0 if success else 1


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', type=Path, required=True)
    p.add_argument('--collect', choices=tuple(SCOPE))
    p.add_argument('--parent-exit', action='store_true')
    a = p.parse_args()
    if a.collect:
        collection(read(a.config), a.collect)
    elif a.parent_exit:
        close_parent(a.config)
    else:
        sys.exit(run(a.config))

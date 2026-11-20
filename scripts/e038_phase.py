#!/usr/bin/env python3
"""Supervise the bounded E038 native qualification, conditional fit and return."""
import argparse
from datetime import datetime
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import traceback
import urllib.request

ROOT = Path(__file__).absolute().parents[1]
EXP = ROOT / 'experiments/E038-indexed-taxonomy'
sys.path.insert(0, str(ROOT / 'scripts'))
from e009_exit_watchdog import identity
from e009_owner import supervisor
from e021_control_json import publish
from e021_portable_node import storage_upload
from e024_coverage import binding, write
from e033_recovery import DiskHistory
from e037_exit import record

GIB = 1024 ** 3
MOUNT = Path('/srv/dl_binner/experiments/e037/taxonomy-20261114T152801Z-915a738/task')
BUCKET = 'gs://dl-binner-archive-167650584170/e038/'
FROZEN = 'ab0ada4f09f7ee68f63d26d8ef08a4460e6f930b'
RANGE_REVIEW = 'd12dc29'
RANGE_PROVIDER_SECONDS = 33 * 3600 + 900
REUSED_PROVIDER_SECONDS = 33 * 3600 + 2700
QUALIFIED_PROVIDER_SECONDS = 24 * 3600 + 900
QUALIFIED_CLOSURE = EXP / 'qualified-observed.json'


def clock(s):
    """Convert control-plane ISO times without using the guest timezone."""
    return datetime.fromisoformat(s).timestamp()


def financial(f, now):
    """Admit only the recently observed, fully covered E038 service set."""
    end = clock('2026-11-26T00:00:00+01:00')
    if (f['status'] != 'PASS_E038_CREDIT_ONLY' or f['ceiling_USD'] != 25
            or f['real_money_authorized'] is not False or f['retention_end_epoch'] != end
            or not 0 <= now - f['credit_checked_epoch'] <= 7200
            or not 0 <= now - f['checked_epoch'] <= 7200
            or not math.isfinite(f['complete_E038_estimate_USD'])
            or not 0 < f['complete_E038_estimate_USD'] <= 25
            or not 0 < f['DKK_per_USD'] < 10 or f['delayed_usage_reserve_USD'] < 35
            or f['credit_expiry_epoch'] <= clock('2026-12-03T00:00:00+01:00')
            or not math.isfinite(f['welcome_remaining_DKK'])
            or f['welcome_remaining_DKK'] / f['DKK_per_USD'] <=
               f['ceiling_USD'] + f['delayed_usage_reserve_USD'] + f['protected_existing_reserve_USD']
            or now + f.get('allocation_limit_seconds', 108900) >= end):
        raise ValueError('Fresh E038 $25 credit/retention case did not pass')


def validate(c, now=None):
    """Bind this held parent to a fresh allocation, exact source and canonical disk."""
    now = time.time() if now is None else now
    r = Path(c['root'])
    financial(c['financial'], now)
    origin = c['vm_start_epoch']
    seconds = 108900
    if 'qualified_recovery' in c:
        origin = c['allocation_start_epoch']
        seconds = QUALIFIED_PROVIDER_SECONDS
        observed = json.loads(QUALIFIED_CLOSURE.read_text())
        prior = observed['native_reuse']
        f = c['financial']
        if ('range_recovery' in c or 'range_probe' in c
                or c['qualified_recovery'] != binding(QUALIFIED_CLOSURE)
                or f['allocation_limit_seconds'] != seconds or c['provider_seconds'] != seconds
                or not c['vm_start_epoch'] < origin or c['vm_start_epoch'] != prior['original_start_epoch']
                or prior['root'] not in {v['root'] for v in c['recovery']['attempts']}
                or not math.isclose(f['prior_allocation_seconds'], observed['cost']['historical_VM_seconds'])
                or not math.isclose(f['compute_upper_USD'],
                    (f['prior_allocation_seconds'] + seconds) / 3600 * f['compute_CPU_RAM_IP_per_hour_USD'])):
            raise ValueError('E038 qualification continuation lacks its closed phase and complete priced clock')
    if 'range_recovery' in c:
        origin = c['allocation_start_epoch']
        seconds = REUSED_PROVIDER_SECONDS if 'range_probe' in c else RANGE_PROVIDER_SECONDS
        f = c['financial']
        if (f['allocation_limit_seconds'] != seconds or c['provider_seconds'] != seconds
                or not c['vm_start_epoch'] < origin
                or f['prior_allocation_seconds'] <= 0
                or not math.isclose(f['compute_upper_USD'],
                    (f['prior_allocation_seconds'] + seconds) / 3600 * f['compute_CPU_RAM_IP_per_hour_USD'])
                or c['range_recovery'] not in c['recovery']['attempts']):
            raise ValueError('E038 revised clock lacks its prior allocation/phase binding')
        if 'range_probe' in c and c['range_probe'] not in c['recovery']['attempts']:
            raise ValueError('Reused range probe is not in the stopped phase inventory')
    if (r.parent != MOUNT / 'e038' or not r.name.startswith('indexed-')
            or c['repo'] != str(ROOT) or c['science_source'] != FROZEN
            or c['service_name'] != 'e038-' + r.name
            or c['archive_prefix'] != BUCKET + r.name + '/'
            or not c['review_deadline_epoch'] <= origin + seconds - 900
            or not c['review_deadline_epoch'] < c['provider_deadline_epoch'] <= origin + seconds
            or c['provider_deadline_epoch'] != c['allocation_start_epoch'] + c['provider_seconds']
            or c['setup_deadline_epoch'] != origin + 3600
            or not c['vm_start_epoch'] <= c['allocation_start_epoch'] <= now < c['setup_deadline_epoch']
            or c['provider_deadline_epoch'] >= c['financial']['retention_end_epoch']
            or c['limits'] != json.loads((EXP / 'native-plan.json').read_text())
            or c['source_filesystem'] != '/srv/dl_binner' or c['task_filesystem'] != str(MOUNT)
            or c['initial_filesystem_device'] != os.stat(r).st_dev):
        raise ValueError('E038 allocation, source or device contract differs')


class Devices(DiskHistory):
    """Sample both protected filesystems, with separate reference/other growth caps."""
    def sample(self):
        c = self.c
        root = Path(c['root'])
        task = shutil.disk_usage(MOUNT)
        source = shutil.disk_usage(c['source_filesystem'])
        if os.stat(MOUNT).st_dev != c['initial_filesystem_device']:
            raise ValueError('E038 canonical task device changed')
        ref = root / 'reference'
        # Hard-linked companions occupy the same physical file.
        unique = {}
        if ref.exists():
            for f in ref.glob('*/*'):
                if f.is_file():
                    st = f.stat()
                    unique[st.st_ino] = st.st_blocks * 512
        reference = sum(unique.values())
        self.record(dict(epoch=time.time(), task_used=task.used, task_free=task.free,
                         source_free=source.free, reference_physical_bytes=reference))
        if min(task.free, source.free) < 25 * GIB:
            raise ValueError('E038 separate 25 GiB reserves crossed')
        if task.used - c['initial_filesystem_used_bytes'] - reference > 52 * GIB:
            raise ValueError('E038 nonreference task growth exceeded 52 GiB')


def status(c, stage, state='RUNNING'):
    """Publish a small live pointer, independent of the completion proof."""
    endpoint = 'http://metadata.google.internal/computeMetadata/v1/instance/guest-attributes/e038-candidate/status'
    value = dict(status=state, stage=stage, root=c['root'], source=c['source_commit'],
                 archive_prefix=c['archive_prefix'], epoch=time.time())
    print('E038_STAGE', json.dumps(value), flush=True)
    q = urllib.request.Request(endpoint, data=json.dumps(value).encode(), method='PUT',
                              headers={'Metadata-Flavor': 'Google', 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(q, timeout=3) as response:
            response.read(1024)
    except OSError as error:
        print('E038_GUEST_STATUS_UNAVAILABLE', repr(error), flush=True)


def verify_release(c, cfg, release, current, watch, boot):
    """Refuse any release without the matching config, provider STOP and live parent."""
    if (release['config'] != binding(cfg) or release['boot_id'] != boot
            or release['process'] != current or watch['decision'] != 'workflow alive'
            or current != watch['expected_process'] or current != watch['observed_process']
            or watch['boot_id'] != boot or release['source'] != c['source_commit']
            or release['provider_stop_epoch'] != c['provider_deadline_epoch']
            or release['provider_seconds'] != c['provider_seconds'] or release['provider_status'] != 'RUNNING'
            or release['provider_action'] != 'STOP' or release['supervision'] != binding(
                Path(c['root']) / 'logs/supervision.json')):
        raise ValueError('E038 held release does not bind the current parent/watchdog/provider')


def source_members(c):
    """Check every frozen science and prospective operational source byte."""
    lock = json.loads((EXP / 'source-lock.json').read_text())
    predecessor = EXP.parent / 'E035-confidence-taxonomy/source-lock.json'
    if binding(predecessor) != lock['predecessor']:
        raise ValueError('Old scientific source lock drift')
    members = json.loads(predecessor.read_text())['files']
    members.update({k: v['after'] for k, v in lock['overrides'].items()})
    members.update(lock['files'])
    names = [predecessor, EXP / 'source-lock.json', EXP / 'native-operations-lock.json']
    if binding(names[-1]) != c['operations_lock']:
        raise ValueError('E038 prospective native source lock differs')
    operations = json.loads(names[-1].read_text())
    if operations['science_commit'] != FROZEN or operations['source_lock'] != binding(names[1]):
        raise ValueError('E038 science/operations cross-binding differs')
    members.update(operations['files'])
    members.update({str(f.relative_to(ROOT)): binding(f) for f in names})
    for name, proof in members.items():
        if binding(ROOT / name) != proof:
            raise ValueError('Frozen source differs: ' + name)
    return members


def linked_files(source, destination, skip_scheduler=False, compact_copy=False):
    """Stage closed regular files on the same disk without duplicate allocations."""
    skipped = []
    for path in sorted(source.rglob('*')):
        relative = path.relative_to(source)
        if skip_scheduler and '.snakemake' in relative.parts:
            if path.is_file():
                skipped.append(str(relative))
            continue
        if path.is_symlink():
            raise ValueError('Unexpected scientific link: ' + str(path))
        if path.is_file():
            target = destination / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            if compact_copy:
                if path.stat().st_size > 64 * 1024 ** 2:
                    raise ValueError('Compact control exceeds its 64 MiB cap')
                shutil.copyfile(path, target)
                if binding(path) != binding(target):
                    raise ValueError('Closed compact control copy differs')
            else:
                target.hardlink_to(path)
    return skipped


def return_projection(work):
    """Bound present unique bytes, individual members and budget for future outputs."""
    unique = {}
    for f in work.rglob('*'):
        if f.is_file() and '.snakemake' not in f.parts:
            st = f.stat()
            if f.is_symlink() or st.st_size > 1.5 * GIB:
                raise ValueError('Prospective return contains an unsupported member')
            unique[(st.st_dev, st.st_ino)] = st.st_size
    actual = sum(unique.values())
    future = 2 * GIB
    if actual + future > 4 * GIB:
        raise ValueError('Actual prefit companions and reserved return bytes exceed 4 GiB')
    return dict(status='PASS', actual_staged_unique_inode_bytes=actual,
                remaining_fit_export_and_evidence_allowance_bytes=future,
                planned_max_bytes=actual + future, effective_delivery_byte_cap=4 * GIB)


def deliver_files(files, root, ledger, prefix, upload=storage_upload):
    """Save one exclusive generation/readback receipt per returned object."""
    deliveries = {}
    ledger.mkdir()
    for number, f in enumerate(sorted(files)):
        name = f.relative_to(root).as_posix()
        deliveries[name] = upload(f, prefix + name)
        publish(dict(name=name, delivery=deliveries[name]), ledger / f'{number:04d}.json')
    return deliveries


def collect(c, outcome):
    """Close all work, failure journals and source before private upload/readback."""
    import e035_collect as collector
    r = Path(c['root'])
    evidence = r / 'sealed-evidence'
    evidence.mkdir()
    for name in ['config.json', 'host.json', 'started.json', 'release.json', 'science.json',
                 'science-release.json', 'filesystem-summary.json']:
        f = r / name
        if f.is_file():
            (evidence / name).hardlink_to(f)
    native_root = r
    admitted = r / 'gates/verified-index-and-pilot.json'
    if 'qualified_recovery' in c and admitted.is_file():
        native_root = Path(json.loads(admitted.read_text())['source_root'])
        closure = json.loads(QUALIFIED_CLOSURE.read_text())
        if native_root != Path(closure['native_reuse']['root']) or native_root.parent != MOUNT / 'e038':
            raise ValueError('Closed native qualification cannot be located for return')
    for name in ['range-schedule.json', 'compressed-complete.json']:
        f = native_root / 'reference' / name
        if f.is_file():
            (evidence / name).hardlink_to(f)
    for name in ['gates', 'logs']:
        linked_files(r / name, evidence / name, compact_copy=True)
    for attempt in c.get('recovery', {}).get('attempts', []):
        old = Path(attempt['root'])
        if old.parent != MOUNT / 'e038' or binding(old / 'completion.json') != attempt['completion']:
            raise ValueError('Earlier failed journal identity differs')
        retained = evidence / 'previous-attempts' / old.name
        retained.mkdir(parents=True)
        for name in ['config.json', 'host.json', 'release.json', 'science.json', 'completion.json',
                     'parent-exit.json', 'parent-exit-delivery.json', 'collection-filesystem-summary.json']:
            f = old / name
            if f.is_file():
                shutil.copyfile(f, retained / name)
        for name in ['gates', 'logs']:
            linked_files(old / name, retained / name, compact_copy=True)
        for name in ['build.log', 'build.exit.json']:
            f = old / 'tiny/reference' / name
            if f.is_file():
                shutil.copyfile(f, retained / ('tiny-' + name))
    for name in ['plan.json', 'original-inputs-before.json', 'fit-admission.json']:
        f = r / 'comparison' / name
        if f.is_file():
            (evidence / name).hardlink_to(f)
    shape = r / 'full-tree/completed.json'
    if shape.is_file():
        (evidence / 'native-tree-probe.json').hardlink_to(shape)
    # The active collection logs and parent terminal are delivered after closure.
    for relative in ['reference/publisher', 'reference/admission', 'raw-cache', 'metabuli-libs', 'tiny']:
        origin = native_root if relative.startswith('reference/') else r
        for f in (origin / relative).rglob('*'):
            if (not f.is_file() or f.is_symlink() or '.snakemake' in f.parts
                    or not (f.suffix in ['.log', '.json', '.jsonl']
                            or relative == 'reference/admission' and f.suffix == '.dmp')):
                continue
            dest = evidence / f.relative_to(origin)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.hardlink_to(f)
    members = source_members(c)
    for name, proof in members.items():
        p = evidence / 'source' / name
        p.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, p)
        if binding(p) != proof:
            raise ValueError('Executed source copy differs')
    write(evidence / 'executed-source-members.json', members)
    work = r / 'return-work'
    work.mkdir()
    skips = linked_files(r / 'comparison/work', work, skip_scheduler=True)
    linked_files(native_root / 'pilot', work / 'native-admissions/pilot')
    write(work / 'return-scope.json', dict(science_completed=outcome['science_completed'],
          omitted_snakemake_scheduler_metadata=skips,
          external_reference='Acquisition, materialization and native member identities retained; public bulk bytes stay on the task disk.',
          full_original_query_index_and_raw_retained_if_classified=True))
    returned = r / 'return'
    collector.AGGREGATE = 4 * GIB
    proof = collector.pack(work, evidence, returned)
    files = [f for f in returned.rglob('*') if f.is_file() and not any(
        p.startswith('stage-') for p in f.relative_to(returned).parts)]
    total = sum(f.stat().st_size for f in files)
    if total > 4 * GIB:
        raise ValueError('Complete E038 delivery exceeds 4 GiB')
    deliveries = deliver_files(files, returned, r / 'delivery-ledger',
                              c['archive_prefix'] + 'comparison/')
    publish(dict(status='PASS', deliveries=deliveries, aggregate_export_bytes=total,
                 complete_work_members=len(proof['all_work_members']), all_aliases_verified=True),
            r / 'collection-delivery.json')


def finish(path):
    """Capture the actual systemd exit separately and deliver its closed summary."""
    c = json.loads(path.read_text())
    r = Path(c['root'])
    if r.parent != MOUNT / 'e038' or c['archive_prefix'] != BUCKET + r.name + '/':
        raise ValueError('E038 phase exit path differs')
    proof = record(c, os.environ)
    proof.update(boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
                 config=binding(path), started=json.loads((r / 'started.json').read_text())
                 if (r / 'started.json').exists() else None)
    publish(proof, r / 'parent-exit.json')
    delivery = storage_upload(r / 'parent-exit.json', c['archive_prefix'] + 'parent-exit.json')
    publish(delivery, r / 'parent-exit-delivery.json')
    storage_upload(r / 'parent-exit-delivery.json', c['archive_prefix'] + 'parent-exit-delivery.json')


def recovered_setup(c, op):
    """Admit the passed owned runtime and binary directly from the old attempt."""
    setup = c['recovery']['setup']
    old = Path(setup['root'])
    if old.parent != MOUNT / 'e038' or binding(old / 'completion.json') != setup['completion']:
        raise ValueError('Original failed completion bytes differ')
    done = json.loads((old / 'completion.json').read_text())
    passed = ['owned-offline-install', 'native-runtime', 'exact-metabuli-binary']
    if (done['source'] != setup['source'] or done['science_completed']
            or done['original_start_epoch'] != c['vm_start_epoch']
            or [x['stage'] for x in done['stages']] != passed + [
                'actual-linux-tiny', 'collect-and-private-readback']):
        raise ValueError('Original run had different accepted-stage or science history')
    proof = {}
    for row in done['stages'][:3]:
        name, exit = row['stage'], row['actual_exit']
        path = old / 'logs' / (name + '.exit.json')
        if exit != json.loads(path.read_text()) or exit['exit_code'] != 0 or exit['stop_reason'] is not None:
            raise ValueError('Original passed native setup exit drift')
        proof[name] = binding(path)
    for name, b in op['payload'].items():
        if binding(old / 'payload' / name) != b:
            raise ValueError('Retained wheel or native executable archive drift')
    binary = old / 'metabuli'
    release = json.loads((EXP / 'reference-lock.json').read_text())
    native = json.loads((old / 'gates/runtime.json').read_text())
    if (binding(binary) != release['executables']['linux_x86_64_avx2']['binary']
            or native['package_files'] != op['runtime']['package_files']
            or native['status'] != 'PASS_COMPLETE_READONLY_BASE_AND_NEW_OWNED_PACKAGE'):
        raise ValueError('Retained native package/binary proof differs')
    return old / 'env/bin/python', binary, proof


def verify_stopped_transfer(c):
    """Reuse only the verified predecessor with no admitted publisher index or pilot."""
    prior = c['range_recovery']
    old = Path(prior['root'])
    for name, key in [('completion.json', 'completion'), ('parent-exit.json', 'parent'),
                      ('tiny/completed.json', 'tiny'), ('gates/before.json', 'original_inputs')]:
        if old.parent != MOUNT / 'e038' or binding(old / name) != prior[key]:
            raise ValueError('Stopped transfer evidence differs: ' + name)
    done = json.loads((old / 'completion.json').read_text())
    expected = [('native-runtime', 0), ('native-metabuli-loader', 0), ('actual-linux-tiny', 0),
                ('publisher-transport', 0), ('prepare-plan', 0), ('retained-inputs-before', 0),
                ('publisher-index-acquire-and-validate', 1), ('collect-and-private-readback', 0)]
    if (done['source'] != prior['source'] or done['status'] != 'FAILED' or done['science_completed']
            or done['original_start_epoch'] != c['vm_start_epoch']
            or [(s['stage'], s['actual_exit']['exit_code']) for s in done['stages']] != expected
            or (old / 'reference/index').exists() or (old / 'reference/admission').exists()
            or (old / 'pilot').exists()
            or json.loads((old / 'parent-exit.json').read_text())['numeric_exit_code'] != 1
            or json.loads((old / 'tiny/completed.json').read_text())['status'] != 'PASS'):
        raise ValueError('Retained stopped index attempt has a different execution history')
    return old


def verify_prior_qualification(c, before):
    """Bind the exact closed full-index and paired-pilot receipts without replay."""
    observed = json.loads(QUALIFIED_CLOSURE.read_text())
    proof = observed['native_reuse']
    old = Path(proof['root'])
    if old.parent != MOUNT / 'e038' or old.name != observed['phase']:
        raise ValueError('Qualified source is outside the original task disk')
    for name, expected in (proof['files'] | {'completion.json': proof['completion'],
                                           'parent-exit.json': proof['parent']}).items():
        f = old / name
        if f.is_symlink() or binding(f) != expected:
            raise ValueError('Closed native qualification member differs: ' + name)
    done = json.loads((old / 'completion.json').read_text())
    parent = json.loads((old / 'parent-exit.json').read_text())
    q = json.loads((old / 'pilot/qualification.json').read_text())
    index = old / 'reference/admission/database.json'
    admission = json.loads(index.read_text())
    expected_stages = [(name, 0) for name in proof['passed_stages']] + [
        (proof['failed_stage'], 1), ('collect-and-private-readback', 0)]
    if (done['source'] != proof['source'] or done['science_source'] != FROZEN
            or done['phase'] != old.name or done['status'] != 'FAILED' or done['science_completed']
            or done['comparisons'] != 0 or done['original_start_epoch'] != c['vm_start_epoch']
            or parent['numeric_exit_code'] != 1 or parent['config'] != done['config']
            or done['config'] != proof['files']['config.json']
            or [(s['stage'], s['actual_exit']['exit_code']) for s in done['stages']] != expected_stages
            or binding(before) != proof['files']['gates/before.json']
            or any((old / n).exists() for n in ['science-release.json', 'raw-cache', 'comparison/work'])
            or q['status'] != 'PASS' or q != observed['matched_Metabuli_pilot']
            or q['database'] != binding(index) or admission['synthetic_reference']
            or admission['publisher']['lock'] != binding(EXP / 'reference-lock.json')
            or q['cold']['raw'] != q['warm']['raw']):
        raise ValueError('Closed qualification, input and no-science proof differs')
    for subdir, inventory in [('index', admission['files']), ('publisher', {
            k: v['file'] for k, v in admission['publisher']['downloads'].items()})]:
        for name, expected in inventory.items():
            f = old / 'reference' / subdir / name
            if f.is_symlink() or not f.is_file() or f.stat().st_size != expected['bytes']:
                raise ValueError('Retained native reference is incomplete: ' + name)
    return old, dict(status='PASS_VERIFIED_READONLY_REUSE', source_root=str(old),
                     source_commit=proof['source'], closure=binding(QUALIFIED_CLOSURE),
                     native_index=binding(index), pilot=binding(old / 'pilot/qualification.json'),
                     receipt_members=len(proof['files']),
                     unpacked_index_rehash_required_by_full_annotation=True,
                     publisher_payloads_retained_without_recopy=True, no_acquisition_or_pilot_replay=True)


def run(cfg):
    """Run the fixed one-community sequence and independently bounded collection."""
    c = json.loads(cfg.read_text())
    validate(c)
    r = Path(c['root'])
    sup = supervisor()
    env = sup.isolated_env(4)
    env.update(NUMBA_NUM_THREADS='4', NUMBA_CACHE_DIR=str(r / 'numba-cache'),
               TMPDIR=str(r / 'tmp'), XDG_CACHE_HOME=str(r / 'xdg'),
               HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1',
               E034_HASH_CONFIG=str(r / 'tmp/hash-cli-config'),
               E038_RELEASE_FILE=str(r / 'science-release.json'))
    review = c['review_deadline_epoch']
    p = r / 'comparison/plan.json'
    python = r / 'env/bin/python'
    original = json.loads((EXP / 'reuse-lock.json').read_text())
    references = r / 'reference'
    data = references / 'admission/database.json'
    binary = r / 'metabuli'
    installed = original['workflow_python']
    current = identity(os.getpid())
    boot = Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    publish(dict(pid=os.getpid(), identity=current, boot_id=boot, epoch=time.time()), r / 'started.json')
    outcome = dict(status='FAILED', phase=r.name, source=c['source_commit'], science_source=FROZEN,
                   science_completed=False, comparisons=0, stages=[])
    devices = Devices(c)

    def command(label, argv, reserve=7200, seconds=None, provider_lib=None):
        here = time.time()
        available = review - here - reserve
        if seconds is not None:
            available = min(available, seconds)
        if available <= 0:
            raise TimeoutError('Clock cannot admit ' + label)
        log = r / 'logs' / (label + '.log')
        status(c, label)
        try:
            environment = env if provider_lib is None else dict(env, LD_LIBRARY_PATH=str(provider_lib))
            return sup.supervise(argv, log, available, 52_000_000_000, environment, sample_root=os.getpid())
        finally:
            exit_proof = log.with_suffix('.exit.json')
            outcome['stages'].append(dict(stage=label, log=str(log),
                actual_exit=json.loads(exit_proof.read_text()) if exit_proof.is_file() else None))

    def worker(label, script, *args, **kwargs):
        return command(label, [python, '-I', '-B', ROOT / 'scripts' / script, *args], **kwargs)

    try:
        release = r / 'release.json'
        while not release.exists():
            if time.time() >= c['setup_deadline_epoch']:
                raise TimeoutError('Current held setup clock expired')
            time.sleep(.2)
        watch = json.loads((r / 'logs/watchdog-live-before-release.json').read_text())
        verify_release(c, cfg, json.loads(release.read_text()), current, watch, boot)
        source_members(c)
        if (subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
                != c['source_commit'] or subprocess.check_output(
                    ['git', 'status', '--porcelain'], cwd=ROOT, text=True).strip()):
            raise ValueError('Exact clean native source required')
        devices.start()
        old = json.loads((EXP.parent / 'E033-multiscale-bam/reuse-lock.json').read_text())
        base, runtime = old['native_dependency_base'], old['native_runtime_reference']
        gates = r / 'gates'
        payload = r / 'payload'
        op = json.loads((EXP / 'native-operations-lock.json').read_text())
        pysam = Path(op['pysam_wheel_path'])
        runtime_lock = gates / 'runtime-lock.json'
        write(runtime_lock, op['runtime'])
        if c.get('recovery'):
            python, binary, setup = recovered_setup(c, op)
            write(gates / 'retained-passed-setup.json', dict(status='PASS_VERIFIED_REUSE', exits=setup,
                  old_runtime=str(python), old_binary=str(binary), no_reinstall_or_recopy=True))
        else:
            for name, b in op['payload'].items():
                if binding(payload / name) != b:
                    raise ValueError('Native payload differs ' + name)
            wheel = payload / 'dl_binner-0.1.0.dev11-py3-none-any.whl'
            command('owned-offline-install', [Path(base) / 'bin/python', '-I', '-B',
                    ROOT / 'scripts/e033_install.py', '--base', base, '--destination', r / 'env',
                    '--wheel', wheel, '--pysam-wheel', pysam, '--lock', runtime_lock,
                    '--output', gates / 'install.json'], seconds=600)
            worker('exact-metabuli-binary', 'e038_metabuli_reference.py', 'install', '--archive',
                   payload / 'metabuli-linux-avx2-1.1.1.tar.gz', '--platform', 'linux_x86_64_avx2',
                   '--output', binary, seconds=60)
        worker('native-runtime', 'e035_pool_runtime.py', '--base', base, '--reference', runtime,
               '--candidate-lock', runtime_lock, '--pysam-wheel', pysam,
               '--output', gates / 'runtime.json', seconds=900)
        native_libs = r / 'metabuli-libs'
        extra = []
        if c.get('loader_reuse'):
            retained = Path(c['loader_reuse'])
            if retained.parent != MOUNT / 'e038':
                raise ValueError('Foreign previously extracted loader libraries')
            payload = retained / 'payload'
            extra = ['--retained', retained / 'metabuli-libs']
        worker('native-metabuli-loader', 'e038_native.py', '--action', 'linker',
               '--binary', binary, '--payload', payload, '--output', native_libs, *extra, seconds=120)
        linked = json.loads((native_libs / 'completed.json').read_text())
        if linked['status'] != 'PASS_NATIVE_LOADER':
            raise ValueError('Native Metabuli version/library admission missing')
        write(gates / 'native-metabuli-loader.json', linked)
        provider = dict(provider_lib=linked['library_path'])
        stopped = None
        prior_qualified = 'qualified_recovery' in c
        if 'range_recovery' in c:
            stopped = verify_stopped_transfer(c)
            write(gates / 'retained-linux-tiny.json', dict(status='PASS_VERIFIED_REUSE',
                  previous=c['range_recovery'], no_replay=True))
        elif prior_qualified:
            closed = json.loads(QUALIFIED_CLOSURE.read_text())['native_reuse']
            old_tiny = Path(closed['root']) / 'gates/retained-linux-tiny.json'
            if binding(old_tiny) != closed['files']['gates/retained-linux-tiny.json']:
                raise ValueError('Prior admitted Linux tiny receipt differs')
            write(gates / 'retained-linux-tiny.json', dict(status='PASS_VERIFIED_REUSE',
                  prior_closed_binding=binding(old_tiny), previous=closed['root'], no_replay=True))
        else:
            worker('actual-linux-tiny', 'e038_tiny.py', '--binary', binary, '--retained-tiny',
                   MOUNT / 'tiny/candidate/plan.json', '--workflow-python', installed,
                   '--output', r / 'tiny', seconds=900, **provider)
            worker('publisher-transport', 'e038_native.py', '--action', 'transport', '--output',
                   gates / 'publisher.json', '--deadline', str(time.time() + 300), seconds=330)
        annotations = r / 'comparison/work/classifications/E009/annotations'
        worker('prepare-plan', 'e038_compare.py', '--prepare-annotations', annotations,
               '--workflow-python', installed, '--output', r / 'comparison', seconds=600)
        common = ['--plan', p]
        worker('retained-inputs-before', 'e038_native.py', '--action', 'original', *common,
               '--output', gates / 'before.json', seconds=600)
        if time.time() >= c['setup_deadline_epoch']:
            raise TimeoutError('Native setup consumed more than its hour')
        pilot = r / 'pilot'
        if prior_qualified:
            status(c, 'verify-retained-index-and-pilot')
            old, proof = verify_prior_qualification(c, gates / 'before.json')
            references, pilot = old / 'reference', old / 'pilot'
            data = references / 'admission/database.json'
            write(gates / 'verified-index-and-pilot.json', proof)
        else:
            end_acquire = review - 19 * 3600
            if stopped is not None:
                end_ranges = end_acquire - 7200
                extra = []
                if 'range_probe' in c:
                    former = c['range_probe']
                    probe = Path(former['root'])
                    if probe.parent != MOUNT / 'e038':
                        raise ValueError('Retained range probe is outside the canonical task disk')
                    for name, key in [('completion.json', 'completion'), ('parent-exit.json', 'parent')]:
                        if binding(probe / name) != former[key]:
                            raise ValueError('Retained probe exit differs: ' + name)
                    proof = gates / 'retained-probe-binding.json'
                    write(proof, former)
                    extra = ['--probe', proof]
                worker('publisher-exact-range-resume', 'e038_ranges.py', '--stopped',
                       stopped / 'reference/publisher', '--output', references,
                       '--deadline', str(end_ranges), *extra, reserve=21 * 3600)
            else:
                end_acquire = min(time.time() + 36000, end_acquire)
            if end_acquire <= time.time():
                raise TimeoutError('No admitted acquisition and full remaining schedule')
            worker('publisher-index-acquire-and-validate', 'e038_metabuli_reference.py', 'acquire',
                   '--binary', binary, '--output', references, '--deadline', str(end_acquire),
                   reserve=19 * 3600, seconds=end_acquire - time.time(), **provider)
        classifier = ['--binary', binary, '--db', references / 'index', '--admission', data,
                      '--query-index', original['query_index'], '--features', original['unit']['features']]
        if not prior_qualified:
            worker('matched-cold-warm-E009', 'e038_metabuli.py', '--action', 'qualify', *classifier,
                   '--output', pilot, '--deadline', str(min(time.time() + 7200, review - 17 * 3600)),
                   reserve=17 * 3600, seconds=7200, **provider)
        previous = Path(original['query_index']).parents[2] / 'pilot/E009'
        diagnostic = ['--qualified-closure', QUALIFIED_CLOSURE] if prior_qualified else []
        worker('matched-E037-named-rank-diagnostics', 'e038_native.py', '--action', 'pilot',
               '--pilot', pilot, '--previous', previous, '--database', data.parent,
               '--output', gates / 'matched-pilot.json', *diagnostic, seconds=300)
        qualification = pilot / 'qualification.json'
        q = json.loads(qualification.read_text())
        if q['status'] != 'PASS':
            raise ValueError('Measured E009 native annotation schedule requires review')
        shape = r / 'full-tree'
        worker('actual-linux-full-hierarchy-shape', 'e035_tree_probe.py',
               '--tree', data.parent / 'tree.json', '--output', shape, seconds=1200)
        shape_receipt = shape / 'completed.json'
        probe = json.loads(shape_receipt.read_text())
        fit_bound = ((89041 + 255) // 256) * 20 * probe['mean_update_seconds'] * 3
        forecast = q['forecast']['full_annotation_guard_seconds'] + fit_bound + 7 * 3600
        remaining = review - time.time()
        publish(dict(status='PASS' if forecast < remaining else 'REFUSED',
                     estimate_seconds=forecast, available_seconds=remaining,
                     query_seconds=q['forecast']['full_annotation_guard_seconds'],
                     native_shape_guard_seconds=fit_bound, cache_group_collection_seconds=7 * 3600,
                     exact_native_platform=os.uname().sysname, prefit_projection_only=True),
                gates / 'before-annotation.json')
        if not 0 < fit_bound or forecast >= remaining:
            raise ValueError('Native measured complete remainder cannot fit')
        worker('complete-E009-annotation', 'e038_metabuli.py', '--action', 'annotate', *classifier,
               '--output', annotations, '--cache-dir', r / 'raw-cache', '--qualification',
               qualification, '--deadline', str(review - 7200), seconds=9000, **provider)
        cache = list((r / 'raw-cache').glob('*/completed.json'))
        if len(cache) != 1:
            raise ValueError('Single complete native annotation cache required')
        (annotations.parent / 'raw.tsv').hardlink_to(cache[0].parent / 'native/parent_classifications.tsv')
        (annotations.parent / 'query-index.json').hardlink_to(original['query_index'])
        (annotations.parent / 'native-exit.json').hardlink_to(cache[0].parent / 'classify.exit.json')
        write(gates / 'full-hierarchy-shape.json', probe)
        worker('annotation-axis-and-fallback', 'e038_native.py', '--action', 'annotation', *common,
               '--output', gates / 'annotation.json', seconds=900)
        if json.loads((gates / 'annotation.json').read_text())['status'] == 'PASS_EXACT_ACCEPTED_FALLBACK':
            outcome['status'] = 'SUCCESS_EXACT_ACCEPTED_NULL'
        else:
            publish(dict(status='HELD_PARENT_RELEASED', plan=binding(p),
                         source=binding(EXP / 'source-lock.json'), science_deadline_epoch=review - 7200,
                         config=binding(cfg), native_qualification=binding(qualification)),
                    r / 'science-release.json')
            worker('scientific-barrier', 'e038_compare.py', *common, '--stage', 'barrier', seconds=900)
            worker('actual-full-view-cache', 'e038_compare.py', *common, '--stage', 'view-cache', seconds=7200)
            publish(return_projection(p.parent / 'work'), gates / 'return-forecast.json')
            worker('fit-admission', 'e038_compare.py', *common, '--tree-probe', shape_receipt,
                   '--deadline', str(review), seconds=900)
            worker('serial-fit-construct-export-audit', 'e038_compare.py', *common, '--workflow')
            from e024_control import verify_seal
            stages = ['view-cache', 'student', 'student-embed', 'student-graph', 'retrieve',
                      'forest', 'construct', 'e023', 'select', 'audit']
            unit = p.parent / 'work/E009-GLM'
            outcome['scientific_stage_seals'] = {name: binding(unit / name / 'done.json')
                for name in stages if verify_seal(unit / name)}
            if len(outcome['scientific_stage_seals']) != len(stages):
                raise ValueError('Incomplete E009 scientific stage exits')
            outcome.update(status='SUCCESS', comparisons=1)
        worker('retained-inputs-after', 'e038_native.py', '--action', 'original', *common,
               '--output', gates / 'after.json', seconds=600)
        if binding(gates / 'before.json') != binding(gates / 'after.json'):
            raise ValueError('Old source or inputs changed during E038')
        outcome['science_completed'] = True
    except Exception as error:
        outcome.update(status='FAILED', error=repr(error))
        traceback.print_exc()
    finally:
        if devices.file:
            summary = devices.close()
            publish(summary, r / 'filesystem-summary.json')
            if summary['monitor_error']:
                outcome.update(status='FAILED', science_completed=False,
                               filesystem_monitor_error=summary['monitor_error'])
    publish(outcome, r / 'science.json')
    collection_devices = Devices(c)
    collection_devices.path = r / 'collection-filesystem.jsonl'
    try:
        collection_devices.start()
        command('collect-and-private-readback', ['/usr/bin/python3', '-I', '-B', __file__,
                '--config', cfg, '--collect'], reserve=120)
        outcome['collection'] = json.loads((r / 'collection-delivery.json').read_text())
    except Exception as error:
        outcome.update(status='FAILED', collection_error=repr(error))
        traceback.print_exc()
    finally:
        if collection_devices.file:
            summary = collection_devices.close()
            publish(summary, r / 'collection-filesystem-summary.json')
            outcome['collection_filesystem'] = summary
            if summary['monitor_error']:
                outcome['status'] = 'FAILED'
    outcome.update(finished_epoch=time.time(), original_start_epoch=c['vm_start_epoch'],
                   config=binding(cfg), truth_accessed=False, oral_executed=False)
    publish(outcome, r / 'completion.json')
    try:
        command('completion-private-readback', ['/usr/bin/python3', '-I', '-B', __file__,
                '--config', cfg, '--upload-completion'], reserve=45)
    except Exception:
        traceback.print_exc()
        status(c, 'completion-delivery', 'FAILED')
        return 1
    status(c, 'closed', outcome['status'])
    return int(outcome['status'] not in ('SUCCESS', 'SUCCESS_EXACT_ACCEPTED_NULL'))


def main():
    """Dispatch a held phase or its time-limited, independently journaled children."""
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', type=Path, required=True)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument('--collect', action='store_true')
    mode.add_argument('--upload-completion', action='store_true')
    mode.add_argument('--parent-exit', action='store_true')
    a = p.parse_args()
    c = json.loads(a.config.read_text())
    r = Path(c['root'])
    if a.collect:
        collect(c, json.loads((r / 'science.json').read_text()))
    elif a.upload_completion:
        for name in ['collection-filesystem.jsonl', 'collection-filesystem-summary.json']:
            f = r / name
            if f.is_file():
                storage_upload(f, c['archive_prefix'] + name)
        delivery = storage_upload(r / 'completion.json', c['archive_prefix'] + 'completion.json')
        publish(delivery, r / 'completion-delivery.json')
    elif a.parent_exit:
        finish(a.config)
    else:
        sys.exit(run(a.config))


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Start only the authorized existing E038 VM under fresh credit and stop gates."""
import argparse
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import shlex
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).absolute().parent))
from e021_portable_cloud import Cloud, CPU, CPU_ZONE
from e024_coverage import binding
from e031_launch import save, source_code
from e033_launch import SSH, remote
from e038_phase import (BUCKET, EXP, FROZEN, GIB, MOUNT, QUALIFIED_CLOSURE,
                        QUALIFIED_PROVIDER_SECONDS, RANGE_PROVIDER_SECONDS,
                        RANGE_REVIEW, REUSED_PROVIDER_SECONDS, ROOT, clock, financial, source_members)

BRANCH = 'indexed-taxonomy-e009'
BASE = '8f05d0f183fbdd103968d9fb7ff11e727068e6fc'
QUALIFIED_REVIEW = '81a23a31aa22980d4e2dc308add2cff8ce70e4bb'
NATIVE_REPO = '/srv/dl_binner/repo'
USER = 'rasmus_allesoee_gmail_com'
DISKS = {'dl-binner-cpu': ('6401360260466153002', 30, 'pd-standard'),
         'dl-binner-work': ('1715971271799544069', 300, 'pd-balanced'),
         'e037-task-1794670128': ('8879575107724755095', 512, 'pd-balanced')}
SKUS = {'cpu': 'CF4E-A0C7-E3BF', 'memory': 'F449-33EC-A5EF', 'ip': 'C054-7F72-A02E',
        'balanced': '6AE1-525F-8B80', 'standard': 'D973-5D65-BAB2'}


def credit_case(browser, price_catalog, existing_archive_bytes, now, prior_seconds=0,
                original_start=None, reused_probe=False, qualified=False):
    """Price actual existing resources and record delayed-usage and export reserves."""
    data = json.loads(price_catalog.read_text())
    if not 0 <= now - data['checked_epoch'] <= 7200:
        raise ValueError('Fresh localized public SKU catalog required')
    by_id = {v['skuId']: v for v in data['skus']}
    rates, fx = {}, set()
    for name, sku in SKUS.items():
        item = by_id[sku]['pricingInfo'][0]
        x = item['currencyConversionRate']
        fx.add(x)
        endpoint = max(int(r['unitPrice']['units']) + r['unitPrice']['nanos'] / 10**9
                       for r in item['pricingExpression']['tieredRates'])
        rates[name] = endpoint / x
    if len(fx) != 1:
        raise ValueError('Mismatched billing conversion rates')
    if (browser['status'], browser['scope'], browser['account'], browser['net_DKK']) != (
            'Available', 'Certain usage; see Free Trial terms', 'Paid', 0):
        raise ValueError('Welcome-credit account/coverage observation failed')
    end = clock('2026-11-26T00:00:00+01:00')
    tail = clock('2026-12-03T00:00:00+01:00')
    # Use a 30-day denominator as a conservative bound over the exact month.
    hours = (end - now) / 3600
    compute_hourly = rates['cpu'] * 8 + rates['memory'] * 64 + rates['ip']
    allocation = (QUALIFIED_PROVIDER_SECONDS if qualified else REUSED_PROVIDER_SECONDS if reused_probe else
                  RANGE_PROVIDER_SECONDS if prior_seconds else 108900)
    if prior_seconds and (original_start is None or not 0 < original_start < now):
        raise ValueError('Revised price needs prior allocation and original retention start')
    compute = (allocation + prior_seconds) / 3600 * compute_hourly
    # For the verified-probe continuation, use the public hourly Iowa PD SKU
    # ($0.000136986/GiB/hour); the first preflight intentionally rounded up.
    task_month_hours = 730 if reused_probe or qualified else 720
    task = 512 * rates['balanced'] * (end - (original_start or now)) / 3600 / task_month_hours
    store_hourly = .000027397
    # Prior E038 compact returns and their older tails fit inside an extra 64 MiB.
    export = .12 * (4 + (1 / 16 if qualified else 0))
    archive = (4 * (tail - now) / 3600 + (14 * 24 / 16 if qualified else 0)) * store_hourly
    protected = ((300 * rates['balanced'] + 30 * rates['standard']) * hours / 720
                 + existing_archive_bytes / GIB * (tail - now) / 3600 * store_hourly)
    if not 0 < protected <= 10:
        raise ValueError('Protected original preservation reserve is insufficient')
    f = dict(status='PASS_E038_CREDIT_ONLY', checked_epoch=now, price_catalog=binding(price_catalog),
             credit_checked_epoch=browser['checked_epoch'], welcome_remaining_DKK=browser['remaining_DKK'],
             credit_expiry_epoch=clock(browser['expiry'] + 'T00:00:00+01:00'),
             billing_display=browser, DKK_per_USD=fx.pop(), delayed_usage_reserve_USD=35,
             protected_existing_reserve_USD=10, protected_existing_forecast_USD=protected,
             existing_archive_bytes=existing_archive_bytes, retention_end_epoch=end, storage_tail_epoch=tail,
             rates_USD=rates, compute_CPU_RAM_IP_per_hour_USD=compute_hourly, compute_upper_USD=compute,
             allocation_limit_seconds=allocation, prior_allocation_seconds=prior_seconds,
             original_E038_start_epoch=original_start,
             task_disk_GiB_hour_USD=rates['balanced']/task_month_hours,
             task_disk_to_active_end_USD=task, max_export_USD=export, new_archive_to_tail_USD=archive,
             ingress_USD=0, operations_reserve_USD=1, ceiling_USD=25,
             complete_E038_estimate_USD=compute + task + export + archive + 1,
             real_money_authorized=False, no_new_resources=True,
             scope='Existing ordinary Linux E2, IP, SSD/standard PD, same-region standard GCS and bounded outbound return.',
             credit_terms='https://docs.cloud.google.com/free/docs/free-cloud-features',
             network_prices='https://cloud.google.com/vpc/network-pricing',
             export_prices='https://cloud.google.com/storage/pricing',
             delayed_usage_not_realtime=True, measured_invoice=False)
    financial(f, now)
    return f


def provider_stop(state, before, seconds):
    """Verify the exact existing resources and independent provider-stop duration."""
    scheduling = state['scheduling']
    if (int(scheduling['maxRunDuration']['seconds']) != seconds
            or scheduling['maxRunDuration'].get('nanos', 0) != 0
            or scheduling['instanceTerminationAction'] != 'STOP'
            or scheduling['automaticRestart'] is not False
            or any(state[k] != before[k] for k in [
                'id', 'machineType', 'disks', 'serviceAccounts', 'shieldedInstanceConfig', 'metadata'])):
        raise ValueError('Provider STOP or protected provider configuration differs')


def mount_code(c):
    """Mount the original task filesystem at its sole canonical path, without formatting."""
    return r'''import json,os,pathlib,shutil,subprocess,time
c=CONFIG
r=pathlib.Path(c['root']);task=pathlib.Path(c['task_filesystem'])
if not os.path.ismount('/srv/dl_binner') or os.cpu_count()!=8:
    raise ValueError('Original source filesystem and eight allocated cores required')
device=pathlib.Path('/dev/disk/by-id/google-e037-task-1794670128')
disk=json.loads(subprocess.check_output(['lsblk','-J','-b','-o','SIZE,TYPE,FSTYPE,LABEL',str(device)],text=True))['blockdevices']
if disk!=[dict(size=512*1024**3,type='disk',fstype='ext4',label='e037-task')]:
    raise ValueError('Task disk size, signature or label differs')
if not os.path.ismount(task):
    subprocess.run(['sudo','-n','mount','-o','nodev,nosuid',str(device),str(task)],check=True)
where=pathlib.Path(subprocess.check_output(['findmnt','-n','-o','SOURCE','--target',str(task)],text=True).strip())
if where.resolve()!=device.resolve() or os.stat(task).st_dev==os.stat('/srv/dl_binner').st_dev:
    raise ValueError('The exact attached task disk is required')
target=shutil.disk_usage(task);source=shutil.disk_usage('/srv/dl_binner')
required=(25+52 if 'qualified_recovery' in c else 274)*1024**3
if target.free<required or source.free<25*1024**3:
    raise ValueError('Separate native task headroom and 25 GiB source reserve required')
c.update(initial_filesystem_device=os.stat(task).st_dev,initial_filesystem_used_bytes=target.used)
r.mkdir(parents=True,exist_ok=False)
for name in ['logs','gates','payload','tmp']:
    (r/name).mkdir()
import sys
sys.path.insert(0,str(pathlib.Path(c['repo'])/'scripts'))
from e021_control_json import publish
from e024_coverage import binding
from e038_phase import source_members,validate
validate(c);source_members(c)
source_probe=task/'database/target.dbtype'
dest=r/'gates/actual-device-link.txt'
dest.hardlink_to(source_probe)
if dest.stat().st_ino!=source_probe.stat().st_ino:raise ValueError('Native canonical link differs')
publish(dict(user=c['user'],boot_id=pathlib.Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
    task_device=str(device),task_disk=target._asdict(),source_disk=source._asdict(),
    existing_native_hardlink=binding(dest),mounted_without_format=True,epoch=time.time()),r/'host.json')
publish(c,r/'config.json')
print('E038_ACTUAL_HEADROOM',json.dumps(dict(task=target._asdict(),source=source._asdict())),flush=True)
'''.replace('CONFIG', repr(c), 1)


def release_code(c, provider_proof):
    """Expose a single immutable release only after an independent provider readback."""
    return r'''import json,pathlib,subprocess,sys,time
c=CONFIG;r=pathlib.Path(c['root']);repo=pathlib.Path(c['repo'])
sys.path.insert(0,str(repo/'scripts'))
from e021_control_json import publish
from e024_coverage import binding
from e009_exit_watchdog import identity
from e038_phase import verify_release,validate
cfg=r/'config.json';actual=json.loads(cfg.read_text());validate(actual)
supervision=r/'logs/supervision.json';s=json.loads(supervision.read_text())
timer=s['watchdog'];parent=s['parent']
for unit in [timer,parent]:
    subprocess.run(['systemctl','is-active','--quiet',unit],check=True)
pid=int(subprocess.check_output(['systemctl','show',parent,'-p','MainPID','--value'],text=True))
live=json.loads((r/'logs/watchdog-live-before-release.json').read_text())
boot=pathlib.Path('/proc/sys/kernel/random/boot_id').read_text().strip()
release=dict(config=binding(cfg),boot_id=boot,process=identity(pid),provider_stop_epoch=c['provider_deadline_epoch'],
    provider_seconds=c['provider_seconds'],provider_status='RUNNING',provider_action='STOP',provider=PROOF,
    source=c['source_commit'],supervision=binding(supervision),epoch=time.time())
verify_release(actual,cfg,release,identity(pid),live,boot)
publish(release,r/'release.json')
print('E038_NATIVE_RELEASED',json.dumps(release),flush=True)
subprocess.run(['sudo','-n','systemctl','stop',c['setup_timer']+'.timer'],check=True)
'''.replace('CONFIG', repr(c), 1).replace('PROOF', repr(provider_proof), 1)


def prior_receipt(folder):
    """Require actual failed pre-acquisition exit, checksum delivery and shutdown."""
    old = json.loads((folder / 'identity.json').read_text())
    outcome = folder / 'early-completion.json'
    done = json.loads(outcome.read_text())
    parent = json.loads((folder / 'early-parent-exit.json').read_text())
    watch_path = folder / 'early-watchdog-exit.json'
    watch = json.loads(watch_path.read_text())
    closed_path = folder / 'control/first-attempt-final.json'
    closed = json.loads(closed_path.read_text())
    delivery = json.loads((folder / 'early-parent-exit-delivery.json').read_text())
    if (done['status'] != 'FAILED' or done['science_completed'] or parent['numeric_exit_code'] != 1
            or delivery['binding'] != binding(folder / 'early-parent-exit.json')
            or delivery['readback_verified'] is not True
            or not watch['shutdown'] or watch['expected_process'] != parent['started']['identity']
            or watch['boot_id'] != parent['boot_id'] or old['root'] != watch['workflow_root']
            or closed['status'] != 'TERMINATED' or old['source_commit'] != done['source']
            or old.get('allocation_start_epoch', old['vm_start_epoch']) != clock(closed['lastStartTimestamp'])
            or any(s['stage'] == 'publisher-index-acquire-and-validate' for s in done['stages'])):
        raise ValueError('Closed original-clock pre-acquisition failure proof differs')
    record = dict(root=old['root'], source=old['source_commit'], completion=binding(outcome),
                  parent=binding(folder / 'early-parent-exit.json'),
                  watcher=binding(watch_path), closed=binding(closed_path))
    return old, closed, record


def stopped_range_receipt(folder, setup_source, stopped, f):
    """Bind the stopped boot, latest failure and verified earlier installed setup."""
    first, original, setup = prior_receipt(setup_source)
    old_provider = folder / 'control/provider.json'
    provider = json.loads(old_provider.read_text())
    prior_start = clock(provider['lastStartTimestamp'])
    prior_stop = clock(provider['lastStopTimestamp'])
    receipt = json.loads((EXP / 'inspection-observed.json').read_text())
    if (receipt['status'] != 'FAILED_INDEX_ACQUISITION_RETURN_VERIFIED'
            or provider['status'] != 'TERMINATED'
            or any(stopped[k] != provider[k] for k in ['id', 'lastStartTimestamp', 'lastStopTimestamp'])
            or stopped['id'] != original['id']
            or f['original_E038_start_epoch'] != first['vm_start_epoch']
            or abs(f['prior_allocation_seconds'] - receipt['price']['allocated_four_starts_seconds']) > .001
            or abs((prior_stop - prior_start) - receipt['control_plane']['allocation_seconds']) > .001):
        raise ValueError('The exact inspected stopped phase and total prior allocation must match')
    root = folder / 'objects'
    archived = folder / 'restored/evidence'
    done = json.loads((root / 'completion.json').read_text())
    parent = json.loads((root / 'parent-exit.json').read_text())
    watch = json.loads((root / 'watchdog-exit.json').read_text())
    old = json.loads((archived / 'config.json').read_text())
    for name in ['completion.json', 'watchdog-exit.json', 'parent-exit.json']:
        if binding(root / name) != {k: receipt['return_verification']['objects'][name][k]
                                    for k in ['bytes', 'sha256']}:
            raise ValueError('Verified failure return drift: ' + name)
    if (done['status'] != 'FAILED' or done['science_completed'] or done['phase'] != receipt['phase']
            or parent['numeric_exit_code'] != 1 or parent['root'] != old['root']
            or not watch['shutdown'] or watch['workflow_root'] != old['root']
            or watch['boot_id'] != parent['boot_id'] or watch['expected_process'] != parent['started']['identity']
            or done['source'] != old['source_commit'] or done['config'] != binding(archived / 'config.json')
            or clock(provider['lastStartTimestamp']) != old['allocation_start_epoch']
            or old['recovery']['setup'] != setup):
        raise ValueError('Stopped acquisition journal does not bind its predecessor and watchdog')
    last = dict(root=old['root'], source=old['source_commit'], completion=binding(root / 'completion.json'),
                parent=binding(root / 'parent-exit.json'), watcher=binding(root / 'watchdog-exit.json'),
                closed=binding(old_provider), tiny=binding(archived / 'tiny/completed.json'),
                original_inputs=binding(archived / 'gates/before.json'))
    recovery = dict(setup=setup, attempts=[*old['recovery']['attempts'], last])
    return old, recovery, last


def verified_probe(folder, stopped, f):
    """Admit only the verified range-refusal boot, never a live or unbound resume."""
    path = folder / 'control'
    result = json.loads((path / 'closed-probe.json').read_text())
    v = json.loads((path / 'provider.json').read_text())
    prev_seconds = json.loads((EXP / 'inspection-observed.json').read_text())['price']['allocated_four_starts_seconds']
    if (result['status'] != 'VERIFIED_RATE_REFUSAL' or v['status'] != 'TERMINATED'
            or result['closed'] != binding(path / 'provider.json')
            or any(v[k] != stopped[k] for k in ['id','lastStartTimestamp','lastStopTimestamp'])
            or abs(result['seconds'] - (clock(v['lastStopTimestamp']) - clock(v['lastStartTimestamp']))) > .001
            or abs(f['prior_allocation_seconds'] - prev_seconds - result['seconds']) > .001):
        raise ValueError('Verified measured probe and revised priced allocation differ')
    for name, key in [('completion.json','completion'), ('parent-exit.json','parent'),
                      ('watchdog-exit.json','watcher')]:
        if binding(folder / 'objects' / name) != result[key]:
            raise ValueError('Refused probe retained return changed: ' + name)
    return {k: result[k] for k in ('root','source','closed','completion','parent','watcher',
                                     'schedule','range_receipts','seconds')}


def stopped_qualified(folder, stopped, f):
    """Bind the locally verified shutdown and native receipts to the next reuse."""
    inspection = json.loads(QUALIFIED_CLOSURE.read_text())
    proof = inspection['native_reuse']
    provider = folder / 'control/provider.json'
    closed = json.loads(provider.read_text())
    archived = folder / 'restored/evidence/config.json'
    old = json.loads(archived.read_text())
    for name, path in [('closed', provider), ('completion', folder / 'objects/completion.json'),
                       ('parent', folder / 'objects/parent-exit.json'),
                       ('watcher', folder / 'objects/watchdog-exit.json')]:
        if binding(path) != proof[name]:
            raise ValueError('Verified E038 closure differs: ' + name)
    if (inspection['status'] != 'VERIFIED_INDEX_AND_PAIRED_PILOT_MATCHED_READER_FAILED'
            or inspection['complete_comparison'] or closed['status'] != 'TERMINATED'
            or any(stopped[k] != closed[k] for k in ['id', 'lastStartTimestamp', 'lastStopTimestamp'])
            or binding(archived) != proof['files']['config.json']
            or inspection['matched_Metabuli_pilot']['status'] != 'PASS'
            or f['allocation_limit_seconds'] != QUALIFIED_PROVIDER_SECONDS
            or f['original_E038_start_epoch'] != old['vm_start_epoch']
            or old['vm_start_epoch'] != proof['original_start_epoch']
            or not math.isclose(f['prior_allocation_seconds'], inspection['cost']['historical_VM_seconds'])
            or not math.isclose(f['prior_allocation_seconds'], old['financial']['prior_allocation_seconds']
                               + clock(closed['lastStopTimestamp']) - clock(closed['lastStartTimestamp']))):
        raise ValueError('Qualified continuation scope, stopped VM or actual allocation differs')
    last = {k: proof[k] for k in ('root', 'source', 'completion', 'parent', 'watcher', 'closed')}
    recovery = dict(old['recovery'], attempts=[*old['recovery']['attempts'], last])
    return old, recovery


def start(out, financial_file, prior=None, setup_source=None, reuse_loader=False, range_folder=None,
          probe_folder=None, qualified_folder=None):
    """Launch one new phase and stop deterministically if pre-release setup fails."""
    f = json.loads(financial_file.read_text())
    financial(f, time.time())
    head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True, cwd=ROOT).strip()
    lock_path = EXP / 'native-operations-lock.json'
    lock = json.loads(lock_path.read_text())
    source_members(dict(operations_lock=binding(lock_path)))
    diff_base = QUALIFIED_REVIEW if qualified_folder else RANGE_REVIEW if range_folder else FROZEN
    docs = {'docs/STATE.md', 'docs/CLOUD.md', str((EXP/'OPERATIONS.md').relative_to(ROOT)),
            str((EXP/'README.md').relative_to(ROOT))} if probe_folder else set()
    if qualified_folder:
        if any((prior, setup_source, range_folder, probe_folder)) or not reuse_loader:
            raise ValueError('Qualified restart uses the closed installed runtime and loader only')
        docs.update({'docs/STATE.md', 'docs/CLOUD.md', 'docs/decisions/D015-coherent-prototype-upgrade.md',
                     str((EXP/'OPERATIONS.md').relative_to(ROOT)), str((EXP/'README.md').relative_to(ROOT))})
    if (subprocess.check_output(['git', 'status', '--porcelain', '--untracked-files=no'],
                                text=True, cwd=ROOT).strip()
            or subprocess.check_output(['git', 'branch', '--show-current'], text=True, cwd=ROOT).strip() != BRANCH
            or not (set(subprocess.check_output(['git', 'diff', '--name-only', diff_base, head],
                                                text=True, cwd=ROOT).splitlines())
                    <= set(lock['files']) | {str(lock_path.relative_to(ROOT))} | docs)):
        raise ValueError('Exact clean prepared science plus the explicit operational overlay required')
    out.mkdir(parents=True, exist_ok=False)
    archive = ROOT / 'artifacts/e038-indexed-taxonomy/local'
    for name, b in (lock['payload'] | lock['loader_payload']).items():
        if binding(archive / name) != b:
            raise ValueError('Local approved payload differs: ' + name)
    packet = out / ('source-' + head + '.bundle')
    subprocess.run(['git', 'bundle', 'create', packet, 'refs/heads/' + BRANCH, '^' + BASE],
                   cwd=ROOT, check=True)
    transport = dict(kind='private_exact_Git_bundle', path=str(packet), bundle=binding(packet),
                     base=BASE, source=head)
    save(out / 'source-transport.json', transport)
    cloud = Cloud(out / 'control')
    before = cloud.state()
    cloud.put('provider-before.json', before)
    if (before['status'] != 'TERMINATED' or not before['machineType'].endswith('/e2-highmem-8')
            or before.get('guestAccelerators')
            or {d['source'].split('/')[-1] for d in before['disks']} != set(DISKS)
            or any(d.get('autoDelete') for d in before['disks'])):
        raise ValueError('Exact existing stopped high-memory VM and original disks required')
    for name, (disk_id, size, kind) in DISKS.items():
        disk = cloud.call(['compute', 'disks', 'describe', name], CPU_ZONE)
        if (disk['id'] != disk_id or int(disk['sizeGb']) != size or not disk['type'].endswith('/' + kind)
                or disk['status'] != 'READY' or not disk.get('users', [''])[0].endswith('/' + CPU)):
            raise ValueError('Original attached persistent disk differs: ' + name)
        cloud.put(name + '-verified.json', disk)
    instances = cloud.call(['compute', 'instances', 'list'])
    q = cloud.call(['compute', 'regions', 'describe', 'us-central1'])
    quotas = {v['metric']: v for v in q['quotas']}
    required = {'CPUS': 8, 'E2_CPUS': 8, 'IN_USE_ADDRESSES': 1, 'SSD_TOTAL_GB': 0}
    if len(instances) != 1 or any(quotas[n]['limit'] - quotas[n]['usage'] < x
                                  for n, x in required.items()):
        raise ValueError('Existing-resource charges or live regional quota differ')
    cloud.put('quota-before.json', {k: quotas[k] for k in required})
    recovery = None
    range_recovery = None
    probe = None
    seconds = 108900
    if qualified_folder is not None:
        old, recovery = stopped_qualified(qualified_folder, before, f)
        original_start = old['vm_start_epoch']
        seconds = QUALIFIED_PROVIDER_SECONDS
    elif range_folder is not None:
        if prior is not None or not setup_source or not reuse_loader:
            raise ValueError('Range recovery requires the inspected phase and retained setup/loader')
        seconds = REUSED_PROVIDER_SECONDS if probe_folder else RANGE_PROVIDER_SECONDS
        if f['allocation_limit_seconds'] != seconds:
            raise ValueError('Fresh coverage for the revised allocation is required')
        earlier = before
        first_finance = f
        if probe_folder:
            probe = verified_probe(probe_folder, before, f)
            earlier = json.loads((range_folder / 'control/provider.json').read_text())
            first_finance = dict(f, prior_allocation_seconds=f['prior_allocation_seconds']-probe['seconds'])
        old, recovery, range_recovery = stopped_range_receipt(range_folder, setup_source, earlier, first_finance)
        if probe:
            recovery['attempts'].append(probe)
        original_start = old['vm_start_epoch']
    elif prior is not None:
        old, closed, last = prior_receipt(prior)
        first, original, setup = prior_receipt(setup_source or prior)
        if (before['lastStopTimestamp'] != closed['lastStopTimestamp']
                or before['lastStartTimestamp'] != closed['lastStartTimestamp']
                or before['id'] != closed['id'] or before['id'] != original['id']
                or first['vm_start_epoch'] != old['vm_start_epoch']
                or time.time() >= old['setup_deadline_epoch'] - 600):
            raise ValueError('First failed attempt is not a verified recoverable original-clock case')
        attempts = [setup, *old.get('recovery', {}).get('attempts', []), last]
        recovery = dict(setup=setup, attempts=list({r['root']: r for r in attempts}.values()))
        original_start = old['vm_start_epoch']
        # Positive margin covers provider configuration and activation latency.
        # The exact follow-up provider timestamp still has to pass before release.
        seconds = int(original_start + 108900 - time.time()) - 120
    policy_readback = False
    wake_requested = False
    try:
        cloud.call(['compute', 'instances', 'set-scheduling', CPU, '--no-restart-on-failure',
                    '--max-run-duration=' + str(seconds) + 's', '--instance-termination-action=STOP'], CPU_ZONE)
        changed = cloud.state()
        provider_stop(changed, before, seconds)
        cloud.put('provider-STOP-before-start.json', changed)
        policy_readback = True
        financial(f, time.time())
        wake_requested = True
        cloud.call(['compute', 'instances', 'start', CPU], CPU_ZONE)
        live = cloud.state()
        provider_stop(live, before, seconds)
        if live['status'] != 'RUNNING' or live['lastStartTimestamp'] == before['lastStartTimestamp']:
            raise ValueError('Fresh actual GCP start not observed')
        cloud.put('provider-start.json', live)
        began = clock(live['lastStartTimestamp'])
        start_epoch = original_start if recovery else began
        stop_epoch = began + seconds
        new_allocation = bool(range_recovery or qualified_folder)
        if not new_allocation and not (start_epoch + 100000 < stop_epoch <= start_epoch + 108900):
            raise ValueError('Recovery provider STOP cannot extend the original start clock')
        if new_allocation and stop_epoch >= f['retention_end_epoch']:
            raise ValueError('Actual revised provider STOP would cross the approved retention review')
        phase = 'indexed-' + datetime.fromtimestamp(began, timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + head[:7]
        root = MOUNT / 'e038' / phase
        c = dict(root=str(root), repo=NATIVE_REPO, service_name='e038-' + phase, user=USER,
                 setup_timer='e038-setup-' + str(int(began)), source_commit=head, science_source=FROZEN,
                 operations_lock=binding(lock_path), source_transport=transport, financial=f,
                 vm_start_epoch=start_epoch, allocation_start_epoch=began,
                 review_deadline_epoch=(stop_epoch - 900 if new_allocation
                                        else min(start_epoch + 108000, stop_epoch - 900)),
                 setup_deadline_epoch=(began if new_allocation else start_epoch) + 3600,
                 provider_deadline_epoch=stop_epoch,
                 provider_seconds=seconds,
                 archive_prefix=BUCKET + phase + '/', source_filesystem='/srv/dl_binner',
                 task_filesystem=str(MOUNT), limits=json.loads((EXP / 'native-plan.json').read_text()))
        if recovery:
            c['recovery'] = recovery
        if range_recovery:
            c['range_recovery'] = range_recovery
        if probe:
            c['range_probe'] = probe
        if qualified_folder:
            c['qualified_recovery'] = binding(QUALIFIED_CLOSURE)
        if reuse_loader:
            if not recovery:
                raise ValueError('Loader reuse requires a closed same-phase predecessor')
            c['loader_reuse'] = old.get('loader_reuse', old['root'])
        save(out / 'identity.json', c)
        for n in range(8):
            probe = subprocess.run(SSH + ['true'], capture_output=True, text=True, timeout=55)
            (out / ('ssh-' + str(n) + '.log')).write_text(probe.stdout + probe.stderr)
            if probe.returncode == 0:
                break
            time.sleep(2)
        else:
            raise ValueError('Existing pinned IAP SSH endpoint unavailable')
        fallback = ['sudo', '-n', 'systemd-run', '--unit=' + c['setup_timer'],
                    '--on-active=' + str(int(c['setup_deadline_epoch'] - time.time())) + 's',
                    '/usr/sbin/shutdown', '-h', 'now']
        remote(out, 'setup-fallback', 'import subprocess\nsubprocess.run(' + repr(fallback) + ',check=True)\n')
        source = source_code(dict(repo=NATIVE_REPO, source=head), transport)
        source = source.replace('bootstrap-preserving-learning', BRANCH).replace(
            'experiments/e031/source-transports', 'experiments/e038/source-transports')
        remote(out, 'private-exact-source', source)
        remote(out, 'native-filesystems', mount_code(c))
        transfer = ({} if reuse_loader else lock['loader_payload']) if recovery else lock['payload'] | lock['loader_payload']
        for name in transfer:
            destination = shlex.quote(str(root / 'payload' / name))
            with (archive / name).open('rb') as stream:
                result = subprocess.run(SSH + ['set -C && umask 077 && cat > ' + destination],
                                        stdin=stream, capture_output=True, timeout=240)
            (out / (name + '.transport.log')).write_bytes(result.stdout + result.stderr)
            result.check_returncode()
        arm = ['sudo', '-n', '/usr/bin/python3', '-I', '-B', NATIVE_REPO + '/scripts/e038_arm.py',
               '--config', str(root / 'config.json')]
        remote(out, 'held-and-native-watchdog-tests', 'import subprocess\nsubprocess.run(' + repr(arm)
               + ',check=True)\n', seconds=300)
        live = cloud.state()
        provider_stop(live, before, seconds)
        if live['status'] != 'RUNNING' or clock(live['lastStartTimestamp']) != began:
            raise ValueError('Current provider start changed before release')
        cloud.put('provider-verified-release.json', live)
        save(out / 'release-dispatched.json', dict(epoch=time.time(), phase=phase))
        remote(out, 'release', release_code(c, binding(out / 'control/provider-verified-release.json')), seconds=90)
        save(out / 'released.json', dict(epoch=time.time(), phase=phase, archive_prefix=c['archive_prefix']))
    except BaseException as error:
        save(out / 'failure.json', dict(error=repr(error), epoch=time.time()))
        if (out / 'release-dispatched.json').exists():
            raise RuntimeError('Release receipt uncertain; inspect intact watchdog and provider before any replay') from error
        if wake_requested:
            cloud.stop()
        if policy_readback and cloud.state()['status'] == 'TERMINATED':
            previous = int(before['scheduling']['maxRunDuration']['seconds'])
            cloud.call(['compute', 'instances', 'set-scheduling', CPU, '--no-restart-on-failure',
                        '--max-run-duration=' + str(previous) + 's',
                        '--instance-termination-action=STOP'], CPU_ZONE)
            restored = cloud.state()
            provider_stop(restored, before, previous)
            cloud.put('original-schedule-restored.json', restored)
        raise


def main():
    """Use a fresh named local attempt with the exact authenticated finance receipt."""
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--financial', type=Path, required=True)
    p.add_argument('--recover', type=Path)
    p.add_argument('--setup-source', type=Path)
    p.add_argument('--reuse-loader', action='store_true')
    p.add_argument('--range-recover', type=Path)
    p.add_argument('--reuse-probe', type=Path)
    p.add_argument('--resume-qualified', type=Path)
    a = p.parse_args()
    start(a.out.absolute(), a.financial, a.recover, a.setup_source, a.reuse_loader,
          a.range_recover, a.reuse_probe, a.resume_qualified)


if __name__ == '__main__':
    main()

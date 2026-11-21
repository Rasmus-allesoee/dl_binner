#!/usr/bin/env python3
"""Price and start one held E040 allocation on the original stopped resources."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).absolute().parent))
from e021_portable_cloud import Cloud, CPU, CPU_ZONE, PROJECT
from e024_coverage import binding
from e031_launch import save, source_code
from e033_launch import SSH, remote
from e038_launch import DISKS, SKUS, provider_stop
from e039_launch import release_code
from e040_phase import lock_sources
from e040_scope import (ACTIVE, BASE, BUCKET, GIB, MOUNT, RESERVE, ROOT,
                        SCOPE, SETUP_SECONDS, STOP_MARGIN, TAIL, USER, bams, read)

BRANCH = 'oral-taxonomy-and-native-references'
BASE_COMMIT = '302bf7b'
REPO = str(BASE / 'repo')


def financial(preflight, bucket, units, now, prior=None):
    """Calculate live full credit and scoped gross gates before cost-bearing work."""
    b = read(preflight / 'browser.json')
    q = read(preflight / 'catalog.json')
    a = read(preflight / 'account-link.json')
    objects = [read(preflight / (k + '.json')) for k in ('versions', 'softDeleted')]
    all_records = [b, q, a, *objects]
    if (not all(0 <= now - x['checked_epoch'] < 7200 for x in all_records)
            or (b['status'], b['account'], b['scope'], b['net_DKK']) !=
            ('Available', 'Paid', 'Certain usage; see Free Trial terms', 0)
            or not a['billingEnabled'] or not a['open'] or not b['usage_delay_possible']
            or bucket['location'] != 'US-CENTRAL1' or bucket['default_storage_class'] != 'STANDARD'
            or bucket['soft_delete_policy']['retentionDurationSeconds'] != '604800'
            or bucket['public_access_prevention'] != 'enforced'):
        raise ValueError('Fresh eligible-credit, linked account or private storage gate failed')
    selected = [x for x in SCOPE if x in units]
    if selected != units or not units:
        raise ValueError('Use selected independent blocks in their single serial order')
    seconds = sum(SCOPE[u]['seconds'] for u in units) + STOP_MARGIN
    if now + SETUP_SECONDS + seconds >= ACTIVE:
        raise ValueError('Complete bounded run and fallback exceed the November 26 boundary')
    rates = {}
    conversions = set()
    byid = {p['skuId']: p for p in q['skus']}
    for name, sku in SKUS.items():
        item = byid[sku]['pricingInfo'][0]
        fx = item['currencyConversionRate']
        conversions.add(fx)
        rates[name] = max(int(t['unitPrice']['units']) + t['unitPrice']['nanos'] / 1e9
                          for t in item['pricingExpression']['tieredRates']) / fx
    fx, = conversions
    hourly = 8 * rates['cpu'] + 64 * rates['memory'] + rates['ip']
    expiry = datetime.fromisoformat(b['expiry'] + 'T00:00:00+01:00').timestamp()
    storage_hour = .000027397
    export_rate = .12
    raw_bytes = sum(int(v['size']) for o in objects for v in o['items'])
    active_hours = (ACTIVE - now) / 3600
    tail_hours = (TAIL - now) / 3600
    existing_disks = (812 * rates['balanced'] + 30 * rates['standard']) * active_hours / 720
    existing_objects = raw_bytes / GIB * tail_hours * storage_hour
    costs = {}
    for unit in units:
        spec = SCOPE[unit]
        hours = (spec['seconds'] + (STOP_MARGIN if unit == units[-1] else 0)) / 3600
        export_gib = spec['export'] / GIB + .02
        fields = dict(compute=hours * hourly, outbound=export_gib * export_rate,
                      archive_to_tail=export_gib * tail_hours * storage_hour,
                      prior_allocated_compute=(prior or {}).get('seconds_by_unit', {}).get(unit, 0)/3600*hourly,
                      bounded_operations=.5 if unit != 'oral-taxonomy' else .75)
        total = sum(fields.values())
        if total > spec['ceiling']:
            raise ValueError('Complete separate gross price exceeds its scope: ' + unit)
        costs[unit] = dict(fields, hours=hours, upper_USD=total, ceiling_USD=spec['ceiling'])
    credit = b['remaining_DKK'] / fx
    delays = 35
    gross = sum(x['upper_USD'] for x in costs.values())
    required = gross + delays + existing_disks + existing_objects
    if expiry <= TAIL or credit <= required:
        raise ValueError('The live Welcome balance/expiry cannot cover new and existing charges')
    return dict(status='PASS_CREDIT_ONLY', units=units, checked_epoch=now, billing_epoch=b['checked_epoch'],
                displayed_Billing=b, rates_USD=rates, DKK_per_USD=fx, credit_USD=credit,
                expiry_epoch=expiry, delayed_usage_reserve_USD=delays,
                existing_archive_bytes=raw_bytes, protected_disk_USD=existing_disks,
                protected_archive_USD=existing_objects, new_cost=costs, total_new_upper_USD=gross,
                total_reserved_USD=required, hourly_USD=hourly, storage_USD_per_GiB_hour=storage_hour,
                export_USD_per_GiB=export_rate, real_money_authorized=False, active=ACTIVE, tail=TAIL,
                projected_same_region_BAM_transfer_USD=0, new_disks=0, invoice=False,
                prior_recovery=prior, pricing_catalog=binding(preflight / 'catalog.json'),
                credit_readback=binding(preflight / 'browser.json'))


def provider(cloud, preflight, units, prior=None):
    """Verify unchanged protected VM, exact disks, quota and object generations."""
    state = cloud.state()
    if (state['status'] != 'TERMINATED' or state['id'] != '8482831850264532522'
            or not state['machineType'].endswith('/e2-highmem-8') or state.get('guestAccelerators')
            or state.get('resourcePolicies') or len(state['disks']) != 3
            or not state['shieldedInstanceConfig']['enableSecureBoot']):
        raise ValueError('Original stopped regular E2 required')
    for name, (identifier, size, kind) in DISKS.items():
        d = cloud.call(['compute', 'disks', 'describe', name], CPU_ZONE)
        if (d['id'] != identifier or int(d['sizeGb']) != size or not d['type'].endswith('/' + kind)
                or d.get('users') != [state['selfLink']]):
            raise ValueError('Protected disk identity differs: ' + name)
    region = cloud.call(['compute', 'regions', 'describe', 'us-central1'])
    cpu, = (q for q in region['quotas'] if q['metric'] == 'CPUS')
    if cpu['limit'] - cpu['usage'] < 8:
        raise ValueError('Insufficient effective CPU quota for the original E2')
    if not cloud.call(['billing', 'projects', 'describe', PROJECT])['billingEnabled']:
        raise ValueError('Billing no longer linked')
    bucket = cloud.call(['storage', 'buckets', 'describe', BUCKET.split('/e040/')[0]])
    if 'semibin-oral' in units:
        all_objects = read(preflight / 'versions.json')['items']
        by_key = {(x['name'], str(x['generation'])): x for x in all_objects}
        for record in bams('semibin-oral')[0]:
            uri, generation = record['source'].split('#')
            match = by_key[(uri.split('/', 3)[-1], generation)]
            if (int(match['size']) != record['bytes'] or match['crc32c'] != record['crc32c']
                    or match['storageClass'] != 'STANDARD' or match.get('timeDeleted')):
                raise ValueError('An immutable Oral BAM generation is missing or unsuitable')
    if prior and (state['lastStartTimestamp'] != prior['lastStartTimestamp']
                  or state['lastStopTimestamp'] != prior['lastStopTimestamp']):
        raise ValueError('Exact stopped earlier allocation changed')
    return state, financial(preflight, bucket, units, time.time(), prior)


def configuration(commit, phase, start, units, f, prior=None):
    """Use provider allocation time and prospectively priced consecutive clocks."""
    seconds = sum(SCOPE[u]['seconds'] for u in units)
    return dict(source_commit=commit, root=str(MOUNT/'e040'/phase), repo=REPO, units=units,
                service_name='e040-'+phase, archive_prefix=BUCKET+phase+'/', user=USER,
                vm_start_epoch=start, provider_seconds=seconds+STOP_MARGIN, financial=f,
                setup_deadline_epoch=start+SETUP_SECONDS, review_deadline_epoch=start+seconds,
                provider_deadline_epoch=start+seconds+STOP_MARGIN, recovery=prior)


def host_code(c):
    """Mount only the unchanged task disk and verify complete cumulative headroom."""
    return r'''import json,os,pathlib,shutil,subprocess,sys,time
c=CONFIG
r=pathlib.Path(c['root']);mount=r.parents[1]
sys.path.insert(0,str(pathlib.Path(c['repo'])/'scripts'))
from e040_scope import BASE,GIB,RESERVE,SCOPE,scope
from e040_phase import BOOT,lock_sources
from e021_control_json import publish
if not os.path.ismount(BASE) or os.cpu_count()!=8 or sys.version_info[:2]!=(3,12):
    raise ValueError('Existing source disk, 8 vCPU and Linux Python 3.12 required')
device=pathlib.Path('/dev/disk/by-id/google-e037-task-1794670128')
meta=json.loads(subprocess.check_output(['lsblk','-J','-b','-o','SIZE,TYPE,FSTYPE,LABEL',str(device)],text=True))
if meta['blockdevices']!=[dict(size=512*GIB,type='disk',fstype='ext4',label='e037-task')]:
    raise ValueError('Original 512 GiB ext4 task disk required')
if not os.path.ismount(mount):
    subprocess.run(['sudo','-n','mount','-o','nodev,nosuid',str(device),str(mount)],check=True)
actual=pathlib.Path(subprocess.check_output(['findmnt','-n','-o','SOURCE','--target',str(mount)],text=True).strip())
task,source,boot=map(shutil.disk_usage,[mount,BASE,'/'])
required=RESERVE+sum(SCOPE[u]['growth'] for u in c['units'])
if (actual.resolve()!=device.resolve() or os.stat(mount).st_dev==os.stat(BASE).st_dev
    or source.free<RESERVE or task.free<required or boot.free<2*GIB):
    raise ValueError('Combined occupied budgets/reserves fail: '+str((task.free,source.free,boot.free,required)))
c.update(device=os.stat(mount).st_dev,initial_filesystem_used_bytes=task.used)
scope(c);lock_sources()
r.mkdir(parents=True,exist_ok=False)
for n in ['logs','gates']:(r/n).mkdir()
publish(dict(user=c['user'],boot_id=BOOT.read_text().strip(),task=task._asdict(),source=source._asdict(),
             boot=boot._asdict(),task_device=str(device),combined_required_bytes=required,
             mounted_without_format=True,epoch=time.time()),r/'host.json')
publish(c,r/'config.json')
print('E040_EXACT_HEADROOM',json.dumps(dict(task=task._asdict(),source=source._asdict(),required_bytes=required)),flush=True)
'''.replace('CONFIG', repr(c), 1)


def recovery(path, cloud, pre_release_abort=None):
    """Admit only the independently closed attempt preceding any accepted science."""
    from e039_inspect import small
    previous = read(path/'identity.json')
    earlier = read(path/'provider-start.json')
    state = cloud.state()
    provider_stop(state, earlier, previous['provider_seconds'])
    if state['status'] != 'TERMINATED':
        raise ValueError('Prior exact E040 allocation must be independently stopped')
    stop = state
    extra = 0.
    if state['lastStartTimestamp'] != earlier['lastStartTimestamp']:
        if pre_release_abort is None or any((pre_release_abort / f).exists() for f in (
                'identity.json', 'released.json', 'provider-release.json')):
            raise ValueError('Unexpected intermediate allocation or exposed release')
        stop = read(path / 'recovery-control/stopped.json')
        aborted = read(pre_release_abort / 'abort-control/independent-stopped.json')
        if (stop['status'] != 'TERMINATED' or stop['lastStartTimestamp'] != earlier['lastStartTimestamp']
                or any(aborted[k] != state[k] for k in ('id', 'lastStartTimestamp', 'lastStopTimestamp', 'status'))
                or not read(pre_release_abort/'prepared.json')['phase'].endswith('-1b58a2f')):
            raise ValueError('Materially different pre-release abort')
        extra = (datetime.fromisoformat(state['lastStopTimestamp'])
                 - datetime.fromisoformat(state['lastStartTimestamp'])).total_seconds()
        if not 0 < extra < SETUP_SECONDS:
            raise ValueError('Pre-release abort clock differs')
    token = subprocess.check_output([cloud.sdk, 'auth', 'print-access-token'],
                                    env=cloud.env, text=True).strip()
    closed = cloud.root / 'previous'
    closed.mkdir()
    p = previous['archive_prefix']
    terminals = {name: small(cloud, token, p, name, closed) for name in [
        'completion.json', 'parent-exit.json', 'watchdog-exit.json', 'parent-exit-delivery.json']}
    done, main, watch = (read(closed / n) for n in ['completion.json', 'parent-exit.json', 'watchdog-exit.json'])
    if (done['source'] != previous['source_commit'] or done['status'] != 'PARTIAL_OR_FAILED'
            or main['numeric_exit_code'] != 1 or main['config'] != done['config']
            or main['boot_id'] != watch['boot_id'] or watch['expected_process'] != main['started']['identity']
            or not watch['shutdown'] or watch['workflow_root'] != previous['root']
            or list(done['runs']) != previous['units']
            or any(r['science_completed'] for r in done['runs'].values())):
        raise ValueError('Earlier attempt carries accepted science or lacks actual closure')
    for name, row in done['runs'].items():
        if 'output' not in row:
            raise ValueError('Earlier independent block lacks completion found on disk')
        q = closed / name
        q.mkdir()
        small(cloud, token, p + name + '/', 'completion.json', q)
        if binding(q/'completion.json') != row['output']:
            raise ValueError('Earlier block completion bytes differ')
    per_unit = {u: r['end_epoch']-r['start_epoch'] for u, r in done['runs'].items()}
    began, ended = [datetime.fromisoformat(stop[k]).timestamp()
                    for k in ('lastStartTimestamp', 'lastStopTimestamp')]
    per_unit[previous['units'][0]] += max(0, ended-began-sum(per_unit.values())) + extra
    history = previous.get('recovery') or {}
    for u, duration in history.get('seconds_by_unit', {}).items():
        per_unit[u] += duration
    return dict(earlier_root=previous['root'], earlier_source=previous['source_commit'],
                lastStartTimestamp=state['lastStartTimestamp'], lastStopTimestamp=state['lastStopTimestamp'],
                earlier_seconds=sum(per_unit.values()), last_closed_seconds=ended-began,
                earlier_failure_budget_seconds=history.get('earlier_seconds',0),
                pre_release_abort_seconds=extra,
                seconds_by_unit=per_unit, terminal_objects=terminals,
                original_scope_preserved=True, no_science_accepted=True)


def start(out, preflight, units, prior_launch=None, pre_release_abort=None):
    """Recheck credit, arm the hard STOP and release a tested current-boot parent."""
    out.mkdir(parents=True, exist_ok=False)
    cloud = Cloud(out / 'control')
    git = lambda *args: subprocess.check_output(['git', *args], cwd=ROOT, text=True).strip()
    commit = git('rev-parse', 'HEAD')
    if git('branch', '--show-current') != BRANCH or git('status', '--porcelain', '--untracked-files=no'):
        raise ValueError('A clean prepared private branch is required')
    lock_sources()
    base = git('rev-parse', BASE_COMMIT+'^{commit}')
    prior = recovery(prior_launch, cloud, pre_release_abort) if prior_launch else None
    before, f = provider(cloud, preflight, units, prior)
    save(out / 'financial.json', f)
    save(out / 'provider-before.json', before)
    phase = 'references-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + commit[:7]
    dry = configuration(commit, phase, time.time(), units, f, prior)
    packet = out / 'source.bundle'
    subprocess.run(['git', 'bundle', 'create', packet, 'refs/heads/'+BRANCH, '^'+base], cwd=ROOT, check=True)
    transport = dict(kind='private_exact_Git_bundle', base=base, path=str(packet), bundle=binding(packet))
    source = source_code(dict(source=commit, repo=REPO), transport).replace('bootstrap-preserving-learning', BRANCH).replace(
                 'experiments/e031/source-transports','experiments/e040/source-transports')
    candidate_release = release_code(dry, dict(status='RUNNING')).replace(
        'from e039_phase import BOOT,validate,release_proof', 'from e040_phase import BOOT,scope,release_proof').replace(
        'validate(actual)', 'scope(actual)').replace('E039_RELEASED', 'E040_RELEASED')
    for label, code in [('source', source), ('host', host_code(dry)), ('release', candidate_release)]:
        compile(code, label, 'exec')
    save(out / 'prepared.json', dict(source=commit, phase=phase, transport=transport))
    seconds = dry['provider_seconds']
    started = False
    try:
        cloud.call(['compute', 'instances', 'set-scheduling', CPU, '--no-restart-on-failure',
                    '--max-run-duration='+str(seconds)+'s', '--instance-termination-action=STOP'], CPU_ZONE)
        scheduled = cloud.state()
        provider_stop(scheduled, before, seconds)
        if scheduled['status'] != 'TERMINATED':
            raise ValueError('Provider fallback installed only on the stopped original machine')
        started = True
        cloud.call(['compute', 'instances', 'start', CPU], CPU_ZONE)
        live = cloud.state()
        provider_stop(live, before, seconds)
        if live['status'] != 'RUNNING' or live['lastStartTimestamp'] == before['lastStartTimestamp']:
            raise ValueError('Fresh VM allocation unconfirmed')
        epoch = datetime.fromisoformat(live['lastStartTimestamp']).timestamp()
        c = configuration(commit, phase, epoch, units, f, prior)
        save(out / 'identity.json', c)
        save(out / 'provider-start.json', live)
        if c['provider_deadline_epoch'] >= ACTIVE:
            raise ValueError('Actual allocated start would cross original retention')
        for ix in range(5):
            check = subprocess.run(SSH + ['/bin/true'], capture_output=True, text=True, timeout=70)
            (out/f'ssh-ready-{ix}.log').write_text(check.stdout+check.stderr)
            if check.returncode == 0:
                break
        else:
            raise ValueError('Pinned Linux SSH readiness failed')
        remote(out, 'source-sync', source, seconds=180)
        remote(out, 'host', host_code(c), seconds=180)
        arm = ['sudo', '-n', '/usr/bin/python3', '-I', '-B', REPO+'/scripts/e040_arm.py',
               '--config', c['root']+'/config.json']
        remote(out, 'arm', 'import subprocess\nsubprocess.run('+repr(arm)+',check=True)\n', seconds=180)
        observed = cloud.state()
        provider_stop(observed, before, seconds)
        if observed['lastStartTimestamp'] != live['lastStartTimestamp']:
            raise ValueError('Allocation changed before release')
        save(out / 'provider-release.json', observed)
        proof = dict(status=observed['status'], provider_seconds=seconds,
                     provider_at=observed['lastStartTimestamp'], readback=binding(out / 'provider-release.json'))
        rendered = release_code(c, proof).replace(
            'from e039_phase import BOOT,validate,release_proof', 'from e040_phase import BOOT,scope,release_proof').replace(
            'validate(actual)', 'scope(actual)').replace('E039_RELEASED', 'E040_RELEASED')
        remote(out, 'release', rendered, seconds=90)
        save(out / 'released.json', dict(status='PASS_CURRENT_HELD_PARENT_RELEASED',
                 phase=phase, root=c['root'], current_provider_STOP=seconds, units=units))
        print('E040_SUPERVISED_RELEASED', phase, flush=True)
    except BaseException:
        if started:
            cloud.stop()
        raise


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--preflight', type=Path, required=True)
    p.add_argument('--units', nargs='+', choices=tuple(SCOPE), default=list(SCOPE))
    p.add_argument('--recover', type=Path)
    p.add_argument('--pre-release-abort', type=Path)
    a = p.parse_args()
    start(a.out.absolute(), a.preflight.absolute(), a.units, a.recover, a.pre_release_abort)

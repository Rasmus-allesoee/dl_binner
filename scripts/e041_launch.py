#!/usr/bin/env python3
"""Check current Free Trial coverage, then release one supervised E041 phase."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import time
import urllib.parse
import urllib.request

sys.path.insert(0, str(Path(__file__).absolute().parent))
from cached_completion_scope import E041, SCOPES
from e021_portable_cloud import Cloud, CPU, CPU_ZONE, PROJECT
from e024_coverage import binding
from e031_launch import save, source_code
from e033_launch import SSH, remote
from e038_launch import DISKS, SKUS, provider_stop
from e039_cached import archive_record
from e041_cached import read, sources
from e041_phase import (BASE, BUCKET, CEILING, EXPORT, GIB, GROWTH, LIMIT,
                        MOUNT, RESERVE, REVIEW_END, ROOT, STOP, TAIL_END, USER, archive_base, finance, validate)

BRANCH = 'marker-seeded-cross-bin-recovery'
PREVIOUS = 'c7fddd6bc79415e0de23fc35dae997896e71dfbc'
BUCKET_NAME = BUCKET.split('/')[2]
REPO = str(BASE/'repo')
STORE_RATE = .000027397
OUTBOUND = .12
OPS = .35


def authenticated(cloud, urls):
    """Return read-only provider metadata without writing ephemeral credentials."""
    token = subprocess.check_output([str(cloud.sdk), 'auth', 'print-access-token'],
                                    env=cloud.env, text=True).strip()
    for url in urls:
        req = urllib.request.Request(url, headers={'Authorization': 'Bearer '+token})
        with urllib.request.urlopen(req, timeout=90) as stream:
            yield json.load(stream)


def sku_catalog(cloud):
    """Read every needed ordinary Compute SKU at the live DKK account rates."""
    base = 'https://cloudbilling.googleapis.com/v1/services/6F81-5844-456A/skus'
    query = dict(currencyCode='DKK', pageSize=2000)
    keep = {}
    while True:
        value, = authenticated(cloud, [base+'?'+urllib.parse.urlencode(query)])
        for sku in value['skus']:
            if sku['skuId'] in SKUS.values():
                keep[sku['skuId']] = sku
        page = value.get('nextPageToken')
        if not page or len(keep) == len(SKUS):
            break
        query['pageToken'] = page
    if set(keep) != set(SKUS.values()):
        raise ValueError('Live applicable Compute Engine SKUs missing')
    return dict(checked_epoch=time.time(), skus=list(keep.values()))


def object_inventory(cloud, soft=False):
    """Inventory every retained generation and active soft-delete liability."""
    url = f'https://storage.googleapis.com/storage/v1/b/{BUCKET_NAME}/o'
    parameters = {'softDeleted' if soft else 'versions': 'true',
                  'fields': 'nextPageToken,items(name,generation,size,storageClass,softDeleteTime,hardDeleteTime)'}
    objects = []
    while True:
        value, = authenticated(cloud, [url+'?'+urllib.parse.urlencode(parameters)])
        objects.extend(value.get('items', []))
        page = value.get('nextPageToken')
        if not page:
            return objects
        parameters['pageToken'] = page


def estimate(browser, catalog, bucket, active, soft, now, scope=E041):
    """Bound complete allocation, return and existing storage with delayed usage."""
    if ((browser['status'], browser['account'], browser['scope'], browser['net_DKK']) !=
           ('Available', 'Paid', 'Certain usage; see Free Trial terms', 0)
            or browser.get('fresh_signed_in_read_only') is not True
            or browser.get('usage_delay_possible') is not True
            or not 0 <= now-catalog['checked_epoch'] < 7200
            or now+STOP+300 >= REVIEW_END
            or bucket['location'] != 'US-CENTRAL1' or bucket['default_storage_class'] != 'STANDARD'
            or bucket['public_access_prevention'] != 'enforced'
            or bucket['soft_delete_policy']['retentionDurationSeconds'] != '604800'
            or any(x['storageClass'] != 'STANDARD' for x in active+soft)):
        raise ValueError('Current scope, classes, billing status or retention incompatible')
    by_sku = {r['skuId']: r for r in catalog['skus']}
    rates, currency = {}, set()
    for label, sku in SKUS.items():
        rate = by_sku[sku]['pricingInfo'][0]
        conversion = rate['currencyConversionRate']
        currency.add(conversion)
        rates[label] = max(int(r['unitPrice']['units'])+r['unitPrice']['nanos']/1e9
                           for r in rate['pricingExpression']['tieredRates'])/conversion
    fx, = currency
    rate = 8*rates['cpu']+64*rates['memory']+rates['ip']
    active_bytes = sum(int(x['size']) for x in active)
    soft_bytes = sum(int(x['size']) for x in soft)
    store_hours = (TAIL_END-now)/3600
    original_disk = (812*rates['balanced']+30*rates['standard'])*(REVIEW_END-now)/3600/720
    protected = original_disk+(active_bytes+soft_bytes)/GIB*STORE_RATE*store_hours
    returned = EXPORT/GIB+.025
    value = dict(status=f'PASS_{scope.key.upper()}_CREDIT_ONLY', observed_epoch=now, billing_epoch=browser['checked_epoch'],
                 real_money_authorized=False, retention=[REVIEW_END, TAIL_END],
                 credit_expires_epoch=datetime.fromisoformat(browser['expiry']+'T00:00:00+01:00').timestamp(),
                 remaining_USD=browser['remaining_DKK']/fx, delayed_reserve_USD=35.,
                 protected_storage_USD=protected, existing_disk_USD=original_disk,
                 existing_active_bytes=active_bytes, existing_soft_deleted_bytes=soft_bytes,
                 hourly_USD=rate, compute_upper_USD=rate*STOP/3600, export_upper_USD=OUTBOUND*returned,
                 new_storage_upper_USD=STORE_RATE*store_hours*returned, operations_USD=OPS,
                 total_upper_USD=rate*STOP/3600+OUTBOUND*returned+STORE_RATE*store_hours*returned+OPS,
                 rates_USD=rates, FX_DKK_per_USD=fx,
                 source='Google ordinary E2, PD, network and same-region private Standard storage')
    finance(value, now, scope)
    return value


def provider(cloud, browser, output, prior_observations=None, scope=E041):
    """Bind policies, quotas, disk IDs, prior generation IDs and linked current credit."""
    before = cloud.state()
    if (before['status'] != 'TERMINATED' or not before['machineType'].endswith('/e2-highmem-8')
            or before['id'] != '8482831850264532522' or len(before['disks']) != 3
            or before.get('guestAccelerators') or before.get('resourcePolicies')
            or not before['shieldedInstanceConfig']['enableSecureBoot']):
        raise ValueError('The existing stopped E2 high-memory VM is required')
    for name, (disk_id, size, kind) in DISKS.items():
        disk = cloud.call(['compute','disks','describe',name], CPU_ZONE)
        if ((disk['id'], int(disk['sizeGb']), disk['type'].split('/')[-1]) != (disk_id, size, kind)
                or disk['users'] != [before['selfLink']]):
            raise ValueError('Existing attached disk identity differs: '+name)
    quota = {q['metric']: q for q in cloud.call(['compute','regions','describe','us-central1'])['quotas']}
    if quota['CPUS']['limit']-quota['CPUS']['usage'] < 8:
        raise ValueError('Eight Iowa E2 CPU allocations are required')
    if prior_observations is None:
        account = cloud.call(['billing','projects','describe',PROJECT])
        account_epoch = time.time()
    else:
        account = read(prior_observations/'account.json')
        account_epoch = account.pop('observed_epoch')
    if (not 0 <= time.time()-account_epoch < 7200 or account['projectId'] != PROJECT
            or account['billingEnabled'] is not True or browser['linked_account'] != account['billingAccountName']):
        raise ValueError('Signed-in credit and linked billing accounts differ')
    save(output/'account.json', dict(account, observed_epoch=account_epoch))
    for kind in ('bootstrap','baseline'):
        obj = archive_record(kind)
        metadata = cloud.call(['storage','objects','describe',obj['uri']+'#'+obj['generation']])
        if (str(metadata['generation']) != obj['generation']
                or int(metadata['size']) != obj['binding']['bytes']):
            raise ValueError('Prior verified immutable archive generation differs: '+kind)
    bucket = cloud.call(['storage','buckets','describe','gs://'+BUCKET_NAME])
    if prior_observations is None:
        catalog = sku_catalog(cloud)
        active, soft = object_inventory(cloud), object_inventory(cloud, soft=True)
    else:
        catalog = read(prior_observations/'catalog.json')
        active, soft = read(prior_observations/'versions.json'), read(prior_observations/'soft-deleted.json')
        proof = read(prior_observations/'estimate.json')
        if (not 0 <= time.time()-proof['observed_epoch'] < 7200
                or proof['existing_active_bytes'] != sum(int(x['size']) for x in active)
                or proof['existing_soft_deleted_bytes'] != sum(int(x['size']) for x in soft)):
            raise ValueError('Current same-task version inventory is unproven')
    for name, data in [('catalog', catalog), ('versions', active), ('soft-deleted', soft)]:
        save(output/f'{name}.json', data)
    return before, estimate(browser, catalog, bucket, active, soft, time.time(), scope)


def configuration(commit, phase, start, money, scope=E041):
    """Produce the sole native configuration schema from the provider start."""
    root = MOUNT/scope.key/phase
    return dict(experiment=scope.key, root=str(root), repo=REPO, source_commit=commit, vm_start_epoch=start,
                review_deadline_epoch=start+LIMIT, provider_deadline_epoch=start+STOP,
                setup_deadline_epoch=start+900, service_name=scope.key+'-'+phase, user=USER,
                financial=money, archive_prefix=archive_base(scope)+phase+'/')


def host_code(c):
    """Mount the exact existing task disk and measure both independent reserves."""
    return r'''import json,os,pathlib,shutil,subprocess,sys
c=CONFIG
r=pathlib.Path(c['root']); repo=pathlib.Path(c['repo']); mount=r.parents[1]
sys.path.insert(0,str(repo/'scripts'))
from e041_phase import BASE, BOOT, RESERVE, GROWTH, validate
from e041_cached import sources
from cached_completion_scope import configured
from e021_control_json import publish
if not os.path.ismount(BASE) or os.cpu_count()!=8:
 raise ValueError('Original source mount and eight-CPU VM required')
device=pathlib.Path('/dev/disk/by-id/google-e037-task-1794670128')
blocks=json.loads(subprocess.check_output(['lsblk','-J','-b','-o','SIZE,TYPE,FSTYPE,LABEL',str(device)],text=True))['blockdevices']
if blocks!=[dict(size=512*1024**3,type='disk',fstype='ext4',label='e037-task')]:
 raise ValueError('Existing ext4 work disk identity differs')
if not os.path.ismount(mount):
 subprocess.run(['sudo','-n','mount','-o','nodev,nosuid',str(device),str(mount)],check=True)
actual=pathlib.Path(subprocess.check_output(['findmnt','-n','-o','SOURCE','--target',str(mount)],text=True).strip())
task,source=shutil.disk_usage(mount),shutil.disk_usage(BASE)
if actual.resolve()!=device.resolve() or os.stat(mount).st_dev==os.stat(BASE).st_dev or task.free<RESERVE+GROWTH or source.free<RESERVE:
 raise ValueError('Measured task/source filesystem or reserve differs: '+str((task.free,source.free)))
c.update(used=task.used,device=os.stat(mount).st_dev,source_device=os.stat(BASE).st_dev)
validate(c); sources(configured(c))
r.mkdir(parents=True,exist_ok=False)
for name in ('logs','gates','tmp'):(r/name).mkdir()
publish(dict(boot_id=BOOT.read_text().strip(),source=source._asdict(),task=task._asdict(),
             device=str(device)),r/'host.json')
publish(c,r/'config.json')
print('E041_NATIVE_HEADROOM',task._asdict(),source._asdict(),flush=True)
'''.replace('CONFIG', repr(c), 1)


def release_code(c, provider):
    """Publish held release only for the same parent and independent provider clock."""
    from e039_launch import release_code as shared
    return shared(c, provider).replace('from e039_phase import BOOT,validate,release_proof',
                                       'from e041_phase import BOOT,validate,release_proof').replace(
                                           'E039_RELEASED', 'E041_RELEASED')


def start(output, browser, observations=None, scope=E041):
    """Price before allocation and give the tested native parent ownership after release."""
    output.mkdir(parents=True, exist_ok=False)
    cloud = Cloud(output/'control')

    def git(*args):
        return subprocess.check_output(['git',*args], cwd=ROOT, text=True).strip()

    source = git('rev-parse','HEAD')
    if git('status','--porcelain','--untracked-files=no') or git('branch','--show-current') != scope.branch:
        raise ValueError('Use the exact clean prepared E041 branch')
    frozen = sources(scope)
    before, money = provider(cloud, read(browser), output, observations, scope)
    save(output/'financial.json', money)
    save(output/'provider-before.json', before)
    packet = output/'source.bundle'
    subprocess.run(['git','bundle','create',str(packet),'refs/heads/'+scope.branch,'^'+scope.previous],
                   cwd=ROOT, check=True)
    transport = dict(kind='private_exact_Git_bundle', base=scope.previous, path=str(packet), bundle=binding(packet))
    sync = source_code(dict(source=source, repo=REPO), transport).replace(
        'bootstrap-preserving-learning', scope.branch).replace(
            'experiments/e031/source-transports',f'experiments/{scope.key}/source-transports')
    phase = scope.phase+'-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+source[:7]
    now = time.time()
    probe = configuration(source, phase, now-1, money, scope)
    validate(probe, now, mounted=False)
    for label, program in [('sync', sync), ('host', host_code(probe)),
                           ('release', release_code(probe, {'status':'RUNNING'}))]:
        compile(program, label, 'exec')
    save(output/'prepared.json', dict(source=source, source_lock=frozen, phase=phase,
                                      transport=transport, archive_prefix=probe['archive_prefix']))
    starting = False
    released = False
    try:
        cloud.call(['compute','instances','set-scheduling',CPU,'--no-restart-on-failure',
                    '--max-run-duration='+str(STOP)+'s','--instance-termination-action=STOP'], CPU_ZONE)
        stopped = cloud.state()
        provider_stop(stopped, before, STOP)
        if stopped['status'] != 'TERMINATED':
            raise ValueError('Unexpected provider start before release')
        finance(money, time.time(), scope)
        starting = True
        cloud.call(['compute','instances','start',CPU], CPU_ZONE)
        live = cloud.state()
        provider_stop(live,before,STOP)
        if live['status'] != 'RUNNING' or live['lastStartTimestamp'] == before['lastStartTimestamp']:
            raise ValueError('Fresh provider RUNNING allocation not verified')
        epoch = datetime.fromisoformat(live['lastStartTimestamp']).timestamp()
        c = configuration(source, phase, epoch, money, scope)
        save(output/'identity.json', c)
        save(output/'provider-start.json', live)
        for i in range(4):
            ready = subprocess.run(SSH+['/bin/true'],text=True,capture_output=True,timeout=70)
            (output/f'ssh-ready-{i}.log').write_text(ready.stdout+ready.stderr)
            if ready.returncode == 0:
                break
        else:
            raise ValueError('Pinned SSH could not reach the booted guest')
        remote(output, 'source-sync', sync)
        remote(output, 'host', host_code(c))
        command = ['sudo','-n','/usr/bin/python3','-I','-B',REPO+'/scripts/e041_arm.py',
                   '--config',c['root']+'/config.json']
        remote(output,'arm','import subprocess\nsubprocess.run('+repr(command)+',check=True)\n')
        checked = cloud.state()
        provider_stop(checked,before,STOP)
        if checked['status'] != 'RUNNING' or checked['lastStartTimestamp'] != live['lastStartTimestamp']:
            raise ValueError('Provider start changed before held release')
        save(output/'provider-release.json', checked)
        remote(output,'release',release_code(c, dict(status=checked['status'],time=checked['lastStartTimestamp'],
                                                    seconds=STOP,readback=binding(output/'provider-release.json'))))
        released = True
        save(output/'released.json',dict(status='SUPERVISED_RELEASED', phase=phase,
                                         root=c['root'], source=source, provider_STOP_seconds=STOP))
    except BaseException as exc:
        save(output/'launch-error.json', dict(error=repr(exc), released=released))
        if starting and not released:
            # A lost SSH response after publishing release is ambiguous. The
            # armed watchdog remains authoritative once the guest confirms it.
            try:
                evidence = cloud.call(['compute','instances','get-guest-attributes',CPU,
                                       f'--query-path={scope.namespace}/status'],CPU_ZONE)
                save(output/'failed-launch-guest.json', evidence)
                entries = (evidence if isinstance(evidence, list) else
                           evidence.get('queryValue',{}).get('items',[]))
                own = [json.loads(x['value']) for x in entries if x.get('key') == 'status']
                released = any(v['root'] == c['root'] and v['status'] != 'HELD' for v in own)
            except Exception:
                pass
            if not released:
                cloud.stop()
        raise


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--output', type=Path, required=True)
    cli.add_argument('--browser', type=Path, required=True)
    cli.add_argument('--observations', type=Path)
    cli.add_argument('--experiment', choices=SCOPES, default=E041.key)
    args = cli.parse_args()
    start(args.output.absolute(), args.browser, args.observations, SCOPES[args.experiment])

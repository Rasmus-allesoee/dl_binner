#!/usr/bin/env python3
"""Price, start and release the existing E2 worker for the exact E043 source."""

import argparse
import base64
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))

from e021_portable_cloud import Cloud, CPU, CPU_ZONE, PROJECT
from e024_coverage import binding
from e031_launch import save, source_code
from e033_launch import SSH, remote
from e038_launch import DISKS, SKUS, provider_stop
from e039_cached import archive_record, read
from e041_launch import STORE_RATE, OUTBOUND
from e043_native import (BASE, BUCKET, EXP, EXPORT, GIB, GROWTH, MOUNT, RESERVE, WORK_HOURS, STOP_HOURS,
                         frozen_science, selected_modes)

PILOT = ROOT/'artifacts/e043-competitive-genome-assignment/pilot-20261123'
ACTIVE = '2026-12-03T00:00:00+01:00'
TAIL = '2026-12-10T00:00:00+01:00'
BRANCH = 'competitive-genome-assignment'
REPO = str(BASE/'repo')
USER = 'rasmus_allesoee_gmail_com'


def epoch(stamp):
    """Parse an independently recorded timestamp with its original offset."""
    return datetime.fromisoformat(stamp).timestamp()


def price(directory, before, work_hours=WORK_HOURS, stop_hours=STOP_HOURS):
    """Price the complete approved schedule, including preservation and delayed use."""
    STOP = int(stop_hours*3600)
    now = time.time()
    browser = read(directory/'browser-private.json')
    account = read(directory/'live-billing-link-private.json')
    catalog = read(directory/'catalog-private.json')
    bucket = read(directory/'bucket-private.json')
    disk = read(directory/'disks-private.json')
    region = read(directory/'region-private.json')
    live, softly = (read(directory/f'{k}-private.json') for k in ('versions','soft'))
    quota = {q['metric']:q for q in region['quotas']}
    if (account['billingEnabled'] is not True or account['billingAccountName'] != browser['linked_account']
            or account['projectId'] != PROJECT or not browser['fresh_signed_in_read_only']
            or browser['status'] != 'Available' or browser['account'] != 'Paid' or browser['net_DKK'] != 0
            or not 0 <= now-browser['checked_epoch'] < 7200 or not 0 <= now-catalog['checked_epoch'] < 7200
            or before['status'] != 'TERMINATED' or before['id'] != '8482831850264532522'
            or not before['machineType'].endswith('/e2-highmem-8') or not before['shieldedInstanceConfig']['enableSecureBoot']
            or len(before['disks']) != 3 or before.get('guestAccelerators') or before.get('resourcePolicies')
            or quota['CPUS']['limit']-quota['CPUS']['usage'] < 8
            or bucket['location'] != 'US-CENTRAL1' or bucket['default_storage_class'] != 'STANDARD'
            or bucket['public_access_prevention'] != 'enforced'
            or bucket['soft_delete_policy']['retentionDurationSeconds'] != '604800'
            or bucket.get('autoclass') or any(x['storageClass'] != 'STANDARD' for x in live+softly)):
        raise ValueError('Linked live credit, quota or the existing E2/bucket protection contract differs')
    for name, (identity,size,kind) in DISKS.items():
        d = disk[name]
        if (d['id'],int(d['sizeGb']),d['type'].split('/')[-1],d['users']) != (identity,size,kind,[before['selfLink']]):
            raise ValueError('Existing protected disk differs: '+name)
    for name, receipt in read(directory/'caches-private.json').items():
        exact = archive_record(name)
        if str(receipt['generation']) != exact['generation'] or int(receipt['size']) != exact['binding']['bytes']:
            raise ValueError('Accepted cache archive generation changed')
    by_id = {s['skuId']:s for s in catalog['skus']}
    fx, = {s['pricingInfo'][0]['currencyConversionRate'] for s in catalog['skus']}
    rates = {label:max(int(p['unitPrice']['units'])+p['unitPrice']['nanos']/1e9
                       for p in by_id[sku]['pricingInfo'][0]['pricingExpression']['tieredRates'])/fx
             for label,sku in SKUS.items()}
    active, tail = epoch(ACTIVE),epoch(TAIL)
    expiry = epoch(browser['expiry']+'T00:00:00+01:00')
    if not now+STOP+600 < active < tail < expiry:
        raise ValueError('Renewed compute and storage schedule must fit before trial expiry')
    hourly = 8*rates['cpu']+64*rates['memory']+rates['ip']
    archive_gib = sum(int(x['size']) for x in live+softly)/GIB
    pd = (812*rates['balanced']+30*rates['standard'])*(active-now)/3600/720
    protected_archives = archive_gib*STORE_RATE*(tail-now)/3600
    # Three output modes plus qualification evidence, with a second verified
    # download allowance and the ordinary GCS operations allowance.
    new_gib = 4*EXPORT/GIB+.1
    egress = 2*new_gib*OUTBOUND
    storage = new_gib*STORE_RATE*(tail-now)/3600
    expected = 12*hourly+pd+protected_archives+OUTBOUND*1.25+1.25*STORE_RATE*(tail-now)/3600+1.
    gross = stop_hours*hourly+pd+protected_archives+egress+storage+1.
    if gross+35. >= browser['remaining_DKK']/fx:
        raise ValueError('Renewed full cost plus delayed use exceeds remaining eligible credits')
    return dict(status='PASS_CREDIT_ONLY',source='live linked Paid account and ordinary Google product catalog',
                observed_epoch=now,credit_expires_epoch=expiry,credit_snapshot_epoch=browser['checked_epoch'],
                remaining_DKK=browser['remaining_DKK'],remaining_USD=browser['remaining_DKK']/fx,
                FX_DKK_per_USD=fx,real_money_authorized=False,rates_USD=rates,hourly_USD=hourly,
                work_hours=work_hours,provider_STOP_hours=stop_hours,active_storage_until=ACTIVE,automatic_tail_until=TAIL,
                active_storage_epoch=active,automatic_tail_epoch=tail,delayed_reserve_USD=35.,
                expected_hours_assumption=12,expected_total_USD=expected,upper_total_USD=gross,
                existing_discount_unassumed=True,
                expected_delivery_GiB=1.25,upper_delivery_GiB=new_gib,archive_inventory_GiB=archive_gib,
                upper_compute_and_IP_USD=stop_hours*hourly,existing_disk_USD=pd,
                existing_archive_USD=protected_archives,new_archive_USD=storage,egress_USD=egress,operations_USD=1.)


def payload():
    """Build a tiny source-blind qualification packet from the accepted local fixture."""
    local = read(PILOT/'checkpoint-fixture/result/completed.json')
    run = read(EXP/'pilot/run-observed.json')
    assert run['status']=='ADVANCE'
    paths = read(PILOT/'checkpoint-fixture/paths.json')
    inputs = {k:Path(v) for k,v in paths.items()}
    inputs.update({k+'_metadata':inputs[k].with_suffix('.json') for k in ('features','embeddings')})
    if {k:binding(p) for k,p in inputs.items()} != local['inputs']:
        raise ValueError('Accepted tiny fixture bytes differ')
    if (binding(inputs['model']) != run['files']['fit-pilot-1/checkpoint.json']
            or local['inputs']['model'] != run['files']['fit-pilot-1/checkpoint.json']):
        raise ValueError('The passing external checkpoint differs')
    names = dict(E023='E023.json',E032='E032.json',features='features.npz',embeddings='embeddings.npz',
                 model='model.json',markers='markers.json',fasta='input.fna',
                 features_metadata='features.json',embeddings_metadata='embeddings.json')
    files = {names[k]:dict(binding=binding(p),data=base64.b64encode(p.read_bytes()).decode()) for k,p in inputs.items()}
    return names,files,{k:local[k] for k in ('axes','inputs')}


def host_code(c, packet):
    """Prepare exact mounted input bytes and arm the tested same-boot exit watcher."""
    names,files,local = packet
    return r'''import base64,json,os,pathlib,pwd,shutil,subprocess,sys,time
C=CONFIG
FILES=PACKET
NAMES=KEYS
root=pathlib.Path(C['root'])
repo=pathlib.Path(C['repo'])
sys.path.insert(0,str(repo/'scripts'))
from e009_exit_watchdog import identity
from e021_control_json import publish
from e024_coverage import binding
from e031_phase import service_content
from e037_oom_probe import qualify
from e039_arm import system
from e043_native import BASE, MOUNT, RESERVE, GROWTH, BOOT, layout
layout(C)
dev=pathlib.Path('/dev/disk/by-id/google-e037-task-1794670128')
blk=json.loads(subprocess.check_output(['lsblk','-J','-b','-o','SIZE,TYPE,FSTYPE,LABEL',str(dev)],text=True))['blockdevices']
if blk != [dict(size=512*1024**3,type='disk',fstype='ext4',label='e037-task')]:
 raise ValueError('Protected task disk identity differs')
if not os.path.ismount(MOUNT):
 subprocess.run(['sudo','-n','mount','-o','nodev,nosuid',str(dev),str(MOUNT)],check=True)
actual=pathlib.Path(subprocess.check_output(['findmnt','-n','-o','SOURCE','--target',str(MOUNT)],text=True).strip())
task,source=shutil.disk_usage(MOUNT),shutil.disk_usage(BASE)
if (actual.resolve()!=dev.resolve() or not os.path.ismount(BASE) or os.cpu_count()!=8
    or os.stat(MOUNT).st_dev==os.stat(BASE).st_dev or task.free < RESERVE+GROWTH or source.free < RESERVE):
 raise ValueError('Verified existing disks, CPU axis or measured headroom differs')
C.update(used=task.used,device=os.stat(MOUNT).st_dev,source_device=os.stat(BASE).st_dev)
if os.getuid()!=0: raise ValueError('Native service arming requires the existing administrative role')
# Attempt 1 (2026-11-25) was restarted mid-run by unattended-upgrades/needrestart.
# Hold automatic package activity for this boot only: runtime masks vanish at reboot.
for timer in ('apt-daily.timer','apt-daily-upgrade.timer'):
 subprocess.run(['systemctl','stop',timer],check=True,timeout=45)
subprocess.run(['systemctl','mask','--runtime','apt-daily.service','apt-daily-upgrade.service',
                'unattended-upgrades.service'],check=True,timeout=45)
# The resident unattended-upgrade-shutdown helper is not a package job; test the apt
# services and exact package-tool process names instead (launch-01 hung on a pattern).
def package_job():
 states=[subprocess.run(['systemctl','is-active',u],capture_output=True,text=True).stdout.strip()
         for u in ('apt-daily.service','apt-daily-upgrade.service')]
 tools=[subprocess.run(['pgrep','-x',n],capture_output=True).returncode==0 for n in ('dpkg','apt-get','apt')]
 return any(s in ('active','activating','deactivating','reloading') for s in states) or any(tools)
for _ in range(300):
 if not package_job(): break
 time.sleep(1)
else:
 raise ValueError('Automatic package activity did not finish within 300 s before arming')
held={u:subprocess.run(['systemctl','is-enabled',u],capture_output=True,text=True).stdout.strip()
      for u in ('apt-daily.service','apt-daily-upgrade.service','unattended-upgrades.service')}
if set(held.values())!={'masked-runtime'}: raise ValueError('Automatic package hold not verified: '+repr(held))
C.update(package_hold=held)
root.mkdir(parents=True,exist_ok=False)
for name in ('payload','work','logs','tmp','paths','return','empty','evidence','delivery','gates'):
 (root/name).mkdir()
for name,item in FILES.items():
 p=root/'payload'/name
 with p.open('xb') as out: out.write(base64.b64decode(item['data'],validate=True))
 if binding(p)!=item['binding']: raise ValueError('Fixture transport changed: '+name)
publish({k:str(root/'payload'/v) for k,v in NAMES.items() if not k.endswith('_metadata')},root/'payload/paths.json')
boot=BOOT.read_text().strip()
publish(dict(boot_id=boot,task=task._asdict(),source=source._asdict(),device=str(dev)),root/'host.json')
cfg=root/'config.json'
publish(C,cfg)
owner=pwd.getpwnam(C['user'])
for item in [root,*root.rglob('*')]:
 os.chown(item,owner.pw_uid,owner.pw_gid)
# Qualify normal, crash and isolated-child OOM behavior using the maintained test.
qualify(repo,root,C['service_name'],C['user'])
prog=repo/'scripts/e043_native.py'
unit=C['service_name']+'.service'
watch=C['service_name']+'-exit'
un=pathlib.Path('/run/systemd/system')
data=service_content(root,'/usr/bin/python3',prog,cfg,C['user'])
data+=(f'OOMPolicy=continue\nMemoryMax=46000000000\nRuntimeMaxSec={int(C["work_deadline_epoch"]-time.time())}\n'
       f'ExecStopPost=/usr/bin/python3 -I -B {prog} --config {cfg} --finish\n')
def unitfile(name,body):
 (un/name).write_text(body)
def control(*args):
 return system(*args)
unitfile(unit,data)
control('daemon-reload')
control('start',unit)
for _ in range(100):
 if (root/'started.json').exists(): break
 time.sleep(.15)
start=json.loads((root/'started.json').read_text())
proc=identity(int(control('show',unit,'-p','MainPID','--value')))
if proc != start['identity'] or start['boot_id']!=boot: raise ValueError('Held parent differs')
wd=root/'watchdog'
wd.mkdir()
for name in ('e009_exit_watchdog.py','e011_exit_watchdog.py'):
 shutil.copyfile(repo/'scripts'/name,wd/name)
state=pathlib.Path('/var/lib')/watch
wc=wd/'current.json'
publish(dict(boot_id=boot,process=proc,workflow_root=str(root),exit_grace_seconds=90,
             exit_snapshot_uri=C['archive_prefix']+'watchdog-exit.json'),wc)
unitfile(watch+'.service','[Unit]\nDescription=E043 boot and process shutdown\n[Service]\nType=oneshot\n'
         f'ExecStart=/usr/bin/python3 -I -B {wd}/e011_exit_watchdog.py --base {wd}/e009_exit_watchdog.py '
         f'--config {wc} --state {state} --evidence {root}/logs\nTimeoutStartSec=60\n')
unitfile(watch+'.timer',f'[Timer]\nOnActiveSec=1\nOnUnitActiveSec=30\nAccuracySec=1\nUnit={watch}.service\n')
control('daemon-reload')
control('start',watch+'.timer')
control('start',watch+'.service')
native=json.loads((state/'status.json').read_text())
if (native['boot_id']!=boot or native['expected_process']!=proc or native['observed_process']!=proc
    or native['decision']!='workflow alive' or control('is-active',unit)!='active'
    or control('is-active',watch+'.timer')!='active'):
 raise ValueError('Independent current-boot shutdown readback differs')
publish(native,root/'logs/watchdog-live.json')
os.chown(root/'logs/watchdog-live.json',owner.pw_uid,owner.pw_gid)
with (root/'logs/watchdog-tests.log').open('x') as log:
 subprocess.run(['/usr/bin/python3','-I','-B','-m','unittest','discover','-s',str(repo/'tests'),
                 '-p','test_e009_exit_watchdog.py','-v'],cwd=repo,stdout=log,stderr=subprocess.STDOUT,
                check=True,timeout=40)
os.chown(root/'logs/watchdog-tests.log',owner.pw_uid,owner.pw_gid)
print(json.dumps(dict(boot=boot,process=proc,config=binding(cfg),task_free=task.free,source_free=source.free)),flush=True)
'''.replace('CONFIG',repr(dict(c,local_fixture=local)),1).replace('PACKET',repr(files),1).replace('KEYS',repr(names),1)


def release_code(c):
    """Release exactly the still-held process on the verified provider start."""
    return r'''import json,pathlib,sys,time
c=CONFIG
root=pathlib.Path(c['root'])
sys.path.insert(0,str(pathlib.Path(c['repo'])/'scripts'))
from e021_control_json import publish
from e024_coverage import binding
from e009_exit_watchdog import identity
from e039_arm import system
started=json.loads((root/'started.json').read_text())
watch=json.loads((root/'logs/watchdog-live.json').read_text())
if (time.time()>=c['setup_deadline_epoch'] or started['identity']!=identity(started['identity']['pid'])
    or watch['observed_process']!=started['identity'] or watch['boot_id']!=started['boot_id']
    or system('is-active',c['service_name']+'-exit.timer')!='active'):
 raise ValueError('Current held process no longer releasable')
publish(dict(process=started['identity'],boot_id=started['boot_id'],config=binding(root/'config.json'),
             provider_start_epoch=c['vm_start_epoch'],owner_storage_plan=c['financial']['active_storage_until']),
        root/'release.json')
print('E043 released',root,flush=True)
'''.replace('CONFIG',repr(c),1)


def arm_remote(out, code):
    """Run the version-bound protected host script through the admitted SSH account."""
    (out/'native-arm.py').write_text(code)
    result = subprocess.run(SSH+['sudo -n /usr/bin/python3 -I -B -'],input=code,
                            capture_output=True,text=True,timeout=500)
    (out/'native-arm.log').write_text(result.stdout+result.stderr)
    print(result.stdout+result.stderr,flush=True)
    result.check_returncode()


def main(preflight, out, modes=None, work_hours=WORK_HOURS, stop_hours=STOP_HOURS):
    """Start one bounded allocation and leave the independently guarded workflow running.

    modes limits a recovery attempt to named community modes (default: all three).
    work_hours/stop_hours set the guest work deadline and provider STOP for this attempt.
    """
    modes = tuple(modes or ())
    STOP = int(stop_hours*3600)
    if not 0 < work_hours < stop_hours:
        raise ValueError('Guest work deadline must precede the provider STOP')
    out.mkdir()
    cloud = Cloud(out/'control')
    def git(*args):
        return subprocess.check_output(['git',*args],cwd=ROOT,text=True).strip()
    if git('branch','--show-current') != BRANCH or git('status','--porcelain','--untracked-files=no'):
        raise ValueError('Clean correct current branch required')
    commit = git('rev-parse','HEAD')
    parent = git('rev-parse','6ba6a6b')
    frozen_science()
    if modes:
        selected_modes(dict(modes=modes))
    packet = payload()
    bundle = out/'source.bundle'
    subprocess.run(['git','bundle','create',str(bundle),'refs/heads/'+BRANCH,'^'+parent],cwd=ROOT,check=True)
    transport = dict(kind='private_exact_Git_bundle',base=parent,path=str(bundle),bundle=binding(bundle))
    sync = source_code(dict(source=commit,repo=REPO),transport).replace(
        'bootstrap-preserving-learning',BRANCH).replace('experiments/e031/source-transports','experiments/e043/source-transports')
    compile(sync,'E043 exact private Git','exec')
    before = cloud.state()
    finance = price(preflight,before,work_hours,stop_hours)
    save(out/'financial.json',finance)
    save(out/'provider-before.json',before)
    phase = 'competitive-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+commit[:7]
    partial = dict(phase=phase,root=str(MOUNT/'e043'/phase),repo=REPO,source_commit=commit,
                   service_name='e043-'+phase,user=USER,financial=finance,archive_prefix=BUCKET+phase+'/',
                   checkpoint=packet[2]['inputs']['model'])
    if modes:
        partial['modes'] = list(modes)
    # Render and compile the actual schema before scheduling any provider action.
    def config(start):
        return dict(partial,vm_start_epoch=start,setup_deadline_epoch=start+1800,
                    work_deadline_epoch=start+work_hours*3600,provider_deadline_epoch=start+STOP,
                    transport=transport['bundle'])
    compile(host_code(config(time.time()),packet),'E043 held host','exec')
    compile(release_code(config(time.time())),'E043 release','exec')
    starting, released = False, False
    try:
        cloud.call(['compute','instances','set-scheduling',CPU,'--no-restart-on-failure',
                    '--max-run-duration='+str(STOP)+'s','--instance-termination-action=STOP'],CPU_ZONE)
        control = cloud.state()
        provider_stop(control,before,STOP)
        if control['status']!='TERMINATED':
            raise ValueError('Expected verified stopped instance before start')
        starting = True
        cloud.call(['compute','instances','start',CPU],CPU_ZONE)
        live = cloud.state()
        provider_stop(live,before,STOP)
        if live['status']!='RUNNING' or live['lastStartTimestamp']==before['lastStartTimestamp']:
            raise ValueError('Fresh provider start not verified')
        start = epoch(live['lastStartTimestamp'])
        c = config(start)
        save(out/'provider-start.json',live)
        save(out/'identity.json',c)
        for i in range(4):
            command = subprocess.run(SSH+['/bin/true'],capture_output=True,timeout=70)
            (out/f'ssh-ready-{i}.log').write_bytes(command.stdout+command.stderr)
            if command.returncode==0:
                break
        else:
            raise ConnectionError('Pinned IAP SSH did not reach the current guest')
        remote(out,'sync',sync,seconds=240)
        arm_remote(out,host_code(c,packet))
        recheck = cloud.state()
        provider_stop(recheck,before,STOP)
        if recheck['status']!='RUNNING' or recheck['lastStartTimestamp']!=live['lastStartTimestamp']:
            raise ValueError('Provider STOP/start changed before release')
        save(out/'provider-release.json',recheck)
        remote(out,'release',release_code(c))
        released = True
        save(out/'released.json',dict(status='SUPERVISED_RELEASED',phase=phase,source=commit))
    except BaseException as error:
        save(out/'launch-error.json',dict(error=repr(error),released=released))
        if starting and not released:
            cloud.stop()
        raise


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('preflight',type=Path)
    cli.add_argument('out',type=Path)
    cli.add_argument('--modes',nargs='+',help='Recovery subset of community modes')
    cli.add_argument('--work-hours',type=float,default=WORK_HOURS)
    cli.add_argument('--stop-hours',type=float,default=STOP_HOURS)
    a = cli.parse_args()
    main(a.preflight,a.out,a.modes,a.work_hours,a.stop_hours)

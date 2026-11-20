#!/usr/bin/env python3
"""Launch only the credit-covered E039 cached comparison on existing resources."""
import argparse
import base64
from datetime import datetime, timezone
import json
from pathlib import Path
import shlex
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).absolute().parent))
from e021_portable_cloud import Cloud, CPU, CPU_ZONE, PROJECT
from e024_coverage import binding
from e031_launch import save, source_code
from e033_launch import SSH, remote
from e038_launch import DISKS, SKUS
from e039_cached import archive_record, read, verify_sources
from e039_phase import (BASE, BUCKET, CEILING, EXPORT, EXP, GIB, GROWTH, LIMIT,
                        MOUNT, RESERVE, REVIEW_END, ROOT, STOP, TAIL_END, finance)

BRANCH='genome-core-fragment-reassignment'
PREDECESSOR='f2fd8789ad91e04b30aeefd2fb2a74acd1081790'
USER='rasmus_allesoee_gmail_com'
REPO=str(BASE/'repo')


def cost_case(bill, catalog, bucket, archive_upper_GiB, now=None):
    """Price new and protected storage separately from the complete allocation."""
    now=time.time() if now is None else now
    b, q=read(bill),read(catalog)
    if ((b['status'],b['account'],b['scope'],b['net_DKK']) !=
            ('Available','Paid','Certain usage; see Free Trial terms',0)
            or not 0<=now-q['checked_epoch']<7200 or now+STOP>=REVIEW_END
            or not b['usage_delay_possible'] or bucket['location']!='US-CENTRAL1'
            or bucket['default_storage_class']!='STANDARD'
            or bucket['soft_delete_policy']['retentionDurationSeconds']!='604800'
            or bucket['public_access_prevention']!='enforced'):
        raise ValueError('Live account/product/retention case differs')
    byid={r['skuId']:r for r in q['skus']}
    rates,x={},set()
    for label, sku in SKUS.items():
        p=byid[sku]['pricingInfo'][0]
        fx=p['currencyConversionRate']
        x.add(fx)
        rates[label]=max(int(t['unitPrice']['units'])+t['unitPrice']['nanos']/1e9
                         for t in p['pricingExpression']['tieredRates'])/fx
    fx,=x
    hourly=8*rates['cpu']+64*rates['memory']+rates['ip']
    compute=hourly*STOP/3600
    archive=(TAIL_END-now)/3600*.000027397
    # Preexisting disks plus an all-version GCS reserve are charged even stopped.
    protected=(812*rates['balanced']+30*rates['standard'])*(REVIEW_END-now)/3600/720 + archive_upper_GiB*archive
    export=.12*(EXPORT/GIB+.01)  # Payload and independently closed terminal/controls.
    store=(EXPORT/GIB+.01)*archive
    result=dict(status='PASS_E039_CREDIT_ONLY', observed_epoch=now,billing_epoch=b['checked_epoch'],credit_remaining_USD=b['remaining_DKK']/fx,
                credit_expires_epoch=datetime.fromisoformat(b['expiry']+'T00:00:00+01:00').timestamp(),
                review_end_epoch=REVIEW_END,tail_end_epoch=TAIL_END,delayed_reserve_USD=35,protected_storage_USD=protected,
                ceiling_USD=CEILING,new_upper_USD=compute+export+store+.35,
                compute_rate_USD_per_hour=hourly,compute_USD_upper=compute,
                export_USD_upper=export,new_storage_USD_upper=store,operations_reserve_USD=.35, new_disks=0,
                rates_USD=rates,billing=b,billing_receipt=binding(bill),catalog=binding(catalog),
                storage_rates=dict(standard_USD_per_GiB_hour=.000027397, outbound_USD_per_GiB=.12),
                protected_archive_GiB_upper=archive_upper_GiB,real_money_authorized=False,
                invoice=False,coverage_basis='Google ordinary E2, PD, VM IPv4, same-region Standard GCS and transfer; no third-party products')
    finance(result,now)
    return result


def config(source, phase, preflight, start, recovery=None, provider_seconds=STOP):
    """Supply the actual provider clock and complete held-parent schedule."""
    original=recovery['original_start_epoch'] if recovery else start
    value=dict(root=str(MOUNT/'e039'/phase),repo=REPO,source_commit=source,operations_source=source,
                vm_start_epoch=start,review_deadline_epoch=original+LIMIT,provider_deadline_epoch=start+provider_seconds,
                provider_seconds=provider_seconds,
                setup_deadline_epoch=start+15*60,user=USER,service_name='e039-'+phase,
                financial=preflight,archive_prefix=BUCKET+phase+'/')
    if recovery:
        value['recovery']=recovery
    return value


def host_code(c, wheel):
    """Mount only the original task disk, then stage the bounded owned wheel."""
    p=Path(wheel)
    return r'''import base64,json,os,pathlib,shutil,subprocess,sys
c=CONFIG
r=pathlib.Path(c['root']); repo=pathlib.Path(c['repo']); mount=r.parents[1]
sys.path.insert(0,str(repo/'scripts'))
from e039_phase import BASE, BOOT, RESERVE, GROWTH, layout, validate
from e039_cached import verify_sources
from e024_coverage import binding, write
from e021_control_json import publish
if not os.path.ismount(BASE) or os.cpu_count()!=8:raise ValueError('Original mounted source and host allocation required')
device=pathlib.Path('/dev/disk/by-id/google-e037-task-1794670128')
blocks=json.loads(subprocess.check_output(['lsblk','-J','-b','-o','SIZE,TYPE,FSTYPE,LABEL',str(device)],text=True))['blockdevices']
if blocks!=[dict(size=512*1024**3,type='disk',fstype='ext4',label='e037-task')]:raise ValueError('Exact task disk required')
if not os.path.ismount(mount):
 subprocess.run(['sudo','-n','mount','-o','nodev,nosuid',str(device),str(mount)],check=True)
actual=pathlib.Path(subprocess.check_output(['findmnt','-n','-o','SOURCE','--target',str(mount)],text=True).strip())
task,source=shutil.disk_usage(mount),shutil.disk_usage(BASE)
if actual.resolve()!=device.resolve() or os.stat(mount).st_dev==os.stat(BASE).st_dev or task.free<RESERVE+GROWTH or source.free<RESERVE:
 raise ValueError('Measured original native headroom/device differs')
c.update(used=task.used,device=os.stat(mount).st_dev)
validate(c);verify_sources()
r.mkdir(parents=True,exist_ok=False)
for name in ('logs','gates','payload','tmp'):(r/name).mkdir()
file=r/'payload'/WHEEL
if 'recovery' in c:
 file=pathlib.Path(c['recovery']['root'])/'payload'/file.name
else:
 with file.open('xb') as f:f.write(base64.b64decode(PAYLOAD,validate=True))
if binding(file)!=BINDING:raise ValueError('Owned wheel transport differs')
publish(dict(user=c['user'],boot_id=BOOT.read_text().strip(),source=source._asdict(),task=task._asdict(),
             device=str(device),wheel=binding(file)),r/'host.json')
publish(c,r/'config.json')
print('E039_NATIVE_HEADROOM',task._asdict(),source._asdict(),flush=True)
'''.replace('CONFIG',repr(c),1).replace('WHEEL',repr(p.name),1).replace(
        'PAYLOAD',repr('' if 'recovery' in c else base64.b64encode(p.read_bytes()).decode()),1).replace('BINDING',repr(binding(p)),1)


def release_code(c, provider):
    """Publish the release only after verifying actual provider STOP and both units."""
    if provider['status']!='RUNNING':
        raise ValueError('Provider must report running before release')
    return r'''import pathlib, subprocess, sys, time
c=CONFIG
r=pathlib.Path(c['root']);sys.path.insert(0,str(pathlib.Path(c['repo'])/'scripts'))
from e039_cached import read
from e039_phase import BOOT,validate,release_proof
from e009_exit_watchdog import identity
from e024_coverage import binding
from e021_control_json import publish
path=r/'config.json'
actual=read(path);validate(actual)
before=r/'logs/supervision.json';s=read(before)
for name in [s['parent'],s['watchdog']]:
 subprocess.run(['systemctl','is-active','--quiet',name],check=True)
process=identity(s['process']['pid']);boot=BOOT.read_text().strip()
release=dict(config=binding(path),process=process,boot_id=boot,
    provider_action='STOP',provider_status='RUNNING',provider_deadline_epoch=c['provider_deadline_epoch'],
    source=c['source_commit'],supervision=binding(before),provider=PROVIDER,epoch=time.time())
release_proof(actual,path,release,read(r/'logs/watchdog-live-before-release.json'),process,boot)
publish(release,r/'release.json')
print('E039_RELEASED',release,flush=True)
'''.replace('CONFIG',repr(c),1).replace('PROVIDER',repr(provider),1)


def preflight(cloud, bill, catalog, archive_upper):
    """Validate the exact existing provider machine, quota, data and eligible scope."""
    state=cloud.state()
    if (state['status']!='TERMINATED' or not state['machineType'].endswith('/e2-highmem-8')
            or state['id']!='8482831850264532522' or len(state['disks'])!=3
            or state.get('guestAccelerators') or state.get('resourcePolicies')
            or not state['shieldedInstanceConfig']['enableSecureBoot']):
        raise ValueError('Existing stopped E2 and original resources required')
    for name,(id_,size,type_) in DISKS.items():
        current=cloud.call(['compute','disks','describe',name],CPU_ZONE)
        if (current['id']!=id_ or int(current['sizeGb'])!=size or not current['type'].endswith('/'+type_)
                or len(current.get('users',[]))!=1 or current['users'][0]!=state['selfLink']):
            raise ValueError('Original provider disk identity differs')
    quotas={a['metric']:a for a in cloud.call(['compute','regions','describe','us-central1'])['quotas']}
    if quotas['CPUS']['limit']-quotas['CPUS']['usage']<8:
        raise ValueError('Eight available E2 vCPUs are required')
    if cloud.call(['billing','projects','describe',PROJECT])['billingEnabled'] is not True:
        raise ValueError('Associated billing disabled')
    for kind in ('bootstrap','baseline'):
        item=archive_record(kind)
        metadata=cloud.call(['storage','objects','describe',item['uri']+'#'+item['generation']])
        if int(metadata['size'])!=item['binding']['bytes'] or str(metadata['generation'])!=item['generation']:
            raise ValueError('Original immutable source archive is unavailable')
    bucket=cloud.call(['storage','buckets','describe',BUCKET.split('/e039/')[0]])
    return state,cost_case(bill,catalog,bucket,archive_upper)


def repair_inputs(failed, state):
    """Admit the exact closed launch failure, all passed setup and original clock."""
    done, closed, v = map(read,[failed/'completion.json',failed/'provider.json',failed/'verification.json'])
    evidence=failed/'restored/evidence'
    prior=read(evidence/'config.json')
    stages=done['stages']
    expected=['install','runtime','tiny','bootstrap','baseline','inputs','E009-noGLM-select','collection']
    if (v['status']!='FAILURE_VERIFIED' or done['status']!='FAILED' or done['science_completed']
            or v['parent']['numeric_exit_code']!=1 or not v['watchdog']['shutdown']
            or [s['stage'] for s in stages]!=expected
            or [s['actual_exit']['exit_code'] for s in stages]!=[0]*6+[1,0]
            or 'Owned independently installed product required' not in done.get('error','')
            or any(closed[k]!=state[k] for k in ['id','lastStartTimestamp','lastStopTimestamp']) or
            binding(failed/'completion.json')['sha256']!=v['objects']['completion.json']['sha256']):
        raise ValueError('Expected closed preassignment failure with complete reuse proof required')
    numbers={n:binding(evidence/n) for n in ['gates/runtime.json','gates/before.json','config.json']}
    numbers['completion.json']=binding(failed/'completion.json')
    return dict(root=prior['root'],source=done['source'],closed_files=numbers,
                original_start_epoch=prior['vm_start_epoch'],prior_seconds=v['cost']['allocated_seconds'],
                inspection=binding(failed/'verification.json'))


def start(out, bill, catalog, wheel, archive_upper, failed=None):
    """Apply existing-machine STOP, import exact private source, arm and release."""
    work=Path(out).absolute()
    work.mkdir(parents=True,exist_ok=False)
    cloud=Cloud(work/'control')
    # Ignore only existing untracked owner files. All tracked files must be clean.
    g=lambda *args:subprocess.check_output(['git',*args],cwd=ROOT,text=True).strip()
    source=g('rev-parse','HEAD')
    if g('status','--porcelain','--untracked-files=no') or g('branch','--show-current')!=BRANCH:
        raise ValueError('Use the exact clean tracked prepared E039 main worktree')
    frozen=verify_sources()
    if binding(wheel)!=read(EXP/'runtime-lock.json')['wheel']:
        raise ValueError('Exact tested wheel is required')
    before,f=preflight(cloud,bill,catalog,archive_upper)
    recovery=repair_inputs(failed,before) if failed else None
    seconds=STOP
    base=PREDECESSOR
    if recovery:
        base=recovery['source']
        original=recovery['original_start_epoch']
        seconds=min(int(STOP-recovery['prior_seconds']),int(original+STOP-time.time()-120))
        if original+LIMIT-time.time()<36*60 or seconds<36*60:
            raise ValueError('Original clock cannot cover verified-reuse recovery and collection')
    save(work/'financial.json',f);save(work/'provider-before.json',before)
    packet=work/'source.bundle'
    subprocess.run(['git','bundle','create',packet,'refs/heads/'+BRANCH,'^'+base],cwd=ROOT,check=True)
    transport=dict(kind='private_exact_Git_bundle',base=base,path=str(packet),bundle=binding(packet))
    s=source_code(dict(source=source,repo=REPO),transport).replace('bootstrap-preserving-learning',BRANCH).replace(
        'experiments/e031/source-transports','experiments/e039/source-transports')
    phase='reassign-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+source[:7]
    dry=config(source,phase,f,time.time(),recovery,seconds)
    for name,code in [('source-sync',s),('host',host_code(dry,wheel)),('release',release_code(dry,dict(status='RUNNING')))]:
        compile(code,name,'exec')
    save(work/'prepared.json',dict(source=source,source_lock=frozen,transport=transport,phase=phase))
    started=False
    try:
        cloud.call(['compute','instances','set-scheduling',CPU,'--no-restart-on-failure',
                    '--max-run-duration='+str(seconds)+'s','--instance-termination-action=STOP'],CPU_ZONE)
        scheduled=cloud.state()
        from e038_launch import provider_stop
        provider_stop(scheduled,before,seconds)
        if scheduled['status']!='TERMINATED':
            raise ValueError('Provider STOP must be set on the examined stopped node')
        started=True
        cloud.call(['compute','instances','start',CPU],CPU_ZONE)
        live=cloud.state()
        provider_stop(live,before,seconds)
        if live['status']!='RUNNING' or live['lastStartTimestamp']==before['lastStartTimestamp']:
            raise ValueError('Fresh current allocated start required')
        epoch=datetime.fromisoformat(live['lastStartTimestamp']).timestamp()
        finance(f,time.time())
        c=config(source,phase,f,epoch,recovery,seconds)
        if recovery and not epoch+seconds<=recovery['original_start_epoch']+STOP:
            raise ValueError('Actual provider STOP would extend the original fallback')
        save(work/'identity.json',c)
        save(work/'provider-start.json',live)
        # Bounded readiness checks are read only; never replay a mutating program.
        for index in range(4):
            check=subprocess.run(SSH+['/bin/true'],capture_output=True,text=True,timeout=70)
            (work/f'ssh-ready-{index}.log').write_text(check.stdout+check.stderr)
            if not check.returncode:break
        else:raise ValueError('Pinned native SSH was unavailable')
        remote(work,'source-sync',s)
        remote(work,'host',host_code(c,wheel))
        arm=shlex.join(['sudo','-n','/usr/bin/python3','-I','-B',REPO+'/scripts/e039_arm.py','--config',c['root']+'/config.json'])
        remote(work,'arm','import subprocess\nsubprocess.run('+repr(shlex.split(arm))+',check=True)\n',seconds=240)
        checked=cloud.state()
        provider_stop(checked,before,seconds)
        if checked['lastStartTimestamp']!=live['lastStartTimestamp']:
            raise ValueError('Provider start changed before release')
        save(work/'provider-release.json',checked)
        remote(work,'release',release_code(c,dict(status=checked['status'],time=checked['lastStartTimestamp'],
                                                  seconds=seconds,readback=binding(work/'provider-release.json'))))
        save(work/'released.json',dict(status='SUPERVISED_RELEASED',phase=phase,root=c['root'],
                                       source=source,provider_STOP_seconds=seconds))
        print('E039_SUPERVISED_RELEASED',phase,flush=True)
    except BaseException as exc:
        save(work/'launch-error.json',dict(error=repr(exc)))
        if started:
            cloud.stop()
        raise


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ('out','bill','catalog','wheel'):cli.add_argument('--'+name,type=Path,required=True)
    cli.add_argument('--existing-archive-GiB-upper',type=float,required=True)
    cli.add_argument('--verified-failed',type=Path)
    a=cli.parse_args()
    start(a.out,a.bill,a.catalog,a.wheel,a.existing_archive_GiB_upper,a.verified_failed)

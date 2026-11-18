#!/usr/bin/env python3
"""Resume E037 with an owner-renewed schedule and the same verified cache.

The producer uses only the existing VM/disks. It binds old configs and completed
setup receipts, mounts the retained filesystem without formatting, prepares an
isolated new work directory on that same disk and arms a held current-boot parent.
No acquisition, conversion, protein build or accepted scientific fit is repeated.
"""
import argparse
import datetime
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).absolute().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from e024_coverage import binding
from e031_launch import save
from e033_launch import remote, SSH
from e021_portable_cloud import Cloud, CPU, CPU_ZONE
from e037_resume import ORIGINAL, ORIGINAL_SOURCE, DISK, DISK_ID
from e037_launch import source_sync, render_release

EXP = ROOT / 'experiments/E037-native-taxonomy'
FAILED = '/srv/dl_binner/experiments/e037/recover-20261114T162148Z-08e7305'


def validate_recovery(c):
    """Accept only the recorded November 18 renewal, same disk and byte locks."""
    r = c['compiler_recovery']; lock = json.loads((EXP / 'compiler-cache-lock.json').read_text())
    expected = dict(original_root=ORIGINAL, failed_root=FAILED, task_disk_name=DISK, task_disk_id=DISK_ID,
                    original_config=lock['original_config'], failed_config=lock['failed_config'],
                    original_plan=lock['original_plan'], renewal=binding(EXP / 'compiler-schedule.json'))
    fixed = {k:v for k,v in r.items() if k not in {'current_vm_start_epoch','provider_seconds'}}
    clock = json.loads((EXP / 'compiler-clock.json').read_text())
    canonical = ORIGINAL + '/task/continuations/' + Path(c['root']).name
    if (set(r) != set(expected) | {'current_vm_start_epoch','provider_seconds'}
            or fixed != expected or c.get('recovery') or c['task_filesystem'] != canonical
            or c['python'] != ORIGINAL + '/task/env/bin/python'
            or c['vm_start_epoch'] != clock['initial_vm_start_epoch']
            or not c['vm_start_epoch'] <= r['current_vm_start_epoch'] < c['review_deadline_epoch']
            or type(r['provider_seconds']) is not int or r['provider_seconds'] <= 0
            or c['provider_deadline_epoch'] != r['current_vm_start_epoch'] + r['provider_seconds']
            or c['provider_deadline_epoch'] > clock['provider_upper_epoch']):
        raise ValueError('Renewed compiler source/cache/schedule schema differs')
    return True


def reuse_config(c):
    """Adapt read-only old setup checks without claiming an old clock is current."""
    return dict(c, recovery=dict(original_root=ORIGINAL), task_filesystem=ORIGINAL + '/task')


def expected_plan(c):
    """Retain every scientific input; change only fresh outputs and runtime dates."""
    validate_recovery(c)
    old = Path(ORIGINAL) / 'science-plan.json'
    if binding(old) != c['compiler_recovery']['original_plan']: raise ValueError('Original plan changed')
    p = json.loads(old.read_text()); p.update(work=c['task_filesystem'] + '/science', python=c['python'], limits=c['limits'])
    for e in p['units'].values(): e['annotations'] = c['task_filesystem'] + '/classification/' + e['community'] + '/annotations'
    return p


def verify_retained(c):
    """Verify original configs, no released community science and retained setup."""
    validate_recovery(c); r = c['compiler_recovery']
    for root, key in [(ORIGINAL, 'original_config'), (FAILED, 'failed_config')]:
        if binding(Path(root) / 'config.json') != r[key]: raise ValueError('Historical native config differs')
    for root in [Path(ORIGINAL), Path(FAILED)]:
        if (root / 'gates/science-admission.json').exists(): raise ValueError('An older science admission exists; inspect instead of replaying')
    prerequisites=json.loads((EXP/'compiler-prerequisites.json').read_text())
    if prerequisites['original_root']!=ORIGINAL:raise ValueError('Native setup prerequisite owner differs')
    for name,expected in prerequisites['files'].items():
        if binding(Path(ORIGINAL)/name)!=expected:raise ValueError('Original setup receipt changed: '+name)
    if (Path(ORIGINAL) / 'task/science/barrier/done.json').exists():
        raise ValueError('Previously released community science found; do not replay')
    from e037_resume import reuse_stage
    records = {n: reuse_stage(reuse_config(c), n) for n in ['owned-package-install', 'actual-native-tiny']}
    save(Path(c['root']) / 'gates/verified-passed-setup.json', dict(status='PASS_VERIFIED_REUSE', stages=records,
         acquisition_conversion_createdb_replayed=False, original_failed_namespace_preserved=True))
    return records


def config_value(i, f, old):
    """Produce the complete held config before the cost-bearing start."""
    l = json.loads((EXP / 'compiler-limits.json').read_text())
    clock = json.loads((EXP / 'compiler-clock.json').read_text()); t = clock['initial_vm_start_epoch']
    lock = json.loads((EXP / 'compiler-cache-lock.json').read_text())
    r = dict(original_root=ORIGINAL, failed_root=FAILED, task_disk_name=DISK, task_disk_id=DISK_ID,
             original_config=lock['original_config'], failed_config=lock['failed_config'],
             original_plan=lock['original_plan'], renewal=binding(EXP / 'compiler-schedule.json'),
             current_vm_start_epoch=i['vm_start_epoch'], provider_seconds=i['provider_seconds'])
    value=dict(old, root=i['root'], source_commit=i['source'], operations_source=i['source'],
        vm_start_epoch=t, review_deadline_epoch=t+l['seconds'], provider_deadline_epoch=i['vm_start_epoch']+i['provider_seconds'],
        setup_deadline_epoch=i['vm_start_epoch']+3600, service_name=i['service_name'], archive_prefix=i['archive_prefix'],
        plan=i['root']+'/science-plan.json', financial=f, limits=l,
        task_filesystem=ORIGINAL+'/task/continuations/'+i['phase'],
        compiler_recovery=r)
    if (EXP/'pilot-repair-lock.json').exists():
        value['pilot_recovery']=dict(repair_lock=binding(EXP/'pilot-repair-lock.json'),
            reuse_lock=binding(EXP/'pilot-reuse-lock.json'))
    return value


def host(i, c):
    """Mount the same disk and use one canonical mount for all links; never format."""
    code = '''import json,os,pathlib,shutil,subprocess,sys,time
ident=@@IDENT@@;c=@@CONFIG@@;repo=pathlib.Path(c['repo']);root=pathlib.Path(c['root']);old=pathlib.Path(@@ORIGINAL@@);mount=old/'task'
if not os.path.ismount('/srv/dl_binner')or os.cpu_count()!=8:raise ValueError('Original source mount/eight CPUs required')
root.mkdir(parents=True,exist_ok=False)
for name in ['logs','gates','payload','tmp']:(root/name).mkdir()
dev=pathlib.Path('/dev/disk/by-id/google-'+c['compiler_recovery']['task_disk_name'])
rows=json.loads(subprocess.check_output(['lsblk','-J','-b','-o','NAME,SIZE,TYPE,FSTYPE,LABEL',str(dev)],text=True))['blockdevices']
if len(rows)!=1 or rows[0]['size']!=512*1024**3 or rows[0]['fstype']!='ext4'or rows[0]['label']!='e037-task':raise ValueError('Exact retained ext4 disk required; never format')
if not os.path.ismount(mount):subprocess.run(['sudo','-n','mount','-o','nodev,nosuid',str(dev),str(mount)],check=True)
actual=pathlib.Path(subprocess.check_output(['findmnt','-n','-o','SOURCE','--target',str(mount)],text=True).strip())
if actual.resolve()!=dev.resolve():raise ValueError('Retained device identity differs')
task=pathlib.Path(c['task_filesystem']);task.mkdir(parents=True,exist_ok=False)
if os.stat(task).st_dev!=os.stat(mount).st_dev:raise ValueError('Fresh work is not on retained task disk')
sys.path.insert(0,str(repo/'scripts'))
from e021_control_json import publish
from e037_source import freeze
from e037_continue import expected_plan,verify_retained
from e037_phase import validate_config
from e024_coverage import binding
freeze();c['initial_filesystem_device']=os.stat(task).st_dev;validate_config(c)
source=mount/'database/target.dbtype';probe=task/'layout-link-probe'
expected=json.loads((mount/'database/createdb-member-admission.json').read_text())['target']['target.dbtype']
if binding(source)!=expected:raise ValueError('Passed native link probe input differs')
os.link(source,probe)
if binding(probe)!=expected or probe.stat().st_ino!=source.stat().st_ino:raise ValueError('Actual canonical native hard-link contract failed')
publish(dict(status='PASS_ACTUAL_CANONICAL_MOUNT_LINK',source=str(source),destination=str(probe),binding=expected,same_inode=True,same_device=True),root/'gates/native-link-layout.json');probe.unlink()
for path in (old/'payload').iterdir():
 if path.is_file()and path.name!='financial-gate.json':os.link(path,root/'payload'/path.name)
publish(c['financial'],root/'payload/financial-gate.json');publish(expected_plan(c),root/'science-plan.json')
usage=shutil.disk_usage(task);base=shutil.disk_usage('/srv/dl_binner')
if min(usage.free,base.free)<25*1024**3:raise ValueError('Separate source/task reserves unavailable')
publish(dict(user=c['user'],boot_id=pathlib.Path('/proc/sys/kernel/random/boot_id').read_text().strip(),filesystem=usage._asdict(),source_filesystem=base._asdict(),device=c['initial_filesystem_device'],retained_device=str(dev),fresh_subdirectory=str(task),mounted_without_format=True,epoch=time.time()),root/'host.json')
publish(c,root/'config.json')
p=subprocess.run(['sudo','-n','/usr/bin/python3','-I','-B',str(repo/'scripts/e037_arm.py'),'--config',str(root/'config.json')],capture_output=True,text=True,timeout=240)
(root/'logs/arming.log').write_text(p.stdout+p.stderr);print(p.stdout+p.stderr,flush=True);p.check_returncode()
print('E037_COMPILER_HELD',str(root),flush=True)
'''.replace('@@IDENT@@', repr(i)).replace('@@CONFIG@@', repr(c)).replace('@@ORIGINAL@@', repr(ORIGINAL))
    compile(code, 'Exact renewed E037 host/consumer', 'exec'); return code


def release(i, provider):
    """Read back this boot's remaining STOP without resetting the common clock."""
    code = render_release(i, provider)
    for old, new in [("!=c['vm_start_epoch']", "!=c['compiler_recovery']['current_vm_start_epoch']"),
                     ("!=c['limits']['provider_STOP_seconds']", "!=c['compiler_recovery']['provider_seconds']")]:
        if code.count(old) != 1: raise ValueError('Accepted release predecessor differs')
        code = code.replace(old, new)
    compile(code, 'Same-clock fresh-boot E037 release', 'exec'); return code


def start(output, use_running=False):
    """Start only the existing retained resources after complete fresh admission."""
    out = Path(output).absolute(); f = json.loads((out/'financial-gate.json').read_text())
    lock = json.loads((EXP/'compiler-cache-lock.json').read_text()); old = json.loads((out/'original-config.json').read_text())
    if binding(out/'original-config.json') != lock['original_config']: raise ValueError('Original actual config required')
    source = subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    if subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=ROOT,text=True).strip()or f['source_transport']['source']!=source or (out/'identity.json').exists():
        raise ValueError('Fresh attempt and exact clean private source required')
    phase = ('pilot-' if (EXP/'pilot-repair-lock.json').exists()else 'compiler-')+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+source[:7]
    clock=json.loads((EXP/'compiler-clock.json').read_text());seconds=int(clock['provider_upper_epoch']-time.time()-120)
    if seconds < 3600:raise TimeoutError('Recorded common continuation clock exhausted')
    i = dict(source=source,repo=old['repo'],phase=phase,root='/srv/dl_binner/experiments/e037/'+phase,user=old['user'],
             service_name='e037-'+phase,setup_timer='e037-compiler-setup-'+str(int(time.time())),
             archive_prefix='gs://dl-binner-archive-167650584170/e037/'+phase+'/',vm_start_epoch=time.time(),provider_seconds=seconds)
    c = config_value(i,f,old)
    from e037_phase import validate_config
    from e037_source import freeze
    freeze(); validate_config(c); host(i,c); render_release(i,{})
    cloud=Cloud(out/'launch-control');before=cloud.state();cloud.put('provider-before.json',before)
    disks=cloud.call(['compute','disks','list']);cloud.put('disks-before.json',disks)
    ids={d['name']:d['id']for d in disks}
    expected_status='RUNNING' if use_running else 'TERMINATED'
    if (before['status']!=expected_status or not before['machineType'].endswith('/e2-highmem-8')
            or ids!={'dl-binner-cpu':'6401360260466153002','dl-binner-work':'1715971271799544069',DISK:DISK_ID}
            or any(d.get('users') != [before['selfLink']] for d in disks if d['name']==DISK)
            or sorted(int(d['diskSizeGb'])for d in before['disks'])!=[30,300,512]):
        raise ValueError('Recorded retained highmem VM/protected disks/attached exact cache required')
    dispatched=False
    try:
        cloud.call(['compute','disks','add-labels',DISK,'--labels=experiment=e037,active-review=20261126,automatic-tail=20261203'],CPU_ZONE)
        # maxRunDuration is measured from this boot, even when configured later.
        if use_running:
            i['vm_start_epoch']=datetime.datetime.fromisoformat(before['lastStartTimestamp']).timestamp()
            seconds=int(clock['provider_upper_epoch']-i['vm_start_epoch']-2)
            i['provider_seconds']=seconds;c=config_value(i,f,old);validate_config(c)
        cloud.call(['compute','instances','set-scheduling',CPU,'--no-restart-on-failure','--max-run-duration='+str(seconds)+'s','--instance-termination-action=STOP'],CPU_ZONE)
        checked=cloud.state();cloud.put('provider-STOP-before-start.json',checked)
        if (checked['scheduling']['instanceTerminationAction']!='STOP'
                or int(checked['scheduling']['maxRunDuration']['seconds'])!=seconds
                or not checked['machineType'].endswith('/e2-highmem-8')
                or sorted(int(d['diskSizeGb'])for d in checked['disks'])!=[30,300,512]
                or any(checked[k]!=before[k]for k in ['serviceAccounts','shieldedInstanceConfig','networkInterfaces'])
                or checked.get('guestAccelerators')):
            raise ValueError('Existing-resource STOP/protected configuration readback differs')
        if not use_running:cloud.call(['compute','instances','start',CPU],CPU_ZONE)
        live=cloud.state();cloud.put('provider-start.json',live)
        i['vm_start_epoch']=datetime.datetime.fromisoformat(live['lastStartTimestamp']).timestamp();c=config_value(i,f,old)
        validate_config(c);save(out/'identity.json',i);save(out/'prospective-config.json',c)
        for n in range(10):
            r=subprocess.run(SSH+['true'],capture_output=True,text=True,timeout=60);(out/('ssh-'+str(n)+'.log')).write_text(r.stdout+r.stderr)
            if r.returncode==0:break
            time.sleep(2)
        else:raise RuntimeError('Pinned SSH unavailable')
        remote(out,'setup-shutdown',"import subprocess\nsubprocess.run(['sudo','-n','systemd-run','--unit',"+repr(i['setup_timer'])+",'--on-active=45m','/usr/sbin/shutdown','-h','now'],check=True)\n",60)
        remote(out,'exact-compiler-source',source_sync(i,f['source_transport']),180)
        remote(out,'held-compiler-host',host(i,c),360)
        provider=cloud.state();cloud.put('provider-before-release.json',provider)
        save(out/'release-dispatched.json',dict(epoch=time.time()));dispatched=True
        remote(out,'release',release(i,provider),90);save(out/'released.json',dict(epoch=time.time()))
    except BaseException as error:
        save(out/('failure-'+str(time.time_ns())+'.json'),dict(error=repr(error),epoch=time.time()))
        if not dispatched:cloud.stop()
        else:cloud.put('transport-unknown-provider.json',cloud.state())
        raise
    return i


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,required=True)
    p.add_argument('--use-running',action='store_true');a=p.parse_args()
    print(json.dumps(start(a.root,a.use_running)),flush=True)

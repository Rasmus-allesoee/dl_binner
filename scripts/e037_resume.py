#!/usr/bin/env python3
"""Recover E037's controlled pre-science layout repair within its original clock.

Only the existing VM, the identified 512 GiB disk and verified retained runtime /
native gates / input restores / source prefix are used. No format, provision,
reinstall, recopy fallback or accepted scientific replay is exposed.
"""
import argparse
import datetime
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).absolute().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from e024_coverage import binding, write
from e021_portable_cloud import Cloud, CPU, CPU_ZONE
from e033_launch import remote, SSH
from e031_launch import save
from e037_launch import source_sync

ORIGINAL = '/srv/dl_binner/experiments/e037/taxonomy-20261114T152801Z-915a738'
ORIGINAL_SOURCE = '915a738e80f61c9e733200f7bac89624d93e52b4'
DISK = 'e037-task-1794670128'
DISK_ID = '8879575107724755095'


def recovery_shape(c):
    """Refuse clock reset, replacement disk/source or unknown reuse semantics."""
    r = c['recovery']
    fields = {'original_root', 'original_source', 'original_config', 'original_vm_start_epoch',
              'original_deadline_epoch', 'original_provider_deadline_epoch', 'task_disk_name',
              'task_disk_id', 'current_vm_start_epoch', 'provider_seconds'}
    if (set(r) != fields or r['original_root'] != ORIGINAL or r['original_source'] != ORIGINAL_SOURCE
            or r['task_disk_name'] != DISK or r['task_disk_id'] != DISK_ID
            or c['vm_start_epoch'] != r['original_vm_start_epoch']
            or c['review_deadline_epoch'] != r['original_deadline_epoch']
            or c['provider_deadline_epoch'] > r['original_provider_deadline_epoch']
            or c['provider_deadline_epoch'] != r['current_vm_start_epoch'] + r['provider_seconds']
            or c['task_filesystem'] != ORIGINAL + '/task' or c['root'] == ORIGINAL
            or r['current_vm_start_epoch'] < c['vm_start_epoch']):
        raise ValueError('Original E037 recovery clock/disk/source differs')
    return True


def reuse_stage(c, label):
    """Verify a completed original setup target; never claim a new execution exit."""
    old = Path(c['recovery']['original_root']); receipt = old / 'logs' / (label + '.exit.json')
    resources = json.loads(receipt.read_text())
    if resources['exit_code'] != 0 or resources.get('stop_reason') is not None:
        raise ValueError('Original setup stage did not pass: ' + label)
    if label == 'owned-package-install':
        if json.loads((old / 'gates/install.json').read_text())['status'] != 'PASS': raise ValueError('Accepted own-prefix installation incomplete')
        lock = json.loads((ROOT / 'experiments/E037-native-taxonomy/candidate-lock.json').read_text())
        prefix = Path(c['python']).parent.parent
        site = prefix / 'lib/python3.10/site-packages/dl_binner'
        if binding(c['wheel']) != lock['wheel'] or any(binding(site / n) != b for n, b in lock['package_files'].items()):
            raise ValueError('Retained own package differs; no reinstall fallback')
    elif label == 'actual-native-tiny':
        tiny = Path(c['task_filesystem']) / 'tiny'; completed = json.loads((tiny / 'completed.json').read_text())
        if (completed['status'] != 'PASS_ACTUAL_TINY_CONSUMERS' or completed['scientific_dispatches'] != 31
                or completed['actual_three_mode_fits'] != 3 or completed['epochs'] != 20
                or not completed['exact_reload'] or not completed['no_op_resume']):
            raise ValueError('Original actual native tiny is not complete')
        from e024_control import verify_seal
        p = json.loads((tiny / 'candidate/plan.json').read_text())
        units = ['E009-noGLM', 'E009-GLM', 'oral-noGLM']
        stages = ['view-cache', 'student', 'student-embed', 'student-graph', 'retrieve', 'forest', 'construct', 'e023', 'select', 'audit']
        order = [(None, 'barrier')] + [(u, s) for u in units for s in stages]
        rows = sorted((tiny / 'candidate/work/dispatch').glob('*.json'))
        if len(rows) != 31: raise ValueError('Original tiny dispatch count differs')
        for j, f in enumerate(rows):
            u, s = order[j]; target = tiny / 'candidate/work' / ('barrier' if u is None else u + '/' + s)
            verify_seal(target)
            if json.loads(f.read_text()) != dict(status='PASS', ordinal=j, unit=u, stage=s, science_seal=binding(target / 'done.json'), child_exit=0):
                raise ValueError('Original tiny seal/dispatch union differs')
        for f in (tiny / 'candidate/work').rglob('done.json'): verify_seal(f.parent)
    else: raise ValueError('Unknown reusable setup stage')
    return dict(status='REUSED_ACCEPTED_NOT_EXECUTED', stage=label, original_receipt=binding(receipt),
                original_resources=resources, original_source=ORIGINAL_SOURCE,
                new_source=c['source_commit'], accepted_science_replayed=False)


def reused_classifier(c):
    """Verify the original exact binary/metadata without extracting or downloading."""
    old = Path(c['recovery']['original_root']); task = Path(c['task_filesystem'])
    prior = json.loads((old / 'gates/classifier-payload.json').read_text())
    binary = task / 'classifier/mmseqs/bin/mmseqs'
    taxonomy = [task / 'bac120_taxonomy_r220.tsv', task / 'ar53_taxonomy_r220.tsv']
    if binding(binary) != prior['binary'] or any(binding(p) != prior['taxonomy'][str(p)] for p in taxonomy):
        raise ValueError('Retained classifier/metadata differs; no recopy fallback')
    write(Path(c['root']) / 'gates/classifier-payload.json', dict(prior, reused_from=str(old), new_download=False))
    return binary, taxonomy


def verify_recovery(c):
    """Verify the actual stopped parent config and untouched original resources."""
    recovery_shape(c); old = Path(c['recovery']['original_root']); config = old / 'config.json'
    if binding(config) != c['recovery']['original_config']: raise ValueError('Original actual native config differs')
    original = json.loads(config.read_text())
    for key in ['vm_start_epoch', 'review_deadline_epoch', 'task_filesystem', 'initial_filesystem_used_bytes',
                'python', 'base', 'reference', 'wheel', 'pysam_wheel', 'limits']:
        if c[key] != original[key]: raise ValueError('Recovery changes an original consumer or clock: ' + key)
    q = json.loads((old / 'controlled-repair-request.json').read_text())
    completion = json.loads((old / 'completion.json').read_text())
    if (q['community_science_started'] is not False or completion['science_completed'] is not False
            or completion['status'] != 'FAILED' or not completion['collection_readback_verified']):
        raise ValueError('Controlled pre-science failure/delivery not verified')
    reuse_stage(c, 'owned-package-install'); reuse_stage(c, 'actual-native-tiny')
    return True


def layout(c):
    """Preserve failed collection and bind the stopped prefix before new release."""
    old = Path(c['recovery']['original_root']); task = Path(c['task_filesystem']); root = Path(c['root'])
    verify_recovery(c)
    if (task / 'science/barrier/done.json').exists() or (old / 'gates/science-admission.json').exists():
        raise ValueError('Scientific outputs may exist; do not move them')
    previous = task / 'failed-controlled-v1'; previous.mkdir(exist_ok=False)
    moved = []
    for name in ['science', 'science-return', 'return']:
        path = task / name
        if path.exists(): path.rename(previous / name); moved.append(name)
    write(root / 'gates/failed-layout-preserved.json', dict(status='PASS', previous=str(previous), moved=moved,
          source_completed_science=False, original_runtime_and_received_inputs_untouched=True))
    prefix = task / 'sources/proteins.tar.gz'
    if prefix.exists() and not prefix.with_name(prefix.name + '.receipt.json').exists():
        ref = json.loads((ROOT / 'experiments/E035-confidence-taxonomy/reference-lock.json').read_text())['proteins']
        write(root / 'gates/verified-source-prefix.json', dict(kind='E037 verified stopped-source prefix',
              binding=binding(prefix), url=ref['url'], expected_whole_bytes=ref['bytes'], publisher_MD5=ref['publisher_MD5'],
              original_prefix_preserved=True, original_parent_exited=True, epoch=time.time()))


def host(i, c):
    """Render exact mount-only/reuse/held-parent production configuration."""
    code = '''import json,os,pathlib,shutil,subprocess,sys,time
ident=@@IDENT@@;cfg=@@CONFIG@@;repo=pathlib.Path(ident['repo']);root=pathlib.Path(cfg['root']);task=pathlib.Path(cfg['task_filesystem'])
if not os.path.ismount('/srv/dl_binner')or os.cpu_count()!=8:raise ValueError('Original source mount/CPU required')
root.mkdir(parents=True,exist_ok=False)
for name in ['logs','gates','payload','tmp']:(root/name).mkdir()
dev=pathlib.Path('/dev/disk/by-id/google-'+cfg['recovery']['task_disk_name'])
rows=json.loads(subprocess.check_output(['lsblk','-J','-b','-o','NAME,SIZE,TYPE,FSTYPE,LABEL',str(dev)],text=True))['blockdevices']
if len(rows)!=1 or rows[0]['size']!=512*1024**3 or rows[0]['fstype']!='ext4'or rows[0]['label']!='e037-task':raise ValueError('Exact retained task filesystem required; never format')
if not os.path.ismount(task):subprocess.run(['sudo','-n','mount','-o','nodev,nosuid',str(dev),str(task)],check=True)
actual=pathlib.Path(subprocess.check_output(['findmnt','-n','-o','SOURCE','--target',str(task)],text=True).strip())
if actual.resolve()!=dev.resolve():raise ValueError('Mounted retained device differs')
sys.path.insert(0,str(repo/'scripts'))
from e021_control_json import publish
from e024_coverage import binding
from e037_source import freeze
from e037_resume import layout
from e037_phase import validate_config
freeze();old=pathlib.Path(cfg['recovery']['original_root'])
with (root/'science-plan.json').open('xb')as target:target.write((old/'science-plan.json').read_bytes())
for source in (old/'payload').iterdir():
 if source.is_file()and source.name!='financial-gate.json':os.link(source,root/'payload'/source.name)
publish(cfg['financial'],root/'payload/financial-gate.json')
cfg['initial_filesystem_device']=os.stat(task).st_dev;validate_config(cfg);layout(cfg)
usage=shutil.disk_usage(task);base=shutil.disk_usage('/srv/dl_binner')
if min(usage.free,base.free)<25*1024**3:raise ValueError('Separate original source/task reserves required')
publish(dict(user=ident['user'],boot_id=pathlib.Path('/proc/sys/kernel/random/boot_id').read_text().strip(),filesystem=usage._asdict(),source_filesystem=base._asdict(),device=cfg['initial_filesystem_device'],original_task_baseline_retained=cfg['initial_filesystem_used_bytes'],mounted_without_format=True,epoch=time.time()),root/'host.json')
publish(cfg,root/'config.json')
p=subprocess.run(['sudo','-n','/usr/bin/python3','-I','-B',str(repo/'scripts/e037_arm.py'),'--config',str(root/'config.json')],capture_output=True,text=True,timeout=180)
(root/'logs/arming.log').write_text(p.stdout+p.stderr);print(p.stdout+p.stderr,flush=True);p.check_returncode()
print('E037_REUSE_HELD',str(root),flush=True)
'''.replace('@@IDENT@@', repr(i)).replace('@@CONFIG@@', repr(c))
    compile(code, 'Exact E037 verified-reuse host', 'exec'); return code


def release(i, c, provider):
    """Read back the fresh boot/process watcher and original remaining STOP."""
    code = '''import json,pathlib,subprocess,sys,time,datetime
cfg=@@CONFIG@@;provider=@@PROVIDER@@;root=pathlib.Path(cfg['root']);sys.path.insert(0,str(pathlib.Path(cfg['repo'])/'scripts'))
from e009_exit_watchdog import identity
from e021_control_json import publish
from e024_coverage import binding
s=json.loads((root/'started.json').read_text());w=json.loads((pathlib.Path('/var/lib')/(cfg['service_name']+'-exit')/'status.json').read_text());r=cfg['recovery']
if w['decision']!='workflow alive'or w['expected_process']!=identity(s['pid'])or w['observed_process']!=w['expected_process']or w['boot_id']!=pathlib.Path('/proc/sys/kernel/random/boot_id').read_text().strip():raise ValueError('Fresh held recovery process/boot differs')
if subprocess.check_output(['systemctl','is-active',cfg['service_name']+'-exit.timer'],text=True).strip()!='active':raise ValueError('Recovery watcher inactive')
if provider['status']!='RUNNING'or provider['scheduling']['instanceTerminationAction']!='STOP'or datetime.datetime.fromisoformat(provider['lastStartTimestamp']).timestamp()!=r['current_vm_start_epoch']or int(provider['scheduling']['maxRunDuration']['seconds'])!=r['provider_seconds']:raise ValueError('Original remaining provider STOP differs')
publish(provider,root/'logs/provider-before-release.json');subprocess.run(['sudo','-n','systemctl','stop',@@SETUP@@+'.timer'],check=True)
publish(dict(config=binding(root/'config.json'),plan=binding(cfg['plan']),watchdog_verified=True,provider_STOP_verified=True,epoch=time.time()),root/'release.json');print('E037_REUSE_RELEASED',str(root),flush=True)
'''.replace('@@CONFIG@@', repr(c)).replace('@@PROVIDER@@', repr(provider)).replace('@@SETUP@@', repr(i['setup_timer']))
    compile(code, 'Exact E037 remaining-clock atomic release', 'exec'); return code


def start(output):
    """One existing-VM restart under the original scope, with captured control plane."""
    from e037_phase import validate_config
    out = Path(output).absolute(); f = json.loads((out / 'financial-gate.json').read_text())
    old = json.loads((out / 'original-config.json').read_text()); source = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    if subprocess.check_output(['git', 'status', '--porcelain', '--untracked-files=no'], cwd=ROOT, text=True).strip() or f['source_transport']['source'] != source:
        raise ValueError('Exact clean repaired source required')
    phase = 'recover-' + datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + source[:7]
    i = dict(source=source, repo=old['repo'], phase=phase, root='/srv/dl_binner/experiments/e037/' + phase,
             user=old['user'], service_name='e037-' + phase, setup_timer='e037-recovery-setup-' + str(int(time.time())))
    seconds = int(old['provider_deadline_epoch'] - time.time() - 120)
    if seconds < 3600: raise TimeoutError('Original recovery remainder is insufficient')
    c = dict(old, root=i['root'], source_commit=source, operations_source=source, service_name=i['service_name'],
             archive_prefix='gs://dl-binner-archive-167650584170/e037/' + phase + '/', financial=f,
             plan=i['root'] + '/science-plan.json', setup_deadline_epoch=min(time.time() + 3600, old['review_deadline_epoch']))
    c['recovery'] = dict(original_root=ORIGINAL, original_source=ORIGINAL_SOURCE, original_config=f['original_config_binding'],
             original_vm_start_epoch=old['vm_start_epoch'], original_deadline_epoch=old['review_deadline_epoch'],
             original_provider_deadline_epoch=old['provider_deadline_epoch'], task_disk_name=DISK, task_disk_id=DISK_ID,
             current_vm_start_epoch=time.time(), provider_seconds=seconds)
    c['provider_deadline_epoch'] = c['recovery']['current_vm_start_epoch'] + seconds
    validate_config(c); host(i, c); release(i, c, {})
    cloud = Cloud(out / 'control'); before = cloud.state(); cloud.put('provider-before.json', before)
    if before['status'] != 'TERMINATED' or not before['machineType'].endswith('/e2-highmem-8') or sorted(int(d['diskSizeGb']) for d in before['disks']) != [30, 300, 512]:
        raise ValueError('Stopped existing highmem VM and exact original/task disks required')
    d = cloud.call(['compute', 'disks', 'describe', DISK], CPU_ZONE); cloud.put('retained-task-disk.json', d)
    if d['id'] != DISK_ID or int(d['sizeGb']) != 512: raise ValueError('Retained task disk differs')
    dispatched = False
    try:
        cloud.call(['compute', 'instances', 'set-scheduling', CPU, '--no-restart-on-failure', '--max-run-duration=' + str(seconds) + 's', '--instance-termination-action=STOP'], CPU_ZONE)
        cloud.call(['compute', 'instances', 'start', CPU], CPU_ZONE)
        live = cloud.state(); cloud.put('provider-start.json', live)
        epoch = datetime.datetime.fromisoformat(live['lastStartTimestamp']).timestamp()
        c['recovery']['current_vm_start_epoch'] = epoch; c['provider_deadline_epoch'] = epoch + seconds
        validate_config(c); save(out / 'identity.json', i); save(out / 'prospective-config.json', c)
        for n in range(10):
            q = subprocess.run(SSH + ['true'], capture_output=True, text=True, timeout=45); (out / ('ssh-' + str(n) + '.log')).write_text(q.stdout + q.stderr)
            if not q.returncode: break
            time.sleep(2)
        else: raise RuntimeError('Pinned SSH unavailable')
        remote(out, 'setup-shutdown', "import subprocess\nsubprocess.run(['sudo','-n','systemd-run','--unit'," + repr(i['setup_timer']) + ",'--on-active=30m','/usr/sbin/shutdown','-h','now'],check=True)\n", 60)
        remote(out, 'exact-repaired-source', source_sync(i, f['source_transport']), 120)
        remote(out, 'verified-reuse-held-host', host(i, c), 360)
        provider = cloud.state(); cloud.put('provider-before-release.json', provider)
        save(out / 'release-dispatched.json', dict(epoch=time.time())); dispatched = True
        remote(out, 'release', release(i, c, provider), 90); save(out / 'released.json', dict(epoch=time.time()))
    except BaseException as error:
        save(out / ('failure-' + str(time.time_ns()) + '.json'), dict(error=repr(error), epoch=time.time()))
        if not dispatched: cloud.stop()
        raise
    return i


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--root', type=Path, required=True); a = p.parse_args()
    print(json.dumps(start(a.root)), flush=True)

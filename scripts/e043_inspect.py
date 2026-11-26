#!/usr/bin/env python3
"""Verify the provider stop, every private output generation and the frozen native seals."""

import argparse
from datetime import datetime
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))

from e021_portable_cloud import Cloud, CPU, CPU_ZONE
from e024_coverage import binding, write
from e038_launch import provider_stop
from e039_cached import read
from e039_inspect import metadata, small, stream
from e041_launch import OUTBOUND, STORE_RATE
from e043_native import EXP, EXPORT, GIB, GUIDANCE_COMMIT, LOGICAL, UNITS, selected_modes
import e032_restore


def restore(cloud, token, c, name, contract, output):
    """Stream one exact immutable archive through the accepted every-member verifier."""
    output.mkdir()
    prefix = c['archive_prefix']+name+'/'
    archive = 'e033-evidence.tar.gz'
    files = contract['files']
    required = ('collection.json','inventory.json',archive+'.sha256',archive)
    if set(files) != set(required):
        raise ValueError('Unexpected return set')
    for key in required:
        if files[key]['uri'] != prefix+key or not files[key]['readback_verified']:
            raise ValueError('Remote delivery identity differs: '+key)
    observations = {}
    for key in required[:-1]:
        seen = small(cloud,token,prefix,key,output)
        expected = files[key]
        if str(expected['generation']) != seen['generation'] or binding(output/key) != expected['binding']:
            raise ValueError('Returned archive sidecar differs: '+key)
        observations[key] = seen
    expected = files[archive]['binding']
    if ((output/(archive+'.sha256')).read_text().split()!=[expected['sha256'],archive]
            or read(output/'collection.json')!=contract['proof']
            or contract['proof']['archive']!=expected):
        raise ValueError('Archive digest and closure differ from the native receipt')
    meta = metadata(cloud,prefix+archive,files[archive]['generation'])
    # The largest archive may contain repeated integrity outputs. Preserve
    # every physical byte and alias in GCS and admit their whole SHA locally.
    work = output/'restored'
    inv = read(output/'inventory.json')
    physical = sum(v['bytes'] for v in inv['members'].values())
    if shutil.disk_usage(output).free < physical+GIB:
        raise ValueError(f'Not enough disk for the verified physical members of {name}')
    e032_restore.needed = lambda k:k.startswith(('evidence/','work/'))
    e032_restore.COMPRESSED,e032_restore.LOGICAL = EXPORT,LOGICAL
    with stream(token,prefix+archive,meta) as src:
        proof = e032_restore.stream_restore(src,meta,expected,work,binding(output/'inventory.json'),reserve=GIB)
    restored = set(inv['members']) | set(inv['aliases']) | {'inventory.json'}
    if not proof['every_member_verified'] or set(proof['restored_members']) != restored:
        raise ValueError('Missing restored evidence or alias')
    observations[archive] = dict(generation=str(meta['generation']),crc32c=meta['crc32c_hash'],**expected)
    return dict(proof=proof,objects=observations)


def receive(launch, output):
    """Admit scientific outputs only after exact provider, watchdog, process and byte closure."""
    output.mkdir()
    c, before, running = (read(launch/f'{k}.json') for k in ('identity','provider-before','provider-start'))
    cloud = Cloud(output/'control')
    stopped = cloud.state()
    write(output/'provider-stopped-private.json',stopped)
    stopped_epoch = datetime.fromisoformat(stopped['lastStopTimestamp']).timestamp()
    provider_stop(stopped,before,int(c['provider_deadline_epoch']-c['vm_start_epoch']))
    if (stopped['status']!='TERMINATED' or stopped['lastStartTimestamp']!=running['lastStartTimestamp']
            or not c['vm_start_epoch'] < stopped_epoch < c['financial']['active_storage_epoch']
            or stopped_epoch > c['provider_deadline_epoch']+120):
        raise ValueError('Exact observed E043 provider stop unavailable')
    token = subprocess.check_output([cloud.sdk,'auth','print-access-token'],env=cloud.env,text=True).strip()
    prefix = c['archive_prefix']
    tails = ('completion.json','parent-exit.json','parent-exit-delivery.json','watchdog-exit.json')
    terminal = {name:small(cloud,token,prefix,name,output) for name in tails}
    child, parent, delivery, watch = (read(output/name) for name in tails)
    if (child['source'] != c['source_commit'] or child['phase'] != c['phase'] or child['archive_prefix'] != prefix
            or parent['source']!=c['source_commit'] or parent['root']!=c['root'] or child['config']!=parent['config']
            or watch['expected_process']!=parent['started']['identity']
            or watch['boot_id']!=parent['boot_id'] or watch['workflow_root']!=c['root']
            or not watch['shutdown'] or watch['decision']!='workflow exited'
            or str(delivery['generation'])!=terminal['parent-exit.json']['generation']
            or delivery['binding']!=binding(output/'parent-exit.json')):
        raise ValueError('Independent provider, parent or watcher identities differ')
    archives = {'evidence':restore(cloud,token,c,'evidence',child['delivery'],output/'evidence')}
    evidence = output/'evidence/restored/evidence'
    expected_shas = read(EXP/'source-lock.json')['inputs_and_source']
    original = read(evidence/'cache-before.json') if (evidence/'cache-before.json').exists() else {}
    if original:
        if original['frozen_science'] != expected_shas or original['checkpoint']!=c['checkpoint']:
            raise ValueError('Native frozen checkpoint or source receipt differs')
        for name,want in expected_shas.items():
            # Frozen guidance is bound at the freeze commit; science at the executed source.
            commit = GUIDANCE_COMMIT if name=='AGENTS.md' else c['source_commit']
            data = subprocess.check_output(['git','show',commit+':'+name],cwd=ROOT)
            if dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest()) != want:
                raise ValueError('Expected native checkout differs: '+name)
    verified = {}
    for name, item in child['modes'].items():
        if 'delivery' not in item:
            continue
        archives[name] = restore(cloud,token,c,name,item['delivery'],output/name)
        work = output/name/'restored/work'
        mode = read(work/'completed.json')
        if (item['compare']['exit_code']!=0 or item['compare']['stop_reason'] is not None
                or item['readback']['exit_code']!=0 or item['readback']['stop_reason'] is not None
                or item['seal']!=binding(work/'completed.json') or mode['mode']!=name
                or mode['inputs']!=dict(original['inputs'][name],model=c['checkpoint'])
                or mode['axes']!=read(EXP/'input-lock.json')['modes'][name]['axis']):
            raise ValueError('Native verified science seal, dependency or expected axis differs')
        actual = {str(p.relative_to(work)):binding(p) for p in work.rglob('*')
                  if p.is_file() and p.name not in ('completed.json','restore-admission.json')}
        if actual != mode['files']:
            raise ValueError('Nested native output inventory differs')
        verified[name] = dict(seal=item['seal'],axes=mode['axes'],stage_seconds=mode['stage_seconds'])
    modes = selected_modes(c)
    expected_stages = ('cache-before','runtime','fixture','fixture-readback','scale-6000','scale-12000',
                       *(f'{m}-{s}' for m in modes for s in ('compare','readback')),'cache-after')
    passed = (child['status']=='SUCCESS' and parent['numeric_exit_code']==0 and parent['systemd_reports_success']
              and set(verified)==set(modes) and not child['truth_accessed'])
    if passed:
        for stage in expected_stages:
            exit_ = read(evidence/'logs'/f'{stage}.exit.json')
            if exit_['exit_code']!=0 or exit_['stop_reason'] is not None:
                raise ValueError('Missing actual clean stage exit: '+stage)
        if binding(evidence/'cache-before.json')!=binding(evidence/'cache-after.json'):
            raise ValueError('Original native input cache changed')
    total_bytes = sum(v['bytes'] for v in terminal.values())+sum(
        v['bytes'] for a in archives.values() for v in a['objects'].values())
    duration = stopped_epoch-c['vm_start_epoch']
    fin = c['financial']
    cost = dict(allocated_seconds=duration,vm_IP_USD=duration/3600*fin['hourly_USD'],returned_bytes=total_bytes,
                one_verified_return_USD=total_bytes/GIB*OUTBOUND,
                archive_tail_upper_USD=total_bytes/GIB*STORE_RATE*(fin['automatic_tail_epoch']-c['vm_start_epoch'])/3600,
                existing_disks_USD=fin['existing_disk_USD'],existing_archive_USD=fin['existing_archive_USD'],
                operations_upper_USD=fin['operations_USD'],is_invoice=False)
    cost['gross_with_protected_storage_and_ops_USD'] = sum(v for k,v in cost.items() if k.endswith('_USD'))
    if (total_bytes/GIB > fin['upper_delivery_GiB']
            or cost['gross_with_protected_storage_and_ops_USD'] > fin['upper_total_USD']):
        raise ValueError('Observed scope exceeds the priced case')
    admission = dict(status='SUCCESS_VERIFIED' if passed else 'FAILURE_VERIFIED',phase=c['phase'],
                     source=c['source_commit'],checkpoint=c['checkpoint'],exact_source_schedule_axes_verified=passed,
                     workflow_completed=passed,every_delivered_archive_verified=True,modes=list(modes),
                     provider_status=stopped['status'],start=running['lastStartTimestamp'],
                     stop=stopped['lastStopTimestamp'],parent=parent,watchdog=watch,
                     terminal=terminal,mode_seals=verified,
                     archives={k:v['objects'] for k,v in archives.items()},cost=cost)
    write(output/'admission.json',admission)
    print(admission['status'],admission['phase'],cost,flush=True)


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('launch',type=Path)
    cli.add_argument('output',type=Path)
    a=cli.parse_args()
    receive(a.launch,a.output)

#!/usr/bin/env python3
"""Verify the independently stopped E041 phase before admitting any truth review."""
import argparse
from datetime import datetime
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).absolute().parent))
from cached_completion_scope import E041, configured
from e021_portable_cloud import Cloud, CPU, CPU_ZONE
from e024_coverage import binding, write
from e038_launch import provider_stop
from e039_inspect import metadata, small, stream
from e041_cached import ROOT, EXP, UNITS, read
from e041_launch import OUTBOUND, STORE_RATE, OPS
from e041_phase import CEILING, EXPORT, LOGICAL, STAGES, REVIEW_END, TAIL_END, STOP, GIB, finance

ARCHIVE = 'e033-evidence.tar.gz'
TAIL = ('completion.json', 'parent-exit.json', 'parent-exit-delivery.json',
        'parent-terminal.log', 'watchdog-exit.json')
RETURN = ('inventory.json', 'collection.json', ARCHIVE+'.sha256', ARCHIVE)


def actual_io(c, done, parent, watch, tails, objects):
    """Match watcher and native terminal identities to exit and delivery evidence."""
    if (done['phase'] != Path(c['root']).name or done['source'] != c['source_commit']
            or done['archive_prefix'] != c['archive_prefix'] or done['config'] != parent['config']
            or parent['source'] != c['source_commit'] or parent['root'] != c['root']
            or parent['boot_id'] != watch['boot_id'] or parent['started']['boot_id'] != watch['boot_id']
            or parent['started']['identity'] != watch['expected_process']
            or watch['workflow_root'] != c['root'] or watch['shutdown'] is not True
            or watch['decision'] != 'workflow exited'):
        raise ValueError('Independent E041 parent or watcher identity differs')
    for file in ('parent-exit.json','parent-terminal.log'):
        entry, object_ = tails[file], objects[file]
        if (not entry['readback_verified'] or entry['uri'] != c['archive_prefix']+file
                or str(entry['generation']) != object_['generation']
                or entry['binding'] != {k: object_[k] for k in ('bytes','sha256')}):
            raise ValueError('Closed terminal readback differs: '+file)


def quality_source(source, out, scope=E041):
    """Use Git to prove the actual returned operational and scientific source bytes."""
    evidence = out/'restored/evidence'
    files = read(evidence/'source-members.json')
    lock_path = str((scope.experiment/'source-lock.json').relative_to(ROOT))
    lock = evidence/'source'/lock_path
    if files != dict(read(lock)['files'], **{lock_path: binding(lock)}):
        raise ValueError('Returned source inventory and freeze differ')
    for name, expected in files.items():
        archived = subprocess.check_output(['git','show',source+':'+name],cwd=ROOT)
        if expected != binding(evidence/'source'/name) or expected != dict(
                bytes=len(archived),sha256=hashlib.sha256(archived).hexdigest()):
            raise ValueError('Executed source differs: '+name)
    return len(files)


def receive(launch, out):
    """Confirm provider state, price actual bytes, then independently stream all members."""
    out.mkdir(parents=True, exist_ok=False)
    cloud = Cloud(out/'control')
    c, priced, start = [read(launch/name) for name in ('identity.json','financial.json','provider-start.json')]
    scope = configured(c)
    halted = cloud.state()
    write(out/'provider.json', halted)
    guest = cloud.call(['compute','instances','get-guest-attributes',CPU,f'--query-path={scope.namespace}/status'],CPU_ZONE)
    write(out/'guest.json',guest)
    provider_stop(halted, start, STOP)
    if halted['status'] != 'TERMINATED' or halted['lastStartTimestamp'] != start['lastStartTimestamp']:
        raise ValueError('The exact E041 allocation has not been independently stopped')
    begin, end = [datetime.fromisoformat(halted[k]).timestamp() for k in ('lastStartTimestamp','lastStopTimestamp')]
    if not begin < end < REVIEW_END or end-begin > STOP+120:
        raise ValueError('Actual allocation exceeds the original clock or date')
    now = time.time()
    finance(priced, now, scope)
    if now >= REVIEW_END:
        raise ValueError('Original active retention interval ended')
    prefix = c['archive_prefix']
    token = subprocess.check_output([str(cloud.sdk),'auth','print-access-token'],env=cloud.env,text=True).strip()
    items = {name:small(cloud,token,prefix,name,out) for name in TAIL}
    done, parent, tails, watch = [read(out/n) for n in
                                 ('completion.json','parent-exit.json','parent-exit-delivery.json','watchdog-exit.json')]
    actual_io(c, done, parent, watch, tails, items)
    sent = done.get('collection',{}).get('deliveries',{})
    nbytes = sum(item['bytes'] for item in items.values())+sum(v['binding']['bytes'] for v in sent.values())
    cost = dict(allocated_seconds=end-begin, compute_USD=(end-begin)/3600*priced['hourly_USD'],
                export_bytes=nbytes, export_USD=OUTBOUND*nbytes/GIB,
                new_archive_storage_USD=STORE_RATE*nbytes/GIB*(TAIL_END-end)/3600,
                existing_storage_forecast_USD=priced['protected_storage_USD'],
                preflight_ceiling_USD=CEILING, operations_allowance_USD=OPS, measured_invoice=False)
    cost['priced_total_USD'] = sum(cost[k] for k in ('compute_USD','export_USD','new_archive_storage_USD'))
    if nbytes > EXPORT+.025*GIB or cost['priced_total_USD']+OPS > CEILING:
        raise ValueError('Actual E041 return footprint or cost exceeds scope')
    write(out/'cost.json',cost)
    admission = None
    if sent:
        if set(sent) != set(RETURN) or any(v['uri']!=prefix+n or not v['readback_verified'] for n,v in sent.items()):
            raise ValueError('Unknown E041 returned object identity')
        for name in RETURN[:-1]:
            items[name] = small(cloud,token,prefix,name,out)
            if (items[name]['generation']!=str(sent[name]['generation'])
                    or binding(out/name)!=sent[name]['binding']):
                raise ValueError('Compact returned object differs: '+name)
        raw = sent[ARCHIVE]['binding']
        if (read(out/'collection.json')['archive']!=raw
                or (out/(ARCHIVE+'.sha256')).read_text().split()!=[raw['sha256'],ARCHIVE]):
            raise ValueError('Native return SHA and collection proof differ')
        obj = metadata(cloud,prefix+ARCHIVE,sent[ARCHIVE]['generation'])
        import e032_restore as restore
        restore.COMPRESSED, restore.LOGICAL = EXPORT, LOGICAL
        restore.needed = lambda n: n.startswith(('work/','evidence/'))
        inv = read(out/'inventory.json')
        exact_bytes = sum(b['bytes'] for b in inv['members'].values())
        reserve = 2*GIB if scope == E041 else 3*GIB//2
        if shutil.disk_usage(out).free < exact_bytes+reserve:
            raise ValueError('Exact archive staging footprint and local reserve do not fit')
        with stream(token,prefix+ARCHIVE,obj) as payload:
            checked = restore.stream_restore(payload,obj,raw,out/'restored',binding(out/'inventory.json'),reserve=reserve)
        items[ARCHIVE] = dict(generation=str(obj['generation']),crc32c=obj['crc32c_hash'],**raw)
        matched_source = quality_source(c['source_commit'],out,scope)
        if done['status']=='SUCCESS':
            evidence = out/'restored/evidence'
            guest_matches = [json.loads(v['value']) for v in guest if v.get('key') == 'status']
            guest_success = any(v['status']=='SUCCESS' and v['root']==c['root']
                                and v['source']==c['source_commit'] for v in guest_matches)
            if (not done['science_completed'] or parent['numeric_exit_code']!=0
                    or not guest_success or not parent['systemd_reports_success']
                    or [r['stage'] for r in done['stages']]!=list(STAGES)
                    or any(s['actual_exit']['exit_code']!=0 or s['actual_exit'].get('stop_reason') is not None for s in done['stages'])
                    or not checked['every_member_verified']
                    or binding(evidence/'config.json')!=done['config']
                    or binding(evidence/'gates/before.json')!=binding(evidence/'gates/after.json')
                    or read(evidence/'gates/tiny-result.json')['prior_native_installed_package_checked'] is not True):
                raise ValueError('Complete exact E041 result is unproven')
            lock = read(ROOT/'experiments/E032-biological-candidate-selection/reuse-lock.json')
            for unit in UNITS:
                audit = read(out/'restored/work'/unit/'audit.json')
                if audit['status']!='PASS' or audit['axis']!=lock['axes'][unit]:
                    raise ValueError('Independently reloaded native axis differs: '+unit)
            admission = dict(provider_status='TERMINATED',archive_and_every_member_verified=True,
                             cost_and_retention_admitted=True,workflow_completed=True,
                             exact_source_schedule_axes_verified=True, source=c['source_commit'],
                             source_members=matched_source, return_verification=checked, experiment=scope.key)
            write(out/'admission.json',admission)
    verified = dict(status='SUCCESS_VERIFIED' if admission else 'FAILURE_VERIFIED',phase=done['phase'],
                    objects=items,cost=cost,parent=parent,watchdog=watch)
    write(out/'verification.json',verified)
    print(verified['status'],done['phase'],cost['priced_total_USD'],flush=True)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--launch',type=Path,required=True)
    cli.add_argument('--output',type=Path,required=True)
    a = cli.parse_args()
    receive(a.launch.absolute(),a.output.absolute())

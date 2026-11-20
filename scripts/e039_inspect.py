#!/usr/bin/env python3
"""Independently verify stopped E039 allocation and the complete private delivery."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time
import urllib.parse
import urllib.request

sys.path.insert(0, str(Path(__file__).absolute().parent))
from e021_portable_cloud import Cloud, CPU_ZONE
from e024_coverage import binding, write
from e039_cached import GIB, ROOT, read
from e039_phase import CEILING, EXPORT, LOGICAL, STAGES, REVIEW_END, TAIL_END, clock


def metadata(cloud, uri, generation=None):
    """Use authenticated provider metadata with exact object generation."""
    value=cloud.call(['storage','objects','describe',uri+('#'+str(generation) if generation else '')])
    if generation is not None and str(value['generation'])!=str(generation):
        raise ValueError('GCS generation differs')
    return value


def stream(token, uri, obj):
    """Fetch precisely the admitted object with no SDK formatter bytes."""
    target=urllib.parse.urlsplit(uri)
    if target.scheme!='gs' or target.netloc!='dl-binner-archive-167650584170':
        raise ValueError('Foreign archive URI')
    url='https://storage.googleapis.com/storage/v1/b/'+target.netloc+'/o/'+urllib.parse.quote(target.path[1:],safe='')
    return urllib.request.urlopen(urllib.request.Request(url+'?alt=media&generation='+str(obj['generation']),
         headers={'Authorization':'Bearer '+token}),timeout=180)


def small(cloud, token, prefix, name, path):
    """Verify regular, bounded terminal records against provider size/MD5."""
    meta=metadata(cloud,prefix+name)
    if not 0<int(meta['size'])<=16*1024**2:
        raise ValueError('Unexpected compact evidence size: '+name)
    with stream(token,prefix+name,meta) as f:
        value=f.read(int(meta['size'])+1)
    if len(value)!=int(meta['size']) or base64.b64encode(hashlib.md5(value).digest()).decode()!=meta['md5_hash']:
        raise ValueError('Terminal object byte identity differs: '+name)
    (path/name).write_bytes(value)
    return dict(generation=str(meta['generation']),crc32c=meta['crc32c_hash'],**binding(path/name))


def receive(launch, out):
    """Establish shutdown, exits, priced export, every member, source and audit."""
    out=Path(out)
    out.mkdir(parents=True,exist_ok=False)
    cloud=Cloud(out/'control')
    ident, billed, start=map(read,[launch/'identity.json',launch/'financial.json',launch/'provider-start.json'])
    stopped=cloud.state()
    if (stopped['status']!='TERMINATED' or stopped['lastStartTimestamp']!=start['lastStartTimestamp']
            or stopped['id']!=start['id'] or stopped['disks']!=start['disks']):
        raise ValueError('Exact stopped E039 allocation required')
    write(out/'provider.json',stopped)
    begin=clock(stopped['lastStartTimestamp'])
    end=clock(stopped['lastStopTimestamp'])
    if not begin<end<REVIEW_END or end-begin>ident['provider_deadline_epoch']-begin+120:
        raise ValueError('Unexpected allocated clock')
    now=time.time()
    if now>=REVIEW_END or now-billed['billing_epoch']>7200:
        raise ValueError('Refresh storage and credit evidence before the E039 readback')
    token=subprocess.check_output([cloud.sdk,'auth','print-access-token'],env=cloud.env,text=True).strip()
    prefix=ident['archive_prefix']
    records={}
    for n in ['completion.json','parent-exit.json','parent-exit-delivery.json','parent-terminal.log','watchdog-exit.json']:
        records[n]=small(cloud,token,prefix,n,out)
    done,parent,watch,tails=map(read,[out/'completion.json',out/'parent-exit.json',out/'watchdog-exit.json',out/'parent-exit-delivery.json'])
    if (done['phase']!=Path(ident['root']).name or done['source']!=ident['source_commit']
            or done['config']!=parent['config'] or parent['boot_id']!=watch['boot_id']
            or parent['started']['identity']!=watch['expected_process']
            or not watch['shutdown'] or watch['workflow_root']!=ident['root']
            or tails['parent']['binding']!=binding(out/'parent-exit.json')
            or tails['terminal']['binding']!=binding(out/'parent-terminal.log')
            or str(tails['parent']['generation'])!=records['parent-exit.json']['generation']
            or str(tails['terminal']['generation'])!=records['parent-terminal.log']['generation']):
        raise ValueError('Unbound parent/watchdog or delivery tail')
    complete=done.get('collection',{})
    files=complete.get('deliveries',{})
    size=sum(r['bytes'] for r in records.values())+sum(v['binding']['bytes'] for v in files.values())
    storage=billed['storage_rates']
    cost=dict(status='PASS',allocated_seconds=end-begin,compute_USD=(end-begin)/3600*billed['compute_rate_USD_per_hour'],
              export_bytes=size,export_USD=size/GIB*storage['outbound_USD_per_GiB'],
              storage_USD_to_tail=size/GIB*(TAIL_END-begin)/3600*storage['standard_USD_per_GiB_hour'],
              operations_reserve_USD=billed['operations_reserve_USD'],sampled_CPU_not_billed_allocation=True,
              accumulated_protected_storage_forecast_USD=billed['protected_storage_USD'],
              runtime_tar_new_scope_USD=billed['new_upper_USD'],no_invoice_claim=True)
    cost['new_total_upper_USD']=sum(cost[k] for k in ('compute_USD','export_USD','storage_USD_to_tail','operations_reserve_USD'))
    if size>EXPORT+16*1024**2 or cost['new_total_upper_USD']>CEILING:
        raise ValueError('Actual new export or coverage case exceeds its admitted scope')
    write(out/'cost.json',cost)
    if files:
        names={'inventory.json','collection.json','e033-evidence.tar.gz','e033-evidence.tar.gz.sha256'}
        if set(files)!=names or any(v['uri']!=prefix+n or v['readback_verified'] is not True for n,v in files.items()):
            raise ValueError('Unknown private return objects')
        for name in sorted(names-{'e033-evidence.tar.gz'}):
            records[name]=small(cloud,token,prefix,name,out)
            v=files[name]
            if (records[name]['generation']!=str(v['generation']) or binding(out/name)!=v['binding']):
                raise ValueError('Returned compact member differs')
        name='e033-evidence.tar.gz'
        wanted=files[name]['binding']
        if (read(out/'collection.json')['archive']!=wanted or
                (out/(name+'.sha256')).read_text().split()!=[wanted['sha256'],name]):
            raise ValueError('Returned archive sidecars differ')
        obj=metadata(cloud,prefix+name,files[name]['generation'])
        # Retain each member despite low desktop space, without a duplicate
        # compressed copy. The verifier rechecks every physical byte and alias.
        import e032_restore as restore
        restore.needed=lambda n:n.startswith(('evidence/','work/'))
        restore.LOGICAL=LOGICAL
        restore.COMPRESSED=EXPORT
        with stream(token,prefix+name,obj) as f:
            adm=restore.stream_restore(f,obj,wanted,out/'restored',binding(out/'inventory.json'),reserve=1024**3)
        records[name]=dict(generation=str(obj['generation']),crc32c=obj['crc32c_hash'],**wanted)
        source=out/'restored/evidence/source'
        for member,v in read(out/'restored/evidence/source-members.json').items():
            exact=subprocess.check_output(['git','show',ident['source_commit']+':'+member],cwd=ROOT)
            if v!=binding(source/member) or v!=dict(bytes=len(exact),sha256=hashlib.sha256(exact).hexdigest()):
                raise ValueError('Executed scientific source member differs: '+member)
        if done['status']=='SUCCESS':
            stages=STAGES[:6]+('isolated-repair-probe',)+STAGES[6:] if 'recovery' in ident else STAGES
            if (not done['science_completed'] or parent['numeric_exit_code']!=0
                    or not parent['systemd_reports_success'] or [s['stage'] for s in done['stages']]!=list(stages)
                    or any(s['actual_exit']['exit_code']!=0 or s['actual_exit']['stop_reason'] is not None for s in done['stages'])
                    or adm['every_member_verified'] is not True):
                raise ValueError('Exact scientific/collection success differs')
            ev=out/'restored/evidence'
            if binding(ev/'gates/before.json')!=binding(ev/'gates/after.json'):
                raise ValueError('Retained inputs moved between gates')
            write(out/'admission.json',dict(provider_status='TERMINATED',archive_and_every_member_verified=True,
                                            cost_and_retention_admitted=True,workflow_completed=True,
                                            exact_source_schedule_axes_verified=True))
    write(out/'verification.json',dict(status='SUCCESS_VERIFIED' if (out/'admission.json').exists() else 'FAILURE_VERIFIED',
                                      phase=done['phase'],parent=parent,watchdog=watch,objects=records,cost=cost))
    print('E039_INSPECTION',done['status'],len(records),cost['compute_USD'],flush=True)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--launch',type=Path,required=True)
    cli.add_argument('--out',type=Path,required=True)
    a=cli.parse_args()
    receive(a.launch,a.out)

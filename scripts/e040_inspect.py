#!/usr/bin/env python3
"""Independently close stopped E040 units and stream-verify all archive members."""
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
from e021_portable_cloud import Cloud, CPU, CPU_ZONE
from e024_coverage import binding, write
from e038_launch import provider_stop
from e039_inspect import metadata, small, stream
from e040_scope import ACTIVE, GIB, ROOT, SCOPE, TAIL, read

TERMINALS = ('completion.json', 'parent-exit.json', 'parent-exit-delivery.json',
             'parent-terminal.log', 'watchdog-exit.json')
TAX_STAGES = ('retained-index-inputs-and-Oral-pilot', 'full-Oral-annotation', 'barrier', 'view-cache',
              'view-schedule-and-fit-gate', 'student', 'student-embed', 'student-graph',
              'retrieve', 'forest', 'construct', 'e023', 'select', 'audit', 'original-inputs-after-all-seals',
              'collect-verify-private-readback')


def stage_selected(unit, name):
    """Keep only local review companions; every other member is still hashed."""
    if name.startswith('evidence/'):
        return True
    if not name.startswith('work/'):
        return False
    p = Path(name.removeprefix('work/'))
    q = p.as_posix()
    if p.parts[0] in ('logs', 'native-runtime'):
        return not q.endswith('samples.jsonl')
    if len(p.parts) == 1:
        return p.suffix in ('.json', '.tsv')
    if unit.startswith('semibin-'):
        return (q.endswith('/closed.json') or q.endswith('/sort.json')
                or q in ('native/contig_bins.tsv', 'native/recluster_bins_info.tsv')
                or q.startswith(('native/output_prerecluster_bins/', 'native/output_recluster_bins/')))
    return (q.startswith(('parent/', 'pilot/first/')) and not q.endswith('samples.jsonl')
            or p.name == 'done.json' or (
                q.startswith('work/oral-noGLM/')
                and (q.endswith(('/cache.json', '/index.npz', '/index.json', '/base.npz', '/base.json',
                                 '/embeddings.npz', '/embeddings.json', '/proof.json', '/manifest.json',
                                 '/completed.json', '/certificate.json', '/audit.json', '/checkpoint.json'))
                     or 'partition.json' in p.name or 'epoch-' in p.name)))


def sliced(cloud, token, base, unit, collection, output, source):
    """Restore selected files only after verifying every slice and global union."""
    import e032_restore as reader
    target = output / 'restored'
    target.mkdir()
    merged = {}
    members, aliases = {}, {}
    object_results = {}
    stages = base / 'return'
    stages.mkdir()
    inv = read(stages.parent / 'inventory.json')
    predicate = lambda n: stage_selected(unit, n)
    pending = []
    for one in collection['slices']:
        folder = one['folder']
        if len(Path(folder).parts) != 1 or not folder.startswith('slice-'):
            raise ValueError('Unapproved archive slice')
        local = stages / folder
        local.mkdir()
        names = collection['delivery']
        key = folder + '/inventory.json'
        v = names[key]
        obj = small(cloud, token, v['uri'].removesuffix('inventory.json'), 'inventory.json', local)
        if binding(local/'inventory.json') != one['inventory'] or obj['generation'] != str(v['generation']):
            raise ValueError('Exact slice inventory differs')
        slice_inv = read(local / 'inventory.json')
        keys = set(slice_inv['all_work_members'])
        if keys & set(merged):
            raise ValueError('Duplicate slice work axis')
        merged.update(slice_inv['all_work_members'])
        for field, combined in [('members', members), ('aliases', aliases)]:
            for n, b in slice_inv[field].items():
                if n in combined and combined[n] != b:
                    raise ValueError('Byte binding differs across archive slices')
                combined[n] = b
        sidecar = names[folder + '/collection.json']
        sidecar_meta = small(cloud, token, sidecar['uri'].removesuffix('collection.json'),
                             'collection.json', local)
        if (sidecar_meta['generation'] != str(sidecar['generation'])
                or binding(local / 'collection.json') != sidecar['binding']
                or read(local / 'collection.json')['archive'] != one['archive']):
            raise ValueError('Exact native slice collection sidecar differs')
        wanted = {n for n in slice_inv['members'] if predicate(n)}
        wanted |= {v['canonical'] for n, v in slice_inv['aliases'].items() if predicate(n)}
        expected = sum(slice_inv['members'][n]['bytes'] for n in wanted)
        pending.append((folder, local, slice_inv, expected, one['archive'], one['inventory']))
        object_results[key] = obj
        object_results[folder + '/collection.json'] = sidecar_meta
    if (merged != inv['all_work_members'] or merged != collection['all_work_members']
            or members != inv['members'] or aliases != inv['aliases']):
        raise ValueError('Changed global work inventory')
    selected_bytes = sum(x[3] for x in pending)
    free = shutil.disk_usage(base).free
    if selected_bytes > 3 * GIB or free < selected_bytes + 2 * GIB:
        raise ValueError('Selected local review bytes plus 2 GiB reserve do not fit')
    for folder, local, idx, expected, archive, inventory in pending:
        v = collection['delivery'][folder + '/e033-evidence.tar.gz']
        if v['binding'] != archive or not v['readback_verified']:
            raise ValueError('Slice delivery receipt differs')
        checked = small(cloud, token, v['uri'].removesuffix('e033-evidence.tar.gz'),
                        'e033-evidence.tar.gz.sha256', local)
        if ((local/'e033-evidence.tar.gz.sha256').read_text().split() != [archive['sha256'], 'e033-evidence.tar.gz']
                or checked['generation'] != str(collection['delivery'][folder + '/e033-evidence.tar.gz.sha256']['generation'])):
            raise ValueError('Native SHA sidecar differs')
        obj = metadata(cloud, v['uri'], v['generation'])
        previous = reader.needed, reader.COMPRESSED, reader.LOGICAL
        reader.needed = predicate
        reader.COMPRESSED = 2 * GIB
        reader.LOGICAL = 8 * GIB
        try:
            with stream(token, v['uri'], obj) as source_stream:
                restored = reader.stream_restore(source_stream, obj, archive, local / 'verified',
                                                 inventory, reserve=GIB)
        finally:
            reader.needed, reader.COMPRESSED, reader.LOGICAL = previous
        for n, b in restored['restored_members'].items():
            if not predicate(n):
                continue
            p = target / n
            p.parent.mkdir(parents=True, exist_ok=True)
            if not p.exists():
                p.hardlink_to(local / 'verified' / n)
            if b != binding(p):
                raise ValueError('Restored member differs across slices: ' + n)
        for n, small_obj in [('e033-evidence.tar.gz.sha256', checked),
                             ('e033-evidence.tar.gz', dict(generation=str(obj['generation']),
                              crc32c=obj['crc32c_hash'], **archive))]:
            object_results[folder + '/' + n] = small_obj
    files = target / 'evidence/source'
    lock = read(target / 'evidence/source-lock.json')
    for n, b in lock['files'].items():
        old = subprocess.check_output(['git', 'show', f'{source}:{n}'], cwd=ROOT)
        if b != binding(files/n) or b != dict(bytes=len(old), sha256=hashlib.sha256(old).hexdigest()):
            raise ValueError('Executed source bytes differ: ' + n)
    old = subprocess.check_output(['git', 'show',
        f'{source}:experiments/E040-taxonomy-and-native-references/source-lock.json'], cwd=ROOT)
    if binding(target / 'evidence/source-lock.json') != dict(bytes=len(old), sha256=hashlib.sha256(old).hexdigest()):
        raise ValueError('Returned executed source lock differs')
    return dict(status='PASS', regular_and_aliases_verified=True, matched_source=len(lock['files']),
                selected_bytes=selected_bytes, every_return_archive_verified=True, objects=object_results)


def price(ident, provider, controls, outcomes, objects, shared_bytes=0):
    """Use actual allocated wall, separate exports and existing retention, with fresh credit."""
    f = read(controls / 'browser.json')
    q = read(controls / 'catalog.json')
    now = time.time()
    if (not all(0 <= now - x['checked_epoch'] <= 7200 for x in [f, q]) or f['net_DKK'] != 0
            or f['status'] != 'Available' or f['scope'] != 'Certain usage; see Free Trial terms'
            or f['account'] != 'Paid' or not f['usage_delay_possible']
            or now >= ACTIVE):
        raise ValueError('Refresh read-only credit, SKU and original retention evidence')
    finance = ident['financial']
    from e038_launch import SKUS
    skus = {s['skuId']: s for s in q['skus']}
    latest = {}
    for label, sku in SKUS.items():
        pr = skus[sku]['pricingInfo'][0]
        fx = pr['currencyConversionRate']
        latest[label] = max(int(x['unitPrice']['units']) + x['unitPrice']['nanos']/1e9
                            for x in pr['pricingExpression']['tieredRates'])/fx
    hourly = 8*latest['cpu'] + 64*latest['memory'] + latest['ip']
    retention = (TAIL-now)/3600
    begin = datetime.fromisoformat(provider['lastStartTimestamp']).timestamp()
    end = datetime.fromisoformat(provider['lastStopTimestamp']).timestamp()
    if not begin < end <= ident['provider_deadline_epoch'] + 120:
        raise ValueError('Provider allocation outside bounded clock')
    total_seconds = end - begin
    results = {}
    allocated = 0.0
    for unit, row in outcomes.items():
        seconds = row['end_epoch'] - row['start_epoch']
        if seconds < 0:
            raise ValueError('Negative block walltime')
        allocated += seconds
        exported = objects.get(unit, 0)
        compute, export, storage = seconds/3600*hourly, exported/GIB*.12, exported/GIB*retention*.000027397
        prior = finance['new_cost'][unit].get('prior_allocated_compute',0)
        incremental = compute + export + storage + prior
        if incremental + finance['new_cost'][unit]['bounded_operations'] > SCOPE[unit]['ceiling']:
            raise ValueError('Actual allocation and export do not fit the separate scope: ' + unit)
        results[unit] = dict(wall_seconds=seconds, compute_USD=compute, prior_compute_reserve_USD=prior,
                             export_bytes=exported,
                             export_USD=export, archive_USD_to_tail=storage, gross_USD=incremental)
    final = max(0, total_seconds-allocated) / 3600 * hourly
    shared_export = shared_bytes/GIB*.12
    shared_storage = shared_bytes/GIB*retention*.000027397
    gross = sum(x['gross_USD'] for x in results.values()) + final + shared_export + shared_storage
    if f['remaining_DKK']/fx <= finance['total_reserved_USD'] or (
            datetime.fromisoformat(f['expiry']+'T00:00:00+01:00').timestamp() <= TAIL):
        raise ValueError('Current credit balance/scope does not cover preserved storage and priced exports')
    return dict(status='PASS', allocations_by_unit=results, VM_allocated_seconds=total_seconds,
                extra_controller_compute_USD=final, extra_terminal_export_USD=shared_export,
                extra_terminal_storage_USD=shared_storage,
                incremental_gross_USD_including_prior_reserve=gross,
                existing_disks_and_archives_forecast_separately_USD=finance['protected_disk_USD']+finance['protected_archive_USD'],
                invoice=False, CPU_samples_not_allocation=True)


def close(launch, controls, output):
    """Establish stopped state and separately admit only sealed delivered units."""
    output.mkdir(parents=True, exist_ok=False)
    cloud = Cloud(output / 'control')
    ident, pre = read(launch / 'identity.json'), read(launch / 'provider-start.json')
    stop = cloud.state()
    provider_stop(stop, pre, ident['provider_seconds'])
    if stop['status'] != 'TERMINATED' or stop['lastStartTimestamp'] != pre['lastStartTimestamp']:
        raise ValueError('Exact independent provider shutdown required')
    write(output / 'provider.json', stop)
    token = subprocess.check_output([cloud.sdk, 'auth', 'print-access-token'], env=cloud.env, text=True).strip()
    prefix = ident['archive_prefix']
    terminals = {n: small(cloud, token, prefix, n, output) for n in TERMINALS}
    aggregate, parent, watch, tail = (read(output / n) for n in [
        'completion.json', 'parent-exit.json', 'watchdog-exit.json', 'parent-exit-delivery.json'])
    if (aggregate['source'] != ident['source_commit'] or aggregate['config'] != parent['config']
            or watch['boot_id'] != parent['boot_id'] or watch['expected_process'] != parent['started']['identity']
            or watch['workflow_root'] != ident['root'] or not watch['shutdown']
            or tail['parent']['binding'] != binding(output/'parent-exit.json')
            or tail['terminal']['binding'] != binding(output/'parent-terminal.log')):
        raise ValueError('Foreign actual parent, watchdog or completion tail')
    successful = aggregate['status']=='SUCCESS'
    if parent['numeric_exit_code'] != (0 if successful else 1):
        raise ValueError('Actual parent exit and aggregate completion disagree')
    work = {}
    size = {}
    for unit, result in aggregate['runs'].items():
        if unit not in ident['units']:
            raise ValueError('Unexpected native comparison')
        if 'output' not in result:
            continue
        r = output / unit
        r.mkdir()
        native = small(cloud, token, prefix+unit+'/', 'completion.json', r)
        done = read(r / 'completion.json')
        if (binding(r/'completion.json') != result['output'] or done['unit'] != unit
                or done['status'] != result['status']):
            raise ValueError('Separate unit closure differs')
        files = done.get('collection', {}).get('deliveries', {})
        if any(v['uri'] != prefix+unit+'/return/'+n or not v['readback_verified'] for n,v in files.items()):
            raise ValueError('Foreign archive delivery scope')
        size[unit] = sum(v['binding']['bytes'] for v in files.values()) + native['bytes']
        if size[unit] > SCOPE[unit]['export']+16*1024**2:
            raise ValueError('Actual export exceeds the priced unit cap')
        work[unit] = (r, done, files)
    cost = price(ident, stop, controls, aggregate['runs'], size,
                 sum(x['bytes'] for x in terminals.values()))
    write(output/'cost.json', cost)
    for unit, (r, done, files) in work.items():
        if not files:
            continue
        for n in ('collection.json', 'inventory.json', 'global-inventory.json'):
            o = small(cloud, token, prefix+unit+'/return/', n, r)
            if o['generation'] != str(files[n]['generation']) or binding(r/n)!=files[n]['binding']:
                raise ValueError('Exact returned manifest differs')
        if binding(r / 'inventory.json') != binding(r / 'global-inventory.json'):
            raise ValueError('Complete global inventory alias differs')
        manifest = read(r/'collection.json')
        if manifest.get('omitted_work_members') or not manifest['slices']:
            raise ValueError('Returned work manifest does not close')
        manifest['delivery'] = files
        verified = sliced(cloud, token, r, unit, manifest, r, ident['source_commit'])
        status = dict(unit=unit, provider_status='TERMINATED', complete_detailed_return=verified,
                      archive_and_every_member_verified=True, cost_and_retention_admitted=True,
                      all_expected_science_and_collection_exits_verified=False,
                      workflow_completed=False, original_execution_commit=ident['source_commit'])
        if done['status']=='SUCCESS':
            names = [x['stage'] for x in done['stages']]
            expected = (list(TAX_STAGES) if unit=='oral-taxonomy' else
                        [f'verify-BAM-{i:02}' for i in range(10)] +
                        ['native-fit-and-independent-export-audit', 'collect-verify-private-readback'])
            if unit.startswith('semibin-'):
                expected = [x for x in ['runtime-setup', 'runtime-reuse-qualification',
                                        'actual-ten-BAM-tiny'] if x in names] + expected
            if (names!=expected or not done['science_completed'] or any(
                    not s['actual_exit'] or s['actual_exit']['exit_code']!=0 or s['actual_exit']['stop_reason'] is not None
                    for s in done['stages'])):
                raise ValueError('Separate scientific or return stage exits do not pass')
            status.update(workflow_completed=True, all_expected_science_and_collection_exits_verified=True)
        write(r/'admission.json', status)
    return cost


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for n in ('launch','controls','output'):
        p.add_argument('--'+n, type=Path, required=True)
    a = p.parse_args()
    close(a.launch, a.controls, a.output)

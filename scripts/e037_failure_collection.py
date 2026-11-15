#!/usr/bin/env python3
"""Collect E037's stopped pre-science OOM evidence without running its workflow.

Read the identified retained task disk mounted read-only. Preserve all closed
attempt controls, source bytes, source-member/lineage metadata, native command
logs and a complete file-size inventory. Public-derived unsealed database bulk
is explicitly inventoried, never presented as verified scientific output.
"""
import argparse
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import traceback

SOURCE = '08e73053794266577f30212b23b644b4bd71bb9b'
ORIGINAL = '/srv/dl_binner/experiments/e037/taxonomy-20261114T152801Z-915a738'
FAILED = '/srv/dl_binner/experiments/e037/recover-20261114T162148Z-08e7305'
CAP = 512 * 1024 ** 2
RESERVE = 25 * 1024 ** 3


def validate_config(c, now=None):
    """Refuse another phase, reset original clock, stale finances or longer wake."""
    fields = {'root', 'repo', 'task', 'failed', 'failed_service', 'failed_config',
              'failed_parent_exit', 'source_commit', 'archive_prefix', 'vm_start_epoch',
              'original_vm_start_epoch', 'original_deadline_epoch', 'original_provider_deadline_epoch',
              'provider_stop_seconds', 'helper_bindings', 'financial', 'service_name'}
    n = time.time() if now is None else now
    f = c['financial']
    if (set(c) != fields or c['source_commit'] != SOURCE or c['failed'] != FAILED
            or c['task'] != ORIGINAL + '/task' or c['repo'] != '/srv/dl_binner/repo'
            or not c['root'].startswith('/srv/dl_binner/experiments/e037/collection-')
            or not c['archive_prefix'].startswith('gs://dl-binner-archive-167650584170/e037/collection-')
            or c['original_vm_start_epoch'] != 1794670128.532
            or c['original_deadline_epoch'] != c['original_vm_start_epoch'] + 72 * 3600
            or c['original_provider_deadline_epoch'] != c['original_vm_start_epoch'] + 72.25 * 3600
            or c['provider_stop_seconds'] != 2700
            or set(c['helper_bindings']) != {'e037_failure_collection.py', 'e037_failure_arm.py'}
            or not c['service_name'].startswith('e037-collection-')
            or not all(x.isalnum() or x == '-' for x in c['service_name'])
            or not c['vm_start_epoch'] <= n < c['vm_start_epoch'] + 1800
            or c['vm_start_epoch'] + 2700 >= c['original_provider_deadline_epoch']
            or n >= c['original_deadline_epoch']
            or f['status'] != 'PASS_CREDIT_ONLY_COLLECTION_WITHIN_ORIGINAL_SCOPE'
            or not 0 <= n - f['checked_epoch'] < 7200
            or not math.isfinite(f['collection_upper_USD']) or not 0 <= f['collection_upper_USD'] <= 1
            or not math.isfinite(f['complete_scoped_upper_USD']) or not 0 <= f['complete_scoped_upper_USD'] <= 50
            or f['real_money'] is not False or f['retention_extended'] is not False
            or f['remaining_DKK'] / f['DKK_per_USD'] - f['reserve_USD'] - f['original_preservation_remaining_USD'] < 50):
        raise ValueError('Exact original-scope collection contract differs')
    return True


def preflight(config):
    """Deliver bounded native log/layout evidence before the complete snapshot."""
    task = Path(config['task']); failed = Path(config['failed'])
    from e024_coverage import write
    value = dict(epoch=time.time(), database_members=[], closed_log_tails={},
                 task_space=shutil.disk_usage(task)._asdict(), stages={}, source_receipts={})
    for f in sorted((task / 'database').iterdir()):
        value['database_members'].append(dict(name=f.name, bytes=f.lstat().st_size,
                 kind='symlink' if f.is_symlink() else 'directory' if f.is_dir() else 'regular'))
    for f in [failed / 'logs/full-reference-build.log', task / 'database/createdb.log', task / 'database/createtaxdb.log']:
        if f.is_file():
            with f.open('rb') as stream:
                stream.seek(max(0, f.stat().st_size - 24000)); value['closed_log_tails'][str(f)] = stream.read().decode(errors='replace')
    for f in (failed / 'logs').glob('*.exit.json'): value['stages'][f.name] = json.loads(f.read_text())
    for f in (task / 'sources').glob('*.receipt.json'): value['source_receipts'][f.name] = json.loads(f.read_text())
    write(Path(config['root']) / 'preflight.json', value)
    return value


def select_database(root):
    """Select complete closed metadata, refusing an unknown small native member.

    The protein FASTA, mapping, source map and target/index/temp bulk are derived
    from the pinned public reference and have no community consumer. Preserve
    their existing conversion/release bindings and list every retained path.
    """
    root = Path(root)
    exact = {'tree.json', 'members.jsonl', 'conversion-admission.json',
             'release-archive.json', 'release-archive-absent.json',
             'createdb-member-admission.json', 'release-fasta.json',
             'release-fasta-absent.json', 'database.json', 'completed.json',
             'lifecycle-completed.json'}
    selected, bulk = [], []
    for path in sorted(root.rglob('*')):
        if path.is_symlink():
            bulk.append(dict(path=str(path.relative_to(root)), kind='symlink', target=os.readlink(path)))
        elif path.is_file():
            n = path.relative_to(root)
            if (len(n.parts) == 1 and (path.name in exact or path.name.endswith(('.log', '.exit.json')))) or n.parts[0] == 'dump':
                selected.append(path)
            elif n.parts[0].startswith(('target', 'tmp')) or path.name in {'proteins.faa', 'mapping.tsv', 'reference-sources.tsv'}:
                bulk.append(dict(path=str(n), kind='regenerable_unsealed_public_reference_bulk', bytes=path.stat().st_size))
            else:
                raise ValueError('Unclassified native member; preserve and inspect: ' + str(n))
    return selected, bulk


def snapshot(config):
    """Copy the exact closed evidence into a fresh bounded collection staging tree."""
    sys.path.insert(0, str(Path(config['repo']) / 'scripts'))
    from e024_coverage import binding, write
    from e037_source import effective, freeze
    root, task = Path(config['root']), Path(config['task'])
    failed = Path(config['failed']); first = Path(ORIGINAL)
    if binding(failed / 'config.json') != config['failed_config'] or binding(failed / 'parent-exit.json') != config['failed_parent_exit']:
        raise ValueError('Original failed process/config differs')
    actual = json.loads((failed / 'parent-exit.json').read_text())
    if actual['systemd']['SERVICE_RESULT'] != 'oom-kill' or actual['systemd_reports_success']:
        raise ValueError('Expected original OOM failure missing')
    if (failed / 'completion.json').exists() or (failed / 'gates/science-admission.json').exists() or (task / 'science/barrier/done.json').exists():
        raise ValueError('Unexpected completed/scientific state; do not collect as pre-science failure')
    if (task / 'classification').exists():
        raise ValueError('Unexpected community classification; preserve a different evidence scope')
    if subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=config['repo'], text=True).strip() != SOURCE or subprocess.check_output(['git', 'status', '--porcelain'], cwd=config['repo'], text=True).strip():
        raise ValueError('Original exact native checkout changed')
    freeze(); evidence = root / 'evidence'; evidence.mkdir(); work = root / 'work'; work.mkdir()
    copied, total = {}, 0
    def copy(source, destination):
        nonlocal total
        if source.is_symlink() or not source.is_file(): raise ValueError('Closed regular evidence required')
        b = binding(source); total += b['bytes']
        if b['bytes'] > 256 * 1024 ** 2 or total > CAP or shutil.disk_usage(root).free - b['bytes'] < RESERVE:
            raise ValueError('Complete collection staging cap/reserve failed; no omission fallback')
        destination.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(source, destination)
        if binding(destination) != b: raise ValueError('Closed evidence copy differs')
        copied[str(destination.relative_to(evidence))] = dict(source=str(source), **b)
    for phase, name in [(failed, 'failed-attempt'), (first, 'first-controlled-attempt')]:
        for folder, directories, files in os.walk(phase, followlinks=False):
            relative = Path(folder).relative_to(phase)
            if relative == Path('.'): directories[:] = [n for n in directories if n != 'task']
            for filename in sorted(files):
                f = Path(folder) / filename
                copy(f, evidence / name / f.relative_to(phase))
    for name in effective(): copy(Path(config['repo']) / name, evidence / 'source-repository' / name)
    for n in ['experiments/E035-confidence-taxonomy/source-lock.json', 'experiments/E037-native-taxonomy/source-lock.json']:
        copy(Path(config['repo']) / n, evidence / 'source-repository' / n)
    for n in ['config.json', 'host.json', 'release.json', 'started.json', 'preflight.json',
              'logs/supervision.json', 'logs/watchdog-live-before-release.json',
              'logs/watchdog-native-tests.log']:
        copy(root / n, evidence / 'collection-recovery' / n)
    for f in (root / 'helpers').iterdir(): copy(f, evidence / 'collection-recovery/helpers' / f.name)
    selected, bulk = select_database(task / 'database')
    for f in selected: copy(f, evidence / 'database' / f.relative_to(task / 'database'))
    for directory in ['sources', 'tiny-production-null-repair', 'original-bootstrap', 'original-baseline']:
        d = task / directory
        if not d.exists(): continue
        if directory == 'tiny-production-null-repair': files = [p for p in d.rglob('*') if p.is_file()]
        else: files = [p for p in d.iterdir() if p.is_file() and p.suffix == '.json']
        for f in files: copy(f, evidence / 'task-metadata' / directory / f.relative_to(d))
    inventory = evidence / 'task-file-inventory.jsonl'; count = 0
    with inventory.open('x') as out:
        for folder, directories, files in os.walk(task, followlinks=False):
            for name in sorted(directories + files):
                f = Path(folder) / name; stat = f.lstat()
                row = dict(path=str(f.relative_to(task)), bytes=stat.st_size, mtime_ns=stat.st_mtime_ns,
                           kind='symlink' if f.is_symlink() else 'directory' if f.is_dir() else 'regular')
                if f.is_symlink(): row['target'] = os.readlink(f)
                out.write(json.dumps(row, sort_keys=True) + '\n'); count += 1
                if out.tell() > 64 * 1024 ** 2 or count > 300000: raise ValueError('Inventory cap exceeded')
    for label, argv in [('previous-kernel-memory', ['sudo', '-n', 'journalctl', '-k', '-b', '-1', '--no-pager', '-n', '200', '--grep=oom|Out of memory|Killed process|Memory cgroup']),
                        ('previous-service', ['sudo', '-n', 'journalctl', '-b', '-1', '-u', config['failed_service'], '--no-pager', '-n', '200']),
                        ('task-space', ['du', '-x', '-B1', '--max-depth=2', str(task)])]:
        p = subprocess.run(argv, capture_output=True, text=True, timeout=120)
        (evidence / (label + '.log')).write_text(p.stdout + p.stderr)
        write(evidence / (label + '.exit.json'), dict(command=argv, exit_code=p.returncode, diagnostic_only=True))
    write(evidence / 'source-copy-bindings.json', copied)
    write(evidence / 'public-reference-bulk.json', dict(status='UNSEALED_NOT_ADMITTED_SCIENCE', members=bulk,
          regenerable=True, no_community_consumer=True, bindings_from_conversion_retained=True,
          bulk_not_backed_up_by_this_compact_archive=True, all_paths_in_inventory=True))
    write(work / 'scientific-state.json', dict(status='NOT_ASSESSED', community_fit=False,
          community_classification=False, reason='Parent cgroup OOM during reference build before scientific admission',
          no_workflow_or_scientific_reader_replayed=True, failed_attempt_unchanged=True))
    return work, evidence, dict(copied_bytes=total, copied_files=len(copied), inventory_entries=count)


def run(path):
    """Hold for verified shutdown, collect once, read back and exit; never resume science."""
    cfg = json.loads(Path(path).read_text()); validate_config(cfg); root = Path(cfg['root'])
    sys.path.insert(0, str(Path(cfg['repo']) / 'scripts'))
    from e024_coverage import binding, write
    from e009_exit_watchdog import identity
    from e021_portable_node import storage_upload
    write(root / 'started.json', dict(pid=os.getpid(), epoch=time.time()))
    result = dict(status='FAILED', collection_only=True, science_completed=False, science_replayed=False)
    try:
        deadline = min(cfg['vm_start_epoch'] + 1800, cfg['original_deadline_epoch'])
        while not (root / 'release.json').exists():
            if time.time() > min(deadline, cfg['vm_start_epoch'] + 600): raise TimeoutError('Held collection setup exceeded')
            time.sleep(.2)
        release = json.loads((root / 'release.json').read_text())
        if release['config'] != binding(path) or not release['watchdog_verified'] or not release['provider_STOP_verified']:
            raise ValueError('Fresh collection release differs')
        options = subprocess.check_output(['findmnt', '-n', '-o', 'OPTIONS', '--target', cfg['task']], text=True).strip().split(',')
        if 'ro' not in options: raise ValueError('Retained task must be read-only')
        watch = json.loads((root / 'logs/watchdog-live-before-release.json').read_text())
        if watch['decision'] != 'workflow alive' or watch['expected_process'] != identity(os.getpid()): raise ValueError('Fresh collection process watcher differs')
        for n, expected in cfg['helper_bindings'].items():
            if binding(root / 'helpers' / n) != expected: raise ValueError('Transferred collection source differs')
        preflight(cfg); storage_upload(root / 'preflight.json', cfg['archive_prefix'] + '/preflight.json')
        work, evidence, metadata = snapshot(cfg)
        if time.time() >= deadline - 180: raise TimeoutError('Collection clock reserve exhausted')
        import e033_collect as collector
        collector.CAP = CAP; collector.LOGICAL = 1024 ** 3
        result['archive_proof'] = collector.pack(work, evidence, root / 'return')
        result['delivery'] = {}
        for f in sorted((root / 'return').iterdir()):
            if f.is_file(): result['delivery'][f.name] = storage_upload(f, cfg['archive_prefix'] + '/' + f.name)
        result.update(status='SUCCESS_COLLECTION_ONLY_ORIGINAL_SCIENCE_FAILED', metadata=metadata,
                      original_failed_parent=binding(Path(cfg['failed']) / 'parent-exit.json'),
                      completed_epoch=time.time(), scientific_result_available=False)
    except BaseException as error:
        result.update(error=repr(error), traceback=traceback.format_exc()); print(result['traceback'], flush=True)
    write(root / 'completion.json', result)
    storage_upload(root / 'completion.json', cfg['archive_prefix'] + '/completion.json')
    return 0 if result['status'] == 'SUCCESS_COLLECTION_ONLY_ORIGINAL_SCIENCE_FAILED' else 1


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('--config', type=Path, required=True)
    raise SystemExit(run(parser.parse_args().config))

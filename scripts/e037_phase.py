#!/usr/bin/env python3
"""Held, source-bound E037 taxonomy admission and conditional comparison parent.

Every setup/pilot/classification/cache/fit/export/collection action shares one VM-
start clock. Frozen E035 science and exact E031/E032 inputs are immutable. Native
failures retain their own logs and never trigger a silent retry or science replay.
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
import tarfile
import time
import traceback
import urllib.request

ROOT = Path(__file__).absolute().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from e024_coverage import binding, write
from e021_control_json import publish
from e009_owner import supervisor
from e009_exit_watchdog import identity
from e033_recovery import DiskHistory as PreviousHistory
from e021_portable_node import storage_upload
EXP = ROOT / 'experiments/E037-native-taxonomy'


def validate_config(c, now=None):
    """Validate the actual complete producer/consumer source/credit/clock schema."""
    fields = {'root', 'repo', 'source_commit', 'operations_source', 'vm_start_epoch', 'review_deadline_epoch',
              'provider_deadline_epoch', 'setup_deadline_epoch', 'service_name', 'user', 'archive_prefix', 'plan',
              'python', 'workflow_python', 'base', 'reference', 'wheel', 'pysam_wheel', 'gcloud', 'samtools',
              'financial', 'initial_filesystem_used_bytes', 'initial_filesystem_device', 'source_filesystem',
              'task_filesystem', 'limits'}
    if 'recovery' in c: fields.add('recovery')
    if 'compiler_recovery' in c: fields.add('compiler_recovery')
    if 'pilot_recovery' in c: fields.add('pilot_recovery')
    if set(c) != fields: raise ValueError('Incomplete/unknown E037 held-parent schema')
    n = time.time() if now is None else now; f = c['financial']; l = c['limits']
    if (c['source_commit'] != c['operations_source'] or len(c['source_commit']) != 40
            or any(x not in '0123456789abcdef' for x in c['source_commit'])
            or c['review_deadline_epoch'] != c['vm_start_epoch'] + l['seconds']
            or not c['vm_start_epoch'] <= n < c['review_deadline_epoch']
            or (not c.get('recovery') and not c.get('compiler_recovery') and c['provider_deadline_epoch'] != c['vm_start_epoch'] + l['provider_STOP_seconds'])
            or c['provider_deadline_epoch'] > c['vm_start_epoch'] + l['provider_STOP_seconds']
            or not c['review_deadline_epoch'] < c['provider_deadline_epoch'] < datetime.datetime.fromisoformat(l['retention_end']).timestamp()
            or l != json.loads((EXP / ('compiler-limits.json' if c.get('compiler_recovery') else 'limits.json')).read_text())
            or l['threads'] != 4 or l['RSS_bytes'] != 52_000_000_000 or l['reserve_bytes'] != 25 * 1024 ** 3
            or not c['root'].startswith('/srv/dl_binner/experiments/e037/') or not c['service_name'].startswith('e037-')
            or f['real_money_authorized'] is not False
            or f['coverage_status'] != 'PASS_FOR_SPECIFIED_ORDINARY_FIRST_PARTY_PRODUCTS_ONLY'
            or f['ceiling_USD'] != l['ceiling_USD'] or not 0 <= n - f['credit_checked_epoch'] < 7200
            or not 0 <= n - f['checked_epoch'] < 7200 or not math.isfinite(f['estimated_complete_gross_USD'])
            or not 0 <= f['estimated_complete_gross_USD'] <= f['ceiling_USD']
            or c['provider_deadline_epoch'] >= min(f['storage_valid_until_epoch'], f['credit_valid_until_epoch'])):
        raise ValueError('E037 exact source/clock/full-credit/retention contract differs')
    if f['Welcome_credit_remaining_DKK'] / f['DKK_per_USD'] - f['reserve_USD'] - f['original_preservation_remaining_USD'] < f['ceiling_USD']:
        raise ValueError('Complete fresh credit headroom insufficient')
    if c.get('recovery'):
        from e037_resume import recovery_shape
        recovery_shape(c)
    if c.get('compiler_recovery'):
        from e037_continue import validate_recovery
        validate_recovery(c)
        if (EXP/'pilot-repair-lock.json').exists()and not c.get('pilot_recovery'):
            raise ValueError('Current compiler continuation must admit the prospective pilot repair')
    if c.get('pilot_recovery'):
        if not c.get('compiler_recovery')or c['pilot_recovery']!=dict(
                repair_lock=binding(EXP/'pilot-repair-lock.json'),reuse_lock=binding(EXP/'pilot-reuse-lock.json')):
            raise ValueError('Prospective native resource repair/reuse lock differs')
    return True


class DiskHistory(PreviousHistory):
    """Use the tested streamed monitor with E037's actual disk/growth envelope."""
    def sample(self):
        c = self.c; task = shutil.disk_usage(c['task_filesystem']); source = shutil.disk_usage(c['source_filesystem'])
        if os.stat(c['task_filesystem']).st_dev != c['initial_filesystem_device']: raise ValueError('Actual task device changed')
        row = dict(epoch=time.time(), task_used=task.used, task_free=task.free, source_free=source.free); self.record(row)
        if min(task.free, source.free) < c['limits']['reserve_bytes']: raise ValueError('Separate source/task reserve failed')
        if task.used - c['initial_filesystem_used_bytes'] > c['limits']['task_growth_bytes']:
            raise ValueError('Original-baseline taxonomy task-growth cap failed')
        return row


def status(c, value):
    """Publish a disposable compact progress pointer, never a completion proof."""
    q = urllib.request.Request('http://metadata.google.internal/computeMetadata/v1/instance/guest-attributes/e037-candidate/status',
        data=json.dumps(dict(value, root=c['root'], source=c['source_commit'], epoch=time.time())).encode(), method='PUT',
        headers={'Metadata-Flavor': 'Google', 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(q, timeout=3) as f: f.read(1024)
    except Exception as e: print('E037_STATUS_UNAVAILABLE', repr(e), flush=True)


def classifier_payload(root):
    """Unpack only the checksum-bound official Linux binary and small taxonomy TSVs."""
    lock = json.loads((ROOT / 'experiments/E035-confidence-taxonomy/reference-lock.json').read_text())
    root = Path(root); payload = root / 'payload'; task = root / 'task'; archive = payload / 'mmseqs-linux-avx2.tar.gz'
    if binding(archive) != {k: lock['Linux_archive'][k] for k in ['bytes', 'sha256']}:
        raise ValueError('Pinned Linux classifier archive differs')
    destination = task / 'classifier'; destination.mkdir()
    with tarfile.open(archive) as tar:
        seen = set()
        for m in tar:
            n = Path(m.name)
            if n.is_absolute() or '..' in n.parts or m.name in seen or not (m.isfile() or m.isdir()):
                raise ValueError('Unsafe classifier archive member')
            seen.add(m.name); path = destination / n
            if m.isdir(): path.mkdir(parents=True, exist_ok=True); continue
            path.parent.mkdir(parents=True, exist_ok=True)
            with tar.extractfile(m) as src, path.open('xb') as dst: shutil.copyfileobj(src, dst)
            path.chmod(m.mode & 0o755)
    binary = destination / 'mmseqs/bin/mmseqs'
    if not binary.is_file() or not os.access(binary, os.X_OK): raise ValueError('Native classifier binary missing')
    import gzip
    taxonomy = []
    for name, expected in lock['taxonomy_metadata'].items():
        source = payload / name
        if binding(source) != {k: expected[k] for k in ['bytes', 'sha256']}: raise ValueError('Pinned taxonomy source differs')
        target = task / name.removesuffix('.gz')
        with gzip.open(source, 'rb') as src, target.open('xb') as dst: shutil.copyfileobj(src, dst)
        taxonomy.append(target)
    write(root / 'gates/classifier-payload.json', dict(status='PASS', binary=binding(binary), archive=binding(archive),
          taxonomy={str(x): binding(x) for x in taxonomy}, whole_database_admitted=False))
    return binary, taxonomy


def evidence(c):
    """Snapshot closed controls and sources, excluding the packer's live logs."""
    from e034_phase import evidence as snapshot
    root = Path(c['root']); out = snapshot(root); source = out / 'source-repository'; source.mkdir()
    from e037_source import effective
    names = effective()
    for lock in [ROOT / 'experiments/E035-confidence-taxonomy/source-lock.json', EXP / 'source-lock.json']:
        names[str(lock.relative_to(ROOT))] = binding(lock)
    for name, expected in names.items():
        f = ROOT / name
        if binding(f) != expected: raise ValueError('Source drift before collection: ' + name)
        q = source / name; q.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(f, q)
    packet = ROOT.parent / 'experiments/e037/source-transports' / ('source-' + c['source_commit'] + '.bundle')
    if binding(packet) != c['financial']['source_transport']['bundle']: raise ValueError('Exact source transport changed')
    shutil.copyfile(packet, out / 'source.bundle')
    watchdog = out / 'watchdog'; watchdog.mkdir()
    for f in (root / 'watchdog').glob('*.py'): shutil.copyfile(f, watchdog / f.name)
    for f in (root / 'payload').iterdir():
        if not f.is_file() or f.is_symlink(): raise ValueError('Unexpected source payload member')
        if f.stat().st_size > 64 * 1024 ** 2: raise ValueError('Compact reference/classifier payload exceeds declared scope')
        if f.suffix == '.whl': shutil.copyfile(f, out / f.name)
        else:
            destination = out / 'payload' / f.name; destination.parent.mkdir(exist_ok=True); shutil.copyfile(f, destination)
    if c.get('recovery'):
        old = Path(c['recovery']['original_root']); prior = out / 'earlier-attempt'; prior.mkdir()
        for name in ['config.json', 'science-plan.json', 'host.json', 'release.json', 'started.json',
                     'completion.json', 'closed-delivery-tail.json', 'parent-exit.json', 'parent-exit-delivery.json',
                     'controlled-repair-request.json', 'parent-terminal-snapshot.log']:
            if (old / name).is_file(): shutil.copyfile(old / name, prior / name)
        for directory in ['logs', 'gates']:
            for f in (old / directory).rglob('*'):
                if f.is_file():
                    q = prior / directory / f.relative_to(old / directory); q.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(f, q)
        repair = json.loads((EXP / 'repair-lock.json').read_text()); before = out / 'source-before-repair'
        for name, change in repair['overrides'].items():
            raw = subprocess.check_output(['git', 'show', repair['parent_commit'] + ':' + name], cwd=ROOT)
            import hashlib
            if dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()) != change['before']:
                raise ValueError('Original operational source no longer recoverable')
            q = before / name; q.parent.mkdir(parents=True, exist_ok=True); q.write_bytes(raw)
    return out


def collect(c, result):
    """Retain complete new science and compact failed/native reference evidence."""
    from e035_collect import pack, verify, compact_classification
    root = Path(c['root']); task = Path(c['task_filesystem']); science = task / 'science'; science.mkdir(exist_ok=True)
    admissions = science / 'native-admissions'; admissions.mkdir()
    for label, source in [('full-tree-probe', task / 'full-tree-probe'), ('pilot', task / 'pilot'),
                          ('memory-tiny',task/'memory-tiny'),('tiny', task / 'tiny')]:
        if not source.exists(): continue
        for f in source.rglob('*'):
            if not f.is_file() or f.is_symlink() or '.snakemake' in f.parts: continue
            # Shape probes/tiny fixtures are reproducible. Preserve their real
            # outcome/worker stderr/config/exit records, not duplicate tensor banks.
            if f.suffix not in ['.json', '.log', '.tsv'] or f.stat().st_size > 64 * 1024 ** 2: continue
            q = admissions / label / f.relative_to(source); q.parent.mkdir(parents=True, exist_ok=True); os.link(f, q)
    for community in ['E009', 'oral']:
        source = task / 'classification' / community; target = science / 'classifications' / community
        if source.exists() and not target.exists(): compact_classification(source, target, allow_failure=True)
    # Reference/search inputs are public-source derivatives. Unique failed logs,
    # completed byte/member joins and acquisition receipts still return on failure.
    state = {}
    for f in task.rglob('*'):
        if not f.is_file() or f.is_symlink() or f.is_relative_to(science): continue
        relative = str(f.relative_to(task)); state[relative] = dict(bytes=f.stat().st_size,
            reason='Reconstructible pinned reference/query/runtime or engineering intermediate; compact science/logs retained separately')
    write(science / 'native-intermediate-inventory.json', state)
    compact = science / 'reference-state'; compact.mkdir()
    for directory in [task / 'database', task / 'sources']:
        if not directory.exists(): continue
        for f in directory.iterdir():
            if f.is_file() and (f.name.endswith(('.receipt.json', '.log', '.exit.json')) or f.name in
                    ['completed.json', 'lifecycle-completed.json', 'members.jsonl', 'database.json', 'tree.json',
                     'conversion-admission.json', 'createdb-member-admission.json', 'ordered-mapping-admission.json'] or f.name.startswith('release-')):
                q = compact / directory.name / f.name; q.parent.mkdir(parents=True, exist_ok=True); os.link(f, q)
    work = task / 'science-return'; work.mkdir(); exclusions = []
    for f in science.rglob('*'):
        if '.snakemake' in f.parts:
            if f.is_file(): exclusions.append(str(f.relative_to(science)))
            continue
        if f.is_symlink(): raise ValueError('New scientific return symlink refused')
        if f.is_file():
            q = work / f.relative_to(science); q.parent.mkdir(parents=True, exist_ok=True); os.link(f, q)
    write(work / 'scheduler-exclusions.json', dict(reason='Regenerable metadata; actual DAG logs and all exits retained', paths=exclusions))
    returned = task / 'return'; packed = pack(work, evidence(c), returned); verify(returned)
    files = [f for f in sorted(returned.rglob('*')) if f.is_file() and not any(x.startswith('stage-') for x in f.relative_to(returned).parts)]
    total = sum(f.stat().st_size for f in files)
    if total > c['limits']['aggregate_compressed_bytes']: raise ValueError('Complete return exceeds frozen cap; no omission fallback')
    deliveries = {str(f.relative_to(returned)): storage_upload(f, c['archive_prefix'] + 'comparison/' + str(f.relative_to(returned))) for f in files}
    result.update(collections=deliveries, collection_readback_verified=True, aggregate_export_bytes=total,
                  complete_science_members=len(packed['all_work_members']))


def run(path):
    """Hold for tested supervision, qualify natively, conditionally fit and deliver."""
    c = json.loads(Path(path).read_text()); validate_config(c); root = Path(c['root']); task = Path(c['task_filesystem'])
    p = json.loads(Path(c['plan']).read_text())
    # This import is intentionally delayed until the owned wheel is installed.
    sup = supervisor(); env = sup.isolated_env(4)
    env.update(NUMBA_NUM_THREADS='4', NUMBA_CACHE_DIR=str(task / 'numba-cache'), TMPDIR=str(task / 'tmp'),
               E034_HASH_CONFIG=str(root / 'tmp/hash-cli-config'), E037_RELEASE_FILE=str(root / 'release.json'))
    publish(dict(pid=os.getpid(), identity=identity(os.getpid()), epoch=time.time()), root / 'started.json')
    result = dict(status='FAILED', science_completed=False, stages=[], source=c['source_commit'], root=str(root))
    disk = None
    def command(label, argv, reserve=7200):
        remaining = c['review_deadline_epoch'] - time.time() - reserve
        if remaining < 10: raise TimeoutError('Original E037 clock exhausted')
        status(c, dict(status='RUNNING', stage=label))
        if (c.get('recovery') or c.get('compiler_recovery')) and label in ['owned-package-install', 'actual-native-tiny']:
            from e037_resume import reuse_stage
            if c.get('compiler_recovery'):
                from e037_continue import reuse_config
                record = reuse_stage(reuse_config(c), label)
            else: record = reuse_stage(c, label)
            result['stages'].append(dict(stage=label, status='REUSED_ACCEPTED_NOT_EXECUTED',
                  original_receipt=record['original_receipt'], resources=record['original_resources']))
            write(root / 'logs' / (label + '.reuse.json'), record); return record['original_resources']
        r = sup.supervise(list(map(str, argv)), root / 'logs' / (label + '.log'), remaining,
                          c['limits']['RSS_bytes'], env, sample_root=os.getpid())
        result['stages'].append(dict(stage=label, resources=r)); return r
    def python(args): return [c['python'], '-I', '-B', *args]
    try:
        while not (root / 'release.json').exists():
            if time.time() >= c['setup_deadline_epoch']: raise TimeoutError('Held setup deadline exhausted')
            time.sleep(.2)
        r = json.loads((root / 'release.json').read_text()); watch = json.loads((root / 'logs/watchdog-live-before-release.json').read_text())
        if r['config'] != binding(path) or r['plan'] != binding(c['plan']) or not r['watchdog_verified'] or not r['provider_STOP_verified'] or watch['decision'] != 'workflow alive':
            raise ValueError('Fresh boot/process/provider release differs')
        from e037_source import freeze
        freeze()
        if subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip() != c['source_commit'] or subprocess.check_output(['git', 'status', '--porcelain'], cwd=ROOT, text=True).strip():
            raise ValueError('Exact clean native source required')
        if c.get('recovery'):
            from e037_resume import verify_recovery
            verify_recovery(c)
        if c.get('compiler_recovery'):
            from e037_continue import verify_retained, reuse_config
            verify_retained(c)
        disk = DiskHistory(c); disk.start(); (task / 'tmp').mkdir(exist_ok=bool(c.get('recovery')))
        command('owned-package-install', [str(Path(c['base']) / 'bin/python'), '-I', '-B', ROOT / 'scripts/e033_install.py',
                '--base', c['base'], '--destination', Path(c['python']).parent.parent, '--wheel', c['wheel'], '--pysam-wheel',
                c['pysam_wheel'], '--lock', EXP / 'candidate-lock.json', '--output', root / 'gates/install.json'])
        command('complete-native-runtime', python([ROOT / 'scripts/e035_pool_runtime.py', '--base', c['base'], '--reference',
                c['reference'], '--candidate-lock', EXP / 'candidate-lock.json', '--pysam-wheel', c['pysam_wheel'], '--output', root / 'gates/runtime.json']))
        if c.get('recovery') or c.get('compiler_recovery'):
            from e037_resume import reused_classifier
            binary, taxonomy = reused_classifier(reuse_config(c) if c.get('compiler_recovery') else c)
        else: binary, taxonomy = classifier_payload(root)
        command('native-library-and-version', python([ROOT / 'scripts/e037_binary.py', '--binary', binary,
                '--output', root / 'gates/classifier-native.json']))
        command('unchanged-taxonomy-loss-contracts', python(['-m', 'unittest', 'discover', '-s',
                ROOT / 'tests/product', '-p', 'test_taxonomy.py', '-v']))
        command('actual-native-tiny', python([ROOT / 'scripts/e037_tiny.py', '--root', task / 'tiny', '--binary', binary,
                '--workflow-python', c['workflow_python']]))
        if c.get('recovery') or c.get('compiler_recovery'):
            tiny = Path(c['compiler_recovery']['original_root']) / 'task/tiny' if c.get('compiler_recovery') else task / 'tiny'
            command('actual-sparse-production-null', python([ROOT / 'scripts/e037_null_fixture.py', '--original-tiny',
                    tiny, '--output', task / 'tiny-production-null-repair']))
        if c.get('compiler_recovery') and not c.get('pilot_recovery'):
            command('actual-linux-ordered-compiler-tiny', python([ROOT / 'scripts/e037_compiler.py', '--action', 'tiny',
                '--binary', binary, '--original', tiny / 'reference-lifecycle/preserved', '--output', task / 'compiler-tiny']))
        if c.get('pilot_recovery'):
            command('actual-native-resource-and-query-readback-tiny',python([ROOT/'scripts/e037_memory_tiny.py',
                '--binary',binary,'--original',tiny,'--output',task/'memory-tiny']))
        command('original-inputs-before', python([ROOT / 'scripts/e037_native.py', '--plan', c['plan'], '--action', 'inputs', '--output', root / 'gates/inputs-before.json']))
        for kind in ['bootstrap', 'baseline']:
            original = Path(c['compiler_recovery']['original_root']) / 'task' if c.get('compiler_recovery') else task
            command('restore-' + kind, python([ROOT / 'scripts/e037_restore.py', '--kind', kind, '--output', original / ('original-' + kind)]))
        if c.get('pilot_recovery'):
            command('verify-passed-full-reference-probe-and-queries',python([ROOT/'scripts/e037_pilot_reuse.py','--config',path]))
            from e037_pilot_reuse import lock as pilot_lock
            l=pilot_lock()
            for label,key in [('full-reference-ordered-compiler','compiler_stage_exit'),('native-full-tree-loss-and-state','tree_stage_exit')]:
                result['stages'].append(dict(stage=label,status='REUSED_ACCEPTED_NOT_EXECUTED',
                    original_receipt=l[key],source_phase=l['passed_root']))
        elif c.get('compiler_recovery'):
            command('full-reference-ordered-compiler', python([ROOT / 'scripts/e037_compiler.py', '--action', 'compile',
                '--binary', binary, '--original', original / 'database', '--output', task / 'database']))
        else:
            ref = json.loads((ROOT / 'experiments/E035-confidence-taxonomy/reference-lock.json').read_text())
            source = task / 'sources/proteins.tar.gz'
            resume_args = []
            if c.get('recovery') and not source.with_name(source.name + '.receipt.json').exists():
                resume_args = ['--verified-prefix', source, '--prefix-receipt', root / 'gates/verified-source-prefix.json']
                source = task / 'sources/resumed-proteins.tar.gz'
            command('current-reference-source-and-reader', python([ROOT / 'scripts/e037_reference.py', 'gate',
                    '--output', root / 'gates/reference-source-current.json']))
            command('full-publisher-acquisition', python([ROOT / 'scripts/e037_reference.py', 'download', '--url', ref['proteins']['url'],
                    '--bytes', str(ref['proteins']['bytes']), '--md5', ref['proteins']['publisher_MD5'], '--output', source, *resume_args]))
            command('full-reference-build', python([ROOT / 'scripts/e037_reference.py', 'build', '--binary', binary, '--archive', source,
                    '--taxonomy', taxonomy[0], '--taxonomy', taxonomy[1], '--output', task / 'database']))
        if not c.get('pilot_recovery'):
            command('native-full-tree-loss-and-state', python([ROOT / 'scripts/e035_tree_probe.py', '--tree', task / 'database/tree.json', '--output', task / 'full-tree-probe']))
        for community in ['E009', 'oral']:
            e = p['units']['oral-noGLM' if community == 'oral' else 'E009-noGLM']
            extra=['--resource-repair']if c.get('pilot_recovery')else []
            if c.get('pilot_recovery')and community=='E009':extra+=['--reuse-createdb',Path(l['passed_task'])/'pilot/E009']
            command('full-database-pilot-' + community, python([ROOT / 'scripts/e037_classify.py', '--action', 'pilot', '--binary', binary,
                    '--database', task / 'database/database.json', '--fasta', e['fasta'], '--features', e['features'],
                    '--query-cache', task / 'query-cache' / community, '--output', task / 'pilot' / community,*extra]))
        command('whole-remainder-before-classification', python([ROOT / 'scripts/e037_native.py', '--plan', c['plan'], '--action', 'preliminary']))
        for community in ['E009', 'oral']:
            e = p['units']['oral-noGLM' if community == 'oral' else 'E009-noGLM']
            command('complete-classification-' + community, python([ROOT / 'scripts/e037_classify.py', '--action', 'classify', '--binary', binary,
                    '--database', task / 'database/database.json', '--fasta', e['fasta'], '--features', e['features'],
                    '--query-cache', task / 'query-cache' / community, '--output', task / 'classification' / community,
                    *(['--resource-repair']if c.get('pilot_recovery')else [])]))
        command('complete-reference-locus-context', python([ROOT / 'scripts/e037_collect.py', '--database', task / 'database',
                '--E009', task / 'classification/E009', '--oral', task / 'classification/oral', '--output', task / 'science/reference']))
        # Stage/verify compact raw ORF records before forecasting the full return.
        command('compact-classifier-evidence', python(['-c',
                "from pathlib import Path;import sys;sys.path.insert(0,str(Path(sys.argv[1])/'scripts'));from e035_collect import compact_classification;root=Path(sys.argv[2]);[(compact_classification(root/'classification'/c,root/'science/classifications'/c))for c in ['E009','oral']]",
                ROOT, task]))
        command('actual-view-cache-and-whole-schedule', python([ROOT / 'scripts/e037_native.py', '--plan', c['plan'], '--action', 'probe']))
        command('serial-three-mode-taxonomy-comparison', python([ROOT / 'scripts/e037_control.py', '--plan', c['plan'], '--workflow']))
        command('complete-native-results', python([ROOT / 'scripts/e037_native.py', '--plan', c['plan'], '--action', 'final']))
        result.update(status='SUCCESS', science_completed=True)
    except BaseException as error:
        result.update(status='FAILED', error=repr(error), traceback=traceback.format_exc()); print(result['traceback'], flush=True)
        known = {v['stage'] for v in result['stages']}
        for f in (root / 'logs').glob('*.exit.json'):
            name = f.name.removesuffix('.exit.json')
            if name not in known: result['stages'].append(dict(stage=name, resources=json.loads(f.read_text())))
    try:
        if (root / 'gates/inputs-before.json').exists():
            command('original-inputs-after', python([ROOT / 'scripts/e037_native.py', '--plan', c['plan'], '--action', 'inputs', '--output', root / 'gates/inputs-after.json']), reserve=3600)
            if json.loads((root / 'gates/inputs-before.json').read_text()) != json.loads((root / 'gates/inputs-after.json').read_text()):
                raise ValueError('Original accepted input changed')
        for kind in ['bootstrap', 'baseline']:
            original = Path(c['compiler_recovery']['original_root']) / 'task' if c.get('compiler_recovery') else task
            if (original / ('original-' + kind) / 'stream-admission.json').exists():
                command('verify-reused-' + kind, python([ROOT / 'scripts/e037_restore.py', '--kind', kind, '--output', original / ('original-' + kind)]), reserve=1800)
    except BaseException as error: result.update(status='FAILED', after_error=repr(error), after_traceback=traceback.format_exc())
    try:
        collect(c, result)
        if disk is not None:
            result['filesystem'] = disk.close()
            result['filesystem_delivery'] = storage_upload(root / 'logs/filesystem.jsonl', c['archive_prefix'] + 'filesystem.jsonl')
            if result['filesystem']['monitor_error'] is not None: result['status'] = 'FAILED'
        result['finished_epoch'] = time.time(); publish(result, root / 'completion.json')
        delivered = storage_upload(root / 'completion.json', c['archive_prefix'] + 'completion.json')
        tail = dict(status='PASS', completion=delivered, science_completed=result['science_completed'], epoch=time.time())
        publish(tail, root / 'closed-delivery-tail.json'); storage_upload(root / 'closed-delivery-tail.json', c['archive_prefix'] + 'closed-delivery-tail.json')
        status(c, dict(status=result['status'], science_completed=result['science_completed'], completion_delivery_verified=True))
        return 0 if result['status'] != 'FAILED' else 1
    except BaseException as error:
        detail = traceback.format_exc(); print('E037_FINAL_DELIVERY_FAILED', repr(error), detail, flush=True)
        failed = dict(status='FAILED_FINAL_DELIVERY', science_completed=result['science_completed'], error=repr(error),
                      traceback=detail, root=str(root), source=c['source_commit'], science_replayed=False,
                      evidence_retained_on_disk=True, finished_epoch=time.time())
        target = root / ('completion-failure-' + str(time.time_ns()) + '.json'); publish(failed, target)
        try: storage_upload(target, c['archive_prefix'] + target.name)
        except Exception as e: print('E037_FAILURE_RECEIPT_UPLOAD_FAILED', repr(e), flush=True)
        status(c, dict(status='FAILED_FINAL_DELIVERY', error=repr(error))); return 1


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--config', type=Path, required=True)
    raise SystemExit(run(p.parse_args().config))

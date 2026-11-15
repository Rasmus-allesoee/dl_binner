#!/usr/bin/env python3
"""Independently review E037's failed admission and verified evidence recovery.

No scoring, classifier, model, grouping or cloud operation is exposed. Original
science stays failed. Successful acquisition/conversion/protein creation are
reported separately from the missing taxonomy/classifier/fit contracts.
"""
import argparse
import ast
import gzip
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).absolute().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from e024_coverage import binding, write
from e037_source import effective


def require(condition, message):
    """Refuse a missing evidence contract independently of Python optimization."""
    if not condition: raise ValueError(message)


def failed_status(provider, parent, guest):
    """Keep stale RUNNING status distinct from a delivered actual OOM exit."""
    require(provider['status'] == 'TERMINATED', 'Independent shutdown missing')
    require(parent['systemd']['SERVICE_RESULT'] == 'oom-kill'
            and parent['systemd']['EXIT_CODE'] == 'killed'
            and parent['numeric_exit_code'] is None
            and parent['systemd_reports_success'] is False,
            'Actual native OOM/process failure is not proved')
    require(guest['stage'] == 'full-reference-build' and guest['status'] == 'RUNNING',
            'Expected last pre-failure guest pointer differs')
    return dict(status='FAILED_REFERENCE_ADMISSION', guest_pointer_stale=True,
                scientific_success=False, successful_numeric_exit_available=False)


def taxonomy_member_bindings(source):
    """Read the two inert dict constants without executing historical source."""
    syntax = ast.parse(Path(source).read_text())
    value = next(n.value for n in syntax.body if isinstance(n, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id == 'TAXONOMY_MEMBERS' for t in n.targets))
    require(isinstance(value, ast.List) and len(value.elts) == 2, 'Taxonomy source constant shape differs')
    rows = []
    for node in value.elts:
        require(isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id == 'dict' and not node.args
                and {k.arg for k in node.keywords} == {'bytes', 'sha256'},
                'Taxonomy source is not an inert binding constructor')
        rows.append({k.arg: ast.literal_eval(k.value) for k in node.keywords})
    return rows


def inspect(base, output):
    """Verify delivered bytes/source/setup/populations and explicitly withhold quality."""
    base, output = Path(base), Path(output); read = lambda p: json.loads(Path(p).read_text())
    ev = base / 'restored/evidence'; failed = ev / 'failed-attempt'
    provider = read(base / 'control/provider.json'); parent = read(base / 'parent-exit.json')
    guest = json.loads(read(base / 'control/guest.json')[0]['value'])
    state = failed_status(provider, parent, guest)
    require(parent['source'] == '08e73053794266577f30212b23b644b4bd71bb9b', 'Original execution source differs')
    integrity = read(base / 'integrity.json')
    require(integrity['every_member_verified'] and integrity['collection_completed']
            and not integrity['scientific_workflow_completed'], 'Archive/science status conflated')
    collection = read(base / 'collection-return/completion.json')
    require(collection['status'] == 'SUCCESS_COLLECTION_ONLY_ORIGINAL_SCIENCE_FAILED'
            and collection['science_completed'] is False and collection['science_replayed'] is False
            and all(x['readback_verified'] for x in collection['delivery'].values()),
            'Bounded collection delivery incomplete')
    watch = read(base / 'watchdog-exit.json'); cfg = read(failed / 'config.json')
    armed = read(failed / 'logs/supervision.json')
    require(binding(failed / 'config.json') == parent['config']
            and watch['shutdown'] and watch['decision'] == 'workflow exited'
            and watch['boot_id'] == armed['boot_id'] == parent['boot_id']
            and watch['expected_process'] == armed['process'] == parent['started']['identity']
            and watch['observed_process'] is None, 'Original boot/process shutdown differs')
    require(cfg['vm_start_epoch'] == 1794670128.532 and cfg['review_deadline_epoch'] == 1794929328.532
            and cfg['provider_deadline_epoch'] <= 1794930228.532, 'Original clock changed')
    source = ev / 'source-repository'; names = effective()
    for name, expected in names.items():
        require(binding(source / name) == expected, 'Historical native source differs: ' + name)
    candidate = read(ROOT / 'experiments/E037-native-taxonomy/candidate-lock.json')
    runtime = read(failed / 'gates/runtime.json')
    require(runtime['status'] == 'PASS_COMPLETE_READONLY_BASE_AND_NEW_OWNED_PACKAGE'
            and len(runtime['distributions']) == 42 and runtime['python'].startswith('3.10.15')
            and runtime['package_files'] == candidate['package_files']
            and runtime['actual_installed_console_help'], 'Passed native runtime differs')
    exits = {p.stem.removesuffix('.exit'): read(p) for p in (failed / 'logs').glob('*.exit.json')}
    expected_stages = {'complete-native-runtime', 'native-library-and-version', 'unchanged-taxonomy-loss-contracts',
                       'actual-sparse-production-null', 'original-inputs-before', 'restore-bootstrap',
                       'restore-baseline', 'current-reference-source-and-reader', 'full-publisher-acquisition'}
    require(set(exits) == expected_stages and all(v['exit_code'] == 0 and not v['stop_reason'] for v in exits.values()),
            'Actual completed setup exit axis differs')
    reused = {p.name: read(p) for p in (failed / 'logs').glob('*.reuse.json')}
    require(set(reused) == {'owned-package-install.reuse.json', 'actual-native-tiny.reuse.json'}
            and all(v['status'] == 'REUSED_ACCEPTED_NOT_EXECUTED' and not v['accepted_science_replayed'] for v in reused.values()),
            'Passed setup was not verified reuse')
    conversion = read(ev / 'database/conversion-admission.json')
    createdb = read(ev / 'database/createdb-member-admission.json')
    native_exit = read(ev / 'database/createdb.exit.json')
    acquisition = read(ev / 'task-metadata/sources/resumed-proteins.tar.gz.receipt.json')
    require(acquisition['status'] == 'PASS' and acquisition['md5'] == '49fffb75d1d142ec669d964690c2ab6b'
            and acquisition['binding'] == conversion['archive']
            and acquisition['binding']['bytes'] == 71733563809, 'Complete publisher source differs')
    require(conversion['status'] == createdb['status'] == 'PASS'
            and conversion['proteins'] == createdb['proteins'] == 333384550
            and conversion['genomes'] == 113104 and native_exit['exit_code'] == 0
            and binding(ev / 'database/createdb.exit.json') == createdb['command'],
            'Independent completed conversion/createdb target missing')
    for n in ['members.jsonl', 'tree.json']:
        require(binding(ev / 'database' / n) == conversion['joins'][n], 'Reference metadata changed')
    accessions = set(); proteins = 0; member_count = 0
    with (ev / 'database/members.jsonl').open() as f:
        for line in f:
            row = json.loads(line); member_count += 1
            require(row['protein'] and row['proteins'] > 0 and row['accession'] not in accessions,
                    'Reference member/accession population differs')
            accessions.add(row['accession']); proteins += row['proteins']
    require(len(accessions) == member_count == 113104 and proteins == 333384550, 'Full source population missing')
    found = set(); taxonomy_hashes = {}
    for name in ['bac120_taxonomy_r220.tsv.gz', 'ar53_taxonomy_r220.tsv.gz']:
        p = failed / 'payload' / name; h = hashlib.sha256(); count = 0
        with gzip.open(p, 'rb') as f:
            for raw in f:
                h.update(raw); count += len(raw)
                accession = raw.split(b'\t', 1)[0].decode('ascii')
                if accession in accessions: found.add(accession)
        taxonomy_hashes[name] = dict(bytes=count, sha256=h.hexdigest())
    # Read the constant from independently verified historical source without
    # importing a model, numerical runtime or the current working product.
    TAXONOMY_MEMBERS = taxonomy_member_bindings(source / 'src/dl_binner/taxonomy/database.py')
    require(set(found) == accessions and sorted(taxonomy_hashes.values(), key=lambda x:x['sha256'])
            == sorted(TAXONOMY_MEMBERS, key=lambda x:x['sha256']), 'Original R220 genome/taxonomy joins differ')
    kernel = (ev / 'previous-kernel-memory.log').read_text()
    require('Killed process 26653 (awk)' in kernel and 'CONSTRAINT_MEMCG' in kernel,
            'Actual OOM process attribution unavailable')
    preflight = read(base / 'collection-return/preflight.json')
    members = {r['name']: r for r in preflight['database_members']}
    require(members['target_mapping']['bytes'] == 0, 'Failed mapping is no longer the retained empty partial')
    require(not (ev / 'database/completed.json').exists()
            and not (ev / 'database/createtaxdb.exit.json').exists(), 'Do not infer an absent native exit')
    state.update(phase='recover-20261114T162148Z-08e7305', original_science_completed=False,
                 scientific_R95=None, scientific_T90=None, scientific_criteria='NOT_APPLIED_MISSING_CONTRACT',
                 community_classification_started=False, community_fit_started=False,
                 original_after_checks_available=False, source_members_verified=len(names),
                 complete_runtime_verified=True, actual_setup_zero_exits={k:0 for k in exits},
                 reused_not_reexecuted=list(reused), full_publisher_source=acquisition['binding'],
                 full_reference_members=member_count, full_reference_genomes=len(accessions),
                 full_reference_proteins=proteins, reference_taxonomy_joins_verified=True,
                 converted_FASTA=conversion['converted'], native_createdb_exit=native_exit,
                 native_createdb_members_proved_before_failed_taxonomy=createdb['target'],
                 native_createdb_bytes_require_fresh_full_hash_before_future_reuse=True,
                 taxonomy_mapping_state='FAILED_ZERO_BYTE_PARTIAL', taxonomy_native_exit_available=False,
                 actual_OOM_process='awk PID 26653', kernel_anon_RSS_KiB=50070920,
                 archive_integrity=integrity, original_shutdown_verified=True,
                 no_original_or_new_biological_scores_computed=True,
                 reference_cache_retained_for_repair=True, evidence_archives_do_not_back_up_bulk=True)
    write(output, state); return state


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--base',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    print(inspect(a.base,a.output)['status'])

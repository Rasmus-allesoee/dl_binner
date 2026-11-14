#!/usr/bin/env python3
"""Actual native build/classifier/cache/three-mode/dispatch/export/null contracts.

Inputs are owned engineering DNA, synthetic reference organisms/marker calls and
NumericExtractor GLM vectors. No community inference or biological score occurs.
An existing sealed tiny E031 state may be reused locally; Linux owns a new fixture.
"""
import argparse
import gzip
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile

import dl_binner as _owned_product
ROOT = Path(__file__).absolute().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from e024_coverage import binding, write


def reference_fixture(original, binary, root):
    """Exercise the exact serial nested-gzip converter and native DB boundaries."""
    from e035_fixture import reference
    from e037_reference import build
    p = json.loads((Path(original) / 'plan.json').read_text()); root = Path(root); root.mkdir()
    reference(binary, p['units']['E009-noGLM']['fasta'], root / 'prototype')
    proteins = (root / 'prototype/proteins.faa').read_text().split('>')[1:81]
    if len(proteins) < 80: raise ValueError('Engineering source needs 80 actual translated proteins')
    taxonomy = root / 'taxonomy.tsv'
    taxonomy.write_text('GB_GCA_000000001.1\td__Fixture;p__P;c__C;o__O;f__F;g__G;s__a\nGB_GCA_000000002.1\td__Fixture;p__P;c__C;o__O;f__F;g__H;s__b\n')
    def archive(path):
        with tarfile.open(path, 'w:gz') as t:
            for i in range(2):
                data = gzip.compress(('>' + '>'.join(proteins[i * 40:(i + 1) * 40])).encode(), mtime=0)
                m = tarfile.TarInfo('gtdb/GCA_00000000' + str(i + 1) + '.1_protein.faa.gz'); m.size = len(data)
                t.addfile(m, io.BytesIO(data))
    left, right = root / 'preserved.tar.gz', root / 'serial.tar.gz'; archive(left)
    right.write_bytes(left.read_bytes())
    before = binding(right)
    build(binary, left, [taxonomy], root / 'preserved', True, serial_cleanup=False)
    build(binary, right, [taxonomy], root / 'serial', True, serial_cleanup=True)
    if right.exists() or (root / 'serial/proteins.faa').exists() or binding(left) != before:
        raise ValueError('Serial release altered preserved source or left a live bulk input')
    left_db = json.loads((root / 'preserved/database.json').read_text())
    right_db = json.loads((root / 'serial/database.json').read_text())
    # Native target.source declares its actual input filename, so distinct output
    # locations intentionally differ there. All numerical target/hierarchy bytes
    # and the complete independent accession/protein joins must match exactly.
    for n in set(left_db['files']) - {'target.source'}:
        if left_db['files'][n] != right_db['files'][n]: raise ValueError('Serial lifecycle changed native DB bytes: ' + n)
    for n in ['mapping.tsv', 'reference-sources.tsv', 'members.jsonl', 'tree.json']:
        if binding(root / 'preserved' / n) != binding(root / 'serial' / n): raise ValueError('Serial lifecycle changed full reference joins')
    write(root / 'completed.json', dict(status='PASS_ACTUAL_NATIVE_SERIAL_LIFECYCLE',
          identical_native_scientific_members=True, archive_release=True, fasta_release=True,
          original_converter_and_commands_unchanged=True, reference_genomes=2, proteins=80,
          synthetic_reference=True, community_accessed=False))
    return root / 'serial/database.json'


def synthetic_null(classification, features, output):
    """Create explicit generated no-hit counters, not a claimed native no-hit result."""
    from dl_binner.taxonomy.annotations import prepare
    from dl_binner.taxonomy.normalization import complete
    source, output = Path(classification), Path(output); output.mkdir()
    query = json.loads((source / 'query/index.json').read_text())
    raw = output / 'null.tsv'
    native_counts = {f[0]: int(f[4]) for f in (line.split('\t') for line in (source / 'taxonomy.tsv').read_text().splitlines())}
    raw.write_text(''.join(r['query'] + '\t0\tno rank\tunclassified\t' + str(native_counts[r['query']]) + '\t0\t0\t0\n'
                           for r in query['rows'] if r['query'] in native_counts))
    reducers = sorted({p.resolve() for p in (source / 'tmp').glob('*/orfs_h_swapped.index')})
    if len(reducers) != 1: raise ValueError('Actual native reducer unavailable')
    complete(raw, source / 'query/index.json', source / 'queryDB.lookup', reducers[0], output / 'complete.tsv')
    provenance = json.loads((source / 'provenance.json').read_text())
    provenance['zero_ORF_completion'] = binding(output / 'complete.completion.json'); write(output / 'provenance.json', provenance)
    return prepare(output / 'complete.tsv', source / 'query/index.json', source / 'annotations/tree.json', features,
                   output / 'provenance.json', output / 'annotations', output / 'complete.completion.json')


def run(root, binary, workflow_python, original=None):
    """Verify actual consumers, preclosed caches, serial no-op and strict return."""
    from e037_control import UNITS, STAGES, stage, workflow, verify_dispatch, available
    from e035_tiny import prepare
    from e024_control import verify_seal
    root = Path(root).absolute(); root.mkdir(parents=True, exist_ok=False)
    if original is None:
        original = root / 'ancestry'
        argv = [sys.executable, '-I', '-B', str(ROOT / 'scripts/e031_tiny.py'), '--root', str(original),
                '--workflow-python', str(workflow_python), '--comparison', 'learning']
        with (root / 'ancestry.log').open('x') as log: subprocess.run(argv, stdout=log, stderr=subprocess.STDOUT, check=True)
    original = Path(original).absolute()
    db = reference_fixture(original, binary, root / 'reference-lifecycle')
    current = root / 'candidate'
    plan = prepare(original, binary, current, workflow_python, reference_path=db)
    plan.update(kind='E037 native E035 taxonomy', worker=str(ROOT / 'scripts/e037_control.py'),
                snakefile=str(ROOT / 'experiments/E037-native-taxonomy/Snakefile'), baseline_cache=str(root / 'baseline'))
    path = current / 'plan.json'; path.write_text(json.dumps(plan, indent=2) + '\n')
    from e037_classify import classify
    e = plan['units']['E009-noGLM']
    classify(binary, db, e['fasta'], e['features'], root / 'query-cache', root / 'query-reuse-native', engineering=True)
    if binding(root / 'query-cache/index.json') != binding(current / 'classification/query/index.json'):
        raise ValueError('Actual query reuse changed the opaque full axis')
    stage(path, 'barrier', engineering=True)
    for u in UNITS: stage(path, 'view-cache', u, engineering=True)
    argv = [sys.executable, '-I', '-B', plan['worker'], '--plan', str(path), '--engineering', '--workflow']
    for name in ['first', 'resume']:
        before = {str(p.relative_to(current / 'work')): binding(p) for p in (current / 'work').rglob('*') if p.is_file() and '.snakemake' not in p.parts}
        with (current / (name + '.log')).open('x') as log: r = subprocess.run(argv, stdout=log, stderr=subprocess.STDOUT)
        write(current / (name + '.exit.json'), dict(argv=argv, exit_code=r.returncode))
        if r.returncode: raise RuntimeError('Actual E037 tiny DAG failed: ' + str(current / (name + '.log')))
        if name == 'resume' and (any(binding(current / 'work' / n) != b for n, b in before.items()) or 'Nothing to be done' not in (current / 'resume.log').read_text()):
            raise ValueError('Verified no-op replayed accepted tiny science')
    events = []; active = False
    for line in (current / 'first.log').read_text().splitlines():
        if line.startswith('localrule ') and not line.startswith('localrule all:'):
            if active: raise ValueError('Independent tiny stages overlapped')
            active = True; events.append(line.split()[1].rstrip(':'))
        if 'Finished jobid:' in line: active = False
    if len(events) != 31 or set(events) != {'dispatch'} or verify_dispatch(plan) != 31:
        raise ValueError('Precompleted caches severed full serial chain')
    for u in UNITS:
        for s in STAGES: verify_seal(current / 'work' / u / s)
        r = json.loads((current / 'work' / u / 'student/result/completed.json').read_text())
        if len(r['history']) != 20 or not r['exact_reload'] or not r['exact_reference_free_fallback']:
            raise ValueError('Actual tiny adapter/reload/fallback contract differs')
    finish(root)


def finish(root):
    """Close repaired null/collection contracts without repeating verified tiny fits."""
    from e037_control import UNITS, STAGES, stage, available, verify_dispatch
    from e024_control import verify_seal
    root = Path(root).absolute(); current = root / 'candidate'
    plan = json.loads((current / 'plan.json').read_text())
    if verify_dispatch(plan) != 31: raise ValueError('Completed independent three-mode tiny prefix required')
    for u in UNITS:
        for s in STAGES: verify_seal(current / 'work' / u / s)
        r = json.loads((current / 'work' / u / 'student/result/completed.json').read_text())
        if len(r['history']) != 20 or not r['exact_reload']: raise ValueError('Completed tiny science cannot be reused')
    original = Path(plan['units'][UNITS[0]]['checkpoint']).parents[4]
    # A wholly unannotated community is a genuine no-fit/no-construction path.
    # Construct an actual fixed-intrinsic E032 engineering baseline. The null
    # path cannot quietly reuse partitions made from changed adapter vectors.
    from e036_test_fixture import baseline
    original_plan = json.loads((original / 'plan.json').read_text())
    source_entry = original_plan['units']['oral-noGLM']
    source_root = original / 'work/oral-noGLM'
    if not (root / 'baseline').exists():
        baseline(root / 'baseline', dict(features=Path(source_entry['features']),
                 embeddings=source_root / 'embed/embeddings.npz', graph=source_root / 'graph/result/graph.npz',
                 fasta=Path(source_entry['fasta'])), Path(source_entry['marker_evidence']), original)
    elif json.loads((root / 'baseline/work/oral-noGLM/audit/proof.json').read_text())['status'] != 'PASS':
        raise ValueError('Existing tiny fixed-vector baseline is not closed; no recopy fallback')
    attempt = 1
    while (root / ('null-' + str(attempt))).exists(): attempt += 1
    null = root / ('null-' + str(attempt)); null.mkdir(); p = dict(plan, work=str(null / 'work'), baseline_cache=str(root / 'baseline'))
    p['units'] = {u: dict(e) for u, e in plan['units'].items()}
    u = 'oral-noGLM'; e = p['units'][u]
    synthetic_null(current / 'classification', e['features'], null / 'mocked-no-hit')
    e['annotations'] = str(null / 'mocked-no-hit/annotations')
    np = null / 'plan.json'; write(np, p)
    stage(np, 'barrier', engineering=True)
    if available(p, u): raise ValueError('Mocked zero-evidence mode was treated as annotated')
    for s in STAGES: stage(np, s, u, engineering=True)
    for s in STAGES: verify_seal(null / 'work' / u / s)
    original_export = {str(f.relative_to(root / 'baseline/work' / u / 'select/result')): binding(f)
                       for f in (root / 'baseline/work' / u / 'select/result').rglob('*') if f.is_file()}
    null_export = {str(f.relative_to(null / 'work' / u / 'select/result')): binding(f)
                   for f in (null / 'work' / u / 'select/result').rglob('*') if f.is_file()}
    if original_export != null_export or (null / 'work' / u / 'student/result/checkpoint.pt').exists():
        raise ValueError('Zero annotation fallback replayed a fit or altered exported DNA')
    from e035_collect import pack, verify, restore, compact_classification
    work = root / 'return-work'; work.mkdir()
    for f in (current / 'work').rglob('*'):
        if f.is_file() and '.snakemake' not in f.parts:
            q = work / f.relative_to(current / 'work'); q.parent.mkdir(parents=True, exist_ok=True); os.link(f, q)
    compact_classification(current / 'classification', work / 'classifications/E009')
    compact_classification(current / 'classification', work / 'classifications/oral')
    from e037_collect import reference_context
    reference_context(root / 'reference-lifecycle/serial', {'E009': current / 'classification'}, work / 'reference')
    evidence = root / 'evidence'; evidence.mkdir(); write(evidence / 'scope.json', dict(engineering=True))
    returned = pack(work, evidence, root / 'return'); verify(root / 'return'); restore(root / 'return', root / 'restored')
    reader_contract(root)
    write(root / 'completed.json', dict(status='PASS_ACTUAL_TINY_CONSUMERS', scientific_dispatches=31,
          precompleted_view_caches=3, actual_three_mode_fits=3, epochs=20, exact_reload=True,
          no_op_resume=True, no_overlap=True, actual_MMseqs2_classifier_and_serial_builder=True,
          zero_annotation_whole_mode_no_fit=True, complete_exports_and_archives=True,
          retained_members=len(returned['all_work_members']),
          actual='native reader/classifier/loss/gradient/cache/train/reload/graph/refinement/export/collector',
          synthetic='owned reference organisms, engineering DNA/markers, NumericExtractor GLM and explicit null counters',
          community_science_or_score=False))


def reader_contract(root):
    """Test the actual archived scientific consumer, with explicit fixture admission."""
    import shutil
    from e037_review import contract
    root = Path(root).absolute(); base = root / 'reader-admission-fixture'; base.mkdir()
    shutil.copyfile(root / 'return/inventory.json', base / 'inventory.json')
    write(base / 'admission.json', dict(provider_status='TERMINATED', archive_and_every_member_verified=True,
          cost_and_retention_admitted=True, workflow_completed=True, exact_source_schedule_axes_verified=True,
          fixture_only=True, live_provider_or_billing_observed=False))
    plan = json.loads((root / 'candidate/plan.json').read_text()); proofs = {}
    for u, e in plan['units'].items():
        proofs[u] = contract(base, root / 'restored', u, 'student', e['features'], 'learning', engineering=True)[-1]
    write(root / 'reader-contract.json', dict(status='PASS_ACTUAL_ARCHIVE_TO_SCIENCE_READER',
          units=proofs, scores_computed=False, simulated_external_admission=True))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for n in ['root', 'binary', 'workflow-python']: p.add_argument('--' + n, type=Path, required=True)
    p.add_argument('--original', type=Path); p.add_argument('--finish-existing', action='store_true'); a = p.parse_args()
    if a.finish_existing: finish(a.root)
    else: run(a.root, a.binary, a.workflow_python, a.original)

#!/usr/bin/env python3
"""Exercise the indexed provider through an installed, synthetic E009-GLM-shaped DAG."""
import argparse
import json
import os
from pathlib import Path
import sys
import time

from dl_binner.context.tokens import binding
from dl_binner.io import read_fasta, write_json
from dl_binner.taxonomy.annotations import query_fasta, read
from dl_binner.taxonomy.metabuli import query_axis, seal_annotations

sys.path.insert(0, str(Path(__file__).absolute().parent))

from e024_control import verify_seal
from e035_collect import pack, restore, verify
from e035_review import contract
from e038_compare import STAGES, UNIT, workflow
from e038_metabuli import raw_cache
from e038_metabuli_reference import time_left, seal


def qualify_fixture(binary, retained_tiny, workflow_python, output):
    """Run a real small indexed classifier, new adapter fit and full return reader."""
    tests = Path(__file__).absolute().parents[1] / 'tests'
    sys.path.insert(0, str(tests))
    from test_e038_metabuli import synthetic_reference
    source = json.loads(Path(retained_tiny).read_text())['units'][UNIT]
    out = Path(output).absolute()
    out.mkdir(parents=True, exist_ok=False)
    end = time.time() + 300
    fasta, features = source['fasta'], source['features']
    verify_seal(Path(source['checkpoint']).parent.parent)
    verify_seal(Path(source['embeddings']).parent)
    original = {str(f): binding(f) for f in [Path(source['checkpoint']), Path(source['embeddings']),
                Path(source['features']), Path(source['views']), Path(source['fasta']),
                Path(source['marker_evidence'])]}
    dna = [seq for _, seq in read_fasta(fasta)]
    db, _ = synthetic_reference(out / 'reference', binary, inserts=dna[:len(dna) // 2])
    admission = out / 'dbproof'
    seal(binary, db, admission, end)
    query_fasta(fasta, features, out / 'query')
    index_path = out / 'query/index.json'
    fasta, index, _, _ = query_axis(index_path, features)
    raw, c = raw_cache(binary, db, admission / 'database.json', fasta, index, out / 'cache', end, True)
    annotations = out / 'work/classifications/E009/annotations'
    seal_annotations(raw, index_path, features, admission / 'taxonomyDB', c, annotations, True)
    os.link(raw, annotations.parent / 'raw.tsv')
    os.link(index_path, annotations.parent / 'query-index.json')
    arrays, _, _ = read(annotations, features)
    if not (arrays['confidence'] > 0).any() or not (arrays['confidence'] == 0).any():
        raise ValueError('Fixture must exercise residual and exact intrinsic paths')
    plan = out / 'plan.json'
    p = dict(kind='E038 matched E009 GLM taxonomy', engineering=True,
             units={UNIT: dict(source, annotations=str(annotations))}, work=str(out / 'work'),
             python=sys.executable, workflow_python=str(Path(workflow_python).absolute()))
    write_json(plan, p)
    time_left(end)
    workflow(plan, True)
    time_left(end)
    work = out / 'work'
    paths = [work / 'barrier', *(work / UNIT / s for s in STAGES[1:])]
    before = {str(path): binding(path / 'done.json') for path in paths if verify_seal(path)}
    workflow(plan, True)
    if any(binding(Path(path) / 'done.json') != b for path, b in before.items()):
        raise ValueError('Verified resumption changed an accepted tiny stage')
    evidence = out / 'evidence'
    evidence.mkdir()
    write_json(evidence / 'native.json', dict(status='PASS', raw=binding(raw),
               database=binding(admission / 'database.json'), frozen_inputs=original,
               engineering=True, no_live_cloud_or_scores=True))
    archive = out / 'return'
    pack(work, evidence, archive)
    returned = verify(archive)
    restored = restore(archive, out / 'restored')
    write_json(archive / 'admission.json', dict(provider_status='TERMINATED',
               archive_and_every_member_verified=True, cost_and_retention_admitted=True,
               workflow_completed=True, exact_source_schedule_axes_verified=True,
               fixture_only=True, live_provider_or_billing_observed=False))
    result = contract(archive, restored, UNIT, 'student', features, 'learning', engineering=True)
    if any(binding(path) != b for path, b in original.items()):
        raise ValueError('Old engineering inputs changed')
    write_json(out / 'completed.json', dict(status='PASS', provider_cache_key=c,
               native_raw=binding(raw), annotation_states={str(s): int((arrays['states'] == s).sum())
                                                            for s in set(arrays['states'])},
               verified_stages=len(before), restored_archive=returned, reader=result[-1],
               actual_native_metabuli=True, exact_E031_reload=True, no_E031_refit=True,
               no_truth_or_scoring=True, synthetic_GLM_and_markers=True,
               remaining_engineering_seconds=time_left(end)))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    for n in ['binary', 'retained-tiny', 'workflow-python', 'output']:
        ap.add_argument('--' + n, type=Path, required=True)
    a = ap.parse_args()
    qualify_fixture(a.binary, a.retained_tiny, a.workflow_python, a.output)

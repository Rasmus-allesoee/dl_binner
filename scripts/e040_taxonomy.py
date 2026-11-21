#!/usr/bin/env python3
"""Transfer the frozen E038 policy to the full E031 ten-depth/no-GLM Oral mode."""
import argparse
import json
import shutil
from pathlib import Path
import sys
import time

# Preserve the installed E038 product before legacy imports add the checkout.
import dl_binner as _owned_product

sys.path.insert(0, str(Path(__file__).absolute().parent))
from e024_coverage import binding, write
from e024_control import verify_seal
from e038_compare import freeze
from e040_scope import EXP, GIB, MOUNT, OLD, RESERVE, oral_inputs, read

UNIT = 'oral-noGLM'
STAGES = ('barrier', 'view-cache', 'student', 'student-embed', 'student-graph',
          'retrieve', 'forest', 'construct', 'e023', 'select', 'audit')
BOOTSTRAP = MOUNT / 'original-bootstrap'
CACHE = MOUNT / 'e039/reassign-20261120T202726Z-4a35fff'
RETAINED = MOUNT / 'e038/indexed-20261120T092502Z-f2fd878'
SETUP = MOUNT / 'e038/indexed-20261119T172917Z-2a4ee16'
PILOT = MOUNT / 'e038/indexed-20261119T224034Z-8e20311'
PYTHON = SETUP / 'env/bin/python'
BINARY = SETUP / 'metabuli'
REFERENCE = PILOT / 'reference/index'
DATABASE = PILOT / 'reference/admission/database.json'
LOADER = MOUNT / 'e038/indexed-20261119T174507Z-859ee03/metabuli-libs/usr/lib/x86_64-linux-gnu'
ORIGINAL = EXP.parent / 'E035-confidence-taxonomy/reuse-lock.json'
TARGET_AXIS = (1_286_547, 1_669_981_123, 508_763)
SAMPLE_ROWS = 131_072
BACKEND_SECONDS = 3 * 3600
PREPARE_VIEWS_SECONDS = 30 * 60


def claim(root):
    """Bind the admitted old owned runtime/library/index and consumed classifier source."""
    from e035_control import product_scope
    from e038_metabuli_reference import verify
    product_scope()
    source = freeze()
    closed = read(OLD / 'completed-observed.json')
    verified = read(OLD / 'qualified-observed.json')['native_reuse']
    runtime = RETAINED / 'gates/runtime.json'
    if binding(runtime) != closed['owned_runtime_record'] or Path(sys.executable) != PYTHON:
        raise ValueError('Closed E038 native runtime differs')
    from importlib import metadata
    import re
    observed = read(runtime)
    distributions = {re.sub(r'[-_.]+', '-', d.metadata['Name'].lower()): d.version
                     for d in metadata.distributions()}
    code = Path(_owned_product.__file__).parent
    if (str(Path(sys.prefix)) != observed['prefix'] or distributions != observed['distributions']
            or any(binding(code / name) != b for name, b in observed['package_files'].items())):
        raise ValueError('Retained E038 installed source or numerical inventory differs')
    if str(PILOT) != verified['root'] or binding(DATABASE) != verified['files']['reference/admission/database.json']:
        raise ValueError('Retained Metabuli admission differs from the verified E038 full index')
    loader = RETAINED / 'metabuli-libs/completed.json'
    expected_loader = read(loader)
    from e038_native import linker
    linked = root / 'loader'
    linker(BINARY, LOADER.parents[3] / 'payload', linked, LOADER.parents[2])
    actual = read(linked / 'completed.json')
    if actual != expected_loader:
        raise ValueError('Resolved current native provider differs from the E038 receipt')
    reference = verify(BINARY, REFERENCE, DATABASE)
    if reference['synthetic_reference']:
        raise ValueError('Native Oral qualification requires the real original index')
    result = dict(status='PASS', source=source, runtime=binding(runtime),
                  loader=binding(linked / 'completed.json'), database=binding(DATABASE),
                  fully_rehashed_index=True, reference_scope='unchanged E038 index',
                  no_reinstall_recopy_or_acquisition=True)
    write(root / 'retained-runtime.json', result)
    return result


def plan(root, engineering=False, override=None):
    """Use a fixed plan with retained full axes; small fixtures use a separate scope."""
    if engineering:
        p = read(override)
        if not p['engineering'] or set(p['units']) != {UNIT}:
            raise ValueError('Foreign tiny fixture')
        return p
    return dict(kind='E040 Oral E038 matched taxonomy', engineering=False,
                work=str(root / 'work'), units={UNIT: oral_inputs(BOOTSTRAP, root / 'parent/annotations')})


def original_inputs(root, path):
    """Verify fixed E031 archive companions, original input bytes and E032 anchor."""
    from e037_native import original_inputs as verify
    from e039_cached import archive_record, verify_restore
    bootstrap = BOOTSTRAP / 'stream-admission.json'
    receipt, expected = read(bootstrap), archive_record('bootstrap')
    if (receipt['status'] != 'PASS' or receipt['archive'] != expected['binding']
            or receipt['generation'] != expected['generation'] or not receipt['every_member_verified']
            or receipt['omitted_work_members'] or binding(BOOTSTRAP / 'inventory.json') != expected['inventory']):
        raise ValueError('Exact previously verified E037 restore of E031 required')
    verdict = dict(bootstrap=binding(bootstrap), baseline=verify_restore('baseline', CACHE / 'baseline'))
    p = root / 'plan.json'
    if read(p) != plan(root):
        raise ValueError('Oral taxonomy plan changed')
    u = read(p)['units'][UNIT]
    for key in ('checkpoint', 'embeddings'):
        state = Path(u[key])
        for f in (state, state.with_suffix('.json')):
            if binding(f) != receipt['restored_members'][f.relative_to(BOOTSTRAP).as_posix()]:
                raise ValueError('Original E031 mode companion differs: ' + key)
    external = verify(p, path.with_suffix('.external.json'))
    value = dict(status='PASS', plan=binding(p), external=external, restored=verdict,
                 checkpoint=binding(u['checkpoint']), embeddings=binding(u['embeddings']),
                 baseline=binding(CACHE / 'baseline/work/oral-noGLM/select/result/completed.json'),
                 no_GLM_anywhere=True, truth_accessed=False)
    write(path, value)
    return value


def early_schedule(estimate, tree, deadline, count=TARGET_AXIS[2]):
    """Reserve native update, retrieval, annotations and collection inside one clock."""
    e = read(OLD / 'completed-observed.json')
    e009_native = e['actual_adapter_seconds']
    if not isinstance(e009_native, (int, float)):
        e009_native = 1_094.68
    batches = (count + 255) // 256
    # The full-tree case uses five views and a maximally crowded sibling group.
    # Its 2x allowance is also checked against 3x the observed full E009 fit
    # scaled by the number of parent slots. Re-evaluate with actual view counts.
    fit = max(2 * batches * 20 * tree['mean_update_seconds'],
              3 * e009_native * count / 89_041)
    annotation = estimate['full_annotation_guard_seconds'] + 1800
    needed = fit + annotation + PREPARE_VIEWS_SECONDS + BACKEND_SECONDS + 1800
    return dict(status='PASS' if needed < deadline - time.time() else 'REFUSED',
                estimate_seconds=needed, available_seconds=deadline - time.time(),
                query_annotation_seconds=annotation, view_seconds=PREPARE_VIEWS_SECONDS,
                fit_seconds=fit, backend_seconds=BACKEND_SECONDS, collection_seconds=1800,
                native_update_mean_seconds=tree['mean_update_seconds'],
                expected_full_parent_slots=count, original_E009_fit_seconds=e009_native,
                truth_accessed=False)


def qualify(root, deadline):
    """Measure one source-blind 131,072-row pass and size the complete transfer."""
    from dl_binner.taxonomy.metabuli import parse, query_axis
    from dl_binner.taxonomy.metabuli_tree import read_dump
    from e035_tree_probe import run as tree_probe
    from e037_classify import queries
    from e038_metabuli import advise_cold, classify_once, describe, forecast, select_sample
    runtime = claim(root)
    p = plan(root)
    write(root / 'plan.json', p)
    original_inputs(root, root / 'inputs-before.json')
    e = p['units'][UNIT]
    query_root = root / 'query'
    queries(e['fasta'], e['features'], query_root)
    index_path = query_root / 'index.json'
    query, index, d, meta = query_axis(index_path, e['features'], e['fasta'])
    axes = (len(d['ids']), int(d['lengths'].sum()), int(d['eligible'].sum()))
    if (axes != TARGET_AXIS or meta['samples'] != read(ORIGINAL)['axes'][UNIT]['samples']
            or e['frozen'] is not None or shutil.disk_usage(root).free < RESERVE + 30 * GIB):
        raise ValueError('Original complete Oral shape, depth/GLM policy or task reserve differs')
    del d
    pilot = root / 'pilot'
    pilot.mkdir()
    sample = select_sample(query, index, pilot / 'queries.fna', SAMPLE_ROWS)
    write(pilot / 'sample.json', dict(rows=sample, query=binding(pilot / 'queries.fna'),
                                     full_query=binding(index_path)))
    advise_cold(REFERENCE)
    measured = classify_once(BINARY, REFERENCE, pilot / 'queries.fna', pilot / 'first',
                             min(deadline, time.time() + 2700), 8, 40)
    hierarchy = read_dump(DATABASE.parent / 'taxonomyDB')
    arrays = parse(pilot / 'first/native/parent_classifications.tsv', sample, hierarchy)
    counts = describe(arrays, sample)
    estimate = forecast(sample, index['rows'], measured, None)
    del index, hierarchy, arrays
    tree_probe(DATABASE.parent / 'tree.json', root / 'tree-shape')
    tree = read(root / 'tree-shape/completed.json')
    timing = early_schedule(estimate, tree, deadline)
    r = dict(status=timing['status'], axes=dict(rows=axes[0], bp=axes[1], eligible=axes[2],
             samples=meta['samples']), query=binding(index_path), runtime=runtime,
             measured=measured, estimates=estimate, schedule=timing, length_support=counts,
             native_tree_shape=binding(root / 'tree-shape/completed.json'),
             truth_accessed=False, no_community_adapter_fit_yet=True)
    write(root / 'qualification.json', r)
    if r['status'] != 'PASS':
        raise TimeoutError('Measured Oral qualification does not admit the complete taxonomy schedule')
    return r


def annotate(root, deadline):
    """Use exact E038 raw/native parser, weights and full-axis normalization."""
    from dl_binner.taxonomy.metabuli import query_axis, seal_annotations
    from e038_metabuli import raw_cache
    p = plan(root)
    e = p['units'][UNIT]
    index_path = root / 'query/index.json'
    g = read(root / 'qualification.json')
    if g['status'] != 'PASS' or g['query'] != binding(index_path):
        raise ValueError('Missing measured qualified Oral query')
    q, index, _, _ = query_axis(index_path, e['features'], e['fasta'])
    cache = root / 'raw-cache'
    cache.mkdir(exist_ok=True)
    raw, c = raw_cache(BINARY, REFERENCE, DATABASE, q, index, cache,
                       min(deadline, time.time() + g['schedule']['query_annotation_seconds']))
    result = seal_annotations(raw, index_path, e['features'], DATABASE.parent / 'taxonomyDB',
                              c, Path(e['annotations']), engineering=False)
    (root / 'parent/raw.tsv').hardlink_to(raw)
    (root / 'parent/query-index.json').hardlink_to(index_path)
    write(root / 'parent/proof.json', dict(status='PASS', raw=binding(raw),
          query=binding(index_path), cache=c, normalized=binding(Path(e['annotations']) / 'completed.json'),
          native_exit=binding(raw.parents[1] / 'classify.exit.json'), truth_accessed=False))
    return result


def inputs(p):
    """Require the same independently indexed backend and original Oral learner."""
    from dl_binner.taxonomy.annotations import read as read_annotations
    from dl_binner.taxonomy.metabuli import PROVIDER
    from e035_control import verify_inputs
    e = p['units'][UNIT]
    _, metadata, _ = read_annotations(e['annotations'], e['features'])
    if metadata.get('evidence_backend') != PROVIDER or e['frozen'] is not None:
        raise ValueError('Foreign taxonomy provider or leaked GLM ancestry')
    return verify_inputs(p, units=[UNIT])


def stage(root, name, engineering_plan=None):
    """Run the unchanged E035/E038 scientific kernels on one explicitly bound mode."""
    from e035_control import product_scope, run_stage
    product_scope()
    p = plan(root, engineering=engineering_plan is not None, override=engineering_plan)
    if not engineering_plan:
        if p != read(root / 'plan.json') or read(root / 'qualification.json')['status'] != 'PASS':
            raise ValueError('A source-bound, qualified Oral plan is required')
        if name not in ('barrier', 'view-cache'):
            gate = read(root / 'fit-admission.json')
            if (gate['status'] != 'PASS' or gate['plan'] != binding(root / 'plan.json')
                    or gate['views'] != binding(root / f'work/{UNIT}/view-cache/done.json')):
                raise ValueError('Full native actual-view and cost admission is missing')
    return run_stage(p, name, UNIT, inputs, units=[UNIT],
                     source=None if engineering_plan else freeze())


def fit_gate(root, deadline):
    """Admit only the actual full-size frozen Oral crop cache and serial remainder."""
    from dl_binner.taxonomy.cache import read as read_cache
    from dl_binner.taxonomy.model import policy
    e = plan(root)['units'][UNIT]
    v = root / f'work/{UNIT}/view-cache'
    verify_seal(v)
    data, _, tree, ix, base, _, m = read_cache(v / 'result', e['features'], e['annotations'])
    t = read(root / 'tree-shape/completed.json')
    if (t['status'] != 'PASS_FULL_TREE_SYNTHETIC_SHAPE_ONLY' or t['policy'] != policy()
            or t['nodes'] != len(tree.nodes) or t['tree'] != binding(DATABASE.parent / 'tree.json')):
        raise ValueError('Actual complete hierarchy coverage differs')
    slots = int((data['eligible'] & base['evidence']).sum())
    if slots != TARGET_AXIS[2] or not len(ix['rows']):
        raise ValueError('Original full parent axis or actual classified crop exposure differs')
    schedule = early_schedule({'full_annotation_guard_seconds': 0}, t, deadline, slots)
    needed = schedule['fit_seconds'] + schedule['backend_seconds'] + schedule['collection_seconds']
    # Rechecked after exact view materialization, before opening any optimizer.
    values = sum(x['bytes'] for x in m['files'].values())
    ok = (needed < deadline - time.time() and 0 < values < 3 * GIB
          and shutil.disk_usage(root).free >= RESERVE + 18 * GIB)
    result = dict(status='PASS' if ok else 'REFUSED', plan=binding(root / 'plan.json'),
                  views=binding(v / 'done.json'), exact_parent_reproduction=m['exact_native_parent_reproduction'],
                  actual_crops=m['actual_crop_inference'], view_bytes=values, slots=slots,
                  usable_views=int(ix['usable'].sum()), annotated_parents=len(ix['rows']),
                  required_seconds=needed, remaining_seconds=deadline - time.time(),
                  full_tree_shape=binding(root / 'tree-shape/completed.json'), truth_accessed=False)
    write(root / 'fit-admission.json', result)
    if not ok:
        raise TimeoutError('Actual full-shape Oral fit, backend and delivery did not pass')
    return result


def after(root):
    """Prove unchanged before/after inputs and every actual scientific stage seal."""
    x = original_inputs(root, root / 'inputs-after.json')
    if x != read(root / 'inputs-before.json'):
        raise ValueError('Retained Oral inputs changed')
    seals = {}
    for name in STAGES:
        p = root / ('work/barrier' if name == 'barrier' else f'work/{UNIT}/{name}')
        verify_seal(p)
        seals[name] = binding(p / 'done.json')
    a = read(root / f'work/{UNIT}/audit/proof.json')
    if not a['complete_DNA']:
        raise ValueError('Full DNA accounting did not pass')
    write(root / 'audit.json', dict(status='PASS', scientific_exits=seals,
          before_after_exact=True, no_repeated_or_old_fit=True, truth_accessed=False))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=['qualify', 'annotate', 'stage', 'fit-gate', 'after'])
    p.add_argument('--root', required=True, type=Path)
    p.add_argument('--deadline', type=float)
    p.add_argument('--stage', choices=STAGES)
    p.add_argument('--tiny-plan', type=Path)
    a = p.parse_args()
    if a.action == 'qualify':
        qualify(a.root, a.deadline)
    elif a.action == 'annotate':
        annotate(a.root, a.deadline)
    elif a.action == 'stage':
        stage(a.root, a.stage, a.tiny_plan)
    elif a.action == 'fit-gate':
        fit_gate(a.root, a.deadline)
    else:
        after(a.root)

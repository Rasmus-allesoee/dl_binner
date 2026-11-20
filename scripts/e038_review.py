#!/usr/bin/env python3
"""Admit the stopped E038 result and score only its two new partitions.

The receipt directory must contain the independently verified private return and
cost evidence. This reader never invokes the classifier, model, search or cloud.
"""
import argparse
from pathlib import Path
import sys

import dl_binner as _owned_product

sys.path.insert(0, str(Path(__file__).absolute().parent))
from e014_review import read, require
from e024_coverage import binding


def delivery(base, staged):
    """Verify the exit, cost and exact closed stage proofs before any truth read."""
    from e024_control import verify_seal
    from e038_compare import ROOT, STAGES, UNIT, freeze, retained_unit
    from e038_phase import FROZEN

    control, objects, evidence = base / 'control', base / 'objects', staged / 'evidence'
    integrity = read(control / 'integrity-verified.json')
    cost = read(control / 'cost-before-read.json')
    vm = read(control / 'provider.json')
    done = read(objects / 'completion.json')
    handoff = read(ROOT / 'experiments/E038-indexed-taxonomy/qualified-resume-observed.json')
    require(integrity['status'] == 'PASS_COMPLETE_GCS_DELIVERY'
            and integrity['provider'] == binding(control / 'provider.json')
            and integrity['outcome'] == binding(objects / 'completion.json')
            and cost['status'] == 'PASS_ORIGINAL_E038_CREDIT_ONLY'
            and cost['entire_E038_gross_upper_USD'] < 25 and vm['status'] == 'TERMINATED',
            'Independent return, cost and shutdown admission required')
    require(done['status'] == 'SUCCESS' and done['science_completed'] and done['comparisons'] == 1
            and done['phase'] == integrity['phase'] == handoff['phase']
            and done['source'] == integrity['source'] == handoff['operations_source']
            and done['science_source'] == FROZEN == handoff['science_source']
            and done['truth_accessed'] is False and done['oral_executed'] is False
            and all(r['actual_exit']['exit_code'] == 0 and r['actual_exit']['stop_reason'] is None
                    for r in done['stages']),
            'Complete single native E038 scientific exit required')
    plan = read(evidence / 'plan.json')
    native_unit = plan['units'][UNIT]
    release = read(evidence / 'science-release.json')
    lock = freeze()
    require(set(plan['units']) == {UNIT} and plan['engineering'] is False
            and native_unit == retained_unit(native_unit['annotations'])
            and release['status'] == 'HELD_PARENT_RELEASED' and release['source'] == lock
            and release['plan'] == binding(evidence / 'plan.json') and release['config'] == done['config'],
            'Frozen E038 source, mode or fit release differs')
    before = read(evidence / 'gates/before.json')
    require(binding(evidence / 'gates/before.json') == binding(evidence / 'gates/after.json')
            and before['status'] == 'PASS' and before['source'] == lock
            and read(evidence / 'gates/before-annotation.json')['exact_native_platform'] == 'Linux',
            'Unchanged existing GLM inputs and native Linux provenance required')
    runtime = read(evidence / 'gates/runtime.json')
    package = read(evidence / 'gates/runtime-lock.json')
    import dl_binner
    require(runtime['status'] == 'PASS_COMPLETE_READONLY_BASE_AND_NEW_OWNED_PACKAGE'
            and runtime['package_files'] == package['package_files']
            and all(binding(Path(dl_binner.__file__).parent / n) == b
                    for n, b in package['package_files'].items()),
            'Native and local reader must own the same exact product bytes')
    unit = staged / 'work' / UNIT
    seals = done['scientific_stage_seals']
    require(set(seals) == set(STAGES) - {'barrier'}, 'Incomplete scientific seal list')
    admit = read(evidence / 'fit-admission.json')
    require(admit['status'] == 'PASS' and admit['truth_accessed'] is False
            and admit['actual_crops'] and admit['exact_native_parent']
            and admit['plan'] == release['plan'] and admit['view_cache'] == seals['view-cache'],
            'Actual full-view fit admission differs')
    barrier = verify_seal(staged / 'work/barrier')
    for name, proof in seals.items():
        require(binding(unit / name / 'done.json') == proof
                and verify_seal(unit / name)['inputs'] == barrier['inputs']
                and barrier['inputs']['source'] == lock,
                'Changed sealed stage or input: ' + name)
    return before, native_unit


def annotation_contract(staged, features, data):
    """Match every opaque query and native raw output to the returned annotation arrays."""
    import numpy as np
    from dl_binner.io import id_digest
    from dl_binner.taxonomy.annotations import read as read_annotations
    from dl_binner.taxonomy.metabuli import VERSION, parse
    from dl_binner.taxonomy.metabuli_tree import read_dump
    from e038_compare import EXP
    from e038_metabuli import options

    e = staged / 'evidence'
    at = staged / 'work/classifications/E009'
    arrays, meta, tree = read_annotations(at / 'annotations', features)
    source = meta['provenance']
    contract = source['cache_contract']
    index = read(at / 'query-index.json')
    reuse = read(EXP / 'reuse-lock.json')
    prior = read(EXP / 'qualified-observed.json')
    native = read(at / 'native-exit.json')
    database = e / 'reference/admission/database.json'
    db = read(database)
    raw = at / 'raw.tsv'
    cache = e / 'raw-cache' / source['cache_key']
    require(source['synthetic_reference'] is False and meta['truth_accessed'] is False
            and contract['native_source'] == VERSION and native['exit_code'] == 0
            and native['stop_reason'] is None and contract['options'] == list(options(8, 40))
            and native['command'][6:] == contract['options']
            and db['binary'] == contract['binary'] == read(e / 'gates/native-metabuli-loader.json')['binary']
            and contract['database'] == binding(database)
            and db['synthetic_reference'] is False
            and read(cache / 'completed.json') == dict(contract=contract, native_exit=binding(at / 'native-exit.json'),
                                                      raw=binding(raw))
            and meta['raw'] == binding(raw)
            and binding(at / 'query-index.json') == meta['query_index'] == reuse['exact_retained_query_index'],
            'Native raw cache, classifier or reference admission differs')
    require(read(e / 'gates/verified-index-and-pilot.json')['native_index'] == contract['database']
            and read(e / 'gates/verified-index-and-pilot.json')['status'] == 'PASS_VERIFIED_READONLY_REUSE'
            and contract['database'] == prior['native_reuse']['files']['reference/admission/database.json'],
            'Verified predecessor index reuse differs')
    require(index['fasta'] == contract['assembly'] and index['query'] == contract['query']
            and index['features'] == binding(features) and index['ids_sha256'] == id_digest(data['ids'].tolist())
            and len(index['rows']) == len(data['ids']),
            'Complete original query and assembly binding differs')
    for i, (row, ident, length, sha) in enumerate(zip(
            index['rows'], data['ids'].tolist(), data['lengths'].tolist(), data['sequence_sha256'].tolist())):
        require(row == dict(query=f'q{i:09d}', id=ident, length=length, sha256=sha, queried=bool(length)),
                'Opaque query axis differs for ' + str(ident))
    require(all(binding(database.parent / n) == b for n, b in db['dumps'].items()),
            'Publisher taxonomy dump bytes differ')
    hierarchy = read_dump(database.parent / 'taxonomyDB')
    decoded = parse(raw, index['rows'], hierarchy)
    require(hierarchy[0].nodes == tree.nodes and set(decoded) == set(arrays)
            and all(np.array_equal(decoded[n], arrays[n]) for n in arrays),
            'Reparsed native rows and ranked hierarchy differ')
    return arrays, tree, meta


def contract(base, staged, unit, role, features, comparison, engineering=False):
    """Use unchanged E032 export checks under the E038-owned package gate."""
    import numpy as np
    import e032_review as exports
    from dl_binner.multiview.arrays import load_arrays
    from dl_binner.taxonomy.cache import read as read_cache
    from dl_binner.taxonomy.model import policy
    from e035_control import product_scope

    require(unit == 'E009-GLM' and not engineering, 'Only native E038 E009 GLM is admitted')
    base, staged, features = Path(base), Path(staged), Path(features)
    before, native = delivery(base, staged)
    original = exports.product_scope
    try:
        exports.product_scope = product_scope
        result = exports.contract(base, staged, unit, role, features, comparison)
    finally:
        exports.product_scope = original
    data = result[0]
    e = staged / 'evidence'
    root = staged / 'work' / unit
    at = staged / 'work/classifications/E009'
    annotations, tree, meta = annotation_contract(staged, features, data)
    views = root / 'view-cache/result'
    _, _, _, index, intrinsic, _, cache = read_cache(views, features, at / 'annotations')
    expected_cache_inputs = {n: before['external'][p] for n, p in [
        ('features', native['features']), ('views', native['views']), ('tokens', native['tokens']+'/tokens.json'),
        ('frozen', native['frozen']+'/bank.json')]}
    expected_cache_inputs.update(checkpoint=before['checkpoint']['checkpoint'],
                                 checkpoint_metadata=before['checkpoint']['metadata'], retained=before['embedding'],
                                 annotations=binding(at / 'annotations/completed.json'))
    require(cache['inputs'] == expected_cache_inputs and cache['truth_accessed'] is False
            and cache['old_encoder_refit'] is False and cache['parent_taxonomy_and_depth_context'] is True,
            'Actual E031 GLM view, teacher ancestry or measured context changed')
    student = root / 'student/result'
    fit = read(student / 'completed.json')
    shape = read(e / 'native-tree-probe.json')
    require(shape['status'] == 'PASS_FULL_TREE_SYNTHETIC_SHAPE_ONLY'
            and shape['model_reload_exact'] and shape['nodes'] == len(tree.nodes)
            and shape['tree'] == meta['tree'] and shape['policy'] == policy(),
            'Actual hierarchy shape/reload proof does not bind the fitted tree')
    require(fit['status'] == 'PASS' and fit['policy'] == policy() and fit['engineering_epochs'] is None
            and fit['exact_reload'] and fit['exact_reference_free_fallback'] and fit['truth_accessed'] is False
            and fit['old_encoder_refit'] is False and fit['new_teacher_or_pairs'] is False
            and fit['cache'] == binding(views / 'cache.json') and fit['annotations'] == cache['inputs']['annotations']
            and fit['checkpoint'] == binding(student / 'checkpoint.pt'),
            'Frozen taxonomy fit, native reload or unchanged-learner binding differs')
    parents, exposed = int(intrinsic['evidence'].sum()), int(index['usable'].sum())
    require([h['epoch'] for h in fit['history']] == list(range(1, 21))
            and all(h['original_parent_slots'] == parents and h['available_annotated_views'] == exposed
                    and 0 < h['annotation_dropped_views'] < exposed
                    and h['adapter_updates'] == ((parents + 255) // 256) * h['epoch']
                    and not h['geometry']['catastrophic_collapse'] and np.isfinite(list(h['losses'].values())).all()
                    and h == read(student / f"epoch-{h['epoch']:02d}.json") for h in fit['history']),
            'Frozen adapter exposure, update or per-epoch geometry differs')
    embedded = root / 'student-embed/embeddings.npz'
    z, m = load_arrays(embedded, 'embeddings')
    active = z['evidence']
    fallback = annotations['confidence'] == 0
    require(np.array_equal(intrinsic['ids'], z['ids']) and np.array_equal(intrinsic['evidence'], active)
            and z['features'].dtype == intrinsic['features'].dtype == np.float32
            and z['features'][fallback].tobytes() == intrinsic['features'][fallback].tobytes()
            and np.allclose(np.linalg.norm(z['features'][active], axis=1), 1, rtol=0, atol=1e-6)
            and not np.any(z['features'][~active])
            and binding(embedded) == binding(student / 'embeddings.npz')
            and m['checkpoint_sha256'] == fit['checkpoint']['sha256'] and m['reload_exact'],
            'Cached unit geometry, exact no-annotation fallback or native reload differs')
    graph = read(root / 'student-graph/result/completed.json')
    search = read(root / 'retrieve/result/audit.json')
    require(graph['status'] == search['status'] == 'PASS'
            and graph['embedding_sha256'] == binding(embedded)['sha256'] and graph['truth_accessed'] is False
            and graph['audit']['mean_tie_aware_recall'] >= graph['audit']['threshold']
            and search['overall'] == 1.0 and search['sampled_not_global_guarantee']
            and read(root / 'audit/proof.json')['complete_DNA'] is True,
            'Native neighbor/cache audit or full DNA proof differs')
    result[-1].update(backend=meta['evidence_backend'], full_native_raw_annotations_reparsed=True,
                      native_hierarchy_nodes=len(tree.nodes), exact_no_evidence_vectors_checked=True,
                      actual_crops_and_unchanged_GLM_ancestry=True, learner_policy=fit['policy'],
                      eligible_annotated_parents=len(index['rows']), annotated_views_per_epoch=exposed,
                      unit_norm_atol=1e-6, native_neighbor_sample_mean_recall=graph['audit']['mean_tie_aware_recall'],
                      native_joint_retrieval_sample_recall=search['overall'])
    return result


def review(base, features, marker_clean, output):
    """Run only the existing admitted E009-v2 evaluator on E038 pre/post."""
    import e031_review as accepted
    from threadpoolctl import threadpool_limits
    from e038_compare import UNIT

    original = accepted.contract
    try:
        accepted.contract = contract
        with threadpool_limits(4):
            return accepted.review(base, base / 'restored', UNIT, 'student', features,
                                   'learning', marker_clean, None, output)
    finally:
        accepted.contract = original


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('base', 'features', 'marker-clean', 'output'):
        cli.add_argument('--' + name, required=True, type=Path)
    args = cli.parse_args()
    review(args.base, args.features, args.marker_clean, args.output)

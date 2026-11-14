#!/usr/bin/env python3
"""Linux taxonomy source, full-axis, actual-view and remaining-schedule admission.

Fresh probes use generated hierarchy inputs and discarded optimizer state. Actual
E031 view caches are sealed once, then verified and reused by the serial DAG.
No truth, recovery score, new teacher or old scientific fit is accessed.
"""
import argparse
import json
import os
from pathlib import Path
import platform
import sys
import time

import dl_binner as _owned_product
ROOT = Path(__file__).absolute().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from e024_coverage import binding, write


def original_inputs(plan, output):
    """Bind all consumed original features/views/tokens/markers and GLM manifest."""
    p = json.loads(Path(plan).read_text()); wanted = json.loads((ROOT / 'experiments/E035-confidence-taxonomy/reuse-lock.json').read_text())['external_files']
    names = set()
    for e in p['units'].values():
        for k in ['features', 'views', 'fasta', 'marker_evidence']:
            names.add(e[k])
            if e[k].endswith('.npz'): names.add(str(Path(e[k]).with_suffix('.json')))
        names.update(str(f) for f in Path(e['tokens']).iterdir() if f.is_file())
        if e['frozen']: names.add(str(Path(e['frozen']) / 'bank.json'))
    actual = {}
    for n in sorted(names):
        actual[n] = binding(n)
        if wanted.get(n) != actual[n]: raise ValueError('Original consumed input differs: ' + n)
        print('E037_INPUT_BOUND', n, actual[n]['bytes'], flush=True)
    write(output, actual); return actual


def preliminary(plan):
    """Require full-DB pilot forecasts plus entire unmeasured downstream reserve."""
    p = json.loads(Path(plan).read_text()); root = Path(plan).parent
    c = json.loads((root / 'config.json').read_text()); task = Path(c['task_filesystem']); forecasts = {}
    for community in ['E009', 'oral']:
        r = json.loads((task / 'pilot' / community / 'completed.json').read_text())
        if r['status'] != 'PASS_NATIVE_FULL_DATABASE_PILOT': raise ValueError('Full native classifier pilot missing')
        forecasts[community] = r['forecast_full_classification_seconds']
    tree = json.loads((task / 'full-tree-probe/completed.json').read_text())
    axes = json.loads((ROOT / 'experiments/E035-confidence-taxonomy/reuse-lock.json').read_text())['axes']
    # Three times native complete full-hierarchy update covers the adapter's
    # remaining view/reconstruction work. All original eligible parent slots
    # remain, even when many lack usable annotations.
    fits = sum((x['eligible'] + 255) // 256 * 20 for x in axes.values()) * tree['mean_update_seconds'] * 3
    caches = 8 * 3600; backend = 6 * 3600; collection = 2 * 3600
    forecast = sum(forecasts.values()) + fits + caches + backend + collection
    remaining = c['review_deadline_epoch'] - time.time()
    r = dict(status='PASS' if forecast < remaining else 'REFUSED', classifiers=forecasts,
             fits_upper_seconds=fits, unmeasured_actual_view_cache_reserve_seconds=caches,
             downstream_reserve_seconds=backend, collection_reserve_seconds=collection,
             complete_remaining_forecast_seconds=forecast, remaining_seconds=remaining,
             scientific_gate_relaxed=False, truth_accessed=False)
    write(root / 'gates/preclassification-schedule.json', r)
    if r['status'] != 'PASS': raise ValueError('Complete remaining native schedule cannot fit; no full classification/fit release')
    return r


def probe(plan):
    """Close the actual full cache once, before admitting any adapter update."""
    from e037_control import product_scope, read_plan, stage, available, UNITS
    from dl_binner.taxonomy.cache import read
    product_scope(); p = read_plan(plan); root = Path(plan).parent
    c = json.loads((root / 'config.json').read_text()); task = Path(c['task_filesystem'])
    stage(plan, 'barrier'); values = {}; cache_bytes = 0
    started = time.monotonic()
    for u in UNITS:
        before = time.monotonic(); stage(plan, 'view-cache', u)
        if not available(p, u):
            values[u] = dict(status='EXACT_INTRINSIC_FALLBACK', annotated=0, new_fit=False); continue
        e = p['units'][u]; folder = Path(p['work']) / u / 'view-cache/result'
        d, a, t, ix, base, vectors, m = read(folder, e['features'], e['annotations'])
        cache_bytes += sum(b['bytes'] for b in m['files'].values())
        if not m['exact_native_parent_reproduction'] or not m['actual_crop_inference']:
            raise ValueError('Native original-parent/crop inference gate failed')
        values[u] = dict(status='PASS_NATIVE_ACTUAL_VIEWS', rows=len(d['ids']), eligible=int(d['eligible'].sum()),
                         original_parent_slots=int((d['eligible'] & base['evidence']).sum()), annotated=len(ix['rows']),
                         views=int(ix['usable'].sum()), cache=binding(folder / 'cache.json'),
                         native_parent_exact=True, actual_crop_inference=True, seconds=time.monotonic() - before,
                         annotation_states={str(s): int((a['states'] == s).sum()) for s in set(a['states'])})
        del d, a, t, ix, base, vectors, m
    tree = json.loads((task / 'full-tree-probe/completed.json').read_text())
    fits = sum((q.get('original_parent_slots', 0) + 255) // 256 * 20 for q in values.values()) * tree['mean_update_seconds'] * 3
    backend = 6 * 3600; collection = 2 * 3600
    forecast = fits + backend + collection
    remaining = c['review_deadline_epoch'] - time.time()
    # Actual staged classifier bytes and full view-cache shape are available now.
    # Add full embeddings/checkpoints/graphs/selection/log envelopes prospectively.
    science = Path(p['work']); unique = {}; logical = 0; oversized = []
    for f in science.rglob('*'):
        if f.is_file() and '.snakemake' not in f.parts:
            if f.stat().st_size > int(1.5 * 1024 ** 3): oversized.append(str(f.relative_to(science)))
            key = (f.stat().st_dev, f.stat().st_ino)
            if key not in unique: unique[key] = f.stat().st_size; logical += f.stat().st_size
    return_upper = logical + 6 * 1024 ** 3
    result = dict(status='PASS_COMPLETE_NATIVE_SCHEDULE' if forecast < remaining and return_upper <= 12 * 1024 ** 3 and not oversized else 'REFUSED',
                  plan=binding(plan), units=values, native_platform=platform.platform(), python=platform.python_version(),
                  full_tree_probe=binding(task / 'full-tree-probe/completed.json'),
                  probe_raw_platform_label_is_historical=True, cache_seconds=time.monotonic() - started,
                  fit_upper_seconds=fits, downstream_reserve_seconds=backend, collection_reserve_seconds=collection,
                  complete_remaining_forecast_seconds=forecast, remaining_seconds=remaining,
                  actual_staged_scientific_logical_bytes=logical, return_upper_bytes=return_upper,
                  prefit_members_exceeding_individual_collector_cap=oversized,
                  exact_model_policy_unchanged=True, old_encoder_refit=False, truth_accessed=False)
    write(root / 'gates/science-admission.json', result)
    if result['status'] != 'PASS_COMPLETE_NATIVE_SCHEDULE': raise ValueError('Native full-shape clock/complete-return gate refused; no fit')
    return result


def final(plan, engineering=False):
    """Independently close all source/schedule/geometry/null and full-DNA outputs."""
    import numpy as np
    from e037_control import read_plan, available, verify_dispatch, UNITS, STAGES
    from e024_control import verify_seal
    from dl_binner.taxonomy.model import policy
    from dl_binner.multiview.arrays import load_arrays
    from e010_review import sparse_graph_contract, unit_neighbors
    p = read_plan(plan, engineering); root = Path(p['work']); results = {}
    if verify_dispatch(p) != 31: raise ValueError('Complete 31-dispatch scientific prefix missing')
    for u in UNITS:
        e = p['units'][u]
        for s in STAGES: verify_seal(root / u / s)
        old, _ = load_arrays(e['embeddings'], 'embeddings')
        new, _ = load_arrays(root / u / 'student-embed/embeddings.npz', 'embeddings')
        if not np.array_equal(old['ids'], new['ids']) or not np.array_equal(old['evidence'], new['evidence']):
            raise ValueError('New full native axes/eligibility differ')
        if available(p, u):
            from dl_binner.taxonomy.annotations import read
            a, am, t = read(e['annotations'], e['features'])
            r = json.loads((root / u / 'student/result/completed.json').read_text())
            m = json.loads((root / u / 'view-cache/result/cache.json').read_text())
            if (r['policy'] != policy() or len(r['history']) != 20 or not r['exact_reload']
                    or not r['exact_reference_free_fallback'] or r['old_encoder_refit'] or r['new_teacher_or_pairs']
                    or not m['actual_crop_inference'] or not m['exact_native_parent_reproduction']
                    or (not engineering and r['engineering_epochs'] is not None)):
                raise ValueError('Frozen taxonomy view/fit/reload/source contract differs')
            inactive = (a['confidence'] == 0) | ~old['evidence']
            if not np.array_equal(old['features'][inactive], new['features'][inactive]): raise ValueError('Unknown/excluded fallback vectors changed')
            if any(h['geometry'] and h['geometry']['catastrophic_collapse'] for h in r['history']): raise ValueError('Collapse history refused')
            results[u] = dict(status='PASS_NEW_TAXONOMY_OUTPUT', exact_native_parent=True, actual_crops=True,
                              exact_adapter_reload=True, inactive_exact=True, history_epochs=20)
        else:
            if not np.array_equal(old['features'], new['features']): raise ValueError('Whole-mode null changed vectors')
            source = Path(p['baseline_cache']) / 'work' / u / 'select/result'; target = root / u / 'select/result'
            a = {str(f.relative_to(source)): binding(f) for f in source.rglob('*') if f.is_file()}
            b = {str(f.relative_to(target)): binding(f) for f in target.rglob('*') if f.is_file()}
            if a != b: raise ValueError('Exact accepted null partition/export union differs')
            results[u] = dict(status='PASS_EXACT_ACCEPTED_FALLBACK', members=len(a), new_fit=False, baseline_rescored=False)
        if not np.allclose(np.linalg.norm(new['features'][new['evidence']], axis=1), 1, rtol=0, atol=1e-6):
            raise ValueError('Native unit-sphere geometry differs')
        graph, gm = load_arrays(root / u / 'student-graph/result/graph.npz', 'candidate_sparse_graph')
        ids = new['ids'].tolist()
        if not np.array_equal(graph['ids'], new['ids']): raise ValueError('Native graph full ID axis differs')
        results[u]['sparse_graph'] = sparse_graph_contract(graph['edges'], graph['weights'], ids, new['evidence'])
        if available(p, u):
            if gm['embedding_sha256'] != binding(root / u / 'student-embed/embeddings.npz')['sha256']:
                raise ValueError('New neighbor graph is not bound to the new unit vectors')
            neighbors = [[ids[j] for j in row[:5]] if valid else [] for row, valid in zip(graph['neighbors'], new['evidence'])]
            results[u]['fixed_128_query_numeric_neighbors'] = unit_neighbors(new['features'], ids, new['evidence'],
                    neighbors, graph['neighbors'], graph['neighbors'].shape[1])
        if json.loads((root / u / 'audit/proof.json').read_text())['status'] != 'PASS': raise ValueError('Full DNA audit failed')
    result = dict(status='PASS_COMPLETE_NATIVE_TAXONOMY_RESULTS', serial_scientific_dispatches=31, units=results, truth_accessed=False)
    write(root / 'final-contracts.json', result); return result


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--plan', type=Path, required=True)
    p.add_argument('--action', choices=['inputs', 'preliminary', 'probe', 'final'], required=True)
    p.add_argument('--output', type=Path); a = p.parse_args()
    if a.action == 'inputs': original_inputs(a.plan, a.output)
    elif a.action == 'preliminary': preliminary(a.plan)
    elif a.action == 'probe': probe(a.plan)
    else: final(a.plan)

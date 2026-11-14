#!/usr/bin/env python3
"""Test the real select/audit-only E032 cache layout without any fit or score.

Reuse verified generated engineering states and outputs. Match the actual native
E032 inventory shape instead of inventing historical intermediate directories.
"""
import argparse
import json
import os
from pathlib import Path
import sys

import dl_binner as _owned_product
ROOT = Path(__file__).absolute().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from e024_coverage import binding, write


def run(original_tiny, output):
    """Run all ten genuine null stage/export readers on a sparse retained layout."""
    from e037_control import stage, STAGES, available, copy_science
    from e037_tiny import synthetic_null
    from e024_control import verify_seal
    old = Path(original_tiny).absolute(); out = Path(output).absolute(); out.mkdir(parents=True, exist_ok=False)
    original = json.loads((old / 'candidate/plan.json').read_text()); unit = 'oral-noGLM'
    for s in STAGES: verify_seal(old / 'candidate/work' / unit / s)
    baseline = out / 'sparse-baseline/work' / unit
    for name in ['select', 'audit']:
        copy_science(old / 'baseline/work' / unit / name, baseline / name)
    if {p.name for p in baseline.iterdir()} != {'select', 'audit'}:
        raise ValueError('Engineering fixture does not match actual E032 retained inventory')
    e = original['units'][unit]
    synthetic_null(old / 'candidate/classification', e['features'], out / 'mock-null')
    p = dict(original, work=str(out / 'work'), baseline_cache=str(out / 'sparse-baseline'))
    p['units'] = {u: dict(v) for u, v in original['units'].items()}
    p['units'][unit]['annotations'] = str(out / 'mock-null/annotations')
    write(out / 'plan.json', p); stage(out / 'plan.json', 'barrier', engineering=True)
    if available(p, unit): raise ValueError('Fixture unexpectedly carries annotation evidence')
    for name in STAGES: stage(out / 'plan.json', name, unit, engineering=True)
    for name in STAGES: verify_seal(out / 'work' / unit / name)
    for name in ['view-cache', 'student', 'retrieve', 'forest', 'construct', 'e023']:
        if {p.name for p in (out / 'work' / unit / name).iterdir()} != {'started.json', 'exact-null.json', 'done.json'}:
            raise ValueError('Null stage pretends to supply missing intermediate science')
    source = baseline / 'select/result'; new = out / 'work' / unit / 'select/result'
    original_members = {str(p.relative_to(source)): binding(p) for p in source.rglob('*') if p.is_file()}
    new_members = {str(p.relative_to(new)): binding(p) for p in new.rglob('*') if p.is_file()}
    if original_members != new_members: raise ValueError('Production-shaped null export differs')
    graph = Path(e['embeddings']).parent.parent / 'graph/result/graph.npz'
    if binding(out / 'work' / unit / 'student-graph/result/graph.npz') != binding(graph):
        raise ValueError('Null graph was not restored from its E031 owner')
    write(out / 'completed.json', dict(status='PASS_ACTUAL_SPARSE_CACHE_NULL', source_tiny=str(old),
          actual_E032_stages=['select', 'audit'], null_stages=10, old_fit_replayed=False,
          native_graph_owner='E031', export_members=len(original_members), complete_export_union=True,
          annotations='explicit generated no-hit counters', scores_computed=False))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--original-tiny', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True); a = p.parse_args(); run(a.original_tiny, a.output)

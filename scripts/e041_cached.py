#!/usr/bin/env python3
"""Run the E041 restore-only consumer on the same installed E039 dependencies."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).absolute().parents[1]
EXP = ROOT/'experiments/E041-marker-seeded-cross-bin'
sys.path.insert(0, str(ROOT/'scripts'))
from cached_completion_scope import E041, configured
from e024_control import seal, verify_seal
from e024_coverage import binding, write
from e039_cached import EXP as E039, UNITS, load_inputs, read, verify_restore


# Locked guidance/tooling files checked in Git rather than the worktree.
HISTORICAL_GUIDANCE = frozenset({'AGENTS.md', 'scripts/check_docs.py'})


def sources(scope=E041):
    """Check the exact prospective treatment and operational source bytes."""
    lock = scope.experiment/'source-lock.json'
    for name, expected in read(lock)['files'].items():
        if binding(ROOT/name) != expected:
            raise ValueError('Source member differs: '+name)
    return binding(lock)


def admit_cache():
    """Recheck the stopped source archives and original full input bytes in place."""
    lock = read(EXP/'reuse-lock.json')
    old = Path(lock['runtime_and_cache'])
    # E039's agent guidance and documentation checker are historical provenance,
    # not data readers. Their committed bytes are verified at the prior source.
    # Every required runtime and data-reader byte is still pinned in place.
    for name, expected in read(E039/'source-lock.json')['files'].items():
        if name not in HISTORICAL_GUIDANCE and binding(ROOT/name) != expected:
            raise ValueError('Unchanged E039 reader dependency differs: '+name)
        if name in HISTORICAL_GUIDANCE:
            raw = subprocess.check_output(['git', 'show', lock['prior_source']+':'+name], cwd=ROOT)
            if dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()) != expected:
                raise ValueError('Preserved E039 operational source differs: '+name)
    for name, expected in lock['runtime_receipts'].items():
        if binding(old/name) != expected:
            raise ValueError('Previously qualified native evidence differs: '+name)
    external = read(ROOT/'experiments/E032-biological-candidate-selection/reuse-lock.json')['external_files']
    for path, expected in external.items():
        p = Path(path)
        if p.is_symlink() or binding(p) != expected:
            raise ValueError('Retained external input differs: '+path)
    restored = {kind: verify_restore(kind, old/kind) for kind in ('bootstrap', 'baseline')}
    if restored != read(old/'gates/before.json')['restores']:
        raise ValueError('E039 reuse proof and actual restored inputs disagree')
    return dict(status='PASS', external=external, restored=restored,
                old_runtime=lock['runtime_and_cache'], no_restore_fallback=True)


def load_sidecar(short_name):
    """Import a source-locked extension without replacing the installed package."""
    name = 'dl_binner.selection.'+short_name
    code = ROOT/'src/dl_binner/selection'/(short_name+'.py')
    spec = importlib.util.spec_from_file_location(name, code)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def installed(verify_runtime=True, scope=E041):
    """Load only the new module against the immutable, already qualified product."""
    from e032_control import product_scope
    product_scope()
    import dl_binner
    import dl_binner.selection

    package = Path(dl_binner.__file__).parent
    if not package.resolve().is_relative_to(Path(sys.prefix).resolve()):
        raise ValueError('Isolated installed dl_binner package required')
    if verify_runtime:
        pinned = Path(read(EXP/'reuse-lock.json')['runtime_and_cache'])/'env'
        prior = read(ROOT/'experiments/E039-genome-core-reassignment/runtime-lock.json')
        baseline = read(pinned.parent/'gates/runtime.json')
        if Path(sys.prefix) != pinned or baseline['package_files'] != prior['package_files']:
            raise ValueError('Exact reused Linux product runtime required')
        for name, expected in prior['package_files'].items():
            if binding(package/name) != expected:
                raise ValueError('Installed dependency product differs: '+name)
    seeded = load_sidecar('seeded')
    module = seeded if scope == E041 else load_sidecar(scope.module)
    if module.POLICY != read(scope.experiment/'policy.json'):
        raise ValueError('Candidate policy differs')
    return module


def scientific_inputs(features, embeddings, graph, evidence, baseline, fasta):
    """Bind both original parents and all bytes consumed by the treatment."""
    items = dict(features=features, feature_metadata=features.with_suffix('.json'),
                 embeddings=embeddings, embedding_metadata=embeddings.with_suffix('.json'),
                 graph=graph, graph_metadata=graph.with_suffix('.json'), marker_evidence=evidence,
                 fasta=fasta, E032_pre=baseline/'pre-partition.json',
                 E032_post=baseline/'post-partition.json', E032_completion=baseline/'completed.json')
    return {name: binding(path) for name, path in items.items()}


def stage(features, embeddings, graph, evidence, original, baseline, fasta,
          output, audit=False, engineering=False, scope=E041):
    """Seal a new partition or independently reproduce its cached decisions and axes."""
    module = installed(not engineering, scope)
    import numpy as np
    from dl_binner.information.export import validate_partition, export

    before = scientific_inputs(features, embeddings, graph, evidence, baseline, fasta)
    if output.exists():
        closed = verify_seal(output)
        if closed['inputs'] != before or closed['policy'] != module.POLICY:
            raise ValueError('Closed result has different inputs or policy')
        if not audit:
            return closed
    elif audit:
        raise ValueError('The exact result must be sealed before audit')
    data, valid, selected, old, markers, neighbors, axis = load_inputs(
        features, embeddings, graph, evidence, original, baseline, engineering=engineering)
    part, candidates, report = module.construct(data, valid, selected, old, markers, neighbors)
    part.update(parent_features_sha256=before['features']['sha256'],
                embedding_sha256=before['embeddings']['sha256'],
                graph_sha256=before['graph']['sha256'], parent_partition=before['E032_post'],
                algorithm=scope.algorithm)
    ledgers = [p.evidence for p in candidates]
    offsets = np.r_[0, np.cumsum([len(p.rows) for p in candidates], dtype=np.int64)]
    rows = (np.concatenate([p.rows for p in candidates]).astype(np.int32, copy=False)
            if candidates else np.empty(0, np.int32))
    if audit:
        if (closed['axis'] != axis or part != validate_partition(data, output/'post-partition.json', features)
                or report != read(output/'generation.json') or ledgers != read(output/'choices.json')):
            raise ValueError('Independent cached decisions differ')
        with np.load(output/'candidate-memberships.npz', allow_pickle=False) as members:
            if (set(members.files) != {'selected', 'offsets', 'rows'}
                    or not np.array_equal(members['selected'], selected)
                    or not np.array_equal(members['offsets'], offsets)
                    or not np.array_equal(members['rows'], rows)):
                raise ValueError('Exact alternative memberships differ')
        manifest = read(output/'export/post/manifest.json')
        if (manifest['contigs'], manifest['bp']) != (axis['rows'], axis['bp']):
            raise ValueError('Incomplete full DNA export')
    else:
        output.mkdir(parents=True, exist_ok=False)
        write(output/'post-partition.json', part)
        write(output/'generation.json', report)
        write(output/'choices.json', ledgers)
        with (output/'candidate-memberships.npz').open('xb') as stream:
            np.savez_compressed(stream, selected=selected, offsets=offsets, rows=rows)
        # Exact sequence checks with compact assignments. The existing FASTA
        # plus this index can reconstruct any partition, including abstentions.
        manifest = export(features, output/'post-partition.json', fasta, output/'export/post', include_dna=False)
    if scientific_inputs(features, embeddings, graph, evidence, baseline, fasta) != before:
        raise ValueError('A retained input changed during computation')
    if audit:
        return dict(status='PASS', axis=axis, inputs=before, policy=module.POLICY,
                    complete_DNA=True, exact_alternatives_and_decisions=True,
                    unchanged_learning=True, new_retrieval=False, truth_accessed=False)
    return seal(output, dict(axis=axis, inputs=before, policy=module.POLICY,
                             export=manifest, dispositions=report['decisions'],
                             unchanged_learning=True, truth_accessed=False))


def run(plan, unit, audit):
    """Consume one unit specified by the held native workflow and its input gate."""
    cfg = read(plan)
    scope = configured(cfg)
    root = Path(cfg['root'])
    from e041_phase import layout
    layout(cfg)
    cache = Path(read(EXP/'reuse-lock.json')['runtime_and_cache'])
    if (read(root/'release.json')['config'] != binding(plan)
            or read(root/'gates/before.json')['status'] != 'PASS'):
        raise ValueError('Current held-parent release and verified native cache are required')
    loc = read(ROOT/'experiments/E032-biological-candidate-selection/runtime-plan.json')['units'][unit]
    old = cache/'bootstrap/work'/unit
    base = cache/'baseline/work'/unit/'select/result'
    output = root/'work'/unit/'selection'
    result = stage(Path(loc['features']), old/'embed/embeddings.npz', old/'graph/result/graph.npz',
                   Path(loc['marker_evidence']), old, base, Path(loc['fasta']), output, audit=audit, scope=scope)
    if audit:
        write(output.parent/'audit.json', result)
    return result


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--config', type=Path, required=True)
    cli.add_argument('--unit', choices=UNITS, required=True)
    cli.add_argument('--audit', action='store_true')
    args = cli.parse_args()
    value = run(args.config, args.unit, args.audit)
    print(json.dumps(dict(status=value['status'], axis=value['axis'])), flush=True)

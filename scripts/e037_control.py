#!/usr/bin/env python3
"""Execute the unchanged E035 taxonomy candidate under the renewed E037 scope.

The adapter, actual-view reader, classifier, E031 ancestry and E032 constructor
remain the frozen installed code. This wrapper owns resource/source admission,
independent serial milestones, and exact whole-mode no-annotation fallback.
"""
import argparse
import inspect
import json
import os
from pathlib import Path
import subprocess
import sys

import dl_binner as _owned_product
ROOT = Path(__file__).absolute().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import e035_control as scientific
from e024_coverage import binding, write
from e024_control import fresh, seal, verify_seal

EXP = ROOT / 'experiments/E037-native-taxonomy'
UNITS = scientific.UNITS
STAGES = scientific.STAGES
product_scope = scientific.product_scope
_VERIFY_INPUTS = scientific.verify_inputs


def freeze():
    """Admit both immutable scientific predecessor and exact new operational bytes."""
    from e037_source import freeze as source
    return source()


def read_plan(path, engineering=False, held=False):
    """Require the complete schema and renewed limits without changing science."""
    p = json.loads(Path(path).read_text())
    fields = {'kind', 'engineering', 'work', 'units', 'python', 'workflow_python',
              'worker', 'snakefile', 'limits', 'baseline_cache'}
    inputs = {'features', 'views', 'tokens', 'frozen', 'checkpoint', 'embeddings',
              'annotations', 'fasta', 'marker_evidence', 'community'}
    if (set(p) != fields or p['kind'] != 'E037 native E035 taxonomy' or p['engineering'] is not engineering
            or list(p['units']) != UNITS or any(set(e) != inputs for e in p['units'].values())):
        raise ValueError('Unknown/incomplete E037 producer/consumer schema')
    if not engineering:
        freeze()
        config = Path(path).parent / 'config.json'
        c = json.loads(config.read_text()) if config.is_file() else {}
        if c.get('compiler_recovery'):
            from e037_continue import expected_plan
            expected = expected_plan(c)
        else:
            relative = Path(p['work']).relative_to('/srv/dl_binner/experiments/e037')
            if len(relative.parts) != 3 or relative.parts[1:] != ('task', 'science'):
                raise ValueError('Fresh phase-owned taxonomy work required')
            expected = json.loads((EXP / 'runtime-plan.json').read_text().replace('NEW_PHASE', relative.parts[0]))
        if p != expected: raise ValueError('Unfrozen native taxonomy plan or scientific input')
        if not held:
            release = os.environ.get('E037_RELEASE_FILE')
            if not release or json.loads(Path(release).read_text())['plan'] != binding(path):
                raise ValueError('Externally verified current-boot/process/provider release required')
    return p


def verify_inputs(p):
    """Run every original E035 check, allowing only the declared zero-yield mode.

    The single pre-fit refusal is replaced by recorded yield, not a lowered
    confidence threshold. All remaining axes/source/ancestry/provenance checks
    execute for all three modes. The original function remains unchanged on disk.
    """
    source = inspect.getsource(_VERIFY_INPUTS)
    refusal = "            if not annotated.any():raise ValueError('NO_NEW_TAXONOMY_INFORMATION: close an exact reference-only null before any fit; retain all annotations')"
    if source.count(refusal) != 1: raise ValueError('Frozen zero-annotation admission predecessor differs')
    changed = source.replace(refusal, "            # E037 closes exact accepted fallback below when annotated is empty.")
    namespace = dict(scientific.__dict__)
    exec(compile(changed, 'E035 exact input checks with explicit null admission', 'exec'), namespace)
    result = namespace['verify_inputs'](p)
    result['zero_annotation_policy'] = 'exact intrinsic vectors and accepted construction; no fit or score'
    return result


def available(p, unit):
    """Route solely on independent classifier evidence, never evaluation labels."""
    import numpy as np
    from dl_binner.multiview.views import load
    from dl_binner.taxonomy.annotations import read
    d, _ = load(p['units'][unit]['features'])
    a, _, _ = read(p['units'][unit]['annotations'], p['units'][unit]['features'])
    return bool(np.any(d['eligible'] & (a['confidence'] > 0)))


def copy_science(source, destination):
    """Link only scientific companions; historical journals cannot replace ours."""
    source, destination = Path(source), Path(destination)
    for f in sorted(source.rglob('*')):
        if f.is_symlink(): raise ValueError('Fallback science symlink refused')
        if not f.is_file() or f.relative_to(source).parts[0] in {'started.json', 'done.json'}:
            continue
        q = destination / f.relative_to(source); q.parent.mkdir(parents=True, exist_ok=True)
        if q.exists(): raise ValueError('Fresh fallback target collides')
        os.link(f, q)


def fallback(p, unit, name, target):
    """Close a genuine intrinsic null without inference, fit or new construction."""
    e = p['units'][unit]; baseline = Path(p['baseline_cache']) / 'work' / unit
    intrinsic = Path(e['embeddings']).parent.parent
    if name == 'student-embed':
        for suffix in ['.npz', '.json']:
            os.link(Path(e['embeddings']).with_suffix(suffix), target / ('embeddings' + suffix))
    elif name == 'student-graph':
        # The actual E032 return owns only select/audit, not old E031 graphs or
        # intermediate constructors. Admit the graph from its true E031 owner.
        copy_science(intrinsic / 'graph/result', target / 'result')
    elif name == 'select':
        from dl_binner.multiview.views import load
        from dl_binner.information.export import validate_partition
        data, _ = load(e['features'])
        meta = json.loads((baseline / 'select/result/completed.json').read_text())
        audit = json.loads((baseline / 'audit/proof.json').read_text())
        if meta['status'] != 'SUCCESS' or meta['truth_accessed'] or audit['status'] != 'PASS':
            raise ValueError('Actual accepted E032 null is not complete')
        for path in [e['features'], e['embeddings'], intrinsic / 'graph/result/graph.npz']:
            if binding(path) not in meta['inputs'].values(): raise ValueError('Accepted null input/geometry differs')
        for n, b in meta['files'].items():
            if binding(baseline / 'select/result' / n) != b: raise ValueError('Accepted null member differs')
        for arm in ['pre', 'post']: validate_partition(data, baseline / 'select/result' / (arm + '-partition.json'), e['features'])
        copy_science(baseline / 'select/result', target / 'result')
    elif name == 'audit':
        proof = json.loads((baseline / 'audit/proof.json').read_text())
        if proof['status'] != 'PASS': raise ValueError('Accepted null DNA audit missing')
        write(target / 'proof.json', proof)
        old = baseline / 'select/result'; new = target.parent / 'select/result'
        a = {str(f.relative_to(old)): binding(f) for f in old.rglob('*') if f.is_file()}
        b = {str(f.relative_to(new)): binding(f) for f in new.rglob('*') if f.is_file()}
        if a != b: raise ValueError('Exact accepted null export union changed')
    # view-cache/student/retrieve/forest/construct/e023 are explicitly skipped
    # in a whole-mode null. Do not fabricate or copy absent intermediate stages.
    write(target / 'exact-null.json', dict(status='PASS_EXACT_ACCEPTED_FALLBACK', stage=name,
          source_vectors=binding(e['embeddings']), baseline=str(baseline),
          annotations=binding(Path(e['annotations']) / 'completed.json'),
          new_fit=False, new_inference=False, baseline_rescored=False, truth_accessed=False))


def stage(path, name, unit=None, engineering=False):
    """Delegate positive annotation stages byte-for-byte or close the exact null."""
    product_scope(); p = read_plan(path, engineering); work = Path(p['work'])
    if not engineering and name not in ['barrier', 'view-cache']:
        gate = json.loads((Path(path).parent / 'gates/science-admission.json').read_text())
        if gate['status'] != 'PASS_COMPLETE_NATIVE_SCHEDULE' or gate['plan'] != binding(path):
            raise ValueError('Full reference/classifier/view/schedule admission required before science')
    if name == 'barrier' or (unit in UNITS and available(p, unit)):
        old_reader, old_inputs = scientific.read_plan, scientific.verify_inputs
        try:
            scientific.read_plan, scientific.verify_inputs = read_plan, verify_inputs
            return scientific.stage(path, name, unit, engineering)
        finally: scientific.read_plan, scientific.verify_inputs = old_reader, old_inputs
    if name not in STAGES or unit not in UNITS: raise ValueError('Unknown E037 scientific stage')
    target = work / unit / name; expected = scientific.inputs(p, unit)
    if (target / 'done.json').is_file():
        old = verify_seal(target)
        if old['inputs'] != expected: raise ValueError('Sealed null input drift; no replay')
        return old
    verify_seal(work / 'barrier'); at = STAGES.index(name)
    if at: verify_seal(work / unit / STAGES[at - 1])
    target = fresh(target.parent, target.name); fallback(p, unit, name, target)
    return seal(target, dict(inputs=expected))


def order():
    """Keep all 31 independent milestones despite probe-precompleted caches."""
    return [(None, 'barrier')] + [(u, s) for u in UNITS for s in STAGES]


def verify_dispatch(p):
    """Require a contiguous independent closure prefix bound to actual seals."""
    root = Path(p['work']); seen = 0
    for f in sorted((root / 'dispatch').glob('*.json')):
        j = int(f.stem)
        if j != seen or j >= len(order()): raise ValueError('Noncontiguous serial closure')
        u, s = order()[j]; target = root / 'barrier' if u is None else root / u / s
        verify_seal(target)
        if json.loads(f.read_text()) != dict(status='PASS', ordinal=j, unit=u, stage=s,
                science_seal=binding(target / 'done.json'), child_exit=0):
            raise ValueError('Serial stage seal/exit differs')
        seen += 1
    return seen


def dispatch(path, ordinal, engineering=False):
    """Call the actual independent stage consumer and publish its zero-exit proof."""
    p = read_plan(path, engineering); count = verify_dispatch(p)
    if ordinal != count or not 0 <= ordinal < len(order()): raise ValueError('Exactly next serial target required')
    u, s = order()[ordinal]
    argv = [p['python'], '-I', '-B', p['worker'], '--plan', str(path), '--stage', s]
    if u: argv += ['--unit', u]
    if engineering: argv += ['--engineering']
    subprocess.run(argv, check=True)
    target = Path(p['work']) / 'barrier' if u is None else Path(p['work']) / u / s
    verify_seal(target); out = Path(p['work']) / 'dispatch'; out.mkdir(exist_ok=True)
    write(out / ('%03d.json' % ordinal), dict(status='PASS', ordinal=ordinal, unit=u, stage=s,
          science_seal=binding(target / 'done.json'), child_exit=0))


def workflow(path, engineering=False, dry=False):
    """Run the serial independent-milestone DAG, with verified no-op reuse."""
    p = read_plan(path, engineering); product_scope(); work = Path(p['work']); work.mkdir(parents=True, exist_ok=True)
    verify_dispatch(p)
    for f in work.rglob('done.json'): verify_seal(f.parent)
    cache = work.parent / ('workflow-source-cache-' + binding(p['snakefile'])['sha256'][:16])
    argv = [p['workflow_python'], '-I', '-B', '-m', 'snakemake', '--snakefile', p['snakefile'],
            '--directory', str(work), '--cores', '4', '--resources',
            'mem_mb=' + str(int(p['limits'].get('RSS_bytes', 8_000_000_000) / 1_000_000)),
            '--benchmark-extended', '--runtime-source-cache-path', str(cache), '--rerun-triggers', 'mtime',
            '--config', 'plan=' + str(Path(path).absolute()), 'engineering=' + str(engineering).lower()]
    if dry: argv += ['--dry-run']
    subprocess.run(argv, check=True)


if __name__ == '__main__':
    a = argparse.ArgumentParser(description=__doc__); a.add_argument('--plan', type=Path, required=True)
    a.add_argument('--stage', choices=['barrier'] + STAGES); a.add_argument('--unit', choices=UNITS)
    a.add_argument('--ordinal', type=int); a.add_argument('--workflow', action='store_true')
    a.add_argument('--engineering', action='store_true'); a.add_argument('--dry-run', action='store_true'); p = a.parse_args()
    if p.workflow: workflow(p.plan, p.engineering, p.dry_run)
    elif p.ordinal is not None: dispatch(p.plan, p.ordinal, p.engineering)
    elif p.stage: stage(p.plan, p.stage, p.unit, p.engineering)
    else: a.error('Choose an actual serial workflow, dispatch or stage')

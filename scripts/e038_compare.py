#!/usr/bin/env python3
"""Source-bound E009 GLM-only consumer of the new independent parent annotations."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from dl_binner.context.tokens import binding
from dl_binner.io import write_json

sys.path.insert(0, str(Path(__file__).absolute().parent))

import e035_control as scientific
from e024_control import verify_seal
from e038_metabuli_reference import EXP, GIB, time_left

ROOT = EXP.parents[1]
UNIT = 'E009-GLM'
STAGES = ['barrier', *scientific.STAGES]
SOURCE_LOCK = EXP / 'source-lock.json'


def freeze():
    """Retain every E035 science byte except the explicit provider/dispatch changes."""
    predecessor = ROOT / 'experiments/E035-confidence-taxonomy/source-lock.json'
    lock = json.loads(SOURCE_LOCK.read_text())
    if lock['predecessor'] != binding(predecessor):
        raise ValueError('E035 scientific source lock changed')
    files = json.loads(predecessor.read_text())['files']
    allowed = {'src/dl_binner/taxonomy/annotations.py', 'scripts/e035_control.py'}
    if set(lock['overrides']) != allowed or set(lock['files']) & set(files):
        raise ValueError('Unapproved E038 scientific source changes')
    for name, change in lock['overrides'].items():
        if files[name] != change['before']:
            raise ValueError('Original E035 source provenance differs')
        files[name] = change['after']
    for name, proof in (files | lock['files']).items():
        if binding(ROOT / name) != proof:
            raise ValueError('E038 source differs: ' + name)
    return binding(SOURCE_LOCK)


def retained_unit(annotations):
    """Read the exact E009-GLM paths verified in E037's closed return."""
    value = json.loads((EXP / 'reuse-lock.json').read_text())
    return dict(value['unit'], annotations=str(Path(annotations).absolute()))


def prepare(annotations, workflow_python, output):
    """Create one fresh native plan and before-bind original views and marker inputs."""
    from e037_native import original_inputs
    scientific.product_scope()
    freeze()
    out = Path(output).absolute()
    if Path(annotations).absolute() != out / 'work/classifications/E009/annotations':
        raise ValueError('E038 annotation destination must be under the fresh comparison root')
    out.mkdir(parents=True, exist_ok=False)
    p = dict(kind='E038 matched E009 GLM taxonomy', engineering=False,
             units={UNIT: retained_unit(annotations)}, work=str(out / 'work'),
             python=sys.executable, workflow_python=str(Path(workflow_python).absolute()))
    write_json(out / 'plan.json', p)
    original_inputs(out / 'plan.json', out / 'original-inputs-before.json')
    return p


def plan(path, engineering=False):
    """Use a fresh loaded plan only under its exact current release evidence."""
    path = Path(path).absolute()
    p = json.loads(path.read_text())
    if (set(p) != {'kind', 'engineering', 'units', 'work', 'python', 'workflow_python'}
            or p['kind'] != 'E038 matched E009 GLM taxonomy' or p['engineering'] is not engineering
            or set(p['units']) != {UNIT} or p['python'] != sys.executable
            or Path(p['work']) != path.parent / 'work'):
        raise ValueError('Incomplete or foreign E038 comparison plan')
    if not engineering:
        e = p['units'][UNIT]
        if e != retained_unit(e['annotations']):
            raise ValueError('Misbound retained E009-GLM ancestry')
        release = json.loads(Path(os.environ['E038_RELEASE_FILE']).read_text())
        if (release['plan'] != binding(path) or release['source'] != freeze()
                or release['status'] != 'HELD_PARENT_RELEASED'):
            raise ValueError('Current exact-source E038 comparison release required')
        time_left(release['science_deadline_epoch'])
    return p


def inputs(p):
    """Check one admitted Metabuli artifact and rest of the frozen GLM input contract."""
    from dl_binner.taxonomy.annotations import read
    from dl_binner.taxonomy.metabuli import PROVIDER
    e = p['units'][UNIT]
    _, metadata, _ = read(e['annotations'], e['features'])
    if metadata.get('evidence_backend') != PROVIDER:
        raise ValueError('Foreign annotations cannot enter E038')
    return scientific.verify_inputs(p, units=[UNIT])


def stage(path, name, engineering=False):
    """Delegate to the unchanged E035 view/fit/reload/constructor kernels."""
    scientific.product_scope()
    p = plan(path, engineering)
    if not engineering and name not in ['barrier', 'view-cache']:
        gate = json.loads((Path(path).parent / 'fit-admission.json').read_text())
        if (gate['status'] != 'PASS' or gate['plan'] != binding(path)
                or gate['view_cache'] != binding(Path(p['work']) / UNIT / 'view-cache/done.json')):
            raise ValueError('Native full-view/schedule admission needed before fitting')
    return scientific.run_stage(p, name, UNIT, inputs, units=[UNIT],
                                source=None if engineering else binding(SOURCE_LOCK))


def admit_fit(path, tree_probe, output, deadline):
    """Price the real admitted view-cache exposure and new full hierarchy before fit."""
    from dl_binner.taxonomy.cache import read
    from dl_binner.taxonomy.model import policy
    p = plan(path)
    e = p['units'][UNIT]
    root = Path(p['work']) / UNIT / 'view-cache'
    verify_seal(root)
    data, _, _, ix, base, _, metadata = read(root / 'result', e['features'], e['annotations'])
    shape = json.loads(Path(tree_probe).read_text())
    if (shape['status'] != 'PASS_FULL_TREE_SYNTHETIC_SHAPE_ONLY' or shape['policy'] != policy()
            or shape['tree'] != binding(Path(e['annotations']) / 'tree.json')
            or not 0 < shape['mean_update_seconds'] < 100):
        raise ValueError('Need the actual native full-hierarchy engineering update/reload probe')
    n = int((data['eligible'] & base['evidence']).sum())
    fit = ((n + 255) // 256) * 20 * shape['mean_update_seconds'] * 3
    remaining = time_left(deadline)
    existing_bytes = sum(m['bytes'] for m in metadata['files'].values())
    backend, collection = 3 * 3600, 2 * 3600
    passed = (fit + backend + collection <= remaining and existing_bytes < 3 * GIB
              and len(ix['rows']) > 0)
    value = dict(status='PASS' if passed else 'REFUSED', plan=binding(path),
                 view_cache=binding(root / 'done.json'), tree_probe=binding(tree_probe),
                 exact_native_parent=metadata['exact_native_parent_reproduction'],
                 actual_crops=metadata['actual_crop_inference'], original_parent_slots=n,
                 annotated_parents=len(ix['rows']), actual_view_cache_bytes=existing_bytes,
                 fit_guard_seconds=fit, backend_seconds=backend, collection_seconds=collection,
                 total_remaining_guard_seconds=fit + backend + collection, remaining_seconds=remaining,
                 truth_accessed=False)
    write_json(output, value)
    if not passed:
        raise ValueError('Full native fit/constructor/return schedule did not pass')
    return value


def workflow(path, engineering=False, dry=False):
    """Run the serial sequence once or verify an exact no-op resume."""
    p = plan(path, engineering)
    work = Path(p['work'])
    work.mkdir(parents=True, exist_ok=True)
    for seal in work.rglob('done.json'):
        verify_seal(seal.parent)
    snake = EXP / 'Snakefile'
    cache = work.parent / ('workflow-source-cache-' + binding(snake)['sha256'][:16])
    cmd = [p['workflow_python'], '-I', '-B', '-m', 'snakemake',
           '--snakefile', str(snake), '--directory', str(work), '--cores', '4',
           '--resources', 'mem_mb=52000', '--benchmark-extended', '--rerun-triggers', 'mtime',
           '--runtime-source-cache-path', str(cache), '--config',
           'plan=' + str(Path(path).absolute()), 'python=' + p['python'],
           'worker=' + str(Path(__file__).absolute()), 'engineering=' + str(engineering).lower()]
    if dry:
        cmd.append('--dry-run')
    subprocess.run(cmd, check=True)


def main():
    """Expose source-bound preparation, gated fit and explicit individual stages."""
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--plan', type=Path)
    p.add_argument('--prepare-annotations', type=Path)
    p.add_argument('--workflow-python', type=Path)
    p.add_argument('--output', type=Path)
    p.add_argument('--tree-probe', type=Path)
    p.add_argument('--deadline', type=float)
    p.add_argument('--stage', choices=STAGES)
    p.add_argument('--workflow', action='store_true')
    p.add_argument('--dry-run', action='store_true')
    p.add_argument('--engineering', action='store_true')
    a = p.parse_args()
    if a.prepare_annotations and a.workflow_python and a.output:
        prepare(a.prepare_annotations, a.workflow_python, a.output)
    elif a.plan and a.tree_probe and a.deadline:
        admit_fit(a.plan, a.tree_probe, a.plan.parent / 'fit-admission.json', a.deadline)
    elif a.plan and a.workflow:
        workflow(a.plan, a.engineering, a.dry_run)
    elif a.plan and a.stage:
        stage(a.plan, a.stage, a.engineering)
    else:
        p.error('Choose one complete explicit comparison operation')


if __name__ == '__main__':
    main()

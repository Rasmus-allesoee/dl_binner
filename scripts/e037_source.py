"""Standard-library E037 source admission, usable before the owned wheel exists."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).absolute().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from e024_coverage import binding


def effective():
    """Return the explicit operation-only overlay without rewriting the old freeze."""
    old = ROOT / 'experiments/E035-confidence-taxonomy/source-lock.json'
    new = ROOT / 'experiments/E037-native-taxonomy/source-lock.json'
    lock = json.loads(new.read_text())
    if lock['scientific_source_lock'] != binding(old): raise ValueError('Original E035 source lock changed')
    if lock['scientific_candidate_lock'] != binding(ROOT / 'experiments/E035-confidence-taxonomy/candidate-lock.json'):
        raise ValueError('Original E035 scientific candidate changed')
    scientific = json.loads(old.read_text())['files']; own = dict(lock['files'])
    repair_path = new.parent / 'repair-lock.json'
    if repair_path.exists():
        repair = json.loads(repair_path.read_text())
        if repair['parent_source_lock'] != binding(new) or repair['scientific_source_lock'] != binding(old):
            raise ValueError('Operation-only repair predecessor differs')
        allowed = {'scripts/e037_control.py', 'scripts/e037_source.py', 'scripts/e037_phase.py',
                   'scripts/e037_native.py', 'scripts/e037_reference.py'}
        if set(repair['overrides']) != allowed or repair['scientific_overrides']:
            raise ValueError('Unknown taxonomy repair scope')
        for n, change in repair['overrides'].items():
            if change['before'] != own[n]: raise ValueError('Repair source predecessor differs')
            own[n] = change['after']
        own.update(repair['extra_files'])
        own[str(repair_path.relative_to(ROOT))] = binding(repair_path)
    compiler_path = new.parent / 'compiler-lock.json'
    if compiler_path.exists():
        compiler = json.loads(compiler_path.read_text())
        if (compiler['parent_source_lock'] != binding(new)
                or compiler['parent_repair_lock'] != binding(repair_path)
                or compiler['scientific_source_lock'] != binding(old)
                or compiler['scientific_overrides']):
            raise ValueError('Exact compiler overlay predecessor/science differs')
        allowed = {'AGENTS.md', 'scripts/e037_source.py', 'scripts/e037_phase.py',
                   'scripts/e037_arm.py', 'scripts/e037_control.py'}
        if set(compiler['overrides']) != allowed: raise ValueError('Unknown compiler operation scope')
        for name, change in compiler['overrides'].items():
            if own[name] != change['before']: raise ValueError('Compiler predecessor bytes differ')
            own[name] = change['after']
        if set(compiler['extra_files']) & set(scientific): raise ValueError('Compiler cannot replace science')
        own.update(compiler['extra_files'])
        own[str(compiler_path.relative_to(ROOT))] = binding(compiler_path)
    fix_path = new.parent / 'compiler-fix-lock.json'
    if fix_path.exists():
        fix = json.loads(fix_path.read_text())
        allowed = {'scripts/e037_source.py', 'scripts/e037_phase.py', 'scripts/e037_continue.py',
                   'scripts/e037_oom_probe.py', 'tests/test_e037_compiler_recovery.py'}
        if (fix['parent_compiler_lock'] != binding(compiler_path)
                or set(fix['overrides']) != allowed or fix['scientific_overrides']):
            raise ValueError('Unknown compiler probe/remaining-clock repair')
        for name, change in fix['overrides'].items():
            if own[name] != change['before']: raise ValueError('Compiler probe predecessor differs')
            own[name] = change['after']
        if set(fix['extra_files']) & set(scientific): raise ValueError('Compiler repair cannot replace science')
        own.update(fix['extra_files']); own[str(fix_path.relative_to(ROOT))] = binding(fix_path)
    layout_path = new.parent / 'compiler-layout-lock.json'
    if layout_path.exists():
        layout = json.loads(layout_path.read_text())
        allowed = {'AGENTS.md', 'scripts/e037_source.py', 'scripts/e037_continue.py',
                   'scripts/e037_control.py', 'tests/test_e037_compiler_recovery.py'}
        if (layout['parent_fix_lock'] != binding(fix_path)
                or set(layout['overrides']) != allowed or layout['scientific_overrides']):
            raise ValueError('Unknown canonical-mount compiler repair')
        for name, change in layout['overrides'].items():
            if own[name] != change['before']: raise ValueError('Canonical-mount predecessor differs')
            own[name] = change['after']
        if set(layout['extra_files']) & set(scientific): raise ValueError('Layout cannot replace science')
        own.update(layout['extra_files']); own[str(layout_path.relative_to(ROOT))] = binding(layout_path)
    pilot_path=new.parent/'pilot-repair-lock.json'
    if pilot_path.exists():
        pilot=json.loads(pilot_path.read_text())
        allowed={'scripts/e037_source.py','scripts/e037_phase.py','scripts/e037_continue.py','scripts/e037_classify.py'}
        if (pilot['parent_layout_lock']!=binding(layout_path)or set(pilot['overrides'])!=allowed
                or pilot['scientific_overrides']or pilot['memory_policy']!=dict(before='16G',after='40G',
                    MemoryMax_bytes=52000000000,threads=4,other_native_options_unchanged=True,
                    auto_split_and_k_may_depend_on_memory=True)):
            raise ValueError('Unknown full-reference native resource/reuse repair')
        for name,change in pilot['overrides'].items():
            if own[name]!=change['before']:raise ValueError('Native pilot repair predecessor differs')
            own[name]=change['after']
        if set(pilot['extra_files'])&set(scientific):raise ValueError('Pilot repair cannot replace frozen science')
        own.update(pilot['extra_files']);own[str(pilot_path.relative_to(ROOT))]=binding(pilot_path)
    if any(own[n] != scientific[n] for n in set(own) & set(scientific)):
        raise ValueError('An operational lock cannot override frozen E035 science')
    return dict(scientific, **own)


def freeze():
    """Verify unchanged science and every explicitly admitted operational member."""
    for n, b in effective().items():
        if binding(ROOT / n) != b: raise ValueError('Exact taxonomy source changed: ' + n)
    return binding(ROOT / 'experiments/E037-native-taxonomy/source-lock.json')

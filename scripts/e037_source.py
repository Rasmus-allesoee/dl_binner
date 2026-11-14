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
    if any(own[n] != scientific[n] for n in set(own) & set(scientific)):
        raise ValueError('An operational lock cannot override frozen E035 science')
    return dict(scientific, **own)


def freeze():
    """Verify unchanged science and every explicitly admitted operational member."""
    for n, b in effective().items():
        if binding(ROOT / n) != b: raise ValueError('Exact taxonomy source changed: ' + n)
    return binding(ROOT / 'experiments/E037-native-taxonomy/source-lock.json')

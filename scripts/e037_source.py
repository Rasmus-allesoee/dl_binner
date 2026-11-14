"""Standard-library E037 source admission, usable before the owned wheel exists."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).absolute().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from e024_coverage import binding


def freeze():
    """Verify all original E035 bytes and the prospectively frozen E037 wrapper."""
    old = ROOT / 'experiments/E035-confidence-taxonomy/source-lock.json'
    new = ROOT / 'experiments/E037-native-taxonomy/source-lock.json'
    lock = json.loads(new.read_text())
    if lock['scientific_source_lock'] != binding(old): raise ValueError('Original E035 source lock changed')
    if lock['scientific_candidate_lock'] != binding(ROOT / 'experiments/E035-confidence-taxonomy/candidate-lock.json'):
        raise ValueError('Original E035 scientific candidate changed')
    scientific = json.loads(old.read_text())['files']
    if any(lock['files'][n] != scientific[n] for n in set(lock['files']) & set(scientific)):
        raise ValueError('An operational lock cannot override frozen E035 science')
    for n, b in dict(scientific, **lock['files']).items():
        if binding(ROOT / n) != b: raise ValueError('Exact taxonomy source changed: ' + n)
    return binding(new)

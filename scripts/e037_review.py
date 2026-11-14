#!/usr/bin/env python3
"""Read new admitted taxonomy outputs through unchanged conservative evaluators.

Cloud shutdown/delivery, every retained byte/alias, financial scope, full native
source/runtime/reference/schedule admission must be independently established.
Exact whole-mode nulls reuse old summaries; this program refuses to rescore them.
"""
import argparse
import json
from pathlib import Path
import sys

import dl_binner as _owned_product
ROOT = Path(__file__).absolute().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from e024_coverage import binding


def contract(base, staged, unit, role, features, comparison, engineering=False):
    """Admit the new operational scope around the original E035 science reader."""
    from e035_review import contract as original
    root = Path(staged) / 'work' / unit
    if (root / 'student/exact-null.json').exists():
        raise ValueError('Exact accepted taxonomy null: verify complete byte union and reuse E032 summary; do not rescore')
    result = original(base, staged, unit, role, features, comparison, engineering)
    if not engineering:
        admission = json.loads((Path(base) / 'admission.json').read_text())
        if (admission.get('E037_source_lock') != binding(ROOT / 'experiments/E037-native-taxonomy/source-lock.json')
                or admission.get('E037_native_complete_reference_classifier_and_schedule_verified') is not True):
            raise ValueError('Independent E037 full native admission missing')
    result[-1].update(E037_science='unchanged E035 adapter around fixed E031 / E032; E036 not stacked',
                      reference_assisted=True, unseen_genome_claim=False, original_Mac_tolerance_unchanged=True)
    return result


def review(base, staged, unit, features, marker_clean, truth_root, output):
    """Evaluate only new pre/post outputs; preserve all old metrics and truth rules."""
    import e031_review as accepted
    old = accepted.contract
    try:
        accepted.contract = contract
        return accepted.review(base, staged, unit, 'student', features, 'learning', marker_clean, truth_root, output)
    finally: accepted.contract = old


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for n in ['base', 'staged', 'features', 'marker-clean', 'truth-root', 'output']: p.add_argument('--' + n, type=Path, required=True)
    p.add_argument('--unit', choices=['E009-noGLM', 'E009-GLM', 'oral-noGLM'], required=True); a = p.parse_args()
    review(a.base, a.staged, a.unit, a.features, a.marker_clean, a.truth_root, a.output)

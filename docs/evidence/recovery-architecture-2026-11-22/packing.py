"""Measure retrospective opportunity in reviewed Oral winner bins. Print JSON to stdout.

Run from the repository root with NumPy and SciPy (HiGHS MILP). Reads local closed
reviews and original assignments. Uses provided-origin labels for diagnosis only.
Writes no bins and never sends labels to a binner. Different objectives have
different optimal solutions. Unchosen contigs are allowed to remain unassigned.
"""
import csv
import hashlib
import itertools
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
import scipy
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix


LOCAL = Path('artifacts')
EXP = Path('experiments')
OLD = LOCAL / 'e032-biological-candidate-selection/inspection'
NEW = LOCAL / 'e042-whole-anchor-completion'
OTHER = LOCAL / 'e040-taxonomy-and-native-reference'
files = {}


def bound_bytes(path, expected=None):
    """Fingerprint input bytes and, when supplied, verify the historical receipt."""
    raw = path.read_bytes()
    record = dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
    if expected is not None and record != expected:
        raise ValueError(f'Input differs from review: {path}')
    files[str(path)] = record
    return raw


def read(path, expected=None):
    """Read JSON from a fingerprinted input."""
    return json.loads(bound_bytes(path, expected))


def load_inputs():
    """Bind the common contig axis, candidate weights and frozen fragment calls."""
    old = read(EXP / 'E032-biological-candidate-selection/comparison-review.json')
    new = read(EXP / 'E042-whole-anchor-completion/comparison-review.json')
    mixed = read(EXP / 'E040-taxonomy-and-native-references/comparison-review.json')
    fragments = read(EXP / 'E042-whole-anchor-completion/oral-fragment-audit.json',
                     new['oral_locus_audit'])['T90_fragment_dependence']
    sources = {}
    for name, directory, part, receipt in [
        ('E032', OLD, OLD / 'verified-all/work/oral-noGLM/select/result/post-partition.json',
         old['raw_reviews']['oral-noGLM']),
        ('E042', NEW / 'review', NEW / 'inspection/restored/work/oral-noGLM/selection/post-partition.json',
         new['modes']['oral-noGLM']['raw_review'])]:
        arm = read(directory / 'review-oral-noGLM/review.json', receipt)['arms']['post']
        sources[name] = (part, arm['partition'], arm['evaluation']['origin']['recovery'])

    for name, unit, part in [
        ('E040_taxonomy', 'oral-taxonomy', OTHER / 'inspection-20261122/oral-taxonomy/restored/work/work/oral-noGLM/select/result/post-partition.json'),
        ('SemiBin2_2500', 'semibin-oral', OTHER / 'review-20261122/semibin-oral/post-oracle-partition.json')]:
        record = mixed['artifacts'][unit]
        path = Path(record['review_path'])
        arm = read(path, record['review'])['arms']['post']
        metrics = arm['primary']['origin']
        table = path.parent / 'post-bin-quality-provided_origin.tsv'
        quality = {int(row['bin_id']): row for row in csv.DictReader(
            bound_bytes(table, arm['secondary']['provided_origin']['table']).decode().splitlines(), delimiter='\t')}
        scores = read(path.parent / 'post-oracle/evaluation.json')['origin']['recovery']
        assert sum(r['recovered_bp'] for r in scores) == metrics['recovered_bp']
        for row in scores:
            if row['recovered_bp']:
                bin_row = quality[row['best_bin']]
                assert (bin_row['dominant_origin'], int(bin_row['source_union_bp'])) == (row['genome'], row['recovered_bp'])
                assert int(bin_row['bp']) >= 200000 and float(bin_row['confirmed_purity']) >= .95
        sources[name] = (part, None, scores)

    candidates, assignment = [], {}
    references = axis = None
    for name, (path, receipt, scores) in sources.items():
        part = read(path, receipt)
        if axis is None:
            axis = part['ids']
            assert len(set(axis)) == len(axis) == 1_286_547
        assert part['ids'] == axis
        labels = np.asarray(part['assignment'])
        assert len(labels) == len(axis) and np.all(labels >= -1)
        if name == 'SemiBin2_2500':
            folder = OTHER / 'inspection-20261122/semibin-oral/restored/work'
            receipt = read(folder / 'audit.json')['post']['partition']
            table = folder / 'post-full-assignments.tsv'
            assert bound_bytes(table, receipt)
            with table.open() as stream:
                native = csv.DictReader(stream, delimiter='\t')
                for row, ident, index in zip(native, axis, labels, strict=True):
                    assert row['contig_id'] == ident and int(row['bin_id'] or -1) == index
        ref = {r['genome']: r['reference_bp'] for r in scores}
        assert len(ref) == len(scores) == 799 and (references is None or references == ref)
        references = ref
        lookup = np.full(labels.max() + 2, -1, dtype=np.int32)
        sizes = np.bincount(labels[labels >= 0])
        for r in scores:
            bp = r['recovered_bp']
            if not bp:
                continue
            genome, index = r['genome'], r['best_bin']
            assert bp <= r['assembly_confirmed_bp'] <= ref[genome]
            assert 0 <= index < len(sizes) and sizes[index] and lookup[index] == -1
            assert r['confirmed_purity'] >= .95
            call = fragments[name]['targets'].get(genome)
            t90 = 10 * bp >= 9 * ref[genome]
            assert t90 == (call is not None)
            if call:
                assert (call['bin'], call['rows'], call['full']) == (index, sizes[index], ref[genome])
            lookup[index] = len(candidates)
            candidates.append((name, genome, bp, t90, bool(call and call['class'] == 'multi_contig_required')))
        assignment[name] = lookup[labels]  # final sentinel corresponds to -1
    assert sum(references.values()) == 2_083_072_211
    return candidates, assignment, references


def conflicts(candidates, assignment):
    """Forbid alternatives sharing a target or any actual contig, across all sources."""
    by_target = defaultdict(list)
    for j, (_, genome, *_) in enumerate(candidates):
        by_target[genome].append(j)
    edges = {pair for group in by_target.values() for pair in itertools.combinations(group, 2)}
    n = len(candidates)
    for left, right in itertools.combinations(assignment.values(), 2):
        shared = (left >= 0) & (right >= 0)
        codes = np.unique(left[shared].astype(np.int64) * n + right[shared])
        edges.update(divmod(int(v), n) for v in codes)
    return sorted(edges)


def optimize(candidates, assignment, edges, names, field):
    """Maximize credited bp or target count. Independently check the integral witness."""
    n = len(candidates)
    weights = np.array([int(c[field]) if c[0] in names else 0 for c in candidates])
    eligible = weights > 0
    pairs = [(a, b) for a, b in edges if eligible[a] and eligible[b]]
    matrix = coo_matrix((np.ones(2 * len(pairs)), (np.repeat(np.arange(len(pairs)), 2),
                        np.asarray(pairs, dtype=np.int32).ravel())), shape=(len(pairs), n)).tocsr()
    res = milp(-weights.astype(float), integrality=np.ones(n), bounds=Bounds(0, eligible.astype(int)),
               constraints=LinearConstraint(matrix, -np.inf, 1), options={'mip_rel_gap': 0})
    if not res.success:
        raise RuntimeError(res.message)
    chosen = np.rint(res.x).astype(bool)
    value = int(weights[chosen].sum())
    assert abs(value + res.mip_dual_bound) < 0.1 and np.allclose(chosen, res.x)
    assert len({c[1] for ok, c in zip(chosen, candidates) if ok}) == chosen.sum()
    mask = np.append(chosen, False)
    assert np.max(sum(mask[rows].astype(np.int8) for rows in assignment.values())) <= 1
    best = defaultdict(int)
    for c, w in zip(candidates, weights):
        best[c[1]] = max(best[c[1]], int(w))
    return {'disjoint': value, 'ignoring_conflicts': sum(best.values())}


def main():
    """Report whole-bin opportunity in three nested portfolios and all four singletons."""
    candidates, assignment, references = load_inputs()
    edges = conflicts(candidates, assignment)
    names = list(assignment)
    groups = [[name] for name in names] + [names[:2], names[:3], [*names[:2], names[-1]], names]
    results = {}
    for group in groups:
        results['+'.join(group)] = {
            metric: optimize(candidates, assignment, edges, group, field)
            for metric, field in [('R95_bp', 2), ('T90', 3), ('T90_multiple_required', 4)]}
    print(json.dumps(dict(truth='Oral provided origin; archived post winners only',
                          full_reference_bp=sum(references.values()), candidates=len(candidates),
                          scipy=scipy.__version__, results=results, inputs=files), indent=2))


if __name__ == '__main__':
    main()

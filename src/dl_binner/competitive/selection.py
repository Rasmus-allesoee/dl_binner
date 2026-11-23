"""Select mutually compatible complete alternatives with a feasible parent incumbent."""

from collections import defaultdict
from math import fsum

import numpy as np


def select(groups, scores, families, lengths, original_names):
    """Solve small overlap components exactly; retain feasible bounds for larger components."""
    weights = np.asarray(scores, float)
    if (len(groups) != len(families) or weights.shape != (len(groups),)
            or not np.isfinite(weights).all()):
        raise ValueError('Invalid whole-bin utility')
    parent = list(range(len(groups)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    first = {}
    for i, group in enumerate(groups):
        if not group or len(group) != len(set(group)) or min(group) < 0 or max(group) >= len(lengths):
            raise ValueError('Invalid whole alternative')
        for row in group:
            if row in first:
                parent[root(i)] = root(first[row])
            else:
                first[row] = i
    components = defaultdict(list)
    for i in range(len(groups)):
        components[root(i)].append(i)
    chosen, reports = [], []
    for nodes in components.values():
        order = sorted((i for i in nodes if weights[i] > 0), key=lambda i: (-weights[i], i))

        def fill(initial):
            used, result = set(), []
            for i in initial:
                if not used.isdisjoint(groups[i]):
                    raise ValueError('Overlapping original partition')
                used.update(groups[i])
                result.append(i)
            for i in order:
                if used.isdisjoint(groups[i]):
                    used.update(groups[i])
                    result.append(i)
            return sorted(result)

        def value(indices):
            return fsum(weights[i] for i in indices)

        greedy = fill([])
        options = [fill([i for i in nodes if name in families[i] and weights[i] > 0]) for name in original_names]
        best = max([*options, greedy], key=value)
        bound = defaultdict(float)
        for i in nodes:
            rate = weights[i] / sum(int(lengths[q]) for q in groups[i])
            for q in groups[i]:
                bound[q] = max(bound[q], rate)
        upper = sum(lengths[q]*v for q, v in bound.items())
        if len(nodes) <= 18:
            remaining = np.cumsum([weights[i] for i in reversed(order)])[::-1]

            def search(k, used, selected, score):
                nonlocal best
                if k == len(order):
                    if score > value(best):
                        best = sorted(selected)
                    return
                if score + remaining[k] < value(best):
                    return
                i = order[k]
                if used.isdisjoint(groups[i]):
                    search(k+1, used.union(groups[i]), [*selected, i], score+weights[i])
                search(k+1, used, selected, score)

            search(0, set(), [], 0.)
            upper = value(best)
        chosen.extend(best)
        reports.append(dict(candidates=len(nodes), exact=len(nodes) <= 18,
                            greedy=value(greedy), objective=value(best), upper=float(upper)))
    return sorted(chosen), reports

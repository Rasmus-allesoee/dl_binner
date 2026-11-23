"""Immutable parents, independent composition/depth basins and batched home alternatives."""

from collections import defaultdict
import hashlib

import numpy as np

from .profiles import Homes, Index, relation


def add(bank, rows, kind):
    """Deduplicate identical memberships while retaining every generating family."""
    key = tuple(sorted(rows))
    if key:
        bank.setdefault(key, set()).add(kind)


def basins(e):
    """Build sparse raw-view landmark communities and attach remaining parents by vote."""
    from igraph import Graph
    import leidenalg

    landmarks = sorted(sorted(range(len(e.ids)), key=lambda i: hashlib.sha256(e.ids[i].encode()).digest())[:2048])
    if not landmarks:
        return []
    pools = []
    edges = defaultdict(float)
    for values, ok in e.channels()[:2]:
        active = [i for i in landmarks if ok[i]]
        index = Index(values[active], active)
        pools.append((values, ok, index))
        for i in active:
            if not values[i].any():  # co-absence gives no edge
                continue
            for rank, j in enumerate(index.nearest(values[i], 8, {i})):
                if values[j].any():
                    edges[tuple(sorted((i, j)))] += 1/(rank + 1)
    at = {i: k for k, i in enumerate(landmarks)}
    graph = Graph(n=len(landmarks), edges=[(at[i], at[j]) for i, j in sorted(edges)])
    labels = list(range(len(landmarks)))
    if edges:
        labels = leidenalg.find_partition(graph, leidenalg.RBConfigurationVertexPartition,
                                           weights=[edges[p] for p in sorted(edges)],
                                           resolution_parameter=.55, seed=11).membership
    groups = defaultdict(list)
    for i, label in zip(landmarks, labels):
        groups[label].append(i)
    for i in range(len(e.ids)):
        if i in at:
            continue
        votes = defaultdict(float)
        for x, ok, index in pools:
            if ok[i] and x[i].any():
                for rank, j in enumerate(index.nearest(x[i], 4)):
                    if x[j].any():
                        votes[labels[at[j]]] += 1/(rank + 1)
        if votes:
            groups[min(votes, key=lambda b: (-votes[b], b))].append(i)
    return [tuple(sorted(g)) for g in groups.values()]


def split(e, group, markers):
    """Offer complete binary splits from distant raw modes and repeated reliable families."""
    if len(group) < 3:
        return
    rows = np.asarray(group)
    # Exposure-weighted seeds; flat or unavailable views cannot create a split.
    def distances(q):
        d, weight = np.zeros(len(rows)), np.zeros(len(rows))
        for values, ok, scale in ((e.comp, e.comp[rows].any(1), 1.),
                                  (e.depth, e.measured[rows], max(1, e.depth.shape[1])**.5)):
            if values is e.depth:
                if not e.measured[q]:
                    continue
                if not values[q].any():
                    ok = ok & values[rows].any(1)
            elif not values[q].any():
                continue
            d[ok] += np.linalg.norm(values[rows[ok]] - values[q], axis=1) / scale
            weight += ok
        return np.divide(d, weight, out=np.zeros_like(d), where=weight > 0)
    a = int(np.argmax(e.bp[rows]))
    b = int(np.argmax(distances(rows[a])))
    pairs = [(rows[a], rows[b], 'mode_split')]
    families = defaultdict(list)
    for i in rows:
        for f in markers.get(int(i), ()):
            families[f].append(i)
    repeated = sorted((v for v in families.values() if len(v) >= 2),
                      key=lambda v: (-len(v), tuple(v)))
    if repeated:
        seeds = sorted(repeated[0], key=lambda i: (-e.bp[i], i))
        pairs.append((seeds[0], seeds[1], 'marker_split'))
    for a, b, kind in pairs:
        if a == b:
            continue
        da, db = distances(a), distances(b)
        if kind == 'mode_split' and np.max(np.abs(da-db)) < .12:
            continue
        side = da <= db
        side[rows == a], side[rows == b] = True, False
        yield tuple(rows[side]), tuple(rows[~side]), kind


def generate(e, originals, markers, scorer, independent=True, exact=False):
    """Propose once from fixed profiles. Preserve originals, both split children and donors."""
    bank = {}
    for name, groups in sorted(originals.items()):
        seen = set()
        for g in groups:
            if not g or len(set(g)) != len(g) or seen.intersection(g) or min(g) < 0 or max(g) >= len(e.ids):
                raise ValueError('Invalid original partition')
            seen.update(g)
            add(bank, g, name)
    if independent:
        for g in basins(e):
            if e.bp[list(g)].sum() >= 10000:
                add(bank, g, 'basin')
        frontier = sorted(bank)
        visited = set()
        for level in range(2):
            children = set()
            for g in frontier:
                visited.add(g)
                for left, right, kind in split(e, g, markers if level == 0 else {}):
                    add(bank, left, kind)
                    add(bank, right, kind)
                    if kind == 'mode_split':
                        children.update((left, right))
            # A first binary split can isolate an intact outlier and still leave two
            # genomes together. Keep intermediate alternatives and split each child once.
            frontier = sorted(children - visited)
    groups = sorted(bank)
    homes = Homes(e, groups, exact)
    additions, votes, traces = defaultdict(list), defaultdict(list), []
    for q in range(len(e.ids)):
        found = homes.shortlist(q)
        hs = list(found)
        winner, probs = -1, np.ones(1)
        if hs:
            seq, aux = map(np.stack, zip(*(relation(e, q, homes.samples[h]) for h in hs)))
            winner, probs = scorer.competition(seq, aux)
        chosen = hs[winner] if winner >= 0 else -1
        traces.append((hs, list(found.values()), probs, chosen))
        if chosen >= 0:
            votes[chosen].append(q)
            if chosen not in homes.owners[q]:
                additions[chosen].append(q)
    for a, b in homes.reciprocal_disjoint_pairs():
        add(bank, (*groups[a], *groups[b]), 'reciprocal_union')
    for h, incoming in additions.items():
        add(bank, (*groups[h], *incoming), 'completion')
    for h, assigned in votes.items():
        add(bank, assigned, 'competitive_members')
    for name, parents in originals.items():
        for g in parents:
            # Preserve the donor remainder as a compatible whole alternative after transfers.
            residual = [q for q in g if traces[q][3] < 0 or traces[q][3] in homes.owners[q]]
            add(bank, residual, 'donor_remainder')
    return bank, groups, traces

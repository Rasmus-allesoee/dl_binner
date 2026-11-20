"""Competitive fragment assignment around immutable cores and retained graphs."""
from collections import Counter
import math

from numba import njit
import numpy as np

from ..construction import grouping as legacy
from ..information.grouping import require
from . import grouping as selection


POLICY = dict(version=1, seed=11, anchor_vote=.5, min_support=2,
              move_vote=2/3, profile_margin=.05, release_support=1/3,
              reliable_marker=.75, single_pass=True)


@njit(cache=True)
def weight_rows(neighbors, distances):
    """Give each nonempty cached neighbor row one unit of total vote."""
    weights = 1 / np.maximum(distances, 1e-6)
    for i in range(len(neighbors)):
        total = weights[i].sum()
        if total > 0:
            weights[i] /= total
    return weights


@njit(cache=True)
def root(parent, i):
    """Read and compress one component representative."""
    while parent[i] != i:
        parent[i] = parent[parent[i]]
        i = parent[i]
    return i


@njit(cache=True)
def core_rows(labels, lengths, a, wa, b, wb, majority, minimum):
    """Pick one largest supported shared-edge component within each old bin."""
    n = len(labels)
    supported = np.zeros(n, np.bool_)
    for i in range(n):
        if labels[i] < 0:
            continue
        av, bv = 0., 0.
        first, second = -1, -1
        for j, q in enumerate(a[i]):
            if labels[i] == labels[q]:
                av += wa[i, j]
                if first < 0:
                    first = q
                elif first != q:
                    second = q
        for j, q in enumerate(b[i]):
            if labels[i] == labels[q]:
                bv += wb[i, j]
                if first != q:
                    second = q
        supported[i] = second >= 0 and av > majority and bv > majority
    parent = np.arange(n)
    for i in range(n):
        if not supported[i]:
            continue
        for q in a[i]:
            if not supported[q] or labels[i] != labels[q]:
                continue
            for other in b[i]:
                if other == q:
                    ri, rq = root(parent, i), root(parent, q)
                    parent[max(ri, rq)] = min(ri, rq)
                    break
    mass = np.zeros(n, np.int64)
    count = np.zeros(n, np.int64)
    for i in range(n):
        if supported[i]:
            ri = root(parent, i)
            mass[ri] += lengths[i]
            count[ri] += 1
    top = np.full(n, -1, np.int64)
    for i in range(n):
        if count[i] < minimum:
            continue
        label = labels[i]
        previous = top[label]
        if previous < 0 or mass[i] > mass[previous]:
            top[label] = i
    anchors = np.full(n, -1, np.int64)
    for i in range(n):
        if supported[i] and root(parent, i) == top[labels[i]]:
            anchors[i] = labels[i]
    return anchors


@njit(cache=True)
def competition(labels, anchors, a, wa, b, wb, majority, vote, minimum):
    """Collect unique two-geometry proposals from the unchanged anchor snapshot."""
    n = len(labels)
    destinations = np.full(n, -1, np.int64)
    support = np.zeros((n, 4), np.float64)
    for i in range(n):
        if anchors[i] >= 0:
            continue
        # A strict majority in each view implies at most one qualifying bin.
        for geometry in range(2):
            graph, weights = (a, wa) if geometry == 0 else (b, wb)
            for j, q in enumerate(graph[i]):
                if labels[i] >= 0 and anchors[q] == labels[i]:
                    support[i, geometry] += weights[i, j]
        for q in a[i]:
            target = anchors[q]
            if target < 0 or target == labels[i]:
                continue
            v0, v1 = 0., 0.
            other = False
            for j, r in enumerate(a[i]):
                if anchors[r] == target:
                    v0 += wa[i, j]
                    other |= r != q
            if v0 <= majority:
                continue
            for j, r in enumerate(b[i]):
                if anchors[r] == target:
                    v1 += wb[i, j]
                    other |= r != q
            if v1 > majority and (v0 + v1) / 2 >= vote and (minimum <= 1 or other):
                destinations[i] = target
                support[i, 2] = v0
                support[i, 3] = v1
                break
    return destinations, support


def centers(anchors, coords, weights, measured, positive):
    """Retain only anchor profile means and measured-positive availability per bin."""
    order, groups = selection.group_layout(anchors)
    profiles = {}
    for b, lo, hi in groups:
        rows = order[lo:hi]
        mean = tuple(np.average(x[rows], axis=0, weights=w[rows]) if w[rows].sum() else None
                     for x, w in zip(coords, weights))
        profiles[b] = (mean, bool(measured[rows].any()), bool(positive[rows].any()))
    return profiles


def affinities(row, group, coords, measured, positive, radii, active):
    """Use E032 profile scales; absence/co-zero yields an unavailable channel."""
    means, obs, pos = group
    comp = 1 / (1 + float(np.square(coords[0][row]-means[0]).sum())/radii[0]) if active[0] else None
    depth = None
    if active[1] and measured[row] and obs and (positive[row] or pos):
        depth = 1 / (1 + float(np.square(coords[1][row]-means[1]).sum())/radii[1])
    return comp, depth


def proposals(labels, anchors, profiles, votes, dest, coords, measured, positive, radii, active, policy):
    """Decide proposals from fixed centers, retaining an explicit no-evidence option."""
    result = {}
    for i in np.flatnonzero(anchors < 0):
        home, target = int(labels[i]), int(dest[i])
        if home >= 0 and home not in profiles:
            continue
        if home < 0 and target < 0:
            continue
        a = affinities(i, profiles[home], coords, measured, positive, radii, active) if home >= 0 else (None, None)
        if target >= 0:
            b = affinities(i, profiles[target], coords, measured, positive, radii, active)
            pairs = [(after, before) for before, after in zip(a, b) if before is not None and after is not None]
            supported = b[0] is not None and all(s >= .5 for s in b if s is not None)
            better = pairs and all(x + 1e-12 >= y for x, y in pairs) and any(x-y >= policy['profile_margin'] for x, y in pairs)
            ok = supported and (home < 0 or better)
            action = 'proposed' if ok else 'profile_abstention'
        elif (home >= 0 and not votes[i, :2].any() and all(s is not None and s < policy['release_support'] for s in a)):
            b, action = (None, None), 'proposed'
        else:
            continue
        result[int(i)] = dict(source=home, destination=target, vote=votes[i].tolist(),
                              source_profile=list(a), destination_profile=list(b), decision=action)
    return result


def marker_counts(rows, calls, reliable):
    """Count reliability-filtered physical loci per marker family."""
    return Counter(f for i in rows for f, weights in calls[i].items() for w in weights if w >= reliable)


def accept_batches(labels, anchors, lengths, calls, decisions, policy):
    """Guard outgoing and incoming batches independently against the original bins.

    Removing a subset of an admitted outgoing batch still preserves marker
    breadth and the size floor. Incoming additions may not rely on concomitant
    departures to avoid redundant reliable marker copies.
    """
    order, ranges = selection.group_layout(labels)
    bins = {b: order[lo:hi] for b, lo, hi in ranges}
    x = selection.policy()
    outgoing, incoming = {}, {}
    for i, r in decisions.items():
        if r['decision'] == 'proposed' and r['source'] >= 0:
            outgoing.setdefault(r['source'], []).append(i)
    rejections = {}
    for b, moving in outgoing.items():
        retained = np.setdiff1d(bins[b], moving, assume_unique=True)
        before = marker_counts(bins[b], calls, policy['reliable_marker'])
        keep = marker_counts(retained, calls, policy['reliable_marker'])
        # An existing marker-negative bin can be below the no-marker floor if
        # it was originally supported by weaker calls. Do not shrink it further.
        floor = x['min_bin_bp'] if before else min(x['marker_negative_min_bp'], int(lengths[bins[b]].sum()))
        if lengths[retained].sum() < floor or set(before) - set(keep):
            rejections.update({i: 'donor_size_or_marker_abstention' for i in moving})
    for i, r in decisions.items():
        if r['decision'] == 'proposed' and i not in rejections and r['destination'] >= 0:
            incoming.setdefault(r['destination'], []).append(i)
    for b, moving in incoming.items():
        before = marker_counts(bins[b], calls, policy['reliable_marker'])
        added = marker_counts(moving, calls, policy['reliable_marker'])
        if any(before[f] + copies > max(1, before[f]) for f, copies in added.items()):
            rejections.update({i: 'receiver_duplicate_marker_abstention' for i in moving})
    after = labels.copy()
    for i, r in decisions.items():
        if r['decision'] != 'proposed':
            continue
        if i in rejections:
            r['decision'] = rejections[i]
            continue
        after[i] = r['destination']
        r['decision'] = 'released' if after[i] < 0 else 'recruited' if labels[i] < 0 else 'reassigned'
    require(np.array_equal(after[anchors >= 0], labels[anchors >= 0]), 'Immutable core moved')
    require(np.array_equal(np.unique(after[after >= 0]), np.unique(labels[labels >= 0])),
            'Existing whole-bin option disappeared')
    return after


def reassign(data, valid, selected, original, evidence, neighbors):
    """Refine only original contig memberships, returning decisions and fixed anchors."""
    policy = dict(POLICY)
    require(np.array_equal(np.sort(selected), np.flatnonzero(valid))
            and np.array_equal(np.asarray(original['valid']), valid), 'Original/geometry eligible axes differ')
    require(len(neighbors) == 2 and np.all(data['lengths'][selected] > 0), 'Invalid cache or contig lengths')
    n = len(selected)
    # A full, validated cache is expected. This independent shape/index check
    # also guards the compiled, bounds-check-free routines.
    graphs, weights = [], []
    for nn, dd in neighbors:
        nn, dd = np.asarray(nn), np.asarray(dd)
        require(nn.shape == dd.shape and nn.shape[0] == n and nn.ndim == 2 and nn.dtype.kind in 'iu'
                and np.all((nn >= 0) & (nn < n)) and np.all(np.isfinite(dd) & (dd >= 0))
                and not np.any(nn == np.arange(n)[:, None]), 'Invalid retained neighbor axes')
        graphs.append(np.ascontiguousarray(nn, dtype=np.int64))
        weights.append(weight_rows(graphs[-1], np.ascontiguousarray(dd, dtype=np.float64)))
    require(all(math.isfinite(float(v.sum())) for v in weights), 'Retained weights are not finite')
    labels = np.asarray(original['assignment'], dtype=np.int64)[selected]
    lengths = np.asarray(data['lengths'][selected], dtype=np.int64)
    coords, mass, observed, positive, radii, active, calibration = legacy.profiles(data, valid, selected, graphs[0], legacy.policy())
    args = (graphs[0], weights[0], graphs[1], weights[1])
    anchors = core_rows(labels, lengths, *args, policy['anchor_vote'], policy['min_support'])
    profile = centers(anchors, coords, mass, observed, positive)
    dest, votes = competition(labels, anchors, *args, policy['anchor_vote'], policy['move_vote'], policy['min_support'])
    decisions = proposals(labels, anchors, profile, votes, dest, coords, observed, positive, radii, active, policy)
    ids = data['ids'][selected]
    calls = [evidence['calls'].get(q, {}) for q in ids]
    after = accept_batches(labels, anchors, lengths, calls, decisions, policy)
    complete = np.asarray(original['assignment'], dtype=np.int64).copy()
    complete[selected] = after
    reasons = list(original['reason'])
    for i in np.flatnonzero(after != labels):
        reasons[selected[i]] = 'released_from_incompatible_core' if after[i] < 0 else ''
    # Preserve bin IDs and the old rows' reasons for exact no-evidence fallback.
    part = dict(ids=original['ids'], assignment=complete.tolist(), valid=original['valid'],
                reason=reasons, clusters=original['clusters'], unassigned=int((complete < 0).sum()))
    trace = [dict(row=int(selected[i]), **r) for i, r in decisions.items()]
    return part, trace, selected[anchors >= 0], calibration

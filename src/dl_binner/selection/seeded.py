"""Propose cross-bin alternatives from retained, source-blind contig evidence."""
from collections import Counter
from dataclasses import dataclass
import hashlib
import time

from numba import njit
import numpy as np
from scipy.sparse import csr_matrix

from ..candidate.grouping import canonical_partition
from ..construction import grouping as profiles
from ..information.grouping import require
from ..io import emit
from . import grouping as selector


POLICY = dict(version=1, reliable_locus=.75, min_seed_families=2,
              max_degree=16, growth_waves=3, max_rows=1024,
              max_profile_radius=2., whole_parent_fraction=2/3,
              membership_budget_per_eligible=96)


@njit(cache=True)
def strongest(indptr, indices, strength, degree):
    """Return bounded, deterministic endpoint rows from ordered sparse evidence."""
    result = np.full((len(indptr)-1, degree), -1, np.int32)
    for row in range(len(result)):
        lo, hi = indptr[row], indptr[row+1]
        order = np.argsort(-strength[lo:hi], kind='mergesort')[:degree]
        result[row, :len(order)] = indices[lo+order]
    return result


def supported_links(neighbors, n):
    """Build the sparse rank-weighted consensus from two retained geometries."""
    require(len(neighbors) == 2, 'Two retained neighbor geometries required')
    views = []
    for indices, distances in neighbors:
        indices, distances = np.asarray(indices), np.asarray(distances)
        require(indices.ndim == 2 and indices.shape == distances.shape
                and indices.shape[0] == n and indices.dtype.kind in 'iu'
                and np.all((indices >= 0) & (indices < n))
                and not np.any(indices == np.arange(n)[:, None])
                and np.all(np.isfinite(distances) & (distances >= 0)),
                'Malformed retained neighbor graph')
        width = indices.shape[1]
        ordered = np.sort(indices, axis=1)
        require(not np.any(ordered[:, 1:] == ordered[:, :-1]),
                'Duplicate retained neighbor endpoint')
        # Both producers already retain nearest-first rows. Positional weights
        # avoid comparing distance magnitudes from different geometries.
        strength = np.tile(1/np.arange(1, width+1, dtype=np.float32), n)
        view = csr_matrix((strength, indices.astype(np.int32).ravel(),
                           np.arange(n+1, dtype=np.int64)*width), shape=(n, n))
        view.sort_indices()
        views.append(view)
    a, b = views
    union = a.minimum(b).maximum(a.minimum(a.T)).maximum(b.minimum(b.T))
    union = union.maximum(union.T)
    union.sort_indices()
    return union


def supported_graph(neighbors, n):
    """Project rank-weighted consensus to the E041 fixed per-row bound."""
    union = supported_links(neighbors, n)
    rows = strongest(union.indptr, union.indices, union.data, POLICY['max_degree'])
    return rows, dict(supported_directed_edges=int(union.nnz),
                      retained_directed_edges=int(np.count_nonzero(rows >= 0)),
                      neighbor_widths=[x[0].shape[1] for x in neighbors])


def marker_index(ids, evidence):
    """Index reliable physical loci once, preserving independent same-family copies."""
    family = {}
    offsets = [0]
    loci = []
    for contig in ids:
        for name, weights in sorted(evidence['calls'].get(contig, {}).items()):
            for weight in weights:
                if weight >= POLICY['reliable_locus']:
                    loci.append(family.setdefault(name, len(family)))
        offsets.append(len(loci))
    return np.array(offsets, np.int64), np.array(loci, np.int32), len(family)


@njit(cache=True)
def compatible(seed, other, comp, depth, measured, positive, limits, active):
    """Compare a row to the fixed seed in observed composition and depth."""
    if active[0]:
        delta = 0.
        for c in range(comp.shape[1]):
            delta += (comp[seed, c]-comp[other, c])**2
        if delta > limits[0]:
            return False
    if active[1] and measured[seed] and measured[other] and (positive[seed] or positive[other]):
        delta = 0.
        for c in range(depth.shape[1]):
            delta += (depth[seed, c]-depth[other, c])**2
        if delta > limits[1]:
            return False
    return True


@njit(cache=True)
def novel(row, offsets, loci, occupied):
    """Check reliable loci against the accumulated proposal, including local copies."""
    start, end = offsets[row], offsets[row+1]
    for at in range(start, end):
        family = loci[at]
        if occupied[family]:
            return False
        for earlier in range(start, at):
            if loci[earlier] == family:
                return False
    return True


@njit(cache=True)
def grow(seed, graph, locked, seen, stamp, offsets, loci, families,
         comp, depth, measured, positive, limits, active, waves, max_rows):
    """Build one sparse, seed-centered proposal without walking through rejected rows."""
    found = np.empty(max_rows, np.int32)
    occupied = np.zeros(families, np.bool_)
    if not novel(seed, offsets, loci, occupied):
        return found[:0], occupied, False
    found[0] = seed
    occupied[loci[offsets[seed]:offsets[seed+1]]] = True
    seen[seed] = stamp
    size, begin, end = 1, 0, 1
    for _ in range(waves):
        for at in range(begin, end):
            for row in graph[found[at]]:
                if row < 0:
                    break
                if locked[row] or seen[row] == stamp:
                    continue
                seen[row] = stamp
                if not compatible(seed, row, comp, depth, measured, positive, limits, active):
                    continue
                if not novel(row, offsets, loci, occupied):
                    continue
                if size == max_rows:
                    return found, occupied, True
                found[size] = row
                occupied[loci[offsets[row]:offsets[row+1]]] = True
                size += 1
        if end == size:
            break
        begin, end = end, size
    return found[:size], occupied, False


@njit(cache=True)
def complete_parent(seed, additions, occupied, offsets, loci, comp, depth,
                    measured, positive, limits, active):
    """Admit all missing rows of a mostly reached coherent parent, or none."""
    updated = occupied.copy()
    for row in additions:
        if (not compatible(seed, row, comp, depth, measured, positive, limits, active)
                or not novel(row, offsets, loci, updated)):
            return False, occupied
        updated[loci[offsets[row]:offsets[row+1]]] = True
    return True, updated


@dataclass
class Proposal:
    """Bind one finite membership and the replacement's proxy components."""

    rows: np.ndarray
    sources: tuple
    evidence: dict


def replacement(rows, labels, parent_rows, parent_stats, context, cfg):
    """Compare an alternative and viable donor remnants to the same original DNA."""
    stats, _ = selector.measured_stats(rows, *context, cfg)
    before = 0.
    after = stats['bp']*stats['score']
    remnants = []
    touched = np.unique(labels[rows][labels[rows] >= 0]).tolist()
    for donor in touched:
        original = parent_stats[donor]
        before += original['bp']*original['score']
        remaining = np.setdiff1d(parent_rows[donor], rows, assume_unique=True)
        if len(remaining):
            residual, _ = selector.measured_stats(remaining, *context, cfg)
            after += residual['bp']*residual['score']
            remnants.append(dict(donor=donor, admissible=selector.admissible(residual, cfg),
                                  stats=residual))
    info = dict(candidate=stats, remnants=remnants, old_utility=before,
                proposed_utility=after, gain=after-before)
    if not selector.admissible(stats, cfg):
        info['decision'] = 'candidate_proxy_abstention'
    elif not all(item['admissible'] for item in remnants):
        info['decision'] = 'nonviable_parent_remnant'
    elif after <= before + cfg['update_tolerance']*max(1., abs(before), abs(after)):
        info['decision'] = 'no_proxy_gain'
    else:
        info['decision'] = 'available'
    return tuple(touched), info


def proposals(graph, context, labels, parent_rows, parent_stats, locked, cfg):
    """Explore marker seeds and retain deduplicated cross-boundary alternatives."""
    coords, _, measured, positive, lengths, ids, evidence, radii, active = context
    offsets, loci, families = marker_index(ids, evidence)
    seeds = sorted(np.flatnonzero((np.diff(offsets) > 0) & ~locked),
                   key=lambda i: (-lengths[i], ids[i]))
    limit = radii*POLICY['max_profile_radius']
    numeric = (*coords, measured, positive, limit, active)
    seen = np.zeros(len(ids), np.int64)
    result, counts, distinct = [], Counter(), {}
    memberships = 0
    budget = POLICY['membership_budget_per_eligible']*len(ids)
    min_bp = cfg['marker_negative_min_bp']
    last = time.monotonic()
    for stamp, seed in enumerate(seeds, 1):
        rows, occupied, capped = grow(seed, graph, locked, seen, stamp, offsets, loci,
                                     families, *numeric, POLICY['growth_waves'], POLICY['max_rows'])
        if not len(rows):
            counts['seed_repeated_locus'] += 1
            continue
        counts['row_cap_reached'] += int(capped)
        if int(occupied.sum()) < POLICY['min_seed_families']:
            counts['too_few_reliable_families'] += 1
            continue
        rows = rows.copy()
        completed = np.sort(rows)
        donor_rows = labels[rows]
        for donor in np.unique(donor_rows[donor_rows >= 0]):
            present = rows[donor_rows == donor]
            parent = parent_rows[int(donor)]
            remaining = len(parent)-len(present)
            if (not remaining or len(completed)+remaining > POLICY['max_rows']
                    or len(present) < 2
                    or lengths[present].sum() < POLICY['whole_parent_fraction']*parent_stats[donor]['bp']):
                continue
            additions = np.setdiff1d(parent, completed, assume_unique=True)
            admitted, occupied = complete_parent(seed, additions, occupied, offsets, loci, *numeric)
            if admitted:
                completed = np.sort(np.r_[completed, additions])
        variants = [('sparse_growth', np.sort(rows))]
        if len(completed) > len(rows):
            variants.append(('whole_parent_completion', completed))
        for kind, members in variants:
            if lengths[members].sum() < min_bp:
                counts['below_candidate_size_floor'] += 1
                continue
            previous = set(labels[members].tolist())
            if len(previous) == 1 and -1 not in previous:
                counts['within_one_old_bin'] += 1
                continue
            key = hashlib.sha256(members.astype('<i4', copy=False).tobytes()).digest()
            if key in distinct:
                require(np.array_equal(result[distinct[key]].rows, members), 'Membership hash collision')
                counts['duplicate_alternative'] += 1
                continue
            memberships += len(members)
            require(memberships <= budget, 'Frozen candidate membership budget exceeded')
            touched, info = replacement(members, labels, parent_rows, parent_stats, context, cfg)
            info.update(seed=int(seed), kind=kind, includes_unassigned=-1 in previous,
                        sources=list(touched), mass_bp=int(lengths[members].sum()))
            result.append(Proposal(members, touched, info))
            distinct[key] = len(result)-1
        if time.monotonic()-last >= 10:
            emit('cross_bin_marker_seeds', processed=stamp, total=len(seeds), candidates=len(result))
            last = time.monotonic()
    return result, dict(seeds=len(seeds), stored_memberships=memberships,
                        membership_budget=budget, discarded=dict(counts))


def select(old, candidates):
    """Apply a disjoint set of improving replacements to the unchanged old bins."""
    labels = old.copy()
    used_donors = set()
    taken = np.zeros(len(labels), bool)
    next_bin = int(max(-1, old.max(initial=-1))) + 1
    ordered = sorted((p for p in candidates if p.evidence['decision'] == 'available'),
                     key=lambda p: (-p.evidence['gain'], -p.evidence['mass_bp'],
                                    p.evidence['seed'], p.evidence['kind']))
    for p in ordered:
        if used_donors.intersection(p.sources) or taken[p.rows].any():
            p.evidence['decision'] = 'overlap_old_parent_or_contig'
            continue
        labels[p.rows] = next_bin
        p.evidence['selected_label'] = next_bin
        p.evidence['decision'] = 'selected'
        used_donors.update(p.sources)
        taken[p.rows] = True
        next_bin += 1
    require(np.all(labels[old >= 0] >= 0), 'An old assigned contig was lost')
    return labels


def construct(data, valid, selected, baseline, evidence, neighbors):
    """Generate and select alternatives using only verified E031/E032 cached inputs."""
    cfg = selector.policy()
    all_ids = data['ids'].tolist()
    ids = data['ids'][selected].tolist()
    require(np.array_equal(np.sort(selected), np.flatnonzero(valid)) and ids == sorted(ids)
            and baseline['ids'] == all_ids and np.array_equal(baseline['valid'], valid),
            'Retained baseline and fixed eligible neighbor axis differ')
    labels = np.asarray(baseline['assignment'], np.int64)[selected]
    lengths = data['lengths'][selected]
    graph, counts = supported_graph(neighbors, len(ids))
    measured = profiles.profiles(data, valid, selected, neighbors[0][0], profiles.policy())
    coords, weights, observed, positive, radii, active, calibration = measured
    context = coords, weights, observed, positive, lengths, ids, evidence, radii, active
    order, groups = selector.group_layout(labels)
    parent_rows = {b: np.sort(order[lo:hi]) for b, lo, hi in groups}
    parent_stats = {b: selector.measured_stats(rows, *context, cfg)[0]
                    for b, rows in parent_rows.items()}
    locked = np.zeros(len(ids), bool)
    for rows in parent_rows.values():
        if len(rows) == 1 and lengths[rows[0]] >= cfg['marker_negative_min_bp']:
            locked[rows] = True
    candidates, details = proposals(graph, context, labels, parent_rows, parent_stats, locked, cfg)
    result = select(labels, candidates)
    require(np.array_equal(result[locked], labels[locked]), 'An intact parent changed')
    order, groups = selector.group_layout(result)
    members = [selected[order[lo:hi]].tolist() for _, lo, hi in groups]
    part = canonical_partition(all_ids, valid, members, data['lengths'], cfg, baseline['reason'])
    require(np.all(np.asarray(part['assignment'])[selected[labels >= 0]] >= 0),
            'Canonical export lost old assigned DNA')
    for p in candidates:
        if p.evidence['decision'] == 'selected':
            p.evidence['output_label'] = part['assignment'][selected[p.rows[0]]]
    report = dict(graph=counts, generation=details, intact_parents=int(locked.sum()),
                  decisions=dict(Counter(p.evidence['decision'] for p in candidates)),
                  calibration=calibration, unchanged_parent_alternative=True,
                  use_heldout_truth=False)
    return part, candidates, report

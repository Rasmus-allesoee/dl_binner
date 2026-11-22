"""Complete intact bins with reproducibly supported, indivisible donor units."""
from collections import Counter, defaultdict
from dataclasses import dataclass

from numba import njit
import numpy as np

from ..candidate.grouping import canonical_partition
from ..construction import grouping as profiles
from ..information.grouping import require
from . import grouping as selector
from .seeded import Proposal, select, supported_links


POLICY = dict(version=1, anchor_min_bp=200000, reliable_locus=.75,
              rank_margin=1.5, donor_support_numerator=2, donor_support_denominator=3,
              max_member_radius=2., max_union_radius=1.,
              membership_budget_per_eligible=3, assigned_donor='complete_parent_only')


@dataclass
class Profile:
    """Between-contig moments and reliable marker families of one intact unit."""

    mass: np.ndarray
    mean: tuple
    scatter: np.ndarray
    positive: bool
    families: frozenset


def measure(rows, context, cfg):
    """Summarize actual parent means and cached physical loci once for this unit."""
    coords, weights, _, positive, _, _, _, _, _ = context
    _, values = selector.measured_stats(rows, *context, cfg)
    return Profile(
        np.array([w[rows].sum() for w in weights]),
        tuple(values['mean']), np.asarray(values['scatter']),
        bool(positive[rows].any()),
        frozenset(f for f, hits in values['calls'].items()
                  if any(x >= POLICY['reliable_locus'] for x in hits)))


def merge(a, b):
    """Combine weighted means and within-unit scatter without rescanning old rows."""
    mass = a.mass+b.mass
    relative = np.divide(b.mass, mass, out=np.zeros_like(mass), where=mass > 0)
    delta = tuple(y-x for x, y in zip(a.mean, b.mean))
    mean = tuple(x+r*d for x, r, d in zip(a.mean, relative, delta))
    between = np.array([np.dot(d, d) for d in delta])
    scatter = (1-relative)*a.scatter+relative*b.scatter+relative*(1-relative)*between
    return Profile(mass, mean, scatter, a.positive or b.positive, a.families | b.families)


def coherent(group, radii, active):
    """Require informative dimensions and keep union scatter on the frozen local scale."""
    informative = active & (group.mass > 0) & [True, group.positive]
    return bool(informative.any() and np.all(
        group.scatter[informative] <= POLICY['max_union_radius']*radii[informative]))


def compatible(rows, anchor, context):
    """Check each incoming row against the original anchor, not a drifting center."""
    (comp, depth), _, measured, positive, _, _, _, radii, active = context
    has_composition = bool(active[0] and anchor.mass[0] > 0)
    depth_contrast = measured[rows] & (positive[rows] | anchor.positive)
    depth_contrast &= bool(active[1] and anchor.mass[1] > 0)
    if not has_composition and not depth_contrast.all():
        return False
    limits = POLICY['max_member_radius']*radii
    if has_composition and np.any(np.square(comp[rows]-anchor.mean[0]).sum(1) > limits[0]):
        return False
    return not np.any(np.square(depth[rows[depth_contrast]]-anchor.mean[1]).sum(1) > limits[1])


@njit(cache=True)
def vote(indptr, indices, scores, anchors, margin):
    """Give each row one unambiguous cross-parent vote, using its strongest edge."""
    target = np.full(len(anchors), -1, np.int64)
    strength = np.zeros(len(anchors), np.float32)
    for row in range(len(anchors)):
        best, other = -1, -1
        first, second = 0., 0.
        for j in range(indptr[row], indptr[row+1]):
            anchor = anchors[indices[j]]
            if anchor < 0 or anchor == anchors[row]:
                continue
            score = scores[j]
            if anchor == best:
                first = max(first, score)
            elif score > first:
                other, second = best, first
                best, first = anchor, score
            elif anchor == other or score > second:
                other, second = anchor, max(score, second)
        if first > 0 and first >= margin*second:
            target[row] = best
            strength[row] = first
    return target, strength


def packets(home, target, confidence, lengths, mass, anchors):
    """Nominate atomic donors by a supermajority of their complete base mass."""
    support = Counter()
    weighted = Counter()
    direct = defaultdict(list)
    for row in np.flatnonzero(target >= 0):
        donor, destination = int(home[row]), int(target[row])
        bp = int(lengths[row])
        if donor < 0:
            direct[destination].append((int(row), bp, float(confidence[row]), -1))
        else:
            support[(donor, destination)] += bp
            weighted[(donor, destination)] += bp*float(confidence[row])
    nominations = {}
    for (donor, destination), bp in support.items():
        if POLICY['donor_support_denominator']*bp >= POLICY['donor_support_numerator']*mass[donor]:
            require(donor not in nominations, 'Two destinations claim a donor supermajority')
            nominations[donor] = (destination, bp, weighted[(donor, destination)]/bp)
    counts = Counter(assigned_without_supermajority=len(set(home[home >= 0]))-len(nominations))
    for donor, (destination, bp, score) in nominations.items():
        if donor in anchors:
            reciprocal = nominations.get(destination, (-1,))[0] == donor
            # Both complete large alternatives have to support the union. Propose
            # only one direction, from the larger unchanged parent into its partner.
            if not reciprocal:
                counts['unreciprocated_large_anchor'] += 1
                continue
            if (mass[donor], -donor) > (mass[destination], -destination):
                continue
        direct[destination].append((-1, bp, score, donor))
    return direct, counts


def generate(donors, parents, mass, summaries, lengths, context, cfg):
    """Generate one completion per contacted anchor without splitting any unit."""
    _, _, _, _, _, _, _, radii, active = context
    proposals, counts = [], Counter()
    memberships = 0
    for anchor, packets_ in sorted(donors.items()):
        base = summaries[anchor]
        current = base
        parts = [parents[anchor]]
        assigned = [anchor]
        recruited = 0
        evidence_mass = 0.
        accepted_bp = 0
        marker_conflicts = set()
        rank = lambda p: (-(p[1]/(mass[p[3]] if p[3] >= 0 else lengths[p[0]])), -p[2], p[0], p[3])
        for row, supported_bp, edge, donor in sorted(packets_, key=rank):
            rows = parents[donor] if donor >= 0 else np.array([row], np.int64)
            addition = summaries[donor] if donor >= 0 else measure(rows, context, cfg)
            conflict = current.families & addition.families
            if conflict:
                counts['new_reliable_marker_conflict'] += 1
                marker_conflicts.update(conflict)
                continue
            if not compatible(rows, base, context):
                counts['member_profile_abstention'] += 1
                continue
            joined = merge(current, addition)
            if not coherent(joined, radii, active):
                counts['combined_scatter_abstention'] += 1
                continue
            current = joined
            parts.append(rows)
            accepted_bp += int(lengths[rows].sum())
            evidence_mass += supported_bp*edge
            if donor >= 0:
                assigned.append(donor)
            else:
                recruited += 1
        if len(parts) == 1:
            counts['unchanged_contacted_anchor'] += 1
            continue
        members = np.sort(np.concatenate(parts)).astype(np.int32)
        memberships += len(members)
        require(memberships <= POLICY['membership_budget_per_eligible']*len(lengths),
                'Whole-anchor membership bound exceeded')
        info = dict(seed=int(parents[anchor][0]), anchor=int(anchor), kind='whole_anchor',
                    anchor_rows=len(parents[anchor]), anchor_bp=mass[anchor],
                    final_scatter=current.scatter.tolist(), original_scatter=base.scatter.tolist(),
                    gain=float(evidence_mass), mass_bp=mass[anchor]+accepted_bp,
                    sources=assigned, unassigned_rows=recruited, added_bp=accepted_bp,
                    rejected_conflict_families=sorted(marker_conflicts), decision='available')
        proposals.append(Proposal(members, tuple(assigned), info))
    return proposals, dict(discarded=dict(counts), stored_memberships=memberships)


def construct(data, valid, selected, baseline, evidence, neighbors):
    """Offer whole anchor completions while preserving every original DNA alternative."""
    cfg = selector.policy()
    all_ids, ids = data['ids'].tolist(), data['ids'][selected].tolist()
    require(np.array_equal(np.sort(selected), np.flatnonzero(valid)) and ids == sorted(ids)
            and baseline['ids'] == all_ids and np.array_equal(baseline['valid'], valid),
            'Retained baseline and fixed eligible neighbor axis differ')
    labels = np.asarray(baseline['assignment'], np.int64)[selected]
    lengths = data['lengths'][selected]
    graph = supported_links(neighbors, len(ids))
    values = profiles.profiles(data, valid, selected, neighbors[0][0], profiles.policy())
    coords, weights, observed, positive, radii, active, calibration = values
    context = coords, weights, observed, positive, lengths, ids, evidence, radii, active
    order, groups = selector.group_layout(labels)
    parents = {b: np.sort(order[lo:hi]) for b, lo, hi in groups}
    mass = {b: int(lengths[rows].sum()) for b, rows in parents.items()}
    summaries = {b: measure(rows, context, cfg) for b, rows in parents.items()}
    anchors = {b for b in parents if mass[b] >= POLICY['anchor_min_bp']
               and coherent(summaries[b], radii, active)}
    anchor_id = np.full(len(labels), -1, np.int64)
    for b in anchors:
        anchor_id[parents[b]] = b
    target, confidence = vote(graph.indptr, graph.indices, graph.data, anchor_id, POLICY['rank_margin'])
    donors, rejected = packets(labels, target, confidence, lengths, mass, anchors)
    candidates, details = generate(donors, parents, mass, summaries, lengths, context, cfg)
    assigned = select(labels, candidates)
    for b, rows in parents.items():
        require(len(np.unique(assigned[rows])) == 1, f'Whole old parent {b} was split')
    order, groups = selector.group_layout(assigned)
    members = [selected[order[lo:hi]].tolist() for _, lo, hi in groups]
    part = canonical_partition(all_ids, valid, members, data['lengths'], cfg, baseline['reason'])
    updated = np.asarray(part['assignment'])[selected]
    require(np.all(updated[labels >= 0] >= 0), 'Canonical export lost old assigned DNA')
    for proposal in candidates:
        proof = proposal.evidence
        if proof['decision'] == 'selected':
            proof['output_label'] = int(updated[proposal.rows[0]])
            require(np.all(updated[proposal.rows] == proof['output_label']),
                    'Canonical export changed a selected completion')
    report = dict(graph=dict(supported_directed_edges=int(graph.nnz), no_new_retrieval=True,
                             neighbor_widths=[view[0].shape[1] for view in neighbors]),
                  generation=details, packets=dict(rejected), original_parents=len(parents),
                  anchors=len(anchors), long_singleton_anchors=sum(len(parents[b]) == 1 for b in anchors),
                  rows_voting=int((target >= 0).sum()),
                  decisions=dict(Counter(p.evidence['decision'] for p in candidates)),
                  calibration=calibration, unchanged_parent_alternative=True,
                  all_old_parents_atomic=True, use_heldout_truth=False)
    return part, candidates, report

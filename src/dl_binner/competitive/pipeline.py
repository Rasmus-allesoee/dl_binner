"""Run the common three-arm E043 comparison and export fixed proposal and shortlist evidence."""


from time import perf_counter

import numpy as np

from ..candidate.grouping import canonical_partition
from .diagnostics import audit_retrieval
from .profiles import Evidence, relation, support_sample
from .proposals import generate
from .scoring import Scorer, whole_features
from .selection import select


def partitions(labels):
    """Convert a disjoint integer label vector to groups without dropping unassigned rows upstream."""
    groups = {}
    for i, label in enumerate(labels):
        if label >= 0:
            groups.setdefault(int(label), []).append(i)
    return [tuple(g) for g in groups.values()]


def archive_bank(path, groups, families, profiles, homes, traces, selected):
    """Serialize numeric sparse membership and profile IDs against the canonical full-row map."""
    def flatten(rows, dtype):
        return np.fromiter((x for row in rows for x in row), dtype=dtype)

    def offsets(rows):
        return np.r_[0, np.cumsum([len(row) for row in rows], dtype=np.int64)]

    short = [t[0] for t in traces]
    masks = [t[1] for t in traces]
    probs = [t[2][:-1] for t in traces]
    by_group = {g: i for i, g in enumerate(groups)}
    np.savez_compressed(path, selected=selected, offsets=offsets(groups), members=flatten(groups, np.int32),
                        families=np.array(['|'.join(sorted(f)) for f in families], dtype=str),
                        home_group=np.array([by_group[g] for g in homes], dtype=np.int32),
                        shortlist_offsets=offsets(short), shortlist=flatten(short, np.int32),
                        retrieval_views=flatten(masks, np.uint8), home_probability=flatten(probs, np.float32),
                        unresolved=np.array([t[2][-1] for t in traces], np.float32),
                        votes=np.array([t[3] for t in traces], np.int32),
                        whole_features=np.array([p[0] for p in profiles]).reshape(-1, 7),
                        context_risk=np.array([p[1] for p in profiles]), bp=np.array([p[2] for p in profiles]))


def compare(data, valid, vectors, parents, calls, learned, out, timings=None):
    """Create independent and inherited-only banks and score the full bank twice on the same bytes."""
    ids = data['ids']
    selected = np.flatnonzero(valid)
    selected = selected[np.argsort(ids[selected], kind='stable')]
    depth = data['depth'][selected]
    measured = data.get('depth_measured', np.full(len(ids), depth.shape[1] > 0, bool))[selected]
    e = Evidence.build(ids[selected], data['lengths'][selected], data['tnf'][selected],
                       vectors[selected], depth, measured)
    originals = {}
    for name, part in parents.items():
        if part['ids'] != ids.tolist() or not np.array_equal(part['valid'], valid):
            raise ValueError('Original parent axis differs')
        originals[name] = partitions(np.asarray(part['assignment'])[selected])
    markers = {i: [f for f, hits in calls.get(key, {}).items() if max(hits) >= .75]
               for i, key in enumerate(e.ids) if key in calls}
    results = {}
    timings = {} if timings is None else timings
    for independent in (True, False):
        name = 'full' if independent else 'inherited'
        start = perf_counter()
        bank, homes, traces = generate(e, originals, markers, learned, independent)
        timings[name+'/generation'] = perf_counter()-start
        start = perf_counter()
        groups = sorted(bank)
        families = [bank[g] for g in groups]
        profiles = [whole_features(e, g) for g in groups]
        timings[name+'/whole_features'] = perf_counter()-start
        start = perf_counter()
        retrieval = audit_retrieval(e, homes, traces, learned)
        timings[name+'/retrieval_audit'] = perf_counter()-start
        start = perf_counter()
        archive_bank(out/(name+'.npz'), groups, families, profiles, homes, traces, selected)
        timings[name+'/bank_export'] = perf_counter()-start
        arms = [('learned-'+name, learned)]
        if independent:
            arms.append(('analytic-fixed', Scorer()))
        for arm, scorer in arms:
            start = perf_counter()
            stats = [scorer.quality(*p) for p in profiles]
            # Null has zero utility. A failed bin puts every member base at risk;
            # accounting only for expected positive credit assigns even arbitrarily bad bins.
            weights = [v[2] - (1-v[0])*p[2] if p[2] >= 10000 or bank[g].intersection(originals) else 0.
                       for v, p, g in zip(stats, profiles, groups)]
            chosen, decisions = select(groups, weights, families, e.bp, sorted(originals))
            bins = [selected[list(groups[i])] for i in chosen]
            part = canonical_partition(ids.tolist(), valid, bins, data['lengths'],
                                       dict(min_bin_contigs=1, min_bin_bp=0))
            timings[arm+'/quality_selection'] = perf_counter()-start
            start = perf_counter()
            scores = np.array(stats).reshape(-1, 3)
            if arm == 'analytic-fixed':
                samples = [support_sample(e, g) for g in homes]
                new_probs, new_votes = [], []
                for q, (hs, _, _, _) in enumerate(traces):
                    winner, probs = -1, np.ones(1)
                    if hs:
                        seq, aux = map(np.stack, zip(*(relation(e, q, samples[h]) for h in hs)))
                        winner, probs = scorer.competition(seq, aux)
                    new_probs.append(probs)
                    new_votes.append(hs[winner] if winner >= 0 else -1)
                np.savez_compressed(out/'analytic-fixed-competition.npz',
                                    home_probability=np.fromiter((v for p in new_probs for v in p[:-1]), np.float32),
                                    unresolved=np.array([p[-1] for p in new_probs], np.float32),
                                    votes=np.array(new_votes, np.int32))
            np.savez_compressed(out/(arm+'.npz'), pass_score=scores[:, 0], conditional_bp=scores[:, 1],
                                expected_credit=scores[:, 2], utility=weights, chosen=np.array(chosen, np.int32))
            timings[arm+'/fixed_votes_and_score_export'] = perf_counter()-start
            results[arm] = part, dict(bank=name+'.npz', components=decisions, candidates=len(groups),
                                      retrieval_audit=retrieval, memberships=sum(map(len, groups)), comparisons=sum(len(t[0]) for t in traces),
                                      rows_without_home=sum(not t[0] for t in traces))
    return results

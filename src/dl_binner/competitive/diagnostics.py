"""Bounded truth-free retrieval diagnostics comparing indexed search and all home scores."""

import hashlib

import numpy as np

from .profiles import Homes, relation


def audit_retrieval(e, groups, traces, scorer, limit=24):
    """Audit seeded opaque-ID queries against exhaustive channel ranks and all eligible homes."""
    exact = Homes(e, groups, exact=True)
    order = sorted(range(len(e.ids)), key=lambda i: hashlib.sha256(e.ids[i].encode()).digest())
    first = {}
    for i in order:
        first.setdefault((bool(e.measured[i]), bool(e.depth[i].any())), i)
    queries = list(dict.fromkeys([*first.values(), *order[:limit]]))[:limit]
    records = []
    for q in queries:
        hs, masks, _, chosen = traces[q]
        if dict(zip(hs, masks)) != exact.shortlist(q):
            raise ValueError('Indexed and exhaustive per-view top-k disagree')
        ids, scores = [], []
        for h, sample in enumerate(exact.samples):
            measured = relation(e, q, sample)
            if measured is not None:
                ids.append(h)
                scores.append(float(scorer.logits(*measured)))
        best = max(scores, default=-float('inf'))
        best_set = [i for i, score in zip(ids, scores) if abs(score-best) <= 1e-8]
        top_order = sorted(range(len(ids)), key=lambda j: (-scores[j], ids[j]))[:2]
        best_chosen = -1
        if top_order:
            runner = max(0., scores[top_order[1]]) if len(top_order) > 1 else 0.
            if best - runner >= .5:
                best_chosen = ids[top_order[0]]
        records.append(dict(query=int(q), homes=len(ids), shortlist=len(hs),
                            best_is_retrieved=bool(set(hs).intersection(best_set)) if ids else None,
                            exhaustive_winner=best_chosen, indexed_winner=chosen,
                            measured=bool(e.measured[q]), all_zero=bool(e.measured[q] and not e.depth[q].any())))
    return records

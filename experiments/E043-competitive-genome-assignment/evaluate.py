"""Post-seal E043 diagnostics on evaluator-supplied confirmed query bp and reference intervals.

The accepted E009 and Oral evaluators own the biological truth projection and reported
best-bin metrics. This module reads the sparse E043 bank to localize opportunity losses.
It is intentionally outside the inference package.
"""

from collections import Counter, defaultdict

import numpy as np


def opportunities(bank, chosen, lengths, reference_bp, row_evidence):
    """Return separate target ceilings for retrieval, generation, purity and final selection.

    row_evidence(full_row) yields (genome, replicon, confirmed_query_bp, half-open_spans).
    The caller supplies one admitted truth view and accounts for ambiguity once. A span can
    occur on multiple contigs. Query bp in the purity numerator count observed DNA once per
    row. Reference coverage counts unique loci per target and replicon.
    """
    fields = ('eligible', 'retrievable', 'candidate', 'pure_candidate', 'selected')
    result = {g:dict.fromkeys(fields, 0) for g in reference_bp}
    full = bank['selected']
    offsets, members = bank['offsets'], bank['members']
    offered = [members[a:b] for a,b in zip(offsets, offsets[1:])]
    chosen = set(map(int, chosen))
    if (len(full) != len(set(full)) or np.any(full < 0) or np.any(full >= len(lengths))
            or any(i < 0 or i >= len(offered) for i in chosen)):
        raise ValueError('Invalid candidate/eligible axis')
    def measure(rows, field, whole_index=None):
        by_rep, confirmed = defaultdict(list), Counter()
        total = sum(int(lengths[full[i]]) for i in rows)
        for i in rows:
            bp = 0
            for g, rep, query_bp, spans in row_evidence(int(full[i])):
                if g not in result:
                    continue
                if query_bp < 0 or any(a < 0 or b <= a for a,b in spans):
                    raise ValueError('Invalid confirmed query mass or reference coordinates')
                bp += query_bp
                confirmed[g] += query_bp
                by_rep[g,rep].extend(spans)
            if bp > lengths[full[i]]:
                raise ValueError('Credited query bases exceed complete member DNA')
        credit = Counter()
        for (g, _), spans in by_rep.items():
            end = -1
            for a,b in sorted(spans):
                credit[g] += max(0, b-max(a,end))
                end = max(end,b)
        for g, loci in credit.items():
            if loci > reference_bp[g]:
                raise ValueError('Reference credit exceeds full denominator')
            result[g][field] = max(result[g][field], loci)
            if whole_index is not None and 20*confirmed[g] >= 19*total:
                for name in (['pure_candidate','selected'] if whole_index in chosen else ['pure_candidate']):
                    result[g][name] = max(result[g][name], loci)
    measure(range(len(full)), 'eligible')
    for i, rows in enumerate(offered):
        measure(rows, 'candidate', i)
    reachable = [set(offered[g]) for g in bank['home_group']]
    neighbors = bank['shortlist']
    for q,(a,b) in enumerate(zip(bank['shortlist_offsets'], bank['shortlist_offsets'][1:])):
        for h in neighbors[a:b]:
            reachable[h].add(q)
    for rows in reachable:
        measure(rows, 'retrievable')
    return result


def decision(primary, mechanism):
    """Apply the integer D016 gates to already verified results in every required view."""
    minimum = {'E009-noGLM': (60241840, 10), 'E009-GLM': (60005354, 9)}
    passes = {}
    for unit, (bp, targets) in minimum.items():
        row = primary[unit]
        if row['reference_bp'] != 554661890:
            raise ValueError('E009 denominator differs')
        passes[unit] = row['recovered_bp'] >= bp and row['T90'] >= targets
    for view in ('origin','known_shared_mask'):
        row = primary['oral-noGLM'][view]
        if row['reference_bp'] != 2083072211:
            raise ValueError('Oral denominator differs')
        passes[view] = row['recovered_bp'] >= 732985283 and row['multiple_required_T90'] >= 73
    passes['mechanism'] = (mechanism['additional_adequate_fragment_targets'] >= 1 and
                           mechanism['same_parent_exposures'] > 0 and
                           mechanism['learned_purity_losses'] < mechanism['analytic_purity_losses'] and
                           mechanism['learned_Oral_R95_bp'] >= mechanism['analytic_Oral_R95_bp'])
    if all(passes.values()):
        outcome = 'KEEP for independent confirmation'
    elif (mechanism['additional_adequate_fragment_targets'] == 0
          and mechanism['learned_Oral_R95_bp'] <= mechanism['analytic_Oral_R95_bp']
          and not any(passes[k] for k in (*minimum,'origin','known_shared_mask'))):
        outcome = 'ABANDON this bundle'
    else:
        outcome = 'MODIFY'
    return dict(outcome=outcome, criteria=passes)

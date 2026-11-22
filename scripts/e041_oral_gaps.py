#!/usr/bin/env python3
"""Audit candidate coverage of E040's 32 fragmented Oral targets after admission."""
import argparse
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).absolute().parent))
from e009_truth import union
from e014_acquire import hashes
from e014_oral_truth import validate_row
from e022_review import admission_contract
from e024_coverage import binding, write
from e041_cached import ROOT, read


def fragment_axes(base, comparison, new_file, new_part, parent, label='E041'):
    """Bind each previously scored best-bin membership for a within-bin locus audit."""
    from e040_evaluate import metric

    e032 = ROOT/'experiments/E032-biological-candidate-selection/comparison-review.json'
    old = ROOT/'artifacts/e032-biological-candidate-selection/inspection/review-oral-noGLM/review.json'
    if binding(old) != read(e032)['raw_reviews']['oral-noGLM']:
        raise ValueError('Old E032 Oral review differs')
    after = base/'review-oral-noGLM/review.json'
    actual = read(after)['arms']['post']
    if actual['partition'] != binding(new_file):
        raise ValueError('E041 best-bin audit and local evaluation disagree')
    new_labels = new_part['assignment']
    old_truth = read(old)['arms']['post']['evaluation']['origin']['recovery']
    groups = {'E032': (parent['assignment'], old_truth),
              label: (new_labels, actual['evaluation']['origin']['recovery'])}
    root = ROOT/'artifacts/e040-taxonomy-and-native-reference'
    for unit, label in [('semibin-oral','SemiBin2_2500'),('oral-taxonomy','E040_taxonomy')]:
        archive = comparison['artifacts'][unit]
        if binding(ROOT/archive['review_path']) != archive['review']:
            raise ValueError('Retained native summary differs')
        folder = (ROOT/archive['review_path']).parent
        file = folder/'post-oracle-partition.json' if unit=='semibin-oral' else (
            root/'inspection-20261122/oral-taxonomy/restored/work/work/oral-noGLM/select/result/post-partition.json')
        prior = read(file)
        rows = read(folder/'post-oracle/evaluation.json')['origin']['recovery']
        if (prior['ids'] != parent['ids']
                or metric(rows,prior['assignment']) != comparison['new'][unit]['arms']['post']['primary']['origin']):
            raise ValueError('Retained native Oral recovery and bin sizes differ')
        groups[label] = (prior['assignment'], rows)
    axes = {}
    for label, (assignment, rows) in groups.items():
        counts = Counter(b for b in assignment if b >= 0)
        t90 = {r['genome']: dict(bin=r['best_bin'], rows=counts[r['best_bin']], full=r['reference_bp'],
                                maximum_single_bp=0)
               for r in rows if 10*r['recovered_bp'] >= 9*r['reference_bp']}
        axes[label] = (np.asarray(assignment,dtype=np.int32),t90)
    return axes


def assess(base, out, review=None):
    """Compute duplicate-safe locus support and purity of generated, not fitted, bins."""
    admission = admission_contract(base/'admission.json')
    label = admission.get('experiment', 'e041').upper()
    e040 = ROOT/'experiments/E040-taxonomy-and-native-references/comparison-review.json'
    context = read(e040)
    frozen = context['paired']['semibin_Oral_parent_evidence']['rows']
    scope = {r['genome']:r['reference_bp'] for r in frozen
             if not r['at_least_90pct_support_in_single_E032_bin']
             and 10*r['best_E032_recovered_bp'] < 9*r['reference_bp']}
    if len(scope) != 32:
        raise ValueError('E040 previously established focal population differs')
    selected_outputs = base/'restored/work/oral-noGLM/selection'
    native = read(selected_outputs/'done.json')
    part = read(selected_outputs/'post-partition.json')
    old = (ROOT/'artifacts/e032-biological-candidate-selection/inspection/verified-all/work'
           /'oral-noGLM/select/result/post-partition.json')
    if binding(old) != native['inputs']['E032_post']:
        raise ValueError('E041 parent alternative differs from the admitted E032 input')
    parent = read(old)
    if parent['ids'] != part['ids'] or parent['valid'] != part['valid']:
        raise ValueError('E032 and E041 share a different contig or eligibility axis')
    fragments = (fragment_axes(review, context, selected_outputs/'post-partition.json',part,parent,label)
                 if review else {})
    with np.load(selected_outputs/'candidate-memberships.npz', allow_pickle=False) as arr:
        eligible, offsets, members = arr['selected'], arr['offsets'], arr['rows']
    if len(eligible) != native['axis']['eligible'] or not np.array_equal(np.sort(eligible),np.flatnonzero(part['valid'])):
        raise ValueError('Native membership axis differs')
    truth = ROOT/'artifacts/e014-multiview-reconstruction/oral-truth-origin-v1'
    manifest = read(truth/'manifest.json')
    artifact = truth/'rows.jsonl.gz'
    if (hashes(truth/'manifest.json') != read(truth/'admission.json')['manifest']
            or hashes(artifact) != manifest['rows']
            or native['inputs']['fasta'] != {k:manifest['model_input'][k] for k in ('bytes','sha256')}
            or any(manifest['targets'][g] != bp for g,bp in scope.items())):
        raise ValueError('Previously admitted Oracle or full target bounds differ')
    lengths = np.empty(len(part['ids']), np.int64)
    origins = {}
    with gzip.open(artifact,'rt') as stream:
        for i, (ident, row) in enumerate(zip(part['ids'],stream,strict=True)):
            row = json.loads(row)
            if ident != row['id']:
                raise ValueError('Oral opaque contig axis differs')
            lengths[i] = row['length']
            genome = row['genome']
            if genome in scope:
                known = validate_row(row,manifest['references'])
                origins[i] = (genome,row['reference'],row['source_intervals'],known)
            for assignment, targets in fragments.values():
                t = targets.get(genome)
                if t and assignment[i] == t['bin']:
                    support = validate_row(row,manifest['references'])
                    t['maximum_single_bp'] = max(t['maximum_single_bp'],support)
    if int(lengths.sum()) != native['axis']['bp']:
        raise ValueError('Oral full sequence axis lost DNA')
    old_sizes = Counter(x for x in parent['assignment'] if x >= 0)
    protection = defaultdict(list)
    del parent['ids']
    for i, (g, ref, spans, _) in origins.items():
        if part['valid'][i]:
            protection['eligible',g,ref].extend(spans)
            label = parent['assignment'][i]
            if not (old_sizes[label] == 1 and lengths[i] >= 200_000):
                protection['unlocked',g,ref].extend(spans)
    ceilings = Counter()
    for (kind,g,_), spans in protection.items():
        ceilings[kind,g] += sum(b-a for a,b in union(spans))
    report = {g:dict(reference_bp=bp,candidates_containing_target=0,
        eligible_support_bp=ceilings['eligible',g],unlocked_eligible_support_bp=ceilings['unlocked',g],
        max_candidate_support_bp=0,max_95_pure_support_bp=0,max_selected_95_pure_support_bp=0,
        proposals_at_T90=0,selected_at_T90=0) for g,bp in scope.items()}
    ledgers = read(selected_outputs/'choices.json')
    if len(offsets) != len(ledgers)+1 or offsets[0] != 0 or offsets[-1] != len(members) or not np.all(np.diff(offsets)>0):
        raise ValueError('Candidate member offsets differ')
    for j, item in enumerate(ledgers):
        m = members[offsets[j]:offsets[j+1]]
        if m.min() < 0 or m.max() >= len(eligible) or not np.all(np.diff(m)>0):
            raise ValueError('Malformed candidate membership')
        group = eligible[m]
        bp = int(lengths[group].sum())
        if bp != item['mass_bp']:
            raise ValueError('Candidate ledger mass differs')
        spans, seen = defaultdict(list), Counter()
        for row in group:
            val = origins.get(int(row))
            if val:
                genome, ref, iv, support = val
                seen[genome] += support
                spans[genome,ref].extend(iv)
        counts = Counter()
        for (genome, _), iv in spans.items():
            counts[genome] += sum(b-a for a,b in union(iv))
        for g, loci in counts.items():
            r = report[g]
            r['candidates_containing_target'] += 1
            r['max_candidate_support_bp'] = max(r['max_candidate_support_bp'],loci)
            if 20*seen[g] < 19*bp:
                continue
            r['max_95_pure_support_bp'] = max(r['max_95_pure_support_bp'],loci)
            sufficient = int(10*loci >= 9*r['reference_bp'])
            r['proposals_at_T90'] += sufficient
            if item['decision'] == 'selected':
                r['max_selected_95_pure_support_bp'] = max(r['max_selected_95_pure_support_bp'],loci)
                r['selected_at_T90'] += sufficient
    value = dict(targets=report, scope='E040 native-only fragmented T90 without one adequate E032 parent',
                 contains_any_target=sum(r['candidates_containing_target']>0 for r in report.values()),
                 has_90pct_eligible_loci=sum(10*r['eligible_support_bp']>=9*r['reference_bp']
                                            for r in report.values()),
                 has_90pct_unlocked_eligible_loci=sum(10*r['unlocked_eligible_support_bp']>=9*r['reference_bp']
                                                     for r in report.values()),
                 has_90pct_candidate_loci=sum(10*r['max_candidate_support_bp']>=9*r['reference_bp']
                                              for r in report.values()),
                 has_T90_95pure_candidate=sum(r['proposals_at_T90']>0 for r in report.values()),
                 has_T90_95pure_selected=sum(r['selected_at_T90']>0 for r in report.values()),
                 generated_candidates=len(ledgers),truth_used_only_after_closed_admission=True,
                 source=binding(e040),partition=binding(selected_outputs/'post-partition.json'))
    if fragments:
        value['T90_fragment_dependence'] = {}
        for mode, (_, targets) in fragments.items():
            classes = Counter()
            for row in targets.values():
                enough = 10*row['maximum_single_bp'] >= 9*row['full']
                if row['rows'] == 1 and not enough:
                    raise ValueError('An actual single-contig T90 lacks one adequate locus carrier')
                reason = ('single_contig_bin' if row['rows'] == 1 else
                          'multi_contig_but_one_suffices' if enough else 'multi_contig_required')
                classes[reason] += 1
                row['class'] = reason
            value['T90_fragment_dependence'][mode] = dict(counts=dict(classes), targets=targets)
    write(out,value)
    summary = {k:v for k,v in value.items() if k not in ('targets','T90_fragment_dependence')}
    summary['fragment_counts'] = {name: result['counts']
                                  for name,result in value.get('T90_fragment_dependence',{}).items()}
    print(summary,flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--review',type=Path)
    args = parser.parse_args()
    assess(args.base,args.out,args.review)

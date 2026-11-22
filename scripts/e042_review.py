#!/usr/bin/env python3
"""Summarize closed E042 evaluations and compare duplicate-safe fragmented recovery."""
import argparse
from collections import Counter
import csv
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).absolute().parent))
from e041_review import E032, OLD, ROOT, UNITS, paired_modes, read, target_rows
from e009_truth import union
from e012_marker_audit import verify_truth
from e022_review import admission_contract
from e024_coverage import binding, write
from e041_oral_gaps import assess


def exact_fragments(part, support, rows):
    """Classify T90 by enough source loci in one member of the winning bin."""
    counts = Counter(x for x in part['assignment'] if x >= 0)
    targets = {r['genome']: dict(bin=r['best_bin'], full=r['reference_bp'],
                               rows=counts[r['best_bin']], maximum_single_bp=0)
               for r in rows if 10*r['recovered_bp'] >= 9*r['reference_bp']}
    for (genome, bp), label in zip(support, part['assignment'], strict=True):
        if genome in targets and label == targets[genome]['bin']:
            row = targets[genome]
            row['maximum_single_bp'] = max(row['maximum_single_bp'], bp)
    classes = Counter()
    for row in targets.values():
        sufficient = 10*row['maximum_single_bp'] >= 9*row['full']
        if row['rows'] == 1 and not sufficient:
            raise ValueError('Verified singleton T90 does not have sufficient source loci')
        category = ('single_contig_bin' if row['rows'] == 1 else
                    'multi_contig_but_one_suffices' if sufficient else 'multi_contig_required')
        row['class'] = category
        classes[category] += 1
    return dict(counts=dict(classes), targets=targets)


def e009_support():
    """Read source-locus support from the admitted v2 truth with the N quarantine intact."""
    directory = verify_truth(read(ROOT/'experiments/E013-marker-quality/review-lock.json'))
    truth = read(directory/'truth.json')
    by_reference = truth['reference_axis']
    ids = truth['ordered_contig_ids']
    values = []
    for name in ids:
        row = truth['contigs'][name]
        counts = Counter()
        for ref, spans in row['source_intervals'].items():
            counts[by_reference[ref]['genome']] += sum(hi-lo for lo, hi in union(spans))
        values.append(counts)
    return ids, values


def e009_classes(ids, values, part, rows):
    """Apply the same one-contig sufficiency test across conservative source intervals."""
    if ids != part['ids']:
        raise ValueError('E009 v2 contig axes differ')
    counts = Counter(x for x in part['assignment'] if x >= 0)
    wanted = {r['best_bin']: r['genome'] for r in rows if 10*r['recovered_bp'] >= 9*r['reference_bp']}
    if len(wanted) != sum(10*r['recovered_bp'] >= 9*r['reference_bp'] for r in rows) or any(
            b not in counts for b in wanted):
        raise ValueError('A qualifying E009 bin is missing or assigned to multiple targets')
    support = ((wanted.get(b), info.get(wanted.get(b), 0))
               for b, info in zip(part['assignment'], values, strict=True))
    return exact_fragments(part, support, rows)


def sufficient(result):
    """Get only targets that need more than one contig in their winning bin."""
    return {g for g, r in result['targets'].items() if r['class'] == 'multi_contig_required'}


def freeze_summary(modes, references):
    """Apply prospective gains and losses without selecting on individual truth labels."""
    all_modes = all(
        v['after']['recovered_bp'] >= v['before']['recovered_bp']
        and v['after']['target_T90'] >= v['before']['target_T90']
        and not v['lost_old_singleton_T90']
        and len(v['fragment_required_gains']) >= len(v['fragment_required_losses'])
        for v in modes.values())
    gates = dict(no_matched_regression=all_modes,
                 oral_known_shared_nonnegative=modes['oral-noGLM']['known_shared']['paired']['delta_reference_bp'] >= 0,
                 two_new_fragment_required=any(len(v['fragment_required_gains']) >= 2 for v in modes.values()),
                 strongest_E009_anchors_matched=all(
                     modes[unit]['after']['recovered_bp'] >= references[unit]['recovered_bp']
                     and modes[unit]['after']['multi_contig_T90'] >= references[unit]['target_90']
                     and modes[unit]['after']['provided_reference_bp'] == references[unit]['reference_bp']
                     for unit in ('E009-noGLM', 'E009-GLM')))
    gain = any(v['paired']['delta_reference_bp'] > 0 or v['fragment_required_gains'] for v in modes.values())
    disposition = 'KEEP_PROVISIONALLY' if all(gates.values()) else 'MODIFY' if gain else 'DEFER_EXACT_RULE'
    durable_gain = (all(gates.values()) and any(
        v['paired']['delta_reference_bp'] > 0
        or len(v['fragment_required_gains']) > len(v['fragment_required_losses'])
        for v in modes.values()))
    return gates, disposition, durable_gain


def summarize(base, out):
    """Review exact three-mode outcomes, native controls and whole-anchor selections."""
    if admission_contract(base/'admission.json').get('experiment') != 'e042':
        raise ValueError('E042 independent runtime and delivery admission required')
    modes, rows, _ = paired_modes(base, out, 'E042')
    oral_file = out/'oral-fragment-audit.json'
    assess(base, oral_file, out)
    oral = read(oral_file)['T90_fragment_dependence']
    ids, support = e009_support()
    old = read(E032/'comparison-review.json')
    count = 0
    table = out/'bin-quality.tsv'
    with table.open('x') as stream:
        writer = None
        for unit in UNITS:
            review_dir = out/('review-'+unit)
            new = read(review_dir/'review.json')['arms']['post']
            existing = OLD/'verified-all/work'/unit/'select/result/post-partition.json'
            native = base/'restored/work'/unit/'selection'
            changed = native/'post-partition.json'
            if new['partition'] != binding(changed) or binding(existing) != old['modes'][unit]['arms']['post']['partition']:
                raise ValueError('Compared partition and review hashes differ')
            if unit == 'oral-noGLM':
                anchors = {k: oral[k] for k in ('E032','E042')}
            else:
                old_arm = read(OLD/('review-'+unit)/'review.json')['arms']['post']
                anchors = {k: e009_classes(ids, support, read(p), target_rows(a,unit))
                           for k, p, a in [('E032',existing,old_arm),('E042',changed,new)]}
            a, b = [sufficient(anchors[k]) for k in ('E032','E042')]
            modes[unit].update(fragment_dependence=anchors,fragment_required_gains=sorted(b-a),
                               fragment_required_losses=sorted(a-b))
            generation = read(native/'generation.json')
            sent = read(native/'choices.json')
            if not (generation['all_old_parents_atomic'] and generation['unchanged_parent_alternative']
                    and generation['use_heldout_truth'] is False):
                raise ValueError('Missing intact anchor and donor proof')
            modes[unit]['construction'] = {k:v for k,v in generation.items() if k!='calibration'}
            modes[unit]['construction']['selected_added_bp'] = sum(
                r['added_bp'] for r in sent if r['decision']=='selected')
            for name, result in new['secondary'].items():
                for row in result['bins']:
                    record = dict(unit=unit, truth=name, **row)
                    if writer is None:
                        writer = csv.DictWriter(stream,fieldnames=list(record),delimiter='\t',lineterminator='\n')
                        writer.writeheader()
                    writer.writerow(record)
                    count += 1
    row_path = out/'targets.tsv'
    with row_path.open('x') as stream:
        writer = csv.DictWriter(stream,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    ref = read(ROOT/'experiments/E031-bootstrap-preserving-learning/learning-review.json')
    reference = ref['primary_integer_metrics']['E023']
    references = {k: reference[k] for k in ('E009-noGLM','E009-GLM')}
    criteria, disposition, durable_gain = freeze_summary(modes, references)
    value = dict(status='COMPLETE', modes=modes, criteria=criteria, frozen_disposition=disposition,
                 meets_development_upgrade_evidence=durable_gain,
                 strongest_E031_E023_E009=references, bin_quality_rows=count,
                 per_bin_quality=binding(table), per_target=binding(row_path),
                 oral_locus_audit=binding(oral_file), E009_N_quarantine_percent=3.3034,
                 no_baseline_refit_or_rescore=True, formal_MIMAG_or_RNA_checks=False)
    write(out/'comparison-review.json',value)
    print(disposition, criteria, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    a = parser.parse_args()
    summarize(a.base.absolute(),a.output.absolute())

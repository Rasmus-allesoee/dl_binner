#!/usr/bin/env python3
"""Describe admitted new E038 recovery and annotation support using frozen truth.

This reads partitions and retained evaluation summaries. It does not compute a
new partition, select candidates, rerun benchmarks, or classify a sequence.
"""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).absolute().parent))
from e014_review import REPO, read, require
from e024_coverage import binding, write

EXP = REPO / 'experiments/E038-indexed-taxonomy'
BASELINE = REPO / 'artifacts/e032-biological-candidate-selection/inspection'
UNIT = 'E009-GLM'


def frozen(reference, source):
    """Read a retained comparator only at its prospectively bound Git bytes."""
    archived = subprocess.check_output(['git', 'show', f'{source}:{reference.relative_to(REPO)}'], cwd=REPO)
    require(binding(reference) == dict(bytes=len(archived), sha256=hashlib.sha256(archived).hexdigest()),
            'Frozen comparator summary drift: ' + str(reference))
    return read(reference)


def arm_summary(arm, part):
    """Use exact exported bin IDs to separate singleton and multi-contig T90."""
    # Partition labels are zero based, while export IDs are one based.
    sizes = Counter(f'bin_{label+1:06d}' for label in part['assignment'] if label >= 0)
    rows = arm['grouping']['recovery']
    require(all(r['best_bin'] in sizes for r in rows if r['recovered_bp'] > 0),
            'Recovered target lacks an actual exported bin')
    represented = sum(r['assembly_confirmed_bp'] for r in rows)
    reference = sum(r['reference_bp'] for r in rows)
    recovered = sum(r['recovered_bp'] for r in rows)
    singleton = [r for r in rows if sizes[r['best_bin']] == 1]
    multi = [r for r in rows if sizes[r['best_bin']] > 1]
    require(sum(r['recovered_bp'] for r in singleton + multi) == recovered, 'Missing recovered bin membership')
    tiers = arm['secondary']['conservative_sequence']
    return dict(primary=arm['grouping']['recovery_summary'], recovered_bp=recovered, bins=len(sizes),
                represented_confirmed_bp=represented, represented_reference_fraction=represented/reference,
                assembly_conditional_R95=recovered/represented, targets_with_any_R95=sum(r['recovered_bp'] > 0 for r in rows),
                targets_with_90pct_assembly_support=sum(10*r['assembly_confirmed_bp'] >= 9*r['reference_bp'] for r in rows),
                singleton_T90=sum(10*r['recovered_bp'] >= 9*r['reference_bp'] for r in singleton),
                multi_contig_T90=sum(10*r['recovered_bp'] >= 9*r['reference_bp'] for r in multi),
                singleton_recovered_bp=sum(r['recovered_bp'] for r in singleton),
                multi_contig_recovered_bp=sum(r['recovered_bp'] for r in multi),
                full_DNA=arm['export_contract'], restricted_B3=arm['grouping']['restricted_B3'],
                length=arm['grouping']['length_strata'], origin_by_status=arm['grouping']['origin_by_status'],
                clean_marker_by_status=arm['grouping']['clean_marker_by_status'],
                secondary={k: v for k, v in tiers.items() if k != 'bins'}), sizes


def support(base, features, marker_clean, part, grouping):
    """Account for every annotation state and compare broad domains to confirmed bases."""
    import numpy as np
    from dl_binner.multiview.views import load
    from dl_binner.taxonomy.annotations import read as read_annotations
    from dl_binner.taxonomy.tree import RANKS
    from e009_truth import union
    from e012_marker_audit import verify_truth
    from e038_metabuli import LENGTH_BOUNDS

    lock = read(REPO / 'experiments/E013-marker-quality/review-lock.json')
    truth_base = verify_truth(lock)
    truth = read(truth_base / 'truth.json')
    targets = set(read(truth_base / 'targets.json')['targets'])
    pop = read(REPO / lock['population_path'])['genomes']
    clean = set(read(marker_clean)['clean'])
    data, _ = load(features)
    arrays, meta, tree = read_annotations(base / 'restored/work/classifications/E009/annotations', features)
    ids = data['ids'].tolist()
    lengths = data['lengths'].tolist()
    require(ids == part['ids'] == truth['ordered_contig_ids'], 'Annotation diagnostic axes differ')
    calls, lengths_calls, evidence_pop, origin = (defaultdict(Counter) for _ in range(4))
    rank_reads, rank_bp, mismatch = Counter(), Counter(), Counter()
    genus_origins = defaultdict(set)
    per_target = defaultdict(Counter)
    loci = {name: defaultdict(list) for name in ('eligible', 'assigned', 'passes_purity', 'passes_purity_and_size')}
    clean_bins = {b['bin_id']: b for b in grouping['bins'] if b['all_DNA_confirmed_purity'] >= .95}
    ref_origins = {rid: r['genome'] for rid, r in truth['reference_axis'].items() if r['genome'] in targets}
    domains = {'d__Bacteria': 'bacterial', 'd__Archaea': 'archaeal', 'd__Eukaryota': 'eukaryotic'}
    length_strata = np.searchsorted(LENGTH_BOUNDS, data['lengths'], side='right') - 1
    for i, (q, bp, level, state, path) in enumerate(zip(ids, lengths, length_strata, arrays['states'].tolist(), arrays['paths'])):
        row = truth['contigs'][q]
        include = 'eligible' if data['eligible'][i] else 'short_or_excluded'
        mark = 'clean_marker' if q in clean else 'no_clean_marker'
        bin_index = part['assignment'][i]
        status = 'assigned' if bin_index >= 0 else 'unassigned' if include == 'eligible' else 'excluded'
        bin_id = f'bin_{bin_index+1:06d}' if bin_index >= 0 else None
        if include == 'eligible':
            for rid, spans in row['source_intervals'].items():
                if rid not in ref_origins:
                    continue
                loci['eligible'][rid].extend(spans)
                if bin_id is not None:
                    loci['assigned'][rid].extend(spans)
                    clean_bin = clean_bins.get(bin_id)
                    if clean_bin and clean_bin['dominant_genome'] == ref_origins[rid]:
                        loci['passes_purity'][rid].extend(spans)
                        if clean_bin['all_bp'] >= 200_000:
                            loci['passes_purity_and_size'][rid].extend(spans)
        for cell in (calls[state], lengths_calls[f'{LENGTH_BOUNDS[level]}/{include}/{state}'],
                     evidence_pop[f'{state}/{mark}/{status}']):
            cell.update(contigs=1, bp=bp)
        present = np.flatnonzero(path)
        rank = RANKS[present[-1]] if len(present) else 'unresolved'
        rank_reads[rank] += 1
        rank_bp[rank] += bp
        domain = tree.nodes[path[0]]['name'] if path[0] else 'unresolved'
        predicted = domains.get(domain)
        cell = origin[domain]
        cell.update(contigs=1, all_bp=bp, ambiguous_bp=row['ambiguous_query_bp'],
                    nn_quarantined_bp=row['nn_quarantined_query_bp'], unsupported_bp=row['unsupported_query_bp'])
        for genome, confirmed in row['confirmed_query_bp'].items():
            lineage = pop[genome]['lineage_class']
            cell[lineage + '_confirmed_bp'] += confirmed
            if predicted is not None and lineage != predicted:
                mismatch[f'{domain}/{lineage}'] += confirmed
            if genome in targets:
                per_target[genome]['confirmed_query_bp'] += confirmed
                if path[0]:
                    per_target[genome]['domain_supported_confirmed_query_bp'] += confirmed
        label = row['AMBER_label']
        if path[5] and label in targets:
            genus_origins[tree.nodes[path[5]]['name']].add(label)
    require(sum(x['bp'] for x in calls.values()) == sum(lengths)
            and sum(x['contigs'] for x in calls.values()) == len(ids)
            and all(sum(v for k, v in row.items() if k not in {'all_bp', 'contigs'}) == row['all_bp']
                    for row in origin.values()),
            'Incomplete annotation population or confirmed/unresolved DNA accounting')
    useful = data['eligible'] & (arrays['confidence'] > 0)
    for restriction, at in loci.items():
        for rid, spans in at.items():
            per_target[ref_origins[rid]][restriction + '_unique_ref_bp'] += sum(b-a for a, b in union(spans))
    localization = Counter()
    for row in grouping['recovery']:
        genome = row['genome']
        cell = per_target[genome]
        thresholds = {
            'assembly_support': row['assembly_confirmed_bp'],
            'eligible_support': cell['eligible_unique_ref_bp'],
            'assigned_support': cell['assigned_unique_ref_bp'],
            'passes_current_purity': cell['passes_purity_unique_ref_bp'],
            'passes_current_purity_and_size': cell['passes_purity_and_size_unique_ref_bp'],
            'best_current_passing_bin': row['recovered_bp'],
        }
        require(list(thresholds.values()) == sorted(thresholds.values(), reverse=True),
                'Current partition reference-union accounting differs for ' + genome)
        # This diagnoses the first missing contract on the actual partition.
        # Union across bins is a localization bound, not a new candidate score.
        first = next((name for name, bp in thresholds.items() if 10*bp < 9*row['reference_bp']), 'T90')
        localization[first] += 1
        cell['post_first_missing_T90_support'] = first
    report = dict(all_rows=len(ids), all_bp=sum(lengths), by_state=dict(calls),
                  by_length_eligibility_state=dict(lengths_calls), by_state_marker_status=dict(evidence_pop),
                  deepest_rank_contigs=dict(rank_reads), deepest_rank_bp=dict(rank_bp),
                  usable_rows=int(useful.sum()), usable_bp=int(data['lengths'][useful].sum()),
                  eligible_bp=int(data['lengths'][data['eligible']].sum()),
                  whole_contig_domain_vs_confirmed_lineage=dict(origin), broad_domain_discordant_bp=dict(mismatch),
                  called_genera_with_labelled_target_contigs=len(genus_origins),
                  genera_shared_across_multiple_target_origins=sum(len(v) > 1 for v in genus_origins.values()),
                  confidence_semantics=meta['confidence_semantics'],
                  scope='Broad-domain consistency of whole-contig calls against confirmed query bases. '
                  'No species crosswalk or exhaustive taxonomic accuracy claim. Shared rank is not genome identity.')
    return report, per_target, dict(localization)


def summarize(base, features, marker_clean, output):
    """Close full-population diagnostics, paired target rows and the frozen transfer rule."""
    exp = REPO / 'experiments'
    base = Path(base)
    output = Path(output)
    newpath = base / 'frozen-review/review.json'
    oldpath = BASELINE / f'review-{UNIT}/review.json'
    done = read(base / 'objects/completion.json')
    new, old = read(newpath), read(oldpath)
    review32 = exp / 'E032-biological-candidate-selection/comparison-review.json'
    review31 = exp / 'E031-bootstrap-preserving-learning/learning-review.json'
    review23 = exp / 'E023-adaptive-density-bins/comparison-review.json'
    baseline32, baseline31, baseline23 = (frozen(p, done['science_source']) for p in (review32, review31, review23))
    require(binding(oldpath) == baseline32['raw_reviews'][UNIT] and new['contract']['status'] == 'PASS'
            and new['full_DNA_populations_preserved'] and not new['baselines_rescored'],
            'New review or frozen matched baseline differs')
    oldpart = BASELINE / 'verified/work' / UNIT / 'select/result/post-partition.json'
    require(binding(oldpart) == old['arms']['post']['partition'], 'Frozen baseline assignment differs')
    old_summary, old_counts = arm_summary(old['arms']['post'], read(oldpart))
    old_rows = {r['genome']: r for r in old['arms']['post']['grouping']['recovery']}
    select = base / 'restored/work' / UNIT / 'select/result'
    post = read(select / 'post-partition.json')
    annotations, per_target, localization = support(base, features, marker_clean, post, new['arms']['post']['grouping'])
    arms, target_rows = {}, []
    for arm, a in new['arms'].items():
        partition = select / (arm + '-partition.json')
        require(binding(partition) == a['partition'], 'Scored new partition differs')
        arms[arm], sizes = arm_summary(a, read(partition))
        for r in a['grouping']['recovery']:
            old_row = old_rows[r['genome']]
            require(all(r[k] == old_row[k] for k in ('assembly_confirmed_bp', 'reference_bp')), 'Target denominator drift')
            target_rows.append(dict(arm=arm, **r, best_bin_contigs=sizes[r['best_bin']],
                E032_post_bp=old_row['recovered_bp'], E032_post_best_bin_contigs=old_counts[old_row['best_bin']],
                delta_from_E032_post_bp=r['recovered_bp'] - old_row['recovered_bp'],
                confirmed_query_bp=per_target[r['genome']]['confirmed_query_bp'],
                domain_supported_confirmed_query_bp=per_target[r['genome']]['domain_supported_confirmed_query_bp'],
                post_eligible_unique_ref_bp=per_target[r['genome']]['eligible_unique_ref_bp'],
                post_assigned_unique_ref_bp=per_target[r['genome']]['assigned_unique_ref_bp'],
                post_across_pure_bins_unique_ref_bp=per_target[r['genome']]['passes_purity_unique_ref_bp'],
                post_across_passing_bins_unique_ref_bp=per_target[r['genome']]['passes_purity_and_size_unique_ref_bp'],
                post_first_missing_T90_support=per_target[r['genome']]['post_first_missing_T90_support']))
    prior = old_summary['primary']
    current = arms['post']['primary']
    anchor = baseline31['primary_integer_metrics']['E023'][UNIT]
    anchor_r95 = anchor['recovered_bp'] / anchor['reference_bp']
    delta = 100 * (current['bp_weighted_R95'] - prior['bp_weighted_R95'])
    multi_delta = arms['post']['multi_contig_T90'] - old_summary['multi_contig_T90']
    meets_anchor = current['bp_weighted_R95'] >= anchor_r95 and current['at_least_90_percent'] >= anchor['target_90']
    no_losses = delta >= 0 and current['at_least_90_percent'] >= prior['at_least_90_percent']
    practical = delta >= .5 or multi_delta >= 3
    proceed = meets_anchor and no_losses and practical
    disposition = ('PROCEED_TO_TRANSFER_QUALIFICATION' if proceed else 'MODIFY_OPTIONAL_RESEARCH'
                   if delta > 0 or multi_delta > 0 else 'DEFER_ORAL_TRANSFER')
    output.mkdir(parents=True, exist_ok=False)
    table = output / 'targets.tsv'
    with table.open('x') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(target_rows[0]), delimiter='\t', lineterminator='\n')
        writer.writeheader()
        writer.writerows(target_rows)
    result = dict(status='COMPLETED_FROZEN_E009_DIAGNOSTICS', phase=done['phase'],
        source=done['source'], science=done['science_source'], review=binding(newpath),
        frozen_baselines={str(p.relative_to(REPO)): binding(p) for p in (review32, review31, review23)},
        matched_E032=dict(summary=prior, multi_contig_T90=old_summary['multi_contig_T90'], raw=binding(oldpath)),
        stronger_E031_E023=dict(weighted_R95=anchor_r95, T90=anchor['target_90']),
        original_E023=baseline23['datasets']['E009']['arms']['selected']['recovery'],
        retained_MetaBAT2=baseline23['retained_MetaBAT_context']['primary'],
        arms=arms, delta_R95_pp=delta, delta_multi_contig_T90=multi_delta,
        delta_recovered_bp=arms['post']['recovered_bp'] - old_summary['recovered_bp'],
        criteria=dict(matches_strong_anchor=meets_anchor, no_loss_to_matched_E032=no_losses,
                      practical_gain=practical, qualify_Oral=proceed),
        disposition=disposition, annotations=annotations, targets=binding(table),
        T90_support_localization=dict(counts=localization,
            scope='Reference unions across partitions of the same admitted post assignment. '
                  'No new bins or scores, and no recovery guarantee for hypothetical clean unions.'),
        N_quarantine_percent=baseline32['N_quarantine_percent'], denominators_unchanged=True,
        truth_used_only_after_native_completion=True, baseline_fits_or_scores_replayed=False)
    write(output / 'comparison-review.json', result)
    return result


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('base', 'features', 'marker-clean', 'output'):
        cli.add_argument('--' + name, required=True, type=Path)
    print(summarize(**vars(cli.parse_args()))['disposition'])

#!/usr/bin/env python3
"""Score admitted E040 output with the retained full-reference truth contracts."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
import re
from statistics import median
import sys

import dl_binner as _owned_product

sys.path.insert(0, str(Path(__file__).absolute().parent))
from e024_coverage import binding, write
from e040_scope import EXP, ROOT, bams, read

TIERS = ('threshold_based_HQ', 'threshold_based_MQ', 'threshold_based_LQ',
         'high_impurity_or_unresolved')
ORAL_ORACLE = ROOT/'artifacts/e014-multiview-reconstruction/oral-truth-origin-v1'
ORAL_FASTA = ROOT/'artifacts/e014-multiview-reconstruction/model-input-v1/oral.fna'
E009_FASTA = ROOT/'artifacts/e009-gcp-review/20261015/returned/data-stage-v1/parts/assembly/megahit/final.contigs.fa'
TAX_ADMISSION = (ROOT / 'artifacts/e038-indexed-taxonomy/completed-inspection-20261120'
                 / 'restored/evidence/reference/admission')
BOUNDS = (0, 500, 1000, 1500, 2000, 2500, 5000, 10000)


def verified_member(root, inventory, name):
    """Independently bind every consumed local review input to the admitted return."""
    p = root / name
    if binding(p) != inventory[name]:
        raise ValueError('New reviewed output differs: ' + name)
    return p


def native_labels(table, ids, lengths):
    """Read every emitted/excluded/unknown contig's verified full native row."""
    with table.open() as f:
        sheet = csv.DictReader(f, delimiter='\t')
        if sheet.fieldnames != ['contig_id', 'length_bp', 'bin_id', 'status']:
            raise ValueError('Wrong native SemiBin2 complete assembly table')
        from itertools import zip_longest
        labels, states = [], []
        for row, q, length in zip_longest(sheet, ids, lengths):
            if row is None or q is None or length is None:
                raise ValueError('Full native source/assignment axis length differs')
            status, label = row['status'], row['bin_id']
            if (row['contig_id'] != q or int(row['length_bp']) != length
                    or bool(label) != (status == 'assigned')
                    or status not in ('assigned', 'unassigned', 'excluded')
                    or (label and not label.isdecimal())):
                raise ValueError('Native assignment/source schema differs')
            labels.append(int(label) if label else -1)
            states.append(status)
    return labels, states


def secondary(table, output):
    """Write per-bin records and compact summaries without changing frozen tiers."""
    bins = table['bins']
    if bins:
        with output.open('x') as f:
            writer = csv.DictWriter(f, fieldnames=list(bins[0]), delimiter='\t', lineterminator='\n')
            writer.writeheader()
            writer.writerows(bins)
    else:
        output.write_text('bin_id\tbp\tcompleteness\timpurity_upper_bound\ttier\n')
    def distribution(records):
        """Summarize actual per-bin values and retain their denominator."""
        fields = ('completeness', 'impurity_upper_bound', 'confirmed_other_origin_fraction')
        return {name: dict(defined=len(values), median=median(values) if values else None)
                for name in fields
                for values in [[r[name] for r in records if r[name] is not None]]}
    return dict(table=binding(output), bin_count=len(bins),
                all_bins={k: table['counts'].get(k,0) for k in TIERS},
                target_bins={k: table['target_counts'].get(k,0) for k in TIERS},
                above_200kb={k: table['at_least_200kb_counts'].get(k,0) for k in TIERS},
                all_bin_distributions=distribution(bins),
                target_bin_distributions=distribution([x for x in bins if x['target']]),
                semantics=table['semantics'], thresholds=table['thresholds'],
                formal_MIMAG_or_RNA_screening=False)


def metric(rows, labels):
    """Keep source representation and singleton and fragmented recovery distinct."""
    lengths = Counter(x for x in labels if x>=0)
    bp = sum(row['recovered_bp'] for row in rows)
    represented = sum(row['assembly_confirmed_bp'] for row in rows)
    reference = sum(row['reference_bp'] for row in rows)
    t90 = [r for r in rows if r['recovered_bp']*10>=r['reference_bp']*9]
    if any(r['best_bin'] not in lengths for r in rows if r['recovered_bp']):
        raise ValueError('A reported target lacks a retained emitted bin')
    return dict(weighted_R95=bp/reference, assembly_conditional_R95=bp/represented,
                provided_reference_bp=reference, represented_bp=represented,
                represented_fraction=represented/reference, recovered_bp=bp,
                targets=len(rows), target_T90=len(t90),
                multi_contig_T90=sum(lengths[r['best_bin']]>1 for r in t90),
                singleton_T90=sum(lengths[r['best_bin']]==1 for r in t90),
                at_least_90pct_represented=sum(r['assembly_confirmed_bp']*10>=r['reference_bp']*9 for r in rows))


def populations(ids, lengths, states, origins, clean, masks=None):
    """Keep all statuses, native eligibility, lengths, marker and origin populations."""
    tabs = defaultdict(Counter)
    masks = masks if masks is not None else ((0, False) for _ in ids)
    for q, n, s, g, (quarantined, shared) in zip(ids, lengths, states, origins, masks, strict=True):
        group = '|'.join((str(max(b for b in BOUNDS if n >= b)), g, s,
                         'native_excluded' if s=='excluded' else 'native_eligible',
                         'clean_marker' if q in clean else 'no_clean_marker'))
        tabs[group]['rows'] += 1
        tabs[group]['bp'] += n
        tabs[group]['quarantined_bp'] += quarantined
        tabs[group]['known_shared_query_bp'] += n if shared else 0
    return {k: dict(v) for k,v in sorted(tabs.items())}


def native_contract(unit, root, inventory, assembly, expected, ids, lengths):
    """Bind the native runtime, ten original BAM gates, argv, and exact audited exports."""
    from e009_common import fasta
    from e040_semibin import LOCK, PREPARED, argv, expected_fasta

    def member(name):
        return verified_member(root, inventory, name)

    runtime_path = member('native-runtime/runtime.json')
    runtime = read(runtime_path)
    tiny = read(member('native-runtime/tiny/completed.json'))
    tiny_audit = member('native-runtime/tiny/audit.json')
    distributions = dict(re.findall(r'^([a-z0-9-]+)==([^\s]+)', LOCK.read_text(), re.M))
    if (runtime['status'] != 'PASS' or runtime['lock'] != binding(LOCK)
            or runtime['inventory']['distributions'] != distributions
            or runtime['release'] != read(PREPARED)['source_members']
            or not runtime['inventory']['python'].startswith('3.12.')
            or tiny['status'] != 'PASS_TINY_REAL_NATIVE' or tiny['runtime'] != binding(runtime_path)
            or tiny['audit'] != binding(tiny_audit)):
        raise ValueError('Returned native environment, release or real tiny gate differs')
    records, source = bams(unit)
    proofs = []
    for i, record in enumerate(records):
        prefix = f'bam-{i:02}'
        closed = read(member(prefix + '/closed.json'))
        original = {k: record[k] for k in ('bytes', 'sha256')}
        if (closed['status'] != 'PASS' or closed['frozen'] != record or closed['sample'] != record['sample']
                or closed['ordered_references'] != len(ids) or not closed['coordinate_index_and_full_decode']['bytes']
                or closed['restored_and_sorted'] != (not record['sorted'])):
            raise ValueError('The returned ordered BAM admission differs')
        if record['sorted']:
            if closed['path'] != record['source'] or closed['bam'] != original:
                raise ValueError('Original sorted E009 BAM admission differs')
        else:
            sorted_result = read(member(prefix + '/sort/sort.json'))
            if (sorted_result['status'] != 'PASS' or sorted_result['source'] != record
                    or sorted_result['source_exit'] != 0 or sorted_result['sort_exit'] != 0
                    or sorted_result['remapped'] or sorted_result['sorted'] != closed['bam']
                    or sorted_result['raw_bytes_verified'] != original['bytes']
                    or sorted_result['raw_sha256'] != original['sha256']
                    or sorted_result['sort_argv'][-2:] != [closed['path'], '-']):
                raise ValueError('Verified Oral original generation or serial sort differs')
        proofs.append(closed)
    cmd = read(member('native-argv.json'))
    native_fasta, _ = expected_fasta(unit)
    output = Path(cmd[cmd.index('--output') + 1])
    paths = [p['path'] for p in proofs]
    audit = read(member('audit.json'))
    admission = read(member('fit-admission.json'))
    if (cmd != argv(Path(cmd[0]), native_fasta, paths, output)
            or Path(cmd[0]).name != 'SemiBin2' or output.name != 'native' or output.parent.name != unit
            or [p['sample'] for p in proofs] != source['samples'] or admission['status'] != 'PASS'
            or admission['source_BAM_bytes'] != sum(p['bytes'] for p in records)
            or audit['status'] != 'PASS' or audit['truth_accessed'] or audit['actual_fasta'] != expected
            or audit['full_rows'] != source['rows'] or audit['full_rows'] != len(ids)
            or audit['full_bp'] != source['bp'] or audit['full_bp'] != sum(lengths)
            or audit['coverage_columns'] != [p + '_cov' for p in paths]
            or inventory['native/data.csv'] != audit['data'] or inventory['native/data_split.csv'] != audit['split']):
        raise ValueError('Native FASTA, features, schedule or ordered ten-depth record differs')
    last = root / 'logs/native-fit-and-independent-export-audit.log'
    log = member(last.relative_to(root).as_posix()).read_text()
    if 'Training model' not in log or 'Binning finished' not in log:
        raise ValueError('Actual native fit/finish log is missing')
    actual_sequences = {q: hashlib.sha256(seq.encode('ascii')).digest() for q, seq in fasta(assembly)}
    if list(actual_sequences) != ids:
        raise ValueError('Full native reference FASTA axis changed')
    return audit, actual_sequences


def native_export(root, inventory, arm, audit, source, ids, lengths, labels, states):
    """Compare every emitted native FASTA record to the source and full status table."""
    from e009_common import fasta

    folder = {'pre': 'output_prerecluster_bins', 'post': 'output_recluster_bins'}[arm]
    expected = {q: b for q, b in zip(ids, labels, strict=True) if b >= 0}
    for label, record in audit[arm]['bins'].items():
        name = f'native/{folder}/SemiBin_{label}.fa.gz'
        path = verified_member(root, inventory, name)
        if inventory[name] != record['file']:
            raise ValueError('Native bin bytes differ from the original DNA audit')
        rows = bp = 0
        for q, seq in fasta(path):
            if expected.pop(q, None) != int(label) or hashlib.sha256(seq.encode('ascii')).digest() != source[q]:
                raise ValueError('Native bin DNA or membership differs')
            rows += 1
            bp += len(seq)
        if bp != record['bp'] or rows != record['contigs'] or bp < 200_000:
            raise ValueError('Native bin census or emission floor differs')
    counts, sizes = Counter(states), Counter()
    for state, length in zip(states, lengths, strict=True):
        sizes[state] += length
    if (expected or any(counts[s] != audit[arm][s] or sizes[s] != audit[arm][s + '_bp']
                        for s in ('assigned', 'unassigned', 'excluded'))):
        raise ValueError('Native assembly-wide DNA partition differs from the audited return')


def tax_annotations(root, inventory, arrays, meta, tree, data, features):
    """Read all returned Metabuli rows against the previously admitted native taxdump."""
    import numpy as np
    from dl_binner.io import id_digest
    from dl_binner.taxonomy.metabuli import parse
    from dl_binner.taxonomy.metabuli_tree import read_dump
    from e038_metabuli import options

    proof = read(verified_member(root, inventory, 'parent/proof.json'))
    raw = verified_member(root, inventory, 'parent/raw.tsv')
    index_path = verified_member(root, inventory, 'parent/query-index.json')
    q = read(index_path)
    config = meta['provenance']['cache_contract']
    db_path = TAX_ADMISSION / 'database.json'
    old = read(EXP.parent / 'E038-indexed-taxonomy/qualified-observed.json')
    db = read(db_path)
    if (proof['status'] != 'PASS' or proof['truth_accessed'] or meta['provenance']['synthetic_reference']
            or proof['normalized'] != inventory['parent/annotations/completed.json']
            or proof['cache'] != config or proof['raw'] != meta['raw'] or proof['raw'] != binding(raw)
            or proof['query'] != meta['query_index'] or proof['query'] != binding(index_path)
            or config['options'] != list(options(8, 40)) or config['binary'] != db['binary']
            or config['database'] != binding(db_path)
            or config['database'] != old['native_reuse']['files']['reference/admission/database.json']
            or any(binding(TAX_ADMISSION / name) != value for name, value in db['dumps'].items())
            or q['query'] != config['query'] or q['fasta'] != config['assembly']
            or q['features'] != binding(features) or q['ids_sha256'] != id_digest(data['ids'].tolist())):
        raise ValueError('Returned query/raw/index binding differs from unchanged classifier admission')
    for i, (row, ident, length, sha) in enumerate(zip(q['rows'], data['ids'], data['lengths'],
                                                    data['sequence_sha256'], strict=True)):
        if row != dict(query=f'q{i:09d}', id=ident, length=int(length), sha256=sha, queried=bool(length)):
            raise ValueError('Full native opaque query axis differs')
    hierarchy = read_dump(TAX_ADMISSION / 'taxonomyDB')
    decoded = parse(raw, q['rows'], hierarchy)
    if hierarchy[0].nodes != tree.nodes or set(decoded) != set(arrays) or any(
            not np.array_equal(decoded[n], arrays[n]) for n in arrays):
        raise ValueError('Independently parsed native rows and ranked hierarchy differ')
    return dict(states=dict(Counter(arrays['states'].tolist())),
                usable_parents=int((arrays['confidence'] > 0).sum()),
                exact_raw_parse=True, original_database=config['database'])


def tax_contract(root, inventory, features):
    """Independently bind exact native annotation, frozen training and geometry."""
    import numpy as np
    from dl_binner.multiview.arrays import load_arrays
    from dl_binner.multiview.views import load
    from dl_binner.taxonomy.annotations import read as annotations
    from dl_binner.taxonomy.metabuli import PROVIDER
    from dl_binner.taxonomy.model import policy
    from e040_phase import TAX_STAGES
    from e040_taxonomy import ORIGINAL, TARGET_AXIS, UNIT

    before = read(verified_member(root,inventory,'inputs-before.json'))
    after = read(verified_member(root,inventory,'inputs-after.json'))
    closed = read(verified_member(root,inventory,'audit.json'))
    if before != after or not before['no_GLM_anywhere'] or not closed['before_after_exact']:
        raise ValueError('Unchanged original Oral input contract failed')
    q = read(verified_member(root,inventory,'qualification.json'))
    gate = read(verified_member(root,inventory,'fit-admission.json'))
    prefix = 'work/oral-noGLM/'
    for stage in TAX_STAGES:
        n = 'work/barrier/done.json' if stage=='barrier' else prefix + stage + '/done.json'
        if binding(verified_member(root, inventory, n)) != closed['scientific_exits'][stage]:
            raise ValueError('Actual scientific stage seal differs: ' + stage)
        seal = read(root / n)
        expected = (root / n).parent.relative_to(root).as_posix()
        for name, proof in seal['files'].items():
            if inventory[expected+'/'+name] != proof:
                raise ValueError('Scientific stage member differs from sealed return')
    data, meta = load(features)
    original = read(ORIGINAL)
    axis = dict(rows=len(data['ids']), bp=int(data['lengths'].sum()), eligible=int(data['eligible'].sum()),
                samples=meta['samples'])
    if (axis != q['axes'] or tuple(axis[x] for x in ('rows', 'bp', 'eligible')) != TARGET_AXIS
            or meta['samples'] != original['axes'][UNIT]['samples']
            or binding(features) != original['external_files'][read(verified_member(root, inventory, 'plan.json'))['units'][UNIT]['features']]):
        raise ValueError('Original full measured-depth feature or ordered sample axis differs')
    fit = read(verified_member(root,inventory,prefix+'student/result/completed.json'))
    a, a_meta, tree = annotations(root/'parent/annotations', features)
    annotation_audit = tax_annotations(root, inventory, a, a_meta, tree, data, features)
    i, _ = load_arrays(root/prefix/'view-cache/result/index.npz','taxonomy_view_index')
    base, _ = load_arrays(root/prefix/'view-cache/result/base.npz','embeddings')
    z, zmeta = load_arrays(root/prefix/'student-embed/embeddings.npz','embeddings')
    if (q['status']!='PASS' or gate['status']!='PASS' or not gate['actual_crops']
            or gate['usable_views']!=int(i['usable'].sum())
            or fit['policy']!=policy() or not fit['exact_reload'] or not fit['exact_reference_free_fallback']
            or fit['engineering_epochs'] is not None or fit['old_encoder_refit'] or fit['new_teacher_or_pairs']
            or fit['truth_accessed'] or fit['cache'] != inventory[prefix+'view-cache/result/cache.json']
            or fit['annotations'] != inventory['parent/annotations/completed.json']
            or a_meta['evidence_backend']!=PROVIDER or zmeta['checkpoint_sha256']!=fit['checkpoint']['sha256']
            or not np.array_equal(data['ids'],z['ids']) or not np.array_equal(base['evidence'], z['evidence'])):
        raise ValueError('Frozen annotations, real views, model or geometry contract differs')
    for ix in range(0, len(data['ids']), 8192):
        x=slice(ix,ix+8192)
        fallback=a['confidence'][x]==0
        if (base['features'][x][fallback].tobytes()!=z['features'][x][fallback].tobytes()
                or not np.allclose(np.linalg.norm(z['features'][x][z['evidence'][x]],axis=1), 1, rtol=0, atol=1e-6)):
            raise ValueError('Changed native unit geometry or evidence-free parent fallback')
    history=fit['history']
    if ([h['epoch'] for h in history]!=list(range(1,21))
            or any(h['available_annotated_views']!=gate['usable_views'] or
                   h['original_parent_slots']!=gate['slots'] or
                   h['geometry']['catastrophic_collapse'] or
                   h['adapter_updates']!=((gate['slots']+255)//256)*h['epoch'] for h in history)):
        raise ValueError('Changed frozen training exposure or schedule')
    original = root/prefix/'select/result'
    return data, q, fit, original, annotation_audit


def evaluate(unit, returned, output, marker, features):
    """Score only separately admitted native bytes and write complete target/bin tables."""
    from dl_binner.density.bin_quality import summarize
    from e022_review import admission_contract
    from e024_coverage import axis
    from e040_semibin import expected_fasta

    admission_contract(returned/'admission.json')
    root = returned/'restored/work'
    inv = read(returned/'inventory.json')['all_work_members']
    e009 = unit=='semibin-e009'
    assembly = E009_FASTA if e009 else ORAL_FASTA
    expected = expected_fasta('semibin-e009' if e009 else 'semibin-oral')[1]
    if binding(assembly) != expected:
        raise ValueError('Local full assembly bytes differ')
    ids, lengths = axis(assembly)
    clean = set(read(marker)['clean'])
    # Bind the identical curated marker strata used in older admitted diagnostics.
    from e031_review import ROOT as baseline_root
    if e009:
        old = read(baseline_root/'experiments/E022-marker-informed-learning/reuse-lock.json')['files']
        wanted, = [v for n,v in old.items() if n.endswith('/candidate/markers/evidence.json')]
    else:
        old = read(baseline_root/'experiments/E014-multiview-reconstruction/comparison-review.json')['evidence']
        wanted = old['artifacts/e014-multiview-reconstruction/inspection-20261019/oral-marker-review.json']
    if binding(marker)!=wanted:
        raise ValueError('Original independent marker population differs')
    if unit=='oral-taxonomy':
        data, probe, fit, site, annotation_audit = tax_contract(root,inv,features)
        if data['ids'].tolist()!=ids or data['lengths'].tolist()!=list(lengths):
            raise ValueError('Oral taxonomy full input axis differs')
        info=dict(actual_eligible=int(data['eligible'].sum()), annotation_qualification=probe,
                  annotation_audit=annotation_audit, learner=fit['policy'])
    else:
        audit, source = native_contract(unit, root, inv, assembly, expected, ids, lengths)
        info=dict(actual_eligible=audit['post']['eligible'], sample_columns=audit['coverage_columns'],
                  actual_min_length=audit['min_native_length_observed'], paired_split_rows=audit['paired_split_rows'],
                  same_pre_post_partition=audit['pre']['partition']==audit['post']['partition'],
                  all_BAM_receipts_and_bin_DNA_crosschecked=True)
    if e009:
        from e012_marker_audit import verify_truth
        from e009_truth import recovery
        lock=read(ROOT/'experiments/E013-marker-quality/review-lock.json')
        e=verify_truth(lock)
        truth, targets=read(e/'truth.json'),read(e/'targets.json')
        contigs,refs=truth['contigs'],truth['reference_axis']
        if ids!=truth['ordered_contig_ids'] or len(targets['targets'])!=156 or sum(
                targets['genome_lengths'][g] for g in targets['targets'])!=554_661_890:
            raise ValueError('E009 v2 full denominator or axis differs')
    else:
        from e014_review import oral_labels
        from e014_oral_truth import evaluate as oral_recovery
        from e023_review import oral_secondary_rows
        labels,quarantine,shared,genomes,oral=oral_labels(ORAL_ORACLE,ids,lengths)
        refs=oral['references']
        full_lengths=Counter()
        for r in refs.values():
            full_lengths[r['genome']]+=r['length']
        if (len(oral['targets'])!=799 or sum(oral['targets'].values())!=2_083_072_211
                or oral['model_input']['sha256']!=expected['sha256']):
            raise ValueError('Oral origin oracle full denominator or input differs')
    output.mkdir(parents=True, exist_ok=False)
    arms={}
    for arm in ('pre','post'):
        if unit=='oral-taxonomy':
            from dl_binner.information.export import validate_partition
            from e014_review import manifest_bindings
            rel=(site.relative_to(root)/(arm+'-partition.json')).as_posix()
            p=verified_member(root,inv,rel)
            part=validate_partition(data, p, features)
            labels_now=part['assignment']
            if part['ids']!=ids or len(labels_now)!=len(ids):
                raise ValueError('Taxonomy constructor membership axis differs')
            states=['excluded' if not status else 'assigned' if k>=0 else 'unassigned'
                    for k,status in zip(labels_now,data['eligible'],strict=True)]
            name=(site.relative_to(root) / 'export' / arm).as_posix()
            manifest=read(verified_member(root,inv,name+'/manifest.json'))
            manifest_bindings(manifest,name,inv)
            counts, sizes = Counter(states), Counter()
            for state, length in zip(states, lengths, strict=True):
                sizes[state] += length
            if (manifest['partition_sha256'] != inv[rel]['sha256'] or manifest['fasta_sha256'] != expected['sha256']
                    or manifest['contigs'] != len(ids) or manifest['bp'] != sum(lengths)
                    or manifest['populations'] != {s: dict(contigs=counts[s],bp=sizes[s])
                        for s in ('assigned','unassigned','excluded')}):
                raise ValueError('Oral taxonomy full-DNA export accounting differs')
            del part
        else:
            p=verified_member(root,inv,arm+'-full-assignments.tsv')
            if inv[arm+'-full-assignments.tsv'] != audit[arm]['partition']:
                raise ValueError('Native full assignment bytes differ from the original export audit')
            labels_now,states=native_labels(p,ids,lengths)
            native_export(root,inv,arm,audit,source,ids,lengths,labels_now,states)
        assigned={q:b if b>=0 else None for q,b in zip(ids,labels_now,strict=True)}
        if e009:
            rows=recovery(contigs,assigned,refs,targets['genome_lengths'], targets['targets'])
            summary=metric(rows, labels_now)
            table=summarize(({**contigs[q],'id':q} for q in ids),assigned,refs,
                            targets['genome_lengths'],targets['targets'])
            quality={'conservative_sequence': secondary(table,output/(arm+'-bin-quality.tsv'))}
            target_set=set(targets['targets'])
            def origin(q):
                g=contigs[q]['confirmed_query_bp']
                if not g:return 'unknown_or_ambiguous'
                if set(g)<=target_set:return 'target_sequence'
                if set(g)&target_set:return 'mixed_target_non_target'
                return 'non_target_sequence'
            cells=populations(ids,lengths,states,map(origin,ids),clean,
                             ((contigs[q]['nn_quarantined_query_bp'], False) for q in ids))
            write(output/(arm+'-target-recovery.json'),rows)
        else:
            if unit!='oral-taxonomy':
                p=output/(arm+'-oracle-partition.json')
                write(p,dict(ids=ids,assignment=labels_now))
            evaluated=oral_recovery(ORAL_ORACLE,p,output/(arm+'-oracle'))
            summary={k:metric(v['recovery'],labels_now) for k,v in evaluated.items()}
            quality={}
            for mode,masked in [('provided_origin',False),('known_shared_sensitivity',True)]:
                table=summarize(oral_secondary_rows(ORAL_ORACLE/'rows.jsonl.gz',refs,masked),
                                assigned,refs,full_lengths,oral['targets'])
                quality[mode]=secondary(table,output/(arm+'-bin-quality-'+mode+'.tsv'))
            origins=('unknown' if i<0 else 'target_origin' if genomes[i] in oral['targets'] else 'non_target_origin'
                     for i in labels)
            cells=populations(ids,lengths,states,origins,clean,zip(map(int,quarantine),map(bool,shared),strict=True))
        arms[arm]=dict(primary=summary, secondary=quality, populations=cells)
        write(output/(arm+'-summary.json'),arms[arm])
    value=dict(unit=unit, arms=arms, native_information=info, full_assembly=expected,
               E009_N_quarantine_percent=3.3034 if e009 else None,
               oral_truth='provided-origin oracle, known-shared sensitivity' if not e009 else None,
               baselines_recomputed=False, primary_rule_changed=False)
    write(output/'review.json',value)
    return value


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--unit',choices=('semibin-e009','oral-taxonomy','semibin-oral'),required=True)
    for n in ('returned','output','marker','features'):
        p.add_argument('--'+n,type=Path,required=n!='features')
    a=p.parse_args()
    evaluate(a.unit,a.returned,a.output,a.marker,a.features)

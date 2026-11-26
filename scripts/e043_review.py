#!/usr/bin/env python3
"""Evaluate E043's independently delivered arms with the established truth evaluators."""

import argparse
from collections import Counter, defaultdict
import csv
import gc
import gzip
import importlib.util
import json
import os
from pathlib import Path
import sys

import numpy as np
import dl_binner as _owned_product

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))

from e009_truth import union
from e012_marker_audit import verify_truth
from e014_acquire import hashes
from e014_oral_truth import validate_row
from e024_coverage import binding, write
from e040_evaluate import metric
from e040_pairs import paired
from e041_review import OLD, target_rows
from e042_review import e009_classes, e009_support, exact_fragments
from e039_cached import read

EXP = ROOT/'experiments/E043-competitive-genome-assignment'
UNITS = ('E009-noGLM','E009-GLM','oral-noGLM')
ARMS = ('learned-full','analytic-fixed','learned-inherited')


def load_own(path, name):
    """Load a locked, post-seal research helper outside the inference package."""
    spec = importlib.util.spec_from_file_location(name,path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def historic_targets(folder, filename, expected):
    """Read the unchanged already evaluated target rows with their original identifiers."""
    path = folder/filename
    if binding(path)!=expected:
        raise ValueError('Frozen historical per-target evidence differs')
    with path.open() as handle:
        rows = list(csv.DictReader(handle,delimiter='\t'))
    out = {(r['unit'],r['genome']):r for r in rows}
    if len(out)!=len(rows):
        raise ValueError('Duplicate historical unit/target rows')
    return out


def partition_axes(path, keys=('ids','assignment')):
    """Retain just the needed fields from a previously verified full partition."""
    value = read(path)
    return {key:value[key] for key in keys}


def full_archive(folder, unit, admission):
    """Require every input and native result binding before a truth reader is opened."""
    payload = folder/unit/'restored/work'
    seal = read(payload/'completed.json')
    lock = read(EXP/'input-lock.json')['modes'][unit]
    if (admission['mode_seals'][unit]['seal'] != binding(payload/'completed.json')
            or seal['inputs'] != dict(lock['files'],model=admission['checkpoint'])
            or seal['axes'] != lock['axis'] or tuple(sorted(seal['arms'])) != tuple(sorted(ARMS))
            or seal['arms']['learned-full']['bank'] != seal['arms']['analytic-fixed']['bank']
            or any(binding(payload/n)!=b for n,b in seal['files'].items())):
        raise ValueError('Complete E043 native scientific output seal differs')
    return payload, seal


def evaluate_mode(folder, output, unit, payload, seal):
    """Describe the frozen E043 output layout to the original E031 truth evaluator."""
    import e017_review
    import e031_review
    from e039_oral_resume_review import streamed_export
    from dl_binner.information.export import validate_partition

    inputs = read(OLD/'local-review-inputs.json')
    features = ROOT/inputs['features'][unit]
    if (binding(features)!=seal['inputs']['features']
            or binding(features.with_suffix('.json'))!=seal['inputs']['features_metadata']):
        raise ValueError('Local feature axes differ from the verified native files')
    with np.load(features,allow_pickle=False) as arrays:
        data = {k:arrays[k] for k in ('ids','lengths','eligible','depth','exclusion_reason')}
    meta = read(features.with_suffix('.json'))
    axis = dict(rows=len(data['ids']),bp=int(data['lengths'].sum()),
                eligible=int(data['eligible'].sum()),samples=meta['samples'])
    if axis != seal['axes'] or data['depth'].shape != (axis['rows'],len(axis['samples'])):
        raise ValueError('Local native feature/depth populations differ')
    adapter = output.parent/f'{unit}-layout'
    parts, exports = adapter/'partitions', adapter/'exports'
    parts.mkdir(parents=True)
    exports.mkdir()
    for name in ARMS:
        arm = payload/name
        validate_partition(data,arm/'partition.json',features)
        os.link(arm/'partition.json',parts/f'{name}-partition.json')
        target = exports/name
        target.mkdir()
        for p in (arm/'export').iterdir():
            os.link(p,target/p.name)
    marker = inputs['E009_marker_clean' if unit.startswith('E009') else 'oral_marker_clean']
    old_contract, old_export = e031_review.contract,e017_review.export_contract
    try:
        e031_review.contract = lambda *_: (
            data,meta,parts,exports,ARMS,dict(status='PASS',axis=axis,experiment='E043',mode=unit,
                                             admission=binding(folder/'admission.json'),seal=binding(payload/'completed.json')))
        if unit.startswith('oral'):
            e017_review.export_contract = streamed_export
        return e031_review.review(folder,folder,unit,'student',features,'E043',ROOT/marker,ROOT/inputs['truth_root'],output)
    finally:
        e031_review.contract,e017_review.export_contract = old_contract,old_export


def oral_axis(truth_root, ids):
    """Preserve full ordered contig lengths and post-seal known source support."""
    folder = Path(truth_root)
    truth = read(folder/'manifest.json')
    proof = read(folder/'admission.json')
    if not proof['admitted'] or hashes(folder/'manifest.json')!=proof['manifest'] or hashes(folder/'rows.jsonl.gz')!=truth['rows']:
        raise ValueError('Accepted Oral source truth changed')
    length, evidence, masked = np.empty(len(ids),np.int64),{},set()
    with gzip.open(folder/'rows.jsonl.gz','rt') as stream:
        for i,(ident,line) in enumerate(zip(ids,stream,strict=True)):
            row = json.loads(line)
            if row['id']!=ident:
                raise ValueError('Opaque Oral source order differs')
            length[i] = row['length']
            g = row['genome']
            if g is not None and row['source_intervals']:
                support = validate_row(row,truth['references'])
                evidence[i] = ((g,row['reference'],support,tuple(map(tuple,row['source_intervals']))),)
                if row['shared_forward_query'] or row['shared_complete_reference']:
                    masked.add(i)
    return length,evidence,masked,truth['targets']


def e009_axis(ids):
    """Normalize E009 conservative loci and credit confirmed query mass once per source genome."""
    directory = verify_truth(read(ROOT/'experiments/E013-marker-quality/review-lock.json'))
    truth = read(directory/'truth.json')
    target = read(directory/'targets.json')
    if ids != truth['ordered_contig_ids']:
        raise ValueError('Original E009 truth/partition axes differ')
    ret, evidence = np.empty(len(ids),np.int64),{}
    for i,ident in enumerate(ids):
        row = truth['contigs'][ident]
        ret[i] = row['length']
        query = dict(row['confirmed_query_bp'])
        spans = []
        for ref,v in row['source_intervals'].items():
            g = truth['reference_axis'][ref]['genome']
            spans.append((g,ref,query.pop(g,0),v))
        # The v2 sweep can recognize one source genome without localizing the
        # query to one replicon/coordinate within that genome. Count that
        # genuine query mass for purity and keep its recovery credit at zero.
        spans.extend((g,None,n,()) for g,n in query.items() if n)
        if sum(n for _,_,n,_ in spans) != sum(row['confirmed_query_bp'].values()):
            raise ValueError('Normalized E009 purity mass differs')
        if spans:
            evidence[i] = spans
    return ret,evidence,{g:target['genome_lengths'][g] for g in target['targets']}


def plausible(bank, lengths, refs, evidence):
    """Credit accepted-purity candidate loci and indicate when multiple contigs are necessary."""
    off, members, eligible = (bank[k] for k in ('offsets','members','selected'))
    out, assessed = [],np.zeros(len(off)-1,dtype=bool)
    for i,(lo,hi) in enumerate(zip(off,off[1:])):
        rows = eligible[members[lo:hi]]
        bp = int(lengths[rows].sum())
        query, support, best_one = Counter(),defaultdict(list),Counter()
        for q in rows:
            per_target = Counter()
            for g,r,n,spans in evidence(int(q)):
                query[g] += n
                support[g,r].extend(spans)
                per_target[g] += sum(b-a for a,b in union(spans))
            for g,n in per_target.items():
                best_one[g] = max(best_one[g],n)
        candidates = {g for g,n in query.items() if 20*n >= 19*bp}
        if not candidates:
            continue
        assessed[i] = True
        if bp < 200000:
            continue
        credited = Counter()
        for (g,r),spans in support.items():
            if g in candidates and g in refs:
                credited[g] += sum(b-a for a,b in union(spans))
        for g,n in credited.items():
            t90 = 10*n >= 9*refs[g]
            fragment = t90 and 10*best_one[g] < 9*refs[g]
            out.append((i,g,n,t90,fragment))
    return out,assessed


def witness(bank, candidates):
    """Compute earlier exact packing objectives with contig and target conflicts."""
    from itertools import combinations
    from scipy.optimize import Bounds, LinearConstraint, milp
    from scipy.sparse import coo_matrix

    if not candidates:
        return {k:dict(value=0,chosen=[]) for k in ('recovered_bp','T90','multiple_required_T90')}
    own, genome = defaultdict(list),defaultdict(list)
    offsets,members = bank['offsets'],bank['members']
    for j,(i,g,*_) in enumerate(candidates):
        genome[g].append(j)
        for row in members[offsets[i]:offsets[i+1]]:
            own[int(row)].append(j)
    # Group incidence directly is equivalent to the earlier pairwise conflict
    # formulation and avoids producing O(k^2) pairs for common contigs.
    groups = {tuple(g) for g in (*genome.values(),*own.values()) if len(g)>1}
    groups = sorted(groups)
    r = np.repeat(np.arange(len(groups)),[len(g) for g in groups])
    c = np.fromiter((x for g in groups for x in g),dtype=np.int32)
    mat = coo_matrix((np.ones(len(r)),(r,c)),shape=(len(groups),len(candidates))).tocsr()
    summary = {}
    for key,field in [('recovered_bp',2),('T90',3),('multiple_required_T90',4)]:
        weights = np.asarray([x[field] for x in candidates],dtype=float)
        result = milp(-weights,integrality=np.ones(len(weights)),bounds=Bounds(0,(weights>0).astype(int)),
                      constraints=LinearConstraint(mat,0,1),options={'mip_rel_gap':0.})
        if not result.success:
            raise RuntimeError('Unverified exact packing witness: '+result.message)
        take = np.rint(result.x)
        if (not np.allclose(take,result.x) or np.any(mat@take>1) or abs(weights@take+result.mip_dual_bound)>.1):
            raise ValueError('Exact witness failed independent constraints/bound')
        summary[key] = dict(value=int(weights@take),chosen=[candidates[i][0] for i in np.flatnonzero(take)])
    return summary


def inherited_contacts(bank, unit, folder):
    """Link each offered home to both accepted older nearest-neighbor axes."""
    layout = folder/'data'
    stored = read(layout/'bindings.json')[unit]
    old_inventory = ROOT/'artifacts/e031-bootstrap-preserving-learning/learning-inspection-20261103/inventory.json'
    lock = read(EXP/'input-lock.json')
    if binding(old_inventory) != lock['inventory_E031']:
        raise ValueError('Independently accepted E031 input inventory differs')
    original = read(old_inventory)['all_work_members']
    row_axis, members, offsets = (bank[k] for k in ('selected','members','offsets'))
    inverse = np.full(lock['modes'][unit]['axis']['rows'],-1,np.int32)
    inverse[row_axis] = np.arange(len(row_axis))
    owners = [[] for _ in row_axis]
    for h, i in enumerate(bank['home_group']):
        for row in members[offsets[i]:offsets[i+1]]:
            owners[int(row)].append(h)
    offers, positions = bank['shortlist'],bank['shortlist_offsets']
    contact = np.zeros(len(offers),np.uint8)
    paths = {'E030':'forest/result/retrieval/neighbors.npz','E023':'e023/science/result/hierarchy.npz'}
    for bit, (name, location) in enumerate(paths.items(),start=0):
        item = stored[name]
        cached = layout/f'{unit}-{name}.npz'
        if item['original']!=original[f'{unit}/{location}'] or binding(cached)!=item['projection']:
            raise ValueError('Projected old-neighbor provenance differs')
        with np.load(cached,allow_pickle=False) as data:
            selected, nearest = data['selected'],data['neighbors']
        internal = inverse[selected]
        if not np.array_equal(np.sort(internal),np.arange(len(row_axis))):
            raise ValueError('Old and E043 eligible axes differ')
        for q, old_row in zip(internal,nearest,strict=True):
            ids = set()
            for neighbor in internal[old_row]:
                if neighbor != q:
                    ids.update(owners[int(neighbor)])
            a,b = positions[q:q+2]
            contact[a:b] |= np.fromiter((int(v) in ids for v in offers[a:b]),bool,b-a).astype(np.uint8)<<bit
    tags = ('neither','E030_only','E023_only','both')
    every = np.bincount(contact,minlength=4)
    greatest = np.bincount(offers,minlength=len(bank['home_group']))
    per_home = []
    for flag in range(4):
        v = np.bincount(offers[contact==flag],minlength=len(greatest))
        per_home.append(v)
    return dict(comparisons=dict(zip(tags,map(int,every))),by_home=[
        dict(home=i,candidate=int(j),comparisons=int(greatest[i]),
             old_contacts={k:int(v[i]) for k,v in zip(tags,per_home)})
        for i,j in enumerate(bank['home_group'])])


def bins_by_provenance(bank, candidates, chosen, truth_pass, probabilities):
    """Report exposure and purity calibration by original and new candidate tags."""
    output, target_counts = defaultdict(Counter),defaultdict(set)
    for i,g,_,ok,_ in candidates:
        if ok:
            for tag in bank['families'][i].split('|'):
                target_counts[tag].add(g)
    chosen_set = set(map(int,chosen))
    for i,(labels,bp) in enumerate(zip(bank['families'],bank['bp'],strict=True)):
        for label in labels.split('|'):
            output[label].update(candidates=1,selected=(i in chosen_set),total_membership_bp=int(bp),
                                 pass_95=bool(truth_pass[i]),brier_sum=float((probabilities[i]-truth_pass[i])**2))
    return {tag:dict(metadata,adequate_target_count=len(target_counts[tag]),
                     pass_brier=metadata['brier_sum']/metadata['candidates']) for tag,metadata in output.items()}


def bins_by_support(bank, truth_pass, probabilities):
    """Summarize calibration by declared whole support count and DNA mass."""
    summary = defaultdict(Counter)
    for i,(count,bp) in enumerate(zip(np.diff(bank['offsets']),bank['bp'],strict=True)):
        count_band = '1' if count==1 else '2-5' if count<=5 else '6-16' if count<=16 else '17+'
        mass_band = '<10kb' if bp<10000 else '10-199kb' if bp<200000 else '200-999kb' if bp<1000000 else '1Mb+'
        summary[count_band,mass_band].update(
            n=1,passes=bool(truth_pass[i]),predicted=float(probabilities[i]),
            brier=float((probabilities[i]-truth_pass[i])**2))
    return [dict(support_count=k[0],bp=k[1],n=v['n'],observed=v['passes']/v['n'],
                 predicted=v['predicted']/v['n'],brier=v['brier']/v['n']) for k,v in sorted(summary.items())]


def query_diagnostics(bank, votes, probabilities, null, labels, original, lengths, depth_class,
                      markers, evidence, new_bins, old_bins):
    """Measure abstention, source-discordant movement and input strata on the exact query axis."""
    sources = {b['bin_id']:b['dominant_origin'] for b in new_bins}
    before = {b['bin_id']:b['dominant_origin'] for b in old_bins}
    bins = ('below-1000','1000-to-2499','2500-to-9999','at-least-10000')
    out = defaultdict(Counter)
    cuts = bank['shortlist_offsets']
    for i,row in enumerate(bank['selected']):
        row = int(row)
        bp = int(lengths[row])
        label, prior = labels[row],original[row]
        band = bins[int(bp>=1000)+int(bp>=2500)+int(bp>=10000)]
        k = (band,depth_class[row],bool(markers[row]))
        info = out[k]
        info.update(queries=1,bp=bp,newly_assigned=(prior<0<=label),went_unassigned=(label<0<=prior),
                    assigned=(label>=0))
        if votes[i]<0:
            a,b = cuts[i:i+2]
            reason = ('no_home' if a==b else 'unresolved_largest_or_tied'
                      if null[i]>=probabilities[a:b].max() else 'margin_abstention')
            info[reason]+=1
        truth = Counter()
        for g,_,n,_ in evidence(row):
            truth[g]+=n
        known = sum(truth.values())
        new_source = sources.get(label)
        old_source = before.get(prior)
        if label>=0:
            info['assigned_unconfirmed_bp'] += bp-known
            if new_source is not None:
                info['assigned_confirmed_foreign_bp'] += known-truth[new_source]
                first = truth.most_common(2)
                if first and (len(first)==1 or first[0][1]>first[1][1]) and first[0][0]!=new_source:
                    info['rival_destination_rows']+=1
                    info['newly_assigned_to_rival_rows']+=prior<0
                    info['from_own_to_rival_rows']+=prior>=0 and old_source==first[0][0]
    return [dict(length=k[0],depth=k[1],reliable_marker=k[2],**v) for k,v in sorted(out.items())]


def losses(full, old_part, new_parts, old_bins, known, length):
    """Compare the same qualifying E032 parents offered complete extensions in the full bank."""
    prior = np.asarray(old_part['assignment'],np.int32)
    counts = Counter(prior[prior>=0])
    qualified = {}
    for b in old_bins:
        g = b['dominant_origin']
        if b['bp'] >= 200000 and b['confirmed_purity'] is not None and b['confirmed_purity'] >= .95 and g:
            label = b['bin_id']
            if isinstance(label,str):
                label = int(label.rsplit('_',1)[-1])-1
            qualified[label] = g
    exposure = set()
    offsets,members,axis = (full[k] for k in ('offsets','members','selected'))
    for i,kind in enumerate(full['families']):
        if 'completion' not in kind.split('|'):
            continue
        old = prior[axis[members[offsets[i]:offsets[i+1]]]]
        for a,n in Counter(old).items():
            if a in qualified and n == counts[a] and n < len(old):
                exposure.add(a)
    target_intersections = {arm:defaultdict(Counter) for arm in new_parts}
    total, whole = Counter(),{a:defaultdict(Counter) for a in new_parts}
    old_home = {arm:defaultdict(Counter) for arm in new_parts}
    for i,a in enumerate(prior):
        for arm,labels in new_parts.items():
            b = labels[i]
            if a in exposure:
                old_home[arm][int(a)][int(b)] += 1
            if b >= 0:
                for g,r,confirmed,spans in known.get(i,()):
                    whole[arm][int(b)][g] += confirmed
        if a not in exposure:
            continue
        target = qualified[a]
        credit = sum(n for g,_,n,_ in known.get(i,()) if g==target)
        total[a] += credit
        for arm,labels in new_parts.items():
            if labels[i]>=0:
                target_intersections[arm][int(a)][int(labels[i])] += credit
    report = {}
    for arm,labels in new_parts.items():
        bp = np.bincount(labels[labels>=0],weights=length[labels>=0])
        nrows = Counter(labels[labels>=0])
        disposition = {}
        for a in sorted(exposure):
            target = qualified[a]
            locations = target_intersections[arm][a]
            retained = any(2*v>=total[a] and 20*whole[arm][b][target]>=19*bp[b] for b,v in locations.items())
            moved = old_home[arm][a]
            intact = next((b for b,n in moved.items() if b>=0 and n==counts[a]),None)
            crossing = intact is not None and nrows[intact]>counts[a] and 20*whole[arm][intact][target]<19*bp[intact]
            classification = 'intact' if intact is not None else 'split' if any(b>=0 for b in moved) else 'unassigned'
            disposition[int(a)] = dict(target=target,loss=not retained,intact_addition_crossing=bool(crossing),
                                       original_target_bp=total[a],classification=classification)
        report[arm] = dict(purity_losses=sum(x['loss'] for x in disposition.values()),
                           crossings=sum(x['intact_addition_crossing'] for x in disposition.values()),
                           parents=disposition)
    return dict(same_parent_exposures=len(exposure),arms=report)


def summarize(sources, output, neighbors):
    """Apply all frozen integer gates to delivered results after established evaluator readback.

    sources maps each evaluated unit to its (inspection folder, admission). The frozen
    disposition is computed only when all three units are present; otherwise the
    review is PARTIAL and records the per-unit endpoints without a disposition.
    """
    units = tuple(u for u in UNITS if u in sources)
    freeze = load_own(EXP/'evaluate.py','e043_frozen_evaluation')
    inputs = read(OLD/'local-review-inputs.json')
    primary, pairs, diag, targets, matched_controls = {},{},{},[],{}
    cache = read(ROOT/'experiments/E032-biological-candidate-selection/comparison-review.json')
    learning = read(ROOT/'experiments/E031-bootstrap-preserving-learning/learning-review.json')
    context = read(ROOT/'experiments/E042-whole-anchor-completion/comparison-review.json')
    old_e031 = historic_targets(ROOT/'experiments/E031-bootstrap-preserving-learning',
                                'learning-targets.tsv',learning['target_table'])
    old_e042 = historic_targets(ROOT/'experiments/E042-whole-anchor-completion',
                                'targets.tsv',context['per_target'])
    mechanism = None
    references = read(ROOT/'experiments/E040-taxonomy-and-native-references/comparison-review.json')
    focal = {x['genome'] for x in references['paired']['semibin_Oral_parent_evidence']['rows'] if
             not x['at_least_90pct_support_in_single_E032_bin'] and 10*x['best_E032_recovered_bp']<9*x['reference_bp']}
    if len(focal)!=32:
        raise ValueError('Prospective focal Oral target set differs')
    for unit in units:
        folder, admission = sources[unit]
        payload, seal = full_archive(folder,unit,admission)
        oldfile = OLD/f'review-{unit}'/'review.json'
        if binding(oldfile)!=cache['raw_reviews'][unit]:
            raise ValueError('Original E032 truth evaluation differs')
        old = read(oldfile)['arms']['post']
        oldpath = OLD/f'verified-all/work/{unit}/select/result/post-partition.json'
        if binding(oldpath)!=seal['inputs']['E032'] or old['partition']!=binding(oldpath):
            raise ValueError('Actual E032 parent bytes differ')
        oldpart = partition_axes(oldpath)
        native = evaluate_mode(folder,output/f'review-{unit}',unit,payload,seal)
        parts = {name:partition_axes(payload/name/'partition.json') for name in ARMS}
        ids = parts['learned-full']['ids']
        if oldpart['ids']!=ids or any(v['ids']!=ids for v in parts.values()):
            raise ValueError('E032 and E043 complete contig axes differ')
        for part in parts.values():
            part['ids'] = ids
        if neighbors:
            provenance = read(neighbors/'data/bindings.json')[unit]['markers']
            path = neighbors/'data'/f'{unit}-markers.npy'
            if (binding(path)!=provenance['projection'] or provenance['original']!=seal['inputs']['markers']
                    or provenance['features']!=seal['inputs']['features']):
                raise ValueError('Projected physical marker axis differs')
            markers = np.load(path,allow_pickle=False)
            with np.load(ROOT/inputs['features'][unit],allow_pickle=False) as features:
                positive = (features['depth']>0).any(1)
                measured = features['depth_measured'] if 'depth_measured' in features else np.ones(len(ids),bool)
            depth_class = np.where(measured,np.where(positive,'measured_positive','measured_zero'),'missing')
            if markers.shape!=depth_class.shape or markers.shape!=(len(ids),):
                raise ValueError('Missing marker or depth strata')
        if unit.startswith('E009'):
            length,evidence,refs = e009_axis(ids)
            eids,esupport = e009_support()
            masked = set()
        else:
            length,evidence,masked,refs = oral_axis(ROOT/inputs['truth_root'],ids)
        diag[unit] = {}
        pairs[unit] = {}
        matched_controls[unit] = {}
        primary[unit] = {}
        contacts = {}
        views = ('origin',) if unit.startswith('E009') else ('origin','known_shared_mask')
        for view in views:
            mask = view=='known_shared_mask'
            def rows(i):
                return () if mask and i in masked else evidence.get(i,())
            result = {}
            for arm in ARMS:
                raw = native['arms'][arm]
                pr = target_rows(raw,unit,mask)
                labels = parts[arm]['assignment']
                if unit.startswith('E009'):
                    fragment = e009_classes(eids,esupport,parts[arm],pr)
                else:
                    support = ((item[0][0],item[0][2]) if item else (None,0) for item in map(rows,range(len(ids))))
                    fragment = exact_fragments(parts[arm],support,pr)
                m = metric(pr,labels)
                result[arm] = dict(m,fragment_dependence=fragment,
                                   multiple_required_T90=fragment['counts'].get('multi_contig_required',0),
                                   populations=raw['export_contract'],native_retrieval=seal['arms'][arm]['retrieval_audit'])
                if arm=='learned-full':
                    dest = primary[unit] if unit.startswith('E009') else primary[unit].setdefault(view,{})
                    dest.update(reference_bp=m['provided_reference_bp'],recovered_bp=m['recovered_bp'],
                                T90=m['target_T90'],multiple_required_T90=result[arm]['multiple_required_T90'])
                baseline = target_rows(old,unit,mask)
                result[arm]['vs_E032'] = paired(baseline,pr)
                for x,y in zip(sorted(baseline,key=lambda r:r['genome']),sorted(pr,key=lambda r:r['genome']),strict=True):
                    if x['genome']!=y['genome']:
                        raise ValueError('Historical E032 target population differs')
                    historical_e031 = historical_e042 = None
                    if not mask:
                        key = unit,y['genome']
                        a,b = old_e031[key],old_e042[key]
                        if (any(int(r['reference_bp'])!=y['reference_bp'] for r in (a,b))
                                or int(a['assembly_confirmed_bp'])!=y['assembly_confirmed_bp']
                                or int(b['represented_bp'])!=y['assembly_confirmed_bp']):
                            raise ValueError('E031/E042 historical outcome uses a different truth denominator')
                        historical_e031,historical_e042 = int(a['E023_selected_bp']),int(b['E042_confirmed_bp'])
                    targets.append(dict(mode=unit,view=view,arm=arm,target=y['genome'],reference_bp=y['reference_bp'],
                                        represented_bp=y['assembly_confirmed_bp'],E031_E023_bp=historical_e031,
                                        E032_bp=x['recovered_bp'],E042_bp=historical_e042,
                                        E043_bp=y['recovered_bp'],delta_bp=y['recovered_bp']-x['recovered_bp']))
            pairs[unit][view] = result
            learned = target_rows(native['arms']['learned-full'],unit,mask)
            matched_controls[unit][view] = {
                control:paired(target_rows(native['arms'][control],unit,mask),learned)
                for control in ARMS[1:]}
            with np.load(payload/'full.npz',allow_pickle=False) as stream:
                full = {k:stream[k] for k in stream.files}
            with np.load(payload/'inherited.npz',allow_pickle=False) as stream:
                inherited = {k:stream[k] for k in stream.files}
            diag[unit][view] = {}
            available = {}
            for name,bank in [('full',full),('inherited',inherited)]:
                candidates, truth_pass = plausible(bank,length,refs,rows)
                available[name] = candidates
                diag[unit][view][name] = dict(witness=witness(bank,candidates),
                                             adequate_T90_targets=sorted({g for _,g,_,ok,_ in candidates if ok}),
                                             fragment_required_targets=sorted({g for _,g,_,_,multi in candidates if multi}))
                if neighbors and name not in contacts:
                    contacts[name] = inherited_contacts(bank,unit,neighbors)
                for arm in (('learned-full','analytic-fixed') if name=='full' else ('learned-inherited',)):
                    with np.load(payload/f'{arm}.npz',allow_pickle=False) as score:
                        chosen = score['chosen']
                        pass_prob = score['pass_score']
                    summary = freeze.opportunities(bank,chosen,length,refs,rows)
                    ranges = np.minimum((5*pass_prob).astype(int),4)
                    reliability = [dict(n=int((ranges==i).sum()),positives=int(truth_pass[ranges==i].sum()),
                                        predicted=float(pass_prob[ranges==i].mean()) if (ranges==i).any() else None)
                                   for i in range(5)]
                    diag[unit][view][arm] = dict(opportunities=summary,reliability=reliability,
                        pass_brier=float(np.mean((pass_prob-truth_pass)**2)),
                        by_provenance=bins_by_provenance(bank,candidates,chosen,truth_pass,pass_prob),
                        by_support=bins_by_support(bank,truth_pass,pass_prob),
                        focal_Oral={g:summary[g] for g in sorted(focal)} if unit.startswith('oral') else None)
                    chosen_set = set(chosen)
                    chosen_pure = Counter(g for i,g,n,_,_ in candidates if i in chosen_set and n)
                    diag[unit][view][arm]['redundant_pure_selected_pieces'] = {
                        g:n for g,n in chosen_pure.items() if n>1}
                    if neighbors:
                        label = 'conservative_sequence' if unit.startswith('E009') else (
                            'known_shared_sensitivity' if mask else 'provided_origin')
                        votes, probs, null = (bank[k] for k in ('votes','home_probability','unresolved'))
                        if arm=='analytic-fixed':
                            with np.load(payload/'analytic-fixed-competition.npz',allow_pickle=False) as scores:
                                votes,probs,null = (scores[k] for k in ('votes','home_probability','unresolved'))
                        diag[unit][view][arm]['query_strata'] = query_diagnostics(
                            bank,votes,probs,null,parts[arm]['assignment'],oldpart['assignment'],length,
                            depth_class,markers,rows,native['arms'][arm]['secondary'][label]['bins'],
                            old['secondary'][label]['bins'])
            if unit.startswith('oral') and not mask:
                new = {a:np.asarray(parts[a]['assignment'],np.int32) for a in ARMS[:2]}
                audit = losses(full,oldpart,new,old['secondary']['provided_origin']['bins'],evidence,length)
                added = ({g for _,g,_,_,mult in available['full'] if mult}
                         -{g for _,g,_,ok,_ in available['inherited'] if ok})
                mechanism = dict(additional_adequate_fragment_targets=len(added),additional_targets=sorted(added),
                    same_parent_exposures=audit['same_parent_exposures'],parent_audit=audit,
                    learned_purity_losses=audit['arms']['learned-full']['purity_losses'],
                    analytic_purity_losses=audit['arms']['analytic-fixed']['purity_losses'],
                    learned_Oral_R95_bp=result['learned-full']['recovered_bp'],
                    analytic_Oral_R95_bp=result['analytic-fixed']['recovered_bp'])
            del full,inherited
            gc.collect()
        diag[unit]['old_graph_contact'] = contacts if neighbors else None
        write(output/f'{unit}-diagnostics.json',diag[unit])
        del native,parts,evidence
        gc.collect()
    with (output/'paired-targets.tsv').open('x') as stream:
        table = csv.DictWriter(stream,fieldnames=list(targets[0]),delimiter='\t')
        table.writeheader()
        table.writerows(targets)
    complete = units == UNITS
    disposition = freeze.decision(primary,mechanism) if complete else None
    value = dict(status='COMPLETE' if complete else 'PARTIAL',disposition=disposition,primary=primary,
                 mechanism=mechanism,modes=pairs,
                 matched_controls=matched_controls,
                 historical_endpoints={k:dict(E031_E023=learning['primary_integer_metrics']['E023'][k],
                     E042=context['modes'][k]['after']) for k in units},
                 native_reference_endpoints={k:v['arms']['post']['primary'] for k,v in references['new'].items()},
                 evidence={u:binding(sources[u][0]/'admission.json') for u in units},
                 paired_targets=binding(output/'paired-targets.tsv'),
                 diagnostics={n:binding(output/f'{n}-diagnostics.json') for n in units})
    write(output/'comparison-review.json',value)
    print(disposition,flush=True)


def main(folders, output, neighbors=None, partial=False):
    """Combine independent post-stop admissions, then evaluate and retain matched control effects.

    Each folder holds one admission.json: a SUCCESS_VERIFIED whole workflow, or a
    SEPARATE_MODE_ADMISSION of completed modes from a failed workflow. Every unit
    must be admitted exactly once; all three are required unless partial is set.
    """
    sources = {}
    for folder in folders:
        proof = read(folder/'admission.json')
        if (proof['status'] not in ('SUCCESS_VERIFIED','SEPARATE_MODE_ADMISSION')
                or (proof['status']=='SUCCESS_VERIFIED' and not proof['workflow_completed'])
                or not proof['every_delivered_archive_verified'] or proof['provider_status']!='TERMINATED'):
            raise ValueError('E043 truth review requires independent verified post-stop admission')
        for unit in proof['mode_seals']:
            if unit in sources or unit not in UNITS:
                raise ValueError('Each E043 unit must be admitted exactly once: '+unit)
            sources[unit] = (folder,proof)
    if not sources or (not partial and set(sources)!=set(UNITS)):
        raise ValueError('E043 truth review requires all three admitted modes')
    output.mkdir()
    summarize(sources,output,neighbors)


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('output',type=Path)
    cli.add_argument('inspections',type=Path,nargs='+',help='Admission folders covering the units')
    cli.add_argument('--neighbors',type=Path)
    cli.add_argument('--partial',action='store_true',help='Evaluate an admitted subset without a disposition')
    a = cli.parse_args()
    main(a.inspections,a.output,a.neighbors,a.partial)

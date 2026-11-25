"""Review the completed reference screens and seal the E043 fit inputs."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import subprocess

from acquire import records
from metadata import binding, write_json
from review import E009_ETAG, E009_URL, alignments, union_bp
from screen import ARCHIVES, CATALOGS, MAP, REPO, verified_chromosomes


def tree_lower_bound(nodes, index, ani_min):
    """Bound this tree over raw ANI above ani_min and all other feature values."""
    node = nodes[index]
    v = node['value']
    if v['is_leaf']:
        return v['pred']
    right = tree_lower_bound(nodes,node['right'],ani_min)
    if v['feature_index'] == 0 and ani_min > v['feature_value'] + .0001:
        return right
    return min(right,tree_lower_bound(nodes,node['left'],ani_min))


def correction_audit(root):
    """Check that v0.4.0 search's regressor cannot hide a qualifying raw ANI hit."""
    evidence = root/'skani-flag-audit'
    source = (evidence/'model.rs').read_text()
    model = json.loads(re.search(r'pub const MODEL\s*:\s*&str\s*=\s*r#"\s*(.*?)\s*"#;',source,re.S)[1])
    config = model['conf']
    if (config['loss'] != 'LAD' or config['initial_guess_enabled']
            or config['shrinkage'] <= 0 or config['iterations'] != len(model['trees'])):
        raise ValueError('skani regression configuration differs from the audited model')
    lower = model['bias'] + config['shrinkage'] * sum(
        tree_lower_bound(tree['tree']['tree'],0,94.9999) for tree in model['trees'])
    if lower < 93.1:
        raise ValueError('Could not establish conservative ANI shortlist coverage')
    return dict(status='SEARCH_CORRECTION_ACTIVE',minimum_regression_prediction_percent=lower,
                conservative_lower_percent=93., raw_ANI_gate_percent=95.,
                AF_changed_by_regressor=False, model_compression=125, sketch_compression=70,
                source={p:binding(evidence/p) for p in (
                    'search.rs','chain.rs','triangle.rs','regression.rs','model.rs',
                    'skani-Cargo.lock','gbdt-0.1.1.crate')})


def check_e009(root, binary, panel, completed):
    """Directly align each retained near hit against its particular verified isolate."""
    transport = root/'e009-transport'
    headers = dict(line.strip().split(':', 1) for line in (transport/'headers.txt').read_text().splitlines()
                   if ':' in line)
    if (headers.get('etag', '').strip('" ') != E009_ETAG
            or headers.get('content-length', '').strip() != str(ARCHIVES['E009'][1])
            or completed['status'] not in ('NO_HIT_AT_FROZEN_ANI_AF_THRESHOLDS','REVIEW_REQUIRED')
            or (transport/'exit').read_text().strip() != '0'
            or completed['transfer_exit'] != binding(transport/'exit')):
        raise ValueError('E009 results do not bind the exact publisher transfer')
    if binding(binary) != panel['binary']:
        raise ValueError('Changed native alignment program')
    out = root/'e009-overlap-review'
    out.mkdir()
    details, host_supported = [], defaultdict(lambda: defaultdict(list))
    flagged = set()
    shortlist = completed['direct_review_shortlist']
    correction = correction_audit(root)
    if shortlist['min_ANI'] > correction['conservative_lower_percent'] or shortlist['min_smaller_axis_AF'] > 65:
        raise ValueError('The direct review shortlist could miss a raw qualifying estimate')
    fasta_by_sha = {binding(p)['sha256']:p for p in (root/'ani-E009/shortlist').glob('*.fa')}
    for i, hit in enumerate(shortlist['records']):
        source = fasta_by_sha[hit['fasta']['sha256']]
        if binding(source) != hit['fasta']:
            raise ValueError('Direct alignment FASTA differs from ANI evidence')
        isolate = root/'isolates'/hit['isolate']/'chromosomes.fna'
        with source.open('rb') as stream:
            queries = {key:dict(bp=len(dna)) for key,dna in records(stream)}
        targets = {v['record']:v for v in panel['axis'].values() if v['assembly'] == hit['isolate']}
        if list(queries) != hit['records'] or not targets:
            raise ValueError('Direct alignment sequence axis differs from the ANI evidence')
        prefix = out/f'pair-{i:04d}'
        paf, stderr = prefix.with_suffix('.paf'), prefix.with_suffix('.log')
        index_opts = ['-k','15','-w','7']
        cmd = [str(binary), *MAP, *index_opts, str(isolate), str(source)]
        with paf.open('xb') as output, stderr.open('xb') as log:
            subprocess.run(cmd, check=True, stdout=output, stderr=log)
        stats = {}
        for threshold in (85, 92, 95):
            qaxis, taxis = defaultdict(list), defaultdict(list)
            for row, _, _, start, end, lo, hi, matches, span in alignments(paf,queries,targets):
                if 100*matches >= threshold*span:
                    qaxis[row[0]].append((start,end))
                    taxis[row[5]].append((lo,hi))
            qtotal, ttotal = (sum(x['bp'] for x in axis.values()) for axis in (queries,targets))
            af = union_bp(qaxis)/qtotal if qtotal < ttotal else union_bp(taxis)/ttotal
            stats[threshold] = dict(source_union_bp=union_bp(qaxis),isolate_union_bp=union_bp(taxis),
                                    smaller_AF=af)
            if threshold == 92 and hit['host_segment'] is not None:
                for chrom, spans in taxis.items():
                    host_supported[hit['isolate']][chrom].extend(spans)
        # Use the relaxed identity view for a conservative non-overlap decision.
        # Fragmented local mappings can make an ANI estimate and a high-identity HSP
        # fraction disagree. Keep potentially qualifying cases for manual review.
        if ((hit['ANI'] >= 95 and hit['smaller_axis_AF'] >= 65)
                or (hit['host_segment'] is None and stats[92]['smaller_AF'] >= .65)):
            flagged.add(hit['isolate'])
        details.append(dict(shortlist=hit, stats=stats, mapper=cmd, paf=binding(paf),stderr=binding(stderr)))
    host = {}
    for isolate, spans in host_supported.items():
        bp = sum(x['bp'] for x in panel['axis'].values() if x['assembly'] == isolate)
        host[isolate] = union_bp(spans)/bp
        if host[isolate] >= .65:
            flagged.add(isolate)
    data = dict(status='REVIEW_REQUIRED' if flagged else 'NO_EXCLUSION_HIT', review_required=sorted(flagged),
                publisher=dict(url=E009_URL, etag=E009_ETAG, headers=binding(transport/'headers.txt'),
                               transfer=binding(transport/'transfer.txt'),
                               timing={p:binding(transport/p) for p in ('started.utc','ended.utc')}),
                ani=binding(root/'ani-E009/completed.json'), correction_audit=correction,
                direct_alignments=details, host_92_AF=host)
    write_json(out/'review.json',data)
    return data


def admit(root, binary):
    """Build the provider manifest from observed source, overlap and interval evidence."""
    historical = Path(__file__).with_name('source-observed.json')
    prior = json.loads(historical.read_text())
    for path, expected in prior['files'].items():
        if binding(root/path) != expected:
            raise ValueError(f'Changed preserved source evidence: {path}')
    index = root/'screen-index/index.json'
    panel = json.loads(index.read_text())
    masks = root/'both-axis-mask.json'
    mask = json.loads(masks.read_text())
    if (mask['status'] != 'WITHIN_PANEL_BOTH_AXES_REVIEWED'
            or mask['prior'] != binding(root/'shared-panel/review.json')
            or mask['eligible_intervals'].keys() != panel['axis'].keys()):
        raise ValueError('Final allowed intervals do not bind the reviewed isolate axis')
    exact = json.loads((root/'reference-inventory.json').read_text())
    if exact['matching_isolates'] or prior['between_fold_threshold_pairs']:
        raise ValueError('Exact reference match or cross-fold ANI threshold pair')
    screened = {}
    for name in ('E009','Oral','reserved'):
        directory = root/f'ani-{name}'
        path = directory/'completed.json'
        screen = json.loads(path.read_text())
        _, size, sha = ARCHIVES[name]
        if (screen['archive'] != dict(bytes=size,sha256=sha) or screen['isolate_axis'] != binding(index)
                or screen['catalog'] != binding(REPO/CATALOGS[name])
                or any(binding(directory/k) != v for k,v in screen['files'].items())
                or screen['counts']['record_count'] != exact['pools'][name]['records']
                or screen['counts']['bp'] != exact['pools'][name]['bp']):
            raise ValueError(f'Screen evidence differs from the catalog and source freeze for {name}')
        if name == 'E009':
            reviewed = check_e009(root,binary,panel,screen)
            if reviewed['review_required']:
                raise ValueError('E009 direct alignments require overlap adjudication')
            path = root/'e009-overlap-review/review.json'
        elif screen['high'] or screen['status'] != 'NO_HIT_AT_FROZEN_ANI_AF_THRESHOLDS':
            raise ValueError(f'Prior {name} exclusion requires renewed review')
        screened[name] = path

    admitted, axes = {}, defaultdict(dict)
    for key, info in panel['axis'].items():
        axes[info['assembly']][info['record']] = mask['eligible_intervals'][key]['allowed']
    for pack, chrom in verified_chromosomes(root):
        info = pack['candidate']
        accession = info['accession']
        if accession not in axes:
            continue
        fold = panel['folds'][info['family']]
        fasta = root/'isolates'/accession/'chromosomes.fna'
        if set(axes[accession]) != set(chrom) or mask['per_isolate_windows'][accession] < 8:
            raise ValueError('The allowed source axis is incomplete or lacks eight independent loci')
        admitted[accession] = dict(accession=accession,biosample=info['biosample'],
                                   family=info['family'],species=info['lineage'][6],fold=fold,
                                   fasta=str(fasta.relative_to(root)),sha256=pack['chromosome_FASTA']['sha256'],
                                   chromosomes=axes[accession])
    if len(admitted) != 33 or set(admitted) != set(axes) or Counter(panel['folds'].values()) != {
            'train':7,'calibration':2,'test':2}:
        raise ValueError('Unexpected source panel or fold inventory')

    def proof(path):
        return dict(file=str(path.relative_to(root)),sha256=binding(path)['sha256'])

    receipt = root/'admission-screen.json'
    write_json(receipt,dict(status='PASS',admitted=admitted,reference_release='GTDB R226.0',
                           ani_procedure='skani 0.4.0 medium, -m 500, -s 80, --min-af 10; search correction audit and direct alignment of near hits',
                           excluded_panels={key:proof(path) for key,path in screened.items()},
                           evidence=dict(isolate_reports=proof(root/'isolate-packages.json'),
                                         lineages=proof(root/'metadata/candidate-catalog.json'),
                                         overlap_and_masks=proof(masks)),
                           preparation_receipt=binding(historical), fold_axis=binding(index)))
    write_json(root/'admitted-panel.json',dict(kind='external-isolate-chromosome-panel-v1',
                           genomes=[admitted[a] for a in sorted(admitted)],screen=receipt.name,
                           screen_sha256=binding(receipt)['sha256']))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    cli.add_argument('minimap2',type=Path)
    args = cli.parse_args()
    admit(args.root,args.minimap2)

#!/usr/bin/env python3
"""Close E038 native transport, matched pilot and retained-input contracts."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import time
import urllib.request

sys.path.insert(0, str(Path(__file__).absolute().parent))
from e024_coverage import binding, write
from e038_metabuli_reference import EXP, time_left


def transport(output, deadline):
    """Exercise the declared HTTPS reader before allowing the two large transfers."""
    files = json.loads((EXP / 'reference-lock.json').read_text())['publisher_files']
    proof = {}
    for name, spec in files.items():
        records = []
        size = spec['bytes']
        if size >= 1024 ** 3:
            for start, end in [(0, 4 * 1024 ** 2 - 1), (size - 8, size - 1)]:
                headers = {'Range': f'bytes={start}-{end}', 'Accept-Encoding': 'identity'}
                request = urllib.request.Request(spec['url'], headers=headers)
                begin = time.monotonic()
                with urllib.request.urlopen(request, timeout=min(45, time_left(deadline))) as r:
                    expected = f'bytes {start}-{end}/{size}'
                    if r.status != 206 or r.headers.get('Content-Range') != expected:
                        raise ValueError('Bounded native source range differs: ' + name)
                    if len(r.read(end-start+2)) != end-start+1:
                        raise ValueError('Bounded native source response is truncated: ' + name)
                records.append(dict(range=expected, seconds=time.monotonic() - begin))
        request = urllib.request.Request(spec['url'], headers={'Accept-Encoding': 'identity'})
        with urllib.request.urlopen(request, timeout=min(45, time_left(deadline))) as r:
            if (r.status != 200 or int(r.headers.get('Content-Length', '-1')) != size
                    or r.headers.get('Content-Encoding', 'identity') != 'identity'):
                raise ValueError('Native full GET status/length differs: ' + name)
            if len(r.read(min(32768, size))) != min(32768, size):
                raise ValueError('Native initial full GET bytes differ: ' + name)
        proof[name] = dict(full_get_status=200, length=size, ranges=records)
        print('E038_PUBLISHER_TRANSPORT_PASS', name, size, flush=True)
    write(output, dict(status='PASS', members=proof, full_GB_payload_retained=False))


def compare_pilot(pilot, previous, database, output):
    """Compare matching old/new classifications by names and ranks, outside truth."""
    from dl_binner.taxonomy.metabuli import parse
    from dl_binner.taxonomy.metabuli_tree import read_dump
    from dl_binner.taxonomy.tree import RANKS
    from e038_metabuli import LENGTH_BOUNDS
    new = json.loads((pilot / 'sample.json').read_text())
    old = json.loads((previous / 'sample.json').read_text())
    reuse = json.loads((EXP / 'reuse-lock.json').read_text())
    if (binding(previous / 'sample.json') != reuse['native_prior_sample']
            or binding(previous / 'taxonomy.tsv') != dict(bytes=836334, sha256=
               '63883de6d66823fb67a03563dd868b8107575faadf0b274001b285b0925d86fa')
            or new['source_index'] != old['full_query_index']):
        raise ValueError('Closed E037 matched pilot bytes differ')
    rows = new['rows']
    old_axis = {r['query']: r for r in old['rows']}
    if len(old_axis) != len(rows) or any(old_axis.get(r['query']) != r for r in rows):
        raise ValueError('Metabuli and E037 pilot DNA populations differ')
    old_calls = {}
    with (previous / 'taxonomy.tsv').open() as stream:
        for line in stream:
            query, node, rank, name, *_ = line.rstrip('\n').split('\t')
            if query in old_calls or query not in old_axis:
                raise ValueError('Duplicate or foreign prior pilot row')
            old_calls[query] = (rank, name) if int(node) > 1 and rank in RANKS else None
    if set(old_calls) != set(old_axis):
        raise ValueError('Incomplete E037 pilot output axis')
    hierarchy = read_dump(database / 'taxonomyDB')
    tree = hierarchy[0]
    raw = pilot / 'warm/native/parent_classifications.tsv'
    values = parse(raw, rows, hierarchy)
    strata = {i: Counter() for i in LENGTH_BOUNDS[:-1]}
    ranks = {r: Counter() for r in RANKS}
    for row, path, confidence in zip(rows, values['paths'], values['confidence']):
        start = max(x for x in LENGTH_BOUNDS[:-1] if x <= row['length'])
        counts = strata[start]
        call = old_calls[row['query']]
        counts['rows'] += 1
        counts['bp'] += row['length']
        counts['Metabuli_ranked'] += bool(confidence > 0)
        counts['E037_ranked'] += bool(call)
        if call:
            rank, name = call
            node = path[RANKS.index(rank)]
            if node:
                metric = 'agree' if tree.nodes[node]['name'] == name else 'disagree'
                counts[metric] += 1
                ranks[rank][metric] += 1
            else:
                counts['Metabuli_lacks_E037_terminal_rank'] += 1
    write(output, dict(status='PASS', rows=len(rows), strata=strata, old_terminal_rank=ranks,
          E037_sample=binding(previous / 'sample.json'), E037_raw=binding(previous / 'taxonomy.tsv'),
          Metabuli_raw=binding(raw), same_query_ID_length_DNA_hash_population=True,
          cross_classifier_agreement_only=True, truth_accessed=False))


def original(plan, output):
    """Bind and check the same accepted input bytes before and after consumption."""
    from e037_native import original_inputs
    from e038_compare import UNIT, freeze
    from dl_binner.taxonomy.metabuli import query_axis
    p = json.loads(plan.read_text())
    e = p['units'][UNIT]
    reuse = json.loads((EXP / 'reuse-lock.json').read_text())
    old = json.loads((EXP.parent / 'E033-multiscale-bam/reuse-lock.json').read_text())
    ref = json.loads((EXP.parent / 'E035-confidence-taxonomy/retained-output-lock.json').read_text())[UNIT]
    checkpoint, embedding = Path(e['checkpoint']), Path(e['embeddings'])
    actual = dict(checkpoint=binding(checkpoint), metadata=binding(checkpoint.with_suffix('.json')))
    if any(old['E031_states'][UNIT][k] != b for k, b in actual.items()) or any(binding(q) != ref['embed/' + q.name]
            for q in [embedding, embedding.with_suffix('.json')]):
        raise ValueError('Original E031 learned state or vectors differ')
    query = Path(reuse['query_index'])
    if binding(query) != reuse['exact_retained_query_index']:
        raise ValueError('Original opaque query index differs')
    dna, _, _, _ = query_axis(query, e['features'])
    names = original_inputs(plan, output.with_name(output.stem + '-external.json'))
    write(output, dict(status='PASS', external=names, checkpoint=actual,
          embedding=binding(embedding), index=binding(query), query=binding(dna), source=freeze()))


def annotation_status(plan, output):
    """Use label-free evidence yield and verify the exact accepted null when needed."""
    from e037_control import fallback
    from e038_compare import UNIT
    from dl_binner.multiview.views import load
    from dl_binner.taxonomy.annotations import read
    p = json.loads(plan.read_text())
    e = p['units'][UNIT]
    d, _ = load(e['features'])
    a, _, _ = read(e['annotations'], e['features'])
    keep = d['eligible'] & (a['confidence'] > 0)
    value = dict(status='ANNOTATION_AVAILABLE', informative_rows=int(keep.sum()),
                 informative_bp=int(d['lengths'][keep].sum()), eligible_rows=int(d['eligible'].sum()),
                 full_rows=len(keep), annotations=binding(Path(e['annotations']) / 'completed.json'))
    if not keep.any():
        cache = Path(json.loads((EXP / 'reuse-lock.json').read_text())['baseline_cache'])
        receipt = json.loads((cache / 'stream-admission.json').read_text())
        prefix = 'work/' + UNIT + '/'
        members = {n: b for n, b in receipt['restored_members'].items() if n.startswith(prefix)}
        if not members or any(binding(cache / n) != b for n, b in members.items()):
            raise ValueError('Exact accepted E032 fallback receiver differs')
        root = Path(p['work']) / UNIT
        for name in ['student-embed', 'student-graph', 'select', 'audit']:
            target = root / name
            target.mkdir(parents=True, exist_ok=False)
            fallback(dict(p, baseline_cache=str(cache)), UNIT, name, target)
        value.update(status='PASS_EXACT_ACCEPTED_FALLBACK', new_fit=False,
                     baseline_rescored=False, fallback_members=len(members))
    write(output, value)


def main():
    """Expose native probes that never score, change cloud resources or train."""
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--action', choices=['transport', 'pilot', 'original', 'annotation'], required=True)
    p.add_argument('--output', type=Path, required=True)
    for name in ['pilot', 'previous', 'database', 'plan']:
        p.add_argument('--' + name, type=Path)
    p.add_argument('--deadline', type=float)
    a = p.parse_args()
    if a.action == 'transport':
        transport(a.output, a.deadline)
    elif a.action == 'pilot':
        compare_pilot(a.pilot, a.previous, a.database, a.output)
    elif a.action == 'original':
        original(a.plan, a.output)
    else:
        annotation_status(a.plan, a.output)


if __name__ == '__main__':
    main()

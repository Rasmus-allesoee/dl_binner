#!/usr/bin/env python3
"""Admit E031/E032 bytes and consume exactly one cached reassignment mode."""
import argparse
from collections import Counter
from contextlib import contextmanager
import json
from pathlib import Path
import sys
import urllib.request

ROOT = Path(__file__).absolute().parents[1]
EXP = ROOT / 'experiments/E039-genome-core-reassignment'
sys.path.insert(0, str(ROOT / 'scripts'))
from e024_control import seal, verify_seal, fresh
from e024_coverage import binding, write
from e032_control import product_scope, UNITS

GIB = 1024**3


def read(path):
    """Read one exact JSON control."""
    return json.loads(Path(path).read_text())


def verify_sources():
    """Refuse drift in the entire frozen read-only consumer and installed source."""
    lock = read(EXP / 'source-lock.json')
    for name, wanted in lock['files'].items():
        if binding(ROOT / name) != wanted:
            raise ValueError('E039 frozen file differs: ' + name)
    return binding(EXP / 'source-lock.json')


def archive_record(kind):
    """Bind both archived inputs to independent accepted generation/inventory locks."""
    if kind not in ('bootstrap', 'baseline'):
        raise ValueError('Unknown admitted archive kind')
    old = read(ROOT / 'experiments/E036-optional-pooled-links/reuse-lock.json')
    return old['archives'][kind]


def needed(kind, name):
    """Select closed consumer-only files from each immutable archive."""
    if kind == 'bootstrap':
        from e032_restore import needed as original
        return original(name)
    return any(name == f'work/{u}/select/result/{file}' for u in UNITS
               for file in ('pre-partition.json', 'post-partition.json', 'completed.json'))


@contextmanager
def reader_scope(kind):
    """Use the exact existing stream verifier with only the E039 projection changed."""
    import e032_restore as reader
    # Save the original function before modifying the scoped module attribute.
    predicate, limit = reader.needed, reader.LOGICAL
    reader.needed = predicate if kind == 'bootstrap' else lambda n: needed(kind, n)
    reader.LOGICAL = 8 * GIB
    try:
        yield reader
    finally:
        reader.needed, reader.LOGICAL = predicate, limit


def verify_restore(kind, output):
    """Require the accepted generation and each actual restored companion byte."""
    proof = read(output / 'work/restore-admission.json')
    expected = archive_record(kind)
    if (proof['status'] != 'PASS' or proof['archive'] != expected['binding']
            or proof['generation'] != expected['generation'] or not proof['every_member_verified']
            or proof['omitted_work_members'] != 0
            or binding(output / 'inventory.json') != expected['inventory']):
        raise ValueError('Verified retained generation and inventory required')
    inv = read(output / 'inventory.json')['all_work_members']
    wanted = {f'work/{n}': v for n, v in inv.items() if needed(kind, f'work/{n}')}
    if not wanted or any(proof['restored_members'].get(n) != b or binding(output / n) != b for n, b in wanted.items()):
        raise ValueError('Missing or changed consumed cache member')
    return binding(output / 'work/restore-admission.json')


def restore(kind, output):
    """Stream the accepted private generation once or verify an existing closed restore."""
    verify_sources()
    output = Path(output)
    if output.exists():
        return verify_restore(kind, output)
    from e034_pilot import object_metadata, token
    expected = archive_record(kind)
    metadata, url = object_metadata(expected['uri'], expected['generation'])
    request = urllib.request.Request(url + '?alt=media&generation=' + expected['generation'],
                                      headers={'Authorization': 'Bearer ' + token()})
    with urllib.request.urlopen(request, timeout=180) as stream, reader_scope(kind) as reader:
        reader.stream_restore(stream, dict(size=metadata['size'], generation=metadata['generation'],
                                            md5_hash=metadata.get('md5Hash')),
                              expected['binding'], output, expected['inventory'])
    return verify_restore(kind, output)


def load_inputs(features, embeddings, graph, evidence, original, baseline, engineering=False):
    """Reuse strict native geometry and bind both E032 parent alternatives."""
    product_scope()
    import numpy as np
    from dl_binner.selection.grouping import restore as open_geometry
    from dl_binner.information.export import validate_partition
    from dl_binner.selection.reassignment import POLICY
    from dl_binner.io import digest

    data, _, valid, meta, axis, _, _, calls, neighbors = open_geometry(features, embeddings, graph, evidence, original)
    base = read(baseline / 'completed.json')
    if base['status'] != 'SUCCESS' or base['unchanged_learning'] is not True or base['truth_accessed'] is not False:
        raise ValueError('Original E032 completion is required')
    for file, source in [('features', features), ('embeddings', embeddings), ('graph', graph), ('evidence', evidence)]:
        if binding(source) not in base['inputs'].values():
            raise ValueError('Old selected partition belongs to different input: ' + file)
    parts = {}
    for name in ('pre', 'post'):
        path = baseline / (name + '-partition.json')
        if binding(path) != base['files'][path.name]:
            raise ValueError('Old whole alternative differs: ' + name)
        value = validate_partition(data, path, features)
        if (not np.array_equal(value['valid'], valid) or value['embedding_sha256'] != digest(embeddings)
                or value['graph_sha256'] != digest(graph)):
            raise ValueError('Old partition/feature/vector/graph axis differs')
        parts[name] = value
    axis_proof = dict(rows=len(valid), bp=int(data['lengths'].sum()), eligible=int(valid.sum()), samples=meta['samples'])
    prior = read(ROOT / 'experiments/E032-biological-candidate-selection/reuse-lock.json')['axes']
    if (engineering and len(valid) > 128) or (not engineering and axis_proof != prior[original.name]):
        raise ValueError('Full contig/ordered depth axes differ')
    if not engineering and POLICY != read(EXP / 'policy.json'):
        raise ValueError('Installed policy differs from the frozen policy')
    return data, valid, axis['selected'], parts['post'], calls, neighbors, axis_proof


def stage(features, embeddings, graph, evidence, original, baseline, fasta, out, audit=False, engineering=False):
    """Bind inputs, perform the exact new treatment and verify reload of the full export."""
    product_scope()
    import numpy as np
    from dl_binner.information.export import export, validate_partition
    from dl_binner.selection.reassignment import reassign, POLICY

    args = (features, embeddings, graph, evidence, original, baseline)
    paths = [features, embeddings, graph, evidence, fasta, baseline/'pre-partition.json', baseline/'post-partition.json']
    inputs = {str(p): binding(p) for p in paths}
    data, valid, selected, post, calls, neighbors, axis = load_inputs(*args, engineering=engineering)
    if out.exists():
        checked = verify_seal(out)
        if checked['inputs'] != inputs or checked['policy'] != POLICY or checked['axes'] != axis:
            raise ValueError('Sealed result bindings differ')
        if not audit:
            return checked
    part, trace, cores, calibration = reassign(data, valid, selected, post, calls, neighbors)
    part.update(parent_features_sha256=inputs[str(features)]['sha256'],
                embedding_sha256=inputs[str(embeddings)]['sha256'], graph_sha256=inputs[str(graph)]['sha256'],
                parent_partition=inputs[str(baseline/'post-partition.json')], algorithm='genome_core_fragment_reassignment')
    if audit:
        if not out.exists():
            raise ValueError('Native reassignment must complete before audit')
        if part != validate_partition(data, out/'post-partition.json', features):
            raise ValueError('Decision reload differs')
        if trace != read(out/'moves.json') or calibration != read(out/'calibration.json'):
            raise ValueError('Evidence ledger reload differs')
        if not np.array_equal(np.load(out/'core-rows.npy', allow_pickle=False), cores):
            raise ValueError('Fixed core rows differ')
        manifest = read(out/'export/post/manifest.json')
        if (manifest['contigs'], manifest['bp']) != (axis['rows'], axis['bp']):
            raise ValueError('Incomplete DNA export')
        return dict(status='PASS', axes=axis, complete_DNA=True, independent_decisions_reproduced=True,
                    no_fit_retrieval_or_marker_regeneration=True, truth_accessed=False)
    target = fresh(out.parent, out.name)
    write(target/'post-partition.json', part)
    write(target/'moves.json', trace)
    write(target/'calibration.json', calibration)
    with (target/'core-rows.npy').open('xb') as stream:
        np.save(stream, cores, allow_pickle=False)
    account = export(features, target/'post-partition.json', fasta, target/'export/post', include_dna=False)
    if any(binding(p) != b for p, b in inputs.items()):
        raise ValueError('Retained scientific input changed')
    return seal(target, dict(inputs=inputs, axes=axis, policy=POLICY, parts=account,
                             anchors=len(cores), reasons=dict(Counter(r['decision'] for r in trace)),
                             truth_accessed=False))


def run(plan, unit, action):
    """Choose exactly one mode/phase using the pre-admitted native input paths."""
    verify_sources()
    p = read(plan)
    if set(p) != {'root', 'cache', 'source_lock', 'restore_admission'} or p['source_lock'] != binding(EXP/'source-lock.json'):
        raise ValueError('Frozen E039 plan required')
    root = Path(p['root'])
    from e039_phase import validate
    cfg = read(root/'config.json')
    validate(cfg)
    cache = Path(cfg.get('recovery', {}).get('root', root))
    r = read(root/'release.json')
    if (r['config'] != binding(root/'config.json') or cfg['root'] != str(root) or p['cache'] != str(cache)
            or p['restore_admission'] != {k: binding(cache / k / 'work/restore-admission.json')
                                         for k in ('bootstrap', 'baseline')}):
        raise ValueError('Held parent has not admitted this plan')
    locations = read(ROOT/'experiments/E032-biological-candidate-selection/runtime-plan.json')['units']
    old = cache/'bootstrap/work'/unit
    base = cache/'baseline/work'/unit/'select/result'
    loc = locations[unit]
    out = root/'work'/unit/'selection'
    args = (Path(loc['features']), old/'embed/embeddings.npz', old/'graph/result/graph.npz',
            Path(loc['marker_evidence']), old, base, Path(loc['fasta']), out)
    if action == 'select':
        return stage(*args)
    result = stage(*args, audit=True)
    write(root/'work'/unit/'audit.json', result)
    return result


def probe(source, output):
    """Exercise this exact isolated worker against a previously serialized tiny fixture."""
    inputs = source/'input'
    args = (inputs/'data/features.npz', inputs/'embeddings.npz', inputs/'graph.npz',
            inputs/'markers.json', source/'work/tiny', source/'new', inputs/'source.fna', output)
    stage(*args, engineering=True)
    return stage(*args, engineering=True, audit=True)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--action', choices=['bootstrap', 'baseline', 'select', 'audit', 'probe'], required=True)
    cli.add_argument('--path', type=Path, required=True)
    cli.add_argument('--output', type=Path)
    cli.add_argument('--unit', choices=UNITS)
    arg = cli.parse_args()
    if arg.action in ('bootstrap', 'baseline'):
        value = restore(arg.action, arg.path)
    elif arg.action == 'probe':
        value = probe(arg.path, arg.output)
    else:
        value = run(arg.path, arg.unit, arg.action)
    print(json.dumps(value), flush=True)

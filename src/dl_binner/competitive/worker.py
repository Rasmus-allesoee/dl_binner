"""Local E043 fit and comparison entry points. Input paths are supplied as an explicit manifest."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

import numpy as np


from ..information.export import export, validate_partition
from ..information.grouping import load_inputs
from ..io import digest, write_json
from ..unified.grouping import validate_evidence
from .pipeline import compare
from .scoring import Scorer


def binding(path):
    """Bind an input to its length and complete bytes."""
    return dict(bytes=Path(path).stat().st_size, sha256=digest(path))


def verify(out):
    """Verify the complete file inventory and reconstruct each exported bin from selected alternatives."""
    out = Path(out)
    record = json.loads((out/'completed.json').read_text())
    inventory = {str(p.relative_to(out)):binding(p) for p in out.rglob('*') if p.is_file() and p != out/'completed.json'}
    if inventory != record['files']:
        raise ValueError('Incomplete or changed E043 result')
    if set(record['arms']) != {'learned-full','analytic-fixed','learned-inherited'}:
        raise ValueError('Comparison arms differ')
    for arm, report in record['arms'].items():
        with np.load(out/report['bank'], allow_pickle=False) as bank, np.load(out/(arm+'.npz'), allow_pickle=False) as scores:
            part = json.loads((out/arm/'partition.json').read_text())
            axis = bank['selected']
            offsets, members = bank['offsets'], bank['members']
            chosen, utility = scores['chosen'], scores['utility']
            if (len(set(chosen)) != len(chosen) or np.any(chosen < 0) or np.any(chosen >= len(offsets)-1)
                    or np.any(utility[chosen] <= 0) or not np.array_equal(np.sort(axis), np.flatnonzero(part['valid']))
                    or offsets[0] != 0 or offsets[-1] != len(members) or np.any(np.diff(offsets) <= 0)
                    or np.any(members < 0) or np.any(members >= len(axis))):
                raise ValueError('Invalid candidate ownership or canonical axis')
            labels = np.full(len(part['ids']), -1, dtype=int)
            ordered = sorted(chosen, key=lambda i: members[offsets[i]])
            for label, i in enumerate(ordered):
                rows = axis[members[offsets[i]:offsets[i+1]]]
                if len(np.unique(rows)) != len(rows) or np.any(labels[rows] != -1):
                    raise ValueError('Repeated row in whole-bin solution')
                labels[rows] = label
            if not np.array_equal(labels, part['assignment']):
                raise ValueError('Export differs from selected whole bins')
    return record


def run(paths, out, *, mode, contracts):
    """Check actual source axes and content locks, then publish a complete fresh comparison atomically."""
    required = {'features', 'embeddings', 'markers', 'fasta', 'E023', 'E032', 'model'}
    if set(paths) != required:
        raise ValueError('Expected only named inference inputs')
    paths = {k: Path(p) for k, p in paths.items()}
    for name in ('features', 'embeddings'):
        paths[name+'_metadata'] = paths[name].with_suffix('.json')
    bindings = {k: binding(p) for k, p in paths.items()}
    if mode != 'fixture':
        expected = contracts['modes'][mode]['files']
        if expected != {k: v for k, v in bindings.items() if k != 'model'}:
            raise ValueError('Mode differs from the admitted E031/E032 input bytes')
        provenance = json.loads(paths['model'].read_text())['provenance']
        if provenance.get('kind') != 'screened-external' or len(provenance.get('panel_sha256', '')) != 64:
            raise ValueError('An independently screened external scorer is required')
    data, vectors, valid, meta = load_inputs(paths['features'], paths['embeddings'])
    axis = dict(rows=len(valid), eligible=int(valid.sum()), bp=int(data['lengths'].sum()), samples=meta['samples'])
    if mode == 'fixture':
        if len(valid) > 256:
            raise ValueError('Fixture input exceeds local engineering size')
    elif contracts['modes'][mode]['axis'] != axis:
        raise ValueError('Mode input axes differ')
    learned = Scorer.load(paths['model'])
    evidence = json.loads(paths['markers'].read_text())
    validate_evidence(evidence, data['ids'].tolist())
    parents = {name: validate_partition(data, paths[name], paths['features']) for name in ('E023', 'E032')}
    if (any(p['embedding_sha256'] != bindings['embeddings']['sha256'] for p in parents.values())
            or len({p['graph_sha256'] for p in parents.values()}) != 1
            or meta['fasta_sha256'] != bindings['fasta']['sha256']):
        raise ValueError('Parent or assembly provenance differs')
    out = Path(out)
    if out.exists():
        raise FileExistsError(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as tmp:
        dest = Path(tmp)/'complete'
        dest.mkdir()
        timings = {}
        results = compare(data, valid, vectors, parents, evidence['calls'], learned, dest, timings)
        records = {}
        for arm, (part, report) in results.items():
            start = perf_counter()
            arm_dir = dest/arm
            arm_dir.mkdir()
            part.update(parent_features_sha256=bindings['features']['sha256'],
                        embedding_sha256=bindings['embeddings']['sha256'],
                        graph_sha256=parents['E032']['graph_sha256'], algorithm='E043/'+arm)
            part_path = arm_dir/'partition.json'
            write_json(part_path, part)
            manifest = export(paths['features'], part_path, paths['fasta'], arm_dir/'export', include_dna=False)
            if manifest['contigs'] != axis['rows'] or manifest['bp'] != axis['bp']:
                raise ValueError('Incomplete export')
            timings[arm+'/partition_export'] = perf_counter()-start
            records[arm] = dict(**report, populations=manifest['populations'])
        if any(binding(p) != bindings[k] for k, p in paths.items()):
            raise ValueError('Inputs changed during comparison')
        files = {str(p.relative_to(dest)): binding(p) for p in sorted(dest.rglob('*')) if p.is_file()}
        result = dict(mode=mode, axes=axis, inputs=bindings, arms=records, files=files, stage_seconds=timings)
        write_json(dest/'completed.json', result)
        verify(dest)
        dest.rename(out)
    return result


def main():
    """Pin one numerical thread for the prototype and run the requested operation."""
    from threadpoolctl import threadpool_limits
    with threadpool_limits(limits=1):
        command()


def command():
    """Read either screened external training data or truth-blind inference inputs."""
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    fit_cmd = commands.add_parser('fit')
    fit_cmd.add_argument('panel', type=Path)
    fit_cmd.add_argument('model', type=Path)
    fit_cmd.add_argument('--fixture', action='store_true', help='Read a synthetic panel and mark the weights fixture-only')
    compare_cmd = commands.add_parser('compare')
    compare_cmd.add_argument('paths', type=Path)
    compare_cmd.add_argument('out', type=Path)
    compare_cmd.add_argument('--mode', choices=['fixture', 'E009-noGLM', 'E009-GLM', 'oral-noGLM'], required=True)
    verify_cmd = commands.add_parser('verify')
    verify_cmd.add_argument('out', type=Path)
    args = parser.parse_args()
    if args.command == 'verify':
        verify(args.out)
        return
    if args.command == 'fit':
        import torch
        from .training import episodes, fit, reference_loci, assessment
        torch.set_num_threads(1)
        folds = episodes(reference_loci(args.panel, args.fixture))
        scorer = fit(folds)
        controls = {'learned': scorer, 'analytic': Scorer(), 'linear': fit(folds, linear=True)}
        assessments = {name:{split:assessment(model, folds[split]) for split in ('calibration','test')}
                       for name, model in controls.items()}
        scorer.save(args.model, dict(kind='fixture' if args.fixture else 'screened-external',
                                     panel_sha256=digest(args.panel), assessments=assessments))
    else:
        root = Path(__file__).resolve().parents[3]
        contract = root/'experiments/E043-competitive-genome-assignment/input-lock.json'
        run(json.loads(args.paths.read_text()), args.out, mode=args.mode, contracts=json.loads(contract.read_text()))


if __name__ == '__main__':
    main()

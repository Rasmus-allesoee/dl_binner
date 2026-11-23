"""Generate a bounded synthetic reference panel and measure E043 through its normal local worker."""

import argparse
import importlib.metadata
import json
from pathlib import Path
import platform
import resource
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'src'))
from dl_binner.io import digest, write_json


def panel(root):
    """Build artificial chromosome records and fixture-only screening stubs; no external sequences."""
    import numpy as np
    rng = np.random.default_rng(407)
    entries = []
    for f, fold in enumerate(('train', 'calibration', 'test')):
        for g, gc in enumerate((.19, .23, .53, .78)):
            number = f*4+g
            rep = f'synthetic-chromosome-{number}'
            fasta = root/(rep+'.fa')
            seq = np.frombuffer(b'ACGT', 'S1')[rng.choice(4, 72000, p=[(1-gc)/2,gc/2,gc/2,(1-gc)/2])]
            fasta.write_bytes(('>'+rep+'\n').encode()+seq.tobytes()+b'\n')
            entries.append(dict(accession=f'GCF_{number:09d}.1', biosample=f'SAMN{number}',
                                species=f's{f}-{max(g,1)}', family=f'f{f}', fold=fold,
                                chromosomes={rep:[[0,72000]]}, fasta=fasta.name, sha256=digest(fasta)))
    proof = root/'fixture-evidence.txt'
    proof.write_text('All accessions, replicons and measurements in this panel are synthetic.\n')
    ref = dict(file=proof.name, sha256=digest(proof))
    screen = root/'screen.json'
    write_json(screen, dict(status='PASS', admitted={e['accession']:e for e in entries}, reference_release='fixture',
                            ani_procedure='synthetic grouping', excluded_panels=dict.fromkeys(('E009','Oral','reserved'), ref),
                            evidence=dict.fromkeys(('isolate_reports','lineages','overlap_and_masks'), ref)))
    write_json(root/'panel.json', dict(kind='synthetic-panel-v1', screen=screen.name,
                                       screen_sha256=digest(screen), genomes=entries))


def scale(root, n):
    """Exercise actual generation, search and selection on a source-blind synthetic numerical axis."""
    import numpy as np
    from dl_binner.candidate.grouping import canonical_partition
    from dl_binner.competitive.pipeline import compare
    from dl_binner.competitive.scoring import Scorer

    rng = np.random.default_rng(37)
    ids = np.array([f'x{i:08d}' for i in range(n)])
    centers = max(4, n//24)
    latent_class = rng.integers(centers, size=n)
    tnf = rng.dirichlet(np.ones(136)*.4, centers)[latent_class] + rng.random((n,136))*.0005
    tnf /= tnf.sum(1)[:,None]
    latent = rng.normal(size=(centers,64))[latent_class] + rng.normal(scale=.25,size=(n,64))
    latent /= np.linalg.norm(latent,axis=1)[:,None]
    depth = rng.gamma(2,4,(centers,10))[latent_class] + rng.random((n,10))
    lengths = rng.integers(500,15000,n)
    valid = np.ones(n,bool)
    parents = {}
    for name in ('E023','E032'):
        labels = latent_class.copy()
        change = rng.random(n) < .13
        labels[change] = rng.integers(-1, centers, change.sum())
        groups = [np.flatnonzero(labels==i) for i in range(centers)]
        parents[name] = canonical_partition(ids.tolist(), valid, groups, lengths, dict(min_bin_bp=1,min_bin_contigs=1))
    out = root/f'scale-{n}'
    out.mkdir()
    timings = {}
    results = compare(dict(ids=ids, tnf=tnf, lengths=lengths, depth=depth), valid, latent, parents, {},
                      Scorer.load(root/'model.json'), out, timings)
    write_json(out/'times.json', timings)
    write_json(out/'summary.json', {name:r for name, (_,r) in results.items()})


def dispatch(stage, root):
    """Run one timed child, writing its own high-water memory, wall time and identity."""
    import torch
    torch.set_num_threads(1)
    start = time.perf_counter()
    if stage.startswith('scale-'):
        scale(root, int(stage.split('-')[1]))
    else:
        from dl_binner.competitive.worker import main
        if stage == 'fit':
            sys.argv = ['e043', 'fit', str(root/'panel.json'), str(root/'model.json'), '--fixture']
        else:
            sys.argv = ['e043', 'compare', str(root/'paths.json'), str(root/'comparison'), '--mode', 'fixture']
        main()
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    overhead = 1 if sys.platform == 'darwin' else 1024
    write_json(root/(stage+'-resources.json'), dict(stage=stage, wall_seconds=time.perf_counter()-start,
               process_peak_rss_bytes=rss*overhead, python=sys.version.split()[0], platform=platform.platform(),
               versions={k:importlib.metadata.version(k) for k in ('numpy','scipy','torch','igraph','leidenalg','numba')}))


def main():
    """Run on a fresh local directory. The cache path must be an E032-style small native fixture."""
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root', type=Path)
    cli.add_argument('--cache', type=Path)
    cli.add_argument('--stage')
    cli.add_argument('--sizes', type=int, nargs='*', default=[256, 2080])
    args = cli.parse_args()
    root = args.root.resolve()
    if args.stage:
        dispatch(args.stage, root)
        return
    if args.cache is None:
        cli.error('supply the retained native fixture via --cache')
    root.mkdir(parents=True, exist_ok=False)
    panel(root)
    cache = args.cache.resolve()
    write_json(root/'paths.json', dict(features=str(cache/'input/data/features.npz'),
               embeddings=str(cache/'input/embeddings.npz'), markers=str(cache/'input/markers.json'),
               fasta=str(cache/'input/source.fna'), E023=str(cache/'work/tiny/e023/science/result/selected-partition.json'),
               E032=str(cache/'new/post-partition.json'), model=str(root/'model.json')))
    stages = ['fit','compare']+[f'scale-{n}' for n in args.sizes]
    for stage in stages:
        with (root/(stage+'.log')).open('x') as out:
            subprocess.run([sys.executable,'-IB',__file__,str(root),'--stage',stage], check=True,
                           stdout=out, stderr=subprocess.STDOUT)
    metrics = [json.loads((root/(s+'-resources.json')).read_text()) for s in stages]
    write_json(root/'measured.json', dict(stages=metrics, disk_bytes={
        name:sum(p.stat().st_size for p in (root/name).rglob('*') if p.is_file())
        for name in ['comparison',*stages[2:]]}, model_bytes=(root/'model.json').stat().st_size))


if __name__ == '__main__':
    main()

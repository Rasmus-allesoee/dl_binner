"""Freeze the independent E040 CPU blocks, immutable inputs and retention window."""
from datetime import datetime
import json
from pathlib import Path

ROOT = Path(__file__).absolute().parents[1]
EXP = ROOT / 'experiments/E040-taxonomy-and-native-references'
OLD = EXP.parent / 'E038-indexed-taxonomy'
BASE = Path('/srv/dl_binner')
MOUNT = BASE / 'experiments/e037/taxonomy-20261114T152801Z-915a738/task'
BUCKET = 'gs://dl-binner-archive-167650584170/e040/'
GIB = 1024 ** 3
RESERVE = 25 * GIB
USER = 'rasmus_allesoee_gmail_com'
ACTIVE = datetime.fromisoformat('2026-11-26T00:00:00+01:00').timestamp()
TAIL = datetime.fromisoformat('2026-12-03T00:00:00+01:00').timestamp()
SCOPE = {
    'semibin-e009': dict(seconds=4 * 3600, ceiling=3, export=GIB,
                        growth=20 * GIB, rss=26_000_000_000, delivery=1200),
    'oral-taxonomy': dict(seconds=15 * 3600, ceiling=7, export=4 * GIB,
                          growth=28 * GIB, rss=52_000_000_000, delivery=1800),
    'semibin-oral': dict(seconds=10 * 3600, ceiling=5, export=2 * GIB,
                        growth=96 * GIB, rss=48_000_000_000, delivery=1800),
}
SETUP_SECONDS = 900
STOP_MARGIN = 900


def read(path):
    """Read a closed JSON control."""
    return json.loads(Path(path).read_text())


def bams(unit):
    """Select the exact retained full-assembly snapshots in original sample order."""
    from e024_coverage import binding
    manifest = ROOT / 'experiments/E033-multiscale-bam/BAM-manifest.json'
    lock = read(EXP.parent / 'E039-genome-core-reassignment/semibin-plan.json')
    if binding(manifest) != lock['bam_manifest']:
        raise ValueError('The frozen BAM manifest changed')
    community = {'semibin-e009': 'E009', 'semibin-oral': 'oral'}[unit]
    axes = read(EXP.parent / 'E035-confidence-taxonomy/reuse-lock.json')['axes']
    axis = axes['E009-GLM' if community == 'E009' else 'oral-noGLM']
    records = [x for x in read(manifest)['records'] if x['community'] == community]
    if [r['sample'] for r in records] != axis['samples'] or len(records) != 10:
        raise ValueError('Frozen ten-sample BAM order differs')
    return records, axis


def oral_inputs(cache, annotation):
    """Use the original Oral E031 learner and ten measured depths without GLM."""
    old = read(EXP.parent / 'E037-native-taxonomy/runtime-plan.json')
    u = dict(old['units']['oral-noGLM'])
    root = Path(cache) / 'work/oral-noGLM'
    return dict(u, checkpoint=str(root / 'train/result/checkpoint.pt'),
                embeddings=str(root / 'embed/embeddings.npz'), annotations=str(annotation))


def scope(config):
    """Admit only the existing covered machine, bounded consecutive blocks and dates."""
    from math import isclose
    from time import time
    r = Path(config['root'])
    units, finance = config['units'], config['financial']
    expected = [name for name in SCOPE if name in units]
    seconds = sum(SCOPE[name]['seconds'] for name in expected)
    start = config['vm_start_epoch']
    if (not expected or units != expected or r.parent != MOUNT / 'e040'
            or not r.name.startswith('references-') or config['repo'] != str(BASE / 'repo')
            or config['archive_prefix'] != BUCKET + r.name + '/'
            or config['service_name'] != 'e040-' + r.name or config['user'] != USER
            or config['review_deadline_epoch'] != start + seconds
            or config['provider_deadline_epoch'] != start + seconds + STOP_MARGIN
            or config['provider_deadline_epoch'] >= ACTIVE
            or config['setup_deadline_epoch'] != start + SETUP_SECONDS
            or finance['status'] != 'PASS_CREDIT_ONLY' or finance['real_money_authorized']
            or not 0 <= start - finance['billing_epoch'] < 7200
            or finance['expiry_epoch'] <= TAIL or finance['units'] != units
            or finance['credit_USD'] <= finance['total_reserved_USD']
            or config['provider_deadline_epoch'] <= time()):
        raise ValueError('The held schedule, original provider resources or credit gate differs')
    for name in units:
        if (finance['new_cost'][name]['upper_USD'] > SCOPE[name]['ceiling']
                or not isclose(finance['new_cost'][name]['hours'],
                              (SCOPE[name]['seconds'] + (STOP_MARGIN if name == units[-1] else 0)) / 3600)):
            raise ValueError('The separately priced block limit differs: ' + name)
    return r

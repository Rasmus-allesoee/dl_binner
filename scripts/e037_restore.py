#!/usr/bin/env python3
"""Restore only admitted E031 states/vectors and E032 exact-null companions.

Every original compressed byte, regular member and alias is verified. A complete
restore is reused by byte proof; a partial or corrupt restore has no recopy path.
Receiver receipts remain outside the scientific member namespace.
"""
import argparse
import json
from pathlib import Path
import sys
import urllib.request

ROOT = Path(__file__).absolute().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from e024_coverage import binding
from e034_pilot import object_metadata, token
import e032_restore as reader


def needed(name, kind):
    """Select exact states or downstream null data, never historical log names."""
    units = ['E009-noGLM', 'E009-GLM', 'oral-noGLM']
    if kind == 'bootstrap':
        return any(name.startswith('work/' + u + '/' + p) for u in units
                   for p in ['train/result/', 'embed/', 'graph/result/'])
    if kind == 'baseline': return any(name.startswith('work/' + u + '/') for u in units)
    raise ValueError('Unknown retained taxonomy prerequisite')


def restore(kind, output):
    """Verify the exact accepted stream and close all retained consumer bytes."""
    output = Path(output); proof = output / 'stream-admission.json'
    if proof.exists():
        value = json.loads(proof.read_text())
        for n, b in value['restored_members'].items():
            if binding(output / n) != b: raise ValueError('Retained consumer drift; no recopy fallback')
        return value
    if output.exists(): raise ValueError('Partial restore retained; diagnose before a fresh attempt')
    lock = json.loads((ROOT / 'experiments/E036-optional-pooled-links/reuse-lock.json').read_text())['archives'][kind]
    meta, url = object_metadata(lock['uri'], lock['generation'])
    if int(meta['size']) != lock['binding']['bytes']: raise ValueError('Accepted generation/size differs')
    request = urllib.request.Request(url + '?alt=media&generation=' + lock['generation'],
                                    headers={'Authorization': 'Bearer ' + token()})
    old = reader.needed, reader.LOGICAL
    reader.needed, reader.LOGICAL = lambda n: needed(n, kind), 8 * 1024 ** 3
    try:
        with urllib.request.urlopen(request, timeout=180) as stream:
            value = reader.stream_restore(stream, dict(size=meta['size'], generation=lock['generation'],
                      md5_hash=meta.get('md5Hash')), lock['binding'], output, lock['inventory'], 25 * 1024 ** 3)
    finally: reader.needed, reader.LOGICAL = old
    (output / 'work/restore-admission.json').rename(proof)
    print('E037_RESTORED', kind, len(value['restored_members']), value['restored_bytes'], flush=True)
    return value


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--kind', choices=['bootstrap', 'baseline'], required=True)
    p.add_argument('--output', type=Path, required=True); a = p.parse_args(); restore(a.kind, a.output)

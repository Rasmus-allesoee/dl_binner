#!/usr/bin/env python3
"""Verify the E041 actual cached reader, sparse path, export and return on tiny DNA."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).absolute().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from cached_completion_scope import E041, SCOPES
from e024_coverage import binding, write
from e032_tiny import run as make_fixture
from e033_collect import pack, verify
from e041_cached import installed, stage


def check(root, native_runtime=False, scope=E041):
    """Use real prior serializers and verify both decisions and complete packed returns."""
    installed(native_runtime, scope)
    root.mkdir(parents=True, exist_ok=False)
    f = root/'fixture'
    make_fixture(f)
    d = f/'input'
    fasta = d/'source.fna'
    args = (d/'data/features.npz', d/'embeddings.npz', d/'graph.npz', d/'markers.json',
            f/'work/tiny', f/'new', fasta, root/'work/tiny/selection')
    value = stage(*args, engineering=True, scope=scope)
    audit = stage(*args, engineering=True, scope=scope, audit=True)
    if stage(*args, engineering=True, scope=scope) != value:
        raise ValueError('Sealed tiny restart changed an output')
    write(root/'work/tiny/audit.json', audit)
    (root/'work/tiny/alias.json').hardlink_to(root/'work/tiny/audit.json')
    evidence = root/'evidence'
    evidence.mkdir()
    write(evidence/'tiny.json', dict(status='PASS', fixture=True))
    returned = pack(root/'work', evidence, root/'return')
    if verify(root/'return/e033-evidence.tar.gz', returned['archive']) != returned or not returned['aliases']:
        raise ValueError('Real packed candidate and alias contract differs')
    corrupt = root/'work/tiny/selection/choices.json'
    with corrupt.open('a') as stream:
        stream.write(' ')
    try:
        stage(*args, engineering=True, scope=scope)
    except ValueError as exc:
        if 'Changed/missing completed stage member' not in str(exc):
            raise
    else:
        raise ValueError('Corrupt seal was accepted')
    result = dict(status='PASS', actual_cached_readers=True, axes=audit['axis'],
                  complete_DNA=audit['complete_DNA'], exact_alternatives_and_decisions=True,
                  sealed_noop=True, changed_seal_rejected=True, return_verified=returned['archive'],
                  prior_native_installed_package_checked=native_runtime,
                  accepted_input_or_E031_learning_replayed=False, fixture_only=True)
    write(root/'result.json', result)
    print(json.dumps(result), flush=True)
    return result


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('output', type=Path)
    cli.add_argument('--native-runtime', action='store_true')
    cli.add_argument('--experiment', choices=SCOPES, default=E041.key)
    args = cli.parse_args()
    check(args.output.absolute(), args.native_runtime, SCOPES[args.experiment])

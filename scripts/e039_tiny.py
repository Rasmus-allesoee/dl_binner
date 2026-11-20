#!/usr/bin/env python3
"""Use real serialized tiny forest/graph/marker/export and pack/restore readers."""
import argparse
import json
from pathlib import Path
import sys

import dl_binner as _owned_product

ROOT = Path(__file__).absolute().parents[1]
sys.path[:0] = [str(ROOT/'scripts'), str(ROOT/'tests/product')]
from e024_coverage import binding, write
from e039_cached import stage
from e033_collect import pack, verify
from e032_tiny import run as tiny_inputs


def test(root):
    """Run the retained reader path, audit, no-op reuse and exact byte archive reader."""
    root.mkdir()
    source = root/'fixture'
    tiny_inputs(source)
    d = source/'input'
    inputs = [d/'data/features.npz', d/'embeddings.npz', d/'graph.npz', d/'markers.json']
    f = d/'source.fna'
    if not f.exists():
        f, = d.glob('*.fa*')
    args = (*inputs, source/'work/tiny', source/'new', f, root/'work/tiny/selection')
    result = stage(*args, engineering=True)
    proof = stage(*args, audit=True, engineering=True)
    if stage(*args, engineering=True) != result:
        raise ValueError('Tiny sealed reuse differs')
    work = root/'work'
    write(work/'tiny/audit.json', proof)
    (work/'tiny/alias.json').hardlink_to(work/'tiny/audit.json')
    (root/'controls').mkdir()
    write(root/'controls/tiny.json', dict(status='PASS_TINY_REAL_READERS'))
    delivery = pack(work, root/'controls', root/'return')
    if verify(root/'return/e033-evidence.tar.gz', delivery['archive']) != delivery:
        raise ValueError('Tiny exact return differs')
    import e032_restore
    old_predicate = e032_restore.needed
    try:
        e032_restore.needed = lambda n: n.startswith('work/tiny/')
        archive = root/'return/e033-evidence.tar.gz'
        with archive.open('rb') as stream:
            restored = e032_restore.stream_restore(stream, dict(size=archive.stat().st_size, generation='1'),
                                                    binding(archive), root/'restored',
                                                    binding(root/'return/inventory.json'), reserve=0)
    finally:
        e032_restore.needed = old_predicate
    original_post = binding(work/'tiny/selection/post-partition.json')
    if binding(root/'restored/work/tiny/selection/post-partition.json') != original_post:
        raise ValueError('Tiny restore changed scientific bytes')
    if not (root/'restored/work/tiny/alias.json').samefile(root/'restored/work/tiny/audit.json'):
        raise ValueError('Tiny exact-byte alias did not restore')
    result = dict(status='PASS', actual_reader_and_export=True, reloaded=True, sealed_noop=True,
                  exact_alias_and_stream=restored, tiny_axes=result['axes'], no_native_classifier_or_fit=True)
    write(root/'completed.json', result)
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root', type=Path)
    test(cli.parse_args().root)

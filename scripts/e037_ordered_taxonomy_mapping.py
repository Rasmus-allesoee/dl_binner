#!/usr/bin/env python3
"""Prepare an exact bounded-memory replacement for E037's failed taxonomy join.

The frozen converter emits sequential opaque protein IDs. Pinned MMseqs2
createdb with shuffle disabled emits the same order in its lookup. Verify every
row, input byte/checksum and total before atomically publishing the mapping.
No native sequence/header/index, taxonomy, threshold or community data is changed.
This helper does not invoke the native compiler, classifier or a science stage.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import time

sys.path.insert(0, str(Path(__file__).absolute().parent))
from e021_control_json import publish


def ordered_join(mapping, lookup, output, receipt, expected_mapping, expected_lookup,
                 expected_rows, reserve_bytes=25 * 1024 ** 3):
    """Join the exact frozen sequential streams in constant row memory.

    Refuse missing, duplicate, reordered, malformed or foreign IDs and any byte
    mismatch. A failed partial remains under an explicit non-ready name; no
    existing output/receipt/partial is overwritten and no retry is automatic.
    """
    mapping, lookup, output, receipt = map(Path, [mapping, lookup, output, receipt])
    if (any(p.is_symlink() or not p.is_file() for p in [mapping, lookup])
            or type(expected_rows) is not int or not 0 < expected_rows < 10 ** 10
            or receipt.name.startswith('target') or output == receipt):
        raise ValueError('Exact regular inputs, positive row count and separate control namespace required')
    partial = output.with_name('.' + output.name + '.ordered-join.partial')
    if any(p.exists() or p.is_symlink() for p in [output, receipt, partial]):
        raise ValueError('Fresh output/receipt/partial required; inspect retained bytes before reuse')
    if shutil.disk_usage(output.parent).free < reserve_bytes + expected_mapping['bytes']:
        # Replacing the 11-byte opaque identifier by its <=10-digit numeric key
        # cannot make the complete output larger than this bound source table.
        raise ValueError('Complete output plus separate filesystem reserve unavailable')
    mh, lh, oh = hashlib.sha256(), hashlib.sha256(), hashlib.sha256()
    mb = lb = ob = rows = 0; started = time.time()
    with mapping.open('rb') as source, lookup.open('rb') as native, partial.open('xb') as target:
        while True:
            m = source.readline(4097); l = native.readline(4097)
            if not m and not l: break
            if not m or not l or len(m) > 4096 or len(l) > 4096 or not m.endswith(b'\n') or not l.endswith(b'\n'):
                raise ValueError('Truncated, unequal or oversized mapping streams')
            mh.update(m); lh.update(l); mb += len(m); lb += len(l)
            fields = m[:-1].split(b'\t'); columns = l[:-1].split(b'\t')
            opaque = b'r%010d' % rows; key = str(rows).encode('ascii')
            if (len(fields) != 2 or len(columns) != 3 or fields[0] != opaque
                    or columns[0] != key or columns[1] != opaque or columns[2] != b'0'
                    or not fields[1].isdigit() or fields[1].startswith(b'0')):
                raise ValueError('Frozen opaque-ID/order/native-key/taxonomy schema differs at row ' + str(rows))
            value = columns[0] + b'\t' + fields[1] + b'\n'
            target.write(value); oh.update(value); ob += len(value); rows += 1
            if rows > expected_rows: raise ValueError('Complete reference row count exceeded')
            if rows % 1_000_000 == 0:
                if shutil.disk_usage(output.parent).free < reserve_bytes: raise ValueError('Filesystem reserve exceeded')
                print('E037_ORDERED_TAXONOMY_ROWS', rows, 'of', expected_rows, 'elapsed_seconds', time.time()-started, flush=True)
        if (rows != expected_rows or dict(bytes=mb, sha256=mh.hexdigest()) != expected_mapping
                or dict(bytes=lb, sha256=lh.hexdigest()) != expected_lookup):
            raise ValueError('Full reference input bytes/checksums/row population differ')
        target.flush(); os.fsync(target.fileno())
    if shutil.disk_usage(output.parent).free < reserve_bytes: raise ValueError('Final filesystem reserve exceeded')
    # Exclusive hard-link publication is atomic on the same filesystem. A
    # consumer can never observe a partial target_mapping or overwrite a journal.
    os.link(partial, output); partial.unlink()
    value = dict(status='PASS_EXACT_ORDERED_FULL_JOIN', rows=rows,
                 mapping=expected_mapping, lookup=expected_lookup,
                 output=dict(bytes=ob, sha256=oh.hexdigest()),
                 algorithm='Exact mode-0 lookup join under verified sequential opaque IDs',
                 memory='Constant number of bounded rows, no protein-ID hash table',
                 original_native_input_bytes_changed=False, truth_accessed=False,
                 started_epoch=started, completed_epoch=time.time())
    publish(value, receipt)
    return value


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for n in ['mapping', 'lookup', 'output', 'receipt', 'conversion-admission', 'createdb-admission']:
        p.add_argument('--' + n, type=Path, required=True)
    a = p.parse_args(); converted = json.loads(a.conversion_admission.read_text()); native = json.loads(a.createdb_admission.read_text())
    if converted['status'] != 'PASS' or native['status'] != 'PASS' or converted['proteins'] != native['proteins']:
        raise ValueError('Completed original conversion/createdb admission required')
    ordered_join(a.mapping, a.lookup, a.output, a.receipt, converted['joins']['mapping.tsv'],
                 native['target']['target.lookup'], converted['proteins'])

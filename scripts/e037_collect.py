#!/usr/bin/env python3
"""Compact taxonomy evidence without losing raw calls, loci or reference joins.

Native DB/search sequence intermediates are reconstructible inputs, not omitted
unique science. Keep every new scientific output, raw ORF/taxonomy/alignment row,
matched reference-accession/protein join, all member checksums and closed logs.
"""
import argparse
import json
import os
from pathlib import Path
import re
import sys

ROOT = Path(__file__).absolute().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from e024_coverage import binding, write


def reference_context(database, classifications, output):
    """Stream all provided reference rows, retaining every observed target join.

    A byte-per-protein disk-backed mask avoids a many-million-ID Python set.
    Validate the entire no-shuffle native key-to-opaque-protein mapping first.
    Labels here are classifier references, never benchmark origin truth, and this
    output is excluded from adapter feature/training inputs.
    """
    import numpy as np
    db = Path(database); out = Path(output); out.mkdir(parents=True, exist_ok=False)
    completed = json.loads((db / 'completed.json').read_text()); n = completed['proteins']
    if not n: raise ValueError('Empty provided reference population')
    mask = np.memmap(out / 'matched-target-mask.bin', mode='w+', dtype=np.uint8, shape=(n,)); mask[:] = 0
    count = 0
    with (db / 'target.lookup').open() as stream:
        for i, line in enumerate(stream):
            f = line.rstrip('\n').split('\t')
            if len(f) != 3 or int(f[0]) != i or f[1] != 'r%010d' % i or int(f[2]) != 0:
                raise ValueError('Native target key/protein mapping is not exact no-shuffle order')
            count += 1
            if count % 10_000_000 == 0: print('E037_NATIVE_REFERENCE_KEYS', count, n, flush=True)
    if count != n: raise ValueError('Complete reference key axis differs')
    native = {}; alignments = 0
    for name, folder in classifications.items():
        folder = Path(folder); seen = set()
        for f in sorted(folder.rglob('*')):
            if not f.is_file() or not re.fullmatch(r'orfs_tax_aln(?:\.\d+)?', f.name): continue
            path = f.resolve()
            if path in seen: continue
            if not path.is_relative_to(folder.resolve()): raise ValueError('ORF alignment path escapes classifier')
            seen.add(path); native[str(path.relative_to(folder)) + ':' + name] = binding(path)
            with path.open('rb') as stream:
                for line in stream:
                    row = line.strip(b'\x00\r\n')
                    if not row: continue
                    fields = row.split(b'\t')
                    if len(fields) < 10 or not fields[0].isdigit(): raise ValueError('Pinned ORF alignment schema differs')
                    target = int(fields[0])
                    if not 0 <= target < n: raise ValueError('ORF alignment target is foreign')
                    mask[target] = 1; alignments += 1
        if not seen:
            # A wholly unannotated native result can have no positive alignment
            # DB. It remains explicit; positive calls without context are refused.
            from dl_binner.multiview.arrays import load_arrays
            a, _ = load_arrays(folder / 'annotations/annotations.npz', 'parent_taxonomy_annotations')
            if (a['confidence'] > 0).any(): raise ValueError('Positive classifier calls lack native alignment context')
    mask.flush(); records = 0; selected = 0; part = -1; handle = None; size = 0; parts = {}
    try:
        with (db / 'reference-sources.tsv').open() as source:
            if next(source).rstrip('\n') != 'protein_id\treference_accession\tprotein_aa_length\tsha256':
                raise ValueError('Provided reference source-map schema differs')
            for i, line in enumerate(source):
                fields = line.rstrip('\n').split('\t')
                if len(fields) != 4 or fields[0] != 'r%010d' % i or i >= n:
                    raise ValueError('Provided reference source-map full axis differs')
                records += 1
                if records % 10_000_000 == 0: print('E037_REFERENCE_JOIN', records, n, selected, flush=True)
                if not mask[i]: continue
                row = str(i) + '\t' + line
                if handle is None or size + len(row) > 256 * 1024 ** 2:
                    if handle: handle.close()
                    part += 1; path = out / ('matched-reference-%03d.tsv' % part)
                    handle = path.open('x'); handle.write('native_key\tprotein_id\treference_accession\tprotein_aa_length\tsha256\n'); size = 0
                handle.write(row); size += len(row); selected += 1
    finally:
        if handle: handle.close()
    if records != n or selected != int(np.count_nonzero(mask)): raise ValueError('Complete observed-target source join differs')
    for f in out.glob('matched-reference-*.tsv'): parts[f.name] = binding(f)
    # The mask is a regenerable join implementation detail. Its exact identity
    # remains in the completion; all matched reference rows themselves are kept.
    mask_binding = binding(out / 'matched-target-mask.bin'); del mask; (out / 'matched-target-mask.bin').unlink()
    retained = {}
    for f in sorted(db.iterdir()):
        if f.is_file() and (f.name in ['members.jsonl', 'tree.json', 'database.json', 'completed.json',
                'conversion-admission.json', 'createdb-member-admission.json', 'lifecycle-completed.json']
                or f.name.startswith('release-') or f.name.endswith(('.log', '.exit.json'))):
            os.link(f, out / f.name); retained[f.name] = binding(f)
    write(out / 'reference-context.json', dict(status='PASS_FULL_PROVIDED_REFERENCE_AND_MATCHED_CONTEXT',
          total_reference_proteins=n, provided_genomes=completed['reference_genomes'], source_map_rows=records,
          unique_observed_reference_targets=selected, raw_alignment_rows=alignments, raw_alignments=native,
          observed_target_joins=parts, retained=retained, regenerated_mask=mask_binding,
          full_source_map=completed['source_map'], full_source_map_not_returned=True,
          reconstruction='Exact whole-source SHA/MD5, converter, complete tar member/accession inventory and pinned taxonomy; no query-truth selection',
          used_by_training=False, benchmark_truth_accessed=False))


def compact(classification, output, failure=False):
    """Use the unchanged tested strict E035 compact classifier reader."""
    from e035_collect import compact_classification
    return compact_classification(classification, output, allow_failure=failure)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--database', type=Path, required=True)
    p.add_argument('--E009', type=Path, required=True); p.add_argument('--oral', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True); a = p.parse_args()
    reference_context(a.database, {'E009': a.E009, 'oral': a.oral}, a.output)

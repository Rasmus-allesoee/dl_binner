"""Pinned Metabuli schema/refusal/cache checks and optional real native fixture."""
import gzip
import hashlib
import io
import itertools
import json
import os
from pathlib import Path
import random
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

from dl_binner.context.tokens import binding
from dl_binner.io import save_arrays
from dl_binner.multiview.views import config, load, prepare
from dl_binner.taxonomy.annotations import query_fasta, read
from dl_binner.taxonomy.metabuli import HEADER, cache_key, parse, query_axis, run, seal_annotations
from dl_binner.taxonomy.metabuli_tree import read_dump
from e038_metabuli import forecast, planned_batches, raw_cache
from e038_metabuli_reference import fetch, seal, transfer, verify


def synthetic_reference(root, binary, inserts=()):
    """Build an indexed two-species library and queries with a shared interval."""
    root = Path(root)
    db = root / 'db'
    taxonomy = db / 'taxonomy'
    taxonomy.mkdir(parents=True)
    nodes = [(1, 1, 'no rank', 'root'), (2, 1, 'superkingdom', 'Bacteria'),
             (3, 2, 'genus', 'Fixture'), (4, 3, 'species', 'Synthetic A'),
             (5, 3, 'species', 'Synthetic B')]
    with (taxonomy / 'nodes.dmp').open('x') as parents, (taxonomy / 'names.dmp').open('x') as names:
        for i, parent, rank, name in nodes:
            parents.write(f'{i}\t|\t{parent}\t|\t{rank}\t|\t\t|\t0\t|\t0\t|\t11\t|\t0\t|\t0\t|\t0\t|\t0\t|\t0\t|\t\t|\n')
            names.write(f'{i}\t|\t{name}\t|\t\t|\tscientific name\t|\n')
    (taxonomy / 'merged.dmp').touch()
    rng = random.Random(182)
    codons = [''.join(x) for x in itertools.product('ACGT', repeat=3)
              if ''.join(x) not in {'TAG', 'TAA', 'TGA', 'ATG'}]

    def packet(n):
        return ''.join('AAAAAAGGAGGTAAATATG' + ''.join(rng.choices(codons, k=170 + (i % 21)))
                       + 'TAA' + 'A' * 30 for i in range(n))

    shared, unique_a, unique_b = packet(56), packet(145), packet(145)
    members = []
    for i, seq in enumerate([unique_a, unique_b], 1):
        name = root / f'ref{i}.fna'
        name.write_text(f'>syn_ref{i}\n' + shared + seq + (''.join(inserts) if i == 1 else '') + '\n')
        members.append(str(name))
    table, files = root / 'accession.tsv', root / 'list.txt'
    table.write_text('accession\taccession.version\ttaxid\tgi\n'
                     'syn_ref1\tsyn_ref1\t4\t0\nsyn_ref2\tsyn_ref2\t5\t0\n')
    files.write_text('\n'.join(members) + '\n')
    run(binary, ['build', db, files, table, '--threads', 2, '--max-ram', 1,
                 '--accession-level', 1], root, 'build', 90)
    return db, [unique_a[1000:8200], unique_b[1000:8200], shared[1000:8201], 'N' * 680, 'A']


def fixture_query(root, sequences):
    """Write a tiny real parent feature and query cache."""
    names = [f'opaque-{i}' for i in range(len(sequences))]
    text = ''.join(f'>{name} metadata not passed to classifier\n{seq}\n'
                   for name, seq in zip(names, sequences))
    fasta = root / 'assembly.fna'
    fasta.write_text(text)
    prepare(fasta, None, root / 'features', config())
    features = root / 'features/features.npz'
    query_fasta(fasta, features, root / 'query')
    return features, root / 'query/index.json'


class MetabuliContracts(unittest.TestCase):
    def test_projection_preserves_batch_and_query_work_uncertainty(self):
        rows = [dict(queried=True, length=2_000_000) for _ in range(120)]
        self.assertGreater(planned_batches(rows), 1)
        self.assertGreater(planned_batches(rows, matches_per_kmer=8), planned_batches(rows))
        cold = dict(wall_seconds=170.0, comparison_seconds=[160], native_buffer_growth=[])
        warm = dict(wall_seconds=80.0, comparison_seconds=[60], native_buffer_growth=[8])
        r = forecast(rows[:12], rows, cold, warm)
        self.assertEqual(r['n_or_bp_scaling'], 10.0)
        self.assertTrue(r['native_buffer_growth_observed'])
        self.assertEqual(r['full_planned_native_batches'], planned_batches(rows, matches_per_kmer=8))
        self.assertGreater(r['full_annotation_guard_seconds'], r['index_pass_scenario_seconds'])

    def test_reader_keeps_partial_and_zero_and_refuses_missing_rows(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            prefix = root / 'taxonomyDB'
            (root / 'taxonomyDB_nodes.dmp').write_text(
                '1\t|\t1\t|\tno rank\t|\n2\t|\t1\t|\tdomain\t|\n3\t|\t2\t|\tgenus\t|\n')
            (root / 'taxonomyDB_names.dmp').write_text(
                ''.join(f'{i}\t|\tN{i}\t|\t\t|\tscientific name\t|\n' for i in range(1, 4)))
            (root / 'taxonomyDB_merged.dmp').write_text('4\t|\t3\t|\n')
            h = read_dump(prefix)
            rows = [dict(id='x', query='q1', length=300, queried=True),
                    dict(id='y', query='q2', length=1, queried=True),
                    dict(id='z', query='q3', length=0, queried=False)]
            valid = ['1\tq1\t4\t297\t0.8\tgenus\t\n',
                     '0\tq2\t0\t-3\t0\t-\t-\t\n']
            raw = root / 'raw.tsv'
            raw.write_text(HEADER + ''.join(valid))
            result = parse(raw, rows, h)
            self.assertEqual(result['states'].tolist(), ['ambiguous_partial', 'no_hit', 'zero_length'])
            np.testing.assert_array_equal(result['confidence'], np.array([.4, 0, 0], np.float32))
            for broken in [valid[:1], valid + valid[:1], valid + [valid[1].replace('q2', 'q3')],
                           [valid[0].replace('genus', 'species'), valid[1]],
                           [valid[0].replace('0.8', 'nan'), valid[1]],
                           [valid[0].replace('297', '300'), valid[1]]]:
                raw.write_text(HEADER + ''.join(broken))
                with self.assertRaises(ValueError):
                    parse(raw, rows, h)

    def test_publisher_truncation_cap_integrity_and_exact_reuse(self):
        class Reply(io.BytesIO):
            status = 200
            headers = {'Content-Length': '3'}

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            end = time.time() + 15
            spec = dict(url='https://example.com/reference', bytes=3, md5=hashlib.md5(b'abc').hexdigest())
            with gzip.GzipFile(fileobj=io.BytesIO(gzip.compress(b'abc'))) as stream:
                self.assertEqual(transfer(stream, root / 'index', 3, end, 0)['sha256'],
                                 hashlib.sha256(b'abc').hexdigest())
            with self.assertRaisesRegex(ValueError, 'byte or free-space'):
                transfer(io.BytesIO(b'abcd'), root / 'too-large', 3, end, 0)
            with patch('urllib.request.urlopen', return_value=Reply(b'ab')):
                with self.assertRaisesRegex(ValueError, 'checksum or size'):
                    fetch(spec, root / 'incomplete', end, 0)
            with patch('urllib.request.urlopen', return_value=Reply(b'abc')):
                first = fetch(spec, root / 'publisher', end, 0)
            self.assertEqual(fetch(spec, root / 'publisher', end, 0), first)
            (root / 'publisher').write_bytes(b'cba')
            with self.assertRaisesRegex(ValueError, 'drift'):
                fetch(spec, root / 'publisher', end, 0)

    @unittest.skipUnless(os.getenv('E038_NATIVE_METABULI'), 'set E038_NATIVE_METABULI to the pinned binary')
    def test_native_index_csv_tree_features_and_cache(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            binary = Path(os.environ['E038_NATIVE_METABULI'])
            deadline = time.time() + 180
            db, sequences = synthetic_reference(root / 'reference', binary)
            seal(binary, db, root / 'admit', deadline)
            admission = root / 'admit/database.json'
            verified = verify(binary, db, admission)
            self.assertTrue(verified['synthetic_reference'])
            features, index_path = fixture_query(root, sequences)
            fasta, index, _, _ = query_axis(index_path, features)
            self.assertNotIn(b'metadata', fasta.read_bytes())
            raw, contract = raw_cache(binary, db, admission, fasta, index, root / 'cache', deadline, engineering=True)
            self.assertEqual(raw_cache(binary, db, admission, fasta, index, root / 'cache', deadline, engineering=True),
                             (raw, contract))
            original = seal_annotations(raw, index_path, features, root / 'admit/taxonomyDB',
                                        contract, root / 'annotations', True)
            a, m, _ = read(root / 'annotations', features)
            self.assertEqual(a['states'].tolist(), ['classified', 'classified', 'ambiguous_partial',
                                                     'no_hit', 'no_hit'])
            self.assertEqual(a['effective_lengths'].tolist(), [7197, 7197, 7197, 678, -3])
            # The historical feature admission refuses zero-base contigs. A
            # separate original-source entry remains visible on the parser axis.
            rows = index['rows'] + [dict(id='zero-source', query='q000000005', length=0, queried=False)]
            full = parse(raw, rows, read_dump(root / 'admit/taxonomyDB'))
            self.assertEqual(full['states'][-1], 'zero_length')
            self.assertEqual(full['confidence'][-1], 0)
            self.assertEqual(m['provenance']['cache_key'], original['provenance']['cache_key'])
            # A different measured depth can consume the same immutable DNA cache.
            data, meta = load(features)
            data.update(depth=np.ones((len(data['ids']), 1)), zero_depth=np.zeros((len(data['ids']), 1), bool),
                        depth_evidence=np.ones(len(data['ids']), bool))
            meta['samples'] = ['separate-depth']
            rebound = root / 'rebound.npz'
            save_arrays(rebound, data, meta)
            seal_annotations(raw, index_path, rebound, root / 'admit/taxonomyDB', contract, root / 'rebound', True)
            b, nm, _ = read(root / 'rebound', rebound)
            np.testing.assert_array_equal(a['confidence'], b['confidence'])
            self.assertEqual(nm['provenance']['cache_key'], cache_key(contract))
            self.assertEqual(nm['samples'], ['separate-depth'])
            with self.assertRaises(ValueError):
                read(root / 'rebound', features)
            raw.write_text(HEADER)
            with self.assertRaisesRegex(ValueError, 'cache drift'):
                raw_cache(binary, db, admission, fasta, index, root / 'cache', deadline, engineering=True)

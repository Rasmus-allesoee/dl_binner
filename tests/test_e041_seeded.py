"""Test cross-boundary behavior independently of the tiny serializer fixture."""
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from e041_cached import installed


class SeededCandidates(unittest.TestCase):
    """Exercise actual algorithms using source-blind contigs and both cached views."""

    @classmethod
    def setUpClass(cls):
        cls.module = installed(False)

    def test_reciprocal_or_two_views_and_duplicate_refusal(self):
        a = np.array([[1], [0], [0], [2]])
        b = np.array([[2], [2], [3], [0]])
        d = np.zeros_like(a, dtype=float)
        graph, _ = self.module.supported_graph([(a, d), (b, d)], 4)
        self.assertEqual(graph[0, 0], 1)
        self.assertEqual(graph[1, 0], 0)
        self.assertTrue((graph[2:] < 0).all())
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            self.module.supported_graph([(np.repeat(a, 2, axis=1), np.repeat(d, 2, axis=1)), (b, d)], 4)

    def test_cross_parent_unassigned_and_protected_intact(self):
        ids = np.array([f'x{i}' for i in range(8)])
        lengths = np.array([65_000, 75_000, 65_000, 80_000, 8_000, 390_000, 400, 18_000])
        valid = lengths >= 500
        selected = np.flatnonzero(valid)
        tnf = np.tile(np.array([.5, .5]), (len(ids), 1))
        depth = np.ones((len(ids), 2))
        old = dict(ids=ids.tolist(), valid=valid.tolist(),
                   assignment=[0, 0, 1, 1, -1, 2, -1, -1],
                   reason=['', '', '', '', 'no_group', '', 'short', 'no_group'])
        marker = dict(panel_size=8, calls={'x0': {'a': [.99]}, 'x2': {'b': [.99]},
                                          'x7': {'a': [.95]}})
        near = np.array([[j for j in range(len(selected)) if j != i] for i in range(len(selected))])
        distances = np.ones_like(near, dtype=float)
        part, candidates, report = self.module.construct(dict(ids=ids, lengths=lengths, tnf=tnf, depth=depth),
            valid, selected, old, marker, [(near, distances), (near, distances)])
        self.assertEqual(len(set(part['assignment'][:5])), 1)
        self.assertGreaterEqual(part['assignment'][4], 0)
        self.assertNotEqual(part['assignment'][4], part['assignment'][5])
        self.assertEqual(part['assignment'][6], -1)
        self.assertEqual(part['ids'], ids.tolist())
        self.assertEqual(report['intact_parents'], 1)
        self.assertEqual(report['decisions']['selected'], 1)
        self.assertTrue(any(p.evidence['decision'] == 'overlap_old_parent_or_contig' for p in candidates))
        self.assertEqual(old['assignment'], [0, 0, 1, 1, -1, 2, -1, -1])

    def test_measured_positive_to_zero_is_evidence_and_missing_is_absent(self):
        comp = np.ones((3, 2))
        depth = np.array([[3.], [0.], [0.]])
        observed = np.array([True, True, False])
        positive = np.array([True, False, False])
        args = (comp, depth, observed, positive, np.ones(2), np.ones(2, bool))
        self.assertFalse(self.module.compatible(0, 1, *args))
        self.assertTrue(self.module.compatible(0, 2, *args))

    def test_duplicate_marker_is_not_a_split_instruction(self):
        graph = np.array([[1, 2], [0, 2], [0, 1]], np.int32)
        offsets, loci, n = self.module.marker_index(['a','b','c'],
            dict(calls={'a': {'X': [1.]}, 'b': {'X': [.95]}, 'c': {'Y': [.99]}}))
        found, used, cap = self.module.grow(0, graph, np.zeros(3, bool), np.zeros(3, np.int64), 1,
            offsets, loci, n, np.ones((3, 1)), np.ones((3, 1)), np.ones(3, bool), np.ones(3, bool),
            np.ones(2), np.ones(2, bool), 3, 4)
        self.assertEqual(found.tolist(), [0, 2])
        self.assertEqual(used.sum(), 2)
        self.assertFalse(cap)

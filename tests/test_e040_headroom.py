"""Contain regression cases for length and eligibility on overlapping reference loci."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'scripts')]

from e040_headroom import interval_diagnostics


class HeadroomContracts(unittest.TestCase):
    def test_recovered_and_residual_loci_have_disjoint_length_and_eligibility(self):
        """Assign a shared locus to its longest carrier while preserving overlap across methods."""
        def contig(length, span, confirmed):
            return dict(length=length, source_intervals={'r': [span]}, confirmed_query_bp={'g': confirmed})

        sequences = {
            'anchor': contig(1020, (0, 8), 1020),
            'short': contig(450, (5, 12), 450),
            'long': contig(2600, (7, 15), 2500),
            'excluded': contig(360, (15, 17), 300),
        }
        part = dict(ids=list(sequences), assignment=[0, -1, 2, -1])
        row = dict(best_bin=0, recovered_bp=8, assembly_confirmed_bp=17)
        by_length, elig, by_target = interval_diagnostics(sequences, {'r': {'genome': 'g', 'length': 17}},
            {'g': row}, {'g': {**row, 'best_bin': 3}}, part, [True, False, True, False],
            [-1, -1, 3, -1], ['excluded', 'excluded', 'assigned', 'excluded'], {'g': {0, 2}})
        self.assertEqual(by_length[2500]['represented_bp'], 8)
        self.assertEqual(by_length[2500]['anchor_missing_bp'], 7)
        self.assertEqual(by_length[2500]['in_a_different_qualifying_anchor_bin_bp'], 7)
        self.assertEqual(by_length[2500]['anchor_missing_on_2500bp_and_95pct_supported_contig_bp'], 7)
        self.assertEqual(by_length[0]['anchor_missing_bp'], 2)
        self.assertEqual(elig['E031 excluded / SemiBin2 excluded'], 2)
        self.assertEqual(by_target['g']['semibin_recovers_anchor_missing_bp'], 7)
        self.assertEqual(by_target['g']['anchor_recovers_semibin_missing_bp'], 7)

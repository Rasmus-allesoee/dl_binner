"""Keep exported bin numbering and singleton recovery aligned."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from e038_summarize import arm_summary


class E038RecoverySummary(unittest.TestCase):
    def test_export_id_numbering_preserves_singleton_and_multi_contig_t90(self):
        def target(genome, bin_id):
            return dict(genome=genome, best_bin=bin_id, reference_bp=100,
                        assembly_confirmed_bp=100, recovered_bp=95)

        grouping = dict(recovery=[target('one', 'bin_000001'), target('two', 'bin_000002')],
                        recovery_summary={}, restricted_B3={}, length_strata={},
                        origin_by_status={}, clean_marker_by_status={})
        arm = dict(grouping=grouping, export_contract={}, secondary={'conservative_sequence': {'bins': []}})
        result, sizes = arm_summary(arm, dict(assignment=[0, 1, 1, -1]))
        self.assertEqual(sizes, {'bin_000001': 1, 'bin_000002': 2})
        self.assertEqual(result['singleton_T90'], 1)
        self.assertEqual(result['multi_contig_T90'], 1)
        self.assertEqual(result['singleton_recovered_bp'], 95)
        self.assertEqual(result['multi_contig_recovered_bp'], 95)

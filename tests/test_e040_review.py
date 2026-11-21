"""Test the bounded external reference review without changing the truth metrics."""
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts')]
from e040_evaluate import metric, native_labels, populations
from e040_inspect import stage_selected


class ReviewContracts(unittest.TestCase):
    def test_emitted_partition_population_and_target_accounting(self):
        """Count every DNA outcome and keep intact versus fragmented T90 distinct."""
        with tempfile.TemporaryDirectory() as base:
            p=Path(base)/'full.tsv'
            p.write_text('contig_id\tlength_bp\tbin_id\tstatus\n'
                         'a\t2500\t0\tassigned\nb\t500\t\texcluded\n'
                         'c\t1900\t\tunassigned\n')
            q, lengths=['a','b','c'], [2500,500,1900]
            labels, status=native_labels(p,q,lengths)
            self.assertEqual(labels,[0,-1,-1])
            g=['target','unknown','non-target']
            bins=populations(q,lengths,status,g,{'a'},[(5,False),(0,True),(0,False)])
            self.assertEqual(sum(x['bp'] for x in bins.values()),4900)
            self.assertEqual(sum(x['quarantined_bp'] for x in bins.values()),5)
            self.assertEqual(sum(x['known_shared_query_bp'] for x in bins.values()),500)
            rows=[dict(recovered_bp=90,reference_bp=100,assembly_confirmed_bp=99,best_bin=0),
                  dict(recovered_bp=0,reference_bp=100,assembly_confirmed_bp=50,best_bin=None)]
            m=metric(rows,labels)
            self.assertEqual(m['weighted_R95'],.45)
            self.assertEqual(m['singleton_T90'],1)
            self.assertEqual(m['multi_contig_T90'],0)
            with self.assertRaises(ValueError):
                native_labels(p,['b','a','c'],lengths)

    def test_compact_projection_keeps_outcomes_and_verifies_bulk_without_local_duplication(self):
        """Stage bin FASTAs, labels and controls without restoring both raw caches."""
        self.assertTrue(stage_selected('semibin-oral','work/native/output_recluster_bins/bin.0.fa.gz'))
        self.assertTrue(stage_selected('semibin-e009','work/pre-full-assignments.tsv'))
        self.assertTrue(stage_selected('oral-taxonomy','work/parent/annotations/tree.json'))
        self.assertFalse(stage_selected('oral-taxonomy','work/work/oral-noGLM/view-cache/result/vectors.npy'))
        self.assertFalse(stage_selected('semibin-oral','work/bam-00/sort/sorted.bam'))


if __name__=='__main__':
    unittest.main()

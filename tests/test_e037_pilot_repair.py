"""Real reader/refusal and prospective native memory/forecast contracts."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).absolute().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from e037_native_budget import options,memory_policy,forecast
from e037_pilot_reuse import canonical_fasta,checked,querydb_readback
from e024_coverage import binding


class PilotRepair(unittest.TestCase):
    def test_only_native_resource_argument_changes_and_context_restores_after_error(self):
        from dl_binner.taxonomy import classifier
        old=classifier.OPTIONS
        new=options(old)
        self.assertEqual([(a,b)for a,b in zip(old,new)if a!=b],[('16G','40G')])
        with self.assertRaises(RuntimeError):
            with memory_policy():
                self.assertEqual(classifier.OPTIONS,new);raise RuntimeError('controlled failure')
        self.assertIs(classifier.OPTIONS,old)
        for malformed in [[],['--split-memory-limit'],new,old+['--split-memory-limit','16G']]:
            with self.assertRaises(ValueError):options(malformed)

    def test_exclusive_target_time_is_not_multiplied_by_query_population(self):
        with tempfile.TemporaryDirectory()as d:
            p=Path(d)/'taxonomy.log';p.write_text('Time for index table init: 0h 1m 0s 0ms\nTime for index table init: 0h 0m 20s 500ms\n')
            r=forecast(p,100,10,100,2,30)
            self.assertEqual(r['target_only_index_seconds'],80.5)
            self.assertEqual(r['conservative_query_scale'],15)
            self.assertEqual(r['forecast_full_classification_seconds'],2*(80.5+30*15))
            self.assertEqual(r['old_whole_wall_times_bp_upper_seconds'],2000)
            p.write_text('No isolated native timer\n')
            self.assertEqual(forecast(p,100,10,100,2,30)['forecast_full_classification_seconds'],3000)
            for value in ['Time for index table init: bad\n','Time for index table init: 0h 60m 0s 0ms\n',
                          'Time for index table init: 1h 0m 0s 0ms\n']:
                p.write_text(value)
                with self.assertRaises(ValueError):forecast(p,100,10,100,2,30)
            with self.assertRaises(ValueError):forecast(p,float('inf'),10,100,2,30)

    def test_wrapping_case_and_exact_header_order_semantics_and_malformed_refusal(self):
        with tempfile.TemporaryDirectory()as d:
            p,q=Path(d)/'p.fna',Path(d)/'q.fna'
            p.write_text('>q0001\nacg\ntn\n>q0002\nNN\n');q.write_text('>q0001\nACGTN\n>q0002\nNN\n')
            self.assertEqual(canonical_fasta(p),canonical_fasta(q))
            q.write_text('>q0002\nNN\n>q0001\nACGTN\n');self.assertNotEqual(canonical_fasta(p),canonical_fasta(q))
            for value in ['ACGT\n','>q1\nAC\n>q1\nAC\n','>q\n','>q\nACX\n','>\nAC\n']:
                q.write_text(value)
                with self.assertRaises(ValueError):canonical_fasta(q)

    def test_retained_bytes_and_symlinks_are_not_repaired(self):
        with tempfile.TemporaryDirectory()as d:
            p=Path(d)/'sealed';p.write_bytes(b'closed');expected=binding(p)
            checked(p,expected);q=Path(d)/'alias';q.symlink_to(p)
            with self.assertRaises(ValueError):checked(q,expected)
            p.write_bytes(b'corrupt')
            with self.assertRaises(ValueError):checked(p,expected)
            p.unlink()
            with self.assertRaises(ValueError):checked(p,expected)

    def test_actual_native_query_reader_and_exact_member_links(self):
        old=ROOT/'artifacts/e037-native-taxonomy/preparation/tiny-r4/query-reuse-native'
        binary=ROOT/'artifacts/e035-confidence-taxonomy/preparation/mmseqs/mmseqs'
        if not old.exists()or not binary.exists():self.skipTest('Pinned native tiny reader unavailable')
        with tempfile.TemporaryDirectory()as d:
            out=Path(d);r=querydb_readback(binary,old,out,old/'query/queries.fna')
            self.assertEqual(len(r['members']),8);self.assertEqual(r['readback']['rows'],35)
            for n,b in r['members'].items():
                self.assertEqual(binding(out/n),b);self.assertEqual((out/n).stat().st_ino,(old/n).stat().st_ino)
        with tempfile.TemporaryDirectory()as d:
            out=Path(d);wrong=out/'wrong.fna';wrong.write_text('>unrelated\nAAA\n')
            with self.assertRaisesRegex(ValueError,'readback differs'):querydb_readback(binary,old,out,wrong)
            self.assertFalse((out/'queryDB').exists())


if __name__=='__main__':unittest.main()

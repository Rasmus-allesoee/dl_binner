"""Tiny closed artifacts, cost assumptions and native-reference schema contracts."""
import csv
import gzip
import json
from pathlib import Path
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from e040_launch import configuration, host_code
from e040_scope import SCOPE, scope, STOP_MARGIN
from e040_semibin import audit, argv


class NativeReferences(unittest.TestCase):
    def test_release_scope(self):
        """Refuse changed ordering, independent budget, or provider deadline."""
        t = time.time()
        units = list(SCOPE)
        f = dict(status='PASS_CREDIT_ONLY', billing_epoch=t-1, expiry_epoch=2_000_000_000,
                 units=units, credit_USD=160, total_reserved_USD=62, real_money_authorized=False,
                 new_cost={u: dict(hours=(SCOPE[u]['seconds']+(STOP_MARGIN if u==units[-1] else 0))/3600,
                                  upper_USD=1) for u in units})
        c = configuration('a'*40, 'references-engineering', t, units, f)
        self.assertEqual(scope(c).name, 'references-engineering')
        compile(host_code(c), '<host script>', 'exec')
        for invalid in [dict(c, units=units[::-1]), dict(c, provider_deadline_epoch=t+60)]:
            with self.assertRaises(ValueError):
                scope(invalid)

    def test_real_partition_and_missing_eligibility(self):
        """The native FASTA can exclude, abandon or emit an original DNA record."""
        with tempfile.TemporaryDirectory() as temp:
            r = Path(temp)
            assembly = r/'input.fna'
            fragments = {'a': 'ACGT'*300, 'b': 'AGGG'*400, 'c': 'A'*100}
            assembly.write_text(''.join(f'>{q}\n{dna}\n' for q,dna in fragments.items()))
            h = ['']+[str(k) for k in range(136)]+[f'b{k}.bam_cov' for k in range(10)]
            for f, keys in [('data.csv', ['a','b']), ('data_split.csv',['a_1','a_2'])]:
                with (r/f).open('w') as stream:
                    csv.writer(stream).writerows([h]+[[q]+[0]*146 for q in keys])
            (r/'contig_bins.tsv').write_text('contig\tbin\na\t0\nb\t-1\n')
            for name in ['output_prerecluster_bins','output_recluster_bins']:
                d = r/name
                d.mkdir()
                with gzip.open(d/'bin.0.fa.gz','wt') as g:
                    g.write('>a\n'+fragments['a']+'\n')
            x = audit(assembly, r, r, min_bin=1000)
            self.assertEqual(x['post']['assigned_bp'], 1200)
            self.assertEqual(x['post']['unassigned_bp'], 1600)
            self.assertEqual(x['post']['excluded_bp'], 100)
            with gzip.open(r/'output_recluster_bins/bin.1.fa.gz','wt') as g:
                g.write('>c\n'+fragments['c']+'\n')
            (r/'invalid').mkdir()
            with self.assertRaises(ValueError):
                audit(assembly, r, r/'invalid', min_bin=1000)

    def test_single_assembly_native_arguments(self):
        """Do not introduce a substitute mean-depth table or extra science knobs."""
        bams = [f'{i}.bam' for i in range(10)]
        cmd = argv('SemiBin2','fna',bams,'new')
        self.assertEqual(cmd[cmd.index('--input-bam')+1:cmd.index('--output')], bams)
        self.assertEqual(cmd[cmd.index('--engine')+1], 'cpu')
        self.assertNotIn('--min-len', cmd)
        self.assertNotIn('--abundance', cmd)
        self.assertNotIn('--epochs', cmd)
        self.assertNotIn('--environment', cmd)
        self.assertIn('--write-pre-reclustering-bins', cmd)


if __name__ == '__main__':
    unittest.main()

"""Tiny closed artifacts, cost assumptions and native-reference schema contracts."""
import csv
import gzip
import json
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from e040_launch import configuration, host_code
from e040_scope import SCOPE, scope, STOP_MARGIN
from e040_semibin import audit, argv
from e040_phase import collection
from e024_coverage import binding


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
                with gzip.open(d/'SemiBin_0.fa.gz','wt') as g:
                    g.write('>a\n'+fragments['a']+'\n')
            x = audit(assembly, r, r, min_bin=1000)
            self.assertEqual(x['post']['assigned_bp'], 1200)
            self.assertEqual(x['post']['unassigned_bp'], 1600)
            self.assertEqual(x['post']['excluded_bp'], 100)
            with gzip.open(r/'output_recluster_bins/SemiBin_1.fa.gz','wt') as g:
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

    def test_actual_closed_collection_with_read_only_supervision_logs(self):
        """Pack and re-read real closure bytes with only remote transport substituted."""
        with tempfile.TemporaryDirectory() as temp:
            r = Path(temp)
            (r/'logs').mkdir()
            for name in ('config.json', 'host.json', 'started.json', 'release.json'):
                (r/name).write_text('{}\n')
            log = r/'logs/actual-child-oom.log'
            log.write_text('CLOSED NATIVE LOG FIXTURE\n')
            log.chmod(0o444)
            target = r/'semibin-e009'
            target.mkdir()
            (target/'science.json').write_text('{"science_completed":false}\n')
            receipts = {}

            def upload(path, uri):
                receipts[uri] = binding(path)
                return dict(uri=uri, binding=receipts[uri], readback_verified=True)

            source = ROOT/'scripts/e040_scope.py'
            with patch('e040_phase.lock_sources', return_value={
                    'scripts/e040_scope.py': binding(source)}), patch('e040_phase.storage_upload', upload):
                collection(dict(root=str(r), archive_prefix='gs://fixture/'), 'semibin-e009')
            closure = json.loads((target/'collection-delivery.json').read_text())
            self.assertTrue(closure['all_members_and_aliases_verified'])
            self.assertEqual(binding(log), binding(target/'collection-input/evidence/actual-child-oom.log'))
            self.assertNotEqual(log.stat().st_ino, (target/'collection-input/evidence/actual-child-oom.log').stat().st_ino)
            self.assertEqual(len(receipts), 7)


if __name__ == '__main__':
    unittest.main()

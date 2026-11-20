"""Regression tests for E038's native reducer and closed qualification reuse."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from dl_binner.taxonomy.classifier import VERSION
from e024_coverage import binding
from e038_native import complete_prior_pilot
from e038_launch import credit_case
from e038_phase import (EXP, FROZEN, QUALIFIED_PROVIDER_SECONDS, clock,
                        verify_prior_qualification)


def write(path, value):
    """Supply an exact fixture JSON file in an isolated temporary directory."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value))
    return binding(path)


class QualifiedRecovery(unittest.TestCase):
    def test_historical_axis_requires_proven_complement(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            tmp = root / 'tmp/16'
            tmp.mkdir(parents=True)
            lookup = root / 'queryDB.lookup'
            lookup.write_text('0\tq1\t0\n1\tq2\t0\n2\tq3\t0\n')
            index = tmp / 'orfs_h_swapped.index'
            index.write_text('0\t0\t6\n2\t6\t6\n')
            native_line = f'aggregatetaxweights /target {index.with_suffix("")} /orf /aln {root / "taxa"}'
            (root / 'taxonomy.log').write_text(VERSION + '\n' + native_line + '\n')
            (root / 'createtsv.log').write_text(VERSION + '\n')
            commands = {
                'taxonomy': ['queryDB', '/target', 'taxa', 'tmp'],
                'createtsv': ['queryDB', 'taxa', 'taxonomy.tsv'],
            }
            for stage, args in commands.items():
                write(root / (stage + '.exit.json'), dict(exit_code=0, argv=[
                    'mmseqs', stage, *(str(root / arg) for arg in args)]))
            raw = root / 'taxonomy.tsv'
            raw.write_text('q1\t9\tgenus\tg\t2\t2\t2\t1\nq3\t0\tno rank\tunclassified\t2\t0\t0\t0\n')
            rows = [dict(queried=True, query=k, length=n) for k, n in [('q1', 100), ('q2', 50), ('q3', 70)]]
            locked = dict(files={p.name: binding(p) for p in root.iterdir() if p.is_file()},
                          lookup=binding(lookup), raw_absent=[rows[1]])
            complete, proof = complete_prior_pilot(root, rows, locked, root / 'out')
            self.assertIn('q2\t0\tno rank\tunclassified\t0\t0\t0\t0', complete.read_text())
            self.assertEqual(proof['zero_ORF_queries'], ['q2'])
            self.assertEqual(proof['raw_queries'], 2)
            self.assertEqual((root / 'out/orfs_h_swapped.index').stat().st_ino, index.stat().st_ino)
            self.assertEqual(binding(raw), locked['files'][raw.name])

            # Even an archived-looking TSV may not omit an indexed native query.
            raw.write_text(raw.read_text().splitlines(keepends=True)[1])
            with self.assertRaisesRegex(ValueError, 'Closed E037'):
                complete_prior_pilot(root, rows, locked, root / 'tampered')
            locked['files']['taxonomy.tsv'] = binding(raw)
            with self.assertRaisesRegex(ValueError, 'native retained-ORF query'):
                complete_prior_pilot(root, rows, locked, root / 'incomplete')
            index.unlink()
            with self.assertRaises(FileNotFoundError):
                complete_prior_pilot(root, rows, locked, root / 'missing-index')

    def test_exact_stopped_reference_and_pilot_are_reused_without_copy(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            old = root / 'e038/indexed-fixture'
            lock = root / 'verified.json'
            metadata = old / 'reference/admission/database.json'
            compressed = old / 'reference/publisher/locked.gz'
            index = old / 'reference/index/locked'
            for f in [compressed, index]:
                f.parent.mkdir(parents=True)
                f.write_bytes(b'unchanged')
            database = write(metadata, dict(synthetic_reference=False, files={'locked': binding(index)},
                publisher=dict(lock=binding(EXP / 'reference-lock.json'),
                               downloads={'locked.gz': dict(file=binding(compressed))})))
            cold = dict(raw={'sha256': 'cold-and-warm'})
            q = dict(status='PASS', database=database, cold=cold, warm=cold)
            members = {'reference/admission/database.json': database,
                       'gates/before.json': write(old / 'gates/before.json', {'pass': True}),
                       'config.json': write(old / 'config.json', {'config': True}),
                       'pilot/qualification.json': write(old / 'pilot/qualification.json', q)}
            stages = ['passed', 'diagnostics', 'collect-and-private-readback']
            done = dict(source='operational', science_source=FROZEN, phase=old.name, status='FAILED',
                        science_completed=False, comparisons=0, original_start_epoch=5, config=members['config.json'],
                        stages=[dict(stage=s, actual_exit={'exit_code': z}) for s, z in zip(stages, [0, 1, 0])])
            proof = dict(root=str(old), source='operational', files=members, passed_stages=['passed'],
                         failed_stage='diagnostics', completion=write(old / 'completion.json', done),
                         parent=write(old / 'parent-exit.json', dict(numeric_exit_code=1, config=done['config'])))
            write(lock, dict(phase=old.name, native_reuse=proof, matched_Metabuli_pilot=q))
            with patch('e038_phase.MOUNT', root), patch('e038_phase.QUALIFIED_CLOSURE', lock):
                reused, receipt = verify_prior_qualification({'vm_start_epoch': 5}, old / 'gates/before.json')
                self.assertEqual(reused, old)
                self.assertTrue(receipt['no_acquisition_or_pilot_replay'])
                index.write_bytes(b'x')
                with self.assertRaisesRegex(ValueError, 'native reference is incomplete'):
                    verify_prior_qualification({'vm_start_epoch': 5}, old / 'gates/before.json')

    def test_time_and_cost_use_closed_allocations(self):
        now = clock('2026-11-20T10:00:00+01:00')
        start = clock('2026-11-19T18:00:00+01:00')
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            prices = root / 'prices.json'
            from e038_launch import SKUS
            write(prices, dict(checked_epoch=now, skus=[dict(skuId=sku, pricingInfo=[dict(currencyConversionRate=6.7,
                        pricingExpression=dict(tieredRates=[dict(unitPrice={'units': '0', 'nanos': n})]))])
                for sku, n in zip(SKUS.values(), [146137000, 19587500, 33500000, 670000000, 268000000])]))
            credit = dict(status='Available', scope='Certain usage; see Free Trial terms', account='Paid',
                          net_DKK=0, checked_epoch=now, remaining_DKK=1369, expiry='2027-01-12')
            f = credit_case(credit, prices, 80 * 1024**3, now, prior_seconds=37952.748,
                            original_start=start, qualified=True)
            self.assertEqual(f['allocation_limit_seconds'], QUALIFIED_PROVIDER_SECONDS)
            self.assertLess(f['complete_E038_estimate_USD'], 25)
            with self.assertRaisesRegex(ValueError, '\\$25'):
                credit_case(credit, prices, 80 * 1024**3, now, prior_seconds=90000,
                            original_start=start, qualified=True)


if __name__ == '__main__':
    unittest.main()

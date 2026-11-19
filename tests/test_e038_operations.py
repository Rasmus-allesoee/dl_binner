"""Contract tests for prospective E038 source, credit, STOP and return gates."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from e024_coverage import binding
from e038_launch import mount_code, provider_stop, release_code
from e038_phase import (EXP, GIB, clock, deliver_files, financial, linked_files,
                        return_projection, source_members, verify_release)


class E038Operations(unittest.TestCase):
    def test_live_launch_source_and_rendered_commands(self):
        lock = EXP / 'native-operations-lock.json'
        self.assertGreater(len(source_members(dict(operations_lock=binding(lock)))), 550)
        compile(mount_code(dict(root='/test')), 'mount-command', 'exec')
        compile(release_code(dict(root='/test'), {'bytes': 123}), 'release-command', 'exec')

    def test_credit_and_provider_refuse_wrong_bounds(self):
        now = clock('2026-11-19T18:00:00+01:00')
        credit = dict(status='PASS_E038_CREDIT_ONLY', ceiling_USD=25,
            real_money_authorized=False, retention_end_epoch=clock('2026-11-26T00:00:00+01:00'),
            credit_checked_epoch=now, checked_epoch=now, complete_E038_estimate_USD=24.54,
            DKK_per_USD=6.71, delayed_usage_reserve_USD=35, protected_existing_reserve_USD=10,
            credit_expiry_epoch=clock('2027-01-12T00:00:00+01:00'), welcome_remaining_DKK=1408)
        financial(credit, now)
        for change in [{'real_money_authorized': True}, {'welcome_remaining_DKK': 400},
                       {'checked_epoch': now - 7201}, {'complete_E038_estimate_USD': 25.01}]:
            with self.assertRaises(ValueError):
                financial(dict(credit, **change), now)
        base = {k: 'protected' for k in ['id', 'machineType', 'disks', 'serviceAccounts',
                                          'shieldedInstanceConfig', 'metadata']}
        schedule = dict(maxRunDuration={'seconds': '108900', 'nanos': 0},
                        instanceTerminationAction='STOP', automaticRestart=False)
        changed = dict(base, scheduling=schedule)
        provider_stop(changed, base, 108900)
        with self.assertRaises(ValueError):
            provider_stop(changed, base, 109000)

    def test_boot_identity_and_bounded_return(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cfg = root / 'config'
            cfg.write_text('{}')
            (root / 'logs').mkdir()
            proof = root / 'logs/supervision.json'
            proof.write_text('{}')
            c = dict(root=tmp, source_commit='x', provider_deadline_epoch=108900)
            c['provider_seconds'] = 108900
            proc = dict(pid=5, start_ticks=500, command_sha256='abc')
            watch = dict(boot_id='boot', decision='workflow alive',
                         expected_process=proc, observed_process=proc)
            release = dict(config=binding(cfg), boot_id='boot', process=proc,
                           source='x', provider_stop_epoch=108900, provider_seconds=108900,
                           provider_status='RUNNING', provider_action='STOP', supervision=binding(proof))
            verify_release(c, cfg, release, proc, watch, 'boot')
            with self.assertRaises(ValueError):
                verify_release(c, cfg, release, proc, dict(watch, boot_id='old'), 'boot')
            work = root / 'work'
            work.mkdir()
            physical = work / 'output'
            physical.write_bytes(b'abc')
            (work / 'alias').hardlink_to(physical)
            self.assertEqual(return_projection(work)['actual_staged_unique_inode_bytes'], 3)
            with physical.open('r+b') as f:
                f.truncate(2 * GIB)
            with self.assertRaises(ValueError):
                return_projection(work)

    def test_independent_compact_copy_retains_closed_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'original').mkdir()
            source = root / 'original/proof.json'
            source.write_text('{"closed":true}\n')
            linked_files(source.parent, root / 'evidence', compact_copy=True)
            target = root / 'evidence/proof.json'
            self.assertEqual(binding(target), binding(source))
            self.assertNotEqual(target.stat().st_ino, source.stat().st_ino)

    def test_each_private_return_object_has_a_unique_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            files = [root / 'one', root / 'two']
            for path in files:
                path.write_text(path.name)
            ledger = root / 'ledger'

            def upload(path, destination):
                return dict(uri=destination, binding=binding(path), readback_verified=True)

            result = deliver_files(files, root, ledger, 'fixture://', upload)
            self.assertEqual(set(result), {'one', 'two'})
            self.assertEqual([json.loads(p.read_text())['name'] for p in sorted(ledger.iterdir())],
                             ['one', 'two'])


if __name__ == '__main__':
    unittest.main()

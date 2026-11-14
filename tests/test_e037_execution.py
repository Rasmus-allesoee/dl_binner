"""Exact taxonomy producer/consumer, cleanup and source-isolation contracts."""
import ast
import copy
import json
from pathlib import Path
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).absolute().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import e037_launch as launch
from e037_phase import validate_config, DiskHistory
from e037_reference import release
from e024_coverage import binding


class Execution(unittest.TestCase):
    def test_actual_systemd_exit_is_separate_from_science_and_signal_is_not_success(self):
        from e037_exit import record
        c = dict(source_commit='a' * 40, root='/srv/dl_binner/experiments/e037/fixture')
        good = record(c, dict(SERVICE_RESULT='success', EXIT_CODE='exited', EXIT_STATUS='0'), 1)
        self.assertEqual(good['numeric_exit_code'], 0); self.assertTrue(good['systemd_reports_success'])
        bad = record(c, dict(SERVICE_RESULT='exit-code', EXIT_CODE='exited', EXIT_STATUS='1'), 1)
        self.assertEqual(bad['numeric_exit_code'], 1); self.assertFalse(bad['systemd_reports_success'])
        signal = record(c, dict(SERVICE_RESULT='signal', EXIT_CODE='killed', EXIT_STATUS='TERM'), 1)
        self.assertIsNone(signal['numeric_exit_code']); self.assertFalse(signal['systemd_reports_success'])

    def values(self):
        f = json.loads((ROOT / 'artifacts/e037-native-taxonomy/preparation/financial-schema.json').read_text())
        n = time.time(); f.update(checked_epoch=n, credit_checked_epoch=n)
        i = dict(source='a' * 40, repo='/srv/dl_binner/repo', phase='taxonomy-fixture',
                 root='/srv/dl_binner/experiments/e037/taxonomy-fixture', user='rasmus_allesoee_gmail_com',
                 service_name='e037-taxonomy-fixture', setup_timer='e037-setup-fixture',
                 archive_prefix='gs://dl-binner-archive-167650584170/e037/taxonomy-fixture/', vm_start_epoch=n)
        return i, f

    def test_complete_actual_schema_refuses_missing_stale_credit_clock_and_limits(self):
        i, f = self.values(); c = launch.config_value(i, f)
        self.assertTrue(validate_config(c))
        for key in c:
            bad = copy.deepcopy(c); del bad[key]
            with self.assertRaises(ValueError): validate_config(bad)
        for edit in [lambda b: b['financial'].update(real_money_authorized=True),
                     lambda b: b['financial'].update(credit_checked_epoch=time.time() - 7201),
                     lambda b: b['financial'].update(Welcome_credit_remaining_DKK=10),
                     lambda b: b.update(review_deadline_epoch=b['review_deadline_epoch'] + 1),
                     lambda b: b['limits'].update(RSS_bytes=26_000_000_000),
                     lambda b: b['limits'].update(retention_end='2026-11-11T00:00:00+01:00')]:
            bad = copy.deepcopy(c); edit(bad)
            with self.assertRaises(ValueError): validate_config(bad)

    def test_final_rendered_host_mount_release_and_preinstall_freeze_are_independent(self):
        i, f = self.values(); mount = launch.mount_program(i, dict(name='e037-task-fixture'))
        compile(mount, 'real rendered new-device consumer', 'exec')
        self.assertNotIn('@@', mount); self.assertIn('512*1024**3', mount); self.assertIn('blkid', mount)
        code = launch.render_host(i, f, dict(name='e037-task-fixture'))
        compile(code, 'actual host producer', 'exec'); self.assertNotIn('@@', code)
        self.assertIn('from e037_source import freeze', code)
        self.assertNotIn('from e037_control import freeze', code)
        compile(launch.render_release(i, {}), 'atomic verified release', 'exec')
        # The host uses only the system standard library before installing the
        # owned wheel. Source admission must not import the numerical product.
        source = ast.parse((ROOT / 'scripts/e037_source.py').read_text())
        modules = [n.module or '' for n in ast.walk(source) if isinstance(n, ast.ImportFrom)]
        self.assertFalse(any(n.startswith('dl_binner') for n in modules))

    def test_new_disk_release_requires_exact_bytes_and_preserves_wrong_target(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); p = root / 'regenerable'; p.write_bytes(b'closed fixture')
            bad = dict(binding(p), sha256='0' * 64)
            with self.assertRaisesRegex(ValueError, 'identity'): release(p, bad, root / 'bad.json', {'source': 'fixture'})
            self.assertTrue(p.exists())
            release(p, binding(p), root / 'release.json', {'source': 'fixture'})
            self.assertFalse(p.exists()); self.assertTrue((root / 'release-absent.json').exists())

    def test_monitor_enforces_frozen_growth_without_historical_sixty_GiB_guard(self):
        # No filesystem or signal side effects are needed for source inspection:
        # sample delegates its actual cap to this task's validated configuration.
        import inspect
        source = inspect.getsource(DiskHistory.sample)
        self.assertIn("c['limits']['task_growth_bytes']", source)
        self.assertNotIn('60*1024', source)


if __name__ == '__main__': unittest.main()

"""Actual failed-status interpretation and non-executing historical metadata reader."""
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).absolute().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from e037_failure_inspection import failed_status,taxonomy_member_bindings


class FailureInspection(unittest.TestCase):
    def test_stale_guest_running_is_failure_when_actual_systemd_oom_is_delivered(self):
        parent=dict(systemd=dict(SERVICE_RESULT='oom-kill',EXIT_CODE='killed'),numeric_exit_code=None,systemd_reports_success=False)
        guest=dict(stage='full-reference-build',status='RUNNING')
        self.assertFalse(failed_status(dict(status='TERMINATED'),parent,guest)['scientific_success'])
        with self.assertRaises(ValueError):failed_status(dict(status='RUNNING'),parent,guest)
        parent.update(numeric_exit_code=0,systemd_reports_success=True)
        with self.assertRaises(ValueError):failed_status(dict(status='TERMINATED'),parent,guest)

    def test_actual_historical_constants_read_without_executing_calls(self):
        values=taxonomy_member_bindings(ROOT/'src/dl_binner/taxonomy/database.py')
        self.assertEqual([v['bytes']for v in values],[83820569,1776985])
        with tempfile.TemporaryDirectory()as directory:
            path=Path(directory)/'untrusted.py'
            path.write_text("TAXONOMY_MEMBERS=[__import__('os'), dict(bytes=1, sha256='x')]\n")
            with self.assertRaises(ValueError):taxonomy_member_bindings(path)


if __name__=='__main__':unittest.main()

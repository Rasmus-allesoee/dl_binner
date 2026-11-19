"""Exercise the actual resumable range reader against a local HTTP transport."""
from contextlib import contextmanager
import hashlib
import http.server
import io
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from e021_control_json import publish
from e038_ranges import LARGE, binding, download, fetch_range, guarded_wire, restore_probed

DATA = bytes(range(110))


@contextmanager
def publisher(*modes):
    """Serve native HTTP status, header, and early-body fixtures."""
    served = []

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            start, end = map(int, self.headers['Range'].removeprefix('bytes=').split('-'))
            mode = modes[len(served)] if len(served) < len(modes) else 'good'
            served.append((start, end))
            self.send_response(200 if mode == 'wrong_status' else 206)
            wrong_start = start + (mode == 'wrong_offset')
            self.send_header('Content-Range', f'bytes {wrong_start}-{end}/{len(DATA)}')
            self.send_header('Content-Length', end - start + 1 + (mode == 'wrong_length'))
            if mode == 'wrong_encoding':
                self.send_header('Content-Encoding', 'gzip')
            self.end_headers()
            self.wfile.write(DATA[start:end + 1 - (mode == 'early_eof')])

    with http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler) as server:
        thread = threading.Thread(target=server.serve_forever, kwargs={'poll_interval': .01})
        thread.start()
        try:
            spec = dict(url=f'http://127.0.0.1:{server.server_port}/fixture',
                        bytes=len(DATA), md5=hashlib.md5(DATA).hexdigest())
            yield spec, served
        finally:
            server.shutdown()
            thread.join()


class RangedRecovery(unittest.TestCase):
    def test_strict_range_protocol_and_limits(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            for mode, message in [('wrong_status', 'Expected 206'), ('wrong_offset', 'Content-Range'),
                                  ('wrong_length', 'Content-Length'), ('wrong_encoding', 'encoded')]:
                with publisher(mode) as (spec, _):
                    with self.assertRaisesRegex(ValueError, message):
                        fetch_range(spec, 5, 12, io.BytesIO(), time.time()+5, 0, path)
            with publisher() as (spec, requests):
                with self.assertRaises(TimeoutError):
                    fetch_range(spec, 0, 4, io.BytesIO(), time.time()-1, 0, path)
                with self.assertRaisesRegex(ValueError, 'device reserve'):
                    fetch_range(spec, 0, 4, io.BytesIO(), time.time()+5, 10**18, path)
                self.assertEqual(requests, [])
                target = io.BytesIO()
                proof = fetch_range(spec, 0, 4, target, time.time()+5, 0, path)
                self.assertEqual(target.getvalue(), DATA[:5])
                self.assertEqual(proof['sha256'], hashlib.sha256(DATA[:5]).hexdigest())

    def test_stopped_prefix_and_durable_resume_after_short_response(self):
        with (tempfile.TemporaryDirectory() as tmp, publisher('good', 'good', 'early_eof') as (spec, seen),
              patch('e038_ranges.RANGE', 16), patch('e038_ranges.OVERLAP', 5),
              patch('e038_ranges.time.sleep')):
            root = Path(tmp)
            old, target, journal = (root / n for n in ('old', 'new', 'journal'))
            old.write_bytes(DATA[:32])
            proof = download(spec, target, journal, time.time()+10, 0, prefix=old, maximum_ranges=2)
            self.assertEqual(proof['bytes'], 64)
            self.assertEqual(seen[:5], [(0, 4), (27, 36), (32, 47), (32, 47), (48, 63)])
            self.assertEqual(len(list(journal.glob('failed-*.json'))), 1)
            self.assertEqual(len(list(journal.glob('attempt-*.part'))), 1)
            receipt = target.with_name('new.download.json')
            self.assertFalse(receipt.exists())
            download(spec, target, journal, time.time()+10, 0)
            self.assertEqual(target.read_bytes(), DATA)
            self.assertEqual(old.read_bytes(), DATA[:32])
            self.assertTrue(receipt.is_file())
            self.assertEqual(seen[-3:], [(64, 79), (80, 95), (96, 109)])

    def test_corrupt_prefix_unsealed_tail_and_final_hash_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp, publisher() as (spec, seen):
            root = Path(tmp)
            old = root / 'old'
            old.write_bytes(b'x' * 32)
            with self.assertRaisesRegex(ValueError, 'publisher overlap'):
                download(spec, root/'bad', root/'bad-journal', time.time()+5, 0, prefix=old)
            self.assertEqual(old.read_bytes(), b'x' * 32)
            with patch('e038_ranges.RANGE', 16):
                download(spec, root/'new', root/'journal', time.time()+5, 0, maximum_ranges=1)
                (root/'new').write_bytes(b'x' + DATA[1:16])
                with self.assertRaisesRegex(ValueError, 'checksum differs'):
                    download(spec, root/'new', root/'journal', time.time()+5, 0)
                (root/'new').write_bytes(DATA[:17])
                with self.assertRaisesRegex(ValueError, 'Unsealed range tail'):
                    download(spec, root/'new', root/'journal', time.time()+5, 0)
            with self.assertRaisesRegex(ValueError, 'Final publisher MD5'):
                download(dict(spec, md5='0'*32), root/'foreign', root/'foreign-journal', time.time()+5, 0)
            self.assertFalse((root/'foreign.download.json').exists())

    def test_rate_forecast_tracks_slower_concurrent_file(self):
        rates = {'diff': dict(remaining=40, seconds=5, newly_committed=20),
                 'info': dict(remaining=60, seconds=6, newly_committed=15)}
        self.assertAlmostEqual(guarded_wire(rates), 28.8)

    def test_interrupted_append_reconciles_the_verified_staged_bytes(self):
        with (tempfile.TemporaryDirectory() as tmp, publisher() as (spec, seen),
              patch('e038_ranges.RANGE', 16)):
            root = Path(tmp)
            journal, target = root / 'journal', root / 'new'
            deadline = time.time() + 10
            download(spec, target, journal, deadline, 0, maximum_ranges=1)
            scratch = journal / 'attempt-000000000016-1.part'
            part = DATA[16:32]
            scratch.write_bytes(part)
            proof = dict(start=16, end=31, total=len(DATA), bytes=16,
                         sha256=hashlib.sha256(part).hexdigest())
            publish(dict(range=proof, scratch=scratch.name), journal / 'ready-000000000016.json')
            target.write_bytes(DATA[:16] + b'XXX')
            with self.assertRaisesRegex(ValueError, 'tail differs'):
                download(spec, target, journal, deadline, 0, maximum_ranges=0)
            self.assertTrue(scratch.is_file())
            target.write_bytes(DATA[:19])
            download(spec, target, journal, deadline, 0, maximum_ranges=0)
            self.assertEqual(target.read_bytes(), DATA[:32])
            self.assertEqual(seen, [(0, 15)])

    def test_verified_probe_copies_both_objects_without_new_requests(self):
        with (tempfile.TemporaryDirectory() as tmp, publisher() as (spec, seen),
              patch('e038_ranges.RANGE', 16)):
            root = Path(tmp)
            old = root / 'old' / 'reference' / 'publisher'
            old.mkdir(parents=True)
            new = root / 'new'
            new.mkdir()
            now = time.time() + 10
            receipts, measured = {}, {}
            for name in LARGE:
                journal = old / (name + '.ranges')
                measured[name] = download(spec, old / name, journal, now, 0, maximum_ranges=2)
                receipts[name] = {p.name: binding(p) for p in journal.glob('*.json')}
            schedule = old.parent / 'range-schedule.json'
            publish(dict(status='REFUSED', measured=measured), schedule)
            bound = dict(schedule=binding(schedule), range_receipts=receipts)
            self.assertEqual(restore_probed(old.parents[1], new, dict.fromkeys(LARGE,spec),
                                           now, 0, bound), measured)
            self.assertEqual(len(seen), 4)
            self.assertTrue(all((new / name).read_bytes() == DATA[:32] for name in LARGE))


if __name__ == '__main__':
    unittest.main()

"""Real tiny HTTP transfer/checksum/resume refusal, with mocked free-space only."""
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).absolute().parents[1] / 'scripts'))
from e037_reference import download


class Acquisition(unittest.TestCase):
    def test_actual_http_bytes_hashes_verified_reuse_and_no_recopy_on_drift(self):
        data = b'owned tiny public-source transport fixture\n' * 100
        class Handler(BaseHTTPRequestHandler):
            requests = 0
            def do_GET(self):
                type(self).requests += 1
                self.send_response(200); self.send_header('Content-Length', str(len(data))); self.end_headers(); self.wfile.write(data)
            def log_message(self, *_): pass
        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        worker = threading.Thread(target=server.serve_forever, daemon=True); worker.start()
        try:
            url = 'http://127.0.0.1:' + str(server.server_port) + '/fixture'
            with tempfile.TemporaryDirectory() as directory, patch('e037_reference.shutil.disk_usage', return_value=SimpleNamespace(free=30 * 1024 ** 3)):
                p = Path(directory) / 'source'
                proof = download(url, p, len(data), hashlib.md5(data).hexdigest(), hashlib.sha256(data).hexdigest())
                self.assertEqual(proof['status'], 'PASS'); self.assertEqual(p.read_bytes(), data)
                self.assertEqual(download(url, p, len(data), hashlib.md5(data).hexdigest()), proof)
                self.assertEqual(Handler.requests, 1)
                p.write_bytes(b'corrupt')
                with self.assertRaisesRegex(ValueError, 'differs'): download(url, p, len(data))
                self.assertEqual(Handler.requests, 1)
                failed = Path(directory) / 'failed-source'
                with self.assertRaisesRegex(ValueError, 'checksum'): download(url, failed, len(data), '0' * 32)
                self.assertEqual(failed.read_bytes(), data)
                self.assertFalse(failed.with_name(failed.name + '.receipt.json').exists())
                with self.assertRaisesRegex(ValueError, 'Unsealed'): download(url, failed, len(data))
                self.assertEqual(Handler.requests, 2)
        finally: server.shutdown(); server.server_close(); worker.join(timeout=2)


if __name__ == '__main__': unittest.main()

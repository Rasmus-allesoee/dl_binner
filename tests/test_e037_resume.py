"""Actual stopped-prefix range resume, preservation and original-clock contracts."""
import copy
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).absolute().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from e037_reference import resume_download
from e037_resume import recovery_shape, ORIGINAL, ORIGINAL_SOURCE, DISK, DISK_ID, host, release
from e024_coverage import binding


class Recovery(unittest.TestCase):
    def test_real_HTTP_range_resumes_into_new_file_and_preserves_prefix(self):
        data = b'whole independent reference fixture\n' * 100
        prefix_length = 1007
        class Handler(BaseHTTPRequestHandler):
            calls = []
            def do_GET(self):
                request = self.headers.get('Range'); type(self).calls.append(request)
                self.send_response(206); self.send_header('Content-Range', f'bytes {prefix_length}-{len(data)-1}/{len(data)}')
                self.send_header('Content-Length', str(len(data)-prefix_length)); self.end_headers(); self.wfile.write(data[prefix_length:])
            def log_message(self, *_): pass
        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler); worker = threading.Thread(target=server.serve_forever, daemon=True); worker.start()
        try:
            url = 'http://127.0.0.1:' + str(server.server_port) + '/reference'
            with tempfile.TemporaryDirectory() as directory, patch('e037_reference.shutil.disk_usage', return_value=SimpleNamespace(free=30*1024**3)):
                root = Path(directory); p = root/'failed-prefix'; p.write_bytes(data[:prefix_length]); original = binding(p)
                record = root/'prefix.json'; record.write_text(json.dumps(dict(kind='E037 verified stopped-source prefix',url=url,binding=original)))
                proof = resume_download(url,root/'whole',len(data),hashlib.md5(data).hexdigest(),p,record,hashlib.sha256(data).hexdigest())
                self.assertEqual((root/'whole').read_bytes(),data); self.assertEqual(binding(p),original)
                self.assertTrue(proof['original_prefix_preserved']); self.assertEqual(Handler.calls,['bytes='+str(prefix_length)+'-'])
                with self.assertRaises(ValueError):
                    resume_download(url,root/'whole',len(data),hashlib.md5(data).hexdigest(),p,record,'0'*64)
                self.assertEqual(len(Handler.calls),1)
                p.write_bytes(b'changed')
                with self.assertRaisesRegex(ValueError,'prefix differs'):
                    resume_download(url,root/'refused',len(data),hashlib.md5(data).hexdigest(),p,record)
                self.assertEqual(len(Handler.calls),1)
        finally: server.shutdown(); server.server_close(); worker.join(timeout=2)

    def config(self):
        start=1794670128.532; current=start+3600
        return dict(root='/srv/dl_binner/experiments/e037/recover-fixture',source_commit='b'*40,operations_source='b'*40,
            repo='/srv/dl_binner/repo',user='rasmus_allesoee_gmail_com',service_name='e037-recover-fixture',
            task_filesystem=ORIGINAL+'/task',vm_start_epoch=start,review_deadline_epoch=start+72*3600,
            provider_deadline_epoch=start+72.25*3600-120,
            recovery=dict(original_root=ORIGINAL,original_source=ORIGINAL_SOURCE,original_config=dict(bytes=6400,sha256='a'*64),
              original_vm_start_epoch=start,original_deadline_epoch=start+72*3600,original_provider_deadline_epoch=start+72.25*3600,
              task_disk_name=DISK,task_disk_id=DISK_ID,current_vm_start_epoch=current,provider_seconds=int(71.25*3600-120)))

    def test_original_clock_and_disk_are_not_reset_or_replaced(self):
        c=self.config();self.assertTrue(recovery_shape(c))
        for edit in [lambda b:b.update(vm_start_epoch=b['vm_start_epoch']+1),
                     lambda b:b.update(review_deadline_epoch=b['review_deadline_epoch']+1),
                     lambda b:b['recovery'].update(task_disk_id='0'),
                     lambda b:b.update(provider_deadline_epoch=b['recovery']['original_provider_deadline_epoch']+1)]:
            bad=copy.deepcopy(c);edit(bad)
            with self.assertRaises(ValueError):recovery_shape(bad)

    def test_actual_resume_host_and_release_are_fully_rendered_without_format(self):
        c=self.config();i=dict(repo=c['repo'],root=c['root'],source=c['source_commit'],user=c['user'],setup_timer='e037-fixture-setup')
        program=host(i,c);compile(program,'actual recovery host','exec');self.assertNotIn('@@',program);self.assertNotIn('mkfs',program)
        rendered=release(i,c,{});compile(rendered,'actual remaining-clock release','exec');self.assertNotIn('@@',rendered)

    def test_actual_schedule_reader_separates_attempt_journal_from_retained_task(self):
        sys.path.insert(0,str(ROOT/'src'))
        from e037_native import preliminary
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);journal=root/'new-attempt';task=root/'old-task';journal.mkdir()
            for community in ['E009','oral']:
                folder=task/'pilot'/community;folder.mkdir(parents=True)
                (folder/'completed.json').write_text(json.dumps(dict(status='PASS_NATIVE_FULL_DATABASE_PILOT',forecast_full_classification_seconds=1)))
            (task/'full-tree-probe').mkdir();(task/'full-tree-probe/completed.json').write_text(json.dumps(dict(mean_update_seconds=0.001)))
            (journal/'gates').mkdir()
            (journal/'config.json').write_text(json.dumps(dict(task_filesystem=str(task),review_deadline_epoch=time.time()+70*3600)))
            (journal/'plan.json').write_text('{}')
            result=preliminary(journal/'plan.json')
            self.assertEqual(result['status'],'PASS');self.assertTrue((journal/'gates/preclassification-schedule.json').exists())
            self.assertFalse((journal/'task').exists())


if __name__=='__main__':unittest.main()

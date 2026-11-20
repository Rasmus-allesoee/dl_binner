"""Exercise E039's prospective price, release and native argv contracts."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).absolute().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import e039_launch as launch
import e039_phase as phase
from e024_coverage import binding, write
from e039_semibin import axes, argv


class E039ContractTests(unittest.TestCase):
    """Inputs and exact release must be complete before the paid consumer."""

    def test_frozen_reference_argv_and_sort_order(self):
        p=argv('/native/SemiBin2','/new/reference')
        bam=p[p.index('--input-bam')+1:p.index('--output')]
        self.assertEqual(len(bam),10)
        self.assertTrue(bam[0].endswith('sample_0000.sorted.bam'))
        self.assertTrue(bam[-1].endswith('sample_0017.sorted.bam'))
        self.assertIn('--write-pre-reclustering-bins',p)
        self.assertEqual(axes('@HD\tSO:coordinate\n@SQ\tSN:opaque\tLN:2192'),[('opaque',2192)])
        with self.assertRaisesRegex(ValueError,'Coordinate-sorted'):
            axes('@HD\tSO:queryname\n@SQ\tSN:opaque\tLN:2192')

    def test_actual_render_and_release(self):
        now=phase.REVIEW_END-86400
        f=dict(status='PASS_E039_CREDIT_ONLY',observed_epoch=now,billing_epoch=now,ceiling_USD=2.,
               new_upper_USD=1.1,delayed_reserve_USD=35,protected_storage_USD=18.,credit_remaining_USD=100,
               real_money_authorized=False,review_end_epoch=phase.REVIEW_END,tail_end_epoch=phase.TAIL_END,
               credit_expires_epoch=phase.TAIL_END+86400)
        cfg=launch.config('d'*40,'reassign-fixture',f,now)
        with mock.patch.object(phase,'ROOT',Path(launch.REPO)):
            phase.validate(cfg,now)
            with self.assertRaisesRegex(ValueError,'credit'):
                phase.validate({**cfg,'financial':{**f,'credit_remaining_USD':54}},now)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            w=root/'wheel.whl';w.write_text('native fixture')
            compile(launch.host_code(cfg,w),'host-fixture','exec')
            compile(launch.release_code(cfg,dict(status='RUNNING')),'release-fixture','exec')
            cfg['root']=str(root)
            p=root/'settings.json';write(p,cfg)
            (root/'logs').mkdir()
            s=root/'logs/supervision.json';write(s,dict(process=1))
            proc=dict(pid=1,start_ticks=5,command_sha256='x'*64)
            watch=dict(boot_id='actual-boot',expected_process=proc,observed_process=proc,decision='workflow alive')
            r=dict(config=binding(p),process=proc,boot_id='actual-boot',source=cfg['source_commit'],
                   provider_action='STOP',provider_status='RUNNING',provider_deadline_epoch=cfg['provider_deadline_epoch'],
                   supervision=binding(s))
            phase.release_proof(cfg,p,r,watch,proc,'actual-boot')
            with self.assertRaisesRegex(ValueError,'does not bind'):
                phase.release_proof(cfg,p,r,watch,proc,'other-boot')


if __name__=='__main__':
    unittest.main()

"""Actual retained-cache/native repair and complete renewed producer contracts."""
import copy
import json
from pathlib import Path
import shutil
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).absolute().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from e024_coverage import binding
import e037_continue as producer
from e037_compiler import finish, NATIVE, verify_old
from e037_phase import validate_config


class CompilerRecovery(unittest.TestCase):
    def config(self):
        old=json.loads((ROOT/'artifacts/e037-native-taxonomy/compiler-20261118/original-config.json').read_text())
        n=time.time();f=dict(real_money_authorized=False,coverage_status='PASS_FOR_SPECIFIED_ORDINARY_FIRST_PARTY_PRODUCTS_ONLY',
            ceiling_USD=60,estimated_complete_gross_USD=56,credit_checked_epoch=n,checked_epoch=n,
            storage_valid_until_epoch=1795647600,credit_valid_until_epoch=1799794800,
            Welcome_credit_remaining_DKK=1457.96,DKK_per_USD=6.71225,reserve_USD=35,original_preservation_remaining_USD=10)
        i=dict(source='a'*40,repo=old['repo'],phase='compiler-fixture',root='/srv/dl_binner/experiments/e037/compiler-fixture',
            user=old['user'],service_name='e037-compiler-fixture',setup_timer='e037-compiler-setup-fixture',
            archive_prefix='gs://dl-binner-archive-167650584170/e037/compiler-fixture/',vm_start_epoch=n,provider_seconds=int(json.loads((producer.EXP/'compiler-clock.json').read_text())['provider_upper_epoch']-n-120))
        return i,producer.config_value(i,f,old)

    def test_complete_renewed_schema_and_failure_refusals(self):
        i,c=self.config();self.assertTrue(validate_config(c));self.assertEqual(c['limits']['RSS_bytes'],52_000_000_000)
        for edit in [lambda b:b['compiler_recovery'].update(task_disk_id='other'),
                     lambda b:b['compiler_recovery'].update(original_config={'bytes':0,'sha256':'0'*64}),
                     lambda b:b.update(review_deadline_epoch=b['review_deadline_epoch']+1),
                     lambda b:b['financial'].update(credit_checked_epoch=time.time()-7201),
                     lambda b:b['limits'].update(threads=8),lambda b:b['financial'].update(real_money_authorized=True)]:
            bad=copy.deepcopy(c);edit(bad)
            with self.assertRaises(ValueError):validate_config(bad)
        for key in c:
            bad=copy.deepcopy(c);del bad[key]
            with self.assertRaises((ValueError,KeyError)):validate_config(bad)

    def test_rendered_actual_host_mounts_existing_without_format_or_new_fit(self):
        i,c=self.config();code=producer.host(i,c);compile(code,'actual host','exec')
        self.assertNotIn('@@',code);self.assertNotIn('mkfs',code);self.assertNotIn("'--bind'",code)
        self.assertIn('PASS_ACTUAL_CANONICAL_MOUNT_LINK',code)
        self.assertEqual(c['task_filesystem'],producer.ORIGINAL+'/task/continuations/'+i['phase'])
        self.assertIn("from e037_continue import expected_plan",code)
        release=producer.release(i,{})
        self.assertIn("c['compiler_recovery']['current_vm_start_epoch']",release)
        self.assertIn("c['compiler_recovery']['provider_seconds']",release)
        r=producer.reuse_config(c);self.assertEqual(r['task_filesystem'],producer.ORIGINAL+'/task')

    def test_restart_keeps_common_clock_and_probe_remains_inspectable(self):
        i,c=self.config();old=json.loads((ROOT/'artifacts/e037-native-taxonomy/compiler-20261118/original-config.json').read_text())
        i['vm_start_epoch']+=300;i['provider_seconds']-=300
        later=producer.config_value(i,c['financial'],old)
        self.assertEqual(later['vm_start_epoch'],c['vm_start_epoch'])
        self.assertEqual(later['review_deadline_epoch'],c['review_deadline_epoch'])
        self.assertEqual(later['provider_deadline_epoch'],c['provider_deadline_epoch'])
        self.assertTrue(validate_config(later))
        import inspect,e037_oom_probe
        source=inspect.getsource(e037_oom_probe.qualify)
        self.assertIn("'--property=RemainAfterExit=yes'",source)
        self.assertNotIn("'--wait'",source)
        self.assertIn("'LoadState=loaded'",source)
        self.assertIn("'oom-probe.service'",source.replace("'-oom-probe.service'","'oom-probe.service'"))

    def test_original_scientific_plan_is_preserved_except_outputs_and_authorized_schedule(self):
        _,c=self.config();actual=ROOT/'artifacts/e037-native-taxonomy/inspection-20261115/restored/evidence/first-controlled-attempt/science-plan.json'
        original_path=producer.ORIGINAL
        with patch.object(producer,'ORIGINAL',str(actual.parent)):
            # The validator remains independently exercised above; only substitute
            # the retained file location for this pure transformation fixture.
            with patch.object(producer,'validate_recovery',return_value=True):p=producer.expected_plan(c)
        old=json.loads(actual.read_text());self.assertEqual(p['baseline_cache'],old['baseline_cache'])
        for u,e in old['units'].items():
            self.assertEqual({k:v for k,v in p['units'][u].items()if k!='annotations'},
                             {k:v for k,v in e.items()if k!='annotations'})
        self.assertEqual(p['python'],old['python']);self.assertNotEqual(p['work'],old['work'])

    def test_native_complete_recovery_uses_only_eight_parts_and_preserves_failed_namespace(self):
        original=ROOT/'artifacts/e037-native-taxonomy/preparation/tiny-r4/reference-lifecycle/serial'
        binary=ROOT/'artifacts/e035-confidence-taxonomy/preparation/mmseqs/mmseqs'
        if not original.exists()or not binary.exists():self.skipTest('Actual pinned Mac native fixture absent')
        with tempfile.TemporaryDirectory()as directory:
            root=Path(directory);old=root/'failed';shutil.copytree(original,old)
            expected=json.loads((old/'database.json').read_text())['files']
            (old/'target_mapping').write_bytes(b'')
            conversion=json.loads((old/'conversion-admission.json').read_text())
            from dl_binner.taxonomy.tree import Tree
            lock=dict(metadata={n:binding(old/n)for n in ['conversion-admission.json','createdb-member-admission.json','createdb.exit.json','release-fasta.json']},
                proteins=conversion['proteins'],genomes=conversion['genomes'],tree_nodes=len(Tree.load(old/'tree.json').nodes),taxonomy=[])
            verify_old(old,lock)
            result=finish(binary,old,root/'repaired',lock,0,engineering=True)
            self.assertEqual(result['status'],'PASS');self.assertFalse(result['repeated_acquisition_conversion_createdb'])
            self.assertEqual((old/'target_mapping').read_bytes(),b'')
            for n,b in expected.items():self.assertEqual(binding(root/'repaired'/n),b)
            after=json.loads((root/'repaired/database.json').read_text())['files']
            self.assertEqual(set(after),set(expected));self.assertEqual(set(NATIVE),set(json.loads((old/'createdb-member-admission.json').read_text())['target']))
            with self.assertRaisesRegex(ValueError,'Fresh'):finish(binary,old,root/'repaired',lock,0,True)
            (old/'target.index').write_bytes(b'corrupt')
            with self.assertRaisesRegex(ValueError,'differs'):verify_old(old,lock)


if __name__=='__main__':unittest.main()

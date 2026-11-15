"""Actual sparse failure metadata/archive readers and original-scope contracts."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).absolute().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from e037_failure_collection import select_database, validate_config, ORIGINAL, FAILED, SOURCE


class FailureCollection(unittest.TestCase):
    def test_actual_database_metadata_and_partial_bulk_are_distinct(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for n in ['tree.json', 'members.jsonl', 'createdb.log', 'version.exit.json',
                      'proteins.faa', 'mapping.tsv', 'reference-sources.tsv', 'target.index',
                      'dump/nodes.dmp', 'tmp/partial']:
                p = root / n; p.parent.mkdir(exist_ok=True); p.write_text('fixture\n')
            selected, bulk = select_database(root)
            self.assertEqual({str(p.relative_to(root)) for p in selected},
                             {'tree.json', 'members.jsonl', 'createdb.log', 'version.exit.json', 'dump/nodes.dmp'})
            self.assertEqual({r['path'] for r in bulk},
                             {'proteins.faa', 'mapping.tsv', 'reference-sources.tsv', 'target.index', 'tmp/partial'})
            (root / 'unexpected-science.json').write_text('{}')
            with self.assertRaisesRegex(ValueError, 'Unclassified'):
                select_database(root)

    def config(self):
        start = 1794670128.532; now = start + 86400
        return dict(root='/srv/dl_binner/experiments/e037/collection-fixture',
            repo='/srv/dl_binner/repo', task=ORIGINAL + '/task', failed=FAILED,
            failed_service='e037-recover-20261114T162148Z-08e7305', failed_config={}, failed_parent_exit={},
            source_commit=SOURCE, archive_prefix='gs://dl-binner-archive-167650584170/e037/collection-fixture',
            vm_start_epoch=now, original_vm_start_epoch=start, original_deadline_epoch=start+72*3600,
            original_provider_deadline_epoch=start+72.25*3600, provider_stop_seconds=2700,
            helper_bindings={'e037_failure_collection.py': {}, 'e037_failure_arm.py': {}}, service_name='e037-collection-fixture', financial=dict(
                status='PASS_CREDIT_ONLY_COLLECTION_WITHIN_ORIGINAL_SCOPE', checked_epoch=now,
                collection_upper_USD=1, complete_scoped_upper_USD=20, real_money=False,
                retention_extended=False, remaining_DKK=1509.01, DKK_per_USD=6.71225,
                reserve_USD=35, original_preservation_remaining_USD=7.1)), now

    def test_complete_config_refuses_clock_source_cost_and_scope_changes(self):
        c, now = self.config(); self.assertTrue(validate_config(c, now))
        for change in [lambda b: b.update(original_vm_start_epoch=now),
                       lambda b: b.update(provider_stop_seconds=3600),
                       lambda b: b.update(source_commit='0'*40),
                       lambda b: b.update(task='/other'),
                       lambda b: b['financial'].update(real_money=True),
                       lambda b: b['financial'].update(checked_epoch=now-7201),
                       lambda b: b['financial'].update(collection_upper_USD=2),
                       lambda b: b['financial'].update(retention_extended=True)]:
            bad = copy.deepcopy(c); change(bad)
            with self.assertRaises(ValueError): validate_config(bad, now)
        for name in c:
            bad = copy.deepcopy(c); del bad[name]
            with self.assertRaises((ValueError, KeyError)): validate_config(bad, now)

    def test_real_compact_pack_reader_and_alias_bytes(self):
        import e033_collect as collector
        from e024_coverage import binding
        old = collector.CAP, collector.LOGICAL
        try:
            collector.CAP, collector.LOGICAL = 512*1024**2, 1024**3
            with tempfile.TemporaryDirectory() as directory:
                root = Path(directory); work = root/'work'; evidence = root/'evidence'; work.mkdir(); evidence.mkdir()
                (work/'scientific-state.json').write_text(json.dumps(dict(status='NOT_ASSESSED', community_fit=False)))
                (evidence/'createdb.log').write_bytes(b'real tiny native failure journal\n')
                (work/'copy.log').write_bytes((evidence/'createdb.log').read_bytes())
                proof = collector.pack(work, evidence, root/'return')
                checked = collector.verify(root/'return/e033-evidence.tar.gz', binding(root/'return/e033-evidence.tar.gz'))
                self.assertTrue(checked['every_member_verified']); self.assertEqual(proof['archive'], checked['archive'])
        finally: collector.CAP, collector.LOGICAL = old


if __name__ == '__main__': unittest.main()

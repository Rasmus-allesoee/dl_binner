"""Exact native mode-0 mapping equivalence and atomic malformed-input refusal."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).absolute().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from e024_coverage import binding
from e037_ordered_taxonomy_mapping import ordered_join


class OrderedMapping(unittest.TestCase):
    def fixture(self, root):
        mapping = root/'mapping.tsv'; lookup = root/'target.lookup'
        mapping.write_bytes(b'r0000000000\t2\nr0000000001\t2\nr0000000002\t19\n')
        lookup.write_bytes(b'0\tr0000000000\t0\n1\tr0000000001\t0\n2\tr0000000002\t0\n')
        return mapping, lookup

    def test_real_awk_join_is_byte_identical_and_publish_is_exclusive(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); m,l = self.fixture(root)
            old = subprocess.check_output(['awk', 'NR == FNR { f[$1] = $2; next } $2 in f { print $1"\t"f[$2] }', str(m), str(l)])
            value = ordered_join(m,l,root/'target_mapping',root/'mapping-admission.json',binding(m),binding(l),3,0)
            self.assertEqual((root/'target_mapping').read_bytes(),old)
            self.assertEqual(value['output'],binding(root/'target_mapping'))
            with self.assertRaisesRegex(ValueError,'Fresh'):
                ordered_join(m,l,root/'target_mapping',root/'other.json',binding(m),binding(l),3,0)
            self.assertEqual((root/'target_mapping').read_bytes(),old)

    def test_malformed_partial_never_becomes_native_ready(self):
        for treatment in ['reordered','duplicate','truncated','foreign_source','unknown_taxon','wrong_hash','wrong_count','oversized']:
            with self.subTest(treatment=treatment), tempfile.TemporaryDirectory() as directory:
                root=Path(directory);m,l=self.fixture(root);mb,lb=binding(m),binding(l);count=3
                if treatment=='reordered':l.write_bytes(b'1\tr0000000001\t0\n0\tr0000000000\t0\n2\tr0000000002\t0\n')
                elif treatment=='duplicate':l.write_bytes(l.read_bytes().replace(b'1\tr0000000001',b'0\tr0000000000'))
                elif treatment=='truncated':m.write_bytes(m.read_bytes().splitlines(keepends=True)[0])
                elif treatment=='foreign_source':l.write_bytes(l.read_bytes().replace(b'\t0\n',b'\t1\n'))
                elif treatment=='unknown_taxon':m.write_bytes(m.read_bytes().replace(b'\t19\n',b'\t0\n'))
                elif treatment=='wrong_hash':mb=dict(mb,sha256='0'*64)
                elif treatment=='wrong_count':count=4
                else:m.write_bytes(b'r0000000000\t'+b'1'*4096+b'\n')
                with self.assertRaises(ValueError):ordered_join(m,l,root/'target_mapping',root/'proof.json',mb,lb,count,0)
                self.assertFalse((root/'target_mapping').exists());self.assertFalse((root/'proof.json').exists())

    def test_empty_native_partial_is_not_accepted_or_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);m,l=self.fixture(root);(root/'target_mapping').write_bytes(b'')
            with self.assertRaisesRegex(ValueError,'Fresh'):
                ordered_join(m,l,root/'target_mapping',root/'proof.json',binding(m),binding(l),3,0)
            self.assertEqual((root/'target_mapping').read_bytes(),b'');self.assertFalse((root/'proof.json').exists())

    def test_preserved_real_tiny_native_database_has_identical_mapping_and_taxonomy(self):
        original=ROOT/'artifacts/e037-native-taxonomy/preparation/tiny-r4/reference-lifecycle/preserved'
        binary=ROOT/'artifacts/e035-confidence-taxonomy/preparation/mmseqs/mmseqs'
        if not original.exists() or not binary.exists():self.skipTest('Pinned actual Mac native tiny fixture unavailable')
        reference=json.loads((ROOT/'experiments/E035-confidence-taxonomy/reference-lock.json').read_text())['macOS_archive']
        self.assertEqual(binding(binary),dict(bytes=reference['binary_bytes'],sha256=reference['binary_sha256']))
        original_files=json.loads((original/'database.json').read_text())['files']
        self.assertTrue(all(binding(original/n)==b for n,b in original_files.items()))
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            for f in original.iterdir():
                if f.is_file() and f.name.startswith('target') and f.name not in {'target_mapping','target_taxonomy'}:
                    shutil.copyfile(f,root/f.name)
            m=original/'mapping.tsv';l=root/'target.lookup'
            with m.open('rb') as source: rows=sum(1 for _ in source)
            ordered_join(m,l,root/'target_mapping',root/'mapping-admission.json',binding(m),binding(l),rows,0)
            argv=[str(binary),'createtaxdb',str(root/'target'),str(root/'tmp'),'--ncbi-tax-dump',str(original/'dump'),'--tax-mapping-file',str(m),'--threads','4']
            p=subprocess.run(argv,capture_output=True,text=True,timeout=30)
            self.assertEqual(p.returncode,0,p.stdout+p.stderr)
            before={f.name:binding(f)for f in original.iterdir()if f.is_file()and f.name.startswith('target')}
            after={f.name:binding(f)for f in root.iterdir()if f.is_file()and f.name.startswith('target')}
            self.assertEqual(before,after)


if __name__ == '__main__':unittest.main()

"""Targeted regressions for source coordinates and the native PAF ambiguity counter."""

import hashlib
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch

from ani import ReceivingArchive
from mask import intervals, worker_windows
from review import alignments
from screen import ARCHIVES, CATALOGS, reference_rows
from shared_loci import indistinguishable_tiles, reverse_axes


class ScreeningTests(unittest.TestCase):
    def test_ambiguous_paf_columns_are_not_discarded(self):
        q = {'Q':{'bp':500}}
        t = {'T':{'bp':500}}
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)/'fixture.paf'
            row = 'Q\t500\t0\t500\t+\tT\t500\t0\t500\t499\t499\t60\tNM:i:1\tnn:i:1\tcg:Z:499=1X\n'
            p.write_text(row)
            self.assertEqual(next(alignments(p,q,t))[-2:],(499,500))
            p.write_text(row.replace('nn:i:1','nn:i:0'))
            with self.assertRaises(ValueError):
                next(alignments(p,q,t))

    def test_masks_union_overlap_half_open_and_window_end(self):
        self.assertEqual(intervals([(0,100),(40,220),(2500,2600)],3600), [[220,2500],[2600,3600]])
        self.assertEqual(list(worker_windows([[220,2500],[2600,3600]])),
                         [(220,720),(1744,2500),(2600,3100)])
        with self.assertRaises(ValueError):
            intervals([(0,12)],11)

    def test_tiles_account_for_indels_and_cross_boundary_edits(self):
        query, found = indistinguishable_tiles(0,512,'127=2X126=1D1=3I255=')
        self.assertEqual(query, 514)
        self.assertEqual(found,{0,1,3})
        with self.assertRaises(ValueError):
            indistinguishable_tiles(0,512,'512M')

    def test_reverse_strand_alignments_project_to_forward_probe_coordinates(self):
        cigar = '127=2X126=1D1=3I255='
        self.assertEqual(reverse_axes(cigar,'-'),'255=3D1=1I126=2X127=')
        consumed, tiles = indistinguishable_tiles(1000,1514,reverse_axes(cigar,'-'))
        self.assertEqual(consumed,512)
        self.assertEqual(tiles,{8,10})

    def test_growing_stream_checks_transport_exit_and_exact_end(self):
        with tempfile.TemporaryDirectory() as folder:
            end = Path(folder)/'exit'
            end.write_text('0\n')
            raw = ReceivingArchive(io.BytesIO(b'abcd'),end,4)
            self.assertEqual(raw.read(2),b'ab')
            self.assertEqual(raw.read(4),b'cd')
            self.assertEqual(raw.read(1),b'')
            with self.assertRaises(ValueError):
                ReceivingArchive(io.BytesIO(b'abcde'),end,4).read(4)
            with self.assertRaises(ValueError):
                ReceivingArchive(io.BytesIO(b'abc'),end,4).read(4)
            end.write_text('18\n')
            with self.assertRaises(ValueError):
                ReceivingArchive(io.BytesIO(b'abcd'),end,4).read(4)

    def test_archive_stream_requires_whole_sha_and_complete_axis(self):
        data = b'>chr\nACGT\n'
        raw = io.BytesIO()
        with tarfile.open(fileobj=raw, mode='w:gz') as archive:
            entry = tarfile.TarInfo('sources/ref.fna')
            entry.size = len(data)
            archive.addfile(entry,io.BytesIO(data))
        body = raw.getvalue()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'catalog.json'
            path.write_text(json.dumps([dict(record='chr', source='ref.fna', bp=4, genomes=['g'],
                                             sha256=hashlib.sha256(b'ACGT').hexdigest())]))
            with patch.dict(CATALOGS,{'Oral':path}):
                with patch.dict(ARCHIVES,{'Oral':(None,len(body),hashlib.sha256(body).hexdigest())}):
                    self.assertEqual(list(reference_rows('Oral',None,io.BytesIO(body))),
                                     [('ref.fna','chr',['g'],b'ACGT')])
                with patch.dict(ARCHIVES,{'Oral':(None,len(body),'0'*64)}):
                    with self.assertRaises(ValueError):
                        list(reference_rows('Oral',None,io.BytesIO(body)))

    def test_e009_checks_raw_member_bytes_even_when_normalized_dna_matches(self):
        data = b'>chr\nacgt\n'
        raw = io.BytesIO()
        with tarfile.open(fileobj=raw,mode='w:gz') as archive:
            entry = tarfile.TarInfo('sources/ref.fna')
            entry.size = len(data)
            archive.addfile(entry,io.BytesIO(data))
        body = raw.getvalue()
        def sha(b):
            return hashlib.sha256(b).hexdigest()
        row = dict(name='ref.fna',file=dict(bytes=len(data),sha256=sha(data)),
                   replicons=[dict(replicon_id='chr',length=4,DNA_sha256=sha(b'ACGT'))])
        with tempfile.TemporaryDirectory() as folder:
            catalog = Path(folder)/'catalog.json'
            with patch.dict(CATALOGS,E009=catalog), patch.dict(ARCHIVES,E009=(None,len(body),sha(body))):
                catalog.write_text(json.dumps(dict(files=[row])))
                self.assertEqual(list(reference_rows('E009',None,io.BytesIO(body))),
                                 [('ref.fna','chr',['ref.fna'],b'ACGT')])
                row['file']['sha256'] = sha(data.upper())
                catalog.write_text(json.dumps(dict(files=[row])))
                with self.assertRaisesRegex(ValueError,'source member hash differs'):
                    list(reference_rows('E009',None,io.BytesIO(body)))


if __name__ == '__main__':
    unittest.main()

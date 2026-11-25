"""Measure whole-genome ANI across the complete, byte-verified reference archive."""

import argparse
from collections import Counter
from contextlib import ExitStack
import csv
from itertools import groupby
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from time import monotonic, sleep

from metadata import binding, write_json
from screen import ARCHIVES, CATALOGS, REPO, reference_rows

PARAMETERS = ['--no-learned-ani','-s','80','--min-af','10','-t','4']
CHUNK_BP = 160_000_000
HOST = 'T2T_mitochondrion.fna'
HOST_CHUNK = 16_000_000
E009_CATALOG_SHA256 = 'e93d25c3028a596b36828fb0b01c5545a8ed462612718696cdb596a85e810cca'


class ReceivingArchive:
    """Read a single growing transfer file, waiting for bytes or the actual curl exit."""

    def __init__(self, raw, exit_file, expected_bytes):
        self.raw = raw
        self.exit_file = exit_file
        self.expected_bytes = expected_bytes

    def read(self, size):
        end = min(self.raw.tell()+size, self.expected_bytes)
        data = bytearray()
        while self.raw.tell() < end:
            chunk = self.raw.read(end-self.raw.tell())
            if chunk:
                data.extend(chunk)
                continue
            if self.exit_file.exists():
                status = self.exit_file.read_text().strip()
                if status:
                    raise ValueError(f'E009 transfer exited {status} before remaining archive bytes arrived')
            sleep(.25)
        if self.raw.tell() == self.expected_bytes:
            while not self.exit_file.exists() or not (status := self.exit_file.read_text().strip()):
                sleep(.25)
            if status != '0' or self.raw.read(1):
                raise ValueError('E009 transfer failed or exceeded its exact locked size')
        return bytes(data)


def run(root, binary, name, external=None, transfer_exit=None):
    """Use a fixed 33-isolate index and discard each query batch after verifying its output."""
    start = monotonic()
    if subprocess.check_output([binary,'--version'],text=True).strip() != 'skani 0.4.0':
        raise ValueError('Expected the pinned native skani version')
    rel, size, sha = ARCHIVES[name]
    catalog = binding(REPO/CATALOGS[name])
    if name == 'E009' and (catalog['sha256'] != E009_CATALOG_SHA256
                           or external is None or (transfer_exit is None and external.stat().st_size != size)):
        raise ValueError('E009 requires the original full-length archive and locked catalog')
    archive = external if name == 'E009' else REPO/rel
    out = root/f'ani-{name}'
    out.mkdir()
    index_file = root/'screen-index/index.json'
    axis = json.loads(index_file.read_text())['axis']
    targets = Counter()
    for row in axis.values():
        targets[row['assembly']] += row['bp']
    source_paths = sorted((root/'isolates'/a/'chromosomes.fna').resolve() for a in targets)
    paths = out/'panel-input.txt'
    with paths.open('x') as stream:
        stream.write('\n'.join(map(str,source_paths))+'\n')
    build = [str(binary),'sketch','--medium','-m','500','-t','4','-l',str(paths),'-o',str(out/'index')]
    with (out/'sketch.log').open('xb') as logfile:
        subprocess.run(build,check=True,stdout=logfile,stderr=logfile)
    counts = Counter()
    high, max_ani, max_af = [], None, None
    shortlist = []
    batch = []
    staged_bp = 0
    with ExitStack() as ctx:
        # A single recirculating spool avoids retaining another complete DNA copy.
        scratch = Path(ctx.enter_context(tempfile.TemporaryDirectory(dir=out)))
        log = ctx.enter_context((out/'search.log').open('xb'))
        all_rows = ctx.enter_context((out/'alignments.tsv').open('x'))
        inventory = ctx.enter_context((out/'query-axis.jsonl').open('x'))

        def process():
            nonlocal staged_bp, max_ani, max_af
            if not batch:
                return
            queries = {str(row['path']):row for row in batch}
            raw = subprocess.run([str(binary),'search','-d',str(out/'index'),*PARAMETERS,
                                  '-q',*list(queries)],text=True,stdout=subprocess.PIPE,stderr=log,check=True)
            audit_rows = []
            for item in csv.DictReader(raw.stdout.splitlines(),delimiter='\t'):
                iso = Path(item['Ref_file']).parent.name
                q = queries[item['Query_file']]
                af = float(item['Align_fraction_query'] if q['bp'] < targets[iso] else item['Align_fraction_ref'])
                hit = dict(isolate=iso, source=q['source'], ANI=float(item['ANI']), smaller_axis_AF=af,
                           query_AF=float(item['Align_fraction_query']), target_AF=float(item['Align_fraction_ref']))
                if not all(0<=value<=100 for key,value in hit.items() if key not in ('isolate','source')):
                    raise ValueError('skani invalid base fraction or identity')
                audit_rows.append(hit)
                if hit['ANI'] >= 95 and af >= 65:
                    high.append(hit)
                if name == 'E009' and hit['ANI'] >= 92 and (af >= 55 or 'host_segment' in q):
                    kept = out/'shortlist'/q['path'].name
                    kept.parent.mkdir(exist_ok=True)
                    if not kept.exists():
                        shutil.copyfile(q['path'], kept)
                    shortlist.append(dict(hit, fasta=binding(kept), records=q['records'],
                                          host_segment=q.get('host_segment')))
                if max_ani is None or hit['ANI'] > max_ani['ANI']:
                    max_ani = hit
                if max_af is None or af > max_af['smaller_axis_AF']:
                    max_af = hit
            for h in audit_rows:
                all_rows.write('\t'.join(map(str,h.values()))+'\n')
            counts['returned_pairs'] += len(audit_rows)
            for row in batch:
                row['path'].unlink()
            batch.clear()
            staged_bp = 0
            print(name,dict(counts),flush=True)

        def stage(source, path, names, genomes, bp, host_segment=None):
            nonlocal staged_bp
            staged_bp += bp
            counts['max_staged_bp'] = max(counts['max_staged_bp'],staged_bp)
            row = dict(source=source,records=names,genomes=sorted(genomes),bp=bp,fasta=binding(path))
            if host_segment is not None:
                row['host_segment'] = host_segment
            inventory.write(json.dumps(row)+'\n')
            batch.append(dict(row,path=path))
            counts.update(query_files=1)
            if staged_bp >= CHUNK_BP:
                process()

        all_rows.write('isolate\tsource\tANI\tsmaller_axis_AF\tquery_AF\ttarget_AF\n')
        if transfer_exit is None:
            rows = reference_rows(name, archive)
        else:
            raw = ctx.enter_context(archive.open('rb'))
            rows = reference_rows(name, None, ReceivingArchive(raw, transfer_exit, size))
        for name_in_archive, records in groupby(rows,key=lambda r:r[0]):
            counts.update(source_members=1)
            if name == 'E009' and name_in_archive == HOST:
                for _, record, genomes, sequence in records:
                    counts.update(record_count=1,bp=len(sequence),host_records=1,host_bp=len(sequence))
                    for lo in range(0,len(sequence),HOST_CHUNK):
                        piece = sequence[lo:lo+HOST_CHUNK]
                        path = scratch/f'q{counts["query_files"]:06d}.fa'
                        path.write_bytes(b'>'+record.encode()+b'\n'+piece+b'\n')
                        stage(name_in_archive,path,[record],genomes,len(piece),[lo,lo+len(piece)])
                continue
            record_names, taxa = [], set()
            path = scratch/f'q{counts["query_files"]:06d}.fa'
            bp = 0
            with path.open('xb') as stream:
                for _, record, genomes, sequence in records:
                    bp += len(sequence)
                    if bp > CHUNK_BP:
                        raise ValueError('Single source exceeds the local ANI spool budget')
                    record_names.append(record)
                    taxa.update(genomes)
                    stream.write(b'>'+record.encode()+b'\n'+sequence+b'\n')
            counts.update(record_count=len(record_names),bp=bp)
            stage(name_in_archive,path,record_names,taxa,bp)
        process()
    if name == 'E009' and (counts['source_members'],counts['record_count'],counts['bp'],counts['host_records']) != (
            2078,65571,10251869096,25):
        raise ValueError('E009 screened source counts differ from the locked catalog')
    result = dict(status='REVIEW_REQUIRED' if (high or shortlist) else 'NO_HIT_AT_FROZEN_ANI_AF_THRESHOLDS',
                  panel=name, seconds=monotonic()-start, counts=dict(counts), high=high,
                  maximum_ANI=max_ani, maximum_smaller_axis_AF=max_af,
                  catalog=catalog, archive=dict(bytes=size,sha256=sha),
                  isolate_axis=binding(index_file), binary=binding(binary), version='0.4.0',
                  parameters=['sketch','--medium','-m','500','-t','4','search',*PARAMETERS],
                  files={v:binding(out/v) for v in ['alignments.tsv','query-axis.jsonl','search.log','sketch.log']})
    if name == 'E009':
        result.update(host_source=HOST, host_segment_max_bp=HOST_CHUNK,
                      transfer_exit=binding(transfer_exit) if transfer_exit else None,
                      direct_review_shortlist=dict(min_ANI=92,min_smaller_axis_AF=55,
                                                   no_smaller_axis_AF_gate_for_host=True, records=shortlist))
    write_json(out/'completed.json',result)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    cli.add_argument('skani',type=Path)
    cli.add_argument('name',choices=['Oral','reserved','E009'])
    cli.add_argument('--archive',type=Path)
    cli.add_argument('--transfer-exit',type=Path)
    options = cli.parse_args()
    if (options.name == 'E009') != bool(options.archive) or (options.transfer_exit and not options.archive):
        cli.error('Supply the full original E009 archive for E009 mode')
    run(options.root, options.skani, options.name, options.archive, options.transfer_exit)

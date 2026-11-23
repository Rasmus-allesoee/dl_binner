"""Measure whole-genome ANI across the complete, byte-verified reference archive."""

import argparse
from collections import Counter
from contextlib import ExitStack
import csv
from itertools import groupby
import json
from pathlib import Path
import subprocess
import tempfile
from time import monotonic

from metadata import binding, write_json
from screen import ARCHIVES, CATALOGS, REPO, reference_rows

PARAMETERS = ['--no-learned-ani','-s','80','--min-af','10','-t','4']
CHUNK_BP = 160_000_000


def run(root, binary, name):
    """Use a fixed 33-isolate index and discard each query batch after verifying its output."""
    start = monotonic()
    if subprocess.check_output([binary,'--version'],text=True).strip() != 'skani 0.4.0':
        raise ValueError('Expected the pinned native skani version')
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
    rel,size,sha = ARCHIVES[name]
    counts = Counter()
    high, max_ani, max_af = [], None, None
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

        all_rows.write('isolate\tsource\tANI\tsmaller_axis_AF\tquery_AF\ttarget_AF\n')
        rows = reference_rows(name, REPO/rel)
        for name_in_archive, records in groupby(rows,key=lambda r:r[0]):
            if staged_bp >= CHUNK_BP:
                process()
            record_names, taxa = [], set()
            path = scratch/f'q{counts["source_members"]:06d}.fa'
            bp = 0
            with path.open('xb') as stream:
                for _, record, genomes, sequence in records:
                    bp += len(sequence)
                    if bp > CHUNK_BP:
                        raise ValueError('Single source exceeds the local ANI spool budget')
                    record_names.append(record)
                    taxa.update(genomes)
                    stream.write(b'>'+record.encode()+b'\n'+sequence+b'\n')
            counts.update(source_members=1,record_count=len(record_names),bp=bp)
            staged_bp += bp
            counts['max_staged_bp'] = max(counts['max_staged_bp'],staged_bp)
            row = dict(source=name_in_archive,records=record_names,genomes=sorted(taxa),bp=bp,
                       fasta=binding(path))
            inventory.write(json.dumps(row)+'\n')
            batch.append(dict(row,path=path))
        process()
    result = dict(status='REVIEW_REQUIRED' if high else 'NO_HIT_AT_FROZEN_ANI_AF_THRESHOLDS',
                  panel=name, seconds=monotonic()-start, counts=dict(counts), high=high,
                  maximum_ANI=max_ani, maximum_smaller_axis_AF=max_af,
                  catalog=binding(REPO/CATALOGS[name]), archive=dict(bytes=size,sha256=sha),
                  isolate_axis=binding(index_file), binary=binding(binary), version='0.4.0',
                  parameters=['sketch','--medium','-m','500','-t','4','search',*PARAMETERS],
                  files={v:binding(out/v) for v in ['alignments.tsv','query-axis.jsonl','search.log','sketch.log']})
    write_json(out/'completed.json',result)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    cli.add_argument('skani',type=Path)
    cli.add_argument('name',choices=['Oral','reserved'])
    options = cli.parse_args()
    run(options.root, options.skani, options.name)

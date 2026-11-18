#!/usr/bin/env python3
"""Qualify the unchanged translated classifier and reuse its actual query DNA.

Pilots use a prospective ID-hash sample, without any truth, taxon yield or genome
selection. The full source-blind query is prepared once and byte-verified before
the original E035 classifier consumes it. No crop/parent substitutions occur.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).absolute().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from e024_coverage import binding, write


def queries(fasta, features, output):
    """Create once or verify the exact full-axis opaque-query producer output."""
    from dl_binner.taxonomy.annotations import query_fasta
    output = Path(output); index = output / 'index.json'
    if index.exists():
        value = json.loads(index.read_text())
        if value['fasta'] != binding(fasta) or value['features'] != binding(features) or value['query'] != binding(output / 'queries.fna'):
            raise ValueError('Full query cache drift; no regeneration fallback')
        return value
    if output.exists(): raise ValueError('Partial query producer retained')
    return query_fasta(fasta, features, output)


def pilot(binary, database, fasta, features, query_cache, output, maximum=16384, reuse_createdb=None, resource_repair=False):
    """Measure fixed full-database classification on at most 16,384 real queries.

    Sample by opaque assembly-ID hash over every nonzero-length record. Record
    actual bases, length populations and native exits. The bound on complete
    classification is deliberately conservative and is not a measured speedup.
    """
    from dl_binner.taxonomy.classifier import command, OPTIONS
    out = Path(output); out.mkdir(parents=True, exist_ok=False)
    db_path = Path(database); db = json.loads(db_path.read_text())
    if db['synthetic_reference']: raise ValueError('Full reference required for community throughput gate')
    for n, b in db['files'].items():
        if binding(db_path.parent / n) != b: raise ValueError('Full native reference member drift')
    index = queries(fasta, features, query_cache)
    rows = [r for r in index['rows'] if r['queried']]
    sample = sorted(rows, key=lambda r: hashlib.sha256(('E037-classifier-pilot:' + r['id']).encode()).digest())[:maximum]
    wanted = {r['query'] for r in sample}; selected = 0
    with (Path(query_cache) / 'queries.fna').open() as source, (out / 'queries.fna').open('x') as dest:
        take = False
        for line in source:
            if line.startswith('>'):
                take = line[1:].strip() in wanted
                if take: selected += 1
            if take: dest.write(line)
    if selected != len(sample): raise ValueError('Pilot query subset mapping differs')
    sample_record=dict(rule='lowest SHA256(E037-classifier-pilot: + opaque ID)',
          full_query_index=binding(Path(query_cache) / 'index.json'), rows=sample,
          full_rows=len(rows), full_bp=sum(r['length'] for r in rows), truth_accessed=False)
    write(out / 'sample.json',sample_record)
    if reuse_createdb:
        if not resource_repair:raise ValueError('Pilot query reuse requires prospective repair')
        from e037_pilot_reuse import reuse_pilot_query
        reuse_pilot_query(binary,reuse_createdb,out,index,sample_record)
    else:command(binary, ['createdb', out / 'queries.fna', out / 'queryDB', '--dbtype', '2', '--shuffle', '0', '--threads', '4'], out, 'createdb')
    r = command(binary, ['taxonomy', out / 'queryDB', db_path.parent / db['target'], out / 'taxa', out / 'tmp'] + OPTIONS, out, 'taxonomy')
    command(binary, ['createtsv', out / 'queryDB', out / 'taxa', out / 'taxonomy.tsv', '--threads', '4'], out, 'createtsv')
    bp = sum(x['length'] for x in sample); full_bp = sum(x['length'] for x in rows)
    projected = dict(forecast_full_classification_seconds=max(30, r['wall_seconds']) * max(1, full_bp / max(bp, 1)) * 2)
    if resource_repair:
        from e037_native_budget import forecast
        projected=forecast(out/'taxonomy.log',r['wall_seconds'],bp,full_bp,len(sample),len(rows))
    bins = [0, 500, 1000, 1500, 2000, 5000, 10000, 100000, 10 ** 12]
    populations = [{'start_bp': a, 'end_bp': b, 'sample': sum(a <= x['length'] < b for x in sample),
                    'full': sum(a <= x['length'] < b for x in rows)} for a, b in zip(bins[:-1], bins[1:])]
    result = dict(status='PASS_NATIVE_FULL_DATABASE_PILOT', sample_rows=len(sample), sample_bp=bp,
                  full_rows=len(rows), full_bp=full_bp, length_populations=populations,
                  taxonomy_seconds=r['wall_seconds'], **projected,
                  forecast_semantics='Prospective source-informed target-only timer separation; every other cost scales with max rows/bp, 2x' if resource_repair else '2x measured wall scaled by query bp including fixed loading',
                  database=binding(database), exact_options=OPTIONS, query_cache=str(query_cache),
                  scientific_annotations_admitted=False, truth_accessed=False)
    write(out / 'completed.json', result); return result


def classify(binary, database, fasta, features, query_cache, output, engineering=False):
    """Reuse only byte-proven actual query companions in the unchanged classifier."""
    from dl_binner.taxonomy import classifier as original
    value = queries(fasta, features, query_cache); old = original.query_fasta
    def restored(source, inputs, destination):
        if Path(source) != Path(fasta) or Path(inputs) != Path(features): raise ValueError('Foreign query reuse')
        target = Path(destination); target.mkdir(parents=True, exist_ok=False)
        for n in ['queries.fna', 'index.json']:
            source_path = Path(query_cache) / n
            if n == 'queries.fna' and binding(source_path) != value['query']: raise ValueError('Query DNA changed')
            os.link(source_path, target / n)
        if json.loads((target / 'index.json').read_text()) != value: raise ValueError('Query index changed')
        return value
    original.query_fasta = restored
    try: return original.classify(binary, database, fasta, features, output, engineering=engineering)
    finally: original.query_fasta = old


def main():
    """Run only an explicit fixed full-reference qualification or classification."""
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--action', choices=['pilot', 'classify'], required=True)
    for n in ['binary', 'database', 'fasta', 'features', 'query-cache', 'output']: p.add_argument('--' + n, type=Path, required=True)
    p.add_argument('--engineering', action='store_true')
    p.add_argument('--resource-repair',action='store_true')
    p.add_argument('--reuse-createdb',type=Path);a = p.parse_args()
    from contextlib import nullcontext
    from e037_native_budget import memory_policy
    with memory_policy() if a.resource_repair else nullcontext():
        if a.action == 'pilot':
            if a.engineering: raise ValueError('Full-reference throughput pilot cannot be synthetic')
            pilot(a.binary, a.database, a.fasta, a.features, a.query_cache, a.output,
                  reuse_createdb=a.reuse_createdb,resource_repair=a.resource_repair)
        else:
            if a.reuse_createdb:raise ValueError('Full classification cannot reuse a pilot queryDB')
            classify(a.binary, a.database, a.fasta, a.features, a.query_cache, a.output, a.engineering)


if __name__ == '__main__': main()

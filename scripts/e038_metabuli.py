#!/usr/bin/env python3
"""Qualify indexed Metabuli throughput and reuse immutable parent annotation caches."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import sys
import time

import numpy as np

from dl_binner.context.tokens import binding
from dl_binner.io import write_json
from dl_binner.supervision import isolated_env, supervise
from dl_binner.taxonomy.metabuli import (OPTIONS, cache_contract, cache_key, effective_length,
                                        parse, query_axis, seal_annotations)
from dl_binner.taxonomy.metabuli_tree import read_dump

sys.path.insert(0, str(Path(__file__).absolute().parent))

from e038_metabuli_reference import EXP, GIB, RESERVE, time_left, verify

THREADS, RAM_GIB, RSS_BYTES = 8, 40, 52_000_000_000
PILOT_ROWS = 16_384
E009 = (145_702, 231_678_157)
ANNOTATION_TARGET = 7200
LENGTH_BOUNDS = (0, 500, 1000, 1500, 2000, 5000, 10000, 100000, 2**31)


def options(threads, ram):
    """Keep score/search settings identical across pilot and full annotation."""
    return OPTIONS + ('--threads', str(threads), '--max-ram', str(ram))


def select_sample(query_fasta, index, output, count=PILOT_ROWS):
    """Reproduce E037's opaque-ID hash sample in original FASTA order."""
    rows = [r for r in index['rows'] if r['queried']]
    chosen = sorted(rows, key=lambda r: hashlib.sha256(
        ('E037-classifier-pilot:' + r['id']).encode()).digest())[:count]
    selected = {r['query'] for r in chosen}
    sample = [r for r in rows if r['query'] in selected]
    with Path(query_fasta).open('rb') as source, Path(output).open('xb') as dest:
        for row in rows:
            header, dna = source.readline(), source.readline()
            if row['query'] in selected:
                dest.write(header)
                dest.write(dna)
    return sample


def planned_batches(rows, threads=THREADS, ram=RAM_GIB, matches_per_kmer=4):
    """Replicate the native 1.1.1 planner's initial size, excluding auto-growth."""
    available = ram * GIB - threads * 128 * 1024 ** 2
    bytes_per_kmer = 16 + 24 * matches_per_kmer
    batches, used, count = 1, 0, 0
    for row in rows:
        if not row['queried']:
            continue
        count += 1
        kmers = max(0, (effective_length(row['length']) // 3 - 7) * 6)
        additional = kmers * bytes_per_kmer
        if additional and used + additional + 200 * count > available:
            batches, used, count = batches + 1, 0, 1
        used += additional
    return batches


def advise_cold(db):
    """Request per-file cache eviction on Linux without changing global caches."""
    for name in ['diffIdx', 'info', 'split', 'taxonomyDB']:
        with (Path(db) / name).open('rb') as stream:
            os.posix_fadvise(stream.fileno(), 0, 0, os.POSIX_FADV_DONTNEED)


def classify_once(binary, database, query, out, deadline, threads, ram,
                  rss_bytes=RSS_BYTES):
    """Run the pinned native one-pass reader with real exit/resource/progress logs."""
    out = Path(out).absolute()
    out.mkdir(parents=True, exist_ok=False)
    native = out / 'native'
    argv = [Path(binary).absolute(), 'classify', Path(query).absolute(),
            Path(database).absolute(), native, 'parent', *options(threads, ram)]
    stats = supervise(argv, out / 'classify.log', time_left(deadline), rss_bytes,
                      isolated_env(threads), sample_root=os.getpid())
    log = (out / 'classify.log').read_text()
    # The native CLI registers an empty regex for this flag and rejects even
    # explicit zero. Verify its built-in zero in the actual resolved arguments.
    if not re.search(r'^Allowed extra Hamming distance\s+0$', log, re.M):
        raise ValueError('Metabuli native Hamming-distance default differs')
    progress = [int(x) for x in re.findall(r'^The number of processed sequences: (\d+) \(', log, re.M)]
    total = re.findall(r'^Total number of sequences: (\d+)$', log, re.M)
    comparisons = [int(x) for x in re.findall(r'^Time spent for the comparison: (\d+)$', log, re.M)]
    budget_changes = [int(x) for x in re.findall(r'^--match-per-kmer was increased to (\d+) ', log, re.M)]
    if (len(total) != 1 or not progress or progress[-1] != int(total[0])
            or progress != sorted(set(progress)) or len(comparisons) < len(progress)):
        raise ValueError('Native classification progress/exit counters disagree')
    raw = native / 'parent_classifications.tsv'
    return dict(wall_seconds=stats['wall_seconds'], sampled_tree_RSS_bytes=stats['peak_sampled_rss_bytes'],
                sampled_CPU_seconds=stats['sampled_cpu_seconds'], exit=binding(out / 'classify.exit.json'),
                raw=binding(raw), rows=int(total[0]), completed_batches=len(progress),
                comparison_seconds=comparisons, native_buffer_growth=budget_changes)


def describe(arrays, rows):
    """Report all annotation states and confidence/bp coverage by assembly length."""
    result = []
    lengths = np.array([r['length'] for r in rows])
    for left, right in zip(LENGTH_BOUNDS, LENGTH_BOUNDS[1:]):
        mask = (lengths >= left) & (lengths < right)
        known = mask & (arrays['confidence'] > 0)
        states, counts = np.unique(arrays['states'][mask], return_counts=True)
        result.append(dict(start_bp=left, end_bp_exclusive=right, n=int(mask.sum()),
                           bp=int(lengths[mask].sum()), usable=int(known.sum()),
                           usable_bp=int(lengths[known].sum()),
                           states={str(k): int(v) for k, v in zip(states, counts)}))
    return result


def forecast(rows, full, cold, warm):
    """Report two planning scenarios rather than a hardware-independent promise."""
    sample_bp, full_bp = [sum(r['length'] for r in a) for a in [rows, full]]
    scale = max(len(full) / len(rows), full_bp / sample_bp)
    observed = [t for t in [cold, warm] if t]
    batches = planned_batches(full, matches_per_kmer=max([4] + [
        n for t in observed for n in t['native_buffer_growth']]))
    # The comparison timer covers reference I/O and query matching. The first
    # scenario assigns all of it to a whole index pass; the upper scales it with
    # query load too. Their spread signals the uncertainty at full batch size.
    scan = max(sum(t['comparison_seconds']) for t in observed)
    wall = max(t['wall_seconds'] for t in observed)
    lower = min(wall, scan) * batches + max(0, wall - scan) * scale
    upper = 1.5 * wall * max(scale, batches)
    return dict(full_planned_native_batches=batches, n_or_bp_scaling=scale,
                index_pass_scenario_seconds=lower, full_annotation_guard_seconds=upper,
                native_buffer_growth_observed=any(t['native_buffer_growth'] for t in observed),
                sample_bp=sample_bp, full_bp=full_bp)


def qualify(binary, db, admission, query_index, features, out, deadline):
    """Measure one cold-advised and one natural repeat on the matched E009 sample."""
    if os.name != 'posix' or not Path('/proc/self/stat').exists():
        raise ValueError('Native throughput qualification requires Linux')
    reuse = json.loads((EXP / 'reuse-lock.json').read_text())
    if binding(query_index) != reuse['exact_retained_query_index']:
        raise ValueError('Retained E037 E009 query index bytes differ')
    reference = verify(binary, db, admission)
    if reference['synthetic_reference']:
        raise ValueError('Synthetic index cannot qualify full-reference throughput')
    query, index, _, _ = query_axis(query_index, features)
    full = index['rows']
    if (len(full), sum(r['length'] for r in full)) != E009:
        raise ValueError('E038 admits the exact full E009 axis only')
    out = Path(out).absolute()
    out.mkdir(parents=True, exist_ok=False)
    tiny_fasta = out / 'queries.fna'
    sample = select_sample(query, index, tiny_fasta)
    write_json(out / 'sample.json', dict(rows=sample, query=binding(tiny_fasta),
               source_index=binding(query_index), sample_rule='E037 opaque-ID SHA256 ranks'))
    advise_cold(db)
    cold = classify_once(binary, db, tiny_fasta, out / 'cold',
                         min(deadline, time.time() + 3600), THREADS, RAM_GIB)
    early = forecast(sample, full, cold, None)
    write_json(out / 'first-projection.json', early)
    if early['index_pass_scenario_seconds'] > ANNOTATION_TARGET or time_left(deadline) < 45 * 60:
        raise ValueError('First native pass rules out the initial full-run schedule')
    warm = classify_once(binary, db, tiny_fasta, out / 'warm',
                         min(deadline, time.time() + 3600), THREADS, RAM_GIB)
    hierarchy = read_dump(Path(admission).parent / 'taxonomyDB')
    cold_values = parse(out / 'cold/native/parent_classifications.tsv', sample, hierarchy)
    warm_values = parse(out / 'warm/native/parent_classifications.tsv', sample, hierarchy)
    if (cold['raw'] != warm['raw']
            or any(not np.array_equal(v, warm_values[k]) for k, v in cold_values.items())):
        raise ValueError('Unequal cold/warm evidence on identical DNA')
    estimate = forecast(sample, full, cold, warm)
    passed = estimate['full_annotation_guard_seconds'] <= ANNOTATION_TARGET
    result = dict(status='PASS' if passed else 'FORECAST_REVIEW_REQUIRED', cold=cold, warm=warm,
                  forecast=estimate, length_support=describe(warm_values, sample),
                  measurements='First pass after per-file DONTNEED advice, then natural repeat. No assumption of RAM-resident index.',
                  database=binding(admission), query=binding(query_index),
                  sample=binding(out / 'sample.json'), threads=THREADS, ram_GiB=RAM_GIB,
                  label_free=True, truth_accessed=False)
    write_json(out / 'qualification.json', result)
    return result


def raw_cache(binary, db, admission, query, index, cache_dir, deadline, engineering=False):
    """Run only a new cache key or read an exact previously sealed native result."""
    reference = json.loads(Path(admission).read_text())
    if reference['synthetic_reference'] is not engineering or reference['binary'] != binding(binary):
        raise ValueError('Metabuli reference scope differs')
    threads, ram = (2, 1) if engineering else (THREADS, RAM_GIB)
    c = cache_contract(reference['binary'], binding(admission), index, options(threads, ram))
    directory = Path(cache_dir) / cache_key(c)
    done = directory / 'completed.json'
    raw = directory / 'native/parent_classifications.tsv'
    if done.is_file():
        receipt = json.loads(done.read_text())
        exit_path = directory / 'classify.exit.json'
        child = json.loads(exit_path.read_text())
        expected = dict(contract=c, raw=binding(raw), native_exit=binding(exit_path))
        if receipt != expected or child['exit_code'] != 0 or child['stop_reason'] is not None:
            raise ValueError('Sealed Metabuli raw cache drift; no replay')
    else:
        if engineering and len(index['rows']) > 128:
            raise ValueError('Metabuli tiny scope exceeded')
        stats = classify_once(binary, db, query, directory, deadline, threads, ram,
                              rss_bytes=1_500_000_000 if engineering else RSS_BYTES)
        if stats['rows'] != sum(r['queried'] for r in index['rows']):
            raise ValueError('Metabuli classifier did not cover the submitted DNA axis')
        parse(raw, index['rows'], read_dump(Path(admission).parent / 'taxonomyDB'))
        write_json(done, dict(contract=c, raw=stats['raw'], native_exit=stats['exit']))
    return raw, c


def run_full(binary, db, admission, query_index, features, cache_dir, output, qualification, deadline):
    """Admit the exact qualified provider once and normalize the full E009 axis."""
    gate = json.loads(Path(qualification).read_text())
    if (gate['status'] != 'PASS' or gate['database'] != binding(admission)
            or gate['query'] != binding(query_index)
            or not 0 < gate['forecast']['full_annotation_guard_seconds'] <= ANNOTATION_TARGET
            or time_left(deadline) < gate['forecast']['full_annotation_guard_seconds']):
        raise ValueError('Exact qualification, full classification clock and storage required')
    Path(cache_dir).mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(cache_dir).free < RESERVE + 2 * GIB:
        raise ValueError('Full annotation cache and device reserve do not fit')
    verify(binary, db, admission)
    query, index, _, _ = query_axis(query_index, features)
    raw, c = raw_cache(binary, db, admission, query, index, cache_dir,
                       min(deadline, time.time() + ANNOTATION_TARGET))
    return seal_annotations(raw, query_index, features, Path(admission).parent / 'taxonomyDB',
                            c, output, engineering=False)


def main():
    """Expose qualification and admitted full annotation as independent stages."""
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--action', choices=['qualify', 'annotate'], required=True)
    for name in ['binary', 'db', 'admission', 'query-index', 'features', 'output', 'cache-dir', 'qualification']:
        p.add_argument('--' + name, type=Path, required=name not in ['cache-dir', 'qualification'])
    p.add_argument('--deadline', type=float, required=True)
    a = p.parse_args()
    args = [a.binary, a.db, a.admission, a.query_index, a.features]
    if a.action == 'qualify':
        qualify(*args, a.output, a.deadline)
    elif a.cache_dir and a.qualification:
        run_full(*args, a.cache_dir, a.output, a.qualification, a.deadline)
    else:
        p.error('Full annotation needs the exact paired native qualification and a cache root')


if __name__ == '__main__':
    main()

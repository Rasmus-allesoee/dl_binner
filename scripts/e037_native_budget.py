#!/usr/bin/env python3
"""Apply one prospective native-memory correction; keep biological options fixed.

Pinned MMseqs2 subtracts the resident DBReader before its split planner. The old
16 GiB cannot satisfy the full corpus's irreducible estimator terms. Use 40 GiB
inside the unchanged 52 GB service/RSS cap. Native automatic partitions/k may
depend on this resource value; no full-scale invariance claim is made.
"""
from contextlib import contextmanager
import math
from pathlib import Path
import re

ROOT=Path(__file__).absolute().parents[1]


def options(original):
    """Change exactly one resource argument against the frozen original vector."""
    old=list(original)
    if old.count('--split-memory-limit')!=1 or old[-1]=='--split-memory-limit' or old[old.index('--split-memory-limit')+1]!='16G':
        raise ValueError('Exact original native memory option required')
    new=old.copy();new[new.index('--split-memory-limit')+1]='40G'
    return new


@contextmanager
def memory_policy():
    """Temporarily expose the admitted actual resource arguments to the classifier."""
    from dl_binner.taxonomy import classifier
    old=classifier.OPTIONS;classifier.OPTIONS=options(old)
    try:yield
    finally:classifier.OPTIONS=old


def forecast(log,wall,sample_bp,full_bp,sample_rows,full_rows):
    """Separate proven target-only index time; scale every remaining cost safely.

The pinned getIndexTable builds only from the unchanged target DB, split and
options. Its exclusive timer is serial across target splits. All other work,
including unseparated fixed costs, receives the conservative query scaling and
factor of two. This is planning evidence, never a measured full-community time.
"""
    if not all(math.isfinite(x)for x in [wall,sample_bp,full_bp,sample_rows,full_rows]) or not (wall>0 and sample_bp>0 and sample_rows>0 and full_bp>=sample_bp and full_rows>=sample_rows):
        raise ValueError('Invalid measured/full pilot populations')
    text=Path(log).read_text();pattern=r'^Time for index table init: (\d+)h (\d+)m (\d+)s (\d+)ms[ \t]*$'
    rows=re.findall(pattern,text,re.M)
    if len(rows)!=sum(line.startswith('Time for index table init:') for line in text.splitlines()):
        raise ValueError('Unrecognized native target-index timer; no invented fixed cost')
    if any(int(m)>=60 or int(s)>=60 or int(ms)>=1000 for h,m,s,ms in rows):
        raise ValueError('Malformed native target-index timer')
    fixed=sum(int(h)*3600+int(m)*60+int(s)+int(ms)/1000 for h,m,s,ms in rows)
    if not 0<=fixed<=wall:raise ValueError('Nonserial/invalid native fixed-time accounting')
    scale=max(1,full_bp/max(1,sample_bp),full_rows/max(1,sample_rows))
    projected=2*(fixed+max(30,wall-fixed)*scale)
    return dict(forecast_full_classification_seconds=projected,target_only_index_seconds=fixed,
                target_index_timer_records=len(rows),query_scaled_seconds=max(30,wall-fixed),
                conservative_query_scale=scale,old_whole_wall_times_bp_upper_seconds=max(30,wall)*max(1,full_bp/max(1,sample_bp))*2,
                rule='2x (measured target-only index time + all remaining wall time times max(row ratio,bp ratio)); remaining floor 30 seconds',
                missing_timer_policy='No timer means all measured wall time scales; no invented fixed cost',
                source='Pinned MMseqs2 Prefiltering::getIndexTable exclusive target-only Timer, commit 8cc5ce367b5638c4306c2d7cfc652dd099a4643f')

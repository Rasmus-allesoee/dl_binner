"""Measure conservative high-identity cross-isolate masks on the prospective source panel."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import subprocess
from time import monotonic

from mask import intervals, worker_windows
from metadata import binding, write_json
from review import alignments
from screen import MAP, panel_rows

TILE = 128
CIGAR = re.compile(r'(\d+)([=XID])')
PROBE_LENGTH = 6000
PROBE_STEP = 2500


def indistinguishable_tiles(lo, hi, cigar):
    """Find full target-grid tiles with at most two edits in a returned alignment."""
    first = (lo + TILE - 1) // TILE
    stop = hi // TILE
    errors = [0] * max(stop-first,0)
    ends = 0
    pos = lo
    query = 0
    for op in CIGAR.finditer(cigar):
        if op.start() != ends:
            raise ValueError('Unexpected non-EQX CIGAR operation')
        ends = op.end()
        n, name = int(op[1]), op[2]
        if name != 'D':
            query += n
        if name == 'I':
            tile = pos//TILE
            if first <= tile < stop:
                errors[tile-first] += n
            continue
        if name in ('X','D'):
            for tile in range(max(pos//TILE,first), min((pos+n-1)//TILE+1,stop)):
                errors[tile-first] += min(pos+n,(tile+1)*TILE)-max(pos,tile*TILE)
        pos += n
    if ends != len(cigar) or pos != hi:
        raise ValueError('CIGAR target consumption differs')
    return query, {tile for tile, n in enumerate(errors,first) if n <= 2}


def reverse_axes(cigar, strand):
    """Reorient an EQX CIGAR to walk the forward query axis as the new target."""
    steps = CIGAR.findall(cigar)
    if strand == '-':
        steps.reverse()
    swap = str.maketrans('ID', 'DI')
    return ''.join(bp + op.translate(swap) for bp, op in steps)


def reconcile(root, out):
    """Use both coordinates in retained alignments without rerunning the mapper."""
    panel = root/'screen-index/index.json'
    ann = root/'annotation-mask.json'
    prior = root/'shared-panel/review.json'
    probes = root/'shared-panel/probes.json'
    paf = root/'shared-panel/probes.paf'
    basis = json.loads(prior.read_text())
    acquisition = json.loads(probes.read_text())
    if (basis['probes'] != binding(probes) or acquisition['paf'] != binding(paf)
            or basis['source_index'] != binding(panel) or basis['annotation_mask'] != binding(ann)):
        raise ValueError('The retained shared-locus evidence changed')
    targets = json.loads(panel.read_text())['axis']
    annotations = json.loads(ann.read_text())['ranges']
    query_tiles = defaultdict(set)
    for row,q,t,start,end,lo,hi,_,_ in alignments(paf,acquisition['axis'],targets):
        if q['assembly'] == t['assembly'] or end-start < TILE:
            continue
        cigar, = [s[5:] for s in row[12:] if s.startswith('cg:Z:')]
        consumed, tiles = indistinguishable_tiles(start+q['offset'],end+q['offset'],
                                                  reverse_axes(cigar,row[4]))
        if consumed != hi-lo:
            raise ValueError('Reoriented CIGAR does not consume the target span')
        query_tiles[q['chromosome']].update(tiles)

    total, windows, lengths = Counter(), Counter(), defaultdict(Counter)
    reviewed = {}
    for axis,t in targets.items():
        parent = annotations[t['assembly']][t['record']]
        earlier = basis['eligible_intervals'][axis]
        masks = earlier['added_shared_tiles']
        known = {lo//TILE for lo, _ in masks}
        additional = [[i*TILE,(i+1)*TILE] for i in sorted(query_tiles[axis]-known)]
        allowed = intervals([*parent['mobile'],*parent['uncertain'],*masks,*additional],t['bp'])
        usable = sum(hi-lo for lo,hi in allowed)
        old = sum(hi-lo for lo,hi in earlier['allowed'])
        total.update(chromosome_bp=t['bp'], eligible_bp=usable, excluded_bp=t['bp']-usable,
                     extra_query_mask_bp=old-usable)
        for lo,hi in worker_windows(allowed):
            windows[t['assembly']] += 1
            lengths[t['fold']].update(windows=1, window_bp=hi-lo, below_1500=(hi-lo < 1500))
        reviewed[axis] = dict(allowed=allowed, added_query_tiles=additional)
    write_json(out,dict(status='WITHIN_PANEL_BOTH_AXES_REVIEWED', prior=binding(prior),
                        counts=dict(total), per_isolate_windows=dict(windows),
                        by_fold=dict(lengths), eligible_intervals=reviewed))


def query_probes(out, root, frozen, binary):
    """Align overlapping short probes so a whole-chromosome self hit cannot hide a local rival."""
    start = monotonic()
    panel = root/'screen-index'
    index = panel/'isolates.mmi'
    if binding(binary) != frozen['binary'] or binding(index) != frozen['index']:
        raise ValueError('Alternate runtime or index in shared-locus probe')
    options = [*MAP]
    options[options.index('-p')+1] = '0.03'
    options[options.index('-N')+1] = '80'
    options[options.index('-K')+1] = '24M'
    cmd = [str(binary),*options,str(index),'-']
    queries = {}
    with (out/'probes.paf').open('xb') as paf, (out/'minimap2.log').open('xb') as log:
        with subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=paf,stderr=log) as process:
            try:
                for key, seq, record in panel_rows(panel,frozen):
                    for offset in range(0,len(seq),PROBE_STEP):
                        if len(seq)-offset < 500:
                            break
                        probe = seq[offset:offset+PROBE_LENGTH]
                        name = f'P{len(queries):06d}'
                        queries[name] = dict(bp=len(probe),assembly=record['assembly'],
                                             chromosome=key,offset=offset)
                        process.stdin.write(b'>'+name.encode()+b'\n'+probe+b'\n')
                process.stdin.close()
                if process.wait() != 0:
                    raise ValueError(f'Probe mapper exited {process.returncode}')
            except BaseException:
                process.terminate()
                raise
    write_json(out/'probes.json',dict(status='LOCAL_ALIGNMENT_COMPLETE',command=cmd,
                                      axis=queries,paf=binding(out/'probes.paf'),seconds=monotonic()-start))
    return queries


def run(root, binary):
    """Add verified near-shared tiles to the mobile/ambiguity masks and count allowed loci."""
    out = root/'shared-panel'
    out.mkdir(exist_ok=False)
    cfg = root/'screen-index/index.json'
    frozen = json.loads(cfg.read_text())
    partial = root/'annotation-mask.json'
    annotations = json.loads(partial.read_text())
    if annotations['panel'] != binding(cfg):
        raise ValueError('Provisional annotations belong to another isolate panel')
    queries = query_probes(out,root,frozen,binary)
    targets = frozen['axis']
    tile_masks = defaultdict(set)
    counts = Counter()
    for row,q,t,start,end,lo,hi,_,_ in alignments(out/'probes.paf',queries,targets):
        counts['returned_alignments'] += 1
        if q['assembly'] == t['assembly'] or hi-lo < TILE:
            continue
        cigar, = [s[5:] for s in row[12:] if s.startswith('cg:Z:')]
        query_consumed, tiles = indistinguishable_tiles(lo,hi,cigar)
        if query_consumed != end-start:
            raise ValueError('Probe CIGAR query consumption differs')
        tile_masks[row[5]].update(tiles)
        counts['cross_genome_alignments'] += 1
    result, windows = {}, Counter()
    for key,t in targets.items():
        parent = annotations['ranges'][t['assembly']][t['record']]
        masks = [[i*TILE,(i+1)*TILE] for i in sorted(tile_masks[key])]
        allowed = intervals([*parent['mobile'],*parent['uncertain'],*masks],t['bp'])
        windows[t['assembly']] += sum(1 for _ in worker_windows(allowed))
        original_bp = sum(b-a for a,b in parent['allowed'])
        counts.update(added_mask_bp=original_bp-sum(b-a for a,b in allowed),tiles=len(masks))
        result[key] = dict(allowed=allowed, added_shared_tiles=masks)
    write_json(out/'review.json',dict(status='WITHIN_PANEL_MASK_ONLY',counts=dict(counts),
               per_isolate_windows=dict(windows), under_8=sorted(a for a,n in windows.items() if n<8),
               probes=binding(out/'probes.json'),source_index=binding(cfg),annotation_mask=binding(partial),
               no_alignment_absence_claim=True, eligible_intervals=result))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('minimap2',type=Path)
    p.add_argument('--reconcile',type=Path)
    args = p.parse_args()
    if args.reconcile:
        reconcile(args.root,args.reconcile)
    else:
        run(args.root,args.minimap2)

"""Prepare provisional annotation masks before cross-genome shared-locus review."""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
import re
from urllib.parse import unquote

from metadata import binding, write_json
from screen import verified_chromosomes


MOBILE = re.compile(r'\b(?:mobile genetic element|transpos\w*|prophage|integron|insertion sequence|integrase)\b', re.I)


def intervals(masks, length):
    """Return the sorted complement of potentially overlapping exclusions."""
    pos = 0
    allowed = []
    for start, end in sorted(masks):
        if not 0 <= start < end <= length:
            raise ValueError('Exclusion coordinates outside accession bounds')
        if pos < start:
            allowed.append([pos,start])
        pos = max(pos,end)
    if pos < length:
        allowed.append([pos,length])
    return allowed


def annotated(path, names):
    """Translate explicit GFF3 annotations into zero-based half-open ranges."""
    found = defaultdict(list)
    with path.open() as stream:
        for line in stream:
            if line.startswith('##FASTA'):
                break
            if line.startswith('#') or not line.strip():
                continue
            seq, _, typ, begin, end, _, _, _, attributes = line.rstrip('\n').split('\t')
            if seq not in names:
                continue
            what = unquote((typ + ' ' + attributes).replace('_',' '))
            if typ != 'region' and MOBILE.search(what):
                found[seq].append([int(begin)-1,int(end)])
    return found


def worker_windows(allowed):
    """Count actual proposed windows with E043's current length and gap rule."""
    for pos, stop in allowed:
        i = 0
        while pos+500 <= stop:
            bp = min((500,1500,5000,12000)[i%4],stop-pos)
            yield pos,pos+bp
            pos += bp+1024
            i += 1


def run(root, out):
    """Build a provisional mask and report exact missing/further screening scope."""
    index = root/'screen-index/index.json'
    panel = json.loads(index.read_text())
    result = {}
    counts = Counter()
    for pkg, chromosomes in verified_chromosomes(root):
        accession = pkg['candidate']['accession']
        if pkg['candidate']['family'] not in panel['folds']:
            continue
        gff = root/'isolates'/accession/'annotation.gff'
        if binding(gff) != pkg['annotation']:
            raise ValueError(f'Changed refseq annotation for {accession}')
        mobile = annotated(gff,chromosomes)
        result[accession] = {}
        for name, sequence in chromosomes.items():
            uncertain = [[m.start(),m.end()] for m in re.finditer(b'[^ACGT]+',sequence)]
            allowed = intervals([*mobile[name], *uncertain],len(sequence))
            usable = sum(b-a for a,b in allowed)
            counts.update(chromosome_bp=len(sequence), remaining_bp=usable,
                          masking_bp=len(sequence)-usable,mobile_feature_rows=len(mobile[name]),
                          ambiguous_runs=len(uncertain),possible_windows=sum(1 for _ in worker_windows(allowed)))
            result[accession][name] = dict(allowed=allowed, mobile=mobile[name], uncertain=uncertain,
                                           count=sum(1 for _ in worker_windows(allowed)))
    write_json(out,dict(status='ANNOTATION_AND_AMBIGUITY_ONLY', counts=dict(counts),
                        panel=binding(index), ranges=result,
                        pending='Verify shared-locus alignments and mask any indistinguishable windows before admission.'))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('out',type=Path)
    a = p.parse_args()
    run(a.root,a.out)

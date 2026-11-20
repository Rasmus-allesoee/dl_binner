#!/usr/bin/env python3
"""Prepare and validate the separate source-pinned native E009 SemiBin2 reference.

The default command is read-only. Printing the frozen native argv is not a fit
and cannot start the tool. A later execution must rehash complete BAMs.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).absolute().parent))
from e024_coverage import binding, write
from e039_cached import EXP, ROOT, read

SAMTOOLS = Path('/srv/dl_binner/experiments/e009/envs/data-cpu-v1-ae654b442315/bin/samtools')


def axes(header):
    """Check coordinate order and return the complete ordered SN/LN axis."""
    lines = header.splitlines()
    if not lines or not lines[0].startswith('@HD\t') or 'SO:coordinate' not in lines[0].split('\t'):
        raise ValueError('Coordinate-sorted BAM required')
    axis = []
    for row in lines:
        if row.startswith('@SQ\t'):
            v = dict(field.split(':',1) for field in row.split('\t')[1:])
            axis.append((v['SN'], int(v['LN'])))
    if not axis or len({q for q,L in axis}) != len(axis) or min(L for q,L in axis) <= 0:
        raise ValueError('Bad BAM reference axis')
    return axis


def sources():
    """Return the single E009 assembly and exact ten ordered BAM records."""
    lock = read(ROOT/'experiments/E032-biological-candidate-selection/reuse-lock.json')
    bams = [v for v in read(ROOT/'experiments/E033-multiscale-bam/BAM-manifest.json')['records']
            if v['community']=='E009']
    fasta, = [f for f in lock['external_files'] if f.endswith('final.contigs.fa')]
    if len(bams)!=10 or [r['sample'] for r in bams]!=lock['axes']['E009-GLM']['samples']:
        raise ValueError('Exact ordered ten-read E009 BAM records required')
    if not all(b['sorted'] and Path(b['source']).is_relative_to('/srv/dl_binner/experiments/e009/data-stage-v1')
               for b in bams):
        raise ValueError('Wrong assembly or native BAM inventory')
    return fasta, lock['external_files'][fasta], bams


def available(output, rehash=False):
    """Check stopped-stage BAM identities and headers before later native use."""
    fasta, expected, bams = sources()
    if binding(fasta)!=expected:
        raise ValueError('Original assembly differs')
    sq = subprocess.check_output([SAMTOOLS,'dict',fasta],text=True,timeout=60)
    # samtools dict emits an unsorted FASTA-derived dictionary. Only the BAM
    # must claim SO:coordinate, so preserve its actual HD while comparing SQs.
    expected_axis = axes('@HD\tVN:1.6\tSO:coordinate\n'+'\n'.join(row for row in sq.splitlines() if row.startswith('@SQ\t')))
    statuses=[]
    for record in bams:
        path=Path(record['source'])
        if path.is_symlink() or path.stat().st_size!=record['bytes']:
            raise ValueError('Original BAM size/path differs: '+str(path))
        subprocess.run([SAMTOOLS,'quickcheck','-v',path],check=True,timeout=60)
        header=subprocess.check_output([SAMTOOLS,'view','-H',path],text=True,timeout=60)
        if axes(header)!=expected_axis:
            raise ValueError('BAM does not align to the full ordered E009 assembly: '+str(path))
        if rehash and binding(path)!={k:record[k] for k in ('bytes','sha256')}:
            raise ValueError('Original full BAM bytes differ: '+str(path))
        statuses.append(dict(sample=record['sample'],path=str(path),bytes=record['bytes'],
                             retained_SHA256=record['sha256'],actual_complete_SHA256_checked=rehash,
                             quickcheck=0,reference_axis_verified=True))
    proof=dict(status='PASS',fasta=expected,ordered_bams=statuses,contigs=len(expected_axis),
               sequence_bp=sum(L for q,L in expected_axis),bam_bytes=sum(b['bytes'] for b in bams),
               samtools=binding(SAMTOOLS),fresh_header_and_size_checks=True,
               complete_BAM_rehash=rehash,truth_or_binner_run=False)
    write(output,proof)
    return proof


def argv(binary, out):
    """Build the one self-supervised short-read reference command, with both exports."""
    fasta, _, bams=sources()
    return [str(binary),'single_easy_bin','--input-fasta',fasta,'--input-bam',*(b['source'] for b in bams),
            '--output',str(out),'--engine','cpu','--sequencing-type','short_read','--self-supervised',
            '--processes','4','--random-seed','11','--write-pre-reclustering-bins','--orf-finder','fast-naive']


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--output',type=Path)
    cli.add_argument('--full-rehash',action='store_true')
    cli.add_argument('--print-argv',type=Path)
    a=cli.parse_args()
    if a.print_argv:
        print(json.dumps(argv(a.print_argv,a.output),indent=2))
    else:
        result=available(a.output,a.full_rehash)
        print(json.dumps(result),flush=True)

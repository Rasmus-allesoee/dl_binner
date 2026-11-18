#!/usr/bin/env python3
"""Compile the retained full taxonomy without replaying its passed protein build.

Rehash the sealed conversion/createdb inputs, link only the eight admitted native
members into a fresh namespace, perform the exact ordered join, then call the
unchanged native taxonomy command. Failed namespaces remain untouched. No query,
benchmark truth, model or scientific threshold enters this operational repair.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).absolute().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from e024_coverage import binding, write
from e037_ordered_taxonomy_mapping import ordered_join

EXP = ROOT / 'experiments/E037-native-taxonomy'
NATIVE = {'target', 'target_h', 'target.dbtype', 'target_h.dbtype', 'target.lookup',
          'target.source', 'target.index', 'target_h.index'}


def checked(path, expected):
    """Hash a regular retained prerequisite; never repair missing/corrupt bytes."""
    path = Path(path)
    if path.is_symlink() or not path.is_file() or binding(path) != expected:
        raise ValueError('Retained compiler prerequisite differs: ' + str(path))
    print('E037_COMPILER_VERIFIED', str(path), expected['bytes'], flush=True)


def verify_old(old, lock):
    """Close every passed native member, source join and hierarchy before reuse."""
    old = Path(old)
    for name, expected in lock['metadata'].items(): checked(old / name, expected)
    conversion = json.loads((old / 'conversion-admission.json').read_text())
    created = json.loads((old / 'createdb-member-admission.json').read_text())
    if (conversion['status'] != 'PASS' or created['status'] != 'PASS'
            or conversion['proteins'] != lock['proteins'] or created['proteins'] != lock['proteins']
            or conversion['genomes'] != lock['genomes'] or set(created['target']) != NATIVE
            or json.loads((old / 'createdb.exit.json').read_text())['exit_code'] != 0):
        raise ValueError('Original full conversion/createdb population or actual exit differs')
    for name, expected in conversion['joins'].items(): checked(old / name, expected)
    for name, expected in created['target'].items(): checked(old / name, expected)
    genomes = set(); proteins = 0
    with (old / 'members.jsonl').open() as stream:
        for line in stream:
            row = json.loads(line)
            if not row['protein']: continue
            if row['accession'] in genomes or row['proteins'] <= 0:
                raise ValueError('Duplicate/empty provided reference member')
            genomes.add(row['accession']); proteins += row['proteins']
    if len(genomes) != lock['genomes'] or proteins != lock['proteins']:
        raise ValueError('Complete provided-genome/protein union differs')
    from dl_binner.taxonomy.tree import Tree
    tree = Tree.load(old / 'tree.json')
    if len(tree.nodes) != lock['tree_nodes']: raise ValueError('Full hierarchy differs')
    return conversion, created


def finish(binary, old, output, lock, reserve=25 * 1024 ** 3, engineering=False):
    """Publish a complete new native DB only after exact full-stream admission."""
    from dl_binner.taxonomy.classifier import command
    old, out = Path(old), Path(output)
    if out.exists(): raise ValueError('Fresh compiler namespace required; preserve earlier attempts')
    conversion, created = verify_old(old, lock)
    if engineering and lock['proteins'] > 1000: raise ValueError('Engineering reference must remain tiny')
    if not engineering and (lock['proteins'] != 333384550 or lock['genomes'] != 113104):
        raise ValueError('Complete frozen R220 reference required')
    if shutil.disk_usage(out.parent).free < reserve + conversion['joins']['mapping.tsv']['bytes'] + 512 * 1024 ** 2:
        raise ValueError('Complete mapping/hierarchy and task reserve unavailable')
    out.mkdir(); started = time.time()
    # Pinned createtaxdb reads these members. It creates only new mapping/tree
    # files; complete hashes after compilation also protect the shared originals.
    for name in sorted(NATIVE): os.link(old / name, out / name)
    for name in ['mapping.tsv', 'reference-sources.tsv', 'tree.json', 'members.jsonl',
                 'conversion-admission.json', 'createdb-member-admission.json']:
        os.link(old / name, out / name)
    shutil.copytree(old / 'dump', out / 'dump')
    join = ordered_join(out / 'mapping.tsv', out / 'target.lookup', out / 'target_mapping',
                        out / 'ordered-mapping-admission.json', conversion['joins']['mapping.tsv'],
                        created['target']['target.lookup'], lock['proteins'], reserve)
    command(binary, ['createtaxdb', out / 'target', out / 'tmp', '--ncbi-tax-dump', out / 'dump',
                     '--tax-mapping-file', out / 'mapping.tsv', '--threads', '4'], out, 'createtaxdb')
    checked(out / 'target_mapping', join['output'])
    if not (out / 'target_taxonomy').is_file() or (out / 'target_taxonomy').stat().st_size == 0:
        raise ValueError('Native hierarchy missing/empty after successful exit')
    for name, expected in created['target'].items():
        checked(out / name, expected)
        if (out / name).stat().st_ino != (old / name).stat().st_ino:
            raise ValueError('Original passed native member unexpectedly replaced')
    files = {f.name: binding(f) for f in out.iterdir() if f.is_file() and
             (f.name.startswith('target') or f.name == 'tree.json')}
    manifest = dict(kind='independent_taxonomy_database', version=1, binary=binding(binary),
                    release='own_synthetic_reference' if engineering else 'GTDB_R220_220.0_species_representative_proteins', synthetic_reference=engineering,
                    target='target', tree='tree.json', files=files)
    write(out / 'database.json', manifest)
    # Preserve original converter accounting; do not manufacture a released
    # archive/FASTA or claim this continuation reran those completed stages.
    first = json.loads((old / 'release-fasta.json').read_text())
    value = dict(status='PASS', archive=conversion['archive'],
                 archive_md5=None if engineering else '49fffb75d1d142ec669d964690c2ab6b',
                 taxonomy=lock['taxonomy'], member_inventory=conversion['joins']['members.jsonl'],
                 proteins=lock['proteins'], reference_genomes=lock['genomes'],
                 converted_FASTA_bytes=conversion['converted']['bytes'],
                 amino_acids=conversion['converted']['bytes'] - 14 * lock['proteins'],
                 database=binding(out / 'database.json'), source_map=conversion['joins']['reference-sources.tsv'],
                 engineering=engineering, community_or_truth_accessed=False,
                 original_conversion=lock['metadata']['conversion-admission.json'],
                 original_createdb=created['command'], original_fasta_release=binding(old / 'release-fasta.json'),
                 ordered_mapping=binding(out / 'ordered-mapping-admission.json'),
                 reused_passed_science=False, repeated_acquisition_conversion_createdb=False,
                 original_failed_mapping_preserved=(old / 'target_mapping').stat().st_size == 0,
                 started_epoch=started, finished_epoch=time.time())
    if first['status'] != 'VERIFIED_RELEASE_INTENT' or not value['original_failed_mapping_preserved']:
        raise ValueError('Original released FASTA/failed namespace contract differs')
    write(out / 'completed.json', value)
    write(out / 'lifecycle-completed.json', dict(status='PASS', database=binding(out / 'database.json'),
          verified_original=lock, exact_ordered_join=True, original_directories_preserved=True,
          whole_native_database_bytes=sum(b['bytes'] for b in files.values()), epoch=time.time()))
    return value


def tiny(binary, original, output):
    """Require actual Linux native DB equivalence and strict malformed refusal."""
    original, out = Path(original), Path(output); out.mkdir()
    old = json.loads((original / 'database.json').read_text())
    for name, b in old['files'].items(): checked(original / name, b)
    for name in NATIVE: shutil.copyfile(original / name, out / name)
    m = original / 'mapping.tsv'; rows = sum(1 for _ in m.open('rb'))
    ordered_join(m, out / 'target.lookup', out / 'target_mapping', out / 'ordered-proof.json',
                 binding(m), binding(out / 'target.lookup'), rows, 0)
    argv = [str(binary), 'createtaxdb', str(out / 'target'), str(out / 'tmp'), '--ncbi-tax-dump',
            str(original / 'dump'), '--tax-mapping-file', str(m), '--threads', '4']
    result = subprocess.run(argv, capture_output=True, text=True, timeout=120)
    (out / 'native.log').write_text(result.stdout + result.stderr); result.check_returncode()
    before = {n: b for n, b in old['files'].items() if n.startswith('target')}
    after = {f.name: binding(f) for f in out.iterdir() if f.is_file() and f.name.startswith('target')}
    if before != after: raise ValueError('Actual tiny native database byte equivalence failed')
    # Exercise all real reader refusal cases, without repeating any tiny fit.
    result = subprocess.run([sys.executable, '-I', '-B', '-m', 'unittest', 'discover', '-s',
         str(ROOT / 'tests'), '-p', 'test_e037_ordered_taxonomy_mapping.py', '-v'],
         capture_output=True, text=True, timeout=120)
    (out / 'strict-readers.log').write_text(result.stdout + result.stderr); result.check_returncode()
    write(out / 'completed.json', dict(status='PASS_ACTUAL_NATIVE_MAPPING_EQUIVALENCE', native_members=after,
          rows=rows, child_exit=0, malformed_and_empty_partial_refusal=True, tiny_fits_replayed=False))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--action', choices=['tiny', 'compile'], required=True)
    for n in ['binary', 'original', 'output']: p.add_argument('--' + n, type=Path, required=True)
    a = p.parse_args()
    if a.action == 'tiny': tiny(a.binary, a.original, a.output)
    else: finish(a.binary, a.original, a.output, json.loads((EXP / 'compiler-cache-lock.json').read_text()))

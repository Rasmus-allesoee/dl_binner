#!/usr/bin/env python3
"""Qualify and audit one native SemiBin2 BAM reference without benchmark truth."""
import argparse
import csv
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import random
import re
import shutil
import subprocess
import sys
import time
import urllib.request
import zipfile

sys.path.insert(0, str(Path(__file__).absolute().parent))
from e009_common import fasta
from e024_coverage import binding, write
from e039_semibin import SAMTOOLS, axes, sources
from e040_scope import BASE, EXP, GIB, RESERVE, SCOPE, bams, oral_inputs

PREPARED = EXP.parent / 'E039-genome-core-reassignment/semibin-plan.json'
LOCK = EXP / 'semibin-linux-py312.txt'
UV = dict(url='https://files.pythonhosted.org/packages/f3/f8/5c152350b1a6d0af019801f91a1bdeac854c33deb36275f6c934f0113cb5/uv-0.10.0-py3-none-manylinux_2_17_x86_64.manylinux2014_x86_64.whl',
          bytes=22_769_440, sha256='82b46db718763bf742e986ebbc7a30ca33648957a0dcad34382970b992f5e900')
NATIVE_TOOLS = ['samtools', 'bedtools', 'hmmsearch', 'prodigal']


def read(path):
    """Read an exclusive receipt created by the producer."""
    return json.loads(Path(path).read_text())


def isolated(root, threads=1):
    """Use a job-owned cache and single nested pools under four native workers."""
    env = {k: v for k, v in os.environ.items()
           if k not in ('PYTHONHOME', 'PYTHONPATH', 'PYTHONUSERBASE', 'LD_LIBRARY_PATH')}
    env.update(PYTHONNOUSERSITE='1', PYTHONUNBUFFERED='1', PYTHONDONTWRITEBYTECODE='1',
               UV_NO_CONFIG='1', UV_CACHE_DIR=str(root / 'uv-cache'),
               XDG_CACHE_HOME=str(root / 'xdg'), TMPDIR=str(root / 'tmp'),
               OMP_NUM_THREADS=str(threads), MKL_NUM_THREADS=str(threads),
               OPENBLAS_NUM_THREADS=str(threads), NUMEXPR_NUM_THREADS=str(threads))
    env['PATH'] = str(root / 'tools') + ':/usr/bin:/bin:/snap/bin'
    return env


def fetch(spec, destination):
    """Fetch one official wheel with an exact byte and SHA contract."""
    with urllib.request.urlopen(spec['url'], timeout=90) as stream, destination.open('xb') as out:
        if stream.status != 200 or int(stream.headers.get('Content-Length', -1)) != spec['bytes']:
            raise ValueError('Official wheel response size differs')
        shutil.copyfileobj(stream, out, 1024 ** 2)
    if binding(destination) != {k: spec[k] for k in ('bytes', 'sha256')}:
        raise ValueError('Official wheel bytes differ')


def binary_record(name, path, env):
    """Capture exact native executable and actual linked library identities."""
    version_flag = '-h' if name == 'hmmsearch' else ('-v' if name == 'prodigal' else '--version')
    p = subprocess.run([path, version_flag], env=env, capture_output=True, text=True, timeout=30)
    if p.returncode:
        raise ValueError(f'Native {name} version probe exited {p.returncode}: {p.stderr[-1000:]}')
    linkage = subprocess.run(['/usr/bin/ldd', path], env=env, capture_output=True,
                             text=True, timeout=30)
    if 'not found' in linkage.stdout or (linkage.returncode and not any(
            x in linkage.stdout + linkage.stderr for x in ['not a dynamic executable', 'statically linked'])):
        raise ValueError('Unresolved native executable: ' + name)
    libs = {x: dict(path=str(Path(x).resolve(strict=True)), **binding(Path(x).resolve(strict=True)))
            for x in re.findall(r'(/[^\s]+)\s+\(0x', linkage.stdout)}
    return dict(path=str(path), binding=binding(path), version=(p.stdout + p.stderr)[:4096], libraries=libs)


def tools(root, env):
    """Reuse installed native utilities, or extract only Ubuntu-signed packages locally."""
    result = {}
    bin_dir = root / 'tools'
    for name in NATIVE_TOOLS:
        candidates = [SAMTOOLS.parent / name, Path('/usr/bin') / name, Path('/usr/local/bin') / name]
        chosen = next((p for p in candidates if p.is_file()), None)
        if chosen is None:
            found = subprocess.check_output(
                ['/usr/bin/find', str(BASE / 'experiments/e009'), '-maxdepth', '9',
                 '-path', '*/bin/' + name], text=True, timeout=45).splitlines()
            chosen = next((Path(p) for p in sorted(found) if Path(p).is_file()), None)
        if chosen is None:
            # apt-get download verifies the published SHA256 against the host's
            # signed apt indices. Extract to this task's prefix, never install globally.
            package = 'hmmer' if name == 'hmmsearch' else name
            dest = root / ('ubuntu-' + package)
            dest.mkdir()
            subprocess.run(['/usr/bin/apt-get', 'download', package], cwd=dest,
                           env=env, check=True, timeout=120)
            deb, = dest.glob('*.deb')
            subprocess.run(['/usr/bin/dpkg-deb', '--extract', deb, dest],
                           check=True, timeout=45)
            chosen = dest / 'usr/bin' / name
            write(dest / 'archive.json', dict(package=binding(deb), package_file=deb.name))
        chosen = chosen.resolve(strict=True)
        result[name] = binary_record(name, chosen, env)
        (bin_dir / name).symlink_to(chosen)
    return result


def setup(root):
    """Build an owned hash-locked Linux CPU runtime and prove native CLI/imports."""
    root = Path(root)
    root.mkdir()
    for n in ('tmp', 'tools'):
        (root / n).mkdir()
    env = isolated(root)
    uvwheel = root / 'uv.whl'
    fetch(UV, uvwheel)
    uv = root / 'tools/uv'
    with zipfile.ZipFile(uvwheel) as z:
        name, = [n for n in z.namelist() if n.endswith('/scripts/uv')]
        uv.write_bytes(z.read(name))
    uv.chmod(0o755)
    versions = tools(root, env)
    prefix = root / 'env'
    subprocess.run([uv, 'venv', '--python', '/usr/bin/python3', prefix], check=True, env=env)
    py = prefix / 'bin/python'
    subprocess.run([uv, 'pip', 'sync', '--python', py, '--require-hashes', '--only-binary=:all:',
                    '--torch-backend', 'cpu', LOCK], check=True, env=env)
    return qualify_runtime(root, versions)


def qualify_runtime(root, versions, reuse=None):
    """Check actual runtime imports for both regular and namespace packages."""
    env = isolated(root)
    prefix = root / 'env'
    py = prefix / 'bin/python'
    uv = root / 'tools/uv'
    subprocess.run([uv, 'pip', 'check', '--python', py], check=True, env=env)
    source = read(PREPARED)
    command = [py, '-I', '-B', '-c', '''import importlib.metadata, json, os, sys
from pathlib import Path
import numpy, pandas, sklearn, torch, igraph, numexpr, SemiBin
import SemiBin.main as semibin_main
from threadpoolctl import threadpool_info
root=Path(sys.prefix).resolve()
assert sys.version_info[:2]==(3,12) and torch.version.cuda is None
assert importlib.metadata.version('semibin')=='2.6.1'
origins={x.__name__:str(Path(x.__file__).resolve()) for x in [numpy,pandas,sklearn,torch,igraph,numexpr,semibin_main]}
locations=tuple(Path(p).resolve() for p in SemiBin.__spec__.submodule_search_locations)
assert locations==(Path(semibin_main.__file__).resolve().parent,)
assert all(Path(p).is_relative_to(root) for p in origins.values())
assert torch.get_num_threads()==1 and all(p['num_threads']<=1 for p in threadpool_info())
print(json.dumps(dict(python=sys.version,interpreter=str(Path(sys.executable).resolve()),origins=origins,
                      package_root=str(locations[0]),argv_prefix=str(root),pools=threadpool_info(),
                      distributions={d.metadata['Name'].lower().replace('_','-'):d.version for d in importlib.metadata.distributions()})))
''']
    inventory = json.loads(subprocess.check_output(command, env=env, text=True, timeout=90))
    expected = dict(re.findall(r'^([a-z0-9-]+)==([^\s]+)', LOCK.read_text(), re.M))
    if inventory['distributions'] != expected:
        raise ValueError('Independent CPU runtime inventory differs from exact lock')
    installed = Path(inventory['package_root'])
    members = {n: binding(installed / n) for n in source['source_members']}
    if members != source['source_members']:
        raise ValueError('Installed SemiBin2 source differs from official locked release')
    binary = prefix / 'bin/SemiBin2'
    subprocess.run([binary, 'check_install', '--allow-missing-mmseqs2'], env=env, check=True, timeout=90)
    subprocess.run([binary, 'single_easy_bin', '--help'], env=env, check=True, timeout=60)
    value = dict(status='PASS', inventory=inventory, lock=binding(LOCK), release=members,
                 executable=binding(binary), tools=versions, uv=binding(uv),
                 host_python=binding(Path(inventory['interpreter'])), verified_reuse=reuse)
    write(root / 'runtime.json', value)
    return value


def reuse_setup(root, earlier):
    """Qualify the installed bytes of the exact failed namespace probe in place."""
    earlier = earlier.absolute()
    if root.exists() or earlier.parent != root.parent.parent:
        raise ValueError('Only the bound prior task root can supply the installed runtime')
    if (earlier / 'semibin-runtime/runtime.json').is_file():
        return reuse_qualified_setup(root, earlier)
    failure = earlier / 'semibin-e009/logs/runtime-setup.log'
    exit_file = failure.with_suffix('.exit.json')
    reason = "not 'NoneType'"
    text = failure.read_text()
    if ('Checked 32 packages' not in text or 'All installed packages are compatible' not in text
            or reason not in text or read(exit_file)['exit_code'] != 1):
        raise ValueError('Retained exact namespace failure and passed installation are missing')
    old = earlier / 'semibin-runtime'
    if (old / 'runtime.json').exists() or (earlier / 'semibin-e009/native').exists():
        raise ValueError('Recovery cannot replay accepted runtime or native results')
    uvwheel = old / 'uv.whl'
    if binding(uvwheel) != {k: UV[k] for k in ('bytes', 'sha256')}:
        raise ValueError('Retained official uv wheel differs')
    with zipfile.ZipFile(uvwheel) as z:
        member, = [n for n in z.namelist() if n.endswith('/scripts/uv')]
        expected_uv = z.read(member)
    actual_uv = (old / 'tools/uv').read_bytes()
    if actual_uv != expected_uv:
        raise ValueError('Retained actual uv executable differs from official wheel')
    root.mkdir()
    (root / 'env').symlink_to(old / 'env', target_is_directory=True)
    (root / 'tools').mkdir()
    (root / 'tmp').mkdir()
    (root / 'tools/uv').hardlink_to(old / 'tools/uv')
    env = isolated(root)
    versions = {}
    for name in NATIVE_TOOLS:
        path = (old / 'tools' / name).resolve(strict=True)
        (root / 'tools' / name).symlink_to(path)
        versions[name] = binary_record(name, path, env)
    py = root / 'env/bin/python'
    subprocess.run([py, '-I', '-B', '-c', """import base64, hashlib, importlib.metadata
from pathlib import Path
checked=0
for dist in importlib.metadata.distributions():
    for member in dist.files:
        b=member.hash
        if b is None: continue
        path=Path(member.locate())
        h=hashlib.new(b.mode)
        with path.open('rb') as f:
            for part in iter(lambda:f.read(1024*1024),b''):h.update(part)
        if base64.urlsafe_b64encode(h.digest()).decode().rstrip('=') != b.value:
            raise ValueError('Installed wheel RECORD content differs: '+str(path))
        checked+=1
if checked<1000:raise ValueError('Incomplete retained wheel member check')
print('verified retained wheel members', checked, flush=True)
"""], env=env, check=True, timeout=600)
    reuse = dict(status='PASS_VERIFIED_INSTALL_REUSE', original_failure=binding(failure),
                 original_exit=binding(exit_file), uv_wheel=binding(uvwheel),
                 prefix=str(old/'env'), wheel_records_rehashed=True, no_reinstall=True)
    return qualify_runtime(root, versions, reuse)


def reuse_qualified_setup(root, earlier):
    """Reuse the passed CPU environment and validate the actual tiny exports anew."""
    old = earlier / 'semibin-runtime'
    failed = earlier / 'semibin-e009/logs/actual-ten-BAM-tiny'
    log = failed.with_suffix('.log').read_text()
    if ((earlier / 'semibin-e009/native').exists()
            or read(failed.with_suffix('.exit.json'))['exit_code'] != 1
            or 'Binning finished' not in log or 'Unexpected native bin FASTA filename' not in log
            or read(earlier / 'semibin-e009/logs/runtime-reuse-qualification.exit.json')['exit_code'] != 0):
        raise ValueError('Previous tiny native producer and precise reader refusal required')
    runtime(old)
    for name in ('runtime.json', 'tiny/bins/data.csv', 'tiny/bins/contig_bins.tsv'):
        if not (old / name).is_file():
            raise ValueError('Incomplete original qualified environment or native fixture')
    root.mkdir()
    (root / 'env').symlink_to(old / 'env', target_is_directory=True)
    (root / 'tools').symlink_to(old / 'tools', target_is_directory=True)
    for n in ('tmp', 'tiny'):
        (root / n).mkdir()
    shutil.copyfile(old / 'runtime.json', root / 'runtime.json')
    if binding(old / 'runtime.json') != binding(root / 'runtime.json'):
        raise ValueError('Exact passed runtime receipt copy differs')
    runtime(root)
    actual = old / 'tiny'
    paths = [actual / f'sample-{i:02}.bam' for i in range(10)]
    cmd = argv(old / 'env/bin/SemiBin2', actual / 'fixture.fna', paths, actual / 'bins', tiny=True)
    result = audit(actual / 'fixture.fna', actual / 'bins', root / 'tiny',
                   min_bin=1_000, bam_paths=paths)
    if (len(result['pre']['bins']), len(result['post']['bins']), result['full_rows'], result['full_bp']) != (
            96, 96, 96, 599760):
        raise ValueError('Unexpected exact previous actual ten-BAM fixture shape')
    write(root / 'tiny/completed.json', dict(status='PASS_TINY_REAL_NATIVE', audit=binding(root / 'tiny/audit.json'),
          runtime=binding(root / 'runtime.json'), argv=cmd, earlier_native_log=binding(failed.with_suffix('.log')),
          earlier_audit_failure=binding(failed.with_suffix('.exit.json')),
          exact_native_fixture_read_only=True, no_tiny_replay_or_reinstall=True))
    print('E040_PASSED_RUNTIME_AND_ACTUAL_TINY_REUSED', len(result['post']['bins']), flush=True)
    return result


def runtime(root):
    """Refuse changed owned executables or consumed runtime dependencies."""
    r = read(root / 'runtime.json')
    if (r['status'] != 'PASS' or r['lock'] != binding(LOCK)
            or r['executable'] != binding(root / 'env/bin/SemiBin2')
            or any(binding(Path(r['inventory']['package_root']) / n) != b for n, b in r['release'].items())):
        raise ValueError('Prepared SemiBin2 runtime differs')
    for name, tool in r['tools'].items():
        location = (root / 'tools' / name).resolve(strict=True)
        if str(location) != tool['path'] or binding(location) != tool['binding']:
            raise ValueError('Native dependency differs: ' + name)
        if any(binding(v['path']) != {k: v[k] for k in ('bytes', 'sha256')}
               for v in tool['libraries'].values()):
            raise ValueError('Native dependency library differs: ' + name)
    return root / 'env/bin/SemiBin2'


def expected_fasta(unit):
    """Return the pinned source assembly, with full raw DNA before eligibility."""
    if unit == 'semibin-e009':
        name, proof, _ = sources()
    else:
        name = oral_inputs('/unused', '/unused')['fasta']
        lock = read(EXP.parent / 'E035-confidence-taxonomy/reuse-lock.json')
        proof = lock['external_files'][name]
    return Path(name), proof


def input_axis(assembly, samtools):
    """Read the full FASTA in source order, including explicit zero-length records."""
    from e024_coverage import axis
    ids, lengths = axis(assembly)
    return list(zip(ids, lengths, strict=True))


def sorted_bam(path, samtools, axis, output, proof):
    """Prove EOF, exact ordered reference dictionary and full decode/sort by indexing."""
    if binding(path) != proof:
        raise ValueError('BAM full-byte binding differs: ' + str(path))
    subprocess.run([samtools, 'quickcheck', '-v', path], check=True, timeout=120)
    header = subprocess.check_output([samtools, 'view', '-H', path], text=True, timeout=180)
    if axes(header) != axis:
        raise ValueError('BAM and source assembly axes differ: ' + str(path))
    # CSI creation sequentially decodes every alignment and refuses out-of-order
    # positions. The new scratch CSI is not written beside the accepted BAM.
    subprocess.run([samtools, 'index', '-@', '3', '-c', '-o', output / 'decode.csi', path],
                   check=True, timeout=2700)
    uri = str(path)
    value = dict(status='PASS', path=uri, bam=proof, header_SHA256=hashlib.sha256(header.encode()).hexdigest(),
                 ordered_references=len(axis), coordinate_index_and_full_decode=binding(output / 'decode.csi'))
    write(output / 'bam.json', value)
    return value


def prepare_input(unit, shared, target, index):
    """Verify one original E009 BAM or restore and sort one exact Oral generation."""
    t0 = time.monotonic()
    runtime(shared)
    assembly, expected = expected_fasta(unit)
    records, admitted = bams(unit)
    if binding(assembly) != expected:
        raise ValueError('Original FASTA differs')
    record = records[index]
    target.mkdir()
    axis = input_axis(assembly, SAMTOOLS)
    if len(axis) != admitted['rows'] or sum(length for _, length in axis) != admitted['bp']:
        raise ValueError('Full assembly length/ID population differs')
    if record['sorted']:
        path = Path(record['source'])
        want = {k: record[k] for k in ('sha256', 'bytes')}
    else:
        from e033_measure import sort_stream
        from e034_pilot import object_metadata
        uri, generation = record['source'].rsplit('#', 1)
        meta, _ = object_metadata(uri, generation)
        if (int(meta['size']) != record['bytes'] or meta['crc32c'] != record['crc32c']
                or meta['storageClass'] != 'STANDARD' or shutil.disk_usage(target).free < RESERVE + 16 * GIB):
            raise ValueError('Private Oral BAM generation, size, CRC or sort headroom differs')
        path = sort_stream(record, target / 'sort', SAMTOOLS, '/snap/bin/gcloud')
        want = read(target / 'sort/sort.json')['sorted']
    value = sorted_bam(path, SAMTOOLS, axis, target, want)
    write(target / 'closed.json', dict(value, frozen=record, sample=record['sample'],
                                     wall_seconds=time.monotonic() - t0,
                                     restored_and_sorted=not record['sorted']))


def argv(binary, assembly, paths, out, tiny=False):
    """Render the single frozen self-supervised short-read CLI on the admitted BAMs."""
    cmd = [str(binary), 'single_easy_bin', '--input-fasta', str(assembly), '--input-bam',
           *map(str, paths), '--output', str(out), '--engine', 'cpu', '--sequencing-type',
           'short_read', '--self-supervised', '--processes', '4', '--random-seed', '11',
           '--write-pre-reclustering-bins', '--orf-finder', 'fast-naive']
    return cmd + (['--epochs', '1', '--minfasta-kbs', '1'] if tiny else [])


def audit(assembly, work, output, min_bin=200_000, bam_paths=None):
    """Independently read actual emitted DNA and account for every original row."""
    from e024_coverage import axis
    ids, lengths = axis(assembly)
    source = {q: (len(seq), hashlib.sha256(seq.encode()).hexdigest()) for q, seq in fasta(assembly)}
    if list(source) != ids or [source[q][0] for q in ids] != list(lengths):
        raise ValueError('Complete FASTA records differ')
    # Native table has one row for each actually admitted contig. Its index
    # distinguishes length/feature exclusions from later bin-size/label outcomes.
    with (work / 'data.csv').open(newline='') as f:
        lines = csv.reader(f)
        header = next(lines)
        if len(header) != 147 or header[0] != '' or not all(x.endswith('_cov') for x in header[-10:]):
            raise ValueError('Expected native composition and ten ordered mean-depth columns')
        if bam_paths is not None and header[-10:] != [str(p) + '_cov' for p in bam_paths]:
            raise ValueError('Native sample order differs from the exact ordered BAM arguments')
        eligible = set()
        for row in lines:
            if len(row) != len(header) or row[0] in eligible or row[0] not in source:
                raise ValueError('Native eligibility file differs from full assembly')
            eligible.add(row[0])
    with (work / 'data_split.csv').open(newline='') as f:
        lines = csv.reader(f)
        split_header = next(lines)
        if len(split_header) != len(header) or split_header[-10:] != header[-10:]:
            raise ValueError('Native split-half feature/coverage columns differ')
        splits = {}
        for row in lines:
            parent, _, half = row[0].rpartition('_') if row else ('', '', '')
            if len(row) != len(header) or parent not in source or half not in ('1', '2'):
                raise ValueError('Native split row has foreign axes')
            bit = 1 if half == '1' else 2
            if splits.get(parent, 0) & bit:
                raise ValueError('Duplicate native split-half row')
            splits[parent] = splits.get(parent, 0) | bit
        n_split = 2 * len(splits)
        if not n_split or any(bitmask != 3 for bitmask in splits.values()):
            raise ValueError('Native paired split-row population is empty/malformed')
    results = {}
    for stage, folder in [('pre', 'output_prerecluster_bins'), ('post', 'output_recluster_bins')]:
        directory = work / folder
        if not directory.is_dir():
            raise ValueError('Required native pre/final directory missing: ' + folder)
        partition = {}
        by_bin = {}
        for file in sorted(directory.iterdir()):
            # single_easy_bin resolves its default output tag to SemiBin.
            match = re.fullmatch(r'SemiBin_(\d+)\.fa\.gz', file.name)
            if not match or file.is_symlink():
                raise ValueError('Unexpected native bin FASTA filename')
            label, = match.groups()
            bp, count = 0, 0
            for q, seq in fasta(file):
                if (q not in eligible or q in partition
                        or source[q] != (len(seq), hashlib.sha256(seq.encode()).hexdigest())):
                    raise ValueError('External bin duplication, sequence or eligibility differs')
                partition[q] = int(label)
                bp += len(seq)
                count += 1
            if bp < min_bin:
                raise ValueError('Native emission violates the declared bin floor')
            by_bin[label] = dict(bp=bp, contigs=count, file=binding(file))
        if stage == 'post':
            with (work / 'contig_bins.tsv').open(newline='') as f:
                rows = csv.DictReader(f, delimiter='\t')
                native = {r['contig']: int(r['bin']) for r in rows}
            if native.keys() != eligible or any(native[q] != label for q, label in partition.items()):
                raise ValueError('Native final labels/FASTA membership differs')
        assigned_bp = sum(source[q][0] for q in partition)
        eligible_bp = sum(source[q][0] for q in eligible)
        target = output / (stage + '-full-assignments.tsv')
        with target.open('x') as stream:
            stream.write('contig_id\tlength_bp\tbin_id\tstatus\n')
            for q, length in zip(ids, lengths, strict=True):
                label = partition.get(q)
                status = 'assigned' if label is not None else ('unassigned' if q in eligible else 'excluded')
                stream.write(f'{q}\t{length}\t{label if label is not None else ""}\t{status}\n')
        results[stage] = dict(bins=by_bin, partition=binding(target), assigned=len(partition),
                              assigned_bp=assigned_bp, eligible=len(eligible), eligible_bp=eligible_bp,
                              unassigned=len(eligible) - len(partition), unassigned_bp=eligible_bp - assigned_bp,
                              excluded=len(ids) - len(eligible), excluded_bp=sum(lengths) - eligible_bp)
    result = dict(status='PASS', actual_fasta=binding(assembly), full_rows=len(ids),
                  full_bp=sum(lengths), coverage_columns=header[-10:], paired_split_rows=n_split,
                  data=binding(work / 'data.csv'), split=binding(work / 'data_split.csv'),
                  min_native_length_observed=min(source[q][0] for q in eligible),
                  pre=results['pre'], post=results['post'], truth_accessed=False)
    write(output / 'audit.json', result)
    return result


def tiny(shared, out):
    """Run the official Linux CPU implementation on real tiny ten-BAM inputs."""
    binary = runtime(shared)
    out.mkdir()
    samtools = shared / 'tools/samtools'
    assembly = out / 'fixture.fna'
    rng = random.Random(11)
    records = [(f'fixture_{n:03}', ''.join(rng.choices('ACGT', k=6_200 + n)))
               for n in range(96)]
    with assembly.open('x') as f:
        for q, dna in records:
            f.write(f'>{q}\n{dna}\n')
    header = '@HD\tVN:1.6\tSO:coordinate\n' + ''.join(
        f'@SQ\tSN:{q}\tLN:{len(dna)}\n' for q, dna in records)
    paths = []
    for sample in range(10):
        sam = out / f'sample-{sample:02}.sam'
        with sam.open('x') as f:
            f.write(header)
            for ix, (q, dna) in enumerate(records):
                for j in range(1 + (sample + ix) % 7):
                    start = 80 + j * 720
                    f.write(f'read_{sample}_{ix}_{j}\t0\t{q}\t{start+1}\t60\t120M\t*\t0\t0\t'
                            f'{dna[start:start+120]}\t{"I"*120}\n')
        bam = sam.with_suffix('.bam')
        subprocess.run([samtools, 'view', '-b', '-o', bam, sam], check=True, timeout=30)
        paths.append(bam)
    cmd = argv(binary, assembly, paths, out / 'bins', tiny=True)
    subprocess.run(cmd, env=isolated(shared), check=True, timeout=900)
    result = audit(assembly, out / 'bins', out, min_bin=1_000, bam_paths=paths)
    if not result['pre']['bins'] or not result['post']['bins']:
        raise ValueError('Tiny native fixture must exercise both emitted FASTA paths')
    write(out / 'completed.json', dict(status='PASS_TINY_REAL_NATIVE', audit=binding(out / 'audit.json'),
                                      runtime=binding(shared / 'runtime.json'), argv=cmd))


def fit(unit, shared, out, deadline):
    """Require the ten native input seals and a measured complete-schedule case."""
    binary = runtime(shared)
    tiny = read(shared / 'tiny/completed.json')
    if tiny['status'] != 'PASS_TINY_REAL_NATIVE' or tiny['runtime'] != binding(shared / 'runtime.json'):
        raise ValueError('Actual native tiny training and output gate required')
    assembly, expected = expected_fasta(unit)
    records, _ = bams(unit)
    proofs = [read(out / f'bam-{i:02}/closed.json') for i in range(len(records))]
    if any(x['frozen'] != y or x['status'] != 'PASS' or Path(x['path']).stat().st_size != x['bam']['bytes']
           for x, y in zip(proofs, records, strict=True)) or expected != binding(assembly):
        raise ValueError('One or more full native inputs changed')
    # Tiny is an interface check, not a scaling claim. Reserve time for the
    # native BAM rescan, training and construction from the actual bytes.
    remaining = deadline - time.time()
    ingest = sum(p['wall_seconds'] for p in proofs)
    fit_seconds = max(2100, ingest * .75 + 1800) if unit == 'semibin-e009' else max(7200, ingest + 3600)
    required = fit_seconds + SCOPE[unit]['delivery']
    projection = dict(status='PASS' if remaining >= required else 'REFUSED',
                      fit_and_audit_guard_seconds=fit_seconds, delivery_seconds=SCOPE[unit]['delivery'],
                      available_seconds=remaining, actual_serial_input_seconds=ingest,
                      source_BAM_bytes=sum(r['bytes'] for r in records), truth_accessed=False)
    write(out / 'fit-admission.json', projection)
    if remaining < required or shutil.disk_usage(out).free < RESERVE + 6 * GIB:
        raise ValueError('The measured native reference and delivery do not fit')
    cmd = argv(binary, assembly, [x['path'] for x in proofs], out / 'native')
    write(out / 'native-argv.json', cmd)
    subprocess.run(cmd, env=isolated(shared), check=True)
    value = audit(assembly, out / 'native', out, bam_paths=[p['path'] for p in proofs])
    if value['actual_fasta'] != expected:
        raise ValueError('Assembly changed during the native reference')
    return value


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=['setup', 'reuse-setup', 'tiny', 'bam', 'fit'])
    p.add_argument('--shared', type=Path, required=True)
    p.add_argument('--out', type=Path)
    p.add_argument('--earlier', type=Path)
    p.add_argument('--unit', choices=['semibin-e009', 'semibin-oral'])
    p.add_argument('--index', type=int)
    p.add_argument('--deadline', type=float)
    a = p.parse_args()
    if a.action == 'setup':
        setup(a.shared)
    elif a.action == 'reuse-setup':
        reuse_setup(a.shared, a.earlier)
    elif a.action == 'tiny':
        tiny(a.shared, a.out)
    elif a.action == 'bam':
        prepare_input(a.unit, a.shared, a.out, a.index)
    else:
        fit(a.unit, a.shared, a.out, a.deadline)

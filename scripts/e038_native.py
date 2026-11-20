#!/usr/bin/env python3
"""Close E038 native transport, matched pilot and retained-input contracts."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import time
import urllib.request

sys.path.insert(0, str(Path(__file__).absolute().parent))
from e024_coverage import binding, write
from e038_metabuli_reference import EXP, time_left


def transport(output, deadline):
    """Exercise the declared HTTPS reader before allowing the two large transfers."""
    files = json.loads((EXP / 'reference-lock.json').read_text())['publisher_files']
    proof = {}
    for name, spec in files.items():
        records = []
        size = spec['bytes']
        if size >= 1024 ** 3:
            for start, end in [(0, 4 * 1024 ** 2 - 1), (size - 8, size - 1)]:
                headers = {'Range': f'bytes={start}-{end}', 'Accept-Encoding': 'identity'}
                request = urllib.request.Request(spec['url'], headers=headers)
                begin = time.monotonic()
                with urllib.request.urlopen(request, timeout=min(45, time_left(deadline))) as r:
                    expected = f'bytes {start}-{end}/{size}'
                    if r.status != 206 or r.headers.get('Content-Range') != expected:
                        raise ValueError('Bounded native source range differs: ' + name)
                    if len(r.read(end-start+2)) != end-start+1:
                        raise ValueError('Bounded native source response is truncated: ' + name)
                records.append(dict(range=expected, seconds=time.monotonic() - begin))
        request = urllib.request.Request(spec['url'], headers={'Accept-Encoding': 'identity'})
        with urllib.request.urlopen(request, timeout=min(45, time_left(deadline))) as r:
            if (r.status != 200 or int(r.headers.get('Content-Length', '-1')) != size
                    or r.headers.get('Content-Encoding', 'identity') != 'identity'):
                raise ValueError('Native full GET status/length differs: ' + name)
            if len(r.read(min(32768, size))) != min(32768, size):
                raise ValueError('Native initial full GET bytes differ: ' + name)
        proof[name] = dict(full_get_status=200, length=size, ranges=records)
        print('E038_PUBLISHER_TRANSPORT_PASS', name, size, flush=True)
    write(output, dict(status='PASS', members=proof, full_GB_payload_retained=False))


def linker(binary, payload, output, retained=None):
    """Supply the two archive-signed GCC runtime members without changing the host."""
    import platform
    from dl_binner.taxonomy.metabuli import VERSION
    lock = json.loads((EXP / 'ubuntu-loader-lock.json').read_text())
    os_release = dict(x.split('=', 1) for x in Path('/etc/os-release').read_text().splitlines() if '=' in x)
    if platform.machine() != 'x86_64' or os_release.get('VERSION_CODENAME', '').strip('"') != 'noble':
        raise ValueError('The pinned Ubuntu 24.04 x86-64 loader scope differs')
    output.mkdir()
    lib = (retained or output) / 'usr/lib/x86_64-linux-gnu'
    expected = {}
    for package in lock['packages']:
        filename = Path(package['url']).name
        deb = payload / filename
        if binding(deb) != package['binding']:
            raise ValueError('Archive-signed native package bytes differ')
        if retained is None:
            subprocess.run(['/usr/bin/dpkg-deb', '--extract', deb, output], check=True, timeout=30)
        soname = lib / package['soname']
        target = soname.resolve(strict=True)
        if (target != lib / package['member'] or binding(target) != package['library']):
            raise ValueError('Resolved library link or exact member differs')
        expected[package['soname']] = dict(path=str(target), binding=binding(target))
    env = dict(os.environ, LD_LIBRARY_PATH=str(lib))
    version = subprocess.run([binary, '--help'], env=env, capture_output=True,
                             text=True, timeout=30)
    banner = version.stdout + version.stderr
    (output / 'version.log').write_text(banner)
    if version.returncode or 'metabuli Version: ' + VERSION not in banner.splitlines():
        raise ValueError('Metabuli native linked source commit differs')
    actual = subprocess.run(['/usr/bin/ldd', binary], env=env, capture_output=True,
                            text=True, check=True, timeout=30)
    (output / 'ldd.log').write_text(actual.stdout + actual.stderr)
    if 'not found' in actual.stdout or actual.stderr:
        raise ValueError('Metabuli has unresolved native shared libraries')
    resolved = {}
    for name, location in re.findall(r'^\s*(\S+)\s+=>\s+(/\S+)\s+\(', actual.stdout, re.M):
        target = Path(location).resolve(strict=True)
        resolved[name] = dict(path=str(target), binding=binding(target))
    if any(resolved.get(k) != b for k, b in expected.items()):
        raise ValueError('Native Metabuli resolved a foreign provider library')
    write(output / 'completed.json', dict(status='PASS_NATIVE_LOADER', lock=binding(
          EXP / 'ubuntu-loader-lock.json'), binary=binding(binary), actual_loaded=resolved,
          library_path=str(lib), version=binding(output / 'version.log'), source_commit=VERSION,
          retained_library_members=retained is not None,
          no_system_or_numerical_prefix_modification=True))


def complete_prior_pilot(previous, rows, locked, destination):
    """Prove absent historical calls from the reducer that actually fed the TSV."""
    from dl_binner.taxonomy.classifier import VERSION
    from dl_binner.taxonomy.normalization import complete

    for name, expected in locked['files'].items():
        if binding(previous / name) != expected:
            raise ValueError('Closed E037 pilot member differs: ' + name)
    lookup = previous / 'queryDB.lookup'
    if binding(lookup) != locked['lookup']:
        raise ValueError('Retained E037 native query lookup differs')
    log = (previous / 'taxonomy.log').read_text()
    commands = [shlex.split(line) for line in log.splitlines()
                if line.startswith('aggregatetaxweights ')]
    if len(commands) != 1 or len(commands[0]) < 6:
        raise ValueError('Expected exactly one executed E037 reducer invocation')
    reducer = Path(commands[0][2]).with_suffix('.index')
    if (reducer.name != 'orfs_h_swapped.index' or reducer.parent.parent != previous / 'tmp'
            or not reducer.parent.name.isdecimal() or reducer.resolve(strict=True) != reducer
            or Path(commands[0][5]) != previous / 'taxa'):
        raise ValueError('E037 reducer is outside its exact native command path')
    for name, argv in [
        ('taxonomy', ['taxonomy', str(previous / 'queryDB'), commands[0][1],
                      str(previous / 'taxa'), str(previous / 'tmp')]),
        ('createtsv', ['createtsv', str(previous / 'queryDB'), str(previous / 'taxa'),
                       str(previous / 'taxonomy.tsv')]),
    ]:
        receipt = json.loads((previous / (name + '.exit.json')).read_text())
        program_log = (previous / (name + '.log')).read_text()
        if (receipt['exit_code'] != 0 or receipt['argv'][1:1 + len(argv)] != argv
                or VERSION not in program_log):
            raise ValueError('E037 native producer provenance differs: ' + name)

    destination.mkdir()
    for member, target in [(lookup, 'queryDB.lookup'), (reducer, reducer.name)]:
        (destination / target).hardlink_to(member)
    index = destination / 'sample-index.json'
    write(index, dict(rows=rows))
    full = destination / 'E037-complete.tsv'
    proof = complete(previous / 'taxonomy.tsv', index, destination / lookup.name,
                     destination / reducer.name, full)
    absent = set(proof['zero_ORF_queries'])
    if [row for row in rows if row['query'] in absent] != locked['raw_absent']:
        raise ValueError('Proven reducer complement differs from inspected E037 omissions')
    write(destination / 'producer.json', dict(reducer=str(reducer), actual_native_source=VERSION,
          old_pilot=locked['files'], complete_record=binding(full.with_suffix('.completion.json')),
          no_retained_ORF_bp=sum(r['length'] for r in rows if r['query'] in absent)))
    return full, proof


def compare_pilot(pilot, previous, database, output, qualified=None):
    """Compare matching old/new classifications by names and ranks, outside truth."""
    from dl_binner.taxonomy.metabuli import parse
    from dl_binner.taxonomy.metabuli_tree import read_dump
    from dl_binner.taxonomy.tree import RANKS
    from e038_metabuli import LENGTH_BOUNDS
    new = json.loads((pilot / 'sample.json').read_text())
    old = json.loads((previous / 'sample.json').read_text())
    reuse = json.loads((EXP / 'reuse-lock.json').read_text())
    if (binding(previous / 'sample.json') != reuse['native_prior_sample']
            or binding(previous / 'taxonomy.tsv') != dict(bytes=836334, sha256=
               '63883de6d66823fb67a03563dd868b8107575faadf0b274001b285b0925d86fa')
            or new['source_index'] != old['full_query_index']):
        raise ValueError('Closed E037 matched pilot bytes differ')
    rows = new['rows']
    old_axis = {r['query']: r for r in old['rows']}
    if len(old_axis) != len(rows) or any(old_axis.get(r['query']) != r for r in rows):
        raise ValueError('Metabuli and E037 pilot DNA populations differ')
    raw_old = previous / 'taxonomy.tsv'
    completion = None
    if qualified is not None:
        raw_old, completion = complete_prior_pilot(previous, rows, qualified['E037_closed_pilot'],
                                                   output.with_suffix(''))
    old_calls = {}
    with raw_old.open() as stream:
        for line in stream:
            query, node, rank, name, *_ = line.rstrip('\n').split('\t')
            if query in old_calls or query not in old_axis:
                raise ValueError('Duplicate or foreign prior pilot row')
            old_calls[query] = (rank, name) if int(node) > 1 and rank in RANKS else None
    if set(old_calls) != set(old_axis):
        raise ValueError('Incomplete E037 pilot output axis')
    no_retained_orf = set() if completion is None else set(completion['zero_ORF_queries'])
    hierarchy = read_dump(database / 'taxonomyDB')
    tree = hierarchy[0]
    raw = pilot / 'warm/native/parent_classifications.tsv'
    values = parse(raw, rows, hierarchy)
    strata = {i: Counter() for i in LENGTH_BOUNDS[:-1]}
    ranks = {r: Counter() for r in RANKS}
    for row, path, confidence in zip(rows, values['paths'], values['confidence']):
        start = max(x for x in LENGTH_BOUNDS[:-1] if x <= row['length'])
        counts = strata[start]
        call = old_calls[row['query']]
        counts['rows'] += 1
        counts['bp'] += row['length']
        counts['Metabuli_ranked'] += bool(confidence > 0)
        counts['E037_ranked'] += bool(call)
        counts['E037_no_retained_ORF'] += row['query'] in no_retained_orf
        if call:
            rank, name = call
            node = path[RANKS.index(rank)]
            if node:
                metric = 'agree' if tree.nodes[node]['name'] == name else 'disagree'
                counts[metric] += 1
                ranks[rank][metric] += 1
            else:
                counts['Metabuli_lacks_E037_terminal_rank'] += 1
    write(output, dict(status='PASS', rows=len(rows), strata=strata, old_terminal_rank=ranks,
          E037_sample=binding(previous / 'sample.json'), E037_raw=binding(previous / 'taxonomy.tsv'),
          Metabuli_raw=binding(raw), same_query_ID_length_DNA_hash_population=True,
          E037_raw_queries=len(rows) if completion is None else completion['raw_queries'],
          E037_no_retained_ORF_queries=[] if completion is None else completion['zero_ORF_queries'],
          E037_completion=None if completion is None else binding(raw_old.with_suffix('.completion.json')),
          cross_classifier_agreement_only=True, truth_accessed=False))


def original(plan, output):
    """Bind and check the same accepted input bytes before and after consumption."""
    from e037_native import original_inputs
    from e038_compare import UNIT, freeze
    from dl_binner.taxonomy.metabuli import query_axis
    p = json.loads(plan.read_text())
    e = p['units'][UNIT]
    reuse = json.loads((EXP / 'reuse-lock.json').read_text())
    old = json.loads((EXP.parent / 'E033-multiscale-bam/reuse-lock.json').read_text())
    ref = json.loads((EXP.parent / 'E035-confidence-taxonomy/retained-output-lock.json').read_text())[UNIT]
    checkpoint, embedding = Path(e['checkpoint']), Path(e['embeddings'])
    actual = dict(checkpoint=binding(checkpoint), metadata=binding(checkpoint.with_suffix('.json')))
    if any(old['E031_states'][UNIT][k] != b for k, b in actual.items()) or any(binding(q) != ref['embed/' + q.name]
            for q in [embedding, embedding.with_suffix('.json')]):
        raise ValueError('Original E031 learned state or vectors differ')
    query = Path(reuse['query_index'])
    if binding(query) != reuse['exact_retained_query_index']:
        raise ValueError('Original opaque query index differs')
    dna, _, _, _ = query_axis(query, e['features'])
    names = original_inputs(plan, output.with_name(output.stem + '-external.json'))
    write(output, dict(status='PASS', external=names, checkpoint=actual,
          embedding=binding(embedding), index=binding(query), query=binding(dna), source=freeze()))


def annotation_status(plan, output):
    """Use label-free evidence yield and verify the exact accepted null when needed."""
    from e037_control import fallback
    from e038_compare import UNIT
    from dl_binner.multiview.views import load
    from dl_binner.taxonomy.annotations import read
    p = json.loads(plan.read_text())
    e = p['units'][UNIT]
    d, _ = load(e['features'])
    a, _, _ = read(e['annotations'], e['features'])
    keep = d['eligible'] & (a['confidence'] > 0)
    value = dict(status='ANNOTATION_AVAILABLE', informative_rows=int(keep.sum()),
                 informative_bp=int(d['lengths'][keep].sum()), eligible_rows=int(d['eligible'].sum()),
                 full_rows=len(keep), annotations=binding(Path(e['annotations']) / 'completed.json'))
    if not keep.any():
        cache = Path(json.loads((EXP / 'reuse-lock.json').read_text())['baseline_cache'])
        receipt = json.loads((cache / 'stream-admission.json').read_text())
        prefix = 'work/' + UNIT + '/'
        members = {n: b for n, b in receipt['restored_members'].items() if n.startswith(prefix)}
        if not members or any(binding(cache / n) != b for n, b in members.items()):
            raise ValueError('Exact accepted E032 fallback receiver differs')
        root = Path(p['work']) / UNIT
        for name in ['student-embed', 'student-graph', 'select', 'audit']:
            target = root / name
            target.mkdir(parents=True, exist_ok=False)
            fallback(dict(p, baseline_cache=str(cache)), UNIT, name, target)
        value.update(status='PASS_EXACT_ACCEPTED_FALLBACK', new_fit=False,
                     baseline_rescored=False, fallback_members=len(members))
    write(output, value)


def main():
    """Expose native probes that never score, change cloud resources or train."""
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--action', choices=['transport', 'pilot', 'original', 'annotation', 'linker'], required=True)
    p.add_argument('--output', type=Path, required=True)
    for name in ['pilot', 'previous', 'database', 'plan', 'binary', 'payload', 'retained']:
        p.add_argument('--' + name, type=Path)
    p.add_argument('--deadline', type=float)
    p.add_argument('--qualified-closure', type=Path)
    a = p.parse_args()
    if a.action == 'transport':
        transport(a.output, a.deadline)
    elif a.action == 'pilot':
        qualified = json.loads(a.qualified_closure.read_text()) if a.qualified_closure else None
        compare_pilot(a.pilot, a.previous, a.database, a.output, qualified)
    elif a.action == 'original':
        original(a.plan, a.output)
    elif a.action == 'annotation':
        annotation_status(a.plan, a.output)
    else:
        linker(a.binary, a.payload, a.output, a.retained)


if __name__ == '__main__':
    main()

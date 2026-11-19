"""Pinned indexed parent-DNA annotation and a shared, feature-independent raw cache."""
import hashlib
import json
from pathlib import Path
import subprocess
import time

import numpy as np

from ..context.tokens import binding
from ..io import id_digest, save_arrays, write_json
from ..multiview.views import load
from .metabuli_tree import read_dump

VERSION = 'a65c014fa739d61fdea7db727eb4988b8d8c0f6a'
PROVIDER = 'metabuli_1.1.1'
POLICY = 'metabuli_best_species_score_half_for_native_tie_lca_v1'
OPTIONS = ('--seq-mode', '1', '--lineage', '0', '--accession-level', '0',
           '--min-score', '0', '--min-sp-score', '0', '--min-cov', '0',
           '--min-cons-cnt', '4', '--min-cons-cnt-euk', '9', '--tie-ratio', '0.95',
           '--match-per-kmer', '4', '--mask', '0')
HEADER = '#query_id\tname\ttaxID\tquery_length\tscore\trank\ttaxID:match_count\n'


def run(binary, arguments, root, label, timeout):
    """Run one native child under the remaining clock, retaining its actual exit."""
    root = Path(root)
    argv = [str(Path(binary).absolute()), *map(str, arguments)]
    start = time.monotonic()
    timed_out = False
    code = None
    with (root / (label + '.log')).open('x') as log:
        try:
            code = subprocess.run(argv, cwd=root, stdout=log, stderr=subprocess.STDOUT,
                                  timeout=timeout).returncode
        except subprocess.TimeoutExpired:
            timed_out = True
        finally:
            receipt = dict(argv=argv, exit_code=code, timed_out=timed_out,
                           wall_seconds=time.monotonic() - start)
            write_json(root / (label + '.exit.json'), receipt)
    if code != 0:
        raise RuntimeError(f'Metabuli {label} did not complete. See {root / (label + ".log")}')
    return receipt


def query_axis(query_index, features, fasta=None):
    """Verify full ordered IDs and DNA hashes against the consuming feature cache.

    A different depth binding may reuse the raw classifier cache only if its DNA
    and input assembly bytes agree. This does not rebind the old annotation seal.
    """
    path = Path(query_index)
    index = json.loads(path.read_text())
    data, meta = load(features)
    rows = index['rows']
    ids = data['ids'].tolist()
    if (index['kind'] != 'taxonomy_query_index' or index['version'] != 1
            or index['ids_sha256'] != id_digest(ids)
            or index['fasta']['sha256'] != meta['fasta_sha256']
            or (fasta is not None and index['fasta'] != binding(fasta))
            or len(rows) != len(ids)):
        raise ValueError('Metabuli query/full-feature axis differs')
    query = path.parent / 'queries.fna'
    if binding(query) != index['query']:
        raise ValueError('Metabuli query FASTA bytes differ')
    with query.open('rb') as stream:
        for i, (row, ident, length, sha) in enumerate(zip(
                rows, ids, data['lengths'].tolist(), data['sequence_sha256'].tolist())):
            q = f'q{i:09d}'
            wanted = dict(query=q, id=ident, length=length, sha256=sha, queried=bool(length))
            if row != wanted:
                raise ValueError('Metabuli query contig ID, length or DNA hash differs')
            if length:
                header, dna = stream.readline(), stream.readline()
                if (header != f'>{q}\n'.encode() or not dna.endswith(b'\n')
                        or len(dna) != length + 1 or hashlib.sha256(dna[:-1]).hexdigest() != sha):
                    raise ValueError('Actual opaque Metabuli query changed')
        if stream.read(1):
            raise ValueError('Foreign DNA in Metabuli query FASTA')
    return query, index, data, meta


def effective_length(length):
    """Mirror the native single-end getMaxCoveredLength, including short no-hits."""
    return length - (3, 4, 2)[length % 3]


def interpretation(paths, taxids, scores, matches, lengths):
    """Derive one deterministic confidence/state vector from native evidence.

    The score summarizes matched best-species paths over effective DNA length.
    An LCA tie has no native best-species count list and receives half the
    score on its shared ranked path. These values are residual weights, not
    probabilities or ORF votes. No usable rank gives exact intrinsic fallback.
    """
    known = paths.any(axis=1)
    states = np.full(len(paths), 'no_hit', dtype='<U24')
    states[lengths == 0] = 'zero_length'
    states[(taxids > 0) & ~known] = 'root_conflict'
    states[known] = 'partial'
    states[known & (paths[:, -1] > 0)] = 'classified'
    states[known & (matches == 0)] = 'ambiguous_partial'
    weights = np.where(known, scores * np.where(matches > 0, 1.0, 0.5), 0).astype(np.float32)
    return weights, states


def parse(raw, rows, hierarchy):
    """Read exact native TSV and keep every parent, with no missing-row fallback."""
    tree, projected, ranks = hierarchy
    expected = {r['query']: i for i, r in enumerate(rows) if r['queried']}
    if len(expected) != sum(r['queried'] for r in rows):
        raise ValueError('Duplicate Metabuli query IDs')
    n = len(rows)
    taxids, lengths, matches = (np.zeros(n, np.int64) for _ in range(3))
    scores = np.zeros(n, np.float32)
    labels = np.zeros((n, 7), np.int32)
    seen = set()
    with Path(raw).open() as stream:
        if stream.readline() != HEADER:
            raise ValueError('Foreign Metabuli native header')
        for line in stream:
            fields = line.rstrip('\n').split('\t')
            if len(fields) < 2 or fields[1] not in expected or fields[1] in seen:
                raise ValueError('Duplicate, foreign or omitted-query Metabuli row')
            flag, query = fields[:2]
            if not ((flag == '1' and len(fields) == 7) or
                    (flag == '0' and len(fields) == 8 and fields[5:] == ['-', '-', ''])):
                raise ValueError('Malformed Metabuli native row')
            node, effective = map(int, fields[2:4])
            score = float(fields[4])
            i = expected[query]
            if effective != effective_length(rows[i]['length']) or not 0 <= score <= 1:
                raise ValueError('Metabuli native length or score differs')
            if flag == '0':
                if node != 0 or score != 0:
                    raise ValueError('Unclassified Metabuli row claims an assignment')
            else:
                if effective <= 0 or score <= 0 or node not in projected or fields[5] != ranks[node]:
                    raise ValueError('Metabuli taxon or rank differs from native hierarchy')
                reported = {}
                for item in fields[6].split():
                    taxid, count = map(int, item.split(':'))
                    if taxid not in projected or taxid in reported or count <= 0:
                        raise ValueError('Malformed or foreign Metabuli match count')
                    reported[taxid] = count
                matches[i] = sum(reported.values())
                if matches[i] > (effective + 3) // 3 + 1:
                    raise ValueError('Impossible number of reported Metabuli positions')
                labels[i] = tree.path(projected[node])
            seen.add(query)
            taxids[i], lengths[i], scores[i] = node, effective, score
    if len(seen) != len(expected):
        raise ValueError('Missing native Metabuli rows for submitted DNA')
    confidence, states = interpretation(labels, taxids, scores, matches,
                                       np.asarray([r['length'] for r in rows]))
    return dict(ids=np.asarray([r['id'] for r in rows]), paths=labels, taxids=taxids,
                effective_lengths=lengths, reported_matches=matches, scores=scores,
                confidence=confidence, states=states)


def cache_contract(binary_identity, database_identity, index, options):
    """Bind exact DNA, order, native executable/index/hierarchy and policy."""
    return dict(provider=PROVIDER, native_source=VERSION, evidence_policy=POLICY,
                binary=binary_identity, database=database_identity, options=list(options),
                query=index['query'], assembly=index['fasta'], ids_sha256=index['ids_sha256'])


def cache_key(contract):
    """Make a path-independent key for independent parent classification."""
    return hashlib.sha256(json.dumps(contract, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def seal_annotations(raw, query_index, features, dump, contract, output, engineering):
    """Normalize independently sealed native evidence into the unchanged adapter interface."""
    _, index, _, meta = query_axis(query_index, features)
    if contract != cache_contract(contract['binary'], contract['database'], index, contract['options']):
        raise ValueError('Metabuli annotations cannot rebind to a foreign query or policy')
    hierarchy = read_dump(dump)
    arrays = parse(raw, index['rows'], hierarchy)
    out = Path(output)
    out.mkdir(parents=True, exist_ok=False)
    hierarchy[0].save(out / 'tree.json')
    receipt = dict(kind='parent_taxonomy_annotations', evidence_backend=PROVIDER,
                   evidence_policy=POLICY, parent_context_not_crop_measurement=True,
                   confidence_semantics='Native best-species DNA score; half for tie-LCA. Not calibrated accuracy.',
                   features=binding(features), tree=binding(out / 'tree.json'), raw=binding(raw),
                   query_index=binding(query_index), samples=meta['samples'],
                   provenance=dict(synthetic_reference=engineering, cache_contract=contract,
                                   cache_key=cache_key(contract)), truth_accessed=False)
    save_arrays(out / 'annotations.npz', arrays, receipt)
    write_json(out / 'completed.json', dict(status='PASS', arrays=binding(out / 'annotations.npz'),
              metadata=binding(out / 'annotations.json'), tree=binding(out / 'tree.json')))
    return receipt


def validate_annotations(arrays, meta, lengths):
    """Validate provider-specific arrays without fabricating MMseqs2 counters."""
    n = len(lengths)
    if (set(arrays) != {'ids', 'paths', 'confidence', 'states', 'taxids', 'effective_lengths',
                        'reported_matches', 'scores'}
            or meta['evidence_policy'] != POLICY or meta['truth_accessed'] is not False
            or meta['parent_context_not_crop_measurement'] is not True):
        raise ValueError('Metabuli annotation evidence schema differs')
    p = meta['provenance']
    c = p['cache_contract']
    if (type(p['synthetic_reference']) is not bool or p['cache_key'] != cache_key(c)
            or c['provider'] != PROVIDER or c['native_source'] != VERSION or c['evidence_policy'] != POLICY
            or c['ids_sha256'] != meta['ids_sha256']):
        raise ValueError('Metabuli cache/source evidence differs')
    for name in ['taxids', 'effective_lengths', 'reported_matches', 'scores', 'states']:
        if arrays[name].shape != (n,):
            raise ValueError('Metabuli evidence axis differs')
    nodes, effective, matches, scores = (arrays[k] for k in
                                          ['taxids', 'effective_lengths', 'reported_matches', 'scores'])
    offsets = np.array([3, 4, 2])[lengths % 3]
    if (any(a.dtype != np.int64 for a in [nodes, effective, matches])
            or scores.dtype != np.float32 or not np.isfinite(scores).all()
            or np.any((scores < 0) | (scores > 1)) or np.any(nodes < 0) or np.any(matches < 0)
            or np.any((nodes == 0) & (arrays['paths'].any(axis=1) | (scores != 0) | (matches != 0)))
            or np.any((nodes > 0) & ((lengths == 0) | (effective <= 0) | (scores <= 0)))
            or np.any(matches > np.maximum((effective + 3) // 3 + 1, 0))
            or not np.array_equal(effective, np.where(lengths > 0, lengths - offsets, 0))):
        raise ValueError('Metabuli taxon, score, counts or lengths are inconsistent')
    weights, states = interpretation(arrays['paths'], nodes, scores, matches, lengths)
    if not np.array_equal(arrays['confidence'], weights) or not np.array_equal(arrays['states'], states):
        raise ValueError('Metabuli annotations disagree with declared evidence policy')

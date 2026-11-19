"""Read a Metabuli native taxdump without importing any query origin labels."""
from pathlib import Path

from .tree import RANKS, Tree


def dump_rows(path, columns):
    """Stream the exact delimiter layout written by Metabuli 1.1.1 taxdump."""
    with Path(path).open(encoding='utf-8') as stream:
        for line in stream:
            if not line.endswith('\t|\n'):
                raise ValueError('Invalid native taxdump delimiter')
            fields = line[:-3].split('\t|\t')
            if len(fields) != columns:
                raise ValueError('Invalid native taxdump column count')
            yield fields


def read_dump(prefix):
    """Return a ranked tree, external-ID-to-path map and original ranks.

    The native index can contain hundreds of thousands of accession nodes.
    Keep those identifiers for auditing native calls, but allocate adapter
    labels only for independently present standard ranks. Preserve missing
    ranks and the actual ancestry through unranked nodes. Never join by name.
    """
    nodes = {}
    for taxid, parent, rank in dump_rows(str(prefix) + '_nodes.dmp', 3):
        node, ancestor = int(taxid), int(parent)
        if node < 1 or ancestor < 1 or node in nodes:
            raise ValueError('Duplicate or invalid native taxonomy node')
        nodes[node] = (ancestor, rank)
    if nodes.get(1) != (1, 'no rank'):
        raise ValueError('Missing native taxonomy root')

    names = {}
    for taxid, name, _, category in dump_rows(str(prefix) + '_names.dmp', 4):
        node = int(taxid)
        if node not in nodes or node in names or not name or category != 'scientific name':
            raise ValueError('Invalid native scientific name')
        names[node] = name

    projected = {1: 1}
    ranked_nodes = [dict(id=0, parent=0, rank='no rank', name='unclassified'),
                    dict(id=1, parent=1, rank='no rank', name=names[1])]
    for node in sorted(nodes):
        trail = []
        visiting = set()
        cursor = node
        while cursor not in projected:
            if cursor in visiting or cursor not in nodes:
                raise ValueError('Cyclic or unrooted native taxonomy')
            visiting.add(cursor)
            trail.append(cursor)
            cursor = nodes[cursor][0]
        for cursor in reversed(trail):
            parent, rank = nodes[cursor]
            rank = 'superkingdom' if rank == 'domain' else rank
            destination = projected[parent]
            if rank in RANKS:
                if cursor not in names:
                    raise ValueError('Ranked native taxon lacks a scientific name')
                new_id = len(ranked_nodes)
                ranked_nodes.append(dict(id=new_id, parent=destination, rank=rank, name=names[cursor]))
                destination = new_id
            projected[cursor] = destination

    ranks = {node: rank for node, (_, rank) in nodes.items()}
    for old, canonical in dump_rows(str(prefix) + '_merged.dmp', 2):
        old, canonical = int(old), int(canonical)
        if old < 1 or old in projected or canonical not in nodes:
            raise ValueError('Invalid native merged taxonomy ID')
        projected[old] = projected[canonical]
        ranks[old] = ranks[canonical]
    return Tree(ranked_nodes), projected, ranks

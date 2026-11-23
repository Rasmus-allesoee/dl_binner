"""Audit the retained E003 chromosomes against local accession catalogs; never supplies inference inputs."""

from pathlib import Path
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parents[2]
PANEL = ROOT/'experiments/E003-representation-screen/sources.json'
ORAL = ROOT/'artifacts/e014-multiview-reconstruction/source-validation-v2/references.json'
GUT = ROOT/'artifacts/e009-truth-v2/20261015/attempt-local-v2/truth-v2/reference-map.json'


def binding(path):
    """Get compact, locally reproducible source identity."""
    return dict(bytes=path.stat().st_size, sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def review():
    """Verify each original chromosome and its metadata; count exact/accession matches without ANI inference."""
    panel = json.loads(PANEL.read_text())['sources']
    oral = json.loads(ORAL.read_text())
    gut = json.loads(GUT.read_text())['canonical_references'].values()
    chromosomes = []
    for source in panel:
        fasta = ROOT/source['fasta_path']
        raw = fasta.read_bytes()
        dna = b''.join(raw.splitlines()[1:]).upper()
        metadata = fasta.with_name(source['requested_accession']+'.xml')
        if (hashlib.sha256(raw).hexdigest() != source['fasta_sha256'] or len(dna) != source['length']
                or hashlib.sha256(dna).hexdigest() != source['sequence_sha256']
                or binding(metadata)['sha256'] != source['metadata_sha256']):
            raise ValueError('Original E003 chromosome or metadata differs')
        names = {source['accession_version'], source['genbank_equivalent']}
        # Same accession stem at another version is a screen flag, not proof of identical DNA.
        pattern = re.compile(r'(?<![A-Za-z])(?:'+'|'.join(re.escape(s.split('.')[0]) for s in names)+r')(?:\.\d+)?(?![A-Za-z0-9])')
        match_oral = [r['record'] for r in oral if pattern.search(r['record']) or r['sha256']==source['sequence_sha256']]
        match_gut = [r['original_replicon_id'] for r in gut if pattern.search(r['original_replicon_id'])]
        chromosomes.append(dict(accession=source['accession_version'], oral_catalog_hits=match_oral,
                                oral_identical_dna=[r['record'] for r in oral if r['sha256']==source['sequence_sha256']],
                                E009_catalog_hits=match_gut))
    return dict(source_files_verified=len(panel)*2, bp=sum(s['length'] for s in panel),
                species=len({s['species_label'] for s in panel}),
                sources={str(p.relative_to(ROOT)):binding(p) for p in (PANEL,ORAL,GUT)},
                oral_records=len(oral), E009_canonical_records=len(gut), panel=chromosomes,
                near_overlap='unmeasured', independently_admitted_for_training=False)


if __name__ == '__main__':
    print(json.dumps(review(), indent=2))

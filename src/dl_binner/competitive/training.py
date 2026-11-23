"""External supervision only. Construct independent-locus episodes and fit sequence/set heads."""

from collections import defaultdict
from dataclasses import dataclass
import hashlib
import json
import re
from pathlib import Path

import numpy as np
from scipy.optimize import minimize_scalar
from scipy.special import logsumexp

from ..io import COMPLEMENT, digest, tnf
from ..multiview.views import fasta_rows
from .profiles import Evidence, Homes, relation
from .scoring import Scorer, whole_features


@dataclass(frozen=True)
class Locus:
    """Provider-only labels and exclusion metadata. Coordinates are zero-based, half-open."""

    genome: str
    species: str
    family: str
    fold: str
    replicon: str
    start: int
    dna: str
    ambiguous: bool = False


def reference_loci(path, fixture=False):
    """Read pinned chromosome bytes and curated allowable intervals from a screened source panel."""
    path = Path(path)
    manifest = json.loads(path.read_text())
    expected_kind = 'synthetic-panel-v1' if fixture else 'external-isolate-chromosome-panel-v1'
    if manifest['kind'] != expected_kind:
        raise ValueError('Expected independently admitted isolate panel')
    proof = path.parent/manifest['screen']
    if digest(proof) != manifest['screen_sha256']:
        raise ValueError('Changed overlap screen')
    screen = json.loads(proof.read_text())
    allowed = screen['admitted']
    if (screen['status'] != 'PASS' or set(screen['excluded_panels']) != {'E009', 'Oral', 'reserved'}
            or not screen['reference_release'] or not screen['ani_procedure']
            or set(screen['evidence']) != {'isolate_reports', 'lineages', 'overlap_and_masks'}):
        raise ValueError('Missing source exclusions or release')
    for proof in (*screen['excluded_panels'].values(), *screen['evidence'].values()):
        if digest(path.parent/proof['file']) != proof['sha256']:
            raise ValueError('Changed external identity or screening evidence')
    loci, assemblies, isolates, replicons = [], set(), set(), set()
    for entry in manifest['genomes']:
        genome, isolate = entry['accession'], entry['biosample']
        if (not re.fullmatch(r'GCF_\d+\.\d+', genome) or not re.fullmatch(r'SAM[NED][A-Z]?\d+', isolate)
                or genome in assemblies or isolate in isolates or entry != allowed.get(genome)):
            raise ValueError('Unverified, repeated or changed isolate')
        assemblies.add(genome)
        isolates.add(isolate)
        fasta = path.parent/entry['fasta']
        if digest(fasta) != entry['sha256']:
            raise ValueError('Reference sequence bytes differ')
        pending = set(entry['chromosomes'])
        if not pending or replicons & pending:
            raise ValueError('Missing or repeated replicon')
        replicons.update(pending)
        for rep, dna in fasta_rows(fasta):
            if rep not in entry['chromosomes']:
                continue
            pending.remove(rep)
            last = 0
            for start, stop in entry['chromosomes'][rep]:
                if not last <= start < stop <= len(dna):
                    raise ValueError('Unsafe admitted chromosome interval')
                last = stop
                pos = start
                k = 0
                while pos + 500 <= stop:
                    size = min((500, 1500, 5000, 12000)[k % 4], stop-pos)
                    seq = dna[pos:pos+size]
                    loci.append(Locus(genome, entry['species'], entry['family'], entry['fold'], rep,
                                      pos, seq, bool(set(seq) - set('ACGT'))))
                    pos += size + 1024
                    k += 1
        if pending:
            raise ValueError('Missing admitted chromosome')
    if set(allowed) != assemblies:
        raise ValueError('Incomplete admitted source panel')
    return loci


def episodes(loci, seed=11, per_genome=12):
    """Split before mining. Hold queries out of all supports; retrieve within each fold only."""
    rng = np.random.default_rng(seed)
    loci = sorted(loci, key=lambda x: (x.genome, x.replicon, x.start))
    owners, families, species, replicas, coordinates = {}, {}, {}, {}, {}
    hashes = defaultdict(set)
    strands = []
    for row in loci:
        identity = row.species, row.family, row.fold
        if (row.fold not in ('train', 'calibration', 'test') or not all(identity) or not row.genome
                or owners.setdefault(row.genome, identity) != identity
                or families.setdefault(row.family, row.fold) != row.fold
                or species.setdefault(row.species, row.family) != row.family
                or replicas.setdefault(row.replicon, row.genome) != row.genome
                or row.start < coordinates.get(row.replicon, 0) or len(row.dna) < 500):
            raise ValueError('Cross-fold genome/family or overlapping/invalid independent loci')
        coordinates[row.replicon] = row.start + len(row.dna)
        rc = row.dna.translate(COMPLEMENT)[::-1]
        strand = hashlib.sha256(min(row.dna, rc).encode()).digest()
        strands.append(strand)
        hashes[strand].add(row.genome)
    ambiguous = [x.ambiguous or len(hashes[key]) > 1 for x, key in zip(loci, strands)]
    if any(len({owners[g][2] for g in v}) > 1 for v in hashes.values()):
        raise ValueError('Identical/reverse-complement locus crosses held-out folds')
    output = {}
    for fold in ('train', 'calibration', 'test'):
        use = [i for i, row in enumerate(loci) if row.fold == fold]
        subset = [loci[i] for i in use]
        ids = tuple(f'f{i:09d}' for i in range(len(use)))
        tnfs, _ = tnf([(key, x.dna) for key, x in zip(ids, subset)])
        e = Evidence.build(ids, [len(x.dna) for x in subset], tnfs,
                           np.empty((len(use), 0)), np.empty((len(use), 0)), np.zeros(len(use), bool))
        by = defaultdict(list)
        for i, row in enumerate(subset):
            if not ambiguous[use[i]]:
                by[row.genome].append(i)
        genomes = sorted(by)
        if len(genomes) < 3 or any(len(by[g]) < 8 for g in genomes):
            raise ValueError('Each fold requires at least three genomes with eight unambiguous disjoint loci')
        examples, quality, counters = [], [], defaultdict(int)
        episode_families, bin_families = [], []
        for rep in range(per_genome):
            # Query/support separation by genomic locus, even for close relatives and spike-ins.
            shuffle = {g: rng.permutation(by[g]).tolist() for g in genomes}
            support_count = (2, 3, 5)[rep % 3]
            supports = [tuple(sorted(shuffle[g][1:support_count+1])) for g in genomes]
            # Make a single retrieval catalog for ALL queries in this episode. A missing
            # or contaminated home must not reveal which query is about to be scored.
            donor_by_home, near_by_home, mixed = [], [], list(supports)
            for h, g in enumerate(genomes):
                rivals = [j for j, rival in enumerate(genomes) if rival != g]
                near = [j for j in rivals if owners[genomes[j]][0] == owners[g][0]]
                center = e.comp[list(supports[h])].mean(0)
                hard = min(near or rivals, key=lambda j: np.linalg.norm(center-e.comp[list(supports[j])].mean(0)))
                candidates = shuffle[genomes[hard]][support_count+1:]
                true_bp = int(e.bp[list(supports[h])].sum())
                desired = true_bp * (.035, .07, .2)[(rep+h) % 3]
                donor = min(candidates, key=lambda i: (abs(e.bp[i]-desired), i))
                donor_by_home.append(donor)
                near_by_home.append((hard, near))
                if (rep+h) % 3 == 1 and e.bp[donor] < true_bp:
                    mixed[h] = tuple(sorted((*supports[h], donor)))
            withheld = set(rng.choice(len(genomes), max(1, len(genomes)//4), replace=False))
            present = [i for i in range(len(genomes)) if i not in withheld]
            homes = Homes(e, [mixed[i] for i in present])
            for h, g in enumerate(genomes):
                q, donor = shuffle[g][0], donor_by_home[h]
                hard, near = near_by_home[h]
                candidates = list(homes.shortlist(q))
                if fold == 'train' and hard in present and present.index(hard) not in candidates:
                    candidates.append(present.index(hard))
                target = next((a for a, j in enumerate(candidates) if present[j] == h), len(candidates))
                if not candidates:
                    raise ValueError('Empty external training episode')
                seq = np.stack([relation(e, q, homes.samples[j])[0] for j in candidates])
                examples.append((seq, target))
                episode_families.append(owners[g][1])
                counters['withheld_home'] += h not in present
                counters['retrieval_miss'] += h in present and target == len(candidates)
                counters['verified_close_rival'] += int(hard in near and hard in present and present.index(hard) in candidates)
                counters['null'] += target == len(candidates)
                counters['contaminated_support'] += mixed[h] != supports[h]
                # Include paired clean parents and additions containing correct and foreign bp.
                clean = supports[h]
                for group in (clean, tuple(sorted((*clean, q, donor)))):
                    tally = defaultdict(int)
                    for i in group:
                        tally[subset[i].genome] += len(subset[i].dna)
                    stats, _, mass = whole_features(e, group)
                    fraction = max(tally.values())/mass
                    quality.append((stats, fraction))
                    bin_families.append(owners[g][1])
                    counters['paired_purity_crossings'] += group != clean and fraction < .95
                # Train singleton exposure under the same conditional-mass semantics.
                stats, _, _ = whole_features(e, (q,))
                quality.append((stats, 1.))
                bin_families.append(owners[g][1])
        if not counters['verified_close_rival']:
            raise ValueError('Each fold requires retrieved verified same-species different-isolate rivals')
        counters['ambiguous_masked'] = sum(ambiguous[i] for i in use)
        counters['genomes'] = len(genomes)
        counters['families'] = len({owners[g][1] for g in genomes})
        counters['ambiguous_masked_bp'] = sum(len(loci[i].dna) for i in use if ambiguous[i])
        output[fold] = examples, quality, dict(counters, episode_families=episode_families, bin_families=bin_families)
    return output


class LinearControl(Scorer):
    """Training-side same-input affine comparison with the same calibration and losses."""

    def predict(self, head, x):
        w = self.weights[head]
        return (x @ w['w1'] + w['b1']) @ w['w2'] + w['b2']


def fit(folds, epochs=100, linear=False):
    """Learn sequence relations and conditional whole-bin mass from train data; calibrate on held-out episodes."""
    import torch
    from torch import nn
    from torch.nn import functional as F

    with torch.random.fork_rng(devices=[]):
        torch.manual_seed(11)
        activation = nn.Identity if linear else nn.Tanh
        member = nn.Sequential(nn.Linear(7, 12), activation(), nn.Linear(12, 1))
        quality_head = nn.Sequential(nn.Linear(7, 12), activation(), nn.Linear(12, 2))
    optimizer = torch.optim.Adam([*member.parameters(), *quality_head.parameters()], lr=.015)
    examples, quality, _ = folds['train']
    width = max(len(x) for x, _ in examples)
    x = torch.zeros(len(examples), width, 7)
    mask = torch.zeros(x.shape[:2], dtype=torch.bool)
    labels = []
    for i, (features, y) in enumerate(examples):
        x[i, :len(features)] = torch.tensor(features)
        mask[i, :len(features)] = True
        labels.append(width if y == len(features) else y)
    labels = torch.tensor(labels)
    stats = torch.tensor(np.stack([x for x, _ in quality]), dtype=torch.float32)
    fraction = torch.tensor([y for _, y in quality], dtype=torch.float64)
    passed = fraction >= .95
    if passed.all() or not passed.any() or not (labels == width).any() or (labels == width).all():
        raise ValueError('Both quality and membership outcomes required')
    for _ in range(epochs):
        logits = member(x).squeeze(-1).masked_fill(~mask, -1e8)
        loss = F.cross_entropy(torch.cat((logits, torch.zeros(len(x), 1)), dim=1), labels)
        pred = quality_head(stats)
        loss += F.binary_cross_entropy_with_logits(pred[:, 0], passed.float())
        loss += F.mse_loss(pred[passed, 1].sigmoid(), ((fraction[passed]-.95)/.05).float())
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()

    def weights(net):
        return dict(w1=net[0].weight.detach().numpy().T, b1=net[0].bias.detach().numpy(),
                    w2=net[2].weight.detach().numpy().T, b2=net[2].bias.detach().numpy())

    model = LinearControl if linear else Scorer
    scorer = model(dict(member=weights(member), quality=weights(quality_head)))
    calibration, bins, _ = folds['calibration']
    ranks = [(np.r_[scorer.predict('member', x)[:, 0], 0], y) for x, y in calibration]
    def nll(t):
        return np.mean([logsumexp(z/t)-z[y]/t for z, y in ranks])
    scorer.temperature = float(minimize_scalar(nll, bounds=(.25, 4), method='bounded').x)
    logit = scorer.predict('quality', np.stack([x for x, _ in bins]))[:, 0]
    y = np.array([f >= .95 for _, f in bins])
    scorer.quality_offset = float(minimize_scalar(lambda b: np.mean(np.logaddexp(0, logit+b)-y*(logit+b)),
                                                  bounds=(-4, 4), method='bounded').x)
    return scorer


def assessment(scorer, fold):
    """Report held-out episode competition and whole-parent calibration with explicit denominators."""
    from scipy.special import softmax
    examples, bins, counts = fold
    predicted, actual, correct, predicted_null = [], [], [], []
    for x, y in examples:
        # Reference FASTAs contribute sequence only, without fitted E031 vectors or depth.
        votes = softmax(np.r_[scorer.logits(x, np.zeros((len(x), 6))), 0.])
        predicted.append(float(votes[y]))
        correct.append(int(np.argmax(votes)) == y)
        actual.append(y == len(x))
        predicted_null.append(int(np.argmax(votes)) == len(x))
    probability, target, errors = [], [], []
    for row, fraction in bins:
        p, mass, _ = scorer.quality(row, 0., 1.)
        probability.append(p)
        target.append(fraction >= .95)
        if fraction >= .95:
            errors.append(abs(mass-fraction))
    p = np.asarray(probability)
    outcome = np.asarray(target)
    loss = -np.log(np.maximum(predicted, 1e-30))
    brier = (p-outcome)**2
    strata = []
    for lo in np.arange(5)/5:
        inside = (p >= lo) & ((p < lo+.2) if lo < .8 else (p <= 1))
        strata.append(dict(lower=float(lo), n=int(inside.sum()), predicted=float(p[inside].mean()) if inside.any() else None,
                           observed=float(outcome[inside].mean()) if inside.any() else None))
    query_family = np.asarray(counts['episode_families'])
    bin_family = np.asarray(counts['bin_families'])
    family_metrics = {}
    for family in sorted(set(query_family)):
        at, which_bins = query_family == family, bin_family == family
        family_metrics[str(family)] = dict(queries=int(at.sum()), bins=int(which_bins.sum()),
                                            log_loss=float(loss[at].mean()), pass_brier=float(brier[which_bins].mean()))
    public_counts = {k:v for k,v in counts.items() if k not in ('episode_families','bin_families')}
    return dict(**public_counts, episodes=len(examples), null_actual=sum(actual), top1=float(np.mean(correct)),
                null_confusion={f'actual_{int(a)}_called_{int(b)}':sum(x==a and y==b for x,y in zip(actual,predicted_null))
                                for a in (False,True) for b in (False,True)},
                log_loss=float(loss.mean()), bins=len(bins), pass_bins=sum(target), pass_brier=float(brier.mean()),
                calibration=strata, by_family=family_metrics,
                conditional_fraction_mae=float(np.mean(errors)) if errors else None)

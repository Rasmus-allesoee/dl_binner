"""Truth-blind parent-contig evidence, support statistics and profile retrieval."""

from dataclasses import dataclass

import numpy as np
from scipy.spatial import cKDTree


@dataclass(frozen=True)
class Evidence:
    """One row per independent parent contig, in ascending opaque ID order."""

    ids: tuple
    bp: np.ndarray
    comp: np.ndarray
    latent: np.ndarray
    depth: np.ndarray
    measured: np.ndarray

    @classmethod
    def build(cls, ids, lengths, tnf, latent, depth, measured):
        """Check axes and convert native frequencies and observed depth to distance units."""
        ids = tuple(ids)
        n = len(ids)
        lengths, tnf, latent, depth, measured = map(np.asarray, (lengths, tnf, latent, depth, measured))
        if (ids != tuple(sorted(set(ids))) or lengths.shape != (n,) or lengths.dtype.kind not in 'iu'
                or np.any(lengths <= 0) or measured.shape != (n,) or measured.dtype != bool
                or any(a.ndim != 2 or len(a) != n or not np.isfinite(a).all() for a in (tnf, latent, depth))
                or np.any(tnf < 0) or np.any(depth < 0) or np.any(depth[~measured])
                or (not depth.shape[1] and measured.any())):
            raise ValueError('Invalid canonical parent axes, length, measurement mask or evidence')
        sums = tnf.sum(axis=1)
        norms = np.linalg.norm(latent, axis=1)
        if (not np.allclose(sums, sums > 0, atol=1e-5)
                or not np.allclose(norms, norms > 0, atol=1e-5)):
            raise ValueError('Expected normalized TNF and within-fit unit vectors or absent rows')
        return cls(ids, lengths.astype(np.int64), np.sqrt(tnf), latent, np.log1p(depth), measured)

    def channels(self):
        """Return Euclidean coordinates and row availability for each retrieval view."""
        return ((self.comp, self.comp.any(1)), (self.depth, self.measured),
                (self.latent, self.latent.any(1)))


SUPPORT_LIMIT = 16
SEQ_NAMES = ('tnf_mean', 'tnf_tail', 'tnf_dispersion', 'has_tnf', 'query_exposure',
             'support_exposure', 'support_size')
AUX_NAMES = ('depth_residual', 'depth_scatter', 'depth_contrast', 'depth_all_zero',
             'latent_distance', 'has_latent')


def support_sample(e, rows):
    """Choose a deterministic spread across opaque IDs; reserve one spare for leave-out."""
    rows = np.asarray(rows, dtype=np.int64)
    if len(rows) <= SUPPORT_LIMIT + 1:
        return rows
    return rows[np.linspace(0, len(rows) - 1, SUPPORT_LIMIT + 1, dtype=int)]


def relation(e, q, sample):
    """Compare q with independent rows only. Co-zero and missing have different flags."""
    rows = np.asarray(sample, dtype=np.int64)
    rows = rows[rows != q][:SUPPORT_LIMIT]
    if not len(rows):
        return None
    w = e.bp[rows].astype(float)
    seq = np.zeros(len(SEQ_NAMES))
    aux = np.zeros(len(AUX_NAMES))
    x = e.comp[rows]
    ok = x.any(1)
    if e.comp[q].any() and ok.any():
        wx = w[ok]
        dist = np.linalg.norm(x[ok] - e.comp[q], axis=1)
        center = np.average(x[ok], axis=0, weights=wx)
        scatter = np.average(np.sum((x[ok] - center)**2, axis=1), weights=wx)
        seq[:4] = np.average(dist, weights=wx), np.quantile(dist, .8), np.sqrt(scatter), 1.
    seq[4:] = (np.log1p(e.bp[q])/12, np.log1p(w.sum())/16, np.log1p(len(rows))/3)
    observed = e.measured[rows]
    if e.measured[q] and observed.any():
        d = e.depth[rows[observed]]
        center = np.average(d, axis=0, weights=w[observed])
        if e.depth[q].any() or d.any():
            residual = np.sqrt(np.mean((e.depth[q] - center)**2))
            scatter = np.sqrt(np.average(np.mean((d - center)**2, axis=1), weights=w[observed]))
            aux[:3] = residual, scatter, 1.
        else:
            aux[3] = 1.
    z = e.latent[rows]
    ok = z.any(1)
    if e.latent[q].any() and ok.any():
        aux[4:] = np.average(1 - np.clip(z[ok] @ e.latent[q], -1, 1), weights=w[ok]), 1.
    return seq, aux


class Index:
    """Indexed or exhaustive Euclidean top-k with identical deterministic boundary ties."""

    def __init__(self, values, ids, exact=False):
        self.ids = np.asarray(ids, dtype=np.int64)
        self.values = np.asarray(values, dtype=np.float64)
        self.exact = exact
        self.tree = cKDTree(self.values) if len(ids) and not exact else None

    def nearest(self, x, k, skip=()):
        """Exclude specified donors before taking k; break equal distances by stable ID."""
        if not len(self.ids) or k <= 0:
            return []
        take = min(len(self.ids), k + len(skip))
        if self.exact or take == len(self.ids):
            at = np.arange(len(self.ids))
        else:
            distances, _ = self.tree.query(x, k=take)
            radius = float(np.max(distances))
            at = np.asarray(self.tree.query_ball_point(x, radius + 1e-12 * max(1., radius)), int)
        delta = self.values[at] - x
        distance = np.einsum('ij,ij->i', delta, delta)
        order = np.lexsort((self.ids[at], distance))
        return [int(i) for i in self.ids[at[order]] if i not in skip][:k]


class Homes:
    """Snapshot profiles of whole candidates and a reverse map for query exclusion."""

    def __init__(self, e, groups, exact=False):
        self.groups = groups
        self.samples = [support_sample(e, g) for g in groups]
        self.owners = [[] for _ in e.ids]
        for h, rows in enumerate(groups):
            for i in rows:
                self.owners[i].append(h)
        self.channels = e.channels()
        self.indices = []
        self.center_rows = []
        for values, ok in self.channels:
            centers, ids = [], []
            for h, group in enumerate(groups):
                rows = np.asarray(group)
                rows = rows[ok[rows]]
                if len(rows):
                    centers.append(np.average(values[rows], axis=0, weights=e.bp[rows]))
                    ids.append(h)
            self.indices.append(Index(centers, ids, exact))
            self.center_rows.append({h: at for at, h in enumerate(ids)})

    def shortlist(self, q, k=4):
        """Union external top-k per observed channel with all nonempty leave-out homes."""
        own = set(self.owners[q])
        found = {h: 8 for h in own if len(self.groups[h]) > 1}
        for channel, ((values, ok), index) in enumerate(zip(self.channels, self.indices)):
            if ok[q]:
                for h in index.nearest(values[q], k, own):
                    found[h] = found.get(h, 0) | (1 << channel)
        return dict(sorted(found.items()))

    def reciprocal_disjoint_pairs(self):
        """Offer one reciprocal profile neighbor per home, outside every overlapping alternative."""
        partners = {}
        for h, group in enumerate(self.groups):
            overlap = {j for q in group for j in self.owners[q]}
            counts = {}
            channels = 0
            for idx, at in zip(self.indices, self.center_rows):
                if h not in at or not idx.values[at[h]].any():
                    continue
                channels += 1
                for j in idx.nearest(idx.values[at[h]], 1, overlap):
                    counts[j] = counts.get(j, 0) + 1
            if counts:
                best = min(counts, key=lambda j: (-counts[j], j))
                if counts[best] * 2 > channels:
                    partners[h] = best
        return [(h, j) for h,j in partners.items() if h < j and partners.get(j) == h]

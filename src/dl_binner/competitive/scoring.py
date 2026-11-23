"""Analytic evidence and portable learned membership and whole-bin utility heads."""

import json
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from scipy.special import expit, softmax

from .profiles import SEQ_NAMES, relation, support_sample


def analytic_sequence(seq):
    """Log evidence for a query from TNF agreement, adjusted for fragment exposure."""
    exposure = np.clip(seq[..., 4], .25, 1)
    return seq[..., 3] * (3.5 - 8 * seq[..., 0] - 2 * seq[..., 1]) * exposure


def context_term(aux):
    """Fixed observed-depth and within-fit terms; shared zeros provide no positive vote."""
    return (aux[..., 2] * (1.25 - 2.5 * aux[..., 0] / (1 + aux[..., 1]))
            + aux[..., 5] * (1.25 - 3 * aux[..., 4]))


QUALITY_NAMES = ('mean_TNF_disagreement', 'weak_member_bp_fraction', 'tail_disagreement',
                 'TNF_unavailable_bp_fraction', 'log_mass', 'log_members', 'singleton')


def whole_features(e, group):
    """Estimate whole-set coherence, counting every member's exposed base mass once."""
    sample = support_sample(e, group)
    rows = np.asarray(group, int)
    weights = e.bp[rows] / e.bp[rows].sum()
    mass = int(e.bp[rows].sum())
    stats = np.zeros(len(QUALITY_NAMES))
    stats[4:] = np.log1p(mass)/16, np.log1p(len(rows))/6, len(rows) == 1
    if len(rows) == 1:
        stats[3] = float(not e.comp[rows[0]].any())
        return stats, 0., mass
    seq, aux = map(np.stack, zip(*(relation(e, q, sample) for q in rows)))
    # An impure fraction represents risk to the entire bin, even when some donors match.
    stats[:4] = (weights @ seq[:, 0], weights @ ((analytic_sequence(seq) < 0) & (seq[:, 3] > 0)),
                 np.quantile(seq[:, 1], .9), weights @ (1 - seq[:, 3]))
    context_risk = weights @ np.maximum(aux[:, 2]*np.clip((aux[:, 0] - .55 - aux[:, 1])/1.5, 0, 1),
                                        aux[:, 5]*np.clip((aux[:, 4] - .4)/.8, 0, 1))
    return stats, float(context_risk), mass


@dataclass
class Scorer:
    """Sequence-only trainable logits combined with declared analytic evidence."""

    weights: dict = None
    temperature: float = 1.
    quality_offset: float = 0.

    def predict(self, head, x):
        """Apply the one-hidden-layer tanh network in the frozen feature order."""
        w = self.weights[head]
        return np.tanh(x @ w['w1'] + w['b1']) @ w['w2'] + w['b2']

    def logits(self, seq, aux):
        """Return home log odds relative to a common unresolved logit of zero."""
        term = analytic_sequence(seq) if self.weights is None else self.predict('member', seq)[..., 0]
        score = (term + context_term(aux)) / self.temperature
        available = (seq[..., 3] + aux[..., 2] + aux[..., 5]) > 0
        return np.where(available, score, -30.)

    def competition(self, seq, aux):
        """Include unresolved in normalization; ties within the decision margin abstain."""
        logits = np.r_[self.logits(seq, aux), 0.]
        probs = softmax(logits)
        order = np.argsort(-logits, kind='stable')
        best = order[0]
        winner = int(best) if best < len(seq) and logits[best] - logits[order[1]] >= .5 else -1
        return winner, probs

    def quality(self, stats, context_risk, mass):
        """Return pass probability proxy, conditional dominant bp and their product."""
        if self.weights is None:
            impurity = np.clip(stats[1] + .10 * stats[0] + .06 * stats[3], 0, 1)
            logit = 48 * (.095 - impurity) - 1.4 * stats[6]
            fraction = 1 - min(.05, impurity)
        else:
            logit, conditional = self.predict('quality', stats)
            fraction = .95 + .05 * expit(conditional)
        p = float(expit(logit + self.quality_offset - 36 * context_risk))
        return p, float(mass * fraction), float(p * mass * fraction)

    def save(self, path, provenance):
        """Write portable finite numerical parameters and the training-source identity."""
        if self.weights is None:
            raise ValueError('A trained membership and quality head are required')
        data = {k: {n: v.tolist() for n, v in h.items()} for k, h in self.weights.items()}
        path = Path(path)
        with TemporaryDirectory(dir=path.parent) as tmp:
            completed = Path(tmp)/'model.json'
            with completed.open('x') as out:
                json.dump(dict(version=1, features=[SEQ_NAMES, QUALITY_NAMES], weights=data,
                               temperature=self.temperature, quality_offset=self.quality_offset,
                               provenance=provenance), out, allow_nan=False, sort_keys=True)
            self.load(completed)
            path.hardlink_to(completed)

    @classmethod
    def load(cls, path):
        """Validate network shapes, schema and calibration before any scoring."""
        raw = json.loads(Path(path).read_text())
        if (raw['version'] != 1 or raw['features'] != [list(SEQ_NAMES), list(QUALITY_NAMES)]
                or set(raw['weights']) != {'member', 'quality'} or not raw['provenance']
                or not .25 <= raw['temperature'] <= 4 or not np.isfinite(raw['quality_offset'])):
            raise ValueError('Unsupported membership model or calibration')
        weights = {}
        for head, inputs, outputs in [('member', len(SEQ_NAMES), 1), ('quality', len(QUALITY_NAMES), 2)]:
            params = {k: np.asarray(v, float) for k, v in raw['weights'][head].items()}
            shapes = dict(w1=(inputs, 12), b1=(12,), w2=(12, outputs), b2=(outputs,))
            if set(params) != set(shapes) or any(params[k].shape != s or not np.isfinite(params[k]).all()
                                                for k, s in shapes.items()):
                raise ValueError('Invalid model weights')
            weights[head] = params
        return cls(weights, raw['temperature'], raw['quality_offset'])

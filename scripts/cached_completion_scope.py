"""Identify the two explicit, independently frozen cached completion variants."""
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).absolute().parents[1]


@dataclass(frozen=True)
class Scope:
    """Source, storage and treatment identity of one cached experiment."""

    key: str
    directory: str
    branch: str
    previous: str
    phase: str
    module: str
    algorithm: str

    @property
    def experiment(self):
        """Return the experiment directory in the checkout."""
        return ROOT/'experiments'/self.directory

    @property
    def namespace(self):
        """Return the distinct guest progress namespace."""
        return self.key+'-candidate'


SCOPES = {
    'e041': Scope('e041', 'E041-marker-seeded-cross-bin', 'marker-seeded-cross-bin-recovery',
                  'c7fddd6bc79415e0de23fc35dae997896e71dfbc', 'seeded', 'seeded',
                  'frozen marker-seeded cross-bin alternatives'),
    'e042': Scope('e042', 'E042-whole-anchor-completion', 'whole-anchor-bin-completion',
                  '0ef88e3f1dd5d727528a747cbbaac9abad6c99e6', 'anchors', 'anchors',
                  'whole-anchor completion with atomic donors'),
}
E041 = SCOPES['e041']
E042 = SCOPES['e042']


def configured(config):
    """Read an explicit variant, preserving the historical E041 config schema."""
    return SCOPES[config.get('experiment', 'e041')]

"""Small deterministic competitions for the genome-core reassignment policy."""
import unittest

import numpy as np

from dl_binner.selection.reassignment import reassign


def fixture(conflict=False, competing=False, no_depth=False):
    """Create two immutable core components, a transfer, a release and a singleton."""
    ids = np.array([f'opaque_{i:02d}' for i in range(12)])
    valid = np.ones(12, bool)
    valid[-1] = False
    selected = np.flatnonzero(valid)
    labels = [0, 0, 0, 1, 1, 1, 0, 0, -1, 2, -1, -1]
    old = dict(ids=ids.tolist(), assignment=labels, valid=valid.tolist(),
               reason=['' if b >= 0 else 'retained_reason' for b in labels], clusters=3, unassigned=3)
    # The three nearly identical core rows agree in each view; the fourth row
    # is joined to the wrong parent. Row 7 has no graph ties to its old core.
    a = np.array([[1,2,6], [0,2,6], [0,1,6],
                  [4,5,6], [3,5,6], [3,4,6],
                  [3,4,5], [8,9,10], [3,4,5], [7,8,10], [7,8,9]])
    b = a.copy()
    if competing:
        b[6] = [0,1,2]
    dist = np.ones(a.shape)
    dist[:6,2] = 5.
    tnf = np.array([[1.,0.,0.]]*3 + [[.05,.9,.05]]*4 + [[0.,0.,1.], [.05,.9,.05]] + [[0.,0.,1.]]*3)
    depths = np.array([[20.,2.]]*3 + [[2.,20.]]*4 + [[0.,1.], [2.,20.]] + [[0.,1.]]*3)
    # Small genuine within-core differences set the local profile scales.
    for i, j in [(1, 0), (2, 0), (4, 1), (5, 1)]:
        delta = .0001 * i
        tnf[i, j] -= delta
        tnf[i, 2] += delta
        depths[i, j] += delta
    if no_depth:
        depths = depths[:, :0]
    data = dict(ids=ids, tnf=tnf, depth=depths, lengths=np.array([100000]*9 + [250000,500,50]))
    calls = {ids[0]: {'left':[1.]}, ids[3]: {'right':[1.]}}
    if conflict:
        calls[ids[6]] = {'right':[.9]}
        calls[ids[1]] = {'right':[.9]}
    return data, valid, selected, old, dict(panel_size=10, calls=calls), [(a, dist), (b, dist)]


class CoreReassignmentTests(unittest.TestCase):
    """Check all-row decisions, conservative guards and absence handling."""

    def test_bidirectional_move_and_release(self):
        part, moves, core, _ = reassign(*fixture())
        self.assertEqual(core.tolist(), list(range(6)))
        self.assertEqual(part['assignment'], [0,0,0,1,1,1,1,-1,1,2,-1,-1])
        self.assertEqual({m['row']: m['decision'] for m in moves}, {6:'reassigned',7:'released',8:'recruited'})
        self.assertEqual(part['reason'][7], 'released_from_incompatible_core')
        self.assertEqual(part['reason'][11], 'retained_reason')

    def test_atomic_receiver_conflict(self):
        part, moves, _, _ = reassign(*fixture(conflict=True))
        self.assertEqual(part['assignment'][6], 0)
        self.assertEqual(part['assignment'][8], -1)
        self.assertEqual([m['decision'] for m in moves if m['row'] == 6], ['receiver_duplicate_marker_abstention'])

    def test_competing_neighborhoods_keep_old_assignment(self):
        part, _, _, _ = reassign(*fixture(competing=True))
        self.assertEqual(part['assignment'][6], 0)

    def test_unmeasured_depth_cannot_supply_release_evidence(self):
        part, _, _, _ = reassign(*fixture(no_depth=True))
        self.assertEqual(part['assignment'][7], 0)
        self.assertEqual(part['assignment'][6], 1)

    def test_corrupt_cache_fails_before_compiled_index(self):
        args = fixture()
        args[-1][0][0][0,0] = len(args[2])
        with self.assertRaisesRegex(ValueError, 'Invalid retained neighbor'):
            reassign(*args)


if __name__ == '__main__':
    unittest.main()

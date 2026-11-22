"""Exercise anchor completion and one common policy on source-blind fixtures."""
from pathlib import Path
import sys
import unittest

import dl_binner as _owned_product
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from cached_completion_scope import E042
from e041_cached import installed


class WholeAnchorTests(unittest.TestCase):
    """Use retained sparse input format with supported and conflicting fragments."""

    @classmethod
    def setUpClass(cls):
        cls.module = installed(False, E042)

    def test_complete_anchor_donor_and_unassigned(self):
        ids = np.array([f'x{i:02d}' for i in range(10)])
        lengths = np.array([390000, 12000, 15000, 8000, 14000, 18000, 12000, 39000, 80000, 400])
        valid = lengths >= 500
        present = np.flatnonzero(valid)
        root = [0, 1, 2, 3, 4, 5, 6]
        near = np.array([[j for j in root if j != i][:3] if i in root
                         else [0, 1, 2] for i in present], dtype=np.int32)
        near[0] = [1, 2, 3]
        # Rows 1 and 2 form a successful atomic old donor. Row 7 cannot
        # vote into the anchor, leaving donor 2 below the mass supermajority.
        near[7] = [2, 4, 8]
        near[8] = [2, 4, 7]
        distance = np.ones_like(near, float)
        labels = [0, 1, 1, -1, -1, 2, 2, 2, -1, -1]
        old = dict(ids=ids.tolist(), valid=valid.tolist(), assignment=labels,
                   reason=['' if a >= 0 else 'unassigned' for a in labels])
        tnf = np.array([[.6,.4]]*5+[[.54,.46],[.55,.45],[.2,.8],[.1,.9],[.4,.6]])
        depth = np.array([[3.,2.]]*5+[[3.,2.],[3.,2.],[2.,8.],[1.,9.],[0.,0.]])
        evidence = dict(panel_size=8, calls={'x00': {'A': [.99]}, 'x01': {'B': [.95]},
                                            'x04': {'A': [.8]}})
        part, proposals, report = self.module.construct(dict(ids=ids,lengths=lengths,tnf=tnf,depth=depth),
            valid,present,old,evidence,[(near,distance),(near,distance)])
        result = part['assignment']
        self.assertEqual(len(set(result[:4])), 1)
        self.assertGreaterEqual(result[0], 0)
        self.assertEqual(result[4], -1)
        self.assertEqual(result[9], -1)
        self.assertEqual(len(set(result[5:8])), 1)
        self.assertNotEqual(result[5], result[0])
        self.assertEqual(report['long_singleton_anchors'], 1)
        self.assertEqual(report['decisions']['selected'], 1)
        self.assertEqual(proposals[0].evidence['anchor_bp'], 390000)
        self.assertEqual(proposals[0].evidence['rejected_conflict_families'], ['A'])
        self.assertEqual(old['assignment'], labels)

    def test_unbalanced_donor_and_unreciprocated_anchor_abstain(self):
        home = np.array([0, 0, 1, 1, 2, 2, -1])
        target = np.array([-1, -1, 0, -1, 0, -1, 0])
        sizes = np.array([200000, 30000, 90000, 30000, 20000, 60000, 50000])
        packets, counts = self.module.packets(home,target,np.ones(len(home)),sizes,{0:230000,1:120000,2:80000},{0,1})
        self.assertEqual(packets[0], [(6, 50000, 1., -1)])
        self.assertEqual(counts['unreciprocated_large_anchor'], 1)
        self.assertEqual(counts['assigned_without_supermajority'], 2)

    def test_tied_anchors_do_not_receive_vote(self):
        indptr = np.array([0,3,3,3,3])
        indices = np.array([1,2,3])
        anchors = np.array([-1,0,1,0])
        for ranks in ([.4,.4,.3], [.3,.4,.4], [.4,.3,.45]):
            targets, _ = self.module.vote(indptr,indices,np.array(ranks),anchors,1.5)
            self.assertEqual(targets[0], 0 if ranks[-1] == .45 else -1)
        targets, _ = self.module.vote(indptr,indices,np.array([.7,.2,.3]),anchors,1.5)
        self.assertEqual(targets[0], 0)

    def test_fixed_profiles_respect_informative_depth(self):
        mod = self.module
        profile = mod.Profile(np.ones(2),(np.array([.5]),np.array([0.])),
                              np.zeros(2),False,frozenset())
        inputs = ((np.array([[.5],[.5]]),np.array([[4.],[4.]])),None,
                  np.array([True,False]),np.array([True,False]),None,None,None,np.ones(2),np.ones(2,bool))
        self.assertFalse(mod.compatible(np.array([0]),profile,inputs))
        self.assertTrue(mod.compatible(np.array([1]),profile,inputs))


class WholeAnchorContracts(unittest.TestCase):
    """Admit the actual bounded config and distinguish truly fragmented recovery."""

    def test_new_credit_and_phase_identity(self):
        from e041_launch import configuration, estimate, host_code, release_code
        from e041_phase import REVIEW_END, validate
        from test_e041_operations import E041Operations

        prior = E041Operations()
        prior.setUp()
        money = estimate(prior.browser, prior.catalog, prior.bucket, [], [], prior.now, E042)
        commit = 'a'*40
        cfg = configuration(commit, 'anchors-20261122T161000Z-'+commit[:7], prior.now-1, money,E042)
        root = validate(cfg,prior.now,mounted=False)
        self.assertEqual(root.parent.name,'e042')
        self.assertTrue(cfg['archive_prefix'].endswith('/e042/'+root.name+'/'))
        compile(host_code(cfg),'E042 host','exec')
        compile(release_code(cfg,{'status':'RUNNING'}),'E042 release','exec')
        for broken in (dict(cfg, experiment='e041'),dict(cfg, provider_deadline_epoch=REVIEW_END+1)):
            with self.assertRaises(ValueError):
                validate(broken,prior.now,mounted=False)

    def test_single_contig_can_suffice_in_nominally_fragmented_bin(self):
        from e042_review import exact_fragments

        part = dict(assignment=[0,0,1,1,2,-1])
        rows = [dict(genome=g,best_bin=i,reference_bp=100,recovered_bp=99)
                for i, g in enumerate(('a','b','c'))]
        support = [('a',91),('a',7),('b',55),('b',44),('c',99),('b',94)]
        value = exact_fragments(part,support,rows)
        self.assertEqual(value['counts'],dict(single_contig_bin=1,multi_contig_required=1,
                                             multi_contig_but_one_suffices=1))


if __name__ == '__main__':
    unittest.main()

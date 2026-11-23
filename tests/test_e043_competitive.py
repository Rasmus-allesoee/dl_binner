"""Bounded E043 engineering cases. Fixture sources and expected ownership live only here."""

from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

from dl_binner.candidate.grouping import canonical_partition
from dl_binner.competitive.pipeline import compare
from dl_binner.competitive.profiles import Evidence, Homes, Index, relation
from dl_binner.competitive.proposals import generate
from dl_binner.competitive.scoring import Scorer, whole_features
from dl_binner.competitive.selection import select
from dl_binner.competitive.training import Locus, assessment, episodes, fit, reference_loci
from dl_binner.competitive.worker import run, verify
from dl_binner.io import digest, prepare, save_arrays


def training_loci():
    """Create random chromosomes with disjoint loci, sister isolates and a shared sequence per fold."""
    rng = np.random.default_rng(17)
    rows = []
    for f, fold in enumerate(('train', 'calibration', 'test')):
        shared = ''.join(rng.choice(list('ACGT'), 800))
        for g, gc in enumerate((.15, .19, .75, .52)):
            genome = f'isolate-{f}-{g}'
            start = 0
            for k in range(12):
                bp = (550, 1100, 2200, 4200)[k % 4]
                dna = ''.join(rng.choice(list('ACGT'), bp, p=[(1-gc)/2, gc/2, gc/2, (1-gc)/2]))
                if k == 11 and g < 2:
                    dna = shared
                rows.append(Locus(genome, f'species-{f}-{max(1,g)}', f'family-{f}', fold,
                                  genome+'-chromosome', start, dna))
                start += len(dna) + 1024
    return rows


def geometry():
    """Construct a mixed old parent, three missing fragments, a remote singleton and a null query."""
    groups = [0, 0, 0, 1, 1, 1, 2, 3, 0, 1]
    seq = np.eye(4)[groups]
    lengths = np.array([18000, 14000, 9000, 17000, 12000, 8000, 220000, 700, 11000, 13000])
    depth = np.array([[20., 3., 0.], [2., 30., 1.], [0., 0., 62.], [0., 0., 0.]])[groups]
    data = dict(ids=np.array([f'p{i:02d}' for i in range(len(seq))]), lengths=lengths, depth=depth,
                tnf=seq, depth_measured=np.array([True]*7 + [False, True, True]))
    valid = np.ones(len(seq), bool)
    mixed = [(0, 1, 3, 4), (6,)]
    other = [(0, 1), (3, 4), (6,)]
    parents = {name: canonical_partition(data['ids'], valid, gs, lengths,
                                         dict(min_bin_contigs=1, min_bin_bp=0))
               for name, gs in [('E032', mixed), ('E023', other)]}
    return data, valid, seq, parents


class CompetitiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import torch
        torch.set_num_threads(1)
        cls.loci = training_loci()
        cls.folds = episodes(cls.loci)
        cls.scorer = fit(cls.folds)

    def test_external_folds_rivals_and_calibration(self):
        for name, (cases, bins, counts) in self.folds.items():
            self.assertEqual(counts['ambiguous_masked'], 2)
            self.assertGreater(counts['null'], 0)
            self.assertGreater(counts['verified_close_rival'], 0)
            self.assertGreater(counts['contaminated_support'], 0)
            self.assertTrue(any(f < .95 for _, f in bins))
            self.assertTrue(any(f >= .95 for _, f in bins))
        held = assessment(self.scorer, self.folds['test'])
        self.assertTrue(np.isfinite(held['log_loss']))
        with tempfile.TemporaryDirectory() as tmp:
            model = Path(tmp)/'model.json'
            self.scorer.save(model, {'kind':'fixture'})
            loaded = Scorer.load(model)
            x = self.folds['test'][0][0][0]
            np.testing.assert_allclose(loaded.predict('member', x), self.scorer.predict('member', x), atol=1e-6)
        # Retraining is insensitive to test labels and held-out quality targets.
        same = fit({k: v for k, v in self.folds.items() if k != 'test'})
        np.testing.assert_array_equal(same.weights['member']['w1'], self.scorer.weights['member']['w1'])

    def test_refuses_fold_overlap_and_coordinates(self):
        bad = self.loci.copy()
        bad[-1] = replace(bad[-1], fold='train')
        with self.assertRaisesRegex(ValueError, 'Cross-fold'):
            episodes(bad)
        bad = self.loci.copy()
        bad[1] = replace(bad[1], start=100)
        with self.assertRaisesRegex(ValueError, 'overlapping'):
            episodes(bad)
        bad = self.loci.copy()
        bad[-1] = replace(bad[-1], dna=bad[0].dna)
        with self.assertRaisesRegex(ValueError, 'Identical'):
            episodes(bad)

    def test_no_self_inclusion_zero_missing_latent_and_sample_symmetry(self):
        ids = tuple('abcd')
        seq = np.eye(4)
        obs = np.array([True, True, True, False])
        d = np.array([[0., 0.], [0., 0.], [9., 1.], [0., 0.]])
        e = Evidence.build(ids, [1250]*4, seq, seq, d, obs)
        self.assertIsNone(relation(e, 0, [0]))
        a = relation(e, 0, [0, 1, 2])
        b = relation(e, 0, [1, 2])
        np.testing.assert_allclose(a[0], b[0])
        np.testing.assert_allclose(a[1], b[1])
        self.assertEqual(relation(e, 0, [1])[1][3], 1.)
        self.assertEqual(relation(e, 0, [3])[1][2:4].tolist(), [0., 0.])
        self.assertGreater(relation(e, 0, [2])[1][0], 0.)
        permuted = Evidence.build(ids, [1250]*4, seq, -seq[:, ::-1], d[:, ::-1], obs)
        np.testing.assert_allclose(relation(permuted, 2, [0, 1])[1], relation(e, 2, [0, 1])[1])

    def test_profile_search_external_home_and_boundary_ties(self):
        data, valid, z, parents = geometry()
        e = Evidence.build(data['ids'], data['lengths'], data['tnf'], z, data['depth'], data['depth_measured'])
        groups = [(0, 1), (3, 4), (6,)]
        sparse, exact = Homes(e, groups), Homes(e, groups, exact=True)
        for q in range(len(valid)):
            self.assertEqual(sparse.shortlist(q, 1), exact.shortlist(q, 1))
        old_lists = ([3, 4], [4, 5])
        self.assertTrue(all(not set(nn).intersection(groups[0]) for nn in old_lists))
        self.assertIn(0, sparse.shortlist(8, 1))
        self.assertNotIn(2, sparse.shortlist(6, 1))
        x = np.array([[1.], [-1.], [1.], [1.], [1.]])
        self.assertEqual(Index(x, [4, 3, 2, 1, 0]).nearest([0.], 2, {0}), [1, 2])
        _, _, traces = generate(e, {'original': groups}, {}, self.scorer, independent=False)
        self.assertEqual(traces[8][3], 0)
        self.assertEqual(traces[7][3], -1)

    def test_whole_parent_crossing_and_partial_donor(self):
        data, valid, z, _ = geometry()
        e = Evidence.build(data['ids'], data['lengths'], data['tnf'], z, data['depth'], data['depth_measured'])
        parent = (0, 1, 2)
        wrong_but_partly_correct = (0, 1, 2, 3, 8)
        for scorer in (Scorer(), self.scorer):
            p0, _, value = scorer.quality(*whole_features(e, parent))
            p1, _, changed = scorer.quality(*whole_features(e, wrong_but_partly_correct))
            self.assertLess(p1, p0)
            self.assertLess(changed, value)
        correct_bp = data['lengths'][[*parent, 8]].sum()
        self.assertLess(correct_bp/data['lengths'][list(wrong_but_partly_correct)].sum(), .95)
        with tempfile.TemporaryDirectory() as tmp:
            result = compare(data, valid, z, geometry()[3], {}, self.scorer, Path(tmp))
            labels = result['learned-full'][0]['assignment']
            self.assertEqual(labels[0], labels[8])
            self.assertEqual(labels[3], labels[9])
            self.assertGreaterEqual(min(labels[0], labels[3], labels[6]), 0)
            self.assertNotEqual(labels[0], labels[3])
            self.assertEqual(labels.count(labels[6]), 1)
            self.assertEqual(labels[7], -1)
            with np.load(Path(tmp)/'full.npz') as bank:
                sets = {tuple(bank['members'][a:b]) for a,b in zip(bank['offsets'], bank['offsets'][1:])}
                self.assertTrue({(0, 1, 3, 4), (0, 1), (3, 4), (6,)} <= sets)
                self.assertTrue(any('mode_split' in s for s in bank['families']))
            self.assertEqual(result['analytic-fixed'][1]['bank'], result['learned-full'][1]['bank'])

    def test_disjoint_optimizer_and_incumbent(self):
        groups = [(0, 1), (0, 2), (1, 3)]
        chosen, reports = select(groups, [9, 7, 7], [{'new'}, {'old'}, {'old'}], np.ones(4,int), ['old'])
        self.assertEqual(chosen, [1, 2])
        empty, zero = select(groups, [-1., -14., 0.], [set(), {'old'}, {'old'}], np.ones(4,int), ['old'])
        self.assertEqual(empty, [])
        self.assertEqual(zero[0]['objective'], 0.)
        without_incumbent, _ = select(groups, [9, 7, 7], [set()]*3, np.ones(4,int), [])
        self.assertEqual(without_incumbent, [1, 2])
        self.assertEqual((reports[0]['objective'], reports[0]['greedy'], reports[0]['upper']), (14, 9, 14))
        groups = [(0,1), (2,3)] + [(0,2,i) for i in range(4,24)]
        chosen, info = select(groups, [7,7]+[9]*20, [{'base'}]*2+[{'new'}]*20, np.ones(24,int), ['base'])
        self.assertFalse(info[0]['exact'])
        self.assertEqual(chosen, [0,1])
        self.assertGreaterEqual(info[0]['upper'], info[0]['objective'])

    def test_independent_generator_discovers_genome_with_no_old_parent(self):
        data, valid, z, _ = geometry()
        gs = [(0,1,2,8), (6,)]
        originals = {name:canonical_partition(data['ids'], valid, gs, data['lengths'],
                                              dict(min_bin_contigs=1, min_bin_bp=0))
                     for name in ('E023','E032')}
        true_group = {3,4,5,9}
        with tempfile.TemporaryDirectory() as tmp:
            result = compare(data, valid, z, originals, {}, self.scorer, Path(tmp))
            for mode, expected in [('full',True), ('inherited',False)]:
                with np.load(Path(tmp)/(mode+'.npz')) as b:
                    sets = [set(b['members'][a:c]) for a,c in zip(b['offsets'], b['offsets'][1:])]
                    self.assertEqual(true_group in sets, expected)
                labels = np.array(result['learned-'+mode][0]['assignment'])
                recovered = any(set(np.flatnonzero(labels==label)) == true_group for label in set(labels) if label >= 0)
                self.assertEqual(recovered, expected)

    def test_empty_bank_is_a_valid_all_unassigned_solution(self):
        data, valid, z, _ = geometry()
        valid[:] = False
        parents = {name:dict(ids=data['ids'].tolist(), valid=valid.tolist(),
                             assignment=[-1]*len(valid)) for name in ('E023', 'E032')}
        with tempfile.TemporaryDirectory() as tmp:
            result = compare(data, valid, z, parents, {}, self.scorer, Path(tmp))
            for part, report in result.values():
                self.assertEqual(part['assignment'], [-1]*len(valid))
                self.assertEqual(report['candidates'], 0)

    def test_joint_order_invariance(self):
        data, valid, z, parents = geometry()
        order = np.random.default_rng(42).permutation(len(valid))
        other = {k: v[order] for k,v in data.items()}
        other['depth'] = other['depth'][:, [2,0,1]]
        prior = {}
        for name, p in parents.items():
            prior[name] = {k: np.array(p[k])[order].tolist() for k in ('ids', 'valid','assignment')}
        with tempfile.TemporaryDirectory() as tmp:
            base, shuffled = Path(tmp)/'base', Path(tmp)/'shuffled'
            base.mkdir()
            shuffled.mkdir()
            a = compare(data, valid, z, parents, {}, self.scorer, base)
            b = compare(other, valid[order], z[order], prior, {}, self.scorer, shuffled)
            for arm in a:
                np.testing.assert_array_equal(a[arm][0]['assignment'],
                                              np.array(b[arm][0]['assignment'])[np.argsort(order)])
            with np.load(base/'full.npz') as f, np.load(shuffled/'full.npz') as s:
                for k in set(f.files)-{'selected'}:
                    np.testing.assert_array_equal(f[k], s[k])

    def test_source_manifest_bytes_and_masks(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fasta = root/'assembly.fa'
            fasta.write_text('>chr1\n'+'ACGT'*3000+'\n>plasmid\n'+'TCGA'*200+'\n')
            entry = dict(accession='GCF_123456789.1', biosample='SAMN123456',
                         chromosomes={'chr1':[[0, 4000], [8000, 12000]]}, species='s1',
                         family='f1', fold='train', fasta=fasta.name, sha256=digest(fasta))
            proof = root/'provider-evidence.txt'
            proof.write_text('Synthetic signed-off engineering receipt\n')
            receipt = dict(file=proof.name, sha256=digest(proof))
            screen = root/'screen.json'
            screen.write_text(json.dumps(dict(status='PASS', admitted={entry['accession']:entry},
                reference_release='fixture', ani_procedure='fixture-only', excluded_panels=dict.fromkeys(
                    ('E009','Oral','reserved'), receipt), evidence=dict.fromkeys(
                    ('isolate_reports','lineages','overlap_and_masks'), receipt))))
            panel = root/'panel.json'
            panel.write_text(json.dumps(dict(kind='external-isolate-chromosome-panel-v1', genomes=[entry],
                                             screen=screen.name, screen_sha256=digest(screen))))
            loci = reference_loci(panel)
            self.assertTrue(all(x.replicon=='chr1' and (x.start+len(x.dna)<=4000 or x.start>=8000) for x in loci))
            self.assertGreater(len(loci), 1)
            proof.write_text('changed')
            with self.assertRaisesRegex(ValueError, 'screening evidence'):
                reference_loci(panel)

    def test_duplicate_marker_family_proposes_full_children(self):
        data, _, z, _ = geometry()
        e = Evidence.build(data['ids'], data['lengths'], data['tnf'], z, data['depth'], data['depth_measured'])
        from dl_binner.competitive.proposals import split
        parent = (0,1,2,3,4,5)
        for left, right, kind in split(e, parent, {0:['m'], 3:['m']}):
            self.assertFalse(set(left)&set(right))
            self.assertEqual(sorted((*left, *right)), list(parent))
        self.assertEqual(kind, 'marker_split')

    def test_native_file_export_and_changed_mode_refusal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = native_fixture(root, self.scorer)
            result = run(paths, root/'out', mode='fixture', contracts={})
            for arm, info in result['arms'].items():
                p = info['populations']
                self.assertEqual(sum(v['contigs'] for v in p.values()), 9)
                self.assertEqual(sum(v['bp'] for v in p.values()), result['axes']['bp'])
                self.assertEqual(p['excluded']['contigs'], 1)
                rows = (root/'out'/arm/'export/assignments.tsv').read_text().splitlines()[1:]
                self.assertEqual(len({r.split('\t')[0] for r in rows}), 9)
            with self.assertRaises(FileExistsError):
                run(paths, root/'out', mode='fixture', contracts={})
            with self.assertRaisesRegex(ValueError, 'admitted E031'):
                run(paths, root/'wrong', mode='E009-GLM', contracts={'modes':{'E009-GLM':{'files':{}}}})
            self.assertFalse((root/'wrong').exists())
            (root/'out/full.npz').write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError, 'changed E043 result'):
                verify(root/'out')


def native_fixture(root, scorer):
    """Write a small original-format input and two bound parent partitions for the public worker."""
    paths = {k: root/p for k, p in dict(features='features.npz', embeddings='embed.npz', fasta='input.fa',
                                        markers='markers.json', E023='023.json', E032='032.json', model='model.json').items()}
    rows = [(f'c{i}', ('ATCG', 'CAGG', 'AGAT')[i//3]* (40 if i == 8 else 900)) for i in range(9)]
    paths['fasta'].write_text(''.join('>'+k+'\n'+dna+'\n' for k,dna in rows))
    prepare(paths['fasta'], paths['features'])
    meta = paths['features'].with_suffix('.json')
    meta.write_text(json.dumps(dict(json.loads(meta.read_text()), depth_semantics='parent means, zero libraries')))
    ids = np.array([k for k,_ in rows])
    valid = np.arange(9) < 8
    x = np.zeros((9,64))
    for i in range(8):
        x[i, i//3] = 1.
    sha = digest(paths['features'])
    save_arrays(paths['embeddings'], dict(ids=ids, features=x, evidence=valid),
                dict(kind='embeddings', features_sha256=sha))
    for name, bins in [('E032', [(0,1,3,4), (6,7)]), ('E023', [(0,1,2), (3,4,5)])]:
        part = canonical_partition(ids.tolist(), valid, bins, [len(d) for _, d in rows],
                                   dict(min_bin_contigs=1, min_bin_bp=0))
        paths[name].write_text(json.dumps(dict(part, parent_features_sha256=sha, embedding_sha256=digest(paths['embeddings']),
                                               graph_sha256='f'*64)))
    paths['markers'].write_text(json.dumps(dict(calls={}, panel_size=4)))
    scorer.save(paths['model'], {'kind':'fixture'})
    return paths


class PostSealTests(unittest.TestCase):
    """Use toy truth only on the evaluator side of the stage boundary."""

    def test_duplicate_loci_unknown_bp_and_integer_gates(self):
        import importlib.util
        script = Path(__file__).resolve().parents[1]/'experiments/E043-competitive-genome-assignment/evaluate.py'
        spec = importlib.util.spec_from_file_location('e043_evaluate', script)
        evaluator = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(evaluator)
        bank = dict(selected=np.arange(4), offsets=[0,2,5], members=np.array([0,1,0,2,3]),
                    home_group=[0], shortlist=[0,0], shortlist_offsets=[0,0,0,1,2])
        source = [[('x','r',100,[(0,100)])], [('x','r',100,[(50,150)])],
                  [('x','r',100,[(150,250)])], []]
        result = evaluator.opportunities(bank,[0],[100]*4,{'x':300},source.__getitem__)
        self.assertEqual(result['x'], dict(eligible=250, retrievable=250, candidate=200, pure_candidate=150, selected=150))
        oral = dict(reference_bp=2083072211, recovered_bp=732985283, multiple_required_T90=73)
        primary = {'E009-noGLM':dict(reference_bp=554661890,recovered_bp=60241840,T90=10),
                   'E009-GLM':dict(reference_bp=554661890,recovered_bp=60005354,T90=9),
                   'oral-noGLM':{'origin':oral,'known_shared_mask':oral}}
        cause = dict(additional_adequate_fragment_targets=1,same_parent_exposures=10,
                     learned_purity_losses=1,analytic_purity_losses=2,learned_Oral_R95_bp=10,analytic_Oral_R95_bp=10)
        self.assertTrue(evaluator.decision(primary,cause)['outcome'].startswith('KEEP'))
        primary['E009-noGLM']['recovered_bp'] -= 1
        self.assertEqual(evaluator.decision(primary,cause)['outcome'], 'MODIFY')

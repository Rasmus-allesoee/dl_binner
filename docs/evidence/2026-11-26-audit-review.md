# Critical review of the November 22 recovery-architecture audit

Reviewer: Claude (lead research agent from November 26). Scope: the audit at
`ce0c526` ([summary](recovery-architecture-2026-11-22/README.md),
[method survey](recovery-architecture-2026-11-22/methods.md),
[D016](../decisions/D016-competitive-genome-assignment.md)), checked against
the E043 community results that it motivated and against the project's own
retained evidence. This is an interpretation record. It does not rewrite the
audit, and its proposals are hypotheses until tested.

## Short version

The audit's literature and code survey is broad and mostly accurate. Its
*prioritization* went wrong in three ways:

1. It chose a high-risk bespoke mechanism, a learned whole-bin purity scorer
   trained on 33 isolate genomes, from a truth-assisted oracle. It did not test
   the riskiest assumption, that this calibration transfers to real community
   bins, before building around it. E043 shows that the assumption fails on
   E009.
2. It never located our binner against established tools on the hard part of
   the problem. The project's headline metric hides that native SemiBin2
   recovers roughly twice as many *fragmented* Oral genomes as we do.
3. It did not ask how much headroom each development dataset leaves. On E009
   the single-sample assembly caps achievable recovery well below the binning
   problem we want to solve.

Separately, the project's process cost has grown to dominate its throughput.

## What the audit got right

- **Complementarity is real and was measured properly.** The contig-disjoint
  packing ([packing.json](recovery-architecture-2026-11-22/packing.json))
  shows that native SemiBin2's bins add Oral fragmented genomes that none of
  our outputs contain: 68 → 90 fragment-required T90 under truth-assisted
  selection.
- **The expansion audit was a good diagnostic.** E042's gain score did not
  rank safe above harmful expansions (concordance 0.519 per added bp on Oral).
- **Its warnings were correct.** It said that calibration on unrelated
  reference pairs does not validate confidence on retrieved candidates, and
  that a simpler analytic reference should come before investing in a learned
  scorer. E043 confirms both, but the design still made the learned scorer the
  primary arm and the gate.

## Where it went wrong

### 1. An oracle measured an opportunity; the design bet on the hardest way to realize it

The oracle permits truth-assisted choice of whole bins. The cheapest
truth-free ways to harvest such complementarity are well established: pool
candidate bins from several binners and select with single-copy-marker
quality, as in DAS Tool, Binette, MAGScoT and the marker-scored partition
choice in SemiBin2, COMEBin and GenomeFace. The project already does a version
of this (E032). D016 instead combined two new learned components, fragment
membership and a whole-bin pass probability. It trained them on sequence-only
isolate episodes, added depth terms at deployment, and attached a selection
utility that charges (1 − pass) × bin bp. That utility makes the result
hypersensitive to calibration.

Outcome on E009: the learned pass score barely separates pure from impure
real bins (observed pass rates 38–56% across predicted bins of 0.05–0.94).
88% of eligible DNA ended unassigned, and R95 fell from 10.6% to 1.75%.
The local fixture had already shown the symptom (best admissible pass score
0.28, every eligible contig unassigned), but it was read as an acceptable
fixture property. [E043 review](../../experiments/E043-competitive-genome-assignment/completed-review.md)

**Lesson:** before building on a learned score, measure on real retained
candidates whether it *discriminates*, using a rank measure such as AUC, not
only Brier on held-out training-like episodes. Every E043 bank needed for this
was cheap to obtain.

### 2. The headline metric hid where we actually trail

R95 credits one best bin per target. Oral is a CAMI gold-standard assembly
with many single-contig complete genomes, and our recovery there is dominated
by those single contigs ([E040 review](../../experiments/E040-taxonomy-and-native-references/completed-review.md)):

| Oral output | R95 | single-contig T90 | multi-contig T90 | fragment-required T90 |
| --- | ---: | ---: | ---: | ---: |
| Ours, E040 taxonomy post | 35.29% | 162 | 56 | 56 |
| Ours, E032 post | 34.38% | 162 | 57 | 57 |
| Native SemiBin2 2.6.1 (2,500 bp) | 22.75% | 31 | **119** | **73** |

On genomes that need several contigs, which is the normal case for real
read-assembled metagenomes, SemiBin2 is ahead: 119 vs 57 nominal and 73 vs 57
genuinely fragment-required. Its weak single-contig count (31) and R95 point to
a different failure on this gold-standard assembly, which is worth
understanding. On E009 (read-assembled) we lead SemiBin2 and MetaBAT2
(10.6% vs 7.7% and 8.5% R95; 10 vs 7 T90). The overall picture is mixed, not
"ahead of SOTA". The audit had these numbers but did not draw this conclusion.

### 3. Headroom on the development data was not quantified

- **E009 is assembly-limited.** Only 102.8 of 554.7 Mb of reference (18.5%) is
  present in the sample-0 assembly, and only 17 of 156 targets could reach T90
  even counting represented loci. E031/E023 already reaches 10.6% R95 and 10
  T90. The remaining binning headroom is about 8 Mb and 7 genomes. A
  breakthrough cannot show up there. Multi-sample assembly would raise the
  ceiling: per-sample assemblies, concatenated, binned with all coverage and
  split by sample ("multi-split", introduced by VAMB and used by SemiBin2 and
  COMEBin in their benchmarks). The current one-assembly design cannot express
  it.
- **Oral rewards keeping long contigs intact**, as above. Its fragmented
  population is the informative one.

### 4. The highest-evidence levers were catalogued but deprioritized

Published method papers attribute their largest gains to a few recurring
ingredients. These are author-reported results and need local testing:

- representation trained on many reference genomes (GenomeFace) or with
  taxonomy (TaxVAMB);
- multi-view contrastive representation (COMEBin, SemiBin2);
- multi-resolution clustering with single-copy-marker selection;
- multi-sample binning with sample splitting.

The audit's priority list put "external genome-discriminative sequence
training" second and the measured-representation question was never asked
directly. After many downstream constructor experiments (E030–E043), the
project still has no direct measurement of how well our embedding places
contigs of the same genome near each other compared with SemiBin2's, by contig
length. That measurement decides whether representation or grouping is the
bottleneck. E033 already hinted at the answer: raw channels beat that learner
on its fixed query comparison.

### 5. Development data have been reused for about 35 experiments

E009 and Oral have chosen every mechanism since E010. Small gains on them
(E039: +0.03 pp) are within what tuning on the same data can produce. No
prospectively untouched confirmation set has been used. This is already a
project rule. In practice it was never reached because every block stayed on
the same two datasets.

### 6. Process cost

`scripts/` now holds 523 files and 75,790 lines, much of it per-experiment
launch, inspection and admission code, against 14,679 lines in the binner
itself. 73 of the 140 commits since October 24 are `ops:` or `fix:`. AGENTS.md
is 70 KB and STATE.md 175 KB. Each community run needs a new bespoke
launcher/inspector chain. Today's E043 recovery hit three new failure modes in
that chain: an OS upgrade restart, a process-match bug and a lock on a
documentation script. The rigor is valuable, but it limits the project to about
one scientific observation every one to three days.

## What I would investigate instead

These are cheap, local, truth-assisted *diagnostics* on retained outputs. Each
answers a question that changes the next build.

| Question | Measurement | Decision it informs |
| --- | --- | --- |
| Is the representation or the grouping the bottleneck on fragmented genomes? | For E031 embeddings, raw TNF+depth and SemiBin2's own embedding (regenerable from the retained E040 `model.pt` and `data.csv`), the fraction of each contig's k nearest neighbours that share its genome, by length band (1–2.5, 2.5–10, ≥10 kb), on Oral fragmented targets and E009. | A weak representation means investing in representation learning: reference-pretrained composition, multi-view contrastive training. Comparable neighbourhoods with worse bins mean investing in clustering and selection. |
| Where do SemiBin2's extra fragmented genomes sit in our output? | For each Oral target that SemiBin2 recovers at T90 but we do not: is its DNA split across our bins, merged into an impure bin, unassigned or ineligible? | Splitting points to clustering resolution or reclustering. Merging points to discriminating similar genomes. Unassigned points to eligibility or recruitment. |
| Can truth-free marker scoring pick good bins from a pooled library? | Pool E032, E042, E040, native SemiBin2 and the E043 bank. Score each candidate's single-copy-marker completeness and contamination from existing marker calls. Run DAS-Tool-style greedy selection with no overlap, and compare to the 90-genome oracle and to E032. Also report AUC of marker quality versus true 95% purity. | If it captures much of the oracle, a marker-scored multi-candidate selector becomes the next product upgrade. If not, markers are the bottleneck and learning must improve. |

A fourth item is a data decision rather than a diagnostic: choose a
prospective, untouched, read-assembled human-microbiome benchmark with
multi-sample assemblies and published SOTA numbers for confirmation, for
example a CAMI II human short-read dataset scored with AMBER-style
near-complete genome counts.

## Sources worth reading closely next

The audit's links are adequate. Read these for the specific questions above
rather than for breadth: SemiBin2 reclustering and embedding training (pinned
`cluster.py` in methods.md); COMEBin's view construction and multi-resolution
Leiden with marker selection; GenomeFace's pretrained composition model and
marker-scored hierarchy; VAMB's multi-split protocol; and Binette's or DAS
Tool's selection scoring.

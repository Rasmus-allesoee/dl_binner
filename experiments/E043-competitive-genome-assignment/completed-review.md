# E043 completed review

Status: **complete. The frozen disposition is MODIFY.** All four endpoint
gates and the mechanism criterion fail. The full bank's truth-assisted witness
reaches the Oral gate, which implicates scoring and selection rather than
candidate supply. This file owns the observed E043 community results. The
[protocol](protocol.md) owns the frozen criteria, and [OPERATIONS](OPERATIONS.md)
owns the execution history.

## Frozen disposition

`evaluate.decision()` returned `MODIFY` with every criterion false:

| Criterion | Required | Learned-full result | Pass |
| --- | --- | --- | --- |
| E009 GLM off | ≥60,241,840 bp and ≥10 T90 | 9,681,191 bp, 1 T90 | no |
| E009 GLM on | ≥60,005,354 bp and ≥9 T90 | 9,793,538 bp, 1 T90 | no |
| Oral provided origin | ≥732,985,283 bp and ≥73 multi-required T90 | 487,559,939 bp, 20 | no |
| Oral known-shared mask | same | 487,559,939 bp, 20 | no |
| Mechanism | ≥1 newly adequate fragmented target, learned purity losses < analytic, learned Oral R95 ≥ analytic | 6 targets; 7 vs 1 losses; 487.6 vs 704.8 Mb | no |

The outcome is MODIFY rather than ABANDON only because the full bank added six
newly adequate fragmented Oral targets. The protocol's rule for this case says
to prioritize calibration or analytic scoring when the bank is adequate but the
learned choices are poor. It also says a strong fixed-bank witness with poor
realizable recovery implicates scoring or selection. Both apply here. The
combined review ran once on the Mac in 919 s with 2.38 GB peak RSS.
`comparison-review.json` has SHA256 `36774f59…` and is retained under the
ignored `review-combined-20261126/`. Its E009 results are identical to the
earlier partial review.

## Execution and admission

Attempt 1 (`competitive-20261125T220932Z-71fe4a2`) sealed and delivered both E009
modes. Ubuntu unattended-upgrades then restarted the service and killed Oral,
as described in [OPERATIONS](OPERATIONS.md#attempt-1-outcome-and-oral-recovery--november-26).
Both E009 modes received a separate explicit admission
(`SEPARATE_MODE_ADMISSION`, whole workflow FAILED) after every archive member,
output seal, guest upload receipt, stage exit, frozen source byte and
input/axis contract verified. The truth review ran on the Mac afterwards with
the established E039 review prefix (CPython 3.10.15, NumPy 1.26.4, SciPy 1.13.1):
156 s wall time and 652 MB peak RSS for both modes together.

## E009 results (frozen evaluator, conservative-v2 truth)

Full-reference denominator 554,661,890 bp. R95 counts confirmed loci in one
qualifying (≥200 kb, ≥95% confirmed purity) best bin per target.

| Mode / arm | R95 bp | R95 | T90 | Assigned bp of 209.6 Mb eligible |
| --- | ---: | ---: | ---: | ---: |
| **GLM off gate** (E031/E023 + 0.25 pp) | ≥60,241,840 | | ≥10 | |
| E031/E023 reference | 58,855,185 | 10.611% | 10 | |
| E032 post reference | 57,045,092 | 10.285% | 7 | |
| learned-full (primary) | 9,681,191 | 1.745% | 1 | 26.1 Mb |
| analytic-fixed | 54,321,869 | 9.794% | 10 | 143.5 Mb |
| learned-inherited | 6,681,583 | 1.205% | 1 | 13.6 Mb |
| **GLM on gate** | ≥60,005,354 | | ≥9 | |
| E031/E023 reference | 58,618,699 | 10.568% | 9 | |
| E032 post reference | 56,442,339 | 10.176% | 6 | |
| learned-full (primary) | 9,793,538 | 1.766% | 1 | 26.4 Mb |
| analytic-fixed | 52,441,233 | 9.455% | 9 | 137.8 Mb |
| learned-inherited | 10,459,113 | 1.886% | 1 | 17.1 Mb |

**Both E009 endpoints fail, by a wide margin.** The primary learned arm loses
48.6–49.2 Mb against its gate. Compared with E032 it loses every one of 25
changed targets and 5–6 T90 genomes, with no gains.

### Where it failed

- **Candidate supply was not the bottleneck on E009.** The truth-assisted
  contig-disjoint witness over the full bank reaches 59.55 Mb / 10 T90 (off)
  and 59.27 Mb / 9 T90 (on). Summed over targets, pure candidates cover
  60.1 Mb of loci, of which analytic selection kept 54.7 Mb but learned
  selection only 10.6 Mb. The inherited bank's witness is slightly higher
  (59.95 Mb / 11 and 60.18 Mb / 10). The independent generator added no E009
  ceiling.
- **The learned whole-bin pass score barely discriminates purity on real
  bins.** Observed 95%-purity pass rates across its five predicted-score bins
  rise only from 38% to 56% (GLM off, 1,380 candidates). Calibration bins at
  predicted 0.05 and 0.94 pass at 38% and 56%. The analytic score is
  overconfident (Brier 0.439 vs 0.333) and similarly weakly discriminative:
  35% versus 48% observed in its lowest and highest bins.
- **The selection rule converts that pessimism into abstention.** The frozen
  net utility subtracts (1 − pass) × bin bp. Most learned scores fall below
  0.5, so 88% of eligible DNA is left unassigned. The analytic score's
  overconfidence keeps the bins, and it selects broadly like the earlier
  constructors.
- **The fragment-level scorer also abstains.** Among 27,103 GLM-off queries of
  1.0–2.5 kb with measured positive depth, 26,197 fell under the 0.5-logit
  margin and 18,268 previously assigned rows became unassigned.
- **Analytic selection on the same bank is close to, but below, the old
  constructor.** It gains three T90 targets over E032 (ASV399.6, ASV406.4,
  ASV551.0) with no T90 loss, but stays 4.5 Mb (off) and 6.2 Mb (on) below
  E031/E023.

The checkpoint's external pilot measured fragment membership and whole-pass
calibration on held-out sequence-only isolate episodes. That pilot passed. Its
calibration did not transfer to real community candidates with measured depth,
assembly fragmentation and the bank's actual size and mixture distribution. The
local engineering fixture had already shown the warning sign: the best
admissible learned pass score there was 0.2823, and all 64 eligible contigs
stayed unassigned.

### Runtime (8-vCPU e2-highmem-8, three modes in parallel, one numerical thread each)

E009 compare took 1,952 s (off) and 2,000 s (on), at about 5.6 GB peak sampled
RSS for the whole three-mode process tree. Full-bank generation took 723 s and
738 s, whole-bin features 231 s and 261 s, and analytic fixed-bank rescoring
522 s and 531 s. Inherited-bank generation took 378 s and 372 s. Selection took
under 1 s.

## Oral results (frozen evaluator, both truth views)

The Oral recovery attempt (`competitive-20261126T153928Z-48ec933`) completed
with `SUCCESS_VERIFIED` after Oral compare ran for 14,523 s with 6.50 GB
peak sampled RSS ([OPERATIONS](OPERATIONS.md#attempt-1-outcome-and-oral-recovery--november-26)).
The full-reference denominator is 2,083,072,211 bp. The provided-origin and
known-shared-mask views give identical numerators for every arm, so one table
serves both. "Multi-required" means the T90 genome needs more than one contig.
Eligible DNA is 1,443.8 Mb in 508,763 contigs.

| Output | R95 bp | R95 | T90 | single-contig T90 | multi-required T90 | assigned bp |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Gate** | ≥732,985,283 | 35.188% | | | ≥73 | |
| E040 taxonomy post | 735,068,355 | 35.288% | 218 | 162 | 56 | |
| E032 post | 716,132,000 | 34.378% | 219 | 162 | 57 | |
| E042 | 681,198,981 | 32.702% | 223 | 108 | 65 | |
| Native SemiBin2 2.6.1 | 473,837,133 | 22.747% | 150 | 31 | 73 | |
| learned-full (primary) | 487,559,939 | 23.406% | 173 | 152 | 20 | 713.1 Mb |
| analytic-fixed | 704,838,386 | 33.836% | 219 | 162 | 57 | 986.1 Mb |
| learned-inherited | 493,111,127 | 23.672% | 173 | 162 | 11 | 683.6 Mb |
| *Witness, full bank* | *746,183,871* | *35.821%* | *235* | | *73* | |
| *Witness, inherited bank* | *738,904,903* | *35.472%* | *230* | | *68* | |

The witnesses use truth-assisted contig-disjoint selection from each bank. They
show what the candidates contain; no truth-free selector is known to attain
them.

Against E032, learned-full gains 18 targets and loses 124, and its T90 falls
from 219 to 173. Analytic-fixed gains none, loses 15 and keeps all 219 T90,
11.3 Mb below E032.

### What Oral adds to the E009 picture

- **On Oral, the independent generator does reach new genomes.** The full
  bank's witness gains 7.3 Mb and 5 multi-required T90 over the inherited
  bank. Under truth-assisted selection it would meet both Oral gates (746.2 Mb,
  73 multi-required), which no realized arm did. Six fragmented targets have
  an adequate candidate only in the full bank: OTU_97.10732.1, 20031.0,
  22162.0, 23850.0, 29.0 and 31969.0.
- **The learned arm alone realizes some of them.** Learned-full recovers three
  of the six at multi-required T90 (10732.1, 20031.0, 29.0). Neither
  analytic-fixed nor learned-inherited recovers any. Against analytic-fixed it
  gains 10 T90 and loses 56.
- **That small gain is outweighed by abstention.** The learned whole-bin score
  separates purity better on Oral than on E009, but not enough. Over 8,640
  candidates, observed 95%-purity pass rates in its five predicted-score bins
  (means 0.06, 0.30, 0.51, 0.71, 0.96) are 42%, 41%, 26%, 26% and 77%. That is
  non-monotone in the middle, with Brier 0.263. The analytic score passes 31% at
  0.01 and 61% at 0.97, with Brier 0.366. The fragment scorer abstains on
  497,405 of 508,763 queries under the 0.5-logit margin. 97,152 previously
  assigned contigs became unassigned, and only 496 were newly assigned. The
  learned arm assigns 713 Mb against 986 Mb for analytic.
- **Purity damage is worse with learning.** Of 21 old parents exposed to new
  same-parent alternatives, learned-full loses 95% purity on 7 (5 left
  unassigned, 2 split). Analytic-fixed loses 1.
- **Analytic selection on the new bank reproduces E032.** Analytic-fixed
  keeps every E032 T90 genome and adds none. It does not use the new
  fragmented candidates: its utility ranks them below the existing bins.

### Interpretation

Across both datasets, the bundle fails because of its **scoring and
selection**, not its candidate supply. On Oral the bank is good enough to pass
under oracle choice. The learned score is only weakly informative on real
community bins: it is worse on E009 and imperfect on Oral. The frozen failure
cost converts its pessimism into mass abstention. The analytic score keeps
recovery but simply falls back to the old bins. Neither truth-free score finds
the oracle's extra 30–40 Mb or 16 extra multi-required genomes. Per D016's
redirect table, retain the analytic baseline, drop the learned whole-bin scorer
as frozen, and treat truth-free bin quality scoring as the open problem. This
is a development-data result on two communities, with no independent
confirmation.

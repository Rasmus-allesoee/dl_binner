# E043 completed review

Status: **E009 evaluated; Oral recovery running.** The frozen disposition in
[evaluate.py](evaluate.py) needs all three modes and is computed after Oral is
admitted. This file owns the observed E043 community results. The
[protocol](protocol.md) owns the frozen criteria, and [OPERATIONS](OPERATIONS.md)
owns the execution history.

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

## Oral

Pending. See [OPERATIONS](OPERATIONS.md#attempt-1-outcome-and-oral-recovery--november-26).

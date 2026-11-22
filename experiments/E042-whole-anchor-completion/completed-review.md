# E042 completed comparison, November 22

Whole anchors recover more fragmented Oral genomes. The policy loses
weighted R95 in every mode and falls short of the stronger E009 comparators.
The frozen disposition is **MODIFY**. Retain whole-anchor candidate
generation as an experimental component and keep the existing default.
[Prospective criteria](design.md#frozen-evaluation-and-decision),
[integer and target results](comparison-review.json), [all target rows](targets.tsv).

## Matched recovery

| Mode | E032 R95 | E042 R95 | Change, pp | E042 represented-locus R95 | Total T90 | T90 requiring multiple contigs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| E009 GLM off | 10.2847% | 10.2152% | −0.0694 | 55.1219% | 7 → 7 | 7 → 7 |
| E009 GLM on | 10.1760% | 10.0629% | −0.1131 | 54.2998% | 6 → 6 | 6 → 6 |
| Oral ten depth, GLM off | 34.3786% | 32.7016% | −1.6770 | 40.7909% | 219 → 223 | 57 → 65 |

The stronger retained E031/E023 runs reach **10.6110% / 10 T90** with
GLM off and **10.5684% / 9 T90** with GLM on. Original E023 GLM-on
**10.4163%** and native E009 MetaBAT2 **8.5493%** and SemiBin2
**7.7087%** remain context. Oral's known-shared sensitivity gives the
same change as the provided-origin oracle. Only the genuine new
fragmented-target gate passes. The matched nonregression, known-shared
and E009 anchor gates fail.
[E031 review](../../docs/evidence/2026-11-03-e031-learning-and-recovery-priority.md),
[E040 native comparisons](../E040-taxonomy-and-native-references/completed-review.md).

E009 keeps conservative v2, 3.3034% N quarantine, 156 targets and
554,661,890 full reference bp. The represented 102,790,342 bp only
permit 17 targets to reach T90 on locus availability alone. Oral
keeps the separately named provided-origin and known-shared analyses
over 799 targets and 2,083,072,211 full reference bp, with
1,669,979,389 represented. Its labels are verified origins, with
exhaustive sequence uniqueness unresolved. All 145,702 E009 rows and
231,678,157 assembly bp and all 1,286,547 Oral rows and 1,669,981,123
assembly bp are present, including excluded, short, unknown, non-target
and unassigned cases. The ten measured depth columns keep their
original order in every mode. R95 counts duplicate-safe reference
loci recovered from a best bin of at least 200 kb and at least 95%
confirmed purity, over the full provided reference. T90 also requires
at least 90% recovery of a target's full reference.

## Fragmentation and quality

| Oral output | Single-contig T90 | Multi-contig T90 | One contig suffices in the multi-contig bin | Multiple contigs required |
| --- | ---: | ---: | ---: | ---: |
| E032 post | 162 | 57 | 0 | 57 |
| E041 post | 162 | 57 | 0 | 57 |
| E042 post | 108 | 115 | 50 | 65 |
| E040 SemiBin2 native 2,500 bp | 31 | 119 | 46 | 73 |
| E040 taxonomy | 162 | 56 | 0 | 56 |

E042 gains nine T90 targets and loses five. Nine genuinely require
multiple contigs in the winning bin. Losses include one previously
fragment-required target and four previously recovered singletons.
Fifty of E042's 115 nominal multi-contig T90 bins already contain a
member with 90% confirmed locus support. SemiBin2's remaining advantage
in fragmented targets narrows from 16 to eight, using different
native inputs and construction. The unchanged E040 taxonomy gains
0.9091 weighted R95 points to 35.2877% while losing one net fragmented
T90 target. Confident incompatible taxonomy is a plausible additional
check for across-lineage recruitment. Similar strain annotations,
no hits and shared taxonomy leave key failures unresolved. Keep that
interaction prospective rather than assuming E040 transfers to E042.
[Within-bin source-locus dependence](oral-fragment-audit.json).

| E042 mode | Emitted bins | HQ | MQ | LQ | Median completeness | Median impurity upper bound |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| E009 GLM off | 130 | 9 | 14 | 35 | 4.00% | 15.22% |
| E009 GLM on | 128 | 8 | 16 | 38 | 5.30% | 13.21% |
| Oral ten depth, GLM off | 2,671 | 223 | 66 | 1,533 | 1.38% | 0.00% |

These are threshold-based tiers. RNA quality requirements were outside
the evaluated evidence. Confirmed per-bin completeness uses the union
of source loci over the full dominant-source reference. Impurity is
one minus confirmed purity over all bin DNA, an upper bound that includes
unresolved DNA. Confirmed other-origin DNA is separately recorded.
Population/size policies differ from the SemiBin2 200 kb emission floor.
[All 5,600 per-bin/truth rows](bin-quality.tsv),
[E040 contextual per-bin results](../E040-taxonomy-and-native-references/bin-quality.tsv).

## What the intervention establishes

All 295 Oral long singletons were available as complete anchors. Across
603 anchors the policy generated 405 alternatives and selected 394.
Among the 32 focal native-only fragmented targets, 27 appear in at least
one alternative. Nine have both 90% full-reference support and 95% purity
in a candidate, and all nine are selected. E041 had three adequate
proposals and selected one. The whole-anchor mechanism opens a real
recovery route. The remaining focal losses leave room in proposal
support and intermediate purity, even if selection were ideal.

Whole-bin atomicity passes independently for all 131 / 129 / 3,294 E032
bins. Atomicity protects membership and cannot guarantee quality after
adding DNA. In E009, all weighted loss comes from one target in both
modes. ASV729.15 had confirmed purity 96.97% and 96.03% before the
additions. Its same complete parents fall to 82.61% and 81.45% while
confirmed completeness increases. Thirteen and ten other E009 targets
gain credited loci, respectively, without any new T90. In Oral, 42 of
43 targets with weighted losses still dominate their retained-parent
destination below 95% purity. The other becomes subordinate in a
merged bin. For example, the largest Oral loss comes from a parent
dropping from 95.07% to 93.09% confirmed purity while gaining some of
its correctly attributed sequence. The 95% threshold makes these
contaminating additions consequential. Cached graph and profile
agreement plus marker conflict checks did not separate enough good
additions from bad. This exposes a weakness in the evidence used to
accept expansions. It does not identify which new representation or
graph would eliminate it.
[Independent original-parent loss audit](parent-loss-audit.json).

A lower SemiBin2 cutoff improves eligibility fairness. The native
2,500 bp input is 60,211 Oral contigs / 1.009 Gb. An explicit 1,000 bp
run would use up to 215,970 / 1.241 Gb, closer to our 500 bp
508,763 / 1.444 Gb. A genuine common-cutoff result would require
both arms to consume the same eligible pool under a declared policy.
Preserve the native reference as a complementary result and report
actual emitted eligibility even at a common cutoff. E042's matched
change already shares identical input DNA, so differing native
cutoffs do not explain its paired losses.
[Cutoff analysis](OPERATIONS.md#semibin2-and-dataset-interpretation).

## Strongest next step

Pause isolated recruitment and selector variants. Conduct the deeper
source-bound architecture and benchmark audit, prioritizing a credible
read-derived community with enough fragmented, represented targets.
In parallel, use the accepted results to determine where biologically
correct fragments disappear among retrieval, candidate generation and
selection. Prioritize a substantial joint assignment or independent
information redesign only after that diagnosis. This preserves the
measured Oral gain as evidence and addresses the demonstrated purity
problem, instead of expecting another size, graph-rank or marker
threshold to generalize. Mixing a new architecture test with a new
benchmark still requires fixed comparisons on each input.
[Initial source and dataset checks](../../docs/evidence/2026-11-22-recovery-architecture-audit-entry.md),
[Exact following prompt](OPERATIONS.md#exact-following-prompt).

All three native modes and collection completed. Local compact review
used about 1.93 GB sampled peak RSS for Oral and retained the original
Mac portability tolerance. All mode reviews and parent checks exited
successfully. Local tests cover source, real tiny cached readers and
serialization, synthetic positive completions with intact donors and
conflict cases, exact reload and complete DNA export. Earlier local
import-scope and preflight field refusals remain in their journals.
[Local engineering](local-observed.json), [local evaluation](local-review-observed.json),
[verified native delivery and prices](completed-observed.json).

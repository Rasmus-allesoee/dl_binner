# E041 completed comparison, November 22

The common marker-seeded policy ran in all three frozen modes with exact
E031 learning, E032 parent partitions, and ten measured depth columns.
**Disposition: MODIFY, withhold this rule from the default.** Weighted
full-reference R95 falls in every mode. One new fragmented T90 target
replaces a loss in E009 GLM off and Oral, and E009 GLM on gains none.
All four prospective keep checks fail.
[Frozen design](design.md), [paired metrics](comparison-review.json),
[per-target changes](targets.tsv).

## Recovery

| Matched mode | E032 R95 | E041 R95 | Change, pp | E041 represented-locus R95 | Single-contig T90 | Multi-contig T90 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| E009 GLM off | 10.2847% | 9.9953% | −0.2893 | 53.9353% | 0 → 0 | 7 → 7 |
| E009 GLM on | 10.1760% | 9.6651% | −0.5109 | 52.1532% | 0 → 0 | 6 → 6 |
| Oral measured depth, GLM off | 34.3786% | 34.2042% | −0.1745 | 42.6651% | 162 → 162 | 57 → 57 |

The stronger E031/E023 E009 GLM-on anchor remains 10.5684% and nine
multi-contig T90 targets. Native E009 SemiBin2 at 2,500 bp reads
7.7087% and seven multi-contig T90. Oral native SemiBin2 final at 2,500 bp
has 22.7470% R95, 31 single-contig and 119 multi-contig T90. The
separate E040 Oral taxonomy treatment has 35.2877%, 162 and 56,
respectively. Reuse those accepted results.
[E040 closed comparisons](../E040-taxonomy-and-native-references/completed-review.md).

The scope is development. E009 uses conservative sequence truth v2 and
3.3034% N quarantine across 156 targets and 554,661,890 full reference bp.
Only 102,790,342 bp are represented under that contract. Oral uses the
provided-origin oracle across 799 targets and 2,083,072,211 full reference
bp, with 1,669,979,389 represented. Known-shared masking leaves the Oral
paired loss unchanged to the shown precision. Native length eligibility,
short and excluded rows, unassigned DNA, and ambiguous sequences remain
in their existing denominators.

## Quality by emitted bin

| Mode | Bins | HQ | MQ | LQ | Median completeness | Median impurity upper bound |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| E041 E009 GLM off | 134 | 9 | 14 | 39 | 5.30% | 14.21% |
| E041 E009 GLM on | 134 | 8 | 15 | 42 | 5.86% | 12.83% |
| E041 Oral measured depth | 3,184 | 219 | 74 | 2,048 | 1.28% | 0.00% |
| E040 Oral SemiBin2 final | 455 | 150 | 60 | 29 | 95.26% | 8.20% |
| E040 Oral taxonomy final | 3,329 | 218 | 78 | 2,147 | 1.26% | 0.00% |

Completeness uses confirmed nonoverlapping reference loci against the full
reference length of the dominant source. The impurity upper bound is one
minus confirmed all-DNA purity and includes unresolved DNA. The table also
records confirmed other-origin DNA separately. These are numerical HQ/MQ/LQ
tiers without required RNA screening. Counts and medians depend on the
emitted-bin population and size policy. See [all E041 bin rows](bin-quality.tsv)
and [retained contextual rows](../E040-taxonomy-and-native-references/bin-quality.tsv).

## Which gains actually require grouping?

| Oral output | Single-contig T90 | Multi-contig T90, one contig sufficient | T90 requiring multiple contigs |
| --- | ---: | ---: | ---: |
| E032 post | 162 | 0 | 57 |
| E041 post | 162 | 0 | 57 |
| E040 taxonomy post | 162 | 0 | 56 |
| E040 SemiBin2 2,500 bp final | 31 | 46 | 73 |

The independent audit checks whether one member of each winning bin
already supplies at least 90% of its full reference's confirmed loci.
SemiBin2 still has a **16-target advantage** over E032 and E041 on the
fragment-required count. It has 32 fragmented successes that E032 missed
and misses 16 that E032 recovered. The 46 other native multi-contig bins
already have enough support in one contig. These are same-assembly
development comparisons with different native eligibility, coverage
features, learning and grouping. They establish a fragmented-recovery
opportunity on Oral without isolating a cause across whole tools.
[Oral locus and fragmentation audit](oral-fragment-audit.json).

Oral's observed 2,500 bp SemiBin2 input was 60,211 contigs / 1,008,845,967 bp.
E041 used 508,763 eligible contigs / 1,443,827,664 bp at 500 bp.
The E009 native reference admitted 9,812 contigs / 133,052,224 bp.
Both E041 E009 modes used 89,041 eligible contigs / 209,642,703 bp.
At 1,000 bp the sequence-qualified Oral population would be 215,970 /
1,240,650,261 bp, about 3.59 times the rows of the retained native run.
This was computed from verified full input lengths. It remains a prospective
native sensitivity. Changing the flag changes model inputs and grouping
work as well as contig eligibility. One 1,000 bp run using restored sorted
ten-BAM evidence would make a useful sensitivity if length becomes the
next decision. Keep the native 2,500 bp result as the reference and
explicitly report actual emitted eligibility for that new run.
[Cutoff and source notes](OPERATIONS.md#separate-interpretation-scope).

## What limited this candidate

On Oral, 15,383 seeds produce 12,336 deduplicated alternatives. The
policy takes 59, of which 47 span at least two previously assigned bins.
The 32 focal Oral genomes all have 90% reference support on E041-eligible
contigs. **Only seven retain that much support outside the 295 protected
long singleton bins.** For the other 25, the lock made T90 unattainable
for new candidates even with perfect selection. Sixteen focal targets
occur in a generated alternative. Three reach T90 support and 95% purity
in the pool and one is selected. OTU_97.360.1 gains T90, alongside loss of
OTU_97.11308.0. This distinguishes an availability constraint from later
proposal and selection limits.

The E009 results expose two different costs of the rule. In GLM-on,
ASV284.4 carried 1.99 Mb of credited loci at 95.52% confirmed purity
before replacement. Its new dominant bin has 2.11 Mb of confirmed query
DNA and 90.40% confirmed purity, giving zero R95 credit. In GLM-off,
ASV150.14's old coherent parent was split into two still-pure bins.
It falls from 90.22% to 75.50% full-reference recovery while ASV284.4
gains T90. An improving size-weighted marker/profile proxy can therefore
accept either a mixed merge or an oversplit donor. A safe whole-parent
alternative remained in the record. Actual selection needed a stronger
protection criterion. [Candidate and donor audit](candidate-audit.json).

E040 taxonomy remains useful optional evidence. The matched Oral
taxonomy gain of 0.9091 weighted R95 points came with two fragmented T90
gains and three losses. Confident incompatible classifier annotations
could help reject some mixed additions, especially across lineages.
Shared taxonomic labels cannot resolve all strain-level mistakes or
restore contigs barred from the candidate pool. Test any taxonomy
interaction as a separate prospective comparison after the anchor
construction question is resolved.

## Strongest next step

Build **whole-anchor bin completion**. Keep each existing long singleton
and coherent parent as an unchanged alternative. Let the complete contig
or parent seed a candidate that gathers compatible fragments across
boundaries. Prevent destructive donor carve-outs and require independent
profile support for each addition. Use E031 fixed views and measure the
result under one common rule. This directly addresses the protection
that excluded necessary loci for 25 of the 32 Oral targets, and the
E009 failure modes identify the merge and donor checks that matter.
A wider graph search alone would leave the lock in place. Another native
reference run or a taxonomy stack would address a different uncertainty.
[Next exact prompt](OPERATIONS.md#exact-following-prompt).

The local Oral review initially hit the Mac filesystem reserve before
scoring. Its recovery used the existing compact feature and streamed
assignment reader with the same admitted rows and evaluator math.
The successful Oral pass peaked at 2.03 GB sampled RSS, with at least
1.55 GiB free. The initial focal audit rejected unlike manifest schemas.
The corrected audit verifies the complete admitted MD5 and SHA256
receipt and reuses closed scores. Both refusals are preserved. Native
science ran once. Allocation and delivery are documented separately.
[Local review receipt](local-review-observed.json),
[native receipt](completed-observed.json).

# Interpreting recovery headroom and small gains

## Measured E009 headroom

The exact retained E031/E023 GLM-on result recovers 58,618,699 of
102,790,342 confirmed represented reference bp, or 57.03%. We traced the
44,171,643 remaining reference bp through the admitted sequence-truth-v2
intervals and the actual E031/E023 and SemiBin2 eligibility and assignments.
For each reference locus, its longest confirmed carrier sets the length
stratum. Eligibility tests all confirmed carriers. This counts repeated
coordinates once, including loci represented on more than one contig length.
[Audit and checksums](E009-headroom.json), [per-target table](E009-headroom-targets.tsv).

| Longest confirmed carrier | Unrecovered bp | Of which eligible to E031 | Of which eligible to SemiBin2 |
| --- | ---: | ---: | ---: |
| <500 bp | 6,308,957 | 0 | 0 |
| 500–999 bp | 6,328,961 | 6,328,961 | 0 |
| 1,000–1,499 bp | 3,072,494 | 3,072,494 | 0 |
| 1,500–1,999 bp | 1,913,820 | 1,913,820 | 0 |
| 2,000–2,499 bp | 1,429,079 | 1,429,079 | 0 |
| 2,500–3,999 bp | 2,501,577 | 2,501,577 | 2,501,577 |
| 4,000–4,999 bp | 1,069,595 | 1,069,595 | 1,069,595 |
| 5,000–9,999 bp | 2,950,768 | 2,950,768 | 2,950,768 |
| ≥10,000 bp | 18,596,392 | 18,596,392 | 18,596,392 |
| **Total** | **44,171,643** | **37,862,686** | **25,118,332** |

Under 1,000 bp accounts for 28.6% of the gap. The native 2,500 bp threshold
still leaves **56.9%** of the gap on eligible contigs. Among those 25.12 Mb,
16.08 Mb occurs only in E031 bins failing the joint size/purity gate and
9.04 Mb is eligible but unassigned. For 17.63 Mb of the total gap, at least
one ≥2,500 bp carrier itself has ≥95% confirmed target DNA. True origins
are available for this diagnostic only. High support of a carrier does
not establish that its observed features distinguish it from another strain.
No unrecovered locus is supported by a second qualifying emitted E031 bin
for that target. This check concerns the emitted E031/E023 partition. E039's
separate E032 trace counts alternatives in a larger candidate pool.

| Quantity | Represented or recovered bp | Full-reference R95 scale | Targets with enough evidence for T90 |
| --- | ---: | ---: | ---: |
| Full v2 representation ceiling | 102,790,342 | 18.5321% | 17 |
| E031 eligibility ceiling | 96,481,385 | 17.3946% | 17 |
| Observed SemiBin2 eligibility ceiling | 74,839,732 | 13.4929% | 14 |
| Observed E031/E023 GLM-on recovery | 58,618,699 | 10.5684% | 9 actually recovered |
| Observed SemiBin2 recovery | 42,757,137 | 7.7087% | 7 actually recovered |

The two eligible ceilings use all supported loci on admissible contigs even
when no single pure bin could contain them. SemiBin2 recovered 1,140,853
confirmed bp outside E031/E023 GLM-on's best bins. Their union covers 59,759,552
bp, or 10.7741% on the full denominator, as a locus-level comparison. It may
combine incompatible bins and supplies no score for a realizable partition.
More of E009's long eligible DNA may be recoverable. Conversely, 451.87 Mb
of the provided references has no confirmed represented locus under v2 and
is outside the scope of a binner given this assembly. This is a dataset and
truth constraint alongside a method gap on long contigs.

The native SemiBin2 cutoffs here are 2,500 bp for binning and 4,000 bp for
paired halves. Its implementation also has a 1,000 bp binning path for
different input length distributions. The length trade-off is real because
shorter fragments provide fewer observed k-mers and reads for abundance
estimation. Downstream gene calls can also be incomplete. Neither this audit
nor a native cutoff measures downstream gene utility. The E031/E023 anchor
already recovers 8.90 Mb of confirmed loci supported only below 2,500 bp.
Keep short DNA available for evidence-driven recruitment while diagnosing the
much larger long eligible gap. [Pinned SemiBin2 source](https://github.com/BigDataBiology/SemiBin/blob/bfce0e6000795bca61e442431e332928d6dae4df/SemiBin/utils.py),
[VAMB input guidance](https://vamb.readthedocs.io/en/latest/how_to_run.html).

## Prior interpretation and comparison rationale

E009 has **102,790,342 confirmed represented reference bp** out of
554,661,890 provided bacterial reference bp. Under the admitted v2 truth, its
full-reference weighted R95 cannot exceed **18.5321%**. That ceiling preserves
all provided targets and incorporates the 3.3034% N quarantine. E031/E023
GLM-on's 10.5684% uses about 57% of the confirmed represented bp. About
44.2 million confirmed reference bp remain outside that arm's accepted best
bins. Some will remain hard to separate. Nine multi-contig T90 targets were
recovered and 17 targets have enough confirmed assembled sequence to be
eligible in principle. This supports two distinct limits. More informative
or complete assemblies can move the full-reference ceiling. Better recovery
of represented DNA can improve the result using this same assembly.
[Accepted E038 and reference ceilings](../E038-indexed-taxonomy/completed-review.md),
[E031 frozen E023 construction](../E031-bootstrap-preserving-learning/learning-review.json).

E039 identifies opportunities within the second limit. Four of 11 matched
E032 GLM-on T90 misses with sufficient representation had a suitable whole
candidate already available. The other seven lacked one. E039 made small
net R95 gains in all three modes and gained zero multi-contig T90 targets.
It moved substantial confirmed DNA between bins with the same dominant
origin and released DNA supporting its old donor. Those results point to
both competing bin choices and mixed or incomplete candidate generation.
The small gain does not establish that the current architecture has reached
an optimum. [E039 paired diagnostics](../E039-genome-core-reassignment/completed-review.md).

The two new SemiBin2 references test attainability with the same assembly and
ten retained placements. The native source rule predicts a 2,500 bp cutoff
in both. In E009, 9,812 contigs and 133,052,224 bp meet it. In Oral, 60,211
contigs and 1,008,845,967 bp meet it. The 4,000 bp split rule projects 5,272
and 32,045 parent contigs, respectively. These are exact length counts from
both accepted FASTAs, before the actual native feature and emission gates.
The reference has its own coverage calculation, split-view training,
clustering and bin floor. A gain on the same targets would establish usable
headroom, then support a focused mechanism comparison. A similar or lower
score supplies only the outcome of that one native tool and configuration.
Oral's pooled GSA supports many intact bins, so compare multi-contig T90 and
the same target/length populations separately. The two communities remain
development data. [Native evaluation scope](OPERATIONS.md#frozen-interpretation).

Small improvements can earn a place in the research implementation before
they earn a default. **E039 remains MODIFY and available as an optional
component.** Its paired bp and target changes remain useful. A default
change needs consistent practical benefit and acceptable trade-offs in the
intended common mode, with runtime and regressions considered. For a future
combination, freeze one proposed integration whose components address
complementary failures, then compare it against the strongest unchanged
pipeline on identical inputs. Use a single component removal only when its
interaction would change the decision. Per-target losses, conditional
recovery and DNA movements reveal effects hidden by a community average.
For future comparisons, state the practical gain in both full-reference and
assembly-conditional units. On E009, 0.5 percentage points of full-reference
R95 is about 2.7 percentage points of represented recovery. The E039 GLM-on
gain is about 0.069 percentage points on the latter scale. This still supports
component retention more directly than promotion. This approach leaves E039's
original criterion and result unchanged.
[D015 development policy](../../docs/decisions/D015-coherent-prototype-upgrade.md).

The [retained per-bin context](retained-quality-context.json) indexes 15
previously evaluated mode/truth outputs, including both MetaBAT2 references,
E031/E023, E032, E038 and E039. It links each original bin table and records
its byte binding, median completeness, median impurity upper bound and
threshold-based HQ/MQ/LQ counts. Completeness uses a duplicate-safe union
against each dominant origin's full reference. One minus confirmed purity
includes unresolved bp, for which confirmed other-origin fraction is
reported separately. These are numerical quality tiers without RNA
screening. E040 appends the same summaries for each admitted new result.
Compare bin-size populations alongside these summaries. For example, E039
and E032 have identical tier counts by mode, while E039's E009 GLM-on median
impurity upper bound rises from 12.32% to 13.14%. That trade-off is visible
even though weighted R95 rises. Whole-tool bin count and median completeness
also depend on the native minimum emitted bin size.

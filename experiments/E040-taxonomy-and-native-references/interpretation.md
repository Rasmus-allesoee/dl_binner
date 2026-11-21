# Interpreting recovery headroom and small gains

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

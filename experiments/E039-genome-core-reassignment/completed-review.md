# E039 completed review

The common reassignment rule improves weighted R95 slightly in all three
modes, with **zero new multi-contig T90 targets**. It misses the stronger
E031/E023 GLM-on anchor and the practical gain requirement. The frozen
disposition is **MODIFY**. Preserve the result as a bounded mechanism test and
keep the existing constructor as the development baseline.
[Exact comparison](comparison-review.json), [per-target results](targets.tsv).

| Mode | Retained E032 R95 | E039 R95 | Gain in percentage points | Multi-contig T90 |
|---|---:|---:|---:|---:|
| E009 GLM off | 10.2847% | 10.3170% | +0.0323 | 7 to 7 |
| E009 GLM on | 10.1760% | 10.1887% | +0.0127 | 6 to 6 |
| Oral measured depth, no GLM | 34.3786% | 34.4499% | +0.0713 | 57 to 57 |

E009 GLM-on context remains E038 10.3330% and seven multi-contig T90,
original E023 10.4163% and nine, stronger E031/E023 10.5684% and nine,
and native MetaBAT2 8.5493% and five on its actual eligibility. E039's
matched baseline is E032 in each mode. The same reassignment policy used
the original E031 representation and ten measured depth columns. The
two datasets and three information modes are development comparisons.

Evaluators retain all 156 E009 targets with 554,661,890 full reference bp,
3.3034% N-quarantine, and 799 Oral targets with 2,083,072,211 full reference
bp. E009 confirms 102,790,342 represented bp. E039 recovers 55.6708% and
54.9787% of that confirmed representation with GLM off and on. Oral
provided-origin conditional R95 is 42.9716%. Known-shared-mask Oral R95
also reports 34.4499%, with 162 single-contig plus 57 multi-contig T90.
Retain length, origin, exclusion, marker, measured-zero and all unassigned
DNA populations. Numerical tiers use sequence support and an impurity upper
bound that includes unresolved DNA. RNA requirements for formal MIMAG HQ
were outside this secondary diagnostic. [Review bindings](review-observed.json).

## What moved

| Mode | Reassigned contigs | Recruited contigs | Released contigs | Net confirmed reference bp recovered |
|---|---:|---:|---:|---:|
| E009 GLM off | 325 | 314 | 485 | +179,109 |
| E009 GLM on | 61 | 373 | 88 | +70,488 |
| Oral measured depth, no GLM | 33 | 1,329 | 0 | +1,485,005 |

No target lost recovered reference bp under the frozen scoring, with gains
in seven, seven and 34 targets, respectively. The largest changes are
ASV73.2 (+116,339 bp, GLM off), ASV729.15 (+45,633 bp, GLM on) and
OTU_97.45181.0 (+291,209 bp). Most of the E009 transfer bp associated with
known origins went between bins with the same old dominant origin. For E009
GLM off, 463,025 of 487,625 released bp supported the donor's dominant
origin. The profiles marked their outlier status but do not establish
that releasing a fragment removes contamination. GLM-on releases include
67,034 bp supporting the donor's dominant origin and 71,285 bp supporting
other origins. On Oral, 1.81 Mb of the recruited 2.04 Mb supports old
receiver origins under the provided-origin oracle. These comparisons
describe old bin context, with distinct unresolved/shared meanings.

Four of 11 E009 GLM-on T90 misses with enough represented reference have
a suitable whole candidate in the old pool. The fixed-core rule preserves
anchors and changes comparatively little contested DNA. Its modest gains
therefore leave both candidate overlap selection and cross-genome mixing
as open mechanisms. The release evidence also argues against loosening
these thresholds to seek a bigger effect on the same community. Do not
treat the rule as a reliable detector of contamination.

## Execution and cost

GCP confirmed termination at **21:46:38.849 Copenhagen, November 20**.
In the initial run a late package-origin check allowed the legacy checkout
overlay to win. The check refused the worker before reassignment. The
repaired standalone CLI validates the owned package before scientific imports.
The continuation reran only that narrow entry-point contract on the same tiny
fixture and reverified the passed runtime and cache bytes. All six new
selection/audit stages exited 0 using verified E031/E032 caches. The parent
exited 0, the closed return delivered and the boot/process watcher stopped
the VM. Nine return objects, 698 regular members, one exact alias and
615 executed source files verify for the successful phase. The earlier
failure archive also verifies. [Native closure](completed-native.json),
[isolated-path repair](setup-repair.json).

Both allocations total **15 min 39 s**. Scientific stages total 218.55 s
serial wall time and 238.82 sampled CPU seconds, with 5.69 GB sampled peak
RSS. The resumed science uses about 0.32 GiB additional disk at its sampled
peak. The first boot staged about 3.21 GB of verified caches and setup.
Combined incremental gross estimates are $0.0956 compute, $0.0127 export
and $0.00084 new archive storage. Total about **$0.109**, or **$0.459** with
the operations allowance. Existing storage is separate. Dates remain
November 26 and December 3. The preflight verifies credit availability and
ordinary first-party SKUs. Allocations and returns price the run independently
of the delayed credit display. [Cost and storage record](completed-native.json),
[Google Cloud terms](https://docs.cloud.google.com/free/docs/free-cloud-features).

The first local GLM-on review hit a shared-volume growth guard and had
written no result. The first Oral review kept a complete two-mode primary
evaluation before the Mac hit the physical disk reserve during diagnostics.
The continuation binds that primary output, streams the original assignment
table and loads only feature fields needed by the existing diagnostics.
The accepted four-thread evaluator and purity/recovery rules are unchanged.
All final review outputs and failed logs remain in the local evidence.
[Offline review proof](review-observed.json).

## Next decision

Qualify one matched indexed Oral taxonomy transfer while the verified
index is available. E038's original E009 decision remains MODIFY. E039
addresses fragmentation with limited gains and gives no additional evidence
about taxonomy. The Oral E031 measured-depth/no-GLM path and E032 constructor
can separate the E038 adapter's contribution from that cached experiment.
The E009 classifier-only timing suggests 70–86 minutes for Oral when scaled
by DNA or record count. The E009 exact retrieval stage took about 204 s.
A quadratic shape projection on Oral's eligible axis is about 1 h 51 min
for that stage. Both are planning estimates. Require actual Oral shape,
memory and full schedule estimates before launching the fit. The whole
12-hour case has purpose as a bounded exploratory transfer before the
retention decision.

Use the prepared native SemiBin2 reference as a separate recovery comparison.
The existing ten BAM sizes, EOF checks and every sorted reference header
match the frozen E009 contig FASTA. This fresh availability check did not
rehash complete alignment payloads. The exact release predicts 9,812
length-eligible contigs (133.05 Mb) at the native 2,500 bp cutoff because
17.49% of the assembly bp is in its 1,000–2,500 bp decision range.
Actual native eligibility and SHA256/decoding still need the separate
environment gate. Keep the full denominators and both pre/final outputs.
[Reference lock](semibin-plan.json), [BAM availability](semibin-input-observed.json),
[separate price and taxonomy cases](separate-comparisons.md).

If the matched Oral transfer provides useful calls and recovery, carry the
optional annotation path into the next common comparison. If its reliability or
the changed representation creates a new failure, distinguish missing calls
from within-genus mixing. One justified later use is evidence against
high-confidence broad-lineage conflicts in mixed bins. Same-genus agreement
can cover multiple genomes. This is a more targeted alternative to
refitting classifier/rank choices on the same outcomes. Keep the separate
SemiBin2 decision and independent read-derived confirmation needs visible.

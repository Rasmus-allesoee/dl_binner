# E040 completed review

All three native blocks completed and collected. The existing VM terminated
November 21 at 23:22:11.928 Copenhagen after the matching watchdog's shutdown
request at 23:20:59.743. The parent exited 0 and all 41 stage exits and private
object generations passed. Six archives supplied 1,296 regular inventory
members, 66 aliases and exact `c7fddd6` source. This includes all returned
science, logs, gates and compact terminal objects. Original BAMs, sorted
scratch and the reused classifier index have separate provenance and retention.
The closure required only private reads and local review.
[Native closure and priced resources](completed-observed.json).

## Recovery and secondary bin quality

Weighted R95 credits duplicate-safe target reference bp in that target's best
bin with at least 95% confirmed all-bin purity and 200 kb emitted DNA. Full
denominators are 156 E009 targets (554,661,890 bp) and 799 Oral targets
(2,083,072,211 bp). The E009 sequence-truth-v2 review retains the 3.3034%
N quarantine. Oral uses the provided-origin oracle and separately retains the
known-shared mask. Their primary and tier counts agree here. The mask changes
Oral available bp from 1,669,979,389 to 1,669,967,326. The origin oracle does
not measure exhaustive sequence uniqueness or unseen-genome performance.

| Evaluated output | Full reference R95 | Assembly-conditional R95 | Multi-contig T90 | Single-contig T90 |
| --- | ---: | ---: | ---: | ---: |
| E009 native SemiBin2 pre and final (identical assignments) | 7.7087% | 41.5965% | 7 | 0 |
| Oral native SemiBin2 pre | 11.6961% | 14.5893% | 54 | 14 |
| Oral native SemiBin2 final | 22.7470% | 28.3738% | 119 | 31 |
| Oral taxonomy pre | 34.9356% | 43.5774% | 56 | 162 |
| Oral taxonomy post | 35.2877% | 44.0166% | 56 | 162 |

Completeness is the bin's union of supported reference coordinates divided by
the full length of its dominant reference genome. Impurity uses one minus
confirmed all-bin purity, an upper bound that includes unresolved DNA. The
per-bin table also gives the confirmed other-origin fraction, for example
1.81% median across all E009 SemiBin2 bins versus 15.08% upper-bound impurity.
Threshold tiers are exclusive. HQ requires completeness >90% and impurity
<5%. Remaining MQ requires completeness ≥50% and impurity <10%. LQ requires
completeness <50% and impurity <10%. High-impurity or unresolved bins are
reported separately. These are threshold-based tiers without RNA screening.

| Evaluated output | Bins | HQ | MQ | LQ | High impurity or unresolved | Median completeness | Median impurity upper bound |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| E009 SemiBin2 pre and final | 52 | 7 | 8 | 6 | 31 | 44.40% | 15.08% |
| Oral SemiBin2 pre | 255 | 68 | 24 | 24 | 139 | 95.97% | 15.82% |
| Oral SemiBin2 final | 455 | 150 | 60 | 29 | 216 | 95.26% | 8.20% |
| Oral taxonomy pre | 3,329 | 218 | 75 | 2,150 | 886 | 1.26% | 0.00% |
| Oral taxonomy post | 3,329 | 218 | 78 | 2,147 | 886 | 1.26% | 0.00% |
| Retained E031/E023 E009 GLM-on, selected | 74 | 10 | 15 | 14 | 35 | 51.59% | 4.10% |
| Retained native E009 MetaBAT2 | 43 | 7 | 11 | 9 | 16 | 64.41% | 2.38% |
| Retained E032 Oral, post | 3,294 | 219 | 75 | 2,182 | 818 | 1.28% | 0.00% |
| Retained native Oral MetaBAT2 | 217 | 106 | 29 | 48 | 34 | 97.86% | 0.00% |

SemiBin2 emits bins ≥200 kb. The Oral taxonomy median includes thousands of
small bins, giving a very different population. Restricted to ≥200 kb, its
post counts are HQ 218, MQ 78, LQ 191 and high impurity or unresolved 263.
Full populations and the restricted counts are in the paired review. The
per-bin table stores byte-identical arm and truth tables once, with a scope
column naming all the outcomes to which each row applies. All bins, all DNA,
and the complete length, marker, origin and assignment strata are retained.
[Per-bin results](bin-quality.tsv), [frozen diagnostics](comparison-review.json),
[older mode and per-bin context](retained-quality-context.json).

### Oral taxonomy transfer

Metabuli 1.1.1 reuses the identical GTDB 214.1 plus T2T index and E038 policy.
The full Oral raw classifier rows reparse exactly into the normalized arrays
and hierarchy. There are 1,155,622 classified parents, 130,727 ambiguous
partial calls, and 198 no-hits. The raw score is an evidence weight. The
20-epoch, seed-11 adapter keeps the E031 learner, original ten measured
depths and E032 constructor. It uses 508,763 original parent slots, 2,470,455
real available views, and byte-exact intrinsic fallback at zero confidence.
Reload, ordered input axes and unit geometry pass. GLM is absent in this Oral
mode. Benchmark truth stays outside classification, training and construction.

Against E032 on that same mode, post R95 rises from 34.3786% to 35.2877%,
a gain of **0.9091 percentage points and 18,936,355 reference bp**, with 95
target gains and 30 losses. Known-shared sensitivity shows the same gain.
Two fragmented targets reach T90 and three lose it. The largest T90 loss,
OTU_97.34522.0, falls from 98.69% to 79.88% completeness while remaining at
100% provided-origin purity. Post-construction gains another 7.33 Mb across
38 targets over its own pre with no T90 changes. The practical R95 gain and
positive sensitivity pass. The frozen no-existing-multi-T90-loss condition
fails. Keep the implementation and annotations as experimental components.
The reference-assisted result supports a recovery benefit on this Oral mode
with a real fragmented-genome trade-off. E038 and E039 keep their frozen
dispositions. [Target-level paired evidence](comparison-review.json).

### Native SemiBin2 references

The run used the pinned Linux CPU SemiBin2 2.6.1 self-supervised short-read
mode and its default 15 epochs. All ten exact BAM inputs per community passed
the whole-byte, ordered SQ, EOF and coordinate-decode gates. Oral's ten GCS
generations were sorted locally on the VM with exact streamed raw SHA256 and
no remapping. Both returned partitions were independently reread against the
FASTA, real native audit and ordered ten-column coverage metadata. The actual
2,500 bp cutoff admitted 9,812 E009 contigs (133.05 Mb) and 60,211 Oral contigs
(1,008.85 Mb). They contain 57.43% and 60.41% of the respective assembly bp.
Native T90 and R95 therefore reflect a different input policy and output size
floor than the project binner. [Frozen native mode](OPERATIONS.md).

**E009.** SemiBin2's 7.7087% R95 trails MetaBAT2's 8.5493%, original E023's
10.4163% and E031/E023's 10.5684% GLM-on and 10.6110% GLM-off. It gains
ASV150.14, ASV387.0 and ASV426.8 as T90 targets relative to the GLM-on anchor
and loses five. Its output covers 1.14 Mb outside that anchor's best bins.
The length/eligibility audit identifies much more long confirmed input than
either native reference recovers. [E009 practical and theoretical headroom](interpretation.md#measured-e009-headroom).

**Oral.** SemiBin2 final beats the retained MetaBAT2's 17.3260% R95 and
106 total T90. E032/E039 and the taxonomy treatment recover more full
reference bp, helped by a much larger number of intact single-contig T90
bins. SemiBin2 recovers **119 fragmented T90** compared with 57 for E032
and 56 for taxonomy. The native pre-to-final step alone gains 82 T90 targets,
of which 65 are fragmented. It gains R95 for 97 targets, loses none, and
raises weighted R95 by 11.0509 points. The 455 final bins are nested in
their pre-reclustering parents. Seventy-six parents yield multiple emitted
children, at the same 200 kb floor.

Compared with E032 post, SemiBin2 gains 78 and loses 16 fragmented T90
targets. Of the gains, 46 were already T90 as intact E032 bins. The other
**32 are newly recovered T90 targets**, and none has ≥90% of its reference
support in any single emitted E032 bin, even under a perfect within-bin
selection. Their DNA is spread across our bins and unassigned rows. This
identifies actual complementary headroom. Splitting our emitted bins alone
cannot recover those same 32 targets. The support audit uses admitted truth
after fitting and cannot select targets or candidates for the next binner.
[Native parent and matched target audit](comparison-review.json).

## Strongest next recovery step

Prepare one **marker-seeded, cross-bin candidate-generation** upgrade with
E031 learning fixed. Use reliable marker loci to seed local alternatives that
can recruit compatible neighbors from different bins or the unassigned pool.
Keep original and intact candidates available to the biological selector.
The pinned SemiBin2 source uses marker seed contigs and length-weighted
k-means within each native parent. In its ten-BAM combined mode, reclustering
uses the learned embedding directly. E013 already tried reliability-aware
marker splits within a parent. E040 shows both a substantial gain from the
native reconstruction step and why direct within-bin splitting cannot close
our particular gap. Bound the new candidate neighborhoods and use composition
and measured-depth compatibility to check marker-supported candidates.
Freeze the common rule before comparing new outputs.
[Native reclustering source](https://github.com/BigDataBiology/SemiBin/blob/bfce0e6000795bca61e442431e332928d6dae4df/SemiBin/cluster.py),
[E013 marker experiment](../E013-marker-quality/README.md).

This is a stronger immediate test than a larger encoder or another global
threshold search. The native pre/final gains use the same inputs, eligibility
and learner. A source-informed candidate generator can test the localized
failure while preserving the strong existing assembly-wide results as
comparators. The paired evidence does not identify the best eventual encoder
or prove that the native seed rule transfers. Keep measured small gains as
possible components, then test one coherent combination prospectively if
their failure mechanisms complement each other. A default change needs a
practical fragmented-recovery gain, preservation of intact recovery, and
consistency beyond the two development communities.

One additional read-derived human-associated benchmark remains the strongest
confirmation of whether the same failure holds beyond E009's low representation
and Oral's pooled GSA. Require source/replicon/overlap and truth admission and
separate cost review. The VAMB publisher's CC BY 4.0 archive lists contigs,
abundance and origin metadata in 2,975,727,572 compressed bytes. Its study
used sample-specific assemblies filtered above 2 kb. Use it as a candidate
long-contig control only after the exact member and truth checks. The COMEBin
MEGAHIT archive's bounded ZIP-directory read shows only Marine, Plant-associated
and Strain-madness assemblies at the f1k cutoff. Active CAMI III challenge
inputs have participation-specific terms. Keep the frozen skin confirmation
separate from development. No new DNA or BAM payload was acquired.
[VAMB data](https://api.figshare.com/v2/articles/13181270),
[VAMB methods](https://www.nature.com/articles/s41587-020-00777-4),
[COMEBin archive](https://zenodo.org/records/10437337),
[CAMI access terms](https://cami-challenge.org/faq/).

## Allocation, retention and reproducibility

| Native block | Allocated time | Sampled CPU time | Peak sampled RSS | Gross estimate including its earlier allocation reserve |
| --- | ---: | ---: | ---: | ---: |
| E009 SemiBin2, including shared setup | 1 h 31 min 38 s | 4.50 CPU h | 24.36 GB | $0.65 |
| Oral taxonomy | 5 h 49 min 36 s | 13.84 CPU h | 44.32 GB | $2.58 |
| Oral SemiBin2, including restore/sort | 3 h 3 min 58 s | 7.78 CPU h | 26.46 GB | $1.23 |

The last VM allocation was 10 h 27 min 51 s. The $4.45 estimate uses $3.93
of VM and IP charges including the two measured earlier starts, $0.484 for
4.03 GiB of verified return egress, and $0.030 forecast for new archive
storage through the tail. The conservative accounting is $6.22 including a
250.499-second interrupted-start allowance and the original GCS operation
allowances. The current billing display has DKK 410 gross, DKK 410 savings
and DKK 0 net, with costs able to arrive over 24 hours later. Welcome credit
is available through January 12, 2027. These are SKU-priced measured volumes
and planned storage, with an account-level billing readback. The display
does not itemize an E040 invoice. [Exact costs and sizes](completed-observed.json),
[Google Cloud Storage pricing](https://cloud.google.com/storage/pricing).

Peak task-disk growth was 56.65 GiB from the original baseline, including
the restored/sorted Oral BAMs. Minimum task free was 116.51 GiB and minimum
source free was 26.28 GiB. The stopped disks remain attached. They cost about
$2.75/day at list rates. At inspection, old protected disks and archives
forecast another $11.32 through the November 26 active storage and December 3
automatic tail boundaries. The 512 GiB disk includes accepted reused assets
and regenerable sorted copies. Releasing it requires a separate preservation
decision. No resource change or retention extension occurred.

The Mac staged 3.36 GiB of compact, deduplicated return members rather than
storing a second archive. Oral taxonomy and SemiBin2 review exited 0 in
402.39 and 328.88 seconds at peak RSS of 4.51 and 1.64 GB using four
numerical threads. The E009 reviewer wrote all outputs in 71.16 seconds
before the macOS timing wrapper was refused a clock sysctl. Peak RSS is
unavailable for that review. The separate reference-coordinate audit
reconciled every E009 target total. Earlier local supervisor, path-binding and
terminal schema refusals were repaired using the retained bytes. The original
logs and failures are preserved. No native stage was repeated during review.

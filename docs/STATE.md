# Current Research State

## Frozen: work moved to the binner repository — November 27

The owner and Claude decided on November 26–27 to continue in a fresh repository,
[`binner`](https://github.com/Rasmus-allesoee/binner) (locally `../binner`). It
inherits the lessons of E001–E043 (its `docs/lessons.md`), uses the standard
AMBER-style NC metric with a sealed test suite, and supersedes the E044 prompt
below. The new E044 first scores E032, E040 and native SemiBin2 Oral bins on
the standard metric. This repository is now read-only history.

**Cloud and storage, November 27.**
- **Data disks deleted.** The 300 GB `dl-binner-work` and 512 GB
  `e037-task-1794670128` disks were deleted after their contents were classified.
  They held public downloads (reads, reference genomes, GTDB proteins),
  alignments, indexes (the 170 GB Metabuli GTDB index, deleted with owner
  approval), software environments and run work directories. Every experiment's
  evidence was already archived.
- **Safety copies made first.** Small, slow-to-rebuild inputs were uploaded to
  `gs://dl-binner-archive-167650584170/keep-20261126/` with `SHA256SUMS` and
  `README.txt`:
  - the E009 MEGAHIT assembly and 10-sample depth;
  - the Oral 10-sample combined depth;
  - the Oral marker-gene calls;
  - the E009 and Oral marker evidence.
- **What remains.** The VM is stopped with only its 30 GB boot disk, plus the
  90 GB bucket; together about $3/month.
- **gcloud moved.** The SDK and private config moved to
  `~/.config/binner-gcp`. `artifacts/gcp-workspace` is now a symlink to it, and
  `~/.ssh/config` points there. [Cleanup record](evidence/2026-11-26-local-cleanup.md)

## E043 closed: MODIFY; next is truth-free selection — November 26

Claude became the lead research agent on November 26. `CLAUDE.md` imports `AGENTS.md`, so both agents read the same rules.

**Outcome.** The frozen E043 evaluator returns **MODIFY**, with every endpoint and the mechanism criterion failing. The primary learned-full arm recovers 1.745% / 1.766% R95 with 1 T90 on E009 (GLM off/on). Its gates are about 10.9% / 10. On Oral it recovers 23.41% R95 with 20 multi-required T90, against 35.19% / 73. The learned whole-bin pass score discriminates purity poorly on real community bins. The frozen failure cost then turns that into mass abstention: 88% of eligible E009 DNA and 51% of Oral DNA are left unassigned. Analytic selection on the same banks reaches 9.79% / 9.46% on E009 and 33.84% with 57 multi-required on Oral, which essentially reproduces E032. [E043 completed review](../experiments/E043-competitive-genome-assignment/completed-review.md)

**What it localizes.** On Oral the full candidate bank is good enough. Its truth-assisted contig-disjoint witness reaches 746.2 Mb (35.82%) with 73 multi-required T90, which would pass the gate. That is 30–41 Mb and 16 fragmented genomes beyond E032 or analytic selection. Six fragmented targets have an adequate candidate only in the new bank; learned-full realizes three of them. On E009 the new generator adds no ceiling. The bottleneck is therefore **truth-free scoring and selection**, not candidate supply. The learned scorer is dropped as frozen, and the analytic baseline is retained.

**Direction.** The [critical review of the November 22 audit](evidence/2026-11-26-audit-review.md) found three problems with its prioritization. It bet on untested calibration transfer. It hid that native SemiBin2 leads us on fragmented Oral genomes, 73 to 57. And it did not quantify E009's assembly-limited headroom. The next block, E044, is a local, no-cloud test using retained banks. It asks whether a standard single-copy-marker quality score, as in DAS Tool, Binette or SemiBin2, discriminates pure from impure candidates and can select from the E043 bank toward the witness. It also measures representation versus grouping by contig length, and where SemiBin2's extra genomes sit in our bins. [Exact following prompt](../experiments/E043-competitive-genome-assignment/OPERATIONS.md#exact-following-prompt)

**Cloud and storage.** Every E043 allocation is independently `TERMINATED`. The Oral recovery used 15,415 allocated seconds, and the whole recovery about $1.70 of VM and IP time at list price. The existing disks and archive remain under the December 3 00:00 Copenhagen storage review, with the automatic tail through December 10. E044 needs no VM. Retention after December 3 is an owner decision.

## Historical E043 native comparison launch — November 25

The single external pilot passed using the admitted 33-isolate panel. Learned test membership log loss was 1.4717 versus 1.5266 analytic, and purity-pass Brier was 0.1307 versus 0.2966. Affine scores were 1.4767 and 0.1299. The retained checkpoint reloaded and sealed all three arms on the local native-cache fixture. [Pilot report](../experiments/E043-competitive-genome-assignment/pilot/README.md)

Linux qualification, independent output readback and both target-shaped probes passed. The verified allocation started at 23:09:54 Copenhagen. At 23:21:19, E009 GLM off, E009 GLM on and Oral GLM off entered the frozen comparison. The live credit check, provider STOP and same-boot exit watcher passed. Active storage review is December 3 at 00:00 Copenhagen with a possible automatic tail through December 10. Output delivery, shutdown readback and truth evaluation are pending. [Native qualification receipt](../experiments/E043-competitive-genome-assignment/native-run.json) · [Active prompt](../experiments/E043-competitive-genome-assignment/OPERATIONS.md#exact-following-prompt)

## E043 competitive assignment implemented locally — November 23

The local prototype is frozen at `bd63d92` on `competitive-genome-assignment`, from audit commit `ce0c526`. It compares fragments against whole provisional genomes, offers independent basins and local splits, and can abandon a low-confidence whole bin. The two primary controls reuse the same full proposal bank or remove the independent generator with the scorer fixed. See the [engineering results](../experiments/E043-competitive-genome-assignment/README.md) and [prospective comparison](../experiments/E043-competitive-genome-assignment/protocol.md). E009 and Oral E043 recovery remain unmeasured.

The earlier source review ruled out the E003 panel because 15 of its 16 chromosomes exactly match Oral. The current checkpoint uses the separate screened panel and the original [training-source contract](../experiments/E043-competitive-genome-assignment/training-source.md).

## Historical recovery architecture audit — November 23

The audit recommended E043 and set out its [design and proposed success criteria](decisions/D016-competitive-genome-assignment.md). The [original preparation prompt](../experiments/E043-competitive-genome-assignment/OPERATIONS.md#historical-local-prototype-prompt) records the scope implemented above.

Two new [retrospective diagnostics](evidence/recovery-architecture-2026-11-22/README.md)
explain the choice. A truth-assisted, contig-disjoint selection can reach 68
fragment-required Oral T90 using archived project winners, or 90 when native
SemiBin2 winners are also available. Among 222 selected E042 expansions of
initially pure target anchors on Oral, 56 lost original-target purity eligibility.
The existing gain score per added bp ranked successes above failures only 51.9%
of the time. E009 has much less headroom from selecting between the two native
and project outputs studied, so a deployable improvement needs to generate
better memberships too. The [method-by-method research](evidence/recovery-architecture-2026-11-22/methods.md)
includes a pinned recent-code survey. E031/E023 remains the strong E009
reference. E040 and E042 expose distinct Oral quality/fragmentation trade-offs.

## E042 completed and reviewed, November 22

Whole-anchor completion with E031 fixed raises Oral fragment-required T90
from 57 to 65, with nine gains and one loss. All nine new targets are in
adequate candidates and selected. E009 T90 stays at seven / six. Matched
R95 falls in all modes to 10.2152% / 10.0629% / 32.7016%. The actual
whole parents stay together, while additions lower purity and lose old
recovery. Only the new fragmented-target criterion passes. Disposition
MODIFY. Keep this as experimental candidate-generation evidence.
GCP is independently `TERMINATED`, and all exits and return bytes verify.
[E042 completed review](../experiments/E042-whole-anchor-completion/completed-review.md).

The [November 22 audit entry](evidence/2026-11-22-recovery-architecture-audit-entry.md)
and [original prompt](../experiments/E042-whole-anchor-completion/OPERATIONS.md#exact-following-prompt)
record the pre-audit recommendation. The completed review above owns the current direction.

## E041 completed and reviewed, November 22

E041's fixed-E031 marker-seeded alternatives lower matched R95 in every
mode and add no net T90 targets. Disposition MODIFY, withhold default
promotion. GCP is verified `TERMINATED`; all ten exits and nine returned
objects verify. Oral has 25 of 32 focal genomes below 90% accessible
locus support once long singleton bins are locked out. The Oral native
SemiBin2 2,500 bp reference has 119 nominal multi-contig T90, of which 73
require multiple contigs. E032 and E041 each have 57 of the latter.
[Result and failure localization](../experiments/E041-marker-seeded-cross-bin/completed-review.md).

E042 subsequently tests whole-anchor completion with unchanged E031,
retaining whole parents and long singletons as anchors and alternatives.
[Historical preparation prompt](../experiments/E041-marker-seeded-cross-bin/OPERATIONS.md#exact-following-prompt).

## E040 completed and reviewed, November 22

All three native comparisons and their delivery passed. GCP confirms
`TERMINATED` November 21 at 23:22:11.928 Copenhagen. Oral taxonomy raises
matched full R95 34.3786% → 35.2877%, with fragmented T90 57 → 56 and three
existing fragmented targets lost. The frozen transfer condition fails.
Keep taxonomy as an experimental component. Native SemiBin2 reaches
7.7087% on E009 and 22.7470% on Oral. Oral reclustering adds 65 fragmented
T90 targets and yields 32 T90 targets absent from the E032 post result
that lack sufficient support in any one E032 emitted bin. E009 has 25.12 Mb
unrecovered on carriers ≥2,500 bp despite an 18.5321% full-reference ceiling.
[Verified results and per-bin quality](../experiments/E040-taxonomy-and-native-references/completed-review.md),
[length and eligibility](../experiments/E040-taxonomy-and-native-references/interpretation.md).

**Next is one marker-seeded cross-bin candidate generator with learning
fixed.** Preserve existing and intact candidates while testing bounded
alternatives that recruit compatible fragments across old bin boundaries.
E009 GLM-off/on and Oral measured-depth/no-GLM keep their separate input
contracts under one construction rule. No next native execution is admitted
yet. [Exact local preparation prompt](../experiments/E040-taxonomy-and-native-references/OPERATIONS.md#exact-following-prompt).

## E039 completed and reviewed, November 20

One common fixed-E031 reassignment policy slightly improves matched E032
R95 in all modes. E009 GLM off 10.2847% to 10.3170%, GLM on 10.1760% to
10.1887%, and Oral measured-depth/no-GLM 34.3786% to 34.4499%. Multi-contig
T90 remains 7, 6 and 57. The original practical-gain and stronger-GLM
anchor conditions fail. Disposition MODIFY, with the old constructor
retained for comparison. [Completed diagnostics](../experiments/E039-genome-core-reassignment/completed-review.md).

The original standalone launch refused an incorrect module origin before
assignment. Verified cache/runtime reuse and the corrected entry path complete
all stages under the original budget. GCP confirms `TERMINATED` at 21:46:38.849
Copenhagen. Both attempts and exact generations/members verify. New estimated
cost is $0.109 gross plus optional operations allowance. Existing storage is
separate. November 26 and December 3 remain. See [CLOUD](CLOUD.md).

E039 prioritized one source-bound Oral indexed-taxonomy transfer and a native
SemiBin2 reference before the 512 GiB retention decision. E040 has now completed
both scopes. E038's original E009 MODIFY stands independently.
[Historical execution prompt](../experiments/E039-genome-core-reassignment/OPERATIONS.md#exact-following-prompt),
[reference and transfer cases](../experiments/E039-genome-core-reassignment/separate-comparisons.md).

## E038 completed and reviewed

The [E038 full E009 GLM-on phase](../experiments/E038-indexed-taxonomy/completed-observed.json)
exited 0 and delivered all evidence. GCP confirms shutdown at 11:24:53
Copenhagen, November 20. All 13 private generations and every archive
member/alias verify. Metabuli classification took 9 min 46 s on the retained
index. Total resumed allocation was 59 min 51 s, about $0.37. Complete E038
estimated gross is $15.77 through the approved storage boundaries. The stopped
512 GiB disk costs about $1.68/day. November 26 at 00:00 Copenhagen and the
December 3 automatic tail remain. See [CLOUD](CLOUD.md).

**E038 post 10.3330% weighted R95 and seven multi-contig T90**, versus matched
E032 10.1760% and six. Stronger E031/E023 remains 10.5684% and nine. Original
E023 10.4163% and native MetaBAT2 8.5493% are retained. Frozen disposition is
**MODIFY, optional research**. The practical gain and stronger anchor gates
both fail. The indexed evidence was preserved for the later E040 Oral transfer.
Full 156 target
denominators, 3.3034% N-quarantine and all DNA remain. [Completed analysis](../experiments/E038-indexed-taxonomy/completed-review.md).

**Next block is common genome-core fragment reassignment with E031 learning
fixed.** Seven of ten unrecovered E038 targets with enough assembled sequence
for T90 first fall short at purity, two at assignment and one at bin size.
Trace retained candidate availability, then prepare a source-blind path to
reassign eligible fragments and handle mixed bins. Keep one shared constructor
across the three retained modes. Prepare a separately priced native short-read
SemiBin2 reference on E009 using the ten BAMs. Oral GLM and the unscored skin/
read-derived confirmation contracts remain separate. [Exact local preparation prompt](../experiments/E038-indexed-taxonomy/OPERATIONS.md#exact-following-prompt).

## Historical E038 full annotation handoff

Phase `indexed-20261120T092502Z-f2fd878` verified 568 native receipt members
and reuses the complete index and both matched passes. The repaired native
reader proved all eight omissions against the original MMseqs2 reducer.
The 113,326-node native shape and exact reload passed. The complete
remaining scheduling guard passed at 9.73 hours, with 23.96 hours available
at the gate. The full E009 annotation stage is rehashing the retained index
under the matched current-boot watchdog and November 21 10:40 Copenhagen provider
STOP. At 10:32 Copenhagen it had read 42.08 GB of the 48.33 GB `diffIdx`.
Full-assembly calls and MAG results are pending. The raw pilot rank output
compared inconsistent prefixes. A separate exact-byte diagnostic found 5,003 same names among
6,904 comparable calls after removing only matching rank prefixes.
[Historical live receipt](../experiments/E038-indexed-taxonomy/qualified-resume-observed.json),
[corrected pilot review](../experiments/E038-indexed-taxonomy/pilot-rank-review.json),
and [inspection scope](../experiments/E038-indexed-taxonomy/OPERATIONS.md#historical-completed-phase-inspection-prompt).

## Historical E038 full-index and paired-pilot closure

Phase `indexed-20261119T224034Z-8e20311` is independently confirmed stopped.
All nine publisher members and the native index passed. Two matched Metabuli
passes returned byte-identical calls for 16,384 E009 contigs in 295.5 and
285.2 seconds. The 4,004-second full-annotation scheduling guard passed.
The next reader incorrectly expected the archived MMseqs2 TSV to include every
query. It contains 16,376 rows. The repair requires the exact native reducer
complement before admitting the eight missing rows as no-retained-ORF.
No full annotation, fit, R95 or T90 occurred in this stopped phase.
[Verified inspection](../experiments/E038-indexed-taxonomy/qualified-observed.json)
and [continuation](../experiments/E038-indexed-taxonomy/OPERATIONS.md#exact-following-prompt).

## Historical E038 running with verified probe reuse

Phase `indexed-20261119T224034Z-8e20311` reverified and reused the
original prefix and all eight accepted ranges. The complete rate gate
passed on the existing VM and the remaining bounded download is active.
The current boot/process watchdog and independent provider STOP verify.
The complete estimated bound is $24.96 within the original $25
credit-only scope and the November 26 / December 3 boundaries. Next are
full publisher and native index validation, the unchanged cold/warm
E009 pilot and the conditional E009 GLM-on comparison. Oral stays separate.
[Current evidence](../experiments/E038-indexed-taxonomy/range-native-observed.json)
and [exact inspection prompt](../experiments/E038-indexed-taxonomy/OPERATIONS.md#exact-following-prompt).

## Historical E038 exact-range recovery and measured publisher rates

Phase `indexed-20261119T222313Z-aa439a3` ran on the existing VM.
The tested repair uses bounded publisher ranges and preserves the failed
prefix and every previous journal. Native runtime, loader, plan and original
input checks passed again, with the passed Linux tiny result verified for
reuse. The exact stopped publisher prefix and eight additional ranges
verified. The guarded rate exceeded the initial remaining window by
480.83 seconds. The verified-reuse continuation preserves both files and
the same science. November 26 and December 3 boundaries remain in effect.

The next native stages admit the reference and cold/warm matched pilot, then
conditionally run the unchanged E009 GLM-on fits. Oral remains separate.
See [operations and inspection procedure](../experiments/E038-indexed-taxonomy/OPERATIONS.md#exact-following-prompt).

## Historical E038 publisher index download failure

GCP confirms `TERMINATED` for phase `indexed-20261119T175240Z-5384b99`.
The Linux setup, native tiny, transport preflight, exact plan and input
checks passed. The first large publisher file, `diffIdx.gz`, failed the
size/checksum guard after 61.72 minutes. Parent exit 1, matching watchdog,
13 object generations and the complete returned archive verify.
The stopped task disk holds the unadmitted partial file. No full index,
matched pilot, E009 annotation, comparison or MAG score exists.
[Closed receipt](../experiments/E038-indexed-taxonomy/inspection-observed.json).

At 1.53 MiB/s across this attempt, the remaining wire transfer alone
projects to 11.8 hours if its prefix is reusable. The original clock
cannot support that rate with the existing downstream reserve. Prepare
and verify bounded resumable ranges and a complete measured schedule
before continuing. The preserved scientific plan remains E009 GLM-on
only, with Oral considered after an actual recovery result. Storage
review remains November 26 at 00:00 Copenhagen with the December 3 tail.
[Exact following prompt](../experiments/E038-indexed-taxonomy/OPERATIONS.md#exact-following-prompt).

## Historical E038 supervised native handoff

Phase `indexed-20261119T175240Z-5384b99` uses the existing high-memory CPU
VM, the same three disks and the original $25 credit-covered envelope.
Preparation preserved the E038 scientific source at `ab0ada4`. The
operational continuation `5384b99` uses the retained native wheel and
executable with the verified loader repair. The first three setup attempts
are closed and add about $0.088 in allocated CPU, RAM and IP. None acquired
the index or ran an E009 fit.

The current-boot process watchdog and provider STOP verify. The science
deadline is November 21 at 00:27:58 Copenhagen and the provider STOP is
00:42:58. The November 26 storage review and December 3 automatic tail
remain. Native loader, tiny end-to-end, publisher transport and exact retained
input gates passed. The pinned index transfer is progressing.
See the [live handoff](../experiments/E038-indexed-taxonomy/native-observed.json)
and [authorized inspection prompt](../experiments/E038-indexed-taxonomy/OPERATIONS.md#historical-authorized-inspection-prompt).
E009 MAG recovery is pending and Oral remains a separate transfer decision.

## E038 local preparation

The pinned Metabuli 1.1.1 provider decoded the publisher's actual GTDB 214.1
+ human hierarchy and passed native Mac tests against an indexed synthetic
reference. The installed package passed the single-mode E031/E035/E032
engineering DAG, including exact reload, bin export, archive verification
and a no-op resume. The full indexed search and recovery hypothesis remain
unassessed. See [E038 evidence](../experiments/E038-indexed-taxonomy/local-observed.json)
and [decision criteria](../experiments/E038-indexed-taxonomy/design.md).

The [authorized E038 plan](../experiments/E038-indexed-taxonomy/OPERATIONS.md#authorized-launch-prompt)
qualifies the full index on the existing 8 vCPU / 64 GiB VM. If the full
remaining schedule passes, it fits one E009 GLM-on arm for comparison with
retained E032, E031/E023 and E023.

## E037 pilot closure and reason for replacing the classifier

The E009 native pilot completed in **14.52 hours**, including **11.91 hours**
building target indexes. The first Oral pass had scored 30 of 200 target
splits when it was stopped through the verified parent and watchdog. Full
E009 classification alone fails the remaining-clock forecast. Independent
GCP shutdown and complete delivery verify. Community annotation, fits and
MAG recovery remain unassessed. See the [efficiency review](../experiments/E037-native-taxonomy/efficiency-review.md)
and [closed receipt](../experiments/E037-native-taxonomy/efficiency-observed.json).

The original [E037 handoff](../experiments/E037-native-taxonomy/OPERATIONS.md#exact-following-prompt)
defined the now implemented E038 provider. E037's executed source, failure and
timing records are preserved.

## Historical E037 repaired native classifier handoff, November 18

[Verified live handoff](../experiments/E037-native-taxonomy/pilot-observed.json):
`pilot-20261118T170206Z-8f05d0f`, exact source `8f05d0f`, nine fresh zero exits,
unchanged passed setup/reference/probe/query reuse. Complete E009 queryDB native
readback verifies 16,384 parents/eight members. Full-reference MMseqs2 now accepts
the 40 GiB planner allowance within unchanged 52 GB cap and progresses through
index/scoring split 1 into split 5 of 200, with no OOM event. Old 16G failure,
all earlier journals, immutable learners/truth and E035/E031/E032 science remain.

Fresh boot/process watcher and provider STOP pass: science deadline November 21
at 15:38:23.720 Copenhagen, actual STOP 15:51:52.030. The common clock is unchanged.
No full pilot exit, full annotations, crop admission, community fit or quality
result is claimed. The large split count means hours of native qualification;
both pilots and the complete remaining-schedule gate still precede science.

[Allocation/storage](../experiments/E037-native-taxonomy/pilot-running-cost.json)
remains under the same credit-covered $60, approximately $53.45 complete upper,
with $35 delayed and $10 original-preservation reserves. Same existing highmem VM
and original disks/512 GiB cache only. November 26 active review / December 3 tail
remain; preserve required cache. **Next:** [inspect actual completion and apply
frozen diagnostics](../experiments/E037-native-taxonomy/OPERATIONS.md#exact-following-prompt)
after shutdown. Finish the unchanged conditional taxonomy test before inferring
another architecture from operational failures; Q006, Oral GLM and unscored
skin/real-assembly admission remain separate.

## E037 inspected compiler: memory-planner failure, no MAG result

[Verified closed inspection](../experiments/E037-native-taxonomy/pilot-failed-observed.json)
establishes TERMINATED, actual parent exit 1 and matching watchdog; complete
692-member return/delivery and 590 executed source members verify. Full
333,384,550-row ordered join, native database/member closure and full hierarchy
probe passed. The first E009 pilot refused its memory plan; no Oral pilot, full
annotations, community fit or MAG score exists. Inputs/restores after-checks pass.

[Pinned root cause and prospective continuation](../experiments/E037-native-taxonomy/pilot-repair.md)
corrects the native planner allowance from 16G to 40G inside unchanged 52 GB cap,
rehashes/reuses passed database/probe/queries, and isolates proven target-only
index time in the schedule forecast. All E035/E031/E032 science and biological
criteria stay fixed. Real local tiny equality/readback and refusal contracts pass;
actual full Linux memory/throughput and remaining schedule still gate science.

[Current cost](../experiments/E037-native-taxonomy/pilot-cost.json): failed phase
49.54 allocation minutes / $0.303 CPU/RAM/IP, about $53.45 complete upper under
same $60, eligible Welcome DKK 1,456.54 / January 12, $35 pending and $10 original
preservation reserved. Same existing VM and 512 GiB cache only. November 18 clock,
November 21 shutdown, November 26 active review / December 3 tail remain. Preserve
required cache and all evidence. Next: verified-reuse conditional continuation;
no architectural inference follows from this operational refusal.

## Historical E037 compiler handoff, November 18 — superseded by inspection

[Live evidence](../experiments/E037-native-taxonomy/compiler-observed.json):
`compiler-20261118T145929Z-35439f0`, exact native source `35439f0`, eight fresh zero exits plus verified
installation/three-tiny-fit reuse. Actual Linux canonical-link, sparse null/export,
native tiny mapping/tree equivalence and OOM/live/normal/crash gates pass. Full
retained source/native-member hashes verify. The full 333,384,550-row join and
both input hashes **PASS**, and native createtaxdb exits zero (0.396 seconds).
Process memory remains low with zero kernel OOM; final post-native byte/manifest
closure, pilots/schedule/classification/actual crops and three-mode fits remain
pending; no new quality result is claimed. Frozen E035/E031/E032 and old anchors
are unchanged. Probe and mount-layout failures are preserved and their causes fixed.

New common clock still begins November 18 at 15:38:23.720 Copenhagen, deadline
November 21 at 15:38:23.720; actual independent STOP 15:51:48.455. Existing VM and
same 512 GiB cache only. Owner-renewed active storage review November 26 at 00:00
Copenhagen, automatic seven-day tail through December 3 if deleted then. The
[complete cost case](../experiments/E037-native-taxonomy/compiler-financial.json)
is ~$53.44 under revised $60, plus $10 original preservation / $35 pending reserves.
[Allocation/storage snapshot](../experiments/E037-native-taxonomy/compiler-resources-observed.json)
is not an invoice; CPU usage and file cache are not billed allocation. Original
30/300 GiB disks, old evidence and private exact-source transport remain protected.

Next: [completion inspection and frozen diagnostics](../experiments/E037-native-taxonomy/OPERATIONS.md#exact-following-prompt).
If still healthy, report progress and leave supervision. After actual delivery,
review cache reuse before restoring standard-8 and releasing disposable task disk.
Oral GLM, Q006 and unscored skin/real-assembly confirmation remain separate.



## Historical November 18 preparation, before native release

The owner renews E037 after chat-usage delay. [Compiler recovery](../experiments/E037-native-taxonomy/compiler-recovery.md)
keeps all scientific bytes/defaults fixed and prepares exact retained-cache reuse.
The new clock is 72 hours from actual restart, STOP 72.25 hours; active review
November 26 at 00:00 Copenhagen, automatic tail December 3. Revised all-attempt
$60 credit-only ceiling has a fresh ~$53.44 complete E037 upper, $10 original
preservation reserve and $35 delayed-usage reserve. No new resource or real money.
Local native recovery/byte/refusal and producer contracts pass; actual Linux OOM,
full input join, classifier and schedule gates remain required. Prior OOM remains
FAILED, with no community result. Current execution status is recorded in E037
operations/native receipts; all older deadlines below are historical.


## E037 inspected: taxonomy join OOM; exact repair prepared, no new MAG score

[Verified review](../experiments/E037-native-taxonomy/completed-review.md) establishes
that `recover-20261114T162148Z-08e7305` failed during MMseqs2 taxonomy mapping.
Nine setup/acquisition exits and native protein `createdb` passed: all 113,104
reference genomes / 333,384,550 proteins are accounted for. Kernel logs identify
the default mode-0 `awk` hash table as the OOM victim under the 52 GB cgroup.
Its zero-byte `target_mapping` must never be trusted by an existence-only resume.
The matching watcher stopped the VM. No community classifier, adapter, geometry,
partition, score or biological KEEP/MODIFY/ABANDON outcome is available.

A bounded collection-only wake delivered all closed evidence, then stopped after
264.446 allocation seconds. Exact generation/SHA/MD5/CRC and all 1,485 physical
archive members verify. [Independent receipt](../experiments/E037-native-taxonomy/completed-observed.json)
checks 571 historical source members, complete runtime, source population and
reference/taxonomy joins. Original after-checks and downstream contracts remain
unavailable; no old science or metric was replayed. Frozen E023 10.4163%, stronger
E031/E023 10.6110% / 10.5684%, E032/E036/MetaBAT and truth remain unchanged.

**Next:** [exact bounded-memory compiler recovery](../experiments/E037-native-taxonomy/next-block.md),
then the unchanged conditional three-mode taxonomy test under remaining original
$50/clock. The local helper reproduces the real tiny native mapping/database bytes,
refuses malformed/partial inputs and has a 1,000,000-row / 22.94 MB process-RSS
engineering proof. Linux/full-reference order, hashes, count, native compiler,
child-OOM-surviving collection and complete schedule are still required. Do not
replace the architecture or lower a biological gate in response to this crash.

GCP is independently TERMINATED, restored **e2-standard-8**, original scheduling
and original attached 30/300 GiB IDs. Same 512 GiB cache disk is **detached and
preserved**, not deleted: it contains the only passed protein database/source maps
needed to avoid roughly 14 hours of repeated setup. It costs about $1.70/day;
[the explicit decision](../experiments/E037-native-taxonomy/completed-observed.json)
renews no retention. Sampled earlier peak was 236.61 GiB, so no 750 GiB is justified.

[All-attempt cost](../experiments/E037-native-taxonomy/completed-cost.json): 15.0509
allocation hours / $5.5177 CPU/RAM/IP upper; about $7.71 current incremental upper,
$16.40 if only cache/returns are held to the existing deadline, not an invoice or
credit delta. Originals/older archives are separately about $1.09/day. Fresh
Welcome DKK 1,509.01 Available / 76%, expiry January 12; delayed displayed November
205/205/0 gross/savings/net, with $35 reserve. Free Billing API now uses own-project
quota; no paid API was enabled.

Original scientific deadline **November 17, 16:28:48.532 Copenhagen**, provider
upper **16:43:48.532**, active storage **November 21 at 00:00 Copenhagen** and
new-return automatic tail November 28 remain. [Exact next prompt](../experiments/E037-native-taxonomy/OPERATIONS.md#exact-following-prompt)
is a verified-reuse continuation, not a new clock/budget or treatment. Full Oral
GLM ancestry/throughput, Q006 and unscored skin/real-assembly confirmation retain
their separate source/truth/overlap/protocol/cost/retention dependencies.

## Historical E037 supervised handoff, before failure


[Native handoff](../experiments/E037-native-taxonomy/native-observed.json) records
phase `recover-20261114T162148Z-08e7305`, exact clean native source `08e7305` / separate
[operational repair lock](../experiments/E037-native-taxonomy/repair-lock.json),
with unchanged E035 taxonomy, strong E031 learning and fixed E032 construction.
E036 is not stacked. The accepted first Linux runtime/tiny/restore contracts are
verified and reused without reinstalling, recopying or repeating the three fits.
Eight fresh native gate exits pass, including runtime/libraries, loss tests,
production-shaped null, original input hashes and strict restore verification.

The first controlled pre-science attempt remains FAILED with complete verified
return/member/alias/exit/watchdog evidence. [Root cause and repair](../experiments/E037-native-taxonomy/repair.md)
records the real E032 selection/audit-only cache and E031 graph ownership mismatch;
the richer original engineering fixture had hidden it. All 542 scientific source
members, wheel/defaults and failed journals remain unchanged.

At 17:28 Copenhagen, GCP and guest independently agree RUNNING in
`full-publisher-acquisition`: the preserved 5,127,536,640-byte source prefix is
bound, the new file has passed that prefix and is receiving additional HTTP range
bytes. The fresh current-boot/process watcher/timer, normal/crash and actual
systemd exit-hook tests, restart refusal and independent provider STOP verify.
No full reference, classification, community fit or quality result is yet admitted.
Native full-reference/member/reference joins, RAM/coexistence, throughput and
complete remaining schedules still precede conditional science release.

Existing temporary e2-highmem-8 / 64 GiB and the same 512 GiB task disk
`e037-task-1794670128` are used; no recovery resource/quota increase or formatting.
Original 30/300 GiB disks remain intact. Four numerical threads, 52 GB sampled
RSS and two 25 GiB reserves remain. The original common clock ends **November 17,
16:28:48.532 Copenhagen**; current provider STOP **16:42:13.992**, with the exit
watcher earlier. Recovery did not reset the clock.

Fresh Welcome DKK 1,564.95 Available / 79%, January 12 expiry, delayed November
150/150/0 gross/savings/net, $35 pending reserve; approximately $41 complete upper
remains within the new original $50 credit-only scope. [Measured open allocation](../experiments/E037-native-taxonomy/running-cost-observed.json)
is separate from sampled CPU and disk duration; no invoice/credit-delta claim.
Scratch adds about $1.70/day until verified release, originals about $1.09/day.
**November 21 at 00:00 Copenhagen active / November 28 automatic new-return tail
remain.** After complete preservation, restore original stopped e2-standard-8/
scheduling and release only the identified scratch. Full Oral GLM qualification,
Q006 selection optimality and untouched skin/fragmented real-assembly confirmation
remain open; follow [inspection operations](../experiments/E037-native-taxonomy/OPERATIONS.md#exact-following-prompt)
without another science start or assumed success.

## E036 completed: small optional-link gains, no promotion; scratch released

[Independent review](../experiments/E036-optional-pooled-links/completed-review.md)
accepts phase `recover-20261114T010841Z-2c81c80`: all 15 outer / 31 serial
zero-exit closures, source/runtime/full axes, input/reuse-after, native reload/
geometry, complete archive/member/alias union and later delivery/watchdog pass.
VM is TERMINATED; no inspection wake or old science replay. Both operational
failures remain preserved and failed. The original Mac tolerance remains unchanged.

Post E009 R95 **10.2895% no GLM / 10.3378% GLM**, T90 **7 / 6**, versus retained
E032 10.2847% / 10.1760% and stronger E031/E023 10.6110% / 10.5684%, T90 10 / 9.
[Full diagnostics](../experiments/E036-optional-pooled-links/comparison-review.json)
apply frozen **MODIFY, not promoted**: small R95 gains/target trade-offs, no new
T90, stronger anchors and joint KEEP unmet. Original E023 10.4163% and native
MetaBAT2 remain references. Exact Oral E032 fallback reuses 34.3786% / 219 T90,
without a fit/rescore. Keep full 156/799 denominators, N quarantine, separate
origin/sequence truth, all DNA and single/multi-contig limits.

Only 3,074 E009 vectors change. The objective pulls discordant-origin endpoints
almost as close as concordant ones; that is a design risk, not a demonstrated
implementation error or truth-based edge veto. Oral GSA sparsity and exact fallback
do not reject physical links for real assemblies. Preserve the optional path,
without another grid on these development communities.

**Next:** [native admission and conditional common taxonomy comparison](../experiments/E036-optional-pooled-links/next-block.md)
using implemented E035 / strong E031 / fixed E032, before another loss/backbone/
selector campaign. This adds independent biological context; gain is unproven.
The [exact prompt](../experiments/E036-optional-pooled-links/OPERATIONS.md#exact-following-prompt)
proposes a **new $50 credit-only scope** with actual Linux database/classifier/
full-schedule admission and conditional temporary highmem/scratch. 750 GiB is not
measured necessity; tested serial coexistence could support 512 GiB, subject to
actual bounds/quota. No taxonomy/database/GPU/confirmation run began in inspection.
Full Oral GLM qualification/ancestry, Q006 selection optimality and skin/real-
assembly confirmation contracts remain open, explicitly in that next-block record.

Exact 64 GiB task disk is [deleted/independently absent](../experiments/E036-optional-pooled-links/task-disk-release.json),
original 30/300 GiB IDs intact. [Costs](../experiments/E036-optional-pooled-links/completed-cost.json):
45.74 allocation minutes across all three attempts, ~$0.85 incremental upper /
$11.74 complete scoped upper of $20 including original storage November 11–21;
not invoice or credit delta. Fresh Welcome DKK 1,567.36 Available / 79%, January
12 expiry, delayed net zero; keep $35 reserve. Remaining original resources cost
about $1.09/day. **Preservation/release review before November 21 at 00:00
Copenhagen**; automatic new-return tail November 28. No retention extension.

## Historical E036 supervised handoff, before completion

[Native handoff](../experiments/E036-optional-pooled-links/native-observed.json)
records active phase `recover-20261114T010841Z-2c81c80`, exact operational source
`2c81c80` around unchanged prospective `7aa7bf7` science / old E035 wheel. Both
operational failures are preserved; no E009 community fit was repeated. Passed
runtime/caches/full-shape probes are reused. The repaired production-layout tiny,
current-boot/process watcher, normal/crash tests, restart refusal, independent
remaining-duration STOP and real native progress pass.

At **02:29 Copenhagen**, both E009 graph fits complete 20 epochs with exact
reload and no collapse; eighteen of 31 serial closures pass through GLM construction.
E023 candidate generation is advancing on all 89,041 eligible parents.
Oral fallback/final audits/delivery are still pending; **no new R95 or MAG result
is claimed**. GCP and guest status independently agree RUNNING. Follow the
[inspection prompt](../experiments/E036-optional-pooled-links/OPERATIONS.md#exact-following-prompt)
after automatic shutdown; do not start another science job or replay accepted work.

Original 30/300 GiB disks remain. Only new **64 GiB `e036-task-1794616469`**, ID
`8911282381665211241`, is attached after measured 26.77 GiB source-free / safe-
cleanup review; no resize, quota increase, 750 GiB, taxonomy or new bulk input.
Current original clock ends **November 14 at 13:34:29 Copenhagen**, provider STOP
**13:48:03 Copenhagen**; the verified exit watcher stops earlier after collection
or failure. The workflow is independent of this chat/SSH connection. Logs:
`/srv/dl_binner/experiments/e036/recover-20261114T010841Z-2c81c80/logs/`.
Actual science remains under the original first-phase task mount, as the receipt
explicitly records; do not infer a new cache path from the recovery root.

The new $20 complete credit-only scope / $16.60 conservative forecast includes
required original resources through **November 21 at 00:00 Copenhagen**, with
new-return automatic tail through November 28. No real-money spending. At the
snapshot, measured VM allocation across all attempts plus task-disk lifetime and
first-return export is about $0.212 upper, separately from original preservation,
future work and operations; it is not an invoice. Existing resources cost about
$1.089/day and extra scratch about $0.213/day. Delete only scratch after complete
verified source/output/terminal delivery. Current storage is authorized for this
task; the old inspection-only usage restriction and November 11 plan below are
historical. Taxonomy remains complementary, pending this direct result and its
own reference/native resource admission. Skin/Oral GLM/Q006 remain open.

## Historical admission earlier November 14

The owner resets the previous inspection-only chat-usage restriction and
authorizes the justified selected credit-only run and task storage. Choose
[E036's common optional physical-link test](../experiments/E036-optional-pooled-links/design.md)
**before** the implemented taxonomy comparison. E009's passed pooled information
can now receive a direct recovery test; Oral's absent useful graph receives exact
accepted fallback under the same source/default rule. [The GSA audit](evidence/2026-11-14-oral-gsa-and-optional-links.md)
explains why its sparse links do not reject physical evidence in real assemblies.
No old biological gate is lowered and no MAG gain is assumed.

Local real 31-stage/four-thread tiny fit/reload/graph/selection/export/fallback,
no-op and complete archive-reader contracts pass. Linux/native full-shape and
financial/source/supervision admission still precede release; [operations](../experiments/E036-optional-pooled-links/OPERATIONS.md)
owns the current execution prompt and exact boundary. All accepted E009–E035
science, old source freezes, failed journals and Mac tolerance remain unchanged.

Fresh GCP: original e2-standard-8 is TERMINATED with only original 30/300 GiB
disks; E035 scratch remains absent. Welcome credit DKK 1,571.83 Available / 80%,
expiry January 12, 2027, Paid account; displayed November net zero, delay may exceed
24 hours; keep $35 reserve. [Complete cost model](../experiments/E036-optional-pooled-links/cost-plan.json)
is $16.60 upper under a new $20 envelope including historical continued storage,
12.25-hour allocation cap, conditional 64 GiB task scratch, export/operations,
and required original resources through **November 21 at 00:00 Copenhagen**.
New-return automatic tail ends November 28. Existing storage did not self-delete
on November 11; record the gap without rewriting its expired approval. This
owner-authorized task-specific scope supersedes the old deadline prospectively.
No 750 GiB disk, database acquisition, GPU or confirmation is planned. Scratch
must be released after complete verified delivery; original preservation review
is November 21. Skin, Oral GLM admission and Q006 remain open.

E036 native attempt `optional-20261114T003409Z-7aa7bf7` passes all nine setup /
cache/full-shape gates but stops before E009 fits on two orchestration defects.
[Complete failed delivery and locally qualified repair](../experiments/E036-optional-pooled-links/repair-observed.json)
are preserved. Independent dispatch milestones prevent probe caches bypassing the
serial chain; fallback copies scientific companions, retaining both old/new stage
journals. Repair is continued in this task using passed artifacts and the original
clock/credit envelope, with fresh native supervision; no new approval loop.

## Historical November 8 E035 audit and then-current preservation boundary

[Completed review](../experiments/E035-confidence-taxonomy/pooled-completed-review.md)
accepts `pooled-20261107T005703Z-4d332d7`: all 27 actual stage exits zero, all-ten
axes/input/source/runtime and complete archive/member/alias/terminal checks pass.
VM is independently TERMINATED; no inspection wake or new science. E009 pooled
utility passes (1,671 eligible edges / 9.1108% eligible bp); Oral still fails
(5 / 0.000966%) after all ten. Locus/source discordance cautions against automatic
same-genome propagation. This completes an information audit, **not a MAG result**;
no new fit, partition, R95 or taxonomy acquisition exists. Original failed journals,
Mac portability contract and all strong comparators remain unchanged.

After verified preservation, exact 100 GiB `e035-task-1794013046` is
[detached/deleted and independently absent](../experiments/E035-confidence-taxonomy/pooled-task-disk-release.json).
Only original 30/300 GiB disks and stopped original VM remain; no reserved address,
snapshot or extra VM. [Closed costs](../experiments/E035-confidence-taxonomy/pooled-completed-cost.json)
are at most $1.761 under original $4, separately from original preservation.
Current original disks/archives are about **$1.089/day**, with roughly $2.50 to
**November 11 at 00:00 Copenhagen**. Storage does not stop billing automatically.
No retention extension is authorized; November 18 automatic tail remains.

**Immediate next action: preservation/release decision before November 11.** The
owner has limited Codex usage until November 12 and excludes taxonomy runs, long
science and new task disks now. No further execution is started. The already
implemented confidence-aware taxonomy candidate remains the next recovery
hypothesis after independent reference/native/credit and a separately authorized
calendar/storage scope; its old 72-hour proposal no longer fits before November 11.
Use the [new exact following prompt](../experiments/E035-confidence-taxonomy/OPERATIONS.md#exact-following-prompt)
for bounded preservation planning. Skin stays unscored; full Oral GLM and Q006
remain open. Earlier preparation/running records are dated history.

## Historical November 6 E035 preparation and audit recommendation

[E035](../experiments/E035-confidence-taxonomy/README.md) implements an optional
confidence-aware hierarchical-taxonomy residual around immutable strong E031
actual parent/crop learning, complete GLM ancestry and fixed provisional E032
construction. Independent MMseqs2/GTDB annotations, partial/no-hit/conflict states,
intrinsic strain distinctions and exact no-annotation/disabled fallback are explicit.
Local native synthetic-reference, training/reload/geometry/refinement/export and
complete return-reader contracts are recorded in [local evidence](../experiments/E035-confidence-taxonomy/local-observed.json).
No community annotation/fit/score, bulk protein reference or paid action occurred;
biological recovery remains NOT_ASSESSED. Old baselines and failures are unchanged.

The owner's E034 concern is consequential: [reassessment](../experiments/E035-confidence-taxonomy/reassessment.md)
confirms support was filtered **per sample before pooling**. Two-plus-two real
tiny BAM templates demonstrate the lost-information case. E034 cannot answer it
from retained post-filter graphs. **Next: the separately priced all-ten pooled-
before-support information audit**, preserving original MAPQ/identity/mate/insert
rules and applying utility only after all ten close. This is not permission to
lower E034's old gate, promise a useful graph or skip its specificity audit.
The [exact next prompt](../experiments/E035-confidence-taxonomy/OPERATIONS.md#exact-following-prompt)
proposes new $4 / 8 hours on existing 32 GiB E2, conditional new 100 GiB scratch.
Native controller/watchdog admission and fresh live financial gates remain required.

Taxonomy is already implemented in parallel. Its **separate, unapproved** full
reference/admission/three-mode proposal is $50 / 72 hours, temporarily existing
E2 highmem 64 GiB plus conditional new 750 GiB disk, with complete measured
schedule/space/credit gates; [resource model](../experiments/E035-confidence-taxonomy/resource-plan.json)
estimates $39.19 but does not admit full-GTDB RSS/throughput. No GPU is proposed.
Only small metadata and a 4,096-byte protein-archive range were read, not its
66.81 GiB payload. A useful pooled result can instead justify the graph comparison.

The [evaluation audit](../experiments/E035-confidence-taxonomy/evaluation-foundation.json)
finds confirmed represented fractions of 18.5321% E009 / 80.1691% Oral, keeping
all 156/799 provided-reference denominators. These upper representation bounds
are not achievable R95. Report assembly-conditional and singleton/fragmented
recovery beside primary recovery. Keep E023 10.4163%, stronger E031 contexts,
E032 and native MetaBAT2 unchanged; no new gain or general SOTA claim exists.
E031's depth gate means positive profile, not measurement presence; this candidate
inherits it explicitly, retaining measured all-zero versus missing-depth accounting.

Read-only control-plane inspection again found **TERMINATED**, original 30/300 GiB
disks only, no mutation. No new Billing balance is claimed by preparation. Original
storage approval still ends **November 11 at 00:00 Copenhagen / November 18 automatic
tail**. Neither proposed budget renews storage. Skin stays unscored with full
source/overlap/unique-truth/depth admission outstanding; Oral GLM still needs native
128-view qualification/full bank/teacher/proposal admission. Q006 selection
optimality stays open. Earlier status below remains dated history.

## E034 pilots complete; comparison NOT_ASSESSED; task disk released

[Verified final E034 review](../experiments/E034-genome-graph/completed-review.md)
accepts phase `graph-20261105T231027Z-b0d741c`: VM independently TERMINATED at
November 5, **23:37:51.663 UTC / November 6, 00:37:51.663 Copenhagen**. All eight
actual gate/pilot/source-after exits pass, with 31 native tiny seals/no-op, exact
source/runtime, complete archive/member/alias, closed completion/tail and matching
watchdog exit. No VM wake or old science replay occurred. The earlier running
snapshot remains historical; [completed-observed.json](../experiments/E034-genome-graph/completed-observed.json)
is the current receipt. Numeric final systemd parent exit was not returned; no
number is inferred from shutdown.

E009 sample 0 passes with **138 eligible edges / 0.9417% eligible bp linked**.
Oral sample 18 has a valid 16.67-million-pair join and abundant insert calibration,
but zero pairs meeting the frozen three-template support floor. Both pilots close;
the remaining eighteen readers and conditional graph comparison correctly do not
run. **No new community model, partition, R95/T90 or measured recovery gain exists**;
NOT_ASSESSED is not ABANDON for paired reads or graph learning. The result covers
these two pilot samples and this policy, not untested all-ten pooling or user
assemblies. E009's resolved dominant-label edge discordance also warns against
hard same-genome propagation; per-template locus truth is unavailable.

**Next block:** [optional confidence-aware hierarchical-taxonomy information and
representation](../experiments/E034-genome-graph/next-block.md), with local implementation
and a separately priced independent classifier/database admission/comparison.
[Targeted source and alternatives assessment](evidence/2026-11-06-e034-pilot-and-information-priority.md)
weighs TaxVAMB against another intrinsic loss, larger models, Oral GLM, revised
physical pooling and an external reference. Add independently classified biological
context, not simulator/source/evaluator labels; retain partial/unknown taxa,
intrinsic strain distinctions and a reference-free mode. No guaranteed MAG gain,
new taxonomy/database/native classifier or community fit is claimed by inspection.
The [exact following prompt](../experiments/E034-genome-graph/OPERATIONS.md#exact-following-prompt)
is preparation only, with no paid start or bulk database acquisition.

Keep **strong frozen E031 learning / provisional E032 construction**, E023's original
10.4163% E009 GLM reference, stronger E031 E023-context 10.6110% / 10.5684%, E032
10.2847% / 10.1760% / 34.3786% and retained MetaBAT2 8.5493% / 17.3260% unchanged.
There is no new winner or per-dataset router. Existing results already exceed this
MetaBAT2 reference under different native eligibility; no ranking against every
stronger SOTA tool follows. Fragmented-genome recovery and independent confirmation
remain unresolved. Both communities remain development data.

[Exact 100 GiB scratch disk](../experiments/E034-genome-graph/task-disk-release.json)
is detached/deleted, independently absent after preservation; only original
**30/300 GiB** disks remain. Native original inputs/BAMs/GLM bank, journals and
complete private returns are protected. [Final cost model](../experiments/E034-genome-graph/completed-cost.json)
prices **1,624.975 seconds / $0.12325 CPU/RAM/IP**, task lifetime at most $0.19817,
and total new E034 attribution at most **$0.3441 under original $15**, including
export/archive/tail/operations allowances. Sampled CPU is not the allocation price;
credit delta is not an invoice. Fresh credit DKK 1,634.85 Available / 83%, January
12 expiry, displayed November gross/savings/net DKK 78.44 / 78.44 / 0.00 and
>24-hour possible delay; $35 reserve remains. Original disks/all 337 archive
versions cost about $7.62 per seven days under the separate $9 approval.
The [compact private inspection/source backup](../experiments/E034-genome-graph/inspection-backup.json)
also passes complete byte/member/alias readback; its scoped Git prerequisite and
cost/retention limits are explicit. Public push remains excluded for the private
financial/account history; the structured research commit is locally preserved.

**November 11 at 00:00 Copenhagen active storage / November 18 automatic tail**
remain hard review boundaries. Stopped original disks still cost money; no unused
run budget renews storage. Q006 selection optimality remains open. Oral GLM has a
tested local state extension but still needs unchanged native 128-view throughput,
full bank and complete teacher/proposal/student/cost admission. Skin is acquired
and unscored, pending source/genome/replicon/molecule/taxonomy/reference overlap,
ambiguity/unique-origin truth, features/depth, frozen protocol and separate cost/
retention admission. The earlier accepted context below is dated history.

## E033 completed and reviewed; frozen bundle ABANDON

[Independent completion](../experiments/E033-multiscale-bam/completed-review.md)
accepts `resume-20261105T023814Z-941ede3`: **TERMINATED**, November 5 at
12:07:43.280 UTC / 13:07 Copenhagen. All 11 phase exits, six full teacher/student
fits, 39 scientific seals, before/after inputs, four complete archive/member/alias
streams, closed delivery and matching watcher exit pass. Measurements/barrier/
probes are reused; no VM wake or accepted science replay occurred in inspection.
The original logging/completion failures and both local staging refusals remain.

Frozen post R95 is **10.1517% / 9.9201% / 33.0110%** for E009 no-GLM / E009 GLM /
Oral ten-depth no-GLM, versus E032 10.2847% / 10.1760% / 34.3786%. T90 changes
7 → 5 / 6 → 6 / 219 → 206. [ABANDON this bundle](../experiments/E033-multiscale-bam/comparison-review.json)
follows unchanged criteria: no mode improves R95. Native engineering is accepted;
no feature family is rejected. Oral multi-contig T90 falls 57 → 45 while singleton
bp contribution rises slightly. Noncollapse, exact reload and excellent search
recall do not establish biological recovery. All 156/799 targets, N quarantine,
known-shared sensitivity and complete DNA populations remain in the review.

Keep the stronger **E031 learning / provisional E032 common constructor** as the
development anchor; preserve E023's **10.4163% E009 GLM** and stronger E031
constructor contexts beside it. Retained native MetaBAT2 is 8.5493% E009 / 17.3260%
Oral, with different native eligibility. We already exceed this reference; no
SOTA claim or measured gap to every stronger tool follows.

**November 5 recommendation, subsequently piloted as E034 above:** [BAM-supported genome-graph representation](../experiments/E033-multiscale-bam/next-block.md),
using frozen strong bootstrap features plus qualified physical template links and
explicit measured/optional-modality context. [Targeted primary-source evidence](evidence/2026-11-05-e033-genome-graph-priority.md)
weighs selection, another loss, larger sequence models and full Oral GLM. The later
E034 block implemented this locally and tested reliable-link utility before fits.
At that inspection a new
$15 pilot/conditional three-mode comparison was proposed; later owner authorization
covered E034, now closed as described above; the [exact prompt](../experiments/E033-multiscale-bam/OPERATIONS.md#exact-following-prompt)
contains its separate scope. No guaranteed MAG gain or new scientific execution.

[Costs](../experiments/E033-multiscale-bam/completed-cost.json): successful allocation
$2.58971 CPU/RAM/IP, all E033 allocations $3.93514, complete incremental gross upper
**$5.44 under the original $20**, including measured task storage/conservative WAN/
archive/operations. Fresh credit is DKK 1,650.37 Available / 84%, January 12 expiry,
displayed November net DKK 0.00 with >24-hour delay and $35 reserve; not an invoice.
After exact closed-evidence preservation, the 100 GiB task disk is deleted. Only
original **30/300 GiB**, private archives and protected evidence remain; seven-day
original storage overlap is about $7.62 under its separate $9 approval. No new
resource or retention. **November 11 at 00:00 Copenhagen active storage / November
18 automatic tail** remain hard review boundaries.

Q006 standalone selection remains open; do not infer E032 optimality. Full Oral
GLM keeps its separate unchanged 128-view T4 qualification and explicit missing
hybrid-state transition/cost admission. Skin is acquired/origin-admitted but
unscored, with source overlap and unique-truth/biological/depth/protocol/cost limits.
The superseded running/failure handoffs remain in E033's operations, native,
inspection and recovery records rather than competing current instructions here.

## Earlier accepted context

## E032 completed/reviewed; common measured information is next

[Independent native inspection](../experiments/E032-biological-candidate-selection/inspection-observed.json)
accepts `selection-20261103T194814Z-bc93453` at scientific source `bc93453`:
eight native gates, seven serial seals, all 17 actual stage exits and separate
final completion-delivery exit pass. Every archive member/alias and full axes
pass; restored learning/vectors/graphs stay unchanged. The watcher stops the VM;
GCP independently confirms TERMINATED at November 3 21:12:23 Copenhagen.

[The frozen six-output review](../experiments/E032-biological-candidate-selection/comparison-review.json)
returns **MODIFY**. Post R95/T90 is **10.2847% / 7**, **10.1760% / 6**, and
**34.3786% / 219** (E009 no-GLM / GLM / Oral ten-depth no-GLM). Against stronger
E031 construction, E009 loses 0.3263/0.3924 points and three T90 targets each;
Oral gains 23.0514 points / 163 T90. KEEP fails unchanged; no dataset router.
E023 10.4163%, E026 Oral 13.8569%, MetaBAT2 8.5493% / 17.3260% stay frozen.

[Trace audit](../experiments/E032-biological-candidate-selection/trace-audit-reviewed.json)
qualifies the Oral gain: 162/219 T90 targets use single-contig best bins, 156 newly
T90 versus stronger E031. Whole long-contig eligibility is a real construction
fix on this GSA, not evidence of better fragmented-genome learning. Joint update
adds 0.0136/0.0064/0.2301 R95 points, no target R95 loss and no T90 change here.
All 1,111 target rows, secondary tiers, pre/post alternatives and all DNA remain.
Full 156/799 denominators, 3.3034% E009 N quarantine and Oral provided-origin/
known-shared limitations stay. No baseline was rescored or model inferred locally.

[Decision and source audit](evidence/2026-11-03-e032-construction-and-information-priority.md)
chooses a coherent **common BAM-derived multiscale information/representation
upgrade** next, with E032 as a provisional common development constructor and
stronger E009 E023 references preserved. Do not continue selector tweaks by default.
[Depth/source audit](evidence/2026-11-03-depth-and-standalone-candidate-audit.md)
confirms all 20 retained BAMs can support a shared pinned procedure without
remapping (sort Oral first). Zero-depth effects remain unmeasured. JGI's unexpected
no-variance zero was unresolved in E032; the retained-log/source diagnosis is now
recorded in E033 above. That scalar path stays unadmitted. No community depth changed.

The sole T4-f request is capacity-blocked before boot; both empty disks are removed,
no GPU throughput is measured and no more attempt is authorized here. Efficient
full Oral GLM remains a concrete separate admission milestone, complementary to
the common coverage block. Skin stays unscored with all biological/truth/depth/
overlap/protocol/cost dependencies. [Next block](../experiments/E032-biological-candidate-selection/next-block.md)
and [exact following prompt](../experiments/E032-biological-candidate-selection/OPERATIONS.md#exact-following-prompt)
own local implementation/preparation; no new community execution is authorized.

[Costs](../experiments/E032-biological-candidate-selection/cost-observed.json):
23.8 minutes allocation / $0.10834 CPU/RAM/IP; two archive streams $0.05686 export
upper. Complete attribution upper about **$1.24**, including the open 40 GiB task
disk through November 11 and backup/storage/operations reserves, within $6/$3.
Science is 15.6 minutes / 8.763 GB sampled peak; local review/trace execution
310.3 seconds / 2.459 GB. Original 30/300 GiB storage overlaps its separate approval.
The stopped task disk remains protected until its closed delivery tail and
post-collector logs are collected at the next authorized native session, before
release. Active retention ends **November 11 at 00:00 Copenhagen**, approved
automatic tail November 18; no renewal is implied. Use branch
`biological-candidate-selection`; owner E031 operations edits and failures remain.

## E031 learner completed/reviewed; one common constructor is next

[Independent inspection](../experiments/E031-bootstrap-preserving-learning/learning-inspection-observed.json)
accepts `learning-20261102T200852Z-ba65911-r2`: nine native gates, 34 stage seals,
three complete 20-epoch fits, 13 actual delivery exits, unchanged 125 original
files, exact source/runtime/axes/reload and every archive member/alias pass.
The main VM stopped November 3 at 02:20:59 Copenhagen. Bounded read-only review
also completed and independently stopped at 12:17:16; no science was replayed.
The original cumulative clock and all failed journals remain.

[All fifteen frozen partitions](../experiments/E031-bootstrap-preserving-learning/learning-review.json)
are reviewed against full 156/799 denominators and unchanged truth. New E031 +
E023 R95 is **10.6110% / 10.5684% / 9.9607%** (E009 no-GLM / GLM / Oral no-GLM);
new E031 + E030 is **8.6572% / 8.4318% / 11.3272%**. Both frozen decisions are
MODIFY. The E023 E009 10.4163%, E026 Oral 13.8569% and MetaBAT2 8.5493% / 17.3260%
references remain. No per-dataset winner router is promoted. Keep E031 as the
fixed development representation for a shared biological candidate-selection /
joint-recruitment block. [Interpretation and source audit](evidence/2026-11-03-e031-learning-and-recovery-priority.md)
explain why this is more decisive now than another small loss or larger network.

The sole fresh L4 / Iowa-a request is **NOT_RUN_CAPACITY_BLOCKED**. No GPU VM or
model started, no throughput was measured, and both empty temporary disks were
removed. The prepared alternative is one separately authorized T4 qualification;
full Oral GLM remains unadmitted. Do not keep repeating the same L4 placement.
The earlier unbatched 61.05-hour / $65–85 complete bank case is planning, not a
new measured runtime. Skin stays unscored with all biological/truth/overlap gates.

The original CPU is TERMINATED with only original 30/300 GiB disks. The 40 GiB
E031 task disk was released after both complete science archives, every work
member, closed delivery journals and the independent compact review return pass
verification. Required source inputs on the original disk remain. Current paths
on the released task disk are historical locators; restore from the bound private
archives, never infer that their old environment still exists.

[Costs](../experiments/E031-bootstrap-preserving-learning/learning-cost-observed.json):
main plus read-only CPU/IP $1.4933; complete learner attribution upper $2.20 under
$8. GPU compute $0; temporary disk cost below $0.001. Allocation/storage/export
and sampled CPU remain separate. DKK 1,688.52 Welcome credit is available at the
fresh admission, with $35 reserved for delayed usage; displayed November net is
zero, not proof of final invoicing.

The owner separately approves [storage-only preservation](../experiments/E031-bootstrap-preserving-learning/storage-20261104-admission.json)
from November 4 through **November 11 at 00:00 Copenhagen**, $9 active storage
(estimated $7.60), plus at most $0.50 automatic soft-delete tail through November
18. This authorizes no new compute/resources and does not rewrite E031's original
November 4 limits. Review preservation again before November 11; do not silently
renew or delete unique evidence. [The next proposed block](../experiments/E031-bootstrap-preserving-learning/next-block.md)
and [exact following prompt](../experiments/E031-bootstrap-preserving-learning/OPERATIONS.md#exact-following-prompt)
propose local implementation and a new $6 cached comparison / separate $3 T4
qualification, contingent on the owner's next invocation and every fresh gate.

## Earlier November 2 E031 paired-learner handoff

[Bridge inspection](../experiments/E031-bootstrap-preserving-learning/inspection-observed.json)
accepts the completed original phase `bridge-20261102T130813Z-31962f8` and its
independent shutdown. Every native gate/seal/actual exit, source/runtime/axes,
input-after and archive member/alias passes. [The complete review](evidence/2026-11-02-e031-bridge-and-paired-learning.md)
returns **MODIFY**: E009 no-GLM R95 7.8971% → 10.4623%, E009 GLM accepted reuse
7.6509% → 10.4163%, Oral 10.5446% → 9.5438% with T90 50 → 35. Do not promote a
per-dataset constructor router. Full references, all DNA and every loss remain.

The owner explicitly requires learning regardless of bridge quality. [The native
learner receipt](../experiments/E031-bootstrap-preserving-learning/learning-native-observed.json)
now records **`learning-20261102T200852Z-ba65911-r2` RUNNING** on the existing E2,
source `ba65911`, with all nine native gates and 125 original files / 11.87 GB
verified. Native complete remaining forecast is about 9.5 hours. The same three
new outputs go to both E023/E030 in all modes, with no change to the prepared
learner/defaults. At 21:54 Copenhagen, E009 no-GLM has completed its 20-epoch fit,
native reload, graph and both construction/export paths; its E030 audit is running.
Full 89,041-parent exposure, finite loss and no-collapse history are observed. At
21:59, its paired final target has passed and E009 GLM training is underway.
Whole completion or new candidate quality is not claimed. The process watcher is
active and current boot/PID/start/command-bound. Independent provider STOP is November 3 at 13:15:52
Copenhagen, earlier than the original horizon; the cumulative driver deadline is
13:02:32. Follow the healthy-long-run handoff, without polling to completion.

Three bridge reviews completed locally. Mac system/swap growth refused the Oral
teacher at the unchanged reserve; the student had not started. Their two unfinished
readers and frozen query audit completed read-only on this E2 within the original
one-hour deadline, at less than 8 GB sampled RSS. The 876,187-byte compact return /
30 members pass. The Mac failure/allclose tolerance remain. One unreleased setup
also refused a Python-version-dependent AST fingerprint; its preserved repair
compares exact original function text. No science was repeated and the first VM
start clock remains. [Failed setup](../experiments/E031-bootstrap-preserving-learning/setup-recovery.json)
and all journals remain evidence.

The [compact inspection backup](../experiments/E031-bootstrap-preserving-learning/inspection-backup.json)
and its closed failure/handoff supplements pass every member and private readback
check. They preserve the bridge review and running handoff, not omitted bulk DNA.

No resource was added or formatted for learning. Original 30/300 GiB disks and the
same 40 GiB task disk remain, with separate 25 GiB source/task reserves. $8 / 16
hours, 16.25-hour original STOP horizon, 9 GiB growth, 3 GiB compressed / 6 GiB
logical return; complete upper $7.20. Original bridge compute/IPv4 is $0.2848;
new learner allocations price $0.2162 through the observed 21:54, not final cost.
Storage/export are separate. Fresh admission credits were DKK 1,702.62 Available,
less $35 delay reserve; credit deltas are not invoices. Source remains private
because its outgoing history contains financial/account records.

**November 4 at 00:00 Copenhagen stays hard.** Obtain the preservation/cleanup
decision before then. Only the narrow $0.05 automatic new-archive tail through
November 11 is approved. No GPU, external tool, confirmation or acquisition is
added. Full Oral GLM and untouched-skin admissions remain concrete dependencies.
[Operations' exact prompt](../experiments/E031-bootstrap-preserving-learning/OPERATIONS.md#exact-following-prompt)
owns completed-output inspection and the common learning/construction decision.

The earlier running/preparation handoffs below are preserved dated history.

## Earlier E031 cached bridge: native gates passed, science running

Phase `bridge-20261102T130813Z-31962f8` runs on the existing E2 at exact private
source `31962f8`, preserving prepared science `58d7d59`. [Native receipt](../experiments/E031-bootstrap-preserving-learning/native-observed.json)
records all seven passed gates, 40 original files / 3,561,015,328 verified bytes,
six full contig/vector/ordered-ten-depth axes, fresh boot/PID watcher tests and
independent 6.25-hour provider STOP. The full barrier and E009 no-GLM teacher actor
have completed; E009 no-GLM student is running normally at the recorded observation.
No new fit or truth diagnostic has run. Whole-workflow completion is **not** claimed.

Verified redundant E030 transport cleanup released 784,438,675 bytes, while its
private generation and extracted inputs/journals remain. Source free space was
still below 33 GiB, so the approved **single 40 GiB balanced task disk** was
created, positively identified, formatted and mounted. Original 30/300 GiB disks
and unbacked E021 bulk remain. Source/task reserves pass separately. New complete
bridge upper remains $3.36 under $4; priced allocation is distinct from sampled
CPU and final cost remains pending. Fresh credits show DKK 1,706.83 available,
with $35 delayed-usage reserve. Active November 4 retention remains; only the
explicit $0.05 new-archive soft-delete tail through November 11 is excepted.

[The next prompt](../experiments/E031-bootstrap-preserving-learning/OPERATIONS.md#exact-following-prompt)
inspects shutdown/exits/bytes/cost before frozen diagnostics. The owner also
conditionally authorizes learning in the same task when justified and covered;
it cannot be released from an incomplete bridge. [The prospectus](../experiments/E031-bootstrap-preserving-learning/learner-paired-prospectus.json)
freezes the same three new learner outputs under both E023/E030, across all modes,
if E023 is carried forward. No dataset-specific router. Proposed complete combined
upper is $10.15 under $12, including a separately admitted $8 / 16-hour learner
envelope. No learner fit has started, no new learner outcome exists, and native
complete-schedule/headroom/credit admission is still required. Follow the requested
healthy-long-run handoff rather than polling the bridge to completion.

## Preserved E031 local preparation: construction bridge first, learner implemented

November 2 execution authorization is now recorded in
[E031 operations](../experiments/E031-bootstrap-preserving-learning/OPERATIONS.md#november-2-authorized-execution-amendment).
The unchanged bridge may run after fresh gates; conditional same-task learning
needs its own complete admission and prospectively paired constructors if E023
is carried forward. Only the new archive's automatic seven-day tail has a narrow
$0.05 exception; active retention stays November 4. No native start is yet recorded
in this amendment. The preparation status below describes the accepted `58d7d59`.

**E031 is implemented locally; no community or paid cloud work is authorized or
performed in this preparation.** New branch `bootstrap-preserving-learning`,
parent `ca7b142`. [Design](../experiments/E031-bootstrap-preserving-learning/design.md),
[local engineering](../experiments/E031-bootstrap-preserving-learning/local-observed.json),
[frozen protocol](../experiments/E031-bootstrap-preserving-learning/protocol.json)
and [operations/exact approval request](../experiments/E031-bootstrap-preserving-learning/OPERATIONS.md#exact-following-prompt)
own the next action. Source stays private. All accepted E009–E030 evidence and
failed journals, 52 E023 product files and 68 E030 package members are preserved.

**Recommend the source-bound cached E023 graph/construction bridge before new
learner fits.** The E023 10.4163% and E030 7.6509% E009 GLM student use identical
E022 vector **and native graph** bindings. That gap is downstream. E023's poor
Oral arm used E019 sequence-only learning, so it does not test that constructor
on the current measured-depth Oral learner. [The reassessment](evidence/2026-11-01-bootstrap-and-construction-priority.md)
supersedes the learning-first order below. Reuse the completed E009 GLM student
in place/summary only and compute five new actors across all six fixed common
teacher/student instances. Keep original E023 semantics, both alternatives,
matched source-blind query views, full DNA and one joint decision rule. No grid
or per-dataset winner routing. This is a downstream bundle control.

The requested coherent learner is implemented/tested in parallel. It restores
bootstrap online/EMA/predictor/buffers/Adam state, retains real views/measured
parent-depth/topology, and combines lower-rate continuation, a soft fixed anchor
and cautious signed supervision. Original proposal slots remain the denominator
when positives abstain. Lazy Adam state and actual step counters are retained.
No saved bootstrap RNG exists: the fresh seed-11 continuation stream is declared,
not an exact interrupted-fit resume. Three-mode policy includes E009 GLM throughout
teacher/proposals/student and measured-depth no-GLM Oral. E030 construction is
initially fixed; any common amendment following the bridge is frozen before fits.

[Complete resources](../experiments/E031-bootstrap-preserving-learning/resources.json):
new proposed $4 bridge / $6 later learner scopes, roughly 1.5–3 / 7–11 hours,
6 / 12-hour cumulative clocks and 6.25 / 12.25-hour STOP. Existing E2/32 GiB,
four numerical threads / 26 GB sampled RSS, 25 GiB reserve and bounded return.
The old 26.72 GiB free snapshot does not pass new 33/34 GiB headroom. Safe cleanup
comes first; optional **one temporary 40 GiB balanced task disk** is explicitly
included only in the future approval request, never provisioned now. Original
disks and unbacked E021 bulk remain. Full scratch lifetime, post-mount baseline,
compressed/logical coexistence, transfer and soft-deletion tail are priced.
Fresh live credit/eligibility/delay/runtime/quota/storage gates remain unpassed.
No old budget carries and no fresh VM/financial observation is claimed here.

Both communities remain development data. E023/E026/MetaBAT2 references, full
156/799 denominators, 3.3034% N-quarantine and Oral origin/shared limitations stay.
Skin stays unscored with all prior admission dependencies. Full Oral GLM still
requires the prepared 128-view native batching qualification/capacity/full-bank
cost case; no GPU attempt or information cut is added. **November 4 at 00:00
Copenhagen remains hard**; a separate preservation/retention decision, including
any GCS soft-delete tail, is due. Existing stopped-disk costs continue.

## Preserved E030 closeout and superseded next-priority reasoning

**E030 construction and frozen diagnostics are completed and independently
admitted; the VM is TERMINATED.** Scientific phase
'construction-20261101T161023Z-638084d' uses exact source 638084d. All seven
native gates, 13 DAG seals, 13 delivery exits, before/after inputs, full ordered
axes, 68 installed product files and 41-distribution runtime pass.
[Inspection](../experiments/E030-supported-biological-bins/inspection-observed.json)
supersedes the dated RUNNING native launch receipt. The 784,438,675-byte science
archive has 617 verified members / 10 aliases; the 15,684,217-byte frozen-review
archive has 86 verified members. No accepted fit, retrieval, marker detection or
old score is repeated. Source remains private under the owner's exact Git bundle
choice; no public push or GitHub write key.

**Frozen disposition: MODIFY.** [Results](../experiments/E030-supported-biological-bins/comparison-review.json),
[all targets](../experiments/E030-supported-biological-bins/comparison-targets.tsv)
and [interpretation](evidence/2026-11-01-e030-recovery-and-learning.md):

| Common candidate mode | E029 student R95 | E030 teacher R95 | E030 student R95 | Student target-50 / target-90 |
| --- | ---: | ---: | ---: | ---: |
| E009 no GLM + ten-depth | 7.2337% | 7.9814% | 7.8971% | 16 / 7 |
| E009 full-path GLM + ten-depth | 7.2210% | 8.7274% | 7.6509% | 16 / 7 |
| Oral no GLM + ten-depth | 10.0559% | 10.9060% | 10.5446% | 83 / 50 |

Both primary students gain but neither reaches E023 E009 **10.4163% / 19 / 9**
or E026 Oral **13.8569% / 108 / 58**. KEEP fails unchanged. Retain MetaBAT2
**8.5493% / 16 / 5** E009 and **17.3260% / 129 / 106** Oral. No dataset-specific
winner routing or default promotion. Root-only R95 equals the working E029 marker
baseline in every actor. Profiles help some arms; recruitment creates gains and
serious losses. An Oral bin falls from 100% to 58.1303% origin purity after
5,002,749 bp of other-origin DNA enter. All raw alternatives/profiles/traces and
complete assigned/unassigned/excluded DNA remain. Full 156/799 denominators,
E009 N quarantine, separate Oral origin/shared sensitivity and RNA-unchecked
secondary quality tiers stay unchanged. Both communities remain development.

**Superseded ordering, preserved for provenance: learning preparation first.**
E031 above implements that block and changes the next execution to the cached
construction bridge.
[Recommendation](../experiments/E030-supported-biological-bins/next-block.md)
uses useful accepted bootstrap states, reliable/abstaining signed proposals and
teacher preservation, initially retaining encoder topology and E030's common
downstream policy. Student starts fresh in E027, not from bootstrap weights;
under E030 it loses to teacher in all three modes. This is a learning-bundle
hypothesis, not proof blaming marker loss or banning GLM. E023's stronger E009
result uses the exact same GLM student vectors; that anchor gap is downstream.
Keep an E023-derived graph-construction control as a serious selective alternative,
without attributing all loss to the encoder. Avoid another grouping
threshold/grid campaign or a larger network without evidence. Keep pre/post
diagnostics and at most one decision-changing matched control. The exact
[following prompt](../experiments/E030-supported-biological-bins/OPERATIONS.md#exact-following-prompt)
authorizes preparation when invoked, not a fit under old budgets.

[Costs](../experiments/E030-supported-biological-bins/cost-observed.json):
3,075.805 seconds measured total CPU allocation across successful construction,
failed diagnostic bookkeeping and successful frozen review; **$0.2333 compute/IP**,
$0.0370 overlapping PD, $0.1061 bounded WAN allowance, **$0.5083 complete upper
including reserves**. These are priced measurements, not an invoice or credit
delta. Mac memory/swap pressure motivated the same-clock existing-E2 diagnostic
placement; its one pre-score progress-writer error is preserved and repaired.
Passed gates and small truth payload are byte-verified reused, not repeated.
Local summary needs 1.11 seconds / 79.3 MB sampled RSS; no native-vector inference
or portability tolerance is changed.

The single fresh GPU attempt again refuses L4 capacity before boot; empty disks
are removed and no further attempt runs. [Receipt](../experiments/E030-supported-biological-bins/gpu-observed.json)
preserves the result. Full Oral GLM still needs the prepared 128-view native
batching qualification and a complete separately admitted schedule/headroom case.
Skin stays unscored: 610 targets / 313 exact Oral overlaps / 297 other genomes,
with existing truth/overlap/taxonomy/depth/protocol/cost dependencies.

**November 4, 00:00 Copenhagen remains hard.** Storage week's conservative upper
is $7.8566 < $8; original stopped disks continue about $31.20 per pricing month
plus GCS. Safe duplicate transports released 3,188,363,479 native and
2,113,220,586 local logical bytes; unique inputs/evidence/needed extractions stay.
No retention or resource extension. A separate preservation decision is due.
The older handoff below is retained history, not the current next action.

## Preserved E029 completed handoff

**E029 is completed, independently inspected, and the CPU VM is TERMINATED.**
Phase `discovery-20261101T015844Z-31fb9c7`, science source `31fb9c7`, succeeds.
[Inspection](../experiments/E029-certifiable-joint-retrieval/inspection-observed.json)
verifies ten native gates, 19 DAG seals, all 13 phase/delivery exits, exact executed
source/all 66 product members/41 numerical distributions, complete contig and
ordered ten-sample axes, final used-input-after, intended watcher and original
cumulative STOP. All 266 archive members / 39 aliases verify. No unique work member
is omitted. Four E009 retrievals and all six learning instances are reused; both
new Oral exact caches have recall 1.0 in every frozen stratum. Zero fits, new
embedding inference, original learner graphs or marker detection are repeated.

**The frozen biological disposition is ABANDON_THIS_FROZEN_BUNDLE.**
[Complete review](../experiments/E029-certifiable-joint-retrieval/comparison-review.json)
and [target table](../experiments/E029-certifiable-joint-retrieval/comparison-targets.tsv):

| Same-version mode | Teacher post R95 | Student post R95 | Student target-50 / target-90 |
| --- | ---: | ---: | ---: |
| E009 no GLM + ten-depth | 7.6657% | 7.2337% | 16 / 5 |
| E009 full-path GLM + ten-depth | 6.9105% | 7.2210% | 16 / 4 |
| Oral no GLM + ten-depth | 10.7964% | 10.0559% | 79 / 43 |

Every density-only parent arm is zero R95: an enormous mixed component wins the
root utility. Physical-marker selection restores useful bins, but both primary
student arms lose all recovery endpoints versus frozen anchors. Preserve E023
E009 **10.4163% / 19 / 9**, E026 Oral **13.8569% / 108 / 58**, and MetaBAT2
**8.5493% / 16 / 5** E009 and **17.3260% / 129 / 106** Oral. Keep all target gains
and losses; do not create a truth-selected dataset-specific router. Conservative
E009 v2/full 156 targets/3.3034% N quarantine and separate Oral origin/shared
sensitivity/full 799 targets remain. All length/origin/eligibility/marker/depth-zero/
unknown/non-target/excluded/unassigned populations and secondary RNA-unchecked
quality tiers are retained. Both communities are development; no product family
or SOTA verdict follows. Original Mac portability failures/tolerances remain.

**Next: one coherent root-safe, profile-supported biological bin-construction
upgrade with learning fixed.** [Mechanism/source evidence](evidence/2026-11-01-e029-bin-construction.md)
localizes the root/stability and whole-bin support failure; [next block](../experiments/E029-certifiable-joint-retrieval/next-block.md)
sets implementation, alternatives, prospective controls and resource case.
Correct root eligibility, integrate measured-parent composition/depth support,
soft reliable markers and supported recruitment/abstention. Reuse graphs/forests;
no new retrieval campaign, larger network or compulsory ingredient-by-ingredient
performance study. At most one root-only control is justified if decision-changing.
[Operations](../experiments/E029-certifiable-joint-retrieval/OPERATIONS.md#exact-following-prompt)
owns the proposed exact next instruction and new $3 / six-hour cached scope.
That is a proposal, not execution during this completed inspection.

[GPU qualification](../experiments/E029-certifiable-joint-retrieval/gpu-inspection-observed.json)
is NOT_RUN_CAPACITY_BLOCKED. L4 b/c, T4 f and provider-advised L4 a all refuse
capacity; no GPU instance/model forward runs. All eight empty disks are removed,
and independent inventory shows only the original stopped E2/disks. Keep the
128 exact-view cohort and private runtime/model/source assets; native numerical
admission/throughput/full Oral GLM remain unmeasured. Do not restart a capacity
loop or let it block local CPU algorithm development. Full Oral GLM remains an
explicit blocked milestone: 2.47 million views / 7.815 GB vectors, old unbatched
61.05-hour projection and $65–85 complete planning case, pending native batching,
capacity, headroom, complete schedule and separate cost/retention admission.

[Measured cost](../experiments/E029-certifiable-joint-retrieval/cost-observed.json):
11,880.488 allocated seconds over both CPU attempts, **$0.9011 compute/IP**,
$0.1430 overlapping PD and <$0.0028 temporary GPU disks. Complete gross upper
including bounded export/storage/operations/reserves is **$1.71**, within $25.
This is not an invoice or credit delta. Workflow wall 10,321.09 seconds; sampled
CPU 22,466.36 seconds / 5.624 GB peak tree RSS. Native minimum free 27.24 GiB;
maximum sampled growth 2.357 GiB. No resize, new quota or retention extension.
Local reviews pass four-thread / 8 GB / separate three-hour bounds. Failed local
staging/reviewer journals remain. Six old redundant compressed return copies
(5.415 GB) are released only after accepted SHA/member proof and current private
whole-object/generation verification; extracted required inputs, source archives,
results, private backups and journals remain intact.

Latest signed-in Welcome credit: **DKK 1,717.40 Available / 87%**, expires
January 12, 2027, upgraded Certain usage/net pricing. November's displayed net is
zero with possible >24-hour delay; keep $35 pending reserve. Original stopped
disks remain about $31.20 per pricing month, plus GCS. Conservative storage week
is $7.85 < the approved $8. **November 4 at 00:00 Copenhagen is still hard**;
obtain a preservation/retention decision before then. Skin stays unscored with
610 targets / 313 exact-Oral overlaps / 297 other genomes and remaining source,
replicon/molecule/taxonomy, near/pretraining overlap, unique-versus-origin truth,
measured-depth/protocol and separate acquisition/compute/retention dependencies.

## Preserved E028 inspection

[E028](../experiments/E028-global-discovery-repair/inspection-observed.json) failed
Oral approximate recall, blocked bins and has no recovery score. Its failed
journals and source remain. E029 supersedes its proposed completion work without
replaying four accepted E009 searches or any learning. The older snapshots below
retain historical context; their proposed next actions do not override this handoff.

## Preserved E027 inspection

**E027 stopped safely but the candidate comparison FAILED in grouping.**
[Independent inspection](../experiments/E027-common-information-binner/inspection-observed.json)
for `common-20261030T223337Z-243b8ac`, exact source `243b8ac`, verifies control-plane
TERMINATED, private completion/guest hash, intended boot/process watcher exit,
all ten native gates and every archive/member/alias. Workflow exit 1; collection,
uploads and private readbacks all pass. The dated RUNNING launch receipt is
preserved unchanged; it is superseded by this inspection.

All three new fits finished: E009 no-GLM student and Oral measured-depth teacher/
student. Three exact older E009 learning instances are reused. All six native
reload/embedding/graph chains pass. Each mode has eight sealed completed stages;
all three grouping stages fail, and all six export/audit stages plus the final
input-after proof are absent. No candidate recovery score or parent/post result
is admitted; [frozen biological disposition](../experiments/E027-common-information-binner/comparison-review.json)
is **NOT ASSESSABLE**, not zero or ABANDON. No VM wake or new science in inspection.

The separately complete [Oral MetaBAT2 reference](../experiments/E027-common-information-binner/oral-reference-review.json)
is independently admitted with global workflow completion still false. Every
native bin DNA record, full GSA/ordered ten means, assignment and exit is verified.
Oral provided-origin weighted R95 is **17.3260% / 129 target-50 / 106 target-90**,
versus retained E026 **13.8569% / 108 / 58**; 114 targets gain, 77 lose, 608 are
unchanged. [All 799 targets](../experiments/E027-common-information-binner/oral-metabat2-targets.tsv)
and [217 secondary bin tiers](../experiments/E027-common-information-binner/oral-metabat2-bin-quality.tsv)
are retained. Native cutoffs 2,500 bp main / 1,000 bp recruitment and mean-only
`cvExt` assumptions make this whole-tool context, not a matched-cutoff ablation.
Full denominators, known-shared sensitivity and all excluded/unassigned DNA remain;
threshold tiers are not formal MIMAG HQ. E009 E023 **10.4163% / 19 / nine** and
retained MetaBAT2 **8.5493% / 16 / five** remain immutable references.

**Superseded E027 recommendation:** [repair global joint-search discovery and complete the
cached common-version comparison](evidence/2026-10-31-e027-discovery-and-next-block.md),
reusing all six finished learning instances/native vectors/learner graphs/markers.
A partial old-geometry warm start bypasses the pinned library's random fill;
actual tiny disconnected components reproduce missing proposals. Both E009 modes
refuse missing candidates. Oral teacher recall is 0.8851 overall / 0.6104 on
measured-zero depth, below the unchanged 0.90 gate; its student grouping never
starts. Do not lower the gate or claim a biological failure from this technical
blocker. Save structured failure evidence before refusal and pre-admit all six
joint retrievals before new selection/export. No learner refit or loss/grid test.

[Completed learning diagnostics](../experiments/E027-common-information-binner/learning-components-review.json)
show full exposure/native exact reload and passing collapse guards, but Oral
student neighborhoods deteriorate and 27.8% of its positive pairs have discordant
provided origins. This is a proposal-reliability warning, not exhaustive unique-
source error labeling. Resolve current grouping before another learning change.
The main GLM path remains intended; common no-GLM is temporary. Prepare efficient
exact-exposure Oral GLM batching alongside the cached repair, with separate native
numerical/throughput and GPU cost/retention admission. Skin remains unscored.

[Measured cost/resources](../experiments/E027-common-information-binner/cost-review.json):
5 h 16 min 23.667 s E2 allocation / 42.1859 allocated vCPU-hours; workflow
4 h 52 min 20.942 s / 23.664 GB sampled peak RSS. Whole-run sampled growth
3.924 GiB, minimum free 30.146 GiB. Compute/IP $1.43984, overlapping approved PD
$0.22114, WAN upper $0.18414; about **$1.859 gross including new GCS and small
operations allowance**, not an invoice or credit delta. Fresh Welcome DKK
**1,728.07 Available / 88%**, January 12 expiry; net displayed zero, $35 delayed-
usage reserve. All-current conservative storage week $7.82275 within original $8.
**November 4, 00:00 Copenhagen** remains the hard boundary; stopped disks still
cost about $31.20 per pricing month. No retention renewal is implied.

[Operations' exact next prompt](../experiments/E027-common-information-binner/OPERATIONS.md#exact-following-prompt)
proposes a fresh cached-only $5 / six-hour block, subject to current credit/source/
runtime/headroom/retention gates and explicit next-task execution authorization.
No resources, acquisition or external campaign is proposed. Branch
`common-multiview-marker-binner`; dev3/dev4/dev5 and accepted E009–E026 evidence,
E027 learning, source freeze, all failures and the original Mac tolerance remain.

## Preserved E026 inspection handoff

The dated E026 outcome and rationale below are preserved. E027 above supersedes
its proposed no-GLM-only/preparation-only next scope under the owner's latest update.

**E026 completed successfully; independently verified VM TERMINATED. Biological
joint disposition: MODIFY.** [Inspection](../experiments/E026-calibrated-evidence-fusion/inspection-observed.json)
for `fusion-20261029T185844Z-f16c2e5` verifies all six native gates / 19 contracts,
eight serial rules + target, input-after proofs, final SUCCESS, private readbacks,
every archive/member/alias and matching boot/process watcher exit. Exact science
is `f16c2e5`; no wake, replay, new resources or retention change in inspection.
The native RUNNING journal remains a dated launch snapshot, superseded by this
inspection rather than rewritten as completion evidence.

| Full-reference result | E009 E023 anchor | E009 E026 final | Oral E025 anchor | Oral E026 final |
| --- | ---: | ---: | ---: | ---: |
| Weighted R95 | 10.4163% | **7.1941%** | 8.1441% | **13.8569%** |
| Targets at least 50% | 19 | **14** | 58 | **108** |
| Targets at least 90% | 9 | **1** | 22 | **58** |

[All 955 target rows](../experiments/E026-calibrated-evidence-fusion/comparison-targets.tsv)
retain E009 one gain / 24 losses / -17.872 Mb, Oral 88 gains / 61 losses /
+119.003 Mb. Recruitment adds 7.495 / 37.493 Mb, with zero / two target losses.
Full 156/799 reference denominators, E009 conservative v2 / 3.3034% N quarantine,
Oral origin oracle / separate known-shared sensitivity and all DNA populations
remain. No per-dataset winner/default routing or formal MIMAG HQ claim. Threshold
HQ-tier bins are 6 E009 (only one target-dominant; five viral) and 58 Oral.

[Mechanism audit](../experiments/E026-calibrated-evidence-fusion/grouping-diagnostics.json)
finds correct retained geometry/calibration but extensive disconnection: 6,810 /
41,414 singleton core components and 84% / 93% of unselected queries without an
agreeing core neighbor. This correctly implemented hard agreement policy is
brittle; technical recall is not biological grouping quality. No critical bug
was found in the inspected paths, nor is optimality established.

**Strongest next block:** [one common full CPU composition/context + measured-depth
and reliable-marker-learning pipeline with supported bin construction](evidence/2026-10-30-e026-recovery-and-common-version.md).
Primary common mode excludes GLM on both, including bootstrap teachers/proposals;
matching student flags alone leaves E022's GLM-derived teacher prior asymmetric.
Keep historical banks/modes intact. Resolve/freeze one common design/default/
feature policy before outcomes, retain bootstrap/student outputs for one useful
selective control, and prepare a separately priced two-community execution.
Local implementation/tiny checks are the proposed next task, not authorized new
community/cloud science. Initial CPU planning case: 8–16 allocated hours, $4–7
gross / $8 proposal, subject to actual native gates. Full Oral GLM parity remains
a separately assessed ~$65–85 dated-rate alternative, not a product-family ban.
[Operations](../experiments/E026-calibrated-evidence-fusion/OPERATIONS.md#exact-following-prompt)
owns the exact preparation prompt. Skin remains unscored with unchanged truth/
depth/overlap/protocol/cost/retention dependencies.

[Cost ledger](../experiments/E026-calibrated-evidence-fusion/cost-review.json):
111.194 minutes control-plane allocation, 98.790 minutes workflow, 6.697 GB sampled
peak RSS. Gross subtotal ~$0.6647 / $1.4247 including reserves and compact
inspection backup; not an invoice or credit delta. Fresh Welcome DKK 1,743.32
Available / 88%, January 12 expiry; $35 delayed-usage reserve. Existing stopped
disks still ~$31.20/month. **November 4, 00:00 Copenhagen** remains the storage
boundary; no renewal or automatic deletion. [Backup receipt](../experiments/E026-calibrated-evidence-fusion/inspection-backup.json)
verifies all 189 inspection-only members (2,493,982 compressed bytes), within
original $6.

## Preserved October 29 native handoff

The following launch/preparation text is dated history. Completion, acceptance
and the next priority above supersede its RUNNING/pending statements.

**E026 is running under verified supervision; quality is not assessed.**
The clean `f16c2e5` branch was pushed normally and fetched read-only by the
existing VM for `fusion-20261029T185844Z-f16c2e5`. First start was October 29,
18:59:06 UTC; the independent provider STOP is 12.25 hours from that start.
All six native gates and 19 real contracts passed, including exact retained
archive/member/full-axis checks. The frozen workflow was released at 19:06:01 UTC.
E009 verify/group/export/audit completed; Oral input verification passed and its
60,211-core index construction began at 19:13:30 UTC.
At the 19:18 UTC handoff, Oral has queried 18,944 of 508,763 eligible parents;
the index is built and real progress continues.
The fresh boot/process-bound parent and exit timer remain active/tested. Initial
37.77 GiB free clears the 35 GiB release gate; 37.42 GiB remains at the 19:18 UTC
snapshot. See [native receipt](../experiments/E026-calibrated-evidence-fusion/native-observed.json)
for current progress. Completion, final archive/readbacks, independent shutdown
and all frozen quality diagnostics are pending; no new R95 claim is made.
The original $6 / 12-hour scope, all scientific gates and November 4 boundary
remain. Live Welcome credit is DKK 1,751.96 Available through January 12;
the complete conservative quote is $5.11758 with $35 delayed-usage reserve.
[Operations](../experiments/E026-calibrated-evidence-fusion/OPERATIONS.md) owns
the actual phase handoff, not the earlier preparation status below.

The owner clarified that the product is one general-purpose binner. E026 keeps
the intentionally asymmetric historical E022/E019 learners fixed and tests one
downstream policy; it is not a same-full-version comparison. [D015's new milestone](decisions/D015-coherent-prototype-upgrade.md#e026-execution-and-one-version-milestone-october-29-2026)
requires the next recovery block to resolve one common learner/feature policy on
both communities, including a concrete GLM inclusion/resource decision. No Oral
GLM extraction, retraining or new information treatment is added to this run.

## Preserved E026 local preparation

**E026 is locally implemented/prepared; no new community/cloud execution.**
The [prospective design](../experiments/E026-calibrated-evidence-fusion/design.md)
and [exact policy/protocol](../experiments/E026-calibrated-evidence-fusion/protocol.json)
hold E022 E009 and E019 Oral learning/native vectors fixed, using admitted E024
ten-depth Oral inputs. Empirical rank fusion keeps a fixed channel denominator,
observed positive-versus-zero contrasts and neutral co-absence/missing evidence.
Reliable 2,500 bp cores feed soft marker/coherence whole-child selection and one
conservative recruitment pass; every shorter eligible parent remains a query and
all original DNA remains assigned/unassigned/excluded. These are correlated
evidence channels and heuristic biological proxies, not calibrated probabilities.

The new source-blind recall gates apply to the new query-to-core population, not
E025's all-eligible target pool. Original indices are not rebuilt. Sparse numeric
artifacts bind an external full opaque axis without repeating giant Unicode
arrays. Core/recruited partitions, core-to-final bin IDs, all alternatives/votes/
reasons and full exports are retained. New review/collector adapters preserve old
failed source and test external-data arguments, explicit controls, selective
member/alias staging and unavailable native absolute paths without rewriting
receipts. See [operations](../experiments/E026-calibrated-evidence-fusion/OPERATIONS.md)
for actual tiny paths, remaining Linux/full-scale gates and the exact next prompt.

The [complete resource plan](../experiments/E026-calibrated-evidence-fusion/resource-plan.json)
forecasts 8.81 hours including headroom/setup/transfer: initially propose **12 hours /
12.25-hour STOP / $6 gross**, quote **$5.11758** at dated account rates. Existing
e2-standard-8 and 30/300 GiB disks only; four numerical threads, 26 GB sampled RSS,
25 GiB reserve / 10 GiB growth, 2 GiB compressed / 6 GiB logical return. Actual
credit/prices/eligibility/delayed usage/storage/headroom and changed native gates
remain future admission; no live coverage or full-scale performance claim now.
Owner's new standing direction permits justified reasonable credit-covered
runtime/cost increases without another question, while preserving explicit task,
scientific/resource/acquisition and retention boundaries. **November 4, 00:00
Copenhagen** remains; stopped disks still cost about $31.20/month. No cleanup,
provisioning or renewal is assumed.

**Strongest next decision:** one separately authorized frozen cached E009/Oral
comparison under joint recovery/target trade-offs, not a score grid or old rescore.
This directly tests the observed downstream information/selection limitation;
depth-enabled learning remains the strongest alternative if it cannot convert
evidence into recovery without substantial losses. Both communities are development
and differ upstream. Skin remains unscored with its remaining independent truth,
genuine depth, overlap, cost/retention and prospective-protocol dependencies.

**E025 completed and is independently reviewed: MODIFY. VM TERMINATED.**
[Inspection](../experiments/E025-joint-distance-retrieval/inspection-observed.json),
[results](../experiments/E025-joint-distance-retrieval/comparison-review.json),
[all targets](../experiments/E025-joint-distance-retrieval/comparison-targets.tsv)
and [costs](../experiments/E025-joint-distance-retrieval/cost-review.json) supersede
the dated RUNNING snapshot for `joint-20261028T225703Z-cea5f9e`. All six native
gates / nine contracts, four serial rules + target, full input-after proof,
collection/readbacks, archive/members/alias and matching boot/process exit pass.
Exact native source is `cea5f9e`; no wake, scientific replay, new model/resources
or retention extension in inspection.

| Oral full-reference result | E019 retained | E023 retained | E025 selected |
| --- | ---: | ---: | ---: |
| Weighted R95 | 6.5077% | 4.0932% | **8.1441%** |
| Targets at least 50% | 43 | 30 | **58** |
| Targets at least 90% | 33 | 10 | **22** |

E025 gains 84.383 Mb versus E023 / 34.086 Mb versus E019, with 77 gains / 6 losses
and 70 gains / 41 losses respectively. KEEP's unchanged target-90 requirement
fails. Density-only is one mixed bin / zero R95; cached marker selection produces
188 bins and all passing recovery. Secondary threshold-based HQ/MQ/LQ **22/36/67**,
plus 63 impure/unresolved, are not formal MIMAG HQ without RNA. Full 799 references,
known-shared sensitivity and all DNA/zero/length/eligibility/marker populations
remain. E009 v2 / 156 targets / 3.3034% N quarantine is retained, not rescored.

Technical recall **99.7917%** passes the original 90% gate. Matched biological
same-origin 5NN rises **20.3297% -> 34.7336%**, with fixed E019 learned geometry
still 20.7688%. Positive/positive links have 58.1417% base-weighted homogeneity,
positive/all-zero only 0.3984%. This is an information/retrieval development bundle,
not isolated depth causality, unique-source truth or matched E022/E019 learning.

**Strongest next block:** [availability-aware calibrated evidence fusion and biological
bin construction](evidence/2026-10-29-e025-depth-evidence-and-next-block.md), holding
learning fixed. Distinguish positive-versus-zero evidence from co-absence, calibrate
channel confidence, construct reliable cores and recruit conservatively with
cached physical markers and complete DNA/abstention. The explicit omission rule
matches source; unequal evidence comparability is a design issue to test, not a
proven execution bug. Depth-enabled learning remains the strongest alternative.
Do not default to another small grid, larger network, full Oral GLM or external
campaign. [Exact following prompt](../experiments/E025-joint-distance-retrieval/OPERATIONS.md#exact-following-prompt)
prepares/locally tests one coherent upgrade and separately prices one cached
E009/Oral comparison; no new community/cloud work now. Skin stays unscored with
all independent truth/depth/overlap/cost dependencies.

Allocation **59.32 minutes / $0.26997 compute/IP**; run-PD attribution $0.04226
overlaps storage. WAN/new storage subtotal with compute/PD **$0.42262**, **$1.17262**
with reserves, within owner-amended $5 / 12-hour scope. Science 43.90 minutes /
7.173 GB sampled peak; whole-run growth 3.959 GiB / minimum free 37.771 GiB.
Fresh credit DKK **1,759.02 Available / 89%**, January 12 expiry, displayed net 0;
unknown >24-hour lag / $35 reserve, not credit-delta invoicing. Existing disks
remain **$31.20/month while stopped**. All-current-storage week including new
compact return/reserve forecasts **$7.713 < $8**, ending **November 4, 00:00
Copenhagen**. No automatic renewal/deletion. Full FASTA is retained on disk, not
inside the compact inventory; ten original BAM backups remain in E024's scope.
One auxiliary restart-refusal stderr file was not delivered; scientific/runtime
contracts and independent supervision pass. The old Mac portability failure,
failed local/native journals and slow original validator stay preserved. The new
fast validator is tiny-tested only, and the successful review used the explicit
API rather than its incomplete old CLI.
The compact inspection backup is privately uploaded/read back, with all 195
members verified; no wake or bulk input copy. Grouping took 10.24 minutes and the
old cached audit 31.05 minutes, separately benchmarked.

## Preserved E024 accepted data and failed retrieval

**E024 data are accepted; its cached comparison failed the frozen retrieval gate.
VM TERMINATED.** [Independent inspection](../experiments/E024-oral-measured-coverage/inspection-observed.json),
[data review](../experiments/E024-oral-measured-coverage/data-review.json) and
[costs](../experiments/E024-oral-measured-coverage/cost-review.json) supersede the
dated RUNNING receipt for `coverage-20261027T205510Z-60cbf7d-r5`. Provider stop is
October 28, 10:44:39.525 UTC / 11:44 Copenhagen; matching boot/process watcher and
private **FAILED** completion verify. Stale guest `upload-completion` is progress,
not science success. All archive members/aliases and 15 release gate bindings pass.

All ten acquisitions/mappings/BAM backups, index/pilot, complete mean matrix and
depth-only rebind pass. Independently verified all 12,865,470 cells and unchanged
non-depth arrays; 576,144 measured all-zero contigs remain. Native E019 learning
is fixed. Ten unsorted private BAMs total **50.0537 GiB**, with native full
SHA256/readback/decode receipts; future restore needs byte verification/sort/index.
Actual work and alignment prefix stay under r4, parent/collection under r5.

The 150-candidate union processed 508,763 eligible rows but final combined-distance
recall was **< 0.90**. No completed hierarchy, partitions, export or final input
rehash exists; numeric recall and arrays were not saved. No new quality score,
biological KEEP/MODIFY/ABANDON verdict or paired target effect is possible.
No wake, retraining, acquisition, mapping, old rescore or external run in inspection.

**October 28 inspection recommendation (now implemented by E025 above):** [one joint-distance retrieval block](evidence/2026-10-28-e024-retrieval-failure-and-next-block.md),
preserving learning, measured data, final metric, E023 density/marker policy and
the original recall/recovery gates. Freeze/test a new custom-distance index and
persist failure audits, then run only a separately admitted cached comparison.
This is a declared new retrieval treatment, not an automatic retry or a network
size prescription. Full Oral GLM/learner matching, calibrated bin construction
and a targeted SemiBin2 reference remain reasoned alternatives, not extra scope.
[Exact proposed next authorization](../experiments/E024-oral-measured-coverage/OPERATIONS.md#exact-following-prompt)
offers local preparation plus a conditional **new $2 / three-hour** phase; not
authorized by this inspection. Skin stays unscored; current communities remain
development and unmatched upstream regimes.

All five allocations: **13.554832 h / $3.70109 compute/IP**, plus $0.57933 run-PD
attribution (overlapping existing storage). Compute/PD/export/projected new
storage subtotal **$4.61112**, **$5.36112** with reserves, inside amended $16.
Fresh credit DKK **1,760.04 Available / 89%**, January 12 expiry, net displayed
DKK 0; usage may lag >24 hours / $35 reserve. Not an invoice or credit-delta cost.
The original deadline remains October 29, 08:55:32 UTC, provider STOP 09:10:02;
no extension or new execution here. Existing $8 retained-storage approval ends
**November 4, 00:00 Copenhagen**. Added BAM retention through that date is about
$0.22230 from E024; disks remain $31.20/month while stopped. No automatic renewal,
deletion or speculative cleanup. Preserve accepted banks/runtimes/DNA and failures.

## Preserved E023 reviewed outcome

**E023 completed, byte-verified and independently reviewed: MODIFY. VM TERMINATED.**
[Inspection](../experiments/E023-adaptive-density-bins/inspection-observed.json),
[paired results](../experiments/E023-adaptive-density-bins/comparison-review.json),
[all 955 targets](../experiments/E023-adaptive-density-bins/comparison-targets.tsv)
and [costs](../experiments/E023-adaptive-density-bins/cost-review.json) supersede
the dated running receipt. Five gates, eight serial rules + target, reuse-after,
collection/readbacks and matching watcher exit pass; all 221 archive members verify.
No wake, scientific replay, new model or data acquisition in inspection.

| Full-reference weighted R95 | Preserved anchor | E023 marker-weighted |
| --- | ---: | ---: |
| E009 conservative v2 | 7.7497% | **10.4163%** |
| Oral provided-origin oracle | 6.5077% | **4.0932%** |

E009 gains 14.791 Mb, target-50 14 -> 19, target-90 8 -> 9; it exceeds retained
MetaBAT2's 8.5493% in this scoped metric. Oral loses 50.297 Mb, target-50 43 -> 30,
target-90 33 -> 10. Marker weighting is neutral in E009 and adds 10.621 Mb versus
oral density-only, but original joint KEEP fails. No universal promotion, outcome-
selected community router or product-family verdict. All 156/799 full references,
3.3034% N quarantine, oral known-shared sensitivity and complete DNA remain.
Secondary threshold-based target HQ/MQ/LQ: E009 9/10/10 (MetaBAT2 5/11/6), oral
10/21/24; unknown/non-target/impure bins remain, no RNA or formal MIMAG HQ claim.

Measured allocation including failure: 34.54 minutes; science 21.87 minutes /
8.436 GB sampled RSS; growth 4.336 GiB / minimum free 51.53 GiB. Priced compute/IP,
PD/export subtotal **$0.25662 / $1.00662 with reserves**, inside original $3, not an
invoice. E023 inspection Welcome credit DKK 1,796.60 / 91%, January 12 expiry, unknown lag /
$35 reserve. Existing storage forecasts ~$7.734 within its separate $8 through
**November 4, 00:00 Copenhagen**. No automatic extension/deletion. Protect all old
GLM/context/DNA/runtimes; omitted bulk manifests are not backups.

## Preserved E022 reviewed outcome

**E022 completed, checksum-verified and independently reviewed: MODIFY. VM
TERMINATED.** [Inspection](../experiments/E022-marker-informed-learning/inspection-observed.json),
[comparison](../experiments/E022-marker-informed-learning/comparison-review.json),
[all 156 targets](../experiments/E022-marker-informed-learning/comparison-targets.tsv)
and [costs](../experiments/E022-marker-informed-learning/cost-review.json) supersede
its dated running handoff. Phase `marker-20261026T012935Z-e88dc8a-r2` passes all five
native gates, seven serial scientific stages, final target, used-inputs-after,
collection/upload/readback and independently matching exit-watcher evidence.
All 299 archive members / exact reload alias, original source/schedule/axes and
full DNA accounting pass. No wake, accepted-stage replay, old rescore or new data.

| E009 conservative v2 post | E021 | E022 |
| --- | ---: | ---: |
| Full-reference weighted R95 | 7.8175% | **7.7497%** |
| Targets at least 50% recovered | 14 | **14** |
| Targets at least 90% recovered | 6 | **8** |

R95 changes by −375,929 bp / −0.06778 percentage points, with 13 target gains / 11
losses. Three targets newly pass 90%; ASV406.4 falls below the purity gate and loses
3.112 Mb of passing recovery. Bacterial native neighbors and grouping improve
modestly, eukaryotic geometry worsens, and parent/old/E013 have identical R95 with
different partitions. Original KEEP fails; higher target-90 count prevents ABANDON.
No default promotion, demonstrated critical implementation bug or universal marker
verdict. Full 156 / 554,661,890 bp denominators and 3.3034% N quarantine remain.

The candidate remains fdad862, operational source e88dc8a. Original numerical
Python 3.10.15 and workflow 3.12.10 are verified; retain the earlier prose erratum,
failed Mac portability tolerance and all failed native/local journals. One frozen
new-output evaluator invocation passes in 32.62 seconds / 1.406 GB sampled RSS.
No library/runtime, module, pair, model or downstream policy was changed.

Total measured allocation 45.59 minutes including the first failed pre-setup
start; science 29.34 minutes / 3.889 GB sampled RSS. Global sampled disk growth
0.655 GiB, minimum free 55.87 GiB. Compute/IP ~$0.20746, run-disk attribution ~$0.03247,
export ~$0.01303: **$0.25310 subtotal / $0.85310 with reserves**, inside original $2.
These are priced allocations, not an invoice or credit-delta attribution. Fresh
Welcome credit **DKK 1,800.33 Available / 91%**, January 12 expiry; reporting lag
unknown with $35 reserve. Existing storage forecast ~$7.774 within original $8.

### E022 recommendation, implemented locally in E023

**Implement one adaptive-density, abundance/marker-informed bin-construction block
locally, with learning and native vectors fixed; prepare a two-community cached
comparison without executing it.** [D015](decisions/D015-coherent-prototype-upgrade.md#e022-reviewed-trade-offs-and-next-bin-construction-block-october-26-2026)
weighs larger learning/taxonomy upgrades, efficiency work and additional data. This
is a coherent local-density/whole-parent/candidate-selection upgrade, not another
CPM resolution or loss grid, or a repeat of E017/E018's fixed-profile recruitment.
Use E022 E009 and existing E019 oral vectors, each against its own retained CPM/E013
output. Different fixed learning anchors test the shared downstream policy, not
E022 learning without depth. Freeze one rule and joint no-regression criteria
before new outcomes; no community fit/score is authorized by this inspection.
[Operations](../experiments/E022-marker-informed-learning/OPERATIONS.md#exact-following-prompt)
has the full proposed next prompt.

**Preservation decision at the E022 review, now resolved by E023.**
Original stopped disks conservatively cost $31.20/month. A new $8 storage-only week
through November 4 forecasts ~$7.73 with GCS/2 GiB extra/reserve and is now
[approved/admitted](../experiments/E023-adaptive-density-bins/storage-admission.json).
Do not renew/delete automatically beyond that endpoint. Bulk GLM/context/DNA and linked
runtime prerequisites on the work disk are not backed up by compact inventories.
Skin stays unscored; its provided-origin/overlap/evaluator/real-depth/cost limits
remain. Independent depth-enabled confirmation needs separate prospective data
and resource admission, without acquisition now.

## Preserved E021 completed review

**E021 E009-only is completed, checksum-verified and independently reviewed:
MODIFY. The last provider check confirmed shutdown.** [Inspection](../experiments/E021-frozen-sequence-hybrid/inspection-observed.json),
[comparison](../experiments/E021-frozen-sequence-hybrid/comparison-review.json),
[all 156 targets](../experiments/E021-frozen-sequence-hybrid/comparison-targets.tsv)
and [cost ledger](../experiments/E021-frozen-sequence-hybrid/cost-review.json)
own the verified outcome. These supersede every older RUNNING/admission snapshot;
[operations](../experiments/E021-frozen-sequence-hybrid/OPERATIONS.md) preserves the
attempt history and original frozen scope.

GPU extraction/full-bank reader passed. The old CPU attempt failed on a partially
published JSON command before any science. Its later IAP 4003 followed shutdown.
Atomic publication and restore-only recovery reused the original bank/runtime and
passed three fresh gates, all six scientific exits and PASS_E009_ONLY_COMPLETE.
No GPU extraction, passed setup/tiny gate or baseline science was repeated. Exact
scientific f136b2c package, full axes/views, seed 11 / 20 epochs, native unit geometry,
CPM/E013 and original portability tolerance remain unchanged. Execution source is
1f62140; later documentation changes do not rewrite its source bindings.

E009 full-reference weighted R95 is **7.8175% versus E019 7.3058%**, +2,837,916 bp;
10 targets gain / 15 lose, >=50% targets 12 -> 14, >=90% targets 7 -> 6. ASV406.4
accounts for 3.112 Mb of the gain; two other targets fall below 90%. Bacterial 5-NN
improves slightly while bacterial grouping precision/recall decline. Old refinement
has 8.2428% R95; frozen E013 retains 7.8175%, with no truth-selected policy change.
The E009 gain exceeds the original practical threshold but fails its no-count-loss
condition. Oral/skin are unrun; original joint KEEP remains unmet. No uniform,
isolated-causal GLM, unseen-genome or product-default claim.

All 109 return members and the exact-byte alias pass; the 98.38 MB archive is in
private GCS and on Mac. Local new-output diagnostics took 31.34 seconds, 1.448 GB
sampled RSS and <0.4 GB extra staging within the original review clock. Full
145,702-contig / 231,678,157-bp accounting, 156 reference denominators and 3.3034%
N quarantine remain. Raw GLM/context arrays and emitted FASTA remain on the original
work disk; their archived hashes are not bulk backups. Failed journals, including
the first local sampler refusal and original Mac allclose failure, are preserved.

The CPU is independently TERMINATED with original scheduling and 30/300 GiB disks.
The temporary GPU VM and both 40/64 GiB disks are deleted after verified bank,
runtime, model and evidence preservation. Whole-phase allocation is 8.239 GPU hours
and 2.996 E2 hours; recovery added 29.02 minutes / about $0.132 compute+IP. Priced
allocation/storage/WAN subtotal is **$9.992**, or **$11.592 including reserves**,
inside the original $45 credit-only envelope; this is not an invoice or credit-delta
attribution. Fresh October 25 Welcome credit: DKK 1,808.22 / 92%, January 12 expiry,
delayed usage unknown / $35 reserve. No new budget, clock or retention extension.

## Preserved E020 completed-review snapshot

**E020 completed and independently reviewed: MODIFY. VM TERMINATED.**
[Comparison](../experiments/E020-context-information-integration/comparison-review.json),
[inspection](../experiments/E020-context-information-integration/inspection-observed.json),
[all 955 targets](../experiments/E020-context-information-integration/comparison-targets.tsv)
and [operations / exact next prompt](../experiments/E020-context-information-integration/OPERATIONS.md)
own phase `integration-20261023T111835Z-99af96f`, immutable science source **99af96f**.
All seven native gates, eight serial science rules+target, reuse-after, collection,
three upload/readback pairs, archive and all 201 members pass. Matching boot/process
watcher requests shutdown; provider independently confirms TERMINATED. Final private
completion/guest bytes prove delivery; its own terminal CLI exit is not in its
pre-upload receipt. No wake, science replay, inference/old score or new DNA.

| Final full-reference weighted R95 | E019 | E020 |
| --- | ---: | ---: |
| E009 conservative v2 | 7.3058% | **7.5416%** |
| Oral provided-origin oracle | 6.5077% | **5.6688%** |

E009 +1,307,506 recovered bp / >=90% targets 7 -> 8; oral -17,474,841 bp / 33 -> 27.
Original joint KEEP fails, **MODIFY unchanged**; all target/length/origin/eligibility/
marker/unknown/non-target/excluded/unassigned strata and full 156/799 reference
populations remain. Final unassigned eligible DNA rises 2.944 -> 60.875 Mb / 10.026 ->
402.581 Mb. B3 F1 declines in both, learned neighbors remain exactly E019's. Oral
core/parent recovery is already weak; E013 adds 72.694 Mb versus parent with no target
loss. No demonstrated critical adapter/ID/depth bug, no missing-depth causal claim,
truth-selected selector or permanent feature-family rejection. Original Mac
portability tolerance and all failed journals remain. Oral is an origin oracle,
not admitted unique support; N quarantine and known-shared sensitivity remain.

**Next: one coherent frozen pretrained-sequence/context/composition/measured-depth
hybrid, with untouched-skin source/truth admission in parallel.** Use ordinary E019
CPM/E013 uniformly as the provisional anchor, rather than another grouping grid or
per-community policy. [D015](decisions/D015-coherent-prototype-upgrade.md#e020-reviewed-integration-and-next-semantic-information-block-october-23-2026)
weighs E003's mixed/failed criterion, reviewed semantic information, larger/raw-DNA
Transformers and marker-aware learning. Existing local context omits within-window
base order; a frozen prior may add complementary information, not guaranteed recovery.
The proposed next prompt explicitly authorizes local coding/tiny contracts and only
five frozen skin files / 4.605 GB transport, <=10 GiB extra / four threads / 8 GB /
four-hour acquisition-validation clock when invoked. **Not acquired or implemented
now.** Freeze source/joins/overlap/full-reference/ambiguity/origin-vs-unique truth and
candidate/protocol before later confirmation. Skin GSA has no assembly errors or
admitted depth. New CPU/GPU full-extraction/fit/runtime/quota/product/cost admission
needs separate concrete approval; old compute budgets do not carry. No GPU/resource
or retention change is implied. Broader data admission must not wait indefinitely.

Actual allocation **30.24 minutes / 4.0326 vCPU-hours**, science **20.31 minutes /
9.360 GB sampled RSS**, global sampled growth **5.499 GiB**, minimum free **63.051 GiB**.
Measured allocation/run disk/export **$0.274881 subtotal / <$0.426 with reserves**,
within original new $1; not an invoice/credit delta or sampled CPU pricing. Fresh
credit **DKK 1,871.70 Available / 95%**, January 12 expiry; delayed usage unknown,
$35 reserve. Separate $8 storage forecast **$7.6276**, still ending **October 28 at
00:00 Copenhagen (UTC+01:00)**; stopped disks **$31.20/month**. No automatic extension,
delete, new resource, private backup upload or recovery wake. Native archive 1.039 GB;
943 full-DNA members / 1.991 GB remain on stopped disk, not backed up by hashes.
Numerical review uses four threads, peak sampled RSS 3.932 GB and 2.664 GiB extra
through diagnostics within the original one-hour / 6 GiB budget; final seal/closure
is in the inspection receipt. Compact local seal 991,824 bytes / 117 payload members verifies every member, with no private upload. Product guidance/AGENTS remain current.

The following E019 completed-review snapshot is preserved context.

**E019 completed, privately returned and independently reviewed: MODIFY the scoped
context bundle. VM TERMINATED.** [Comparison](../experiments/E019-window-context/comparison-review.json),
[inspection](../experiments/E019-window-context/inspection-observed.json),
[all 955 targets](../experiments/E019-window-context/comparison-targets.tsv) and
[operations / exact new approval prompt](../experiments/E019-window-context/OPERATIONS.md)
own phase `context-20261022T215123Z-b47b916`, immutable science source **b47b916**.
All ten native gates, fourteen serial science rules plus final target, reuse-after,
collection/upload/readback and all 309 archive members/two exact aliases pass.
No VM wake, science replay, inference, old score or new data in inspection.

| Full-reference weighted R95 | E016 pre / old / E013 | E019 pre / old / E013 |
| --- | --- | --- |
| E009 conservative v2 | 5.8219 / 5.8219 / 5.8219% | **7.3058 / 7.6044 / 7.3058%** |
| Oral provided-origin oracle | 4.6429 / 5.0723 / 6.7719% | **5.4142 / 5.8185 / 6.5077%** |

E009 gains 8,230,769 recovered bp, >=90% targets 4 -> 7; oral loses 5,503,488 bp,
>=90% 34 -> 33. Original joint KEEP fails; MODIFY remains unchanged. E009 12 target
gains/12 losses, oral 37/34. Parent recovery improves in both scopes; E013 adds oral
recovery but less than it did for E016. This is not proof of destructive current
refinement or a missing-depth cause. E009 neighborhoods worsen while restricted B3
F1 improves slightly; oral neighborhoods improve slightly with near-flat B3 F1.
No metric/length/lineage trade-off is hidden, no per-community/refiner oracle chosen.
Full 156/799 denominators, N quarantine and all populations remain. Both communities
are development; old portability/GC/initial context and failed review journals stay.

**Next recommend one cached integration of fixed E019 learning with original E017
information-aware grouping and fixed E013**, every original default unchanged.
This tests whether existing coherent learning/grouping advances combine before a
much costlier GLM hybrid. Gains need not add; E017's prior oral regression is the
main contrary evidence. No E018 permissive policy, new selector/loss/resolution grid
or new model is proposed. GLM remains a serious complementary information route;
capacity or safe marker-training labels are not shown to be the bottleneck.
The [next prompt](../experiments/E019-window-context/OPERATIONS.md#exact-following-prompt)
proposes a **separate new $1** with local preparation/source freeze and one conditional
cached comparison: existing VM/disks only, 90-minute cumulative /105-minute STOP,
four threads/26 GB/25 GiB reserve/20 GiB growth/2 GiB return; current maximum quote
~$0.952 with reserves. It is not authorized by completed E019's $5.

Actual E019 allocation **2.8273 h**, science **2.6245 h /17.334 GB sampled RSS**,
global growth **12.590 GiB**, minimum free **68.558 GiB**. Matching watchdog requested
shutdown; independent provider stop **02:40:57.754 Copenhagen October 23**. New $5
cost attribution **~$1.0162 /<$1.268 with reserve** includes measured allocation/run
disks/export; not sampled CPU, invoice or credit delta. Fresh credit **DKK 1,874.97
Available /95%**, January 12 expiry, pending usage reserved. Existing disks still
cost **$31.20/month**; separate $8 storage forecast ~**$7.63**, ending **October 28 at
00:00 Copenhagen**. No automatic renewal, deletion, new resource or retention change.
Return 1,123,690,164 bytes /2,078,927,328 logical archive bytes; omitted native token
NPY/full DNA remain on disk, not reread locally or backed up by their hashes.

Keep skin frozen/unacquired pending actual sample/source/genome/replicon/molecule/
taxonomy joins, exact/near and pretraining overlap, duplicate-safe full/zero-origin
denominators, competitive ambiguity/unique-versus-origin truth, unchanged candidate/
protocol and separate acquisition/compute/cost/retention. Admit broader data at the
next coherent candidate milestone before promotion; do not wait indefinitely for
competitiveness. Genuine oral GSA depth remains a separate read/mapping cost scope.

Local frozen review passed 18 evaluator/launcher contracts plus four summary
contracts (three exact-rule cases and one complete-inventory compaction case); numerical diagnostics/summary took 14.41 minutes and the full review
through local sealing stayed within one hour. Peak sampled RSS 5.071 GB, extra review 3.024 GiB. The compact local seal is 6,943,466 bytes / 134 payload members, all verified;
it excludes DNA/credentials/environments and is not yet privately uploaded.

## Preserved E018 result and reason for E019

**E018 completed and is independently reviewed: ABANDON the acceptance control.
VM TERMINATED.** [Comparison](../experiments/E018-vote-led-recruitment/comparison-review.json),
[all 955 targets](../experiments/E018-vote-led-recruitment/comparison-targets.tsv),
[inspection](../experiments/E018-vote-led-recruitment/inspection-observed.json) and
[operations](../experiments/E018-vote-led-recruitment/OPERATIONS.md) own the exact
source, receipts, all populations, costs and next prompt. Phase
`voteled-20261021T122945Z-b996f6a` keeps E016 learning/native vectors, E017 cores/
graph/profiles/thresholds/seed and unchanged E013 fixed. No science failed/replayed.

| Post weighted full-reference R95 | E016 | E017 | E018 |
| --- | ---: | ---: | ---: |
| E009 conservative v2, 156 references | 5.8219% | 7.5284% | **7.2124%** |
| Oral provided-origin oracle, 799 references | 6.7719% | 4.9664% | **4.0538%** |

E018 loses 1,752,541 / 19,011,061 recovered bp against E017, with >=90% targets
8 -> 7 / 21 -> 18. Some targets/B3 improve and oral old refinement improves, but
both final endpoints decline; apply original ABANDON without changing thresholds
or choosing refiner/community/genome oracles. Added 14.46 / 95.98 Mb were accepted
exactly as pre-audited; all old accepts and core memberships survive. More assigned
DNA is not sufficient: ASV551.0 main-bin purity crosses 97.18 -> 93.28%, losing
its former 2.24 Mb passing recovery. E017 original veto/MODIFY remains preserved;
E016 is the broader development anchor, not a product-default/SOTA claim.

**Dated E018 recommendation (now implemented locally in E019): one coherent window-context composition/information learner**, not another recruitment/threshold/loss grid. Whole-contig averages lose
local heterogeneity/arrangement; the completed CompleteBin/context reviews and
residual mixing/weak fixed oral neighbors justify testing that information.
Keep E016 EMA/reconstruction/measured-parent depth and CPM/E013 as initial anchors.
Resolve exact token/strand/view/fusion algorithms with targeted primary checks in
the same implementation block. Frozen GLM hybrid remains serious; marker learning
needs a reliable link rule. No larger model, pretraining/taxonomy/marker-training/
ensemble is automatic. [D015](decisions/D015-coherent-prototype-upgrade.md) weighs
alternatives; [the next exact prompt](../experiments/E018-vote-led-recruitment/OPERATIONS.md#exact-following-prompt)
authorizes local engineering when invoked, prepares a completely priced separate
native comparison, and starts no new paid/community work under E018's $1.

[Robustness/data assessment](../experiments/E018-vote-led-recruitment/robustness-and-data.md):
oral regression is serious but not a causal depth result. Source and native
metadata mask missing depth explicitly; no demonstrated missing-depth/ID bug.
Sequence-only remains adequate for this acceptance question, not current depth
benefit, measured-depth transfer or read-assembly/unseen-genome claims. Ten HEADs
still total 51.73 GB reads. Genuine pooled-GSA mapping is separately costed roughly
$4–10 mapping-only, 8–24 hours and uncertain 45–130 GiB serial extra space; upper
needs do not fit current headroom above the reserve. Do not acquire/map now.
Revisit for a current-system depth decision or the next coherent candidate's
additional-data admission, without hiding an inconvenient sequence-only failure.

Skin stays frozen and unacquired. Admit actual sample/source/genome/replicon/
molecule/taxonomy joins, overlap/pretraining, duplicate-safe full/zero-origin
reference denominators, ambiguity/unique-versus-origin truth, unchanged protocol
and separate acquisition/compute/cost/retention before confirmation. Do not wait
until competitive scores to seek broader data, or launch a broad campaign while
a concrete failure is already exposed. Both inspected communities are development.

All seven Linux gates, eight serial science rules plus target, reuse-after,
collection and upload/readback pass. 174 archive members / 388,461,386 compressed
bytes verify. Before/after 168 contracted files / 8,026,691,677 bytes are identical;
full axes and all new decisions/exports pass. Allocation **18.12 minutes**, science
**9.22 minutes / 8.407 GB sampled RSS**, global growth **3.524 GiB**, minimum free
**81.148 GiB**. Stopped October 21 at **14:47:49.812 Copenhagen**. No wake, new job,
fit/inference/index/profile rebuild, marker scan, new reads/data or resource/retention
change in inspection. Original numerical tolerance and all failures remain.

Actual allocation/SKU/export quote **~$0.139 / <$0.389 with reserve**, within new
$1; no increase chosen. Sampled CPU/credit delta are not invoices. Existing disks
cost **$31.20/month**; separate **$8 storage ends October 28 at 00:00 Copenhagen**.
Fresh DKK 1,893.83 Available through January 12, 2027, pending usage reserved.
Current 92 versions / 7,213,856,396 bytes / zero soft-deleted plus disks/reserve
forecast **$7.618**. No automatic renewal/deletion. Omitted native full FASTAs and
shared science/runtime bytes are not backed up by hashes; nothing is pruned.
The approved old E017 inspection backup is now privately uploaded/read back, all
140 payload members verified. New E018 review seal is local with its exact scope.

## Preserved E016 result and reason for E017

[E016 comparison](../experiments/E016-positive-only-multiview/comparison-review.json)
and [inspection](../experiments/E016-positive-only-multiview/inspection-observed.json)
accept source `2cfefa3`, all ten gates/twelve scientific jobs plus final target,
221 archive members/two aliases, exact native reload and complete DNA contracts.
E009 conservative-v2 R95 is **5.8219%**; oral provided-origin R95 **6.7719%**.
The scoped KEEP rule passes against E014, but neighborhoods worsen and unassigned
DNA rises. Oral parent/old/E013 recovery is 4.6429/5.0723/6.7719%, exposing a large
grouping/refinement interaction; E009's three recoveries are identical. Full
156/799 reference denominators, 3.3034% N-quarantine, known-shared sensitivity and
all populations remain. Original Mac portability stays failed. Only about 10% of
the E014-to-MetaBAT2 E009 gap closes; no causal, optimality or product-default claim.
[D015](decisions/D015-coherent-prototype-upgrade.md) weighs context/GLM/Transformer/
marker learning and chooses the coherent information-use block above first.

Earlier E015/E014 recommendations below are dated completed history; E016's reviewed
next block above is current.

**E015 completed and was independently reviewed; the loss control is mixed.**
[Comparison](../experiments/E015-zero-reconstruction/comparison-review.json),
[recovery receipt](../experiments/E015-zero-reconstruction/recovery-observed.json)
and [operations](../experiments/E015-zero-reconstruction/OPERATIONS.md) own results,
limits, original failure, costs and the exact following prompt. All seven native
admission gates, twelve serial scientific rule exits plus final target, native
reloads, full axes/geometry/marker/selection/DNA contracts pass. Original science
source **b259dca**, dev3/dev4/dev5 and accepted E009–E014 evidence remain unchanged.

| Fixed downstream policy | E009 conservative-v2 weighted R95 | Oral provided-origin weighted R95 |
| --- | ---: | ---: |
| Retained dev4 + E013 | 5.7388% | 5.7242% |
| E014 reconstruction | 5.5196% | 6.2432% |
| E015 both reconstruction weights zero | 5.3329% | 6.5548% |

The frozen **modify** criterion applies: zero loses 1,035,483 E009 recovered bp
(6 target gains/16 losses) but gains 6,489,511 oral bp (21 gains/33 losses).
Targets >=50%/90% change 9/4→10/4 and 42/30→44/31. E009 bacterial 5-NN agreement
improves 80.5066→80.7611%, restricted grouping F1 47.9414→48.2642%, and unassigned
DNA declines 722,737→526,837 bp. Oral unassigned DNA also declines, but parent
R95 falls 5.5638→4.9157%, length-weighted neighborhoods and grouping F1 worsen.
Its fixed E013 refiner then lifts 4.9157→6.5548% (12 gains/2 losses). This is a
representation/downstream interaction, not uniform embedding or product progress.
Do not pool truth scopes, select a policy per dataset/bin, or tune weights now.

**Next: one coherent positive-only online/target multiview learning candidate.**
Keep current reconstruction/defaults provisionally as the implementation anchor,
retaining zero as a matched alternative. Test the explicit co-genomic-negative
assumption without using unreliable cross-contig pseudo-positive labels: align
real same-parent views to a slowly updated target network, with predictor,
stop-gradient/EMA and collapse contracts as one bundle. D015 owns why this is worth
trying and its risks; it is not proof that false negatives caused E015. Keep the
current encoders, measured-parent depth, views/exposure, geometry and CPM/E013
initially fixed. No larger network, taxonomy, marker training or external campaign
is implied. The following prompt proposes local implementation and one conditional
new two-fit comparison under a **new $3**, subject to source/native/credit/cost/
retention gates; it is not authorized by this completed inspection.

Original E015 collection failed on an isolated sibling import before its first
inventory/archive. That FAILED journal and all prior failures remain intact.
After exact CLI repair/tests and the owner's explicit new-clock approval, a
**collection-only** wake at repair source **89dcd61** reused completed science and
uploaded/read back the 1,042,061,418-byte archive, all **199 members** verified.
All 16,480 work files /6,072,312,382 bytes are inventoried; full exported FASTAs
and shared inputs remain on disk, not backed up merely by their hashes.
Final VM **TERMINATED October19 14:00:31.103 UTC /16:00 Copenhagen**; matching
fresh watcher exit and explicit provider STOP are both recorded. Recovery took
506.160 seconds, no scientific replay. Both twenty-epoch parent/view/dropout
histories, transforms and parameter counts match E014; decoders/RNG stay present.
Single-view parents still supply negatives without positive anchors when both
reconstruction terms are zero (2,333 E009;13,716 oral), an explicit scope limit.

Measured allocation plus assessed exports totals **~$0.54596**; separately shared
stopped-disk gap **$0.09320**, giving **~$0.63916 /<$0.80 with reserve**. Later
stopped hours accrue separately. Fresh credit **DKK1,909.55 Available through
2027-01-12**, pending usage unknown/reserved; this is a SKU estimate, not invoice.
Existing disks remain **$31.20/month; October21 storage review unchanged**.
Core local review used9.04minutes; the full clock through sealing/private backup
closed at28.90minutes, with5.413GB sampled numerical-stage tree RSS and2.297GiB
extra. Compact review3,285,918bytes/all140members and private readback verify. No old artifact
was deleted, no resource/retention change or extra fit/score was performed.
Both datasets remain development. E009 full156 targets/554,661,890 bp and3.3034%
N-quarantine, oral799 targets/2,083,072,211 bp and known-shared sensitivity remain;
oral is a sequence-only origin oracle. A genuinely untouched confirmation community
still needs prospective naming, protocol and full source/truth/overlap/cost admission.

**E014 completed and independently reviewed; VM TERMINATED.**
Phase `comparison-20261018T183446Z-858b7cc` completed all three frozen fits and
19 scientific rule invocations plus the final DAG target, with exit0. All15 native
gates, exact native reloads, complete axes, graph/neighbor, cached-marker and
pre/post full-DNA contracts pass. [Comparison review](../experiments/E014-multiview-reconstruction/comparison-review.json)
owns results/limits; [inspection receipt](../experiments/E014-multiview-reconstruction/inspection-observed.json)
owns recovery, control-plane state, costs and checksums. Original science source
**858b7cc** and all dev3/dev4/E009–E013 evidence remain unchanged.

| Frozen comparison | E009 conservative-v2 weighted R95 | Oral provided-origin weighted R95 |
| --- | ---: | ---: |
| Preserved dev4 + provisional E013 refinement | 5.7388% | 5.7242% |
| Dev5 multiview/reconstruction + same policy | 5.5196% | 6.2432% |

These are separate truth questions; never pool them. E009 loses1,216,199 recovered
bp (18 target gains/7 losses), while targets>=90% increase2→4. Oral gains
10,811,739bp (46 gains/34 losses), with >=50%/90% targets38/24→42/30.
The original improve-both criterion **fails**. Keep the multiview candidate as useful
mixed development evidence, without promoting it as a uniformly stronger/default
binner. E009 bacterial native5NN improves72.5882→80.5066% on the same25,543 queries;
restricted grouping F1 improves41.9661→47.9414%. Oral unweighted5NN improves
18.0565→20.4339%, but bp-weighted5NN and grouping recall/F1 decline, especially on
longer contigs. Its post-refinement unassigned DNA increases3.739→7.595Mb.

Paired refinement: E009 dev5 R95 stays5.5196%; oral dev4 parent2.5695→E0135.7242%,
27 target gains/no loss, and oral dev5 parent5.5638→E0136.2432%,7 gains/no loss.
On oral dev5 the old refiner reaches6.3443%, above E013's weighted result, with
fewer>=50/90% targets; no oracle per-bin choice or universal refinement win.
Keep CPM/E013 provisionally fixed for the next learning control, without more
E009 marker/resolution tuning.

**E014's dated next decision was one matched zero-reconstruction control**, already
contemplated prospectively. Set only both reconstruction coefficients to0; retain
encoder/decoder initialization, varied views, every-positive rule, full-parent
exposure, depth dropout, seed11/20epochs and CPM/E013. It can decide whether the
reconstruction block is worth retaining or contributes length/nuisance trade-offs;
it cannot prove an optimal view policy or settle product feature families.
[Operations](../experiments/E014-multiview-reconstruction/OPERATIONS.md#exact-following-prompt)
contains the exact next prompt with a **new proposed$2**, two-hour cumulative /
2.25-hour provider STOP, existing VM/disks, fresh financial/native/retention gates
and tested collection prerequisites. This was **not authorized by the E014
inspection**; the later E015 owner authorization/execution is recorded above.
The old$10 does not carry into another fit. No external tool or new
confirmation data is included. Both inspected communities now count as development
evidence; a later independent confirmation still needs prospective source/input/
truth/taxonomy/overlap/protocol and separate cost admission.

Science succeeded, but original collection exceeded2GiB; the first evidence-only
wake also exceeded it. Both failures/partial archives remain. Owner expressly
allowed a bounded wake. A second collection-only attempt at **5030964** reused
all three passed graph-reader receipts, verified every original work member,
left graph binaries in place and losslessly bound three identical reference files
to their embedding members. No fit/inference/detector/index/DAG was replayed.
Return **1,971,407,357bytes /657members** and all member/private-readback hashes
verify; original work inventory **27,207files /13,653,291,886bytes**. Omitted
on-disk graphs, view banks and full exported FASTAs are **not** backed up by the
compact archive merely because their hashes are present. Old Mac allclose and
all failed journals remain unchanged; native exact reload is a separate pass.

Final VM stop **October18 22:57:25.491UTC /October19 00:57 Copenhagen** is
independently confirmed, matching the fresh boot/process watcher. Three boot
intervals total**10,844.586s /3.0124h**: compute/IP~**$0.82252**, disks through final
stop including intervening stopped time~**$0.18332**, assessed new export~**$0.22032**.
Including earlier compact-admission export, subtotal~**$1.2492**, **<$1.40 with
reserve**, inside original $10; invoice remains delayed/unreconciled. Fresh final
credit shows **DKK1,915.36 Available through2027-01-12**; pending usage unknown.
Core download/verification/three-unit review/cleanup takes20.8minutes; the total
review clock including compact sealing/private backup closes under33minutes,
maximum sampled tree RSS**5.511GB**, extra review footprint**3.5273GiB**, under
four-thread/8GB/one-hour/4GiB bounds. Only new reproducible scratch copies were
removed after review; no old artifact was deleted or migrated.

Full E009145,702contigs /231,678,157bp, ordered0,2,3,4,6,9,10,11,14,17 depth axes,
156targets/554,661,890referencebp and **3.3034% N-quarantine** remain. Oral retains
1,286,547nonemptycontigs /1,669,981,123bp plus two original zero-bp records,
799targets/2,083,072,211referencebp including two zero-GSA targets,1,734 localized
non-ACGTbp and49 known-shared queries. Shared-mask primary recovered bp/R95 are
unchanged; assembly-available/conditional denominators can differ. Oral is a
sequence-only provided-origin oracle, **not unique support**, unseen-genome,
physical-host or MAG-quality evidence; source/pretraining and panel limits remain.
Existing disks still accrue **$31.20/month while stopped**; **October21 storage
review remains**, without extension or provisioning/resize/quota/service change.

**E013 completed locally; keep its refiner provisionally and broaden development.**
On `e013-marker-quality-refinement`, clean source **6d06560** froze one coherent
call-reliability/median-proposal/quality-context rule before changed outcomes.
The retained CPM parent, encoder, original native unit vectors, graph/weights,
seed and ten-depth inputs remain fixed. Refiner/reviewer/collection all succeed;
[review](../experiments/E013-marker-quality/review.json) and
[results](../experiments/E013-marker-quality/README.md#completed-local-comparison)
bind full-DNA contracts, independent evaluation, resources and evidence.

| Comparison | Weighted full-reference R95 | Targets >=50% /90% |
| --- | ---: | ---: |
| E012 protected CPM /native parent | 5.3990% | 8 /2 |
| Old CPM refinement | 4.6171% | 6 /2 |
| **E013 quality/context selection** | **5.7388%** | **9 /2** |
| Preserved dev3 learned ten-depth | 5.3911% | 13 /1 |
| Previously accepted sole MetaBAT2 reference | 8.5493% | 16 /5 |

Five retained splits survive; no new supported median proposal. ASV300.2 gains
1,885,026 bp versus protected CPM, with no target loss; the four parents harmed
by old refinement remain protected. The frozen directional keep criteria pass.
All twelve old candidates pass context signs here; marker-quality gain separates
five from seven. No causal win for each ingredient or median proposal is proven.
All five selected splits have negative fixed-graph gain, so it is appropriately
not a universal veto. The proxy remains panel/lineage-dependent, not MAG quality.

All 145,702 contigs /231,678,157 bp survive, across 846 bins: 88,960 assigned,
81 unassigned and 56,661 excluded-short. Additional unassigned DNA is 45 contigs
/424,264 bp, including 342,037 confirmed bacterial bp and seven marker-bearing
contigs /317,944 bp. Restricted grouping recall/F1 decline slightly despite
primary recovery gain. All ten ordered axes, 13 all-zero rows, full 156-target
/554,661,890-bp reference denominators, short/unknown/non-target DNA and **3.3034%
N-quarantine** remain. Mixing and fragmentation persist. Keep the gain as one
community's development evidence, not a uniformly stronger-product claim.

**E013's recommendation, now authorized as E014 above:** admit
the already frozen oral-GSA community and implement one coherent training upgrade
locally in parallel. Do not tune markers further on E009 now or require perfect
grouping first. Prior [E011 audit](../experiments/E011-cached-grouping-reference/audit.json)
found 12,337/13,554 training parents (91.02%) with coincident fixed-pair coordinates
and only 15.22% of eligible parents exposed to training. This is correct but
limited augmentation, not a new bug or proof that neural learning is the sole
bottleneck. Prefer reconstruction-regularized multiview composition/depth learning
with more varied real DNA positives as the next coherent implementation candidate;
retain grouping, false-negative/teacher and pretrained/context alternatives.
[D015](decisions/D015-coherent-prototype-upgrade.md#e013-outcome-and-next-trainingdata-block-2026-10-17)
records the decision. One future selective control can resolve a design-changing
uncertainty; no compulsory grid/factorial campaign.

E013's original following prompt is superseded by E014's current handoff above.
The original oral-GSA input choice/protocol remains frozen in E010; acquisition
and source validation have now occurred in E014. That changes the earlier
unacquired status, not any accepted E013 result. Oral remains sequence-only,
without assembly errors or demonstrated ten-depth benefit. Its truth/evaluation
contract and all later community execution gates remain explicit.

E013's bounded driver including collection/readback took **79.120 s**, sampled CPU
78.36 s, RSS peak **1.496 GB**, working files peak **0.2484 GiB**, within four-thread
/8-GB/30-minute/2-GiB limits. Its **4,176,382-byte archive /29 members** and retained
closed sources independently verify. Full exported DNA remains locally with
archived manifest hashes, without a cloud backup. Seven new and 28 related tiny
engineering contracts passed. No new fit/inference/detector/neighbors/aligner,
external tool, cloud API/start/upload or cost; no new Linux/product-CLI claim.
The original failed Mac allclose and all old failed journals/source freezes remain.

E012 remains accepted: the local graph-gain safety control selected 0/12 CPM and
16/18 RB splits. Its [marker-locus/call audit](../experiments/E012-marker-acceptance/review.json)
distinguishes distinct provided loci and partial/overlapping/marginal calls,
without proving universal single-copy biology. E013 supersedes its prospective
next instruction, not its evidence. The original E011 practical +0.5-point
criterion remains failed; CPM is the provisional working direction, RB a retained
historical control. Immutable dev3/dev4 and E009–E012 science are unchanged.

**E011 remains accepted; E014 is the latest completed native phase above.** It independently verified
TERMINATED **2026-10-17 08:13:23.285 UTC** after successful phase
`cached-20261017T080610Z-7a43eb6` /twelve native stages and 1,905 verified members.
[E011 receipt](../experiments/E011-cached-grouping-reference/recovery-observed.json)
and [review](../experiments/E011-cached-grouping-reference/review.json) retain the
single MetaBAT2 reference (8.5493%), failed journals and priced uptime (~$0.075,
<$0.105 with reserve). E011's credit observation was DKK1,929.71 Available through
2027-01-12, with delayed/pending usage reserved. **Existing disks' quoted
$31.20/month while stopped and October 21 storage review remain.** No extension;
refresh live coverage/prices/retention before any later cloud work.

**E009 controls remain accepted and unchanged.** [The review](../experiments/E009-competitive-benchmark/controls-review.json)
binds all four completed controls, full DNA/sample axes and shutdown. Learned
versus raw ten-depth weighted R95 is 5.3911% versus 4.5765%; bacterial neighbor
agreement instead falls 68.63→67.05%, while primary restricted grouping recall
rises 18.48→37.61%. This supports addressing representation and grouping together,
without isolating either as the sole cause. Confirmed unique bacterial source
availability is 18.5321% of the full provided reference denominator; the 3.3034%
N-quarantine and lineage/length limitations remain. No feature-family conclusion.

The preceding E009 review and the later completed E010 phase both independently
verify TERMINATED; the reviewed E011 stop above is the current observation.
The separate $2 control phase cost ~$0.479 compute/IP plus ~$0.0542 export and small
operations; it is not a budget for the upgrade. Existing 30/300-GiB disks remain
~$31.20/month while stopped; retention review **October 21**, no extension. Any
later cloud work needs fresh credits/prices and explicit execution scope. Further
external runs, including CompleteBin, remain deferred; E011 owns the one completed
MetaBAT reference. [D013](decisions/D013-first-comparative-benchmark.md)
retains the experiment's value-of-information rationale and historical decisions.

The data-only DAG at **5fec4e1d1700c64c4bdd9945bad4e116ade73c57 failed in its final
truth parser** (`CIGAR/endpoints/block length disagree`). Ten minimap2 invocations
exited 0; the retained first failing row has 2,948 CIGAR columns, PAF block 2,947
and `nn:i:1`, consistent with minimap2 2.30 excluding ambiguous bases from its block
count. This is an adapter failure, not a biological result or a reason to repeat
native alignment. The watchdog correctly observed the failed driver and stopped
the VM at **2026-10-15 11:32 Copenhagen**, independently verified in GCP.

**Accepted reusable feature data:** the complete sample-0 assembly, **145,702
contigs /231,678,157 bp** (89,041 >=500 bp); all ten full read samples
**0,2,3,4,6,9,10,11,14,17**, coordinate-sorted/indexed BAMs and measured depths.
Independent byte/header/axis review passes all **1,457,020 matrix cells**, retaining
13 all-zero rows and all short DNA. The closed combined matrix inside the failed
final stage has an explicit separate acceptance receipt; its parent stage remains
unsealed. [Actual phase/review receipt](../experiments/E009-competitive-benchmark/gcp-data-observed.json)
owns bindings, verification scope, costs, private archive and stop proof.

The completed read/source audit proves identical full **33,267,026 mate-ID sets**
and exact source joins. [Population review](../experiments/E009-competitive-benchmark/truth-population-review.json):
309 positive simulator genomes, **156 bacterial /0 archaeal /133 viral /11
eukaryotic /9 separately simulated plasmids**. Two taxonomy joins use exact taxon
rows without a provider genome ID; 110 preserve synthetic strain identifiers.
All nine permuted files are ten exact circular rotations of separately simulated
`pASV` plasmids. Their filename host IDs and `HOST` relationships do not merge them
with host genomes. Two zero-origin source files and 1,280 unobserved replicons stay
in the competitive universe. No rounded profile percentage determines presence.

**Fresh conservative supplied-reference truth v2 is admitted.** The separate
[admission](../experiments/E009-competitive-benchmark/truth-v2-admission.json) binds
all 300,499 retained native PAF rows, actual simulator genome IDs, separate pASV/HOST,
exact circular coordinates and 156 primary targets /554,661,890 full provided bp.
All 7,688 competitive aliases become 7,607 canonical records; no non-target,
zero-origin file or unobserved reference is discarded. Thresholds remain .99/200 bp
and .95 attribution. Qualifying `nn>0` alignments quarantine their whole query span
globally: **7,653,205 bp /3.3034%** remains unknown rather than falsely supported.
This conservative limit is fixed before any binner outcome. Every contig's DNA
accounting passes; an independent raw-PAF oracle agrees on all 348 nn/circular
queries plus 128 fixed SHA256-selected queries. The original failed DAG stays failed.
No new aligner, data replay, VM wake, fit or score was needed. This is provided-
reference alignment truth, not MAG quality or independent-genome/pretraining proof.
The new [retained evidence](../experiments/E009-competitive-benchmark/truth-v2-retained-evidence.json)
is a **5,218,978-byte local archive**, 112 regular members /76,654,870 logical bytes;
all 111 non-inventory hashes pass. The later control-phase credit gate passed and
its private cloud upload/readback now verifies; the original input archive is also
privately backed up. The truth derivation itself used no VM compute.

The [diagnostic controls](../experiments/E009-competitive-benchmark/diagnostic-controls-plan.json)
kept dev3 source **5e54538d1799e8d2538621729400f33fbaf017b9**, seed 11, 20 epochs
and fixed grouping. Their separate **$2** authorization, fresh Linux setup and
assembly-scale execution are now complete, within the four-hour phase and
4.25-hour provider STOP. [The reviewed result](../experiments/E009-competitive-benchmark/controls-review.json)
owns actual affordability and diagnostics. No further fit is authorized. External
tools remain deferred; D015 now recommends an integrated prototype with selective
ablations, followed by confirmation on prospectively chosen additional data.

The bounded review reused the existing VM/disks with a **one-hour provider STOP**,
without provisioning/resizing or DAG/fit execution. Its stop and priced uptime are
in the receipt. Keep the **$20 data-only/seven-day envelope**, original cumulative
24-hour data clock and 25-GiB reserve. Measured production peak filesystem use was
**170.66 GiB**, minimum sampled free **124.52 GiB**. The existing 300-GiB work disk
cannot be shrunk in place. Stopped boot/work disks remain **$31.20/month gross**;
review retention by **2026-10-21** and credit expiry by 2027-01-10. No storage
migration, deletion, new capacity or retention extension is authorized. Keep the
read-only GitHub key, immutable baseline and old UCloud evidence.

## Direction and completed work

Improve our own deep-learning metagenomic binner toward high performance,
potentially SOTA, while learning through implementation. Usability/reproducibility
remain essential; paper/novelty and strong claims require separate evidence. See
[PROJECT_INTENT](../PROJECT_INTENT.md), [D010](decisions/D010-bounded-e001-and-prototype.md)
and [D011](decisions/D011-first-binner-prototype.md).

**E001 is closed at its approved amended seed-11 scope.** The diagnostic collection
passed checksum and all 297 retained-file checks. All 240 COMEBin candidates,
marker scores, embedding axes and fixed neighborhood/length diagnostics were
inspected directly. [Closure](../experiments/E001-coverage-thinning/closure.md)
owns results and limitations. The original three-seed criterion and H001 remain
unresolved; seeds 23/47 stay deferred. No accepted preprocessing, feature extraction,
training, clustering or collection should be repeated.

Primary R95 C0→CT: MetaBAT2 0.44294→0.19502; VAMB 0.46177→0.48764;
COMEBin 0.83899→0.80255. COMEBin CT has a 0.03862 truth-best candidate-selection
gap; C0 has zero. Learned short-contig neighborhoods remain better on average than
combined raw features, although localized losses exist. These are one-community
single-seed development observations, not a validated intervention.

The required [current literature/benchmark review](evidence/2026-09-30-binner-design-review.md)
and [source audit](evidence/2026-09-30-design-source-audit.json) are completed at the
2026-09-30 cutoff, with depth/access limits explicit. They considered reconstruction,
contrastive, graph, taxonomy, pretrained sequence and efficient neural merging
before the initial compact-VAE recommendation. The owner-requested
[architecture reassessment](evidence/2026-09-30-architecture-reassessment.md)
replaced that recommendation with lightweight contrastive learning and a bounded
frozen-GLM inclusion screen. E003 now resolves the first sequence route below.
Thesis results and full short-contig scope receive explicit weight.

## Accepted prototype evidence

**E002 feasibility and E003's final representation screen are complete and
accepted; do not repeat either inference run.**
[E003](../experiments/E003-representation-screen/README.md) owns the precommitted
protocol, new source/panel hashes, independent retained-output inspection and
actual costs. Sixteen human-associated reference chromosomes supplied 320
nonoverlapping fragments / 945,152 bp, balanced across 500/768/1,000/2,500/10,000 bp.
Native feature axes, masks, chunks, finite arrays, neighbors and all scores passed
inspection; completed-directory Snakemake dry-run schedules nothing.

Frozen GLM has **better sampled-fragment grouping**, but fails the joint keep
criterion: short five-neighbor purity 0.45938 versus raw TNF 0.57396 (−0.11458,
required +0.10). Longer neighbor delta +0.00469 and bp-weighted grouping F1 gain
+0.06863 pass. GLM short grouping F1 0.32558 versus 0.01978 and assigned fraction
0.91146 versus 0.06771 are substantial positive evidence; do not describe TNF as
universally better. All operational ceilings passed: 940.014 s total, sampled
peak RSS 1.436 GB, four-thread budget. Deferral follows the precommitted utility
rule, **not laptop runtime projections**. No trained-composition or whole-MAG
comparison/generalization claim follows; pretraining overlap is not excluded.

**E004's first native learned binner is complete and accepted.**
The installable package provides FASTA/optional explicit mean-depth inputs, our own
25,792-parameter contrastive encoder, fitted transforms, checkpoint inference,
fixed label-blind clustering and complete assignment/bin FASTA exports.
[E004](../experiments/E004-first-binner/README.md) owns source/config/input hashes,
all-stratum scores, independent retained diagnostics and actual resource receipts.
Source/contracts were committed at `7b24a6b` before the single measured run.
Accepted E003 TNF was reused; no E002/E003 inference was repeated. Reload matched
exactly; both export paths preserve all 320 IDs/DNA; raw control matches E003.
Completed-workdir dry-run schedules nothing. Thirteen focused checks and the real
fixture DAG, fatal-input/repeated-invocation/resume checks pass without worker mocks.

Utility is **mixed**, not a whole-MAG claim: bp-weighted grouping F1
0.30801→0.42455 and short F1 0.01978→0.26065, but short-neighbor purity
0.57396→0.42604 and bp-weighted precision 0.53209→0.44150 decline. Learned output:
17 bins, 305 assigned / 15 noise. No constant collapse; retrospective batches have
6.0124% co-genomic negative-ID pairs, a plausible contributor with causation
untested. No truth tuning/retraining or new architecture gate. Coverage has input/
mask tests only, with no biological benefit measured. Native Mac only; no Linux
or assembly-scale throughput/quality validation. Scientific driver 17.797 s,
0.411-GB sampled peak, 1.227 average CPUs under four-thread caps; learning itself
0.595 s / 2.401 CPUs. Startup/serial work dominates, so caps do not imply full use.

**E005's native Linux smoke and v5 GI assembly/depth pilot are complete and
accepted.** [The independent pilot review](../experiments/E005-linux-pilot/README.md#accepted-v5-native-gi-pilot-and-independent-review-2026-10-06)
and [receipt](../experiments/E005-linux-pilot/pilot-observed.json) verify checksum,
all 477 returned-file hashes, exact source/reference/sample axes, native runtime
isolation, masks, 20-epoch seed-11 schedule, exact reload, complete raw/learned DNA
exports, fixed clustering, AMBER and independently recounted confirmed R95.
No accepted scientific stage was repeated. The v4 AMBER inventory gate failure
is preserved; v5 source `67c2615` resolves its lock comparison without a rebuild.

The frozen four-genome GI GSA derivative retains all 5,309 contigs / 12,924,259 bp,
including 1,097 below-500 exclusions / 341,158 bp and 1,353 all-zero-depth rows.
One million pairs each from retained samples 1/4 were mapped to that exact
short-inclusive reference; E001 depth was not reused or zero-filled. Heavy original/
sampled reads and alignments remain on UCloud and are receipt-bound, not rehashed
locally. All two million returned selection IDs and thresholds were inspected.

Confirmed macro R95 raw→learned **0.16731→0.43443**, bp-weighted **0.14329→0.38295**;
≥50%-recovered genomes **0→2**, ≥90% **0→0**. Bins 113→51, eligible noise
3,414→321, bp-weighted assigned-bin purity 0.98049→0.97424. Learned output is still
fragmented. These are useful development **assembled-sequence recovery** results,
not marker-estimated whole-MAG quality, real-assembler performance, independent
generalization, isolated coverage benefit or architecture superiority. E001's
community and 1,332 IDs overlap; no E001/H001/three-seed conclusion changes.

Actual 4-vCPU / 12-GB cost through collection: **495.121 s / 0.550134 allocated
vCPU-hours**, sampled DAG peak 1.785 GB. Sampling accounts for 408.339 of 470.190
DAG seconds at about one CPU; mapper rules average 2.93–3.15 CPUs and native logs
report four threads. Training itself 1.832 s / 3.41 CPUs. Time/RSS limits pass, but the declared serial schedule overlapped training/raw
work and both evaluators. Current future-launcher code removes simultaneous
`--cores`/`--jobs`, sets global RAM and adds explicit serial DAG barriers; actual
Mac scheduling/partial+completed-resume fixtures pass. The tiny Mac legacy
fixture did not reproduce the Linux overlap; no corrected E005 scientific-pilot
rerun is claimed. E006 subsequently validates the generic serial launcher below.
Accepted scientific stages remain valid and are not repeated. No
full-community throughput or linear CPU-scaling claim. Retained attempt inventory
3.297 GB; return copy 32.09 MB. Prior runtimes/read sources/attempts are separate.

**E006's generic-command usability milestone is complete and accepted.**
The installed `dl-binner run` (0.1.0.dev1) packages defaults/DAG and produces both
arms, complete DNA exports and byte-bound label-free accounting. The
[guide](PROTOTYPE.md#run-the-binner) owns user-facing commands/outputs/recovery;
[E006](../experiments/E006-cli-usability/README.md) and its
[receipt](../experiments/E006-cli-usability/observed.json) own evidence/costs.
Source/contracts were committed at `e93132b` before native execution; the final
validated wheel binds `e30023c` source. Scientific `io.py`, `model.py`, clustering
and the seed-11 schedule are unchanged. No accepted E002–E005 science was repeated.

Native Mac wheel checks from outside the checkout pass sequence-only/explicit
depth, all six strata, masks, zeros, exact reload, both exports, empty valid bins,
fresh/partial/completed resume and changed/corrupt/missing/extra artifact refusal.
Nine focused tests and native independent CPU/global-RAM scheduling checks pass.
Fatal worker/orphan cleanup and actual RSS/overall timeout checks validate their
intended failure, not any nonzero exit. Parent/child logs, ten-second heartbeats
and exit receipts persist; messages surface the native cause. CLI/journal formats
can evolve without a compatibility commitment.

The 13-contig / 42,311-bp baseline fixture and four-contig / 2,048-bp final fixture
are software tests, not bin-quality evidence. The new accounting reader agrees
with retained E005 raw/learned counts and depth zeros without inference or AMBER.
Final suite: **59.722 s / 0.348-GB sampled peak**; known supervised QA attempts
including failures: **335.212 s / 0.372458 four-thread wall hours**, local planning
not UCloud charges. Initial pre-monitor failure, setup/build, review/debugging/
idle time are outside that accounting. The suite remains within four threads,
loader zero, 8 GB and three hours. Test failures identified monitor receipt, native
error presentation and unreaped-process cleanup defects; all are retained/repaired.
Disk exhaustion stopped v5 setup. Final v7 is a fresh lexical package prefix with
explicit byte-verified numerical/build dependencies reused read-only from v4;
no old prefix was relocated/upgraded/deleted. Origins/inventories and dependency
tree hashes passed review. This local recipe is not a Linux environment transfer.

**E006's generic-command native CPU/Linux gate is now complete and accepted.**
[Independent retained review](../experiments/E006-cli-usability/README.md#accepted-native-linux-return-and-independent-review-2026-10-06)
and [Linux receipt](../experiments/E006-cli-usability/linux-observed.json) verify
`generic-linux-smoke-y9xix7p9`: checksum/all 462 archive members/447 retained-file
entries, exact inventories/import origins and unchanged dependency byte trees,
serial native stages/independent CPU/global-RAM placement, twenty-epoch seed-11
schedule, exact reload, complete raw/learned DNA, masks/zeros/six strata, partial
resume only remaining six stages and completed resume no native work. All 21
native contracts including intended failures/RSS/timeout/orphan handling pass.
No accepted native or scientific stage was repeated. The packet binds `a8010cb`,
unchanged wheel/source `e30023c`; new Linux prefix owns the package and borrows
persistent E005 dependencies read-only. It is not a standalone portable environment.

Actual declared **4 vCPUs / 12 GB**: **214.793 s / 0.238659 allocated vCPU-hours**
through collection, **0.422-GB sampled stage peak**. Original storage reporting
omitted its inventory and statted an open log; the immutable return has exactly
**2,172,376 uncompressed bytes**, plus a **1,174,633-byte archive copy**. The original
receipt is preserved, with correction and a tested future collector fix in
`bee512a`; no retry is needed. Full new-prefix/cache storage, exact peaks and
owner idle/billing are not measured. Preserve all attempts, linked dependencies
and transfer files. [Operations](../experiments/E006-cli-usability/OPERATIONS.md)
now retains the command as executed provenance: **do not run it again**.

**E007's private-PR readiness milestone is complete and accepted locally.**
[Results/limitations](../experiments/E007-pr-readiness/README.md) and
[byte/resource receipt](../experiments/E007-pr-readiness/observed.json) bind
`4c68b19` source to inspected dev2 wheel/sdist and an equivalent sdist-rebuilt
wheel. Fresh separate Mac prefixes own their dependencies; full inventories,
imports/pools, pip checks and read-only old-runtime/cache bytes pass. All eleven
scientific/generic package files match E006; only version/build/readme metadata
changes. Accepted dev1/E002–E006 work remains retained, without replay.

Ordinary `tests/product/` is now independent of ignored research inputs/helpers.
Four-thread clean-snapshot and two-thread physically outside-repository suites
each pass 11 tests/18 named native cases without skips/mocks: all six strata,
masks/zeros/reasons, exact reload, both complete exports, strict partial/full
resume, corruption/change refusal, intended failures, orphan cleanup, heartbeats
and actual CPU/global-RAM placement. Fixture: 13 generated contigs / 42,311 bp,
software evidence only. [Standalone install](INSTALLATION.md) and
[usage](PROTOTYPE.md#private-pr-readiness-milestone) state limits and frozen settings.

Known serial integration clocks including two repaired packaging failures and
artifact preflight total **712.558 s / 0.742910 local thread-budget wall hours**,
under four threads/loader zero/8 GB/three hours. Successful full setup/check attempt
331.511 s; sampled stage peak **0.561 GB**. E007 retains 2.765 GB including all
failed/new prefixes and evidence, plus a 1.465-MB physical outside test copy.
Resource sampling is approximate; source preparation/acquisition/review/idle
are separate, and these are not UCloud costs. No accepted demonstration was
repeated and no architecture change occurred.

**E008's product changes and native Linux CI are accepted; private PR #1 is merged.**
[D012](decisions/D012-product-execution-and-usability.md) implements positive
uncapped CPU choices, optional RAM/time safeguards and a built-in serial dispatcher
requiring one CPU environment. Scientific byte hashes/defaults/results remain
unchanged. GPU/Conda are future goals only; shared people/agent usability is durable
intent. [E008](../experiments/E008-product-execution/README.md) owns source/build
identities, tests and real CI; the initial Mac/native Linux suites passed 12 tests/
18 cases. A reproduced platform timer overflow is repaired with native regression;
post-fix local tests pass 13 tests/19 cases. The independently inspected
[post-fix Linux receipt](../experiments/E008-product-execution/linux-timer-repair-observed.json)
accepts all 13 tests/19 cases, complete exports, exact reload, strict resume,
intended limits/failures/cleanup and native large optional safeguards. Linux
product peak 0.575 GB, 36.198 s; job wall 128 s, not exact billing. Final-head
checks are refreshed after record-only pushes. No accepted science or UCloud
work was repeated.

**Private PR #1 was merged on 2026-10-07 under explicit owner authorization.**
[Merge receipt](../experiments/E008-product-execution/merge-observed.json) binds
head `ecf6ab822df741c6f7bb092826957b6ffc4e8771` to normal merge commit
`5bc824a9bf4b1ca4562acda10735a3fc6b54dc3d`; its two parents preserve the prior
main and all accepted source commits. Final-head Linux CI passed 13 tests/19
native cases (38.803 s / 0.574-GB sampled product peak); docs checks pass.
No returned independent review or approval is claimed: the requested bot did not
respond, no reviewer was required and no actionable finding/unresolved thread
remained. The owner's later merge authorization supersedes the preparation-task
stop. Repository remains private, with no release/tag/package publication.

**E009 v10/v14 tiny native evidence is accepted; external community fits remain unrun.**
[E009](../experiments/E009-competitive-benchmark/README.md) owns the chronological
attempts and limitations. V10 accepts SemiBin/MetaCAT/CompleteBin, eight-thread
Linux utility/assembly/mapping/depth/competitive truth/AMBER contracts, source
acquisition/catalog and scoped immutable identities. V14 repairs only independent
SCGBinner and complete CheckM/COMEBin paths; all other stages remain unscheduled.
No old prefix/source/chunk or scientific output was modified/replayed.

Official sample-0 contigs/GSA share the 665,738-record /422,673,293-bp DNA multiset
and are reference-coordinate reconstructions, not a traceable de novo assembly.
The full released source catalog has 2,078 files /65,571 records /10,251,869,096 bp;
exact accession/full-replicon development comparisons found no match, with near/
pretraining independence unresolved. Its inaccessible UCloud archive has an
accepted SHA for new-host reacquisition, not a GCP acquisition receipt.

The old mandatory five-tool shortlist is superseded by D013/D015. All external
binners remain deferred, including CompleteBin, COMEBin, SCGBinner, SemiBin2,
MetaCAT, DCVBin and LorBin. Their source/runtime observations are retained, not
next-fit instructions. E010 integrates marker refinement into our next candidate;
standalone fixed-dev3 marker splitting is optional. A whole-tool or integrated
bundle win cannot identify the responsible component.

Current input/resource amendment is one sample-0 assembly with ten cross-subject
depth sources and unchanged raw/learned/sequence-only controls. Old two-depth
700-hour UCloud budgets/commands are [history](history/E009_UCLOUD_OPERATIONS.md),
not current entitlements. The data-only scope excluded fits; the later four
unchanged controls ran under a separate $2 approval. The separately approved E010 candidate
has another separate scope.

The future learned-TNF/frozen-GLM-head/hybrid study is planned and unrun; frozen
GLM evidence remains accepted and deferred, not globally rejected. Reuse the
completed review/source audit and accepted E001–E008 science. No new architecture
or release gate, inferred whole-MAG quality, unseen-genome claim, E001 rerun,
VAE curriculum, full-GLM training or automatic comparison campaign follows.
The configurable 500-bp default is a prototype choice, not a product restriction.

## Resources and continuity

COMEBin successful conditions used 39.6462 allocated core-hours; the known recovery
sequence lower bound is 58.1075. MetaBAT2/VAMB pair: 0.76946. The new collection
adds 0.002224 (1 vCPU / 4 GB, 8.0065 driver seconds). These are partial accounting,
not exact billing or a remaining-balance estimate. Successful COMEBin condition
files total 11.313 GB; the diagnostic archive is an additional 235.13 MB copy.
Preserve accepted/irreplaceable evidence and old UCloud files. For future obsolete
failures, retain compact diagnostics/provenance before pruning regenerable bulk
under the new storage policy; no existing files are deleted in phase 1.

E003 retains 98 local files / 41.34 MB at acceptance, with a committed hash
inventory; no extra model/environment copy. Its 1.04446 four-thread wall hours
are local budget accounting, not UCloud charges. Sampled CPU/RSS receipts own
interpretation because local extended-benchmark CPU/RAM fields are incomplete.
Source acquisition/setup and analysis are outside the scientific driver clock;
local retained files are not a remote backup.

E004 retains 93 run files / 2.94 MB, plus its isolated environment, package wheel
and setup/fixture logs. Actual four-thread scientific wall budget is 0.0197744
hours, not UCloud charges; setup/tests/review excluded. Keep all artifacts and
accepted E001/E002/E003 snapshots. The receipt-helper path repair affects only
post-run collection; native scientific source/functions remain frozen.

UCloud was CPU-only and owner-operated; it is now inaccessible. Recorded paths
below remain historical dependencies, not remotely available runtimes. E001's persistent prefixes stay under
`e001-gate0/envs/` per [D006](decisions/D006-environment-ownership.md); E005 owns
separate new CPU/workflow prefixes under its own root and read-only reuses E001's
accepted mapping/AMBER prefixes. E005 v5 now checks the complete AMBER distribution
inventory against E001's hash-identified clean-prefix review, not only `pip freeze`.
Frozen E001 source/configuration and raw observed records remain unchanged.

Historical first implementation branch: `dev4-coherent-prototype`, renamed from `codex/coherent-prototype`
without rewriting commits, created from updated main after the
owner-authorized normal [PR #2 merge](https://github.com/Rasmus-allesoee/dl_binner/pull/2).
Merge `5bd59d774306f586c22b23a2f6ee36d64947d052` preserves dev3 main
`5e54538d1799e8d2538621729400f33fbaf017b9` and benchmark head
`bd902f4721aa780338fe961feba4ed15e4d96141` as its parents. Linux dev3 product CI
and local E009 contracts passed; local technical review found no actionable
findings. The requested review bot did not respond; no independent approval is
claimed. Main contains the accepted evidence; implementation stays on the new
research branch for review, with no merge/release/visibility change implied.
`agent_context/` remains an ignored inbox. Before public publication, review
licensing and historical source packaging per [D001](decisions/D001-research-record.md).

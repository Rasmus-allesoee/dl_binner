# E037 inspection: failed taxonomy compilation, recovery not assessed

**November 15, 2026.** Phase `recover-20261114T162148Z-08e7305` failed before
community classification or training. There is no new R95, T90, geometry,
refinement or per-bin quality result. E035's biological KEEP/MODIFY/ABANDON rule
is **not applied**. The [review record](comparison-review.json) preserves unavailable
values as null rather than zero. This does not reject taxonomy or establish that
another architecture would perform better.

## Verified execution and delivery

GCP independently reports the original stop at **November 15, 07:57:45.250
Copenhagen**. Systemd records `oom-kill`, a killed main process with `TERM`, and
no successful numeric exit. The guest RUNNING pointer at `full-reference-build`
was stale. The delivered watcher matches the original boot and PID birth/command
identity; it requested shutdown after the disappearance grace. Shutdown was safe,
but the scientific parent died before ordinary collection and after-checks.

Nine actual current setup/acquisition exits are zero. Installation and the three
previous 20-epoch engineering fits were verified reuse, not reruns. The complete
42-distribution Python 3.10.15 runtime, native version/library and 571 historical
source members verify. The original scientific wheel, defaults, all 542 E035
source members, accepted inputs and failed journals remain preserved. Original
post-run input checks, complete classifier/view/schedule admission, 31 scientific
closures and final output contracts are unavailable for this failed attempt.

A fresh financial assessment admitted a collection-only wake. It used the same
VM/disk, mounted the task read-only, with tested fresh boot/process shutdown and
an independent 45-minute STOP. It ran no workflow, classifier, model or evaluator.
Allocation was **264.446 seconds**; independent final shutdown was **November 15,
21:12:42.366 Copenhagen**. Collection success does not change original science
failure. See [independent receipts](completed-observed.json).

The **89,071,120-byte** private return matches its exact generation, SHA256, MD5
and CRC32C. Every **1,485 physical member**, with zero aliases, independently
verifies; the earlier controlled failure remains separately preserved. Native
closed logs, reference inventories, source snapshots and later watcher delivery
are retained. The filesystem size inventory covers accessible paths; reserved
ext4 `lost+found` was unreadable to the collector and is explicitly disclosed in
the diagnostic log. No contents of that directory are claimed inspected.

## What passed and what failed

| Boundary | Verified result |
| --- | --- |
| Full public source | 71,733,563,809 bytes; publisher MD5 passed; SHA256 `7ce030dde1387d0625b2858ee2b86610cfb52cdf05634b8c045701c3f93949cf` |
| Source conversion | 113,104 unique reference genomes/members; 333,384,550 proteins; all accession joins checked against original R220 taxonomy |
| Converted FASTA | 110,163,209,652 bytes, checksum-bound before the declared lifecycle release |
| Native protein database | `createdb` exit 0, 3,596.567 seconds; all eight created members bound and native index count checked |
| Taxonomy hierarchy | Native log completed the 146,380-node hierarchy load |
| Protein-to-taxonomy join | Kernel killed `awk` PID 26653 at 50,070,920 KiB anonymous RSS under the 52 GB service cgroup |
| Remaining classifier, learning and construction | Not started/admitted; no community output to score |

The reference-source and native createdb proofs are useful passed setup. Their
actual bulk bytes must be fully rehashed before future reuse; this inspection
does not turn an incomplete classifier database into an admitted one. The compact
return preserves full member/metadata identities, not the approximately 134 GiB
working cache. No benchmark origin/taxonomy label entered these reference joins.

## Fundamental cause and exact repair

The pinned [MMseqs2 taxonomy script](https://github.com/soedinglab/MMseqs2/blob/8cc5ce367b5638c4306c2d7cfc652dd099a4643f/data/workflow/createtaxdb.sh)
materializes the protein mapping in an associative array for mode 0. Its key
population here is 333 million proteins, although there are only 113 thousand
reference genomes. This explains the otherwise modest converter memory followed
by a rapid increase during taxonomy mapping. The kernel identifies that exact
process. The streaming converter did not bound this nested join's memory.

The script creates the destination before the join finishes and later tests
existence. The retained `target_mapping` is **zero bytes**. A naive native resume
can therefore skip the unfinished join. Existence or a later CLI exit alone is
insufficient; never consume that partial or overwrite the failed attempt.

The frozen converter's opaque IDs and shuffle-disabled native lookup share an
order. The [prepared operational helper](../../scripts/e037_ordered_taxonomy_mapping.py)
checks every ID/key/source field, input byte digest and full row count while
joining those streams. It publishes a complete output atomically into a fresh
namespace. This preserves the original mapping semantics with bounded row memory;
it changes no reference, sequence, hierarchy, classifier flag, threshold or model.
An unexpected full-input order remains a refusal, not permission to weaken checks.

Real local checks reproduce the reference join and, with the unchanged pinned
native command, yield byte-identical complete tiny database files. Malformed,
reordered, duplicate, truncated, oversized, foreign-source, wrong-checksum,
wrong-count and existing-empty-output cases refuse without publishing a ready
mapping. A generated one-million-row run took **2.578 seconds** and **22.94 MB
process peak RSS**; temporary generated tables were removed after proof. The
twice-linear projection is about **28.7 minutes** for the full row count. That is
a Mac planning estimate, not Linux full-bank qualification or community runtime.

Do not simply flip taxonomy mapping mode: the retained flattened database has
one source-file entry. MMseqs2's [GTDB source-mode route](https://github.com/soedinglab/MMseqs2/blob/8cc5ce367b5638c4306c2d7cfc652dd099a4643f/data/workflow/databases.sh)
uses genome-level source metadata. Reconstructing that metadata could also reduce
memory, but is a larger provenance change than this verified ordered join.
More RAM retains the full hash-table scaling; changing reference release/subsets
would change the experiment. Neither is justified as the first repair.

The service also needs an actual child-OOM survival test before renewed release.
Systemd terminated the scientific parent after the child OOM, so normal exception
collection could not run. Preserve the 52 GB resource limit while making failure
collection survive a child failure; do not hide the problem by increasing RAM.

## Cost and resource disposition

[Measured allocation and storage](completed-cost.json) price all three attempts:
**54,183.345 seconds / 15.0509 hours**, approximately **$5.5177 CPU/RAM/IP upper**.
Sampled/process CPU is separate; systemd reports 6 h 13 min 6.899 s CPU for the
failed main service. Sampled tree RSS reached 51.88 GB. Task storage peaked at
**236.61 GiB** in the retained history; 512 GiB was sufficient and 750 GiB is not
supported by this observed need. Future classification/cache peaks remain unmeasured.

The current incremental upper, including task duration and bounded export/operation
allowances, is about **$7.71** at the recorded snapshot. With no further compute,
retaining the cache to the original active deadline gives about **$16.40** complete
upper, within original $50. These are attribution estimates, not an invoice or
the Welcome-credit delta. Fresh credit is DKK 1,509.01 Available / 76%, January 12
expiry; delayed displayed November gross/savings/net is DKK 205/205/0. Retain $35
for delayed usage. The free Billing API quota repair incurred no service fee.

The VM is independently **TERMINATED**, restored to original **e2-standard-8**
and exact saved scheduling. Original 30/300 GiB disk identities remain attached
and unchanged. The **512 GiB task disk is detached and retained**, at about
**$1.70/day**, because it is the only copy of the passed protein database and
source maps needed for an imminent verified-reuse repair. It is not disposable
yet; deletion would repeat approximately 14 hours of setup and consume the common
clock. [The preservation decision](completed-observed.json) is explicit, with no
new resource or retention extension. Originals/older archives remain about
$1.09/day under separate approval.

Local free space briefly fell to about 7.77 GiB as system storage changed. Review
work paused for [verified cleanup](local-storage-cleanup.json): remove the
GCS-verified downloaded archive copy and an old lossless transfer gzip only after
streamed equality to the preserved admitted FASTA; replace three duplicate cached
libraries with tested APFS copy-on-write clones. About 2 GB of physical storage
was recovered without changing library bytes or deleting DNA/truth/evidence.
Future writes to each clone remain independent. The 8 GiB reserve was restored;
no fit or score was running during the excursion.

## Strongest next decision

Complete the unchanged taxonomy candidate through the exact bounded-memory
compiler and renewed full native gates. This recovers a coherent, source-supported
information test whose quality is still unknown. Another loss/selector grid,
larger backbone or reduced reference would not explain this admission failure.
Keep all strong E023/E031/E032/E036/MetaBAT comparators unchanged and apply the
original joint biological criteria only after valid three-mode outputs exist.

Fresh Linux helper/order/whole-byte/row checks, failed-partial refusal, OOM-surviving
collection, source/runtime and complete remaining schedule are still required.
Do not rerun acquisition, conversion, createdb or accepted fits. The original
scientific deadline is **November 17, 16:28:48.532 Copenhagen**, provider upper
**16:43:48.532**. Active retention remains **November 21 at 00:00 Copenhagen**,
with approved new-return automatic tail November 28. The [next prompt](OPERATIONS.md#exact-following-prompt)
does not renew any clock or authorize another scientific treatment.

Full Oral GLM still requires batching/full-bank and complete teacher/proposal/
student admission; Q006 standalone candidate-selection optimality remains open.
Skin remains unscored: 610 targets, 314 exact Oral matches, with near-overlap,
genome/replicon/molecule/taxonomy, unique-versus-origin truth, measured-depth,
prospective protocol/cost/retention dependencies. Broader real-assembly physical-
link evidence also remains separate. No confirmation data was acquired or scored.

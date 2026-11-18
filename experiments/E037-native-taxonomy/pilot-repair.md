# E037 full-reference pilot memory repair — November 18

## Verified failure and accepted independent work

[Closed inspection](pilot-failed-observed.json) verifies GCP TERMINATED, parent
exit 1, matching watchdog stop and every archive member/alias/global union for
`compiler-20261118T145929Z-35439f0`. All **692 physical members**, zero aliases,
and **590 executed source members** match their checksum/Git bindings. Collection,
upload/readback and parent terminal delivery pass. The archive is 34,814,190 bytes,
SHA256 `03dd6d0f137c331a7192f0096338ce3d484f5978a73f5391e63cb8cf4eba8bc2`.

The complete **333,384,550-row** ordered compiler, both full input hashes, native
createtaxdb exit 0 and final native-member/manifest closure passed. Compiler outer
time was 2,136.96 seconds / 171.63 MB sampled tree RSS. The complete 146,381-node
synthetic hierarchy/loss/Adam/reload probe also passed, mean update 0.33805 seconds.
Its inherited `platform` text is historical; the actual Linux command/exit/source
receipt establishes where it ran. Preserve both independently passed targets and
all older failed mappings, source freezes and journals.

The first E009 full-reference pilot failed in native taxonomy after 19.93 seconds;
its outer 444.35 seconds includes full reference hashing/query preparation.
Native createdb and ORF extraction passed, with **473,317 amino-acid ORFs** in the
16,384-parent pilot. The ORF-filter prefilter refused its memory plan. Oral pilot,
full classification, actual annotation/crop caches, all 31 community dispatches,
adapter training and recovery diagnostics **did not run**. Original-input and
both restore after-checks pass. Biological disposition is **NOT_ASSESSED**, not a
zero score or failure of taxonomy learning. No new quality claim is possible.

## Pinned source diagnosis

Audit uses official MMseqs2 commit
`8cc5ce367b5638c4306c2d7cfc652dd099a4643f`, matching the executed binary/version.
The exact native message reports inability to fit into 8G despite the command's
16G setting. This is a native planner refusal, not a new kernel OOM.

[Util::computeMemory](https://github.com/soedinglab/MMseqs2/blob/8cc5ce367b5638c4306c2d7cfc652dd099a4643f/src/commons/Util.cpp#L584)
subtracts already resident MemoryTracker allocations from the specified allowance.
[DBReader's index](https://github.com/soedinglab/MMseqs2/blob/8cc5ce367b5638c4306c2d7cfc652dd099a4643f/src/commons/DBReader.h)
is 24 bytes per entry under the native LP64 layout: 333,384,550 entries require
8,001,229,200 bytes. This explains most of the initial subtraction.
[Prefiltering's estimator](https://github.com/soedinglab/MMseqs2/blob/8cc5ce367b5638c4306c2d7cfc652dd099a4643f/src/prefiltering/Prefiltering.cpp#L1067)
also retains unsplit background and reader terms of 22 + 28 bytes per target,
or **16,669,227,500 bytes** before its variable index/matrix terms. Splitting
cannot fit those fixed terms inside the remaining approximately 8 GiB.
The taxonomy workflow does not halve the option; its ORF-filter prefilter inherits
it. This is a reference-scale planning mistake in our resource configuration.

## Prospective correction and unchanged science

Change only operational `--split-memory-limit 16G` to **40G** for the failed pilot
and later full classification. Keep the existing 64 GiB VM, **52 GB** process-tree
guard/service MemoryMax and four threads. The 40 GiB requested allowance is
42.95 GB, leaving approximately 9.05 GB below the service limit. Native automatic
split/k choices can depend on that value: tiny equality does not prove full-scale
invariance. No earlier successful full-corpus classifier is overwritten.

All references, ORF extraction/filtering, identity/search/LCA/vote options,
classifier binary, installed wheel/source, E035 confidence/hierarchy/loss policy,
E031 teacher/proposal ancestry/seed/schedule and E032 construction remain fixed.
No new threshold, subset, truth routing, taxon selection or reference population
is admitted. No accepted fit, compiler, conversion, acquisition or protein build
is repeated. The original biological criteria remain unchanged.

[Exact reuse lock](pilot-reuse-lock.json) binds the complete closed database,
compiler/probe exits and E009 query/sample metadata. Rehash every retained native
member, mapping and source join, then hard-link into a fresh canonical directory
on the same mount. Reuse the hierarchy probe without re-executing its updates.
For the passed pilot createdb, verify exact source-blind sample/FASTA bytes, read
the actual queryDB back through the pinned serial convert2fasta command, compare
complete header/order/DNA semantics and bind all eight members before reuse.
Do not consume failed unsealed taxonomy internals. Missing/corrupt prerequisites
refuse without recopy/reinstall/rebuild fallback.

## Prospective full-run forecast

Keep both full-reference pilots and the complete remaining-schedule gate before
full classification. The old whole-wall × bp formula scales a large target-only
index build by query population. The pinned
[getIndexTable timer](https://github.com/soedinglab/MMseqs2/blob/8cc5ce367b5638c4306c2d7cfc652dd099a4643f/src/prefiltering/Prefiltering.cpp#L514)
exclusively measures target-sequence index construction for the fixed corpus and
split. Prospectively use **2 × (sum of its measured serial target-only times +
all remaining wall time × max(1, full/pilot bp, full/pilot parent rows))**.
Keep a 30-second floor on remaining time. Preserve the original whole-wall/bp
projection beside it. Every unseparated overhead still scales; missing timers
invent no fixed credit; malformed/overlapping timers refuse. Query ORF density
and native data dependence remain forecasting uncertainty, not measured speed.
No change to the actual post-classification cache/fit/return admission is made.

## Engineering and continuation boundaries

Actual local 40G tiny classification reproduces original 16G raw/completed TSVs
and every normalized annotation array. Real queryDB reader/member hard-links,
malformed DNA/header/byte refusals, exact single-option change and context restore,
timer accounting and complete producer-schema checks pass. An initial local
readback used unsupported `--threads`; that failed journal is retained, and the
serial converter was repaired without repeating the passed tiny classification.
Linux repeats only the new resource/readback gate. It then performs the full
rehash/reuse admission and one fresh repaired failed native pilot. Local tiny
success is not full-reference memory, throughput or biological admission.

The [closed cost and fresh coverage](pilot-cost.json) support the same $60
all-attempt ceiling, approximately **$53.45** complete upper. Welcome credit is
DKK 1,456.54 Available, January 12 expiry, scoped to eligible usage; displayed
November gross/savings/net are DKK 257/257/0 with delay. Reserve $35 for pending
usage and $10 for original preservation; about $112 remains after those and the
entire $60 ceiling. No real money. The failed phase's allocated CPU/RAM/IP costs
about **$0.303**; 35.42 MB inspection export upper is about **$0.004**. These are
allocation/SKU estimates, not invoices or credit deltas. Task disk remains about
$1.70/day and originals/old archives about $1.09/day while stopped.

Keep the same November 18 common clock; science deadline November 21 at
15:38:23.720 Copenhagen and provider upper 15:53:23.720. A fresh stopped-VM
remaining-duration STOP plus boot/PID/start/command watcher must pass before
release. No resource or retention increase. November 26 active review / December
3 automatic tail remain. The 512 GiB disk contains the only complete required
cache; preserve it until useful output/preservation review permits release.

The strongest next recovery decision is to complete this unchanged conditional
taxonomy comparison after the corrected native gate passes, rather than infer a
new architecture from infrastructure failures. Q006, Oral GLM and independent
skin/real-assembly confirmation remain separate and unacquired/unrun here.

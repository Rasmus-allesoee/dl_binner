# Separate recovery comparisons

## Native SemiBin2 E009 reference

Use released SemiBin2 **2.6.1**, tag commit
`bfce0e6000795bca61e442431e332928d6dae4df`. Lock the official
`semibin-2.6.1-py3-none-any.whl` (37,726,923 B, SHA256
`b6b31a2ab2609209a2b2886c405490487fb054ef60076578f92b48dc8df70dd8`)
or prospectively admit the equivalent Bioconda 2.6.1 build. Use an independent
Linux CPU Python >=3.11 environment. PyPI metadata requires Torch >=2.4 and
Pandas >=3, so the E031 Python 3.10/Torch 2.2.2 base does not meet it. Freeze
the chosen Linux closure, including CPU wheel, bedtools, samtools and
hmmsearch before a fit. The release's default ORF backend is fast-naive.
Use the actual native check-install, help, and tiny sorted-BAM coverage,
training, pre/final and FASTA-inventory contracts to admit runtime and storage.

The [prepared native input/argv reader](../../scripts/e039_semibin.py) binds
the exact E009 assembly and ordered ten native coordinate-sorted BAMs,
41,105,302,048 B. The BAMs share the all-contig reference, native filter and
mapping provenance. A separate fit needs actual sorted-header, EOF, whole SHA256
and full-decoding checks. Use same-disk read-only BAMs. Preserve the native
automatically resolved contig cutoff, min bin criteria and actual no-bin
populations. The low-sample/variance branch is a different implementation.
Here the short-read self-supervised single-assembly command uses the supported
multisample BAM route. It derives per-contig and split-half abundance with
`bedtools genomecov -bga` and 75 bp edge exclusion in the inspected release.
Keep the two native FASTA export sets, full assignments and reusable training/
coverage metadata. Quantify its whole-tool result using the full E009 truth,
same assembly-conditional/reference denominators and numerical quality tiers.
Interpret its native eligibility separately from E039's common learner arm.

Planning bounds on the same E2 are a 4-hour allocation including environment
qualification, complete BAM hashing/streaming, fit, delivery and no idle linger.
Use up to 4 workers with nested pools limited, 26 GB sampled RSS after native
probe, 25 GiB reserve and a 20 GiB scratch allowance on the attached task disk.
The BAMs stay in place. Budget up to 1 GiB compressed return, plus complete
binding and compact coverage/input manifests. At $0.3666/hour, four hours costs
$1.47 and a 4.25-hour STOP costs $1.56. Add up to $0.12 export, less than $0.01
archive storage and $0.50 operation/transport reserve. Plan a separate **$3**
credit-only ceiling and refresh runtime/headroom/credits. Runtime remains a
budget forecast until the native environment and BAM pilot pass. Alignments,
decoders and result FASTAs do not need a new disk if current headroom remains.

Sources: [tagged release](https://github.com/BigDataBiology/SemiBin/releases/tag/v2.6.1),
[PyPI release](https://pypi.org/project/SemiBin/2.6.1/),
[native command](https://semibin.readthedocs.io/en/latest/subcommands/#single_easy_bin),
[pinned coverage implementation](https://github.com/BigDataBiology/SemiBin/blob/bfce0e6000795bca61e442431e332928d6dae4df/SemiBin/generate_coverage.py),
[pinned construction implementation](https://github.com/BigDataBiology/SemiBin/blob/bfce0e6000795bca61e442431e332928d6dae4df/SemiBin/cluster.py).

## Oral indexed taxonomy transfer

E038 gained 0.1570 percentage points and one fragmented T90 target over
matched E032. The stronger anchor and practical-transfer checks still fail
under the original protocol. That preserves a measured small gain on E009,
with the indexed annotations and adapter retained. Transfer to Oral remains
unmeasured. The E009 result alone cannot settle utility elsewhere, especially
where the classifier's reference coverage and proportion of closely related
bacteria differ. TaxVAMB reports different results by classifier/database and
community, with Taxometer-propagated calls and a different model. Those results
support investigating transfer and reliability. They do not predict the effect
of the E038 conditioning adapter. [TaxVAMB primary study](https://doi.org/10.1038/s41587-026-03098-0),
[E038 results](../E038-indexed-taxonomy/completed-review.md).

**Keep this a concrete second comparison before deciding whether to release
the index disk.** First qualify the full-shape Oral query/back-end cost on
the retained Metabuli 1.1.1 index. If it fits, compare one unchanged E038
taxonomy adapter using the exact existing E031 Oral ten-depth/no-GLM learner
and E032 construction against the admitted E032 Oral no-taxonomy result.
Keep label confidence, true crop views, hyperparameters and all no-call DNA.
Use the available Oral provided-origin oracle with known-shared sensitivity.
This comparison answers Oral transfer for that information mode. Cross-dataset
frequencies of calls, overlap and gains cannot isolate a site effect because
the E009 main mode has GLM and Oral lacks a bank.

Oral has 1,286,547 rows, 1,669,981,123 bp and 508,763 eligible parents.
E009 has 145,702 rows, 231,678,157 bp and 89,041 eligible parents. Scaling the
585.77 s measured E009 classification by bp or by query count gives **70–86
minutes** of native classification. This is a first scenario, not an Oral
benchmark. Native batch packing and k-mer matches can change it. Rehash and
normalization were another 12.7 minutes on E009. Allow 2.5–3 hours for complete
Oral annotation, up to 3 hours for native view/adapter/graph stages pending an
actual update probe, and explicit guard time for E032 discovery and grouping.
The exact fallback can scale quadratically in eligible parents. The Oral:E009
eligible ratio is 5.71, or 32.65 squared. If the observed E009 backend is
dominated by exact retrieval, it can cost several hours on Oral even when
classification is fast. Allow a **12-hour exploratory schedule** plus 15
minutes STOP and **at most $7 incremental** as a first price case, subject to
new exact native shape, complete schedule and credit admission. That allocation
is about $4.49 CPU/RAM/IP, plus up to $0.48 export for 4 GiB, around $0.04 at
the current archive/tail interval and $1 operations reserve. It reuses the
existing index and disks. Include retained storage costs separately, and refuse
a full run if measured view/back-end size, memory, delivery or the November 26
review does not fit. Do not reacquire the database.

Prefer completing E039 before starting this separately supervised loop. E039
isolates a known bottleneck in bin assignment with fixed learning. An Oral
taxonomy arm changes the embeddings and neighbors and could not explain the
E039 effect. The classification-only runtime does not price that arm. Reserve
the classifier's complete raw and normalized outputs if transfer proceeds so
further options can reuse them. If paths are adequately supported and recurrent
high-confidence broad-lineage disagreement predicts mixed bins, one cheaper
follow-up would treat incompatible broad labels as negative evidence during
reassignment. Same genus supplies insufficient evidence to join genomes. This
would be a distinct validation of how to use the calls. Reference upgrades,
rank thresholds and new classifier/adapter grids should await that diagnosis.
Oral taxonomy, E039 performance and SemiBin2 are three separate outcomes.

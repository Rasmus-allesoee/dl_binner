# E037 taxonomy efficiency review, November 19

## Verified stop and scope

The completed E009 pilot is sufficient to reject the current classifier configuration for a routine 12–15 hour binning workflow. Its own frozen full-classification estimate exceeded the remaining common clock before adding Oral or any downstream work. I chose to interrupt the exact supervised parent during Oral’s first prefilter. The workflow captured the stop request and original-input after-checks, delivered its return and exited 1. The matching watchdog stopped the VM at 10:19:51 Copenhagen. The provider independently reports `TERMINATED`. E009 pilot exit 0, Oral pilot cancellation, and E037 global failure are separate records. Full annotation, adapter fits, bin construction and recovery scoring were never reached. The biological hypothesis remains unassessed.

The [closed efficiency receipt](efficiency-observed.json) binds the return archive, all 729 physical members and zero aliases, all 597 executed source members, the original-input/restore checks, and both exit and delivery records. The 512 GiB task disk still holds the complete reference, query and execution caches, and remains about $1.70/day. Review that cache before release on the existing November 26 schedule. The December 3 automatic tail applies to relevant archived objects if deleted at review. Retention was neither changed nor extended.

## What the machine spent time doing

The complete 16,384-contig E009 pilot used **14.52 hours** in native taxonomy and **14.69 hours** including its enclosing checks. It used four numerical threads and peaked at **39.87 GB** sampled process-tree RSS. Index construction used **11.91 hours (82.1%)**. Native ORF extraction took **0.85 seconds**. The initial ORF filter searched **473,317** translated candidates, followed by another search over **35,923** survivors. Both passes applied 200 target splits and rebuilt their target indexes. The classifier target contains 333,384,550 proteins. Taxon aggregation itself took a fraction of a second.

The pinned CPU planner chooses the largest automatic amino-acid seed length first when it can find a splitting plan. With 40 GiB admitted, it selected 7-mers and 200 target splits. The original 16 GiB refusal and the current speed problem are different consequences of using this reference at this memory scale. With the current plan, reducing query count can save scoring and downstream work, but the pilot already paid the roughly 12-hour fixed cost. Even a hypothetical zero-cost index would leave about 23 hours of projected E009 query-dependent work. Saving the assembled reference DB and saving an actual reusable search index are different operations. The first split timings and the planned split count already warranted an early schedule projection at the November 18 handoff. That handoff checked progress and memory but missed this duration check. [Pinned native split estimator and optimizer](https://github.com/soedinglab/MMseqs2/blob/8cc5ce367b5638c4306c2d7cfc652dd099a4643f/src/prefiltering/Prefiltering.cpp#L1067), [pinned taxonomy workflow](https://github.com/soedinglab/MMseqs2/blob/8cc5ce367b5638c4306c2d7cfc652dd099a4643f/src/workflow/Taxonomy.cpp).

Oral began with 320,436 candidate ORFs across 16,384 contigs. It finished scoring 30 target splits before the stop. Its 30 index timers sum to 51.9 minutes and its 30 scoring timers to 8.05 minutes. It was already on the same 200-split path. Oral’s sample has fewer candidate ORFs than E009’s sample, while its complete query population is much larger.

## Full input, runtime and cost projections

The assembly bytes match their frozen SHA256 and full model axes. The pinned
native `extractorfs` counted candidate translations locally in small, disjoint
FASTA chunks. The same build and flags independently reproduced both VM pilot
counts exactly. These are six-frame ORF candidates before the filter, including
potential spurious translations. The number of supported genes is a separate
quantity. No local reference search was needed. Early local attempts stopped on
disk headroom. The independent count completed with small disposable chunks,
four threads, and a 7 GiB reserve for this count. The archive itself verified
under its original 8 GiB reserve.

| Full assembly | Nonempty contigs | Query bases | Candidate translated ORFs | Classifier projection | VM compute estimate |
| --- | ---: | ---: | ---: | ---: | ---: |
| E009 | 145,702 | 231,678,157 | 4,256,134 | 35.3 h central, 70.8 h frozen scheduling guard | $12.95 central, $25.97 guard |
| Oral | 1,286,547 | 1,669,981,123 | 26,289,376 | 140–156 h across two scenarios | $51–57 |

E009 keeps the measured 11.91 hours of fixed target index time and scales the
2.60 hours of other native wall time by the full-to-pilot ORF ratio, 8.99.
For Oral, one scenario uses E009’s time per candidate ORF. The other substitutes
Oral’s measured first-pass scoring over the first 30 target splits and uses E009
for the remaining work. These are two planning scenarios. The full Oral filter
survival rate, second-pass cost and memory behavior are unknown. The conservative
two-times scenario reaches about 313 classifier hours for Oral. It is not an
admitted forecast. Full scale or a different classifier could behave differently.

Reuse one classifier result per assembly for both E009 modes. Under the old
downstream resource plan, add about 2 hours of estimated adapter fit time per
E009 arm, 11.2 hours for Oral, and a shared 16-hour reserve for actual view
caches, bin construction and collection. These are planning allocations from
the measured hierarchy-shape probe, with unmeasured downstream work. With the
current classifier, E009’s two-arm block projects to about **55 hours / $20**
compute. Both communities project to **207–223 hours / $76–82** compute. Allow
roughly **$4** or **$15–16** of 512 GiB task-disk storage over those respective
durations, before other retention, network and archive costs. This excludes any
earlier run and assumes existing feature caches. It is outside this task’s
remaining operational envelope and the intended per-assembly runtime.

The closed pilot phase used **16.29 allocated hours / $5.97**. All E037 VM
attempts total about **$11.88** CPU/RAM/IP. The task disk accrued about **$8.08**
from creation through this shutdown. The **44.72 MB** verified download had
an upper estimate of **$0.005**. Continuing task-disk storage is approximately
**$1.70 per day**. Costs are gross price estimates based on allocation and
provisioned storage. Sampled CPU and the credit balance do not measure a bill.
Rates use the Iowa E2 CPU/RAM catalog plus a $0.005/hour IP allowance, and
balanced task storage at $0.10/GiB-month. [Google Cloud compute rates](https://cloud.google.com/products/compute/pricing/general-purpose), [Iowa storage rates](https://cloud.google.com/products/block-storage).

## How other tools obtain annotation

| Method | What its runtime includes and what we can reuse |
| --- | --- |
| TaxVAMB and Taxometer | TaxVAMB takes a lineage TSV and can refine and fill missing labels with Taxometer. Its published benchmark has separate classifier and binner rules. The GTDB v220 MMseqs2 rule requests 60 threads and 1,300 GB in the supplied configuration. These are requested resources. Taxometer reports roughly 2–4 hours for its own MMseqs2 annotation and under 30 minutes for GPU Taxometer training on its datasets. TaxVAMB’s benchmark also uses Metabuli, Kraken2 and Centrifuge, and Sanger’s pipeline uses Centrifuger ahead of TaxVAMB. The published quality preference for MMseqs2/GTDB does not establish it as the only usable input. |
| SemiBin1 and SemiBin2 | The MMseqs2 taxonomy search was the expensive annotation step in SemiBin1’s training-label route. SemiBin2 reports that replacing it with self-supervised pair sampling cut runtime and peak memory, alongside other software changes. |
| CompleteBin and COMEBin | CompleteBin’s optional frozen taxonomic model runs inference for the sample and can inform training. It amortizes taxonomy through pretraining. COMEBin trains on sequence and coverage views and uses GTDB-Tk to label selected bins in parts of its evaluation. CompleteBin’s runtime includes its own training and feature costs. A same-input, same-hardware runtime ranking against E037 is unavailable. |

[TaxVAMB paper](https://www.nature.com/articles/s41587-026-03098-0), [TaxVAMB published MMseqs2 rules](https://github.com/RasmussenLab/TaxVamb-Benchmarks/blob/main/snakemake_modules/taxvamb_using_mmseqs_classifications.smk), [benchmark resource config](https://github.com/RasmussenLab/TaxVamb-Benchmarks/blob/main/config/config.yaml), [Taxometer study](https://www.nature.com/articles/s41467-024-52771-y), [Sanger pipeline](https://pipelines.tol.sanger.ac.uk/metagenomeassembly/2.0.0), [SemiBin2 paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC10311329/), [audited CompleteBin model](https://github.com/zoubohao/CompleteBin/blob/07c5649270646a29dc027d6234d66b048fed6d45/CompleteBin/Model/model.py), [COMEBin paper](https://www.nature.com/articles/s41467-023-44290-z).

## Decision and next experiment

**Qualify a reusable indexed classifier, then take one full E009 GLM-on recovery reading.** Start with the Metabuli GTDB v214.1 + human reference configuration used in the TaxVAMB benchmark, subject to exact publisher payload, transport, usable lineage, disk and licensing checks. The benchmark calls its classifier directly on contigs and imports the result into the binner. Metabuli’s prebuilt DNA/amino-acid k-mer index offers configurable RAM and avoids the 400 on-the-fly builds measured here. The documented compact, complete-genome-filtered GTDB package is roughly 69 GB compressed and 117 GB unpacked. Confirm actual payload and acquisition/extraction coexistence before spending. Reference composition and annotation semantics differ from E037 and require a new prospective lock. [TaxVAMB Metabuli rule](https://github.com/RasmussenLab/TaxVamb-Benchmarks/blob/main/snakemake_modules/taxvamb_using_metabuli_kraken_centrifuge.smk), [Metabuli paper](https://www.nature.com/articles/s41592-024-02273-y), [published package sizes](https://theiagen.github.io/public_health_bioinformatics/v4.3.0/workflows/standalone/metabuli/).

Make annotation a durable optional input with a cache key over exact assembly DNA/axis, classifier/index/taxonomy identity, command and evidence policy. Reuse one classification across all GLM and learning modes. Preserve source-blind query IDs, unknown/ambiguous/partial annotations, full hierarchy and all DNA. Metabuli’s native score cannot be substituted for MMseqs2’s ORF counters. Inspect the classifier score and rank schema, then freeze a separate, label-free confidence mapping. Allow exact intrinsic fallback when no usable taxonomy exists. Keep E031 ancestry, E032 construction and frozen recovery criteria outside that input adapter. Preserve the completed E009 pilot TSV as a backend comparison on a matched hash sample, with coverage/rank disagreements and error diagnostics apart from binner recovery. Do not infer that matching old labels is a sufficient test or that either label source is truth.

Use a one-pass cold and warm qualification with a fixed opaque-ID E009 sample and an unchanged full reference for that backend. Measure database access, raw output, annotation normalization, score/lineage coverage and resource use by contig length. Use early exit if measured scan and query throughput already rule out a useful full schedule. Target **at most two hours for full E009 annotation** and a measured **12–15 hour data-ready end-to-end ceiling** for a credible product path. Account for cold acquisition/GLM separately and report exactly which artifacts were reused. Reassess after actual sizes and timings. Once the gates pass, one full E009 GLM-on run versus the retained E032 GLM-on output, with the stronger E031/E023 and frozen E023 anchors alongside it, can establish whether there is enough recovery signal to justify more work. Reuse the existing truth and denominators. It cannot resolve Oral transfer, robustness to different reference overlap, or joint promotion. If the gain is useful, qualify full Oral with the same backend and resolved feature-availability policy before a shared-method decision.

A full MMseqs2 index or bigger host can amortize index builds, but the complete reference, working memory and query cost remain large. MMseqs2’s smaller GPU-compatible index changes prefilter behavior and still needs a large host-resident reference for fast streaming. Conversely, hard-dropping short contigs or reducing queries only trims the variable part of this run and would need explicit annotation-availability comparisons. Reusing predicted genes with DIAMOND is a credible protein-based backup. It requires a new protein/search/LCA contract and tests for missed fragmented coding regions. A frozen classifier head like CompleteBin’s is a longer-term route if annotation demonstrates useful recovery and reusable models can meet overlap and deployment requirements. The current result supports investing in one scalable annotation path. It supplies no evidence to enlarge the adapter or to discard taxonomy as an optional modality. [MMseqs2 GPU index documentation](https://github.com/soedinglab/MMseqs2/wiki#gpu-accelerated-search), [DIAMOND primary study](https://www.nature.com/articles/s41592-021-01101-x).

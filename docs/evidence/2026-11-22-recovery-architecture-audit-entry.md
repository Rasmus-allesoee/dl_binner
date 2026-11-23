# Recovery architecture and benchmark audit entry, November 22

November 23 follow-through: the [completed architecture audit](recovery-architecture-2026-11-22/README.md)
and [D016](../decisions/D016-competitive-genome-assignment.md) select the next
implementation. The text below records the opening questions before that research.

This update reuses the completed [September source review](2026-09-30-binner-design-review.md),
[October competitive audit](2026-10-08-competitive-binner-study.md) and
[November standalone audit](2026-11-03-depth-and-standalone-candidate-audit.md).
It checks how to rethink recovery following whole-anchor completion.
It adds source and public metadata observations only. It contains no new
external binning result, dataset acquisition or product-version choice.

## Where a deeper audit can change the design

1. **Separate missing information from construction failure.** E009 has
   102.79 Mb of duplicate-safe represented loci out of 554.66 Mb provided.
   E031/E023 GLM on recovered 58.62 Mb. A 44.17 Mb gap remains within the
   assembly, including 25.12 Mb on carriers eligible to both E031 and the
   native SemiBin2 run. Only 17 of 156 E009 targets have enough confirmed
   represented loci to reach T90; the strong E031/E023 GLM-on output
   reaches nine. The available sequence does not necessarily distinguish
   all remaining strains. Oral represents 80.17% of
   full provided loci, but pooled GSA contigs avoid ordinary assembly
   errors. A sufficiently long contig can recover a T90 target by itself.
   Oral still has a measurable 16-target fragment-required recovery gap
   to SemiBin2 despite higher E032 overall weighted R95. Comparing with
   a version on the same data and full denominators localizes room for
   improvement, while comparing across the two datasets alone does not.
   [E040 headroom](../../experiments/E040-taxonomy-and-native-references/interpretation.md),
   [E041 within-winning-bin audit](../../experiments/E041-marker-seeded-cross-bin/oral-fragment-audit.json).
2. **Test whether the score ranks the right contigs before rearranging its
   output.** E031 shows a substantial constructor effect with identical
   vectors. The small native k=5 diagnostic covers only 45/45/56 queries
   and cannot establish whole-community retrieval adequacy. Exact search
   for a joint score only certifies numerical fidelity. A prospective
   larger length/depth/availability-stratified audit should compare
   same-genome locus support among retrieved rows, support in feasible
   individual candidates, and support retained in selected bins. Compute
   exact duplicate-safe support, and identify shared, chimeric and
   unresolved DNA. Report the candidate-pool upper bound separately
   from any realizable disjoint partition. If raw observed channels
   contain useful matches missing from the representation, test a
   different integration or learning objective. If a high-purity
   proposal exists but selection loses it, the case is downstream.
   [E031 comparison](2026-11-03-e031-learning-and-recovery-priority.md).
3. **Contrast whole methods with mechanisms.** SemiBin2's short-read
   graph and length-weighted marker reclustering are a useful independent
   foil. COMEBin uses crop-specific measured coverage features and
   positive views, a learned coverage branch, then repeated Leiden
   candidates and marker selection. E033's multiscale bundle cannot
   stand in for COMEBin's native training and selection. Existing
   TaxVamb/E040 differences also show why annotation availability,
   latent supervision and same-genome bin construction need separate
   attribution. Use a bound native reference and exact scientific
   configs, then pick at most the stage exchanges that can distinguish
   the cause. [SemiBin2](https://pmc.ncbi.nlm.nih.gov/articles/PMC10311329/),
   [COMEBin](https://www.nature.com/articles/s41467-023-44290-z),
   [TaxVamb](https://doi.org/10.1038/s41587-026-03098-0),
   [E033](../../experiments/E033-multiscale-bam/completed-review.md).

## Specific alternative architecture paths

- **Length- and uncertainty-aware probabilistic assignment.** The
  published QuickBin uses space-indexed staged bin merging. Its
  inspected September-source Oracle can also route BAM-depth evidence
  through optional legacy, likelihood or fused paths. Verify the
  released or current active path and isolate how length, count,
  co-absence and links alter pair and group assignment. This is a
  credible alternative to another distance-weight adjustment. A
  fixed observation model would have to be checked on real coverage
  with separate length and strain strata. Pinned local BBTools
  `7e82985927578e9ec2da8815859859d0d7a93063`, `current/bin/Oracle.java`
  SHA256 `27e1ad9a7343683c910b502ab081e5525a9b9a2fb7b20e18c0b30255d621c476`
  and `CovLR.java`
  `87f52edb38e7257166a4c42cf7d8b0ca90d907039c15aacf58ea3df5f88026fd`.
  [QuickBin methods](https://pmc.ncbi.nlm.nih.gov/articles/PMC13507350/).
- **Joint seed-conditioned assignment.** In inspected MetaCAT
  `5de573fbce0a6549010b07002e278620a7da22b9`, `cluster.main` passes
  TNF and measured coverage mean/variance to distinct affinity models.
  It propagates marker seed labels and conditionally calls a sparse
  length-weighted Gaussian mixture over unresolved contigs. The CPU
  implementation initializes from sparse seed assignments and learns
  cluster covariance. This is more substantive than applying a new
  greedy order to fixed whole-bin proposals. Its marker-supported
  acceptance, multiple affinity weights and preprocessing are part
  of the native method. Some candidate bins can get removed with
  sparse seed support. Accounting for marker-negative and short DNA,
  and separating a fitted probability from calibrated same-genome
  confidence, remain independent design contracts. File SHA256s
  for `MetaCAT/cluster.py` and `MetaCAT/swdpgmm_cpu.py` are
  `6a6aeb9c65a7adefd0fe06caf388a04d592175e19ec04dc57cd34a01830d856d`
  and `22718dfcdcf9ef5235b40850f6e49bd7585713eee4a541ae8abb1a5f298bff6a`.
  [MetaCAT paper](https://doi.org/10.1038/s41564-026-02472-7).
- **New evidence or topology where the assembly supports it.** Compare
  native assembly-graph constraints and cross-sample inference against
  E034–E036, which tested a particular retained paired-read-link policy.
  Reuse E033 for measured crop-coverage limitations and E035–E040 for
  taxonomy evidence. Assembly graph adjacency, reported mate placement
  and true same-genome membership are separate. Sparse GSA links do not
  establish sparse high-quality evidence in read-derived assemblies.
  Audit modern graph methods and reassembly stages as separate options
  from a larger model on the same cached vectors.
  [UnitigBIN/graph comparison](2026-11-05-e034-newer-graph-design.md),
  [Oral GSA link evidence](2026-11-14-oral-gsa-and-optional-links.md),
  [independent benchmarking with reassembly](https://pmc.ncbi.nlm.nih.gov/articles/PMC12636519/),
  [MAG-E](https://pmc.ncbi.nlm.nih.gov/articles/PMC13081952/).

## Dataset and access checks

| Candidate scope | Current evidence | Admission decision |
| --- | --- | --- |
| CAMI III Longitudinal Human Gut | Official schedule lists both GSA and read-derived assemblies. The active challenge README/FAQ limits use to participation before full public release, and the current deadline is January 31, 2027. | Track as a possible challenge or future holdout. A release schedule alone neither grants development use nor verifies accessible truth. [Schedule](https://cami-challenge.org/schedule/), [access policy](https://cami-challenge.org/faq/) |
| CAMI III Toy Longitudinal Human Gut | E009 is already a MEGAHIT derivative of Toy sample 0 and its ten depth inputs cover all ten subjects. A new sample from the same release may still overlap subjects, source genomes and pretrained inputs. | Useful as a separately declared alternate assembly, with exact input overlap. Lower priority than an independent source and assembly family for confirmation. [E009 source decision](../decisions/D013-first-comparative-benchmark.md#choice-and-alternatives) |
| Public Vamb CAMI2 archive | Figshare article 13181270 v1, CC BY 4.0, advertises `contigs.fna.gz`, `abundance.npz`, `reference.tsv`, `taxonomy.tsv`; compressed publisher file 25368035, 2,975,727,572 B, listed MD5 `1678d74d922e820cf47f4fca1cc2802e`. No payload inspected. The TaxVamb article calls its assemblies sample-specific. | Resolve actual read-derived versus per-sample GSA lineage and axis/design compatibility. Sample-specific does not imply read-assembled. The archive is an inexpensive candidate for metadata confirmation if the assembly/coverage/competitive truth join can be established. [Publisher API](https://api.figshare.com/v2/articles/13181270), [TaxVamb study](https://doi.org/10.1038/s41587-026-03098-0) |
| COMEBin public CAMI II Marine read assembly | E040's bounded directory check found a Marine MEGAHIT assembly in the author archive, with the 1 kb filter applied. The CC BY 4.0 publisher archive lists 548,673,205 B and MD5 `291cfe72e1fdd5e8c42e0ed0a6682008`. | Strong read-derived alternative if the matching coverage, source-reference and contig-truth contracts can be verified. A 1 kb prefiltered assembly can test common long-contig performance while leaving sub-1-kb effects unmeasured. [E040 dataset audit](../../experiments/E040-taxonomy-and-native-references/completed-review.md), [COMEBin archive](https://zenodo.org/records/10437337) |
| Kim et al. controlled complexity/depth | Verified 1,281-byte publisher DOI index against Zenodo MD5. For example, c150_2.4Gb contains ten samples / 23,333,398,681 B compressed and lists paired reads plus GSA/assignments. MetaCAT's payload metadata lists CAMI candidate mappings and coverage/seed inputs without a matching new read-assembly/truth contract. | Useful for planned known-source simulations, with assembly, source verification and measured depth still required. No direct substitute for a ready read-derived dataset. [Kim et al. publisher archive](https://doi.org/10.5281/zenodo.18916168), [c150 payload](https://doi.org/10.5281/zenodo.15311056), [MetaCAT publisher archive](https://doi.org/10.5281/zenodo.19653052) |
| Public reads from known-composition mock or MAG-E-style approach | MBARC-26 offers real sequencing reads and complete isolate references. The MAG-E study documents simulation, actual read assembly and contig-level truth with excess/shared recovery measured. | A small mock can qualify the truth/evaluator and single-library recovery. It cannot by itself demonstrate human-associated strain recovery at ten independent depths. Plan one controlled actual read-assembled case when no released data satisfies the full contract. [MBARC-26](https://pmc.ncbi.nlm.nih.gov/articles/PMC5037974/), [MAG-E](https://pmc.ncbi.nlm.nih.gov/articles/PMC13081952/) |

For the next design audit, identify one affordable read-derived development
case and reserve an untouched confirmation case before scores. Verify actual
FASTA lineage, sample design, competitive mapping, source/replicon/cellular
population, shared/co-assembled sequence, pretraining/reference overlap,
and storage/licensing. Quantify available full-reference loci and
fragment-required opportunity before ranking binners. Retain E009 and
Oral as development regression checks and preserve the frozen skin
choice. Changing the native Oral SemiBin2 cutoff is a useful separately
declared fairness control. It cannot substitute for read-derived testing.

A comprehensive audit needs reproducible source/release identities and
a mechanism-by-stage matrix across strong independent benchmarks,
rather than a popularity list. Include pretrained-only versus learned
task objectives, length-dependent evidence, graph/mixture partitioning,
selection/recruitment, assembly-aware and multi-sample modes, and
compute/coverage costs. Use source/paper discrepancies and matched
stage evidence to prioritize one architectural redesign. Reserve
full execution and bulk data for an explicitly priced scope.

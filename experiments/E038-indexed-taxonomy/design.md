# Design and decision criteria

Frozen before a new community classification or score, November 19, 2026.
E035's adapter, E031's full GLM teacher and proposal ancestry, E032's
constructor, E009 conservative sequence truth and accepted comparators remain
the same. The treatment supplies evidence from a different reference/search
backend to the unchanged optional hierarchy adapter. No reference-independent
or isolated classifier-effect claim follows from a recovery difference.

## Indexed reference and classifier

Use the authors' [GTDB v214.1 part 1](https://zenodo.org/records/12207057)
and [part 2](https://zenodo.org/records/12207189), CC BY 4.0. The bound
`db.parameters` confirms `GTDB214.1+humanT2T` and original build
`6eeb7e5`. The release is the compact complete/chromosome, quality-filtered
reference used in the TaxVAMB Metabuli protocol, with T2T-CHM13v2.0. The
publisher documents GTDB quality filters of >90% completeness and <5%
contamination. It does not cover all genomes in the community. Reference
genome overlap and classifier errors can raise or lower recovery. Genome IDs,
simulator/source headers, and truth never enter query or model inputs.
[TaxVAMB benchmark rule](https://github.com/RasmussenLab/TaxVamb-Benchmarks/blob/414e1d8b1d61f33022176dc25651751282c6f824/snakemake_modules/taxvamb_using_metabuli_kraken_centrifuge.smk).

Pin [Metabuli 1.1.1](https://github.com/steineggerlab/Metabuli/releases/tag/1.1.1)
at `a65c014fa739d61fdea7db727eb4988b8d8c0f6a`, including each official
archive and executable SHA256. The benchmark's single-end contig invocation
informs `--seq-mode 1`. Keep the release's base score, tie ratio, match
requirements and no-accession-output policy. The release rejects explicit
`--hamming-margin 0` because its registered argument regex is empty. The
provider checks that the actual resolved default in the native log is zero.
Keep all submitted contigs, including short and ambiguous DNA. Existing E031
feature admission covers nonempty DNA. The parser separately accounts for an
explicit zero-bp original record and refuses any missing output for submitted
DNA. [Native options](https://github.com/steineggerlab/Metabuli/blob/a65c014fa739d61fdea7db727eb4988b8d8c0f6a/src/commons/LocalParameters.cpp),
[native length function](https://github.com/steineggerlab/Metabuli/blob/a65c014fa739d61fdea7db727eb4988b8d8c0f6a/src/commons/LocalUtil.h#L48).

The index was built with accession nodes. Keep native external IDs and ranks,
including those on match-count entries. Collapse ranks outside the seven
standard ranks only for the adapter input. Follow the actual native ancestry
and retain gaps. Verify the exact score, reported effective length, header,
flags, known rank, row uniqueness and complete query axis. The real native Mac
decoder read the publisher's 188,623,456-byte hierarchy blob. Its 601,194
taxids project to 113,324 ranked nodes plus root and sentinel, including the
human branch. The full search index still needs Linux acquisition and validation.

## Evidence policy and reuse

Metabuli's native score combines nonoverlapping best-species DNA match paths and
divides by effective query length. Its count column tracks retained match
positions within the best-species route. In the species-tie branch the
classifier reports a lowest common ancestor and exits before populating those
counts. Preserve the exact TSV and full evidence. Use the native score as the
residual weight for a reported ranked path with matched positions. For a ranked
tie-LCA use half its native score on the shared path. The factor attenuates
ambiguous evidence and was fixed before community calls. Root-only,
unclassified and explicit zero-length rows have zero weight. Neither value is
a calibrated probability, an independent ORF vote, nor a genome assignment.
Misses do not mean noncellular. The old MMseqs2 evidence schema and confidence
math are unchanged. [Native reporter](https://github.com/steineggerlab/Metabuli/blob/a65c014fa739d61fdea7db727eb4988b8d8c0f6a/src/commons/Reporter.cpp#L28),
[native taxon and score logic](https://github.com/steineggerlab/Metabuli/blob/a65c014fa739d61fdea7db727eb4988b8d8c0f6a/src/commons/Taxonomer.cpp#L128).

The raw cache key binds exact assembly bytes, opaque DNA/query bytes, ordered
IDs, native executable, index and hierarchy admission, resolved options and
evidence-policy version. An exact-DNA depth variant can rebind the same raw
cache in a fresh feature-bound receipt. No regeneration is a fallback on cache
drift. Exact E031 parent reload, real crop inference, state/RNG contract,
20 epochs, seed 11, batch 256, measured-parent depth, capped taxonomic
residual and exact intrinsic branches remain E035. A complete no-information
case closes as an explicit E032 null after verifying the retained comparison.
No baseline fit or score is needed. Per-contig unmatched fallback does not
prevent neighbors of those unchanged vectors from changing.

## Recovery test

The only initial fit is E009 GLM-on. Report pre/post R95 and T90 against the
unchanged matched E032 GLM-on arm (post R95 10.1760%, T90 6). Report the E031
GLM/E023 constructor anchor (10.5684%, T90 9), E023 original (10.4163%),
and retained MetaBAT2 separately. Keep all 156 full provided denominators,
3.3034% N-quarantine, all-bin purity, represented ceiling, assembly-conditional,
contig length, marker/evidence, origin, unassigned and unknown/non-target
populations. Report partial/tie/no-hit yields by length and eligible DNA, and
split singleton from multi-contig recovery. The two providers' matched pilot
lineages can disagree without either being ground truth. Report byte-bound
coverage and rank overlap at common named ranks. Keep any partial or unresolved
taxonomy a named stratum. Secondary threshold-quality tiers remain secondary.
[Frozen E035 protocol](../E035-confidence-taxonomy/protocol.json),
[matched E032 results](../E032-biological-candidate-selection/comparison-review.json),
[E031 anchors](../E031-bootstrap-preserving-learning/learning-review.json),
[E023 retained result](../E023-adaptive-density-bins/comparison-review.json).

- **Proceed to an Oral transfer qualification** if post R95 and T90 meet the
  strong GLM anchor, neither primary metric loses against matched E032, and
  the candidate gains at least 0.5 percentage points R95 or three multi-contig
  T90 targets against E032. A single E009 result does not promote the modality.
- **Modify or retain as an optional research candidate** if the matched
  comparison gains recovery but misses an anchor or materially harms an
  annotation/length/origin population. Localize the failure before another fit.
- **Do not spend on Oral transfer of this treatment** if neither R95 nor
  multi-contig T90 improves. Keep the verified annotation cache and diagnosis.
  An operational refusal is a separate unavailable outcome.

These criteria scope the E009 investment decision. E035's original three-mode
joint promotion rule remains intact. Oral measured depth and GLM availability,
independent confirmation and reference/pretraining overlap remain distinct
research decisions. [E035 original design](../E035-confidence-taxonomy/design.md).

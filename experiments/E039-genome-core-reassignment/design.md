# Genome-core fragment reassignment

E032 recruitment can add unassigned contigs. A contig already claimed by a
mixed bin never enters that competition. Conservative v2 shows that 17 E009
targets have enough confirmed represented DNA for T90. In the retained
E031 GLM-on pool, E032 reaches six. Four of the 11 misses already have an
individual retained candidate that crosses the usual 95% purity, 200 kb and
90% recovery gates. Seven have no such whole candidate in the pool. The
[candidate trace](candidate-trace.json) deduplicates provided replicon
coordinates and accounts for all DNA in purity. It diagnoses the pool and
selection under the old outputs. It supplies no runtime inputs or tuning labels.

The treatment starts from E032 post. E031 embeddings, E023/E030 neighbors,
both candidate forests, measured ten-depth and cached marker calls are fixed.
Use the same procedure for E009 GLM on/off and Oral measured depth without GLM.

1. Identify rows supported by a strict within-bin majority in each retained
   neighbor list and at least two distinct supporting contigs. Each list
   normalizes inverse distances over all its neighbors. Among supported rows,
   keep the connected component of greatest DNA mass per bin, using shared
   neighbor edges from both lists. Ties follow opaque ID order. A core must
   have at least two rows. Preserve intact and other bins without a core.
2. Let each other row compete on this fixed snapshot. A destination needs
   majority core support from both lists, at least two distinct core neighbors
   across the lists and a mean vote of at least two thirds. A core centroid uses
   square-root TNF and the existing length-weighted, scaled log1p parent-depth
   procedure. Each available destination affinity must reach the neutral 0.5
   point, including composition. Moving an already claimed row requires no
   deterioration on comparable profile channels and at least 0.05 improvement
   on one. Co-zero/missing depth is unavailable for that comparison. No
   within-contig variance or extra evidence is inferred.
3. Allow a release to unassigned when there is no qualifying destination, zero
   connection to the original core in both lists and affinities below one
   third for both informative profile channels. Leave conflicts and unsupported
   rows in their existing state.
4. Check synchronous donor and receiver batches against the original bins.
   Protect donor floors and the presence of every family with a cached physical
   locus weight of at least 0.75. Reject a receiver batch when it creates an
   extra reliable copy of a family. Partial or weak calls retain their source
   status. The guard cannot infer duplicate origins or taxonomic certainty.
   Failed transfer leaves the donor intact. There is no chaining. The original
   E032 pre/post and all whole/child alternatives remain available.

The constraints make the candidate deliberately conservative about changes to
already coherent bins. A mixed core can still be wrong, and receiver checking
against its original membership can block a biologically valid exchange.
A cached shared-edge component may be sparse where the two geometries disagree.
Retain move, release, marker guard and complete DNA evidence to distinguish
these failure modes. Neither geometry provides independent probabilities.
Short and marker-negative contigs compete on the available evidence and remain
in the full input/export axis. A lack of anchors preserves the original bin.

Primary-source context includes SemiBin2's intersection of embedding and raw
feature neighbors, and its marker-seeded within-parent reclustering. Those
mechanisms motivate cross-view support and reliable marker guards. The proposed
cross-bin competition is our treatment. It remains a common standalone rule.
See the [source-bound standalone audit](../../docs/evidence/2026-11-03-depth-and-standalone-candidate-audit.md),
the [pinned SemiBin source](https://github.com/BigDataBiology/SemiBin/blob/f7c45dcbcdfa81e8fbc3e08b04c54683122e72d6/SemiBin/cluster.py)
and [SemiBin2](https://doi.org/10.1093/bioinformatics/btad209).

## Prospective decision

Score only the three new post-reassignment outputs. Match to the respective
accepted E032 post result by full input and original embedding bytes.
Use the unchanged conservative E009 v2 and separately named Oral provided-origin
oracle with known-shared sensitivity. Retain all 156 / 799 provided targets,
3.3034% E009 N-quarantine, assembly representation ceiling and conditional R95,
single/multi-contig T90, length, origin, eligibility, marker and full DNA
populations. Report moved DNA by attribution only after delivery. Keep E031/E023,
original E023, E038 and the two native MetaBAT2 contexts frozen. Threshold tiers
are secondary and include unresolved DNA in their impurity upper bound.

Provisional keep requires no drop in R95 or multi-contig T90 in any matched mode,
at least 0.5 percentage points R95 or two multi-contig T90 gains in one, and
meeting the frozen E031/E023 GLM-on E009 R95 and T90 anchor. Modify when changes
provide localized support without the joint criteria. Defer this exact rule when
no matched mode gains either primary measure or when supported movement is
negligible. Candidate trace bounds and geometry do not count as recovery. Do not
choose a constructor per dataset by these observed scores. Untouched assembled,
read-derived confirmation is still required for general claims.

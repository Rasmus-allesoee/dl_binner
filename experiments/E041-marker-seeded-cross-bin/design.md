# E041 prospective design

The [E040 parent audit](../E040-taxonomy-and-native-references/completed-review.md)
shows 65 additional fragmented T90 targets after the native Oral SemiBin2
reclustering stage. Of 78 fragmented T90 targets SemiBin2 obtains that E032
does not, 46 were E032 singleton T90. The other 32 lack 90% full-reference
unique locus support in every single E032 emitted bin. On E009, 25.12 Mb of
unrecovered confirmed loci have a carrier at least 2,500 bp. The former finding
supports trying new memberships across current boundaries. The latter shows
remaining room under native length eligibility without establishing that those
loci have distinguishable features.

SemiBin2 2.6.1's installed wheel was checked at SHA256
`b6b31a2ab2609209a2b2886c405490487fb054ef60076578f92b48dc8df70dd8`.
Its `cluster.py` weights infomap vertices by length and its combined-depth
path passes the learned embedding to length-weighted k-means for marker-seeded
reclustering inside sufficiently large parents. `markers.py` collapses equivalent
families, removes low coverage hits, keeps one hit per family and contig, and
uses the median family count for seed selection. Older project E012/E013
observed multiple distinct loci of one family from the same genome. E041
uses independent physical-locus confidence and keeps the whole old alternative.
A repeated family cannot by itself split an existing bin.
[SemiBin2 2.6.1](https://github.com/BigDataBiology/SemiBin/releases/tag/v2.6.1),
[E012 marker audit](../E012-marker-acceptance/README.md),
[E013 marker reliability](../E013-marker-quality/README.md).

## Fixed treatment

1. Use the exact retained E030 and E023 neighbor geometries on the same ordered
   eligible E031 contigs. Keep links supported in both directed views or
   reciprocated in one view. Add both directions and take at most 16 endpoints
   per row, prioritized by the smallest matching inverse rank. Opaque IDs
   resolve ties. The learned vectors, original distances and parent choices
   stay fixed.
2. Each unlocked row with a cached physical marker locus of weight at least
   0.75 can seed an alternative. Explore three bounded waves with at most
   1,024 contigs. Each recruited fragment must be compatible with the fixed
   seed in observed composition and measured parent mean depths. Use E032's
   local squared profile radii with a factor of two. Treat co-zero and
   unavailable depth as uninformative, and require compatibility for a measured
   positive-to-zero contrast. Allow marker-negative fragments. Two reliable
   families must be represented by the group. A second reliable copy vetoes a
   new proposal step, and lower-confidence calls stay in the E032 soft proxy.
   The profile and depth evidence are correlated with the cached geometries.
3. Propose a new bin of at least 200 kb spanning old bins, an old bin plus
   unassigned rows, or an unassigned-only neighborhood. Also try completing a
   partly reached parent with two supported rows and at least two-thirds of its
   bp, when every additional row passes the same profiles and reliability guard.
   Deduplicate exact memberships. Preserve the original E032 partition,
   whole-parent alternatives, all short or excluded DNA and every existing
   long singleton (at least 200 kb).
4. Reuse the E032 marker breadth, excess, composition and measured depth score
   with an explicit bp-weighted replacement test. For each old parent touched,
   preserve any viable remainder as a separate bin. Compare the sum of
   bp-weighted proxy scores for the proposed bin and its remainders with the
   sum for whole old donors. Unassigned DNA starts at zero utility. Take
   strictly positive gains in fixed decreasing order. An old parent or row may
   participate in only one replacement. This tests selection in its simplest
   matched form and allows merging complementary marker evidence rather than
   moving only individual fragments away from a donor. The score measures a
   proxy for coherence, with a potential preference for large bins. Inspect
   rejected proposals and outcome-specific purity before deciding its value.

The bounded graph, marker cache and opaque IDs are the only discovery inputs.
There is no benchmark truth, native-bin membership, taxonomy, new fit,
marker detection, graph search or parameter adjustment. A membership cap
of 96 times the eligible count refuses the run instead of truncating the
pool. Protected singletons can include partially recovered genomes. The
guard sacrifices some possible recruitment around those contigs to test
fragmented recovery while preserving intact outcomes. A later comparison
can relax that guard prospectively if a diagnostic identifies such a limit.

## Locked interpretation

Score the new post partition in each E009 GLM-off, E009 GLM-on and Oral
measured-depth/no-GLM mode against its unchanged E032 post summary. Keep
all 156 / 799 full references, 3.3034% E009 N quarantine, the Oral
provided-origin oracle and known-shared mask sensitivity. Include observed
representation and assembly-conditional R95, the original length, eligibility,
origin and marker strata, and threshold quality tiers. Close archive and
actual exits before reading truth. Compare all retained baselines from their
closed summaries. Report T90 separately for one contig and multiple contigs.
Count genuine new fragmented T90 separately from former intact T90 changing
category. Retain candidate membership and selection ledgers for diagnosis of
coverage, purity and proxy selection.

Provisional keep requires no decline in full R95, total T90, or multi-contig
T90 in any mode, no loss of an already recovered singleton target, nonnegative
Oral known-shared R95, and at least two newly recovered multi-contig T90
targets in one mode. E009 GLM-on must also meet or exceed its stronger
E031/E023 R95 and multi-contig T90. Modify when some mode gains weighted
recovery or a genuinely new fragmented T90 target but a joint condition
fails. Defer this exact rule if neither occurs. These are development
criteria. Later confirmation must include an untouched read-derived
assembly with admitted origin/ambiguity, full reference and independent
overlap contracts. The frozen skin option and the read-derived source audit
remain prospective. See [E040 interpretation](../E040-taxonomy-and-native-references/interpretation.md).

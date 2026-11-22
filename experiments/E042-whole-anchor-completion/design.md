# E042 prospective design

## Hypothesis and controls

E041 blocked 295 Oral long singleton bins from expansion. Twenty-five
of 32 diagnostic native-only fragmented T90 targets then lacked 90%
eligible locus support. Releasing each complete old bin as a possible
anchor may increase candidate reach. E041 also lost a pure E009 parent
by splitting it and lost other E009 recovery by lowering bin purity.
Whole-bin atomicity, competition and compatible-profile checks address
those failures. The 32 development targets and the retained native
assignments are available only for post-run diagnosis.
[E041 locus audit](../E041-marker-seeded-cross-bin/oral-fragment-audit.json),
[E041 review](../E041-marker-seeded-cross-bin/completed-review.md).

Use the frozen E031 embeddings, E032 post bins, the existing E030 and
E023 ordered retrieval geometries, physical-locus marker cache, original
features and measured ten-sample parent-contig depths. E009 GLM off and
on and Oral GLM off keep their separate frozen feature availability.
The only treatment is adding and selecting whole-anchor alternatives.
E039 reclustering/reassignment, E041 growth and E040 taxonomy remain
separate development comparisons. No fit, new classifier, graph search,
marker detection, threshold sweep, read acquisition or confirmation run.

The inspected SemiBin2 2.6.1 short-read path uses length-weighted
Infomap followed by marker-count-guided, length-weighted within-bin
k-means. Vamb's cached source computes distances from a medoid and
uses length-weighted local density for candidate support. Together
they motivate usable whole-core profiles and base-weighted evidence.
These observations do not measure the isolated effect of either choice.
The common E042 constructor uses dense means only on observed
composition and depth and uses cached sparse links for discovery.
[SemiBin2 paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC10311329/),
[release source identity](../E041-marker-seeded-cross-bin/design.md),
[Vamb source](https://github.com/RasmussenLab/vamb/blob/b146fb610921aef1da8aed5d739f1ce80d21b33a/vamb/cluster.py).
The local clean Vamb file has SHA256
`d603712e70303761d922e21cd0949e0b81d52dd5af25ea55542f3d799acaabb5`.

## Frozen candidate construction

1. Keep the full original E032 partition, including every whole parent,
   as an unchanged alternative. An observed-coherent old bin of at
   least 200,000 bp may anchor a completion. The original E032 scale
   defines coherence as a weighted mean squared scatter no greater than
   its calibrated local radius in each informative profile channel.
   A long singleton can be its own anchor. Old bins too small or
   incoherent to act as anchors remain eligible as indivisible donors
   and stay original if unsupported. Eligible unassigned rows each
   form a separate potential donor. Keep excluded and short DNA in
   the full output.
2. Use the exact sparse consensus of the two retained nearest-first
   lists, with both views agreeing or reciprocity in one, as in E041
   before its top-16 projection. A row may vote for one cross-boundary
   anchor based on the strongest existing inverse-rank link. The best
   weight must be at least 1.5 times the second anchor's weight. A
   donor bin can nominate an anchor only with at least two-thirds of
   the entire donor bp voting there. Verify all of its contigs as one
   unit. Two credible anchors need reciprocal nominations for a merge.
   The larger base mass anchors that proposal, with opaque parent
   order resolving equal mass. Compare proposals without discovering
   new edges or changing unit vectors.
3. Compare every donor row with the fixed original anchor means using
   the retained E032 square-root TNF and scaled log1p depth calibration.
   Each informative squared distance may use at most twice its local
   radius. The cumulative score-independent scatter must stay within
   one calibrated radius in each informative channel. Co-zero depth,
   unavailable measurements and invariant columns supply no depth
   evidence. A measured positive-to-zero contrast remains informative.
   If composition is inactive, require an informative depth contrast
   for every incoming row. Allow marker-negative contigs. Reject a
   donor sharing a marker family with the current union at cached
   physical-locus weight of at least 0.75 on both sides. Pre-existing
   repeats inside one unit do not trigger a split or create the premise
   that a marker family is universally single copy.
4. Order donors by decreasing supported bp fraction and strongest mean
   link weight, then opaque integer order. Add complete compatible
   units, keeping the anchor intact. Generate one union per contacted
   anchor. Resolve overlaps between complete choices by supported
   added bp times their mean link weight, then size and stable seed
   order. Do not move an unsupported subset of a donor or change an
   unchosen bin. The ranking is a relative support measure with
   correlated views and length bias. It is not a same-genome
   probability. Atomic donors can limit the candidate recall for
   already mixed bins. The finite membership bound is three times
   the admitted eligible count and the graph uses sparse retained
   edges. Refuse a boundary violation. Preserve numeric memberships
   and reasons for candidate generation and selection.

## Frozen evaluation and decision

Close the native runs and verify exact member bytes, axis shapes,
source and exits before using reference truth. Evaluate only new E042
partitions through the admitted E009 conservative v2, including the
3.3034% N quarantine, and the Oral provided-origin and known-shared
sensitivity evaluators. Keep every original length and eligibility
population, all 156 / 799 full provided-reference denominators and
assembly representation. Compare E032 post in each mode and the
strongest E031/E023 E009 off/on results. Report duplicate-safe weighted
R95, representation-conditional recovery, singleton T90,
multiple-contig T90 and the subset that needs multiple contigs within
the winning bin. Include per-bin completeness, impurity upper bound,
and secondary threshold-based HQ/MQ/LQ. Preserve E040 native
2,500 bp SemiBin2 and taxonomy as separate context.

Provisional KEEP requires all of the following.

- Each matched mode has nondecreasing R95, total T90 and T90 that
  requires multiple contigs, with no existing singleton success lost
  as a T90 target.
- Oral known-shared weighted recovery is nondecreasing.
- At least two targets gain fragment-required T90 in one mode, with
  individual changes reported.
- Both E009 arms meet their preserved strongest E031/E023 weighted
  R95 and multi-contig T90 anchors.

Use MODIFY if a mode gains weighted recovery or fragment-required T90
targets but a joint condition fails. Otherwise defer this exact rule.
The practical gates are prospective development criteria. A failed
joint condition does not erase a localized gain or establish that a
whole feature family is ineffective. A successful development result
still needs an untouched read-derived comparison. Use the original
focal set only to diagnose eligibility, proposal coverage, contamination
and selection after admission. If a durable common gain remains absent,
pause the sequence of local grouping changes and prioritize a
source-bound architecture and benchmark reassessment.

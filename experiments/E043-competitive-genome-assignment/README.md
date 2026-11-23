# E043 competitive genome assignment

The experiment starts at audit commit `ce0c526`. [D016](../../docs/decisions/D016-competitive-genome-assignment.md) motivates independent genome proposals and competitive fragment assignment. This directory owns the implementation, local engineering evidence and the frozen development comparison.

- [Prospective comparison](protocol.md) gives the generating and scoring policies, matched controls, end points, original comparators and quantitative decisions.
- [Training-source admission](training-source.md) explains why the available reference panel fails and specifies a bounded external pilot. The [source review](reference-review.json) is reproducible without a fit.
- [External pilot source review](pilot/README.md) tracks verified isolate identity, the revised split and the remaining E009 overlap dependency.
- [Exact original and next prompts](OPERATIONS.md) specify the local preparation and the separately proposed pilot.
- [Inference and training code](../../src/dl_binner/competitive), [research entry point](../../scripts/e043.py), [test cases](../../tests/test_e043_competitive.py) and [native fixture runner](fixture.py) implement the experiment. Input paths are explicit and the built-in source lock identifies the three actual mode caches.

## Running the local fixtures

Use a compatible isolated CPU Python with the project candidate dependencies. The existing E033 standalone Mac prefix provides CPython 3.10.15 and the pinned numerical stack. Run from the checkout in an environment with inherited Python overlays unset, a task-owned NUMBA_CACHE_DIR, PYTHONNOUSERSITE=1 and single-threaded native numerical pools. The research launcher imports this checkout's source.

```sh
runtime=artifacts/e033-multiscale-bam/preparation/standalone/bin/python
"$runtime" -IB experiments/E043-competitive-genome-assignment/fixture.py \
  artifacts/e043-competitive-genome-assignment/preparation/fresh-replay \
  --cache artifacts/e042-whole-anchor-completion/preparation/tiny/fixture
"$runtime" -IB scripts/e043.py verify \
  artifacts/e043-competitive-genome-assignment/preparation/fresh-replay/comparison
```

The bounded fixture fits artificial, disjoint-locus reference episodes, reopens the model, compares three arms through original cache readers, validates every exported row, then measures independent synthetic numerical axes. The unit suite also builds a portable native file fixture from scratch. An existing complete result can be verified by the worker. Use a new output directory for a new run. Original caches and outputs stay immutable.

## Engineering evidence

**Local engineering passed at `bd63d92`.** Thirteen E043 tests and twelve E041/E042 regression tests passed. The 19 frozen source/contract files verified. An independent process rechecked the sealed native output inventory and reconstructed the three exported partitions from their selected candidates. The E003 source audit also replayed byte for byte. [Source freeze](source-lock.json) · [Results, input hashes, artifact locators and measurements](local-observed.json)

| Fixture | What was observed |
| --- | --- |
| Mixed parent, orphan genome and cross-parent fragment | The learned path separated the mixed parent, preserved the strong singleton, retrieved a fragment beyond both declared old neighbor lists and abstained for a query with no supported home. In a distinct marker-free fixture the independent generator recovered the complete orphan group. The inherited-only arm could neither propose nor select it. |
| Candidate conflict | On three overlapping choices greedy obtained 9 objective units. Exact selection obtained 14, including when the optimal pair was absent from the incumbent. A separate large-component case retained a stronger original solution than greedy. |
| Native cache reader | All arms accounted for 66 contigs and 128,640 bp across ten depth libraries. All 64 eligible contigs remained unassigned and two excluded contigs contributed 640 bp. The full bank had 47 alternatives, of which 24 were size-eligible or original. Even the best admissible learned pass score was only 0.2823. A separate nine-contig file-backed fixture assigned all eight eligible rows (28,800 bp) and retained the 160-bp excluded row. Both outcomes were exercised through the same worker and export. |
| Synthetic supervision | Twelve artificial chromosomes across three family-disjoint folds. Among 48 test episodes, 12 lacked a home, 18 contained a retrieved close rival, and the whole-bin examples included 32 purity crossings. Learned / affine / analytic membership log losses were 0.523 / 0.526 / 0.687. Whole-pass Brier scores were 0.11520 / 0.11520 / 0.13912, with the affine head slightly lower than the MLP. These toy results exercise the objectives and held-out reporting. They cannot establish a biological advantage for the nonlinear head. |
| Search and evidence contracts | Joint sample/contig permutation, latent-basis symmetry, query exclusion, tied distances, missing and measured-zero profiles, empty banks, evidence-tampering refusal and full-DNA reload passed. At 2,080 synthetic rows, all 24 sampled indexed per-view lists matched exhaustive search. The full bank retrieved the best combined-score home on 23 of 24 queries. The final decision including abstention matched on all 24. |

**Two failures changed the implementation before the freeze.** Initially each isolated candidate had positive utility however small its pass probability. On the retained cache, the analytic solution emitted two 64-kb originals even though their combined expected credit was below 2 × 10⁻¹⁴ bp. Expected credit alone could never favor abstention. The final selector charges for a failed whole bin and gives unassigned DNA zero utility. Separately, an orphan-genome fixture showed that one binary split isolated a long outlier but left both other genomes in the same child. Keeping the intermediate candidates and splitting the remaining modes once recovered the missing group without moving the singleton. Neither change used community outcomes. [Frozen rules and practical gates](protocol.md)

The initial unit invocation passed discovery flags to the wrong unittest entry point. The first combined legacy regression invocation imported the checkout product during test discovery and hit the predecessor's installed-package assertion. Initializing the independently installed product before discovery exercised the original assertion and all twelve legacy tests passed. The E043 worker intentionally uses the frozen checkout code with numerical dependencies from the E033 standalone prefix. All 29 installed distributions matched that prefix's earlier version inventory and resolved inside the prefix.

### Resources and scaling

| Independent local process | Wall seconds | Peak RSS, decimal MB | Persisted output |
| --- | ---: | ---: | ---: |
| Synthetic source preparation/fit inside the worker, including both fitted scorers and evaluation | 3.44 | 255.1 | 12,093-byte model and evaluation record |
| Native 66-contig comparison with full cache/FASTA validation | 2.92 | 209.6 | 75,494 bytes |
| Synthetic 256-row comparison | 9.56 | 184.0 | 83,506 bytes |
| Synthetic 2,080-row comparison | 86.72 | 200.0 | 543,179 bytes |

Wall times start inside each child after importing Torch. RSS is the process high-water mark, including runtime libraries. The scale probes include numerical input generation and output serialization. They exercise both proposal banks, three scoring arms and a 136/64/10 composition/embedding/depth shape. They exclude full-size FASTA validation, community truth and external-source screening. Input caches and interpreter storage are additional. At 2,080 rows the full bank retained 1,112 candidates, 17,760 memberships and 24,281 scored fragment/home pairs. The largest conflict component contained all 1,112 candidates. Its learned incumbent equaled greedy at about 9.59 million utility units against an upper bound of 10.49 million. Optimality at that scale is unresolved. Full/inherited proposal generation took 18.0/19.3 s, computing whole features took 12.1/6.8 s, and fixed-bank analytic rescoring took 14.8 s. Set selection was a small part of the measured clock. [Per-stage measurements](local-observed.json)

At the measured large-probe rate, a purely proportional extrapolation gives about 1.0 hour per E009 mode and 5.9 hours for Oral on this local CPU. Home count, conflict structure, depth availability, high-dimensional search and serialization can change that rate materially. In particular the 2,048-landmark cap leaves only 32 nonlandmarks in this probe. A target-shaped Linux profile with many more nonlandmarks is needed before using these figures for execution or cost admission. Community peak RAM and external biological pilot cost are unmeasured.

**Next decision.** Obtain the small screened external panel, then determine whether learned membership and whole-bin risk generalize to held-out real isolates. The available E003 panel has 15 whole-chromosome sequence matches to Oral and zero conspecific pairs. Reference supervision and calibration now determine whether a community comparison would answer the intended question. [Exact next prompt](OPERATIONS.md#exact-next-prompt)

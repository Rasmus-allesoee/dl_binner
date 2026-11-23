# E043 competitive genome assignment

The experiment starts at audit commit `ce0c526`. [D016](../../docs/decisions/D016-competitive-genome-assignment.md) motivates independent genome proposals and competitive fragment assignment. This directory owns the implementation, local engineering evidence and the frozen development comparison.

- [Prospective comparison](protocol.md) gives the generating and scoring policies, matched controls, end points, original comparators and quantitative decisions.
- [Training-source admission](training-source.md) explains why the available reference panel fails and specifies a bounded external pilot. The [source review](reference-review.json) is reproducible without a fit.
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

The source freeze and final local receipt identify the tested bytes, actual results and resource envelope. Community performance remains unmeasured.

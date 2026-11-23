# Experiments

Experiment records distinguish prepared protocols from executed observations.
The thesis remains [prior evidence](../docs/evidence/2026-09-16-thesis.md), not a
reproduced result of this project.

## Register

- [E001: Where does reduced coverage evidence lose recoverable sequence?](E001-coverage-thinning/README.md)
- [E002: Bounded frozen DNABERT-S CPU feasibility](E002-dnabert-s-feasibility/README.md)
- [E003: Final frozen-GLM versus composition development screen](E003-representation-screen/README.md)
- [E004: First composition-based learned binner](E004-first-binner/README.md)
- [E005: Linux deployment smoke and bounded GI assembly/depth pilot](E005-linux-pilot/README.md)
- [E006: Installed generic command usability](E006-cli-usability/README.md)
- [E007: Private implementation PR readiness](E007-pr-readiness/README.md)
- [E008: Product execution and private PR validation](E008-product-execution/README.md)
- [E009: First competitive human-gut read-derived assembly benchmark](E009-competitive-benchmark/README.md)
- [E010: coherent window/depth/marker prototype](E010-coherent-prototype/README.md)
- [E011: cached grouping objective and one feasibility reference](E011-cached-grouping-reference/README.md)
- [E012: restore-only marker-split acceptance control](E012-marker-acceptance/README.md)
- [E013: quality-aware marker refinement on retained CPM parents](E013-marker-quality/README.md)
- [E014: multiview/reconstruction learning and oral-GSA source admission](E014-multiview-reconstruction/README.md)
- [E015: matched zero-reconstruction learning control](E015-zero-reconstruction/README.md)
- [E016: positive-only online/target multiview learner](E016-positive-only-multiview/README.md)
- [E017: fixed-learning information-aware core grouping and recruitment](E017-information-aware-grouping/README.md)
- [E018: cached vote-led/profile-admissibility recruitment](E018-vote-led-recruitment/README.md)
- [E019: compact window-context composition learner](E019-window-context/README.md)
- [E020: fixed context learning and original information-aware grouping](E020-context-information-integration/README.md)

- [E021: frozen pretrained-sequence/context/depth hybrid and skin source admission](E021-frozen-sequence-hybrid/README.md)

- [E022: reliable marker-informed cross-contig learning](E022-marker-informed-learning/README.md)

- [E023: adaptive-density, marker-informed bin construction](E023-adaptive-density-bins/README.md)

- [E024: measured oral coverage and fixed-learning information](E024-oral-measured-coverage/README.md)

- [E025: direct joint-distance retrieval on accepted Oral coverage](E025-joint-distance-retrieval/README.md)
- [E026: calibrated evidence fusion and biological bin construction](E026-calibrated-evidence-fusion/README.md)
- [E027: common full-version information-aware binner and Oral reference](E027-common-information-binner/README.md)

- [E033: common BAM-derived multiscale information and representation](E033-multiscale-bam/README.md)

The individual record owns its status and outcome. A prospective protocol is not an executed experiment.

## Record convention

Use one directory per scientific question/test, for example `E001-short-description/`. Start its README from the [compact template](TEMPLATE.md), removing fields that are irrelevant and explaining any material omission. The template is not an experiment.

The directory holds the protocol and links to actual code, input manifests, configuration, run attempts, and results. Put reusable software in a shared code location only when reuse exists. Keep a one-off analysis with its experiment. Actual configuration files are executable sources of truth; do not maintain a competing configuration table by hand.

Before execution, specify the hypothesis, controls, data roles/truth, metrics, expected distinguishing outcomes, and practical budget. Commit the protocol, code, and configuration first. Append a dated amendment if a protocol changes after seeing results; mark the resulting analysis exploratory where appropriate.

Each execution has a unique attempt ID within the experiment, such as `run-001`, even when it crashes or is canceled. Record command, source commit, resolved configuration, environment, inputs, seeds, hardware, logs, and outputs. A changed configuration gets a new attempt; a substantially different scientific question gets a new experiment.

Use execution states `planned`, `running`, `completed`, `failed`, or `cancelled`. Record scientific outcomes separately as `not assessed`, `supports within scope`, `does not support`, or `inconclusive`. A failed process can be useful operational evidence but cannot establish that a scientific hypothesis failed.

Track small results and the code that produced them. Keep large outputs externally with locators and checksums. Retain unsuccessful runs and negative conclusions in this same record, and link them to the affected question/decision before an implementation branch is removed.

For cloud/HPC work, Codex prepares the protocol, real contracts, resource estimate
and persistent evidence. Execute directly on a verified connected host only within
the owner-authorized scope, or prepare an owner-run packet when needed. A submitted
or stopped job is not a successful experiment; inspect its receipts and outputs.

- [E028: cached global-discovery repair and Oral GLM batching preparation](E028-global-discovery-repair/README.md)
- [E029: certifiable joint retrieval, completed common-version comparison and independent batching admission](E029-certifiable-joint-retrieval/README.md)
- [E030: root-safe, profile-supported biological bin construction with learning fixed](E030-supported-biological-bins/README.md)
- [E031: bootstrap-preserving learning and source-bound construction bridge](E031-bootstrap-preserving-learning/README.md)

- [E034: BAM-supported genome-graph representation](E034-genome-graph/README.md) — completed pilots; insufficient Oral support, conditional comparison NOT_ASSESSED; scratch released

- [E035: confidence-aware hierarchical taxonomy and pooled-support reassessment](E035-confidence-taxonomy/README.md) — local preparation; no community outcome

- [E037: native taxonomy admission and common comparison](E037-native-taxonomy/README.md) — frozen E035 science; separately authorized native gates

- [E038: indexed taxonomy for E009](E038-indexed-taxonomy/README.md) — Metabuli local qualification and one prepared matched recovery test

- [E040: Oral taxonomy transfer and native SemiBin2 references](E040-taxonomy-and-native-references/OPERATIONS.md) — three admitted comparisons and recovery localized by length, eligibility and candidate fragmentation
- [E041: Marker-seeded cross-bin recovery](E041-marker-seeded-cross-bin/README.md) — a common cached candidate-generation comparison with E031 learning fixed
- [E042: Whole-anchor bin completion](E042-whole-anchor-completion/README.md) — fixed-E031 cached test with atomic parents and fragment donors
- [E043: Competitive genome assignment, proposed local implementation](E043-competitive-genome-assignment/OPERATIONS.md)

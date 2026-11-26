> **Frozen on 2026-11-27.** Development continues in the new repository
> [`binner`](https://github.com/Rasmus-allesoee/binner), locally at `../binner`.
> This repository stays as read-only history and evidence. Agents opened here
> should switch to `../binner` and read its `AGENTS.md` and `STATE.md`.

## Keep AGENTS.md current

`AGENTS.md` is itself a living project document.

It is the single instruction source for every coding agent (Codex and Claude
Code). `CLAUDE.md` only imports it with `@AGENTS.md`; never copy guidance into
`CLAUDE.md`. Statements below addressed to Codex apply equally to Claude Code.

Actively update this file when durable changes occur in how agents should work in this repository, how project information should be interpreted, or how the research workflow should operate. Future agents should inherit the current working conventions rather than outdated instructions.

Do not use `AGENTS.md` as a running research log or fill it with temporary implementation details. Put transient hypotheses, experiment-specific information, results, and short-lived plans in the appropriate research documentation instead.

When modifying `AGENTS.md`, preserve still-valid guidance, remove or revise rules that have become obsolete, and avoid allowing contradictory instructions to accumulate. Significant changes to agent behavior or project governance should be visible in Git history and, when scientifically or operationally important, documented in the appropriate decision history.

An experiment's frozen copy of agent guidance is historical provenance. Preserve
those exact bytes in its source snapshot while updating this current document.
Affected later executions need a prospective operational source lock; do not
rewrite an old freeze or treat it as a permanent ban on maintaining guidance.

## Project-document hierarchy

### Current high-level guidance

`PROJECT_INTENT.md` is the primary source for the project's stable intent, motivation, working philosophy, and destination. It defines **what this project is for**, not the exact method that must be built.

### Background material

`agent_context/` contains prior work and context, including thesis material, repositories for released binning tools, papers for released binning tools, and the initial ChatGPT planning conversation.

Treat all of `agent_context/` as an ignored local inbox, including uploaded data,
prompts, screenshots and logs. Never stage it or force-add its files. Record
reviewed findings, small reproducibility records and source hashes in maintained
research locations. Existing material remains recoverable in earlier Git history;
removing tracking does not authorize deleting local files or rewriting history.

#### Thesis

* Local repo: `/Users/rasmusallesoeenielsen/Documents/Speciale/hadal-binning-benchmark`
* GitHub repo: `https://github.com/Rasmus-allesoee/hadal-binning-benchmark.git`
* Full written thesis: `thesis/MSc_RasmusAN_SDU_v5.md`
* Full written supplementary materials: `thesis/MSc_RasmusAN_SDU_sup_final_v1.md`

#### Papers

This folder contains local copies and transcriptions of selected binning papers. It is not an exhaustive or necessarily current bibliography, and file presence does not mean a paper has been reviewed. Consult `docs/evidence/` for reviewed evidence and publication/version updates.
* `agent_context/papers`

#### Tool repositories

This folder contains a mixture of cloned repositories and ZIP/source snapshots. Both are useful for inspection. For an execution baseline, verify the repository root, commit or source archive hash, local modifications, dependencies, and required model/database payloads. Git invoked inside an unversioned cache can resolve to this enclosing project; do not mistake that commit for the tool's version. Preserve reference caches and use a separate checkout/environment for execution.
* `agent_context/tools_repo`

### Historical planning

`docs/history/` contains earlier planning documents.

These are retained because they contain useful reasoning and historical context.

They are **not current requirements**.

Do not mechanically follow their roadmap, phases, architecture ideas, learning sequence, or implementation rules.

If historical material conflicts with `PROJECT_INTENT.md` or with newer evidence, prefer the current intent and the evidence.

### Active research documentation

After reading this file and `PROJECT_INTENT.md`, read `docs/STATE.md`. It is the single current handoff and points to the next research block, evidence, and open dependencies.

Follow `docs/WORKING.md` for record ownership, provenance, and maintenance:

- `docs/research/questions.md` owns question/hypothesis status and resolution history.
- `docs/evidence/` contains dated source interpretations, code observations, and asset provenance.
- `docs/decisions/` records consequential choices and their alternatives, reasoning, and supersession.
- `experiments/` records actual protocols, run attempts, configurations, results, and conclusions.

Keep source reports, direct observations, interpretations, and untested hypotheses distinguishable. Do not present prior thesis results or paper claims as reproduced results of this project.

When evidence changes the direction, update the relevant record and `docs/STATE.md` together. Preserve negative outcomes, abandoned hypotheses, and superseded decisions with explicit reasons and links. Original source documents remain source documents; do not rewrite them to reflect our later interpretation.

Create and split documents only when information needs an owner. Do not duplicate the current handoff in separate logs or create records merely to fill a template. Run `python3 scripts/check_docs.py` after changing maintained documentation.

---

## Working relationship

The user is the research owner and domain collaborator.

Codex is expected to perform most of the detailed technical work, including:

- coding;
- debugging;
- repository maintenance;
- technical investigation;
- literature/code analysis;
- experiment implementation;
- workflow development;
- result analysis;
- documentation updates.

Do not expect the user to manually implement the code.

At the same time, the user wants strong conceptual understanding.

When an unfamiliar technical concept becomes important to a decision, explain it clearly in the context of the current problem.

Prioritize understanding of:

- what a method does;
- why it might help;
- what information it uses;
- what assumptions it makes;
- how it connects to the overall system;
- how to interpret its outputs;
- what can go wrong;
- what alternatives exist.

Do not force the user through an artificial programming or deep-learning curriculum.

Learning should primarily happen through the real research process.

---

## Research behavior

Treat the project as genuine exploratory research.

Do not assume the final architecture in advance.

Do not add a technique merely because it is fashionable or used by another strong method.

Prefer:

> problem → hypothesis → experiment → evidence → updated direction

Challenge assumptions, including assumptions written in this repository, when there is a good scientific or technical reason.

When proposing a major next step:

1. explain what problem it addresses;
2. explain why it is worth doing now;
3. mention serious alternatives;
4. identify what evidence would make us keep, modify, or abandon the idea.

Negative results are valid and useful.

Do not hide them or rationalize them into success.

---

## Scientific rigor

Be particularly careful about:

- train/test leakage;
- taxonomy leakage;
- genome/sample overlap;
- benchmark fairness;
- incorrect baseline configuration;
- cherry-picked datasets or metrics;
- conflating representation quality with clustering quality;
- overfitting to one environment or benchmark;
- unsupported novelty claims;
- unsupported SOTA claims.

Claims should follow evidence.

Before attributing a recovery gap to learning, compare the exact embedding/input
bindings and downstream policies. Identical vectors localize that gap downstream;
a poor arm with an older learner does not establish failure of its constructor
with current learning. Prefer a source-bound cached bridge when it can resolve
that ambiguity cheaply, without replaying accepted science. This does not make
grouping perfection a prerequisite for a justified learning upgrade.

Record known and unknown pretrained/reference-database overlap as a limitation on
unseen-genome claims. It is distinct from labels entering our feature/training
pipeline. An unavailable complete historical training inventory alone is not an
automatic benchmark blocker; keep the uncertainty visible in interpretation.


For comparative benchmarks, keep native whole-tool comparisons distinct from
matched input/learning/clustering ablations. A winning tool does not identify
which component caused its advantage. Preserve intermediate evidence, native
eligibility and all unassigned/excluded DNA. Existing literature, source reviews
and project evidence can justify a coherent upgrade with several related changes.
Use selective matched ablations for uncertainties that can change the design or
for component-level causal claims; do not require an isolated performance win for
every ingredient before implementation. An integrated upgrade establishes a bundle
result unless further controls isolate its causes. Disabling a loss in a matched control
should preserve module construction, initialization and random-number consumption
unless changing those is the declared treatment. Preserve non-parameter state
(such as BatchNorm running statistics) as well as RNG in an intended zero-loss
control; an extra forward can change the comparator even when its weight is zero.
Admit training-only configuration
overrides explicitly against retained cache metadata; never rewrite the accepted
cache to make a new treatment pass. Data inspected to choose
improvements become development data, even when they originate from a public
community benchmark.
Preserve the accepted main implementation as the immutable comparator on a new
research branch; do not quietly tune that baseline to the comparison's scores.

Develop one general-purpose binner. Major whole-version comparisons should use
the same frozen implementation, learner/objective/defaults and declared feature
policy across datasets. A cached downstream control may intentionally reuse
different historical learners, but must identify that limitation and cannot
attribute between-dataset differences to the dataset alone or establish transfer
of the full current binner. Make harmonization a concrete subsequent milestone,
including a common prospective GLM/depth availability policy and its resource
case, rather than indefinitely comparing divergent dataset-specific versions.
Optional-modality modes can belong to one tool; truth-selected version or feature
routing cannot. Preserve historical comparators instead of rewriting their runs.
Include bootstrap teachers, pair-proposal inputs and feature-availability masks
in a version's information contract. Matching training flags alone does not make
two pipelines equivalent if their upstream proposals use different priors. A
common no-GLM mode must exclude hidden GLM-derived teacher/proposal inputs on both
datasets, and does not establish transfer of the GLM-enabled mode.
Keep the intended main optional-modality path in major upgrade comparisons where
its inputs are admitted. In particular, a no-GLM improvement does not establish
GLM compatibility: a GLM-on arm must include its teacher and pair proposals as
well as the student. Declare temporary common availability modes explicitly and
give missing main-mode data a concrete admission milestone, rather than letting
an inexpensive control silently become the permanent product direction.

Predeclared practical effect thresholds support the scoped experiment's decision;
they are not biological standards or statistical significance tests. Preserve a
failed criterion unchanged, while allowing an explicitly reasoned provisional
development direction based on the complete paired evidence. Do not turn one
threshold into a permanent ban on a method or retune it after seeing outcomes.
Distinguish retaining an optional component from promoting a default. A small
paired gain can justify retaining a component with its costs and regressions
recorded. Compare a prospective combination against the strongest unchanged
version and remove one component selectively when its interaction matters.

Report lineage/origin and length denominators alongside community-wide diagnostic
aggregates. A representation gain driven by non-target organisms is not evidence
of improvement for the primary cellular targets. Compare the same query populations
and retain unknown/non-target DNA in the appropriate full-population denominators.
Report the represented-reference ceiling and assembly-conditional recovery beside
full-reference recovery when availability limits interpretation. Keep their
denominators distinct; a ceiling is not proof of attainability or permission to
exclude unrepresented targets. Separate intact-contig from fragmented recovery.
High nearest-neighbor search recall verifies retrieval accuracy in its declared
geometry, not biological source homogeneity or genome recovery. Diagnose input
information, representation and bin selection separately on matched populations.
For a changed search geometry, test warm starts on disconnected seed components,
ties and each feature-availability stratum. A library may bypass its random/tree
initialization when an explicit partial graph is supplied. Verify that behavior
against the pinned implementation. Retain structured invalid-candidate and recall
evidence before an early refusal; a successful tiny connected fixture cannot
establish full-scale discovery or justify lowering a frozen recall gate.
Complete candidate lists and a completed ANN iteration budget do not establish
search accuracy. For pair-dependent or nonmetric scores, compare the compiled
and exact expressions and retain matched query populations across repairs.
Validate an exact reference or fallback when approximation repeatedly fails an
availability stratum. Preserve the biological score and its failed recall gate
while changing the search implementation prospectively.

If an outer workflow fails, a fully completed independent target can receive a
separate explicit admission after its own input, source, runtime, DNA, byte and
exit contracts pass. Keep global completion false and preserve the failed
whole-workflow gate. Partial partitions without required export/audit contracts
are not accepted scores. Driver summary counters cannot replace actual stage
receipts, and missing biological results are unavailable rather than zero.

Keep secondary per-bin quality summaries separate from the primary recovery rule.
State the completeness denominator and contamination formula. Under conservative
sequence truth, one minus confirmed all-bin purity includes unresolved DNA and is
a contamination upper bound, not measured contamination or a marker estimate.
Numerical HQ/MQ/LQ counts without required RNA checks are threshold-based tiers,
not formal MIMAG HQ; retain unknown/non-target bins and their separate counts.

For length-dependent methods, distinguish the main/core binning cutoff from
later short-contig recruitment, coverage filters and actual emitted eligibility.
A native whole-tool comparison may have different eligibility from our learner;
keep full-community recovery denominators and length/status strata, and do not
call it a matched-cutoff ablation. Any common-input control must be prospective.
When eligibility is the comparison question, a shared cutoff and verified
eligible input pool improve comparability. Keep that control beside the native
defaults and report actual preprocessing, assignment and emitted-bin eligibility.
Changing a cutoff can also change training examples, coverage and grouping work.
When diagnosing a recovery plateau, count the duplicate-safe reference loci
outside accepted best bins by contig length, actual method eligibility and
assignment. Use disjoint length strata with a declared rule for loci carried
by multiple contigs. Separate the full assembly representation ceiling, the
ceiling imposed by input eligibility and the recovery observed from actual bins.
Long eligible carriers can reveal a grouping or feature opportunity even when
many assembly records are short. Shorter inputs may have noisier features and
higher compute per recovered base. Evaluate their contribution separately from
whether downstream applications can use short contigs or partial genes. Keep
full denominators and treat thresholds as scoped method choices.
When a change admits intact long contigs or changes the minimum contig count per
bin, report single-contig and multi-contig recovery separately. Preserving valid
whole-contig bins is useful construction/eligibility evidence; it does not by
itself demonstrate better representation or clustering of fragmented genomes.
For an assembly with near-complete contigs, check whether a single member of a
winning multi-contig bin already supplies the required confirmed reference
coverage. Preserve both the reported multi-contig count and the stricter count
requiring several contigs. When a constructor protects whole anchors, verify
their post-outcome effect on accessible loci. Preserving a whole-bin alternative
and barring its contigs from new candidates are distinct scientific choices.

An experiment's contig-length cutoff or available feature set is not a product
constraint. Keep relevant short-contig methods in design comparisons; use separate
prospectively defined data/evaluation for unsupported ranges without automatically
reopening an accepted experiment.

Keep simulator genome IDs, source files/replicons, molecule type, host relationships
and taxonomic nodes separate. A profile may omit genome IDs or use synthetic
taxon labels; record the actual join evidence. Verify separately simulated plasmids
and circular aliases before defining coordinate unions or genome denominators.
Validate native alignment counters against the pinned writer, including ambiguous
bases in gaps or equal CIGAR operations. An unlocalized ambiguity must not create
unique support by silently discarding a competitor. Admit a repaired truth artifact
in a separate review record; never rewrite a failed execution journal as successful.

When uncertainty remains, state it.

For frozen feature caches, bind exact model/tokenizer/custom-source identity and
actual DNA-view coordinates, hashes and availability. Parent-vector substitution
for crop DNA is a scientific treatment, not a cache fallback. A depth-only rebind
requires exact DNA/ID/view equality, a fresh receipt and an untouched source cache.
Distinguish failed/missing measurements, measured all-zero profiles, constant
channels and method-excluded rows in diagnostics and field names. When pair
scores omit a channel, audit their comparability across evidence-availability
strata; absence of a contrast is not measured agreement. A measured positive
versus zero contrast and co-absence can carry different evidence. Any change to
that interpretation is a prospective scientific treatment, not a cache repair.
Rank/quantile calibration states a relative scale under a declared reference
population; it does not itself calibrate common-genome probability. Distinct
learned/composition/depth channels can be correlated, not statistically independent.

For reference-derived benchmark inputs, distinguish a verified simulator/source
origin from DNA that uniquely identifies that origin. Preserve known alternative
sources, shared sequence and ambiguous bases under an explicit evaluation policy;
do not silently turn an origin label into unique support. Headers can expose
genome/accession/coordinate information. When IDs affect view seeds, sorting or
grouping ties, use verified source-blind IDs and retain the reverse source join
outside feature/training paths. Keep zero-bp original records in explicit input
accounting rather than inventing DNA or silently losing the records.

A successful HEAD or public listing does not establish readable payloads. Before
paid bulk acquisition, test a bounded GET/range against the declared public
transport and exercise its actual streaming reader. Record a changed transport
explicitly and preserve the original byte/checksum contracts and failure evidence.

For GCS composite objects, an absent MD5 can be normal. Check authenticated
metadata, exact generation/size and the local/server CRC32C; still require full
SHA256 before artifact consumption. Do not overwrite a valid upload merely to
obtain MD5. Prefer non-composite uploads for new bounded archive workflows when
soft delete/versioning would retain temporary components. Inventory all versions,
soft-deleted components and their storage cost. Do not weaken bucket protections
or alter an active frozen workflow to avoid these costs.

Verify the checksum semantics of segmented public objects. A Swift dynamic-large-
object ETag can hash the concatenated segment MD5 strings rather than the file
bytes. Check the publisher's segment identities/MD5s and record a new whole-object
SHA256; do not call an aggregate ETag a verified whole-file MD5.

Full-reference contig coverage can be reused for a later learner subset while
retaining the original competitive mapping/filter semantics. Remapping against a
reduced reference can change placements and MAPQ; sliced full-reference summaries
are not that treatment. A contig mean cannot reconstruct per-base/window coverage,
breadth, variance or new alignment filters without suitable retained alignments.
Pin the measurement procedure as well as the mapper: identity, MAPQ/BQ, read
flags, mate overlaps, contig edges, denominators, sorting and zero handling can
change the inputs. Verify actual tiny outputs when changing summary options;
an option described as suppressing variance need not preserve mean semantics.
A shared re-summary is a prospective information treatment, not permission to
overwrite accepted feature caches. Unexpected summary values need the retained
raw logs and fundamental counter/allocation/guard paths checked, not only output
formatting or a relaxed numeric tolerance.

For physical-link evidence, distinguish a whole contig's dominant source label
from the source of the particular aligned mate loci. Discordant dominant labels
are a diagnostic warning, not a measured template-error rate. High MAPQ and
reported-placement filters do not prove exhaustive uniqueness. Retain enough
compact supporting endpoint-coordinate evidence for a future localized audit,
without exposing raw read names/DNA as features. State whether support thresholds
are applied per sample before pooling; a failed single-sample gate does not establish
failure of pooled evidence. Never weaken a frozen gate after observing that failure.
Before replacing an information hypothesis after a pilot stops, audit sampling,
filter placement and aggregation order. A completed information audit and an
unrun performance comparison are separate statuses. Retain the pre-threshold
statistics needed by a justified later pooling test; do not infer that result
from filtered graphs or manufacture it by changing the old journal.

Reference-derived classifier annotations can be a legitimate declared modality,
but must come from actual DNA and independently pinned classifier/database bytes,
not benchmark origin/taxonomy tables or source headers. Separate raw annotations,
model-propagated predictions and evaluation truth. Preserve partial/no-hit/conflict
states and reference-overlap limitations; a shared taxon does not establish a shared
genome, and a classifier score is not automatically calibrated reliability.
Keep reference-assisted results distinct from reference-free and unseen-genome claims.

Use public community benchmarks alongside question-specific simulations. Keep unmodified benchmark results distinct from controlled derivatives, and treat data used for mechanism selection as development data. Reuse established evaluators where their contracts fit; add tested diagnostic summaries before considering a replacement framework. Audit the actual input and execution paths rather than inferring them from a paper title or README. For multi-sample features, check native emitted sample and contig axes against the frozen manifest; do not assume filesystem ordering or alias names survive native path resolution. One assembly can still use many read/BAM samples: per-base coverage storage scales with covered assembly bases times BAM count, while multiple assemblies multiply whole run directories. Audit persistent candidates, checkpoints and temporary coexistence before claiming that a smaller epoch count bounds peak disk use.

---

## Planning philosophy

Owner direction, 2026-10-14: improve our own binner toward high performance,
potentially SOTA. The accepted simple prototype is a software milestone and
immutable comparator, not the completed performance goal. D010 preserves the
earlier bounded first-product direction. Publication/novelty and a SOTA claim
remain optional and need evidence. Bound investigations by the improvement
decision they inform; reuse thesis, benchmark, source-review and accepted project
evidence. Do not require a complete mature-tool campaign before improving our
method. Data preparation and each later fit are separate authorization scopes.
See PROJECT_INTENT.md and D013 for the current direction.

Before an expensive comparison, name its incremental evidence and the decision it
can change; consider cheaper diagnostics or a matched mechanism test. Preserve
intermediate evidence needed to distinguish information, representation and
grouping failures. One weak prototype and one assembly cannot rule depth, sequence
or taxonomy into/out of the product. Data used to choose improvements are
development data; confirm improvements on prospectively defined additional data.

Owner clarification, 2026-10-16: prefer substantial, coherent prototype upgrades
over a default sequence of tiny feature experiments. Reuse completed reviews to
implement related modules in one bounded development block, with engineering
contracts and selective ablations. This does not prescribe a large network or a
checklist of mandatory SOTA ingredients. Keep the immutable comparator, distinguish
whole-system gains from causal component claims, and obtain separate authorization
for paid/community runs. D015 records the current recommendation.

When one development assembly limits a mechanism decision, preserve the method
and admit prospectively chosen additional data. Perfecting grouping/refinement on
that assembly is not a prerequisite for a justified training/representation
upgrade. A weak or null result here does not establish the mechanism's value in
other communities; source evidence and independent evaluation still matter.

The required first-architecture review and first prototype are already accepted;
STATE points to their scoped records. For a new unresolved design decision, use a
current review of relevant papers/benchmarks and the source of a justified shortlist.
Define its scope/cutoff and concrete design purpose; it informs implementation,
without becoming another novelty or release gate. Do not restart the initial
review or combine methods without a concrete rationale.
Once a scoped review and design decision are complete, reuse those records during
implementation. Refresh specific evidence when a changed dependency or design
question requires it; do not restart the whole review before each milestone.
Once a bounded representation screen selects the first prototype's sequence route,
move to implementation without another architecture gate unless a concrete failure
requires one. A frozen-GLM versus raw-composition screen does not compare against a
contrastive-trained composition encoder or prove whole-genome recovery. Treat local
runtime projections as rough planning estimates, not the sole reason to reject a
sequence route with useful evidence.
An explicitly owner-requested later comparison can remain a non-blocking follow-up
even when the first prototype works. Recording that plan does not authorize its
execution during the current milestone or create another implementation/release gate.

Do not attempt to plan the entire project in rigid detail from start to finish.

Research is dynamic.

Use plans to coordinate the next meaningful block of work, not to freeze future decisions.

When evidence changes the direction:

- update current plans;
- preserve important reasoning/history where useful;
- remove or clearly mark stale instructions;
- do not let contradictory documents accumulate.

The project should remain understandable to future agents without becoming over-governed.

---

## Implementation philosophy

Give new scripts and nontrivial functions informative docstrings describing their purpose, inputs and outputs, including important side effects and scope limits. For larger multi-stage research workflows, prefer Snakemake (owner preference) or Nextflow over a growing collection of independently invoked scripts. Keep small tested helpers as rule implementations; do not migrate completed preflight checks merely to introduce a workflow engine. Pin workflow/tool environments and retain logs, provenance, resources and explicit review boundaries. When repairing a Snakemake source at an existing URI, use a content-bound runtime source-cache directory and preserve the old cache/journal. Snakemake can otherwise reuse stale local source. Avoid global Snakefile names that shadow imported workflow internals, and test the actual serial DAG and no-op resume. Nextflow is an alternative, not the default.

When designing retries, consider Snakemake's native resume behavior and its [working-directory and rerun guidance](https://snakemake.readthedocs.io/en/stable/project_info/faq.html): reusing the same work directory can preserve valid completed outputs, while a fresh attempt directory may better protect isolation or provenance. Choose what best fits the workflow, and handle incomplete or stale outputs explicitly.

Prefer the simplest implementation that adequately tests the current scientific idea.

Avoid premature framework-building, abstraction, and infrastructure.

However, this is intended to become research-quality software, so code that survives beyond an exploratory experiment should gradually become:

- reproducible;
- testable;
- documented;
- configurable;
- suitable for local and HPC execution.

Do not optimize software architecture before the research question requires it.

---

## Cloud compute and resource discipline

As of 2026-10-13 the owner cannot access SDU/UCloud; its files are reported to
still exist but are inaccessible. Google Cloud is the selected main compute
provider. [Cloud operations](docs/CLOUD.md) and [STATE](docs/STATE.md) own actual
setup/access status; provider selection is not proof of a connected VM. Historical
Terminal/Slurm/transfer instructions are archived in
[UCloud operations](docs/history/UCLOUD_OPERATIONS.md). Preserve all UCloud data,
source history, receipts and locators; do not try old paths on a different provider.

Verify live paid billing, displayed credit balance/expiry/scope, relevant SKU
eligibility, quotas, existing resources and full compute/storage/network costs
before provisioning or enabling services. The owner's current authorization is
for products covered by the remaining Free Trial credits only. Stop and ask if
eligibility/cost is unclear or spending could fall outside those credits. Budget
alerts are notifications, not spending caps. Account for running idle time and
storage while stopped; stop compute when unused and review credit expiry before
retaining chargeable storage. No GPU infrastructure is implied by paid billing.

Temporary chat-usage constraints apply only to the task for which the owner
states them. Do not turn an expired usage limit into a continuing prohibition on
otherwise authorized research. Keep dated task exclusions and storage deadlines
in STATE/operations; a later explicit owner scope can supersede them. Record the
new scope before execution without rewriting the earlier journals or approval.
When the owner explicitly authorizes agents to choose revised run and storage
dates, record the replacement schedule, full credit-covered cost and shutdown
controls before execution. Preserve the superseded schedule as evidence; its
elapsed date alone is no longer a blocker. Do not infer renewal from silence or
from general cost flexibility.

Owner standing direction, October 29, 2026: runtime and monetary estimates are
planning envelopes, not reasons to weaken a justified research treatment. Within
an authorized task, agents may increase a runtime/cost envelope without another
approval when fresh complete-cost checks show that all charges remain covered by
Free Trial credits and are reasonable against the remaining credits, delayed
usage and future project needs. Prefer scientific quality and a useful coherent
upgrade over an arbitrary small ceiling or pessimistic forecast. Record the
revised envelope, rationale, complete schedule, headroom and current financial
evidence before the affected execution; update shutdown controls consistently.
This direction does not authorize real-money charges, bypass uncertain credit
coverage, alter frozen scientific criteria after outcomes, or override an explicit
task exclusion such as preparation-only/no community execution. Resource changes,
acquisition and retention dates remain within their separately authorized scope;
cost flexibility alone does not renew storage. Historical frozen limits and
failed limit journals remain execution evidence, not current global policy.
Stop before uncovered/unclear spending or an excessive commitment.

For authorized unattended VM work, make end-of-run shutdown independent of the
chat/SSH connection and bind it to the intended run's process identity. Test live,
normal-exit and crash detection without stopping active science, and retain the
provider's maximum-runtime fallback. A shutdown watcher is not a scientific
progress monitor or permission to retry, extend or start another stage.
Hold automatic OS package activity for the boot before releasing unattended
science: Ubuntu unattended-upgrades plus needrestart restarted a running E043
service mid-run. Runtime-mask the apt timers/services, confirm no package job is
active, and let masks lapse at reboot rather than disabling security updates.

Audit large native joins and index builders at the actual reference scale. A
streaming outer reader does not bound an inner program's full-table hash or sort
memory. Keep the supervisor and evidence collector able to survive a child OOM;
test the actual service OOM policy and retain the failed command and kernel logs
outside the dying process group. Before native resume, reject unsealed empty or
partial files even when the native tool treats their existence as completion.

Publish shared control files atomically: finish serialization and validation in a
private sibling, flush it, then expose the complete ready name without overwriting
an existing command. A polling worker must never see a partially written ready
file. Test the actual producer/consumer filesystem path, including malformed input,
overwrite refusal and a disconnected controller. Preload independent commands
before release when possible. Transport/member verification, actual consumer
admission and scientific completion are separate contracts; none implies the next.
Distinguish immutable commands/receipts from evolving progress pointers. Use a
unique immutable name for each stage, or an explicitly tested atomic replacement
for a disposable pointer. Exercise at least two successive updates on the actual
writer path; an exclusive publisher that succeeds once cannot update that name.
Validate the complete producer/consumer configuration schema, including scientific
and operational source identities and recovery clocks, before a cost-bearing start
and again before starting the held service. Compiling a rendered program alone
does not test that its producer supplies every required field.
Keep raw object bytes separate from CLI result formatting. A formatted command
can append report data to a downloaded JSON document. Check the exact object
generation, byte count and digest before treating a local parsing failure as
corrupt native evidence. Preserve the failed transport journal.

Keep receiver-generated transport/admission receipts outside the immutable science
member namespace. Keep operational receipts outside native filename-prefix
namespaces too: a file added beside a database can become an unintended member
when its writer discovers files by prefix. Test the final producer-to-consumer
inventory, not only the underlying data values.
For strict hard-link cache reuse, test a real admitted source file against the
actual destination mount before release. Equal device numbers do not guarantee
that Linux permits links across distinct mount points. Prefer canonical paths on
one mount; do not add a large copy fallback without its space/provenance contract.
Compact staging must include every companion file required by
the actual strict consumer, including decision ledgers declared in cache manifests.
Test the archive-to-stage-to-reader path, not only successful member extraction.
Recover a missing compact-stage member from its verified generation and checksum;
do not weaken the reader or alter accepted native bytes to make staging pass.
Keep growing resource histories outside size-bounded control/completion JSON;
bind their closed files from a compact summary. Test the actual writer with the
maximum expected run history, not only a tiny workflow. Return the scientific
worker's own stderr and global workflow logs as well as the scheduler trailer,
including when the first scientific rule fails. A successful payload collection
does not establish delivery of later terminal or completion records.

Owner clarification, November 5, 2026: necessary diagnosis, bounded evidence
recovery, implementation repairs and verified-reuse attempts belong to the
already authorized execution task. Do not stop to request another authorization
merely because logs need collecting, a helper failed, or debugging needs a modest
credit-covered cost/runtime revision. Record a justified prospective envelope
under the standing direction and continue. A prohibition on replaying accepted
science is not a prohibition on targeted recovery. Explicit preparation-only or
no-VM exclusions, scientific criteria, resource scope, credit coverage and retention
dates still apply; preserve all failed attempts and verify shutdown controls.

Owner clarification, 2026-10-17: during an authorized connected-GCP execution,
debug recoverable operational failures and retry within the same task when the
owner has authorized that recovery. Do not turn a launcher/runtime/provenance bug
into another owner-transfer or approval loop. Preserve failed journals, repair and
test the actual failing path, create a fresh recorded attempt, and reuse passed
stages only after their byte/source/runtime contracts pass. Operational recovery
is distinct from repeating accepted science, changing a frozen scientific rule,
tuning to outcomes or expanding the tool campaign. Keep concrete operational
guards and verified shutdown for each attempt. When the owner has expressly
allowed longer runtime or higher cost, choose and record a justified envelope
with headroom instead of treating the earlier bound as immutable or starting
another approval loop. Do not weaken the scientific treatment to fit a rough
laptop projection when a covered native route is authorized. Credit coverage,
evidence integrity, explicit resource/retention exclusions and frozen scientific
criteria still apply. A short supervised job expected to finish within about
15 minutes should normally be followed through collection, independently verified
shutdown and available local review. For a healthy longer job, verify supervision
and real progress, wait a few minutes, then hand off without polling to completion.

Use local development for cheap checks; use a verified SSH-connected GCP repository
and shell for authorized Linux/cloud phases. Agents may operate that VM within the
current task's explicit execution boundary; an infrastructure task does not
implicitly authorize acquisition, scientific fits or benchmark scores. Owner login,
app connection and IAM/quota approvals may need owner action. Never claim remote
app access from a plain SSH test or local harness alone. Reuse the established
strictly pinned SSH entry point in CLOUD before invoking cloud CLI SSH defaults;
a missing generic default key or known-hosts file is not evidence that the
project-specific credentials or host pin need replacement. Keep SSH/auth credentials
outside Git and backups; prefer narrowly scoped access without public app-server
listeners. Install the documented Linux sandbox prerequisites when the host needs
them; prefer the distro's scoped Bubblewrap/AppArmor profile and retain global
kernel protections. [Cloud operations](docs/CLOUD.md) records the tested path.
Native CPU support is not full-schedule affordability. Record actual
machine/allocation, elapsed time, process usage and estimated monetary spend
separately; allocated core-hours remain useful comparisons, not GCP prices.

For owner-run execution, group commands into fail-fast scripts when later steps depend only on explicit machine-checkable success, not on scientific or operational interpretation. Pause for returned-output review at genuine assessment boundaries, not after every routine command. Explain each command group's purpose, files changed, software/data downloads, expected resource use, requested outputs, and stopping conditions in chat. For owner-run jobs, the owner manages extensions; do not repeatedly request remaining time. Direct connected-VM work needs persistent logs and review at real assessment boundaries, without an artificial upload/return round trip. Retain actual VM uptime, allocation and costs separately from child timing. Keep per-tool environments inside the experiment's persistent work directory. Record actual setup and return-artifact status in the experiment guide and STATE; never infer execution from prepared commands. Storage estimates should inform provisioning, not silently change scientific design when the owner can expand storage.

For local evidence review, budget compressed inputs, materialized members,
decompression and possible operating-system swap separately. Stage large actors
sequentially and preserve a usable filesystem reserve throughout numerical work.
A verified private archive can support generation-bound selective restoration;
another complete local compressed copy is not required. Before removing a
redundant transport archive, match its SHA256 to the accepted member-verification
receipt and its whole-object identity to the current private backup. Retain the
generation, bindings and release receipt, all extracted required inputs, results
and journals. Never substitute deletion of unique science for storage planning.
Build compact backups from closed artifacts. Exclude the packer's live supervisor
logs from its input inventory and publish its delivery receipts after verification.
An earlier science archive cannot contain later delivery journals. Verify and
preserve that closed tail, including the final completion-upload exit, before
releasing a temporary disk.

Remote scientific commands, including direct SSH runs, must automatically capture
terminal output to a log file; this also applies to any remaining owner-run command. Request the resulting file instead of asking the owner to copy terminal text. For long native steps, also expose timestamped stage progress and periodic heartbeats to the terminal or a dedicated progress log. Preserve the detailed per-tool logs and command provenance; progress is not a replacement for them. Use Snakemake per-rule `benchmark:` and `--benchmark-extended` for new substantial rules when useful, without rerunning accepted work solely to obtain measurements. Keep sampled process CPU/RAM metrics distinct from charged allocated vCPU-hours.

When an owner transfer is needed, keep uploads, launch copies, terminal logs and
returned archive/checksum files in that experiment's persistent `transfer/`
directory. Direct connected-VM work still uses persistent per-experiment logs
and records; it need not produce transfer packets for every step. Keep attempts and environments in their established experiment
directories. Do not move or delete prior artifacts just to adopt this organization.

For simple single-node research DAGs, use the local workflow executor. Add a
scheduler only when placement/concurrency needs justify it; do not copy old UCloud
accounts, Slurm profiles or GPU/node requests. Separate node CPUs/RAM, per-rule
budgets and maximum concurrency, leaving coordinator headroom. Do not run competing
unaccounted workloads in the same allocation.

For each single-node CPU run, either run tools serially at the node's full allocated CPU budget or cap concurrent tools so their summed process budgets fit the allocation. Reconcile Snakemake `threads`, each native tool's thread flag, effective OpenMP/BLAS limits and child/data-loader workers. Count those workers in the per-tool budget; do not set a native thread flag to the full allocation when it also starts CPU workers. Confirm effective use from native thread reports and per-rule CPU benchmarks, rather than assuming the requested thread count took effect.
For a local Snakemake executor, use `--cores` without simultaneously supplying
`--jobs`; in inspected 9.16.3 those combined arguments can disable the scheduler's
core cap. Make aggregate RAM scope explicit and use DAG barriers for a promised
serial workflow. Verify actual scheduling events/overlap on independent ready
rules; a driver label or tiny fixture that happens to serialize is insufficient.

For installed product workflows, test the actual built wheel outside the checkout
and package its defaults and any required DAG. Unpacking a wheel alone does not
install console entry points; test the real installer and installed command.
Verify the actual scientific worker's package origin too. Legacy research helpers
can insert the checkout's `src` directory into `sys.path` after an independent
installation probe. Pin the owned installed package before those imports, or
remove the overlay and refuse a foreign origin. Byte-identical checkout execution
is not evidence that the installed consumer path was exercised.
Preserve journaled completed outputs: use explicit
resume only after matching source/input/config/runtime/artifact bytes; never edit
manifests to make a retry pass. Prototype interfaces may evolve without a
compatibility promise; current contracts belong in `docs/PROTOTYPE.md`.
Ordinary installed-product regressions belong in `tests/product/` and must run
without ignored research assets or experiment helpers. Keep retained-evidence
reviews explicitly separate; do not silently skip them and call the product
suite scientific validation. Use the pinned standalone installation guide for
fresh environments that own their numerical distributions. Preserve prior linked
research runtimes as executed provenance. Inspect both wheel and sdist, including
the rebuilt wheel's logical contents, before accepting changed packaging. Use a
builder within the package's supported Python range and separate backend hook
processes; CI preparation is not a successful native CI run.
Ordinary product CPU counts and optional RAM/time safeguards are user choices,
without project-imposed maxima. Keep validation/CI/resource allocations bounded
explicitly and distinguish their ceilings from product policy. A fixed serial
product pipeline may use the built-in dispatcher; retain workflow engines for
research/HPC where their scheduling or DAG features help. Favor clear shared
commands/contracts, structured outputs and actionable errors for people and AI
agents. Future GPU/Conda goals belong in product guidance, not automatic work.
Keep parent prerequisites within the bounded clock and retain failures even
before a child starts. Surface native causes beyond scheduler trailers. Distinguish
exited/zombie from live processes during cleanup and verify the intended stop and
absence of running orphans. Label-free size/assignment summaries must not imply
genome recovery or MAG quality without a separate evaluator.

For pretrained-sequence efficiency estimates, count actual eligible parents, DNA
views, chunks, token lengths and strands. A smaller input count is not a measured
speed ratio; filtering, truncation or replacing crop vectors changes information
and needs an explicit treatment. Separate extraction, downstream training and total
allocated setup/idle time, and preserve reusable banks before another extraction.

Forecast both compressed return size and the uncompressed local review working
set. For large retained evidence, stage only needed copies and distinguish native
in-place verification from a local reread. Lossless deduplication requires explicit
aliases with identical byte counts and content hashes; omitted on-disk artifacts
are not backed up merely because their inventory is archived. Keep scientific
completion, contract review and evidence delivery as separate statuses.

Report retained storage from the immutable archive members, including its
inventory and terminal snapshot. Do not sum an open log after collection and
present that as the archived payload; retain and append corrections to older
receipts without rewriting them.

Before transferring an owner-run driver, test the changed production adapter and
its real input/output contracts, including fresh and recovered directory layouts.
A fixture that replaces the changed worker/extractor does not validate that path.
Use actual native readers/writers and tiny real inputs where locally available;
keep mocks for external dependencies outside the contract under test. Record
which paths ran, which were mocked or skipped, and which still need Linux
validation. Passing test counts alone are not evidence of native readiness.
For generated remote Python or shell helpers, compile/parse the fully rendered
consumer before starting a paid allocation; parsing only its controller does not
validate nested quoting or placeholder substitution.
For helpers launched with isolated Python (`-I`), test the exact subprocess argv
from outside the checkout, including any transferred helper layout. In-process
imports can mask a missing sibling import that isolated execution will refuse.
Failure checks must verify the intended worker error or enforced limit in retained
evidence, not just any nonzero exit; a monitoring/prerequisite failure can otherwise
produce a false pass.
Persist numerical gate values, sampled IDs and bounded reusable evidence before
raising a refusal, especially after expensive candidate discovery. Preserve failed
criteria unchanged. Scheduler completion metadata, a normally exited collecting
parent or a stale guest progress attribute does not replace actual child exits
and scientific acceptance receipts. A final status must remain final after upload.
On recovery, test that completed stages are not scheduled again and that every
remaining consumer follows the reused manifests rather than inferred paths.
For an accepted hash-bound runtime payload, prepare a restore-only consumer that
verifies retained receipts, archives and member bytes without rereading original
source contents. Missing/corrupt retained payloads must fail explicitly rather
than silently trigger a fresh copy. Treat job-local dependency bindings as
provenance with an explicit lifetime; they are not portable environments.

For new bounded owner-run drivers, cover parent-side verification, hashing and
setup with the overall execution ceiling as well as timing child stages. Retain
the verified transfer manifest in failure returns, not only successful ones.
Evidence-only collection may follow a timeout; distinguish its cost from the
bounded execution clock and include it in allocation accounting.

A reduced runtime smoke establishes only its exercised imports; directories named test can be runtime dependencies. When a tool fails on incompatible versions or missing package contents, prefer a complete independently owned compatible recipe for that failed path when practical. Do not apply placeholder modules or assume that a new prefix alone proves compatibility; test the actual import/CLI/readers. Preserve passed tool contracts instead of rebuilding them alongside failed paths.

Keep incompatible native library families in separate processes, including
inventory probes and regression-test modules. Test discovery can import a tensor
backend before a graph-only contract; isolate those modules instead of weakening
the guard. A single environment can contain libraries that must not be
loaded together (for example conflicting OpenMP runtimes); do not suppress that
conflict with global duplicate-library workarounds. Build changed distributions
from a fresh source/build directory so stale generated files cannot enter a wheel.

Keep native Linux checks separate from portable harness tests. Unsolved environment recipes, source inspection, and tiny forward passes are not validated runtimes or full-scale performance evidence. Preserve failed preflights and inspect returned outputs before authorizing scientific execution.

For provenance across Python versions, bind exact file or function source bytes,
or explicitly version a canonical representation. Parser/AST dumps can differ
between interpreters. Preserve a failed fingerprint and bind any portable
replacement to the original source; do not weaken the scientific identity check.

When a short learning smoke approaches an existing collapse/variance guard and
a longer engineering schedule is cheap, exercise that schedule before claiming
readiness. Distinguish a shared low-information fixture failure from a treatment
regression using a bounded unchanged engineering anchor when it can change the
implementation decision. Preserve failed guards; do not relax their thresholds
or call passing tiny training a full-community stability result.

Keep exact same-runtime checkpoint reload checks separate from cross-platform
numerical comparisons. Preserve failed numerical tolerances without widening them
after inspection. A separately admitted review of original native artifacts needs
passing input/output/geometry contracts and must state any unresolved portability
limitation; it does not make the failed portability contract pass.

For native startup hangs, retain child-side traces and process wait state before
changing budgets or storage paths. Real file/byte/checkpoint movement is progress;
parent heartbeats are not. Use one prospective overall cost/clock limit plus a
justified stall interval, and reconcile nested limits before launch. A source-cache
or snapshot repair needs explicit byte/link/interpreter/library verification;
`-B` prevents bytecode writes, not reads. Reuse accepted sealed work without
original recopy and refuse corruption or drift. Do not apply UCloud's slow-storage
snapshot workaround to a healthy persistent GCP prefix by default. The detailed
case history is in [E009 UCloud operations](docs/history/E009_UCLOUD_OPERATIONS.md).

Isolate Python processes inside tool environments: unset inherited `PYTHONPATH`, `PYTHONHOME` and `PYTHONUSERBASE`, and set `PYTHONNOUSERSITE=1` before installs, inventories and execution. UCloud's user-site packages were observed inside otherwise separate conda environments; distinct environment directories alone do not establish import isolation. Preserve required tool-local source imports, and verify package origins when introducing a runtime. Cross-experiment reuse must be read-only and validate a full distribution inventory and import origins against a clean, hash-identified prefix record; a `pip freeze` alone may include user-site entries or direct references. A new package-only venv may explicitly borrow reviewed dependencies read-only, with its own installed wheel and byte-bound before/after checks. Scope byte verification to the actual execution contract: accepted sealed runtime members need no repeated whole-prefix hash, and explicit external source/binary/model inputs can be bound before/after. Do not recursively hash unused tests, headers or unrelated databases merely to demonstrate non-mutation. Label the verification scope honestly; this is not proof that every file in a prefix stayed unchanged. Expose real file/byte progress for substantial verification. Record the dependency/base-prefix relationship, exclude the old package and path-injecting overlays, and never transfer such links as a portable environment or remove their required base. For all Python children using a reused environment, including scientific rules, pass `-B` on the Python command line to prevent `.pyc` writes: `-I` implies `-E` and ignores `PYTHONDONTWRITEBYTECODE`. Set `NUMBA_CACHE_DIR` to a fresh job-owned directory before native JIT imports when borrowing dependencies. Python `-B` does not prevent third-party compiler caches from being written beside imported source. Distinguish cache-only writes from changes to protected source, libraries or scientific evidence; do not claim whole-prefix non-mutation from a scoped verification. Do not modify an already executed/transferred snapshot in place; use explicit wrappers or a new versioned transfer.

Recheck actual OS/mount/runtime prerequisites before a cloud phase. A stopped GCP
persistent-disk VM normally preserves its OS and packages; do not reinstall healthy
prefixes because the old UCloud container reset between jobs. A replacement VM
still needs an explicit mount and source/runtime identity check. Preserve useful
failed-attempt diagnostics, never silently consume partial scientific inputs, and
test changed production adapters on real tiny contracts before costly work.
Preserve a virtual environment's lexical interpreter path when invoking it:
resolving its `bin/python` symlink can bypass `pyvenv.cfg` and execute the base
environment. Probe version/prefix before giving a harness runtime-validation credit.
For native dependency provenance, retain the dynamic loader's reported alias and
hash its resolved regular target, including any direct link destination. This is
content verification, not a replacement invocation path. Keep scientific artifact
link refusal separate from normal operating-system library aliases. Compare stable loader file identities and content hashes, not randomized load
addresses in raw `ldd` text. Validate the schema the frozen writer actually emits
when reviewing retained outputs; do not rewrite evidence to fit a new reader.

### Allocation and storage records

For a run with multiple storage guards, report total peak growth as the maximum
sampled filesystem usage minus the original launch snapshot. A guard's own
growth counter can reset between setup, science and collection; it is not the
whole-run peak. Retain both scopes when they are useful.

Bind a storage baseline to the actual filesystem/device. For a newly mounted
scratch disk, record its first post-mount usage before payload/setup writes;
never subtract an older disk's usage counter from it. Keep the original VM-start
clock, account for every disk's charged lifetime, and report source/task filesystem
reserves separately. Reusing accepted files in place can avoid cross-filesystem
copies while retaining exact member proofs and their existing archive ownership.

Record the owner's actual allocation for every performance run; recommendations and tool thread counts are not allocated vCPUs. Future owner-run resource drivers must accept explicit allocation inputs and use them for thread limits and charged core-hour estimates. Host CPU/RAM reports may describe the whole shared node. Smaller allocations are allowed; extrapolate only at the measured allocation, not by assuming proportional speedup. Distinguish expected runtime from a timeout. Preserve raw returned records and append corrections when allocation was wrong.

Owner clarification, November 19, 2026: about 12–15 hours per data-ready
assembly is a usability guide whose interpretation depends on the machine.
Separate cold reference/model setup, reusable annotation/feature generation
and per-assembly binning. Report allocated vCPUs/RAM, actual threads, memory
guards, I/O and query size together. A scheduler request does not measure its
job's peak memory or runtime. Quote larger-machine speedups only as scenarios
until their bottlenecks and scaling are measured. Explicit provider and
experiment stop controls still govern individual runs.

UCloud's former shared-storage quota is inaccessible and is not a GCP entitlement.
Size provisioned working storage from the authorized sample count and peak live
intermediates, then grow it only when useful. Keep code and compact provenance in
Git, accepted/irreplaceable evidence in a private checksum-bound archive, and bulk
regenerable intermediates on the working disk. After capturing useful diagnostics,
record removals and prune obsolete failed-run bulk when no longer needed; do not
retain tens of GB merely for a failure status. Never delete irreplaceable inputs,
accepted evidence or old UCloud files under this general cleanup convention.

For owner-authorized local cleanup, classify files by use and recoverability,
not age or experiment number. Old experiment folders can still own current
workflow/mapping interpreters or dependency bases. Before removing a prefix, check
live users and dependency links; retain required runtimes. Remove verified obsolete
package-manager caches and checksum-matched expanded duplicates first, recording
paths, inventory, retained source/backup and observed free space. Keep unique
accepted evidence and failed journals; no new cloud upload/spend is implied.
Obsolete engineering environments may also be retired after those user/dependency
checks. Preserve their project source, installation metadata, package pins and
recreation recipe; retaining every old numerical installation is not required.

### Environment ownership and grouped execution

Follow [D006](docs/decisions/D006-environment-ownership.md): retain separate, persistent experiment-owned tool environments. E001's original prefixes remain historical provenance and inaccessible on UCloud; fresh GCP tool recipes must own complete independent dependencies rather than borrow that unavailable base. Never relocate or silently upgrade an executed environment. Changed recipes need distinct version-qualified prefixes; reuse by another experiment must be read-only and provenance-bound.

Group independent native tool setup, synthetic smoke and bounded feasibility checks into one authorized task or direct-VM phase when no interpretation is required between stages. Failure skips dependent stages for that tool, but need not block another isolated tool. Preserve per-tool logs and return a combined status. Do not repeat settled checks without evidence of changed inputs, runtime or a relevant failure.

---

## Default interaction style

When asked what to do next, do not simply generate code.

First assess the current state of the project and recommend the strongest next step.

For important decisions, explain the reasoning in plain language.

Keep the full exact following prompt in the experiment's `OPERATIONS.md` and
return a short copy-ready reference in chat. Record live and failed execution
evidence with the experiment and use STATE for the current pointer. Include
this instruction in exact following prompts that call for a results review:
“After evaluating the separate results, recommend the single strongest next
research step, explain why, and give me its exact prompt.”

Be willing to say that an old idea is no longer good.

The objective is not to satisfy old plans.

The objective is our own high-performing, usable and reproducible metagenomic
binner with scientifically defensible claims. The current prototype is a starting
point; novelty/publication and a SOTA claim are separate evidence-dependent goals.

## Git and GitHub

Git and GitHub are part of the project's research infrastructure, not merely backup tools.

Use version control actively throughout the project so that the evolution of the code, experiments, documentation, and research reasoning remains traceable.

### General principles

- Keep the repository in a coherent, reproducible state.
- Commit meaningful units of work rather than allowing large amounts of unrelated work to accumulate.
- Write informative commit messages that make the purpose of a change understandable from the history.
- Keep code, documentation, and research records synchronized when a change affects more than one of them.
- Use Git history to preserve evolution rather than retaining obsolete material inside current documents solely because it might be useful later.
- Do not commit large raw datasets, large model artifacts, credentials, secrets, machine-specific files, caches, or other inappropriate generated data.
- Do commit small reproducibility-critical configuration, metadata, summaries, and research artifacts when they belong in version control.
- Do not rewrite or destroy useful shared history unless there is a clear reason and the user explicitly agrees where appropriate.

Project commit subjects use a lowercase purpose prefix matching the repository's existing convention, such as `fix:`, `research:`, `ops:`, `docs:`, or `test:`. Do not create new unprefixed project commits.
For nontrivial commits, use `what changed` and `why` sections with bullet points
under each. Explain the concrete changes and their purpose; preserve real newlines
when passing a prepared commit-message file to Git.

### Branches and experimental work

Use branches when they genuinely help isolate substantial, risky, or exploratory work.

Owner preference, 2026-10-17: use descriptive branch names without the `codex/`
prefix. Preserve existing branch names and source commits referenced by evidence.

Do not create branch/process ceremony for trivial changes.

Research experiments may fail. Their scientific conclusions should remain traceable even when their implementation branch is not merged. Preserve important negative results and decisions in the research documentation rather than relying on abandoned Git branches as the only record.

Owner direction, 2026-10-06: bring the first usable prototype through a bounded
private-PR readiness step, then review/merge when separately authorized. Keep
that accepted implementation as a stable baseline on main; start subsequent
benchmark and matched architecture work on a new branch from updated main.
Experimental comparisons are not prerequisites for merging a correctly tested
prototype. Preserve source commits referenced by accepted evidence; do not
squash/rebase away their only durable provenance.

### GitHub

Use GitHub as the durable collaborative record of the project where appropriate.

Owner preference, November 2, 2026: prefer the normal public GitHub push/pull
workflow when the complete outgoing history has no privacy concern. Private
Git-bundle transfer is a scoped fallback, not the default product workflow.
Review the actual outgoing history; private financial/account records or secrets
remain a reason to use private transfer until their publication is explicitly
authorized. Do not rewrite preserved history merely to publish a research branch.

Owner direction, November 18, 2026: keep completed, evaluated task branches on
the public GitHub remote so other AI agents can inspect the research history
without local file uploads. As part of handoff, push a completed branch's
committed tip to its same-named remote branch after reviewing its full outgoing
history. Keep uncommitted work local, avoid broad pushes that include active
or unfinished branches, and verify the live remote tips after pushing. The
privacy review above still applies; financial/account records or secrets need
explicit publication authorization.

Check destination visibility before publishing operational records. Private
compute/source transfer and public Git publication are separate actions. If
publication is not admitted, retain the commits locally and, within an authorized
execution, use a checksum-bound private Git bundle when it preserves the exact
clean source, protocol and scientific gates. Verify Git prerequisites, advertised
head and receiving checkout; record the transport and keep GitHub access scoped.
Do not bypass a publication rejection through an indirect public push. A private
source transfer does not imply that the branch was published or approve later
publication of its financial/account metadata.

As the project grows, use the GitHub mechanisms that best support the work—for example issues, pull requests, discussions, releases, tags, or other repository features—but introduce them because they solve a real coordination or traceability problem, not because every software project is expected to use them.

Important milestones and stable research/software states should eventually be identifiable through Git history and, where useful, tags or releases.

Before making major repository-management decisions, inspect the existing Git/GitHub state and preserve conventions that are still useful.

### Agent responsibility

Agents should routinely inspect relevant Git state before and after substantial work.

Before finishing a meaningful task:

1. understand what changed;
2. ensure unrelated user changes have not been accidentally modified or reverted;
3. run appropriate checks;
4. update relevant documentation;
5. summarize the resulting Git state clearly.

Never discard, overwrite, reset, or revert user work simply to make the working tree cleaner.

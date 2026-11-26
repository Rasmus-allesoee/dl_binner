# 2026-11-26: local storage cleanup, first pass

The owner asked for files with no remaining value to be removed: the Mac had
5–6 GB free of 466 GB, and the ignored `artifacts/` tree held 82 GB. This pass
removed only material that can be rebuilt from Git and has no unique science.

## Moved to the macOS Trash

The items were moved, not deleted, to
`~/.Trash/dl_binner-cleanup-20261126/` at their original relative paths. They can
be moved back until the owner empties the Trash. Disk space is freed only when
the Trash is emptied.

- **40 Python/conda environments, 12.92 GB.** These are the environments of closed
  experiments: E004–E009, D011, E014, E021 and E022. The rule was every environment
  of at least 20 MB not in the keep set, plus any small venv whose interpreter
  base was retired. [The inventory](2026-11-26-local-cleanup-environments.json)
  records each path, size, base and installed distributions. The recipes and
  package pins remain in each experiment's Git records.
- **scratch/e009-preparation conda package and solver caches, 2.2 GB.**

## Kept, with the reason

- **E043/E044 review chain:** the E039 review prefix and its interpreter bases
  `e033…/standalone`, `e021…/hybrid-owned-v2`, `e021…/hybrid-local-v5`,
  `e014…/multiview-dev5-v1`, `e014…/builder-v2` and `e010…/candidate-dev4-v3`.
  The plan kept the full `pyvenv.cfg` base chain automatically.
- **Environments the old test suite calls:** `e001-snakemake-test-env`, and
  `e005…/env-mapping-local` and `env-workflow-local`.
- **`gcp-workspace`:** the gcloud SDK and private config.
- **All experiment outputs, inputs, archives and journals.**

After the move, the review prefix imported NumPy 1.26.4, SciPy 1.13.1 and Torch
2.2.2. The test Snakemake (9.13.7), samtools 1.24 and the workflow environment
also started.

## Not yet decided

Exact duplicates over 20 MB amount to only 1.9 GB. The remaining space is held by
closed-experiment outputs and public inputs. Most E009+ outputs have private
archive copies in the 90 GB bucket; E001–E008 and D011 have none. Removing them
depends on the owner's repository and benchmark direction, so it is left for a
separate decision.

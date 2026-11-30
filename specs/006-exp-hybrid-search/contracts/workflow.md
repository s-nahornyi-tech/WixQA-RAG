# Contract: the workflow that makes the depth check and the experiment run

**Feature**: `006-exp-hybrid-search` | **Date**: 2026-11-30 | **Plan**: [../plan.md](../plan.md)

The change to `.github/workflows/acceptance.yml`, on top of spec 004's [contracts/workflow.md](../../004-exp-more-passages/contracts/workflow.md) (FR-012, FR-026). The DevOps agent builds it; research.md, section 8, gives the reasons.

## Labels

| Label | Made | Request read from |
|---|---|---|
| `run:baseline` | As today | Nothing |
| `run:<name>`, entry of kind `run` (or without `kind`) | As spec 004 | The entry `<name>` of `specs/<branch>/runs.json` |
| `run:<name>`, entry of kind `depth` | `python -m wixqa_rag retrieval depth --set golden-001 --index wixqa-001 --name <name>` | The entry `<name>`; it has no `config` and no `baseline`; the set and the index are fixed in the workflow |

For this feature: `run:depth` makes the depth check; `run:exp-hybrid` makes the experiment run with `--baseline` the run that `PROJECT.md` names.

## The first step: reading the request

Spec 004's step, with one more output, the kind. An entry of kind `depth` with a `config` or a `baseline` field, or of an unknown kind, fails the step before anything is installed, with an error that names the label.

## Making and recording a depth check

The same job and the same guarantees as a run (spec 004, "What stays as it is"): never `main` or another repository, the dataset fetched, the snapshots restored as they are, the checkout exactly its commit, the key only in the one step (and in the step that searches every file for it), the job's limit and concurrency group.

What differs for kind `depth`:

| | Run | Depth check |
|---|---|---|
| Command | `run make …` | `retrieval depth …` |
| Exit codes recorded | 0, and 3 (then the job fails) | 0 only: a check that stopped writes nothing |
| Check before recording | `run check --run <id>` | The command's own recomputation of its summary (it writes nothing otherwise); the recording step confirms that exactly the three files `depth.json`, `places.jsonl`, `summary.json` exist |
| Files committed | `evals/runs/<id>/` (3 files) | `evals/diagnostics/<id>/` (3 files) |
| Identifier accepted | ends with `-<name>` | ends with `-<name>` |
| Commit message | `chore(evals): record the run <id> (workflow run <n>)` | `chore(evals): record the depth check <id> (workflow run <n>)` |
| Artifact | `run-<name>` | `depth-<name>` |

The guard that lists which paths a recording commit may add accepts `evals/diagnostics/<id>/(depth.json|places.jsonl|summary.json)` for kind `depth` and nothing else.

## The marker `experiment`

On this branch, `checks.yml` and the scopes `example` and `full` add `and not experiment` again to their selection, from the first commit of the setup until the records of this feature and section 7 of `experiment.md` are on the branch; then it is removed in a commit of its own (research.md, section 10).

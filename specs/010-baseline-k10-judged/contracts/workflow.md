# Contract: the workflows of this feature

## What does not change

- `.github/scripts/read-run-request.sh`: no change. The entry `baseline-k10` of `runs.json` is of the kind `run` with `"baseline": false`; the entry `judge-001` is of the kind `judging` (data-model.md, "The request file `runs.json`"). `run:baseline` keeps its fixed request (FR-005).
- `.github/workflows/acceptance.yml`, jobs "make a run", "record the run" and "record the judging": no change. The run label types `run make` once without `--baseline`; the judging label judges the run that the line `- Baseline run:` names, with the calibration set of the line `- Calibration set:`. The provider key reaches only the step of `run make` or of `judge make`.

## What changes

The selection of tests only, for the marker `replacement` (research.md, section 5):

| Task | File | Change |
|---|---|---|
| T003 | `pyproject.toml` | the marker `replacement` (data-model.md); no selection changes |
| T021 | `.github/workflows/checks.yml` | the step "Tests": `-m "not provider and not real_data and not paid and not reranker and not replacement"`, and one sentence in its comment that names this contract and T035 |
| T021 | `.github/workflows/acceptance.yml` | the selections of the scopes `example` and `full`: `and not replacement` added; one sentence in the comment at the head |
| T035 | the same two files | `and not replacement` removed, in a commit of its own, after the run, the replacement, the judging and the texts are on the branch |

`git diff origin/main -- .github/` after T035 is empty.

## The labels, in order

| Label | Kind | Started by | Condition |
|---|---|---|---|
| `acceptance:full` | free | the testing agent (T016), then the DevOps agent (T021) and the coding agent (T035) | head on GitHub equals the local head |
| `run:baseline-k10` | paid, at most 1.00 | a person (T023) | the owner's go-ahead for this run (T022); `checks` green on the head; nothing left to push |
| `run:judge-001` | paid, at most 2.00 | a person (T032) | the replacement is on the branch (T029); the owner's go-ahead for this judging (T031); `checks` green on the head; nothing left to push |

While a job that can record is in progress, nothing is pushed to the branch; afterwards the branch is pulled before anything else is pushed (spec 009, tasks, "Rules learned").

## Changed on 2026-12-04: the baseline file

By the owner's decision of 2026-12-04 (issue #37), `.github/scripts/read-run-request.sh` and the step of `.github/workflows/acceptance.yml` that reads the run of a judging take the current baseline from `evals/baseline.json` (the one entry whose `replaced` is `null`) instead of the line `- Baseline run:` of `PROJECT.md`. A request refuses, before anything is installed, when that file is missing or does not name exactly one current baseline. Before anything is fetched or spent, the job of such a run or judging runs `python -m wixqa_rag baseline check`, which stops it when the file and the lines of `PROJECT.md` do not name the same runs and days; `checks` runs the same check on every pull request. So the run that is used is the one the text above names. Nothing else in this contract changes.

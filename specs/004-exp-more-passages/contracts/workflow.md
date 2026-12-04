# Contract: the workflow that makes a paid run

**Feature**: `004-exp-more-passages` | **Date**: 2026-11-30 | **Plan**: [../plan.md](../plan.md)

The change to `.github/workflows/acceptance.yml` (FR-008, FR-019). The DevOps agent builds it; research.md, section 5, gives the reasons.

## Labels

| Label | Run made | Request read from |
|---|---|---|
| `run:baseline` | `run make --config evals/configs/baseline-001.json --set golden-001 --name baseline`, as today | Nothing: fixed in the workflow |
| `run:<name>`, any other name of the form of a name of a run | `run make --config evals/configs/<config>.json --set golden-001 --name <name>`, and `--baseline <id>` when the entry says `"baseline": true` | The entry `<name>` of `specs/<branch>/runs.json` of the head of the pull request; `<id>` from the line `- Baseline run:` of `PROJECT.md`, with the expression of AC-034 |

A label of another form, or one whose name has no entry, starts nothing that spends money: the job fails in its first step with an error that names the label, before anything is installed.

## The first step: reading the request

Before anything is installed, and with no key:

1. The branch is not `main`, and the key is set (as today).
2. For `run:<name>`: `specs/<branch>/runs.json` exists and has the form of data-model.md; it has one entry named `<name>`; `evals/configs/<config>.json` exists; when `baseline` is `true`, `PROJECT.md` has exactly one line `- Baseline run:` of the form of spec 3's FR-026.
3. The step sets three outputs: the config file, the name, and the baseline identifier or nothing. It prints them as a notice.

The step that makes the run types the command built from these outputs and nothing else. For `run:baseline` that command is byte for byte today's.

## What stays as it is

For every label: the job never runs for `main` or for a pull request from another repository; the dataset is fetched and the snapshots restored; the checkout must be exactly its commit before the run; only the step that makes the run receives the key, apart from the step that searches every file for it; the exit code decides (0 and 3 recorded, 3 then failing, anything else not recorded); the record is checked and reported; one commit adds the three files, `chore(evals): record the run <run id> (workflow run <id>)`; the job's limit of 240 minutes; the concurrency group of the branch.

What changes with the name: the run identifier that the job accepts ends with `-<name>`, and the artifact is named `run-<name>`, except for `run:baseline`, whose artifact stays `baseline-run`.

## The marker `experiment`

`pyproject.toml` adds `experiment: needs the recorded runs of an experiment and its experiment document`. `checks.yml` and the scopes `example` and `full` add `and not experiment` to their selection until the records of this feature and section 7 of `experiment.md` are on the branch; then the exclusion is removed in a commit of its own.

## Changed on 2026-12-04: the baseline file

By the owner's decision of 2026-12-04 (issue #37), `.github/scripts/read-run-request.sh` and the step of `.github/workflows/acceptance.yml` that reads the run of a judging take the current baseline from `evals/baseline.json` (the one entry whose `replaced` is `null`) instead of the line `- Baseline run:` of `PROJECT.md`. A request refuses, before anything is installed, when that file is missing or does not name exactly one current baseline. Before anything is fetched or spent, the job of such a run or judging runs `python -m wixqa_rag baseline check`, which stops it when the file and the lines of `PROJECT.md` do not name the same runs and days; `checks` runs the same check on every pull request. So the run that is used is the one the text above names. Nothing else in this contract changes.

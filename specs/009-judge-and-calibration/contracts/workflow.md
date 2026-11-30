# Contract: the workflow

**Feature**: `009-judge-and-calibration` | **Date**: 2026-11-30 | **Plan**: [../plan.md](../plan.md)

Changes to `.github/workflows/acceptance.yml`, `.github/workflows/checks.yml`, `.github/scripts/read-run-request.sh` and `pyproject.toml`, on top of the contracts of specs 004, 006 and 007, which stay in force. The DevOps agent builds them; research.md, sections 12 and 13, gives the reasons.

## Labels

| Label | What it does | Key | Records |
|---|---|---|---|
| `run:calibration-001` | Free. The entry `calibration-001` of `specs/009-judge-and-calibration/runs.json`, kind `calibration`: fetches the dataset at the pinned revision, then types AC-015 as written: `python -m wixqa_rag calibration build --question-set golden-001 --size 100 --seed 20261130 --name calibration-001 && python -m wixqa_rag calibration check --name calibration-001` | Never | `evals/calibration/calibration-001.json`, in one commit `chore(evals): record the calibration set calibration-001 (workflow run <id>)`, when both commands end with exit code 0 |
| `run:judge-001` | Paid, at most 2.00 US dollars, with the owner's go-ahead. The entry `judge-001`, kind `judging`: fetches the dataset, then types AC-016 as written (the run and the calibration set from `PROJECT.md`, `--judge-config evals/judges/judge-001.json --name judge-001`), then `judge report --run "$r" --judging <id> --threshold none` and the same with `--per-item`, which change nothing | Only in the step of `judge make` | The four files of `evals/runs/<run id>/judgings/<judging id>/`, in one commit `chore(evals): record the judging <judging id> of <run id> (workflow run <id>)`, when `judge make` ended with exit code 0 or 3 and `judge check` passed; after exit code 3 the job then fails |
| `acceptance:paid` | As today: the tests marked `paid`, now two: spec 3's (budget 0.01) and AC-014 of this feature (budget 0.10) | As today | Nothing |

Each label is removed when its job has ended, as the existing labels are.

## The request file and `read-run-request.sh`

`specs/<branch>/runs.json` may hold, besides the kinds `run` and `depth`:

| Kind | Fields, exactly | Outputs of the step |
|---|---|---|
| `calibration` | `kind`, `name`, `question_set`, `size`, `seed`: `name` and `question_set` of the form of a name, `size` an even whole number from 2, `seed` a whole number from 0 | `kind=calibration`, `name`, `question_set`, `size`, `seed`, `artifact=calibration-<name>` |
| `judging` | `kind`, `name`, `judge_config`: `judge_config` of the form of a name, and `evals/judges/<judge_config>.json` exists | `kind=judging`, `name`, `judge_config=evals/judges/<judge_config>.json`, `artifact=judging-<name>`; `PROJECT.md` has exactly one line `- Baseline run:` of spec 3's form and exactly one line `- Calibration set:` of the form of AC-016 |

Any other field, or a value of the wrong form, fails the step before anything is installed, with an error that names the label, as for the existing kinds. The names of all entries stay distinct and none is `baseline`.

## The jobs

**`make a run`, kind `calibration`.** After the request: install from the lock file; fetch the dataset (`dataset fetch`, no key); confirm that the checkout is exactly its commit; type the command of AC-015 once, with no key in its environment; publish its output and its exit code; on exit code 0 for both commands, confirm that the only new file is `evals/calibration/<name>.json`, save it as the artifact `calibration-<name>`, and hand its SHA-256 to the recording job. No store, no snapshot, no index.

**`make a run`, kind `judging`.** After the request: install; fetch the dataset; confirm the checkout; type the command of AC-016 once, the key only in the step of `judge make`; publish its output; on exit code 0 or 3 with `judge check: passed`: type the two reports with `--threshold none` and publish them; search every new file for the key as the paid-run job does; confirm that the only new files are the four of `evals/runs/<run id>/judgings/<judging id>/`; save them as the artifact `judging-<name>`; hand their SHA-256 to the recording job. No store, no snapshot, no index: a judging reads the run record, the dataset copy and the calibration set only.

**`record the calibration set`** and **`record the judging`**: as `record the run` and `record the depth check`: they start only when the job above handed its files over; they check out the same commit, write the files from the artifact, compare the SHA-256 values, commit, and push to the branch of the pull request, never to `main`.

## What stays as it is

For every label: never for `main` or a pull request from another repository; the key only where given above; the exit codes; the one recording commit; the job's limit of 240 minutes (a judging of 734 requests at the time limit of 60 seconds with 3 calls each could take longer at the very worst, which a time-out of the job would end without a record; the estimate is about 30 to 60 minutes); the concurrency group of the branch. `run:baseline`, `run:<name>` of kind `run` or `depth`, and every other label do byte for byte what they did.

## The marker `judging`

`pyproject.toml` adds `judging: needs the recorded calibration set calibration-001, the judging of the baseline run, or the owner's calibration threshold`. `checks.yml` and the scopes `example` and `full` add `and not judging` to their selection until those are on the branch (T004); then the exclusion is removed in a commit of its own (T071), so that the workflows reach `main` as they are on `main` today apart from the jobs above.

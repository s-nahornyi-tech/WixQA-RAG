# Contract: the workflow

**Feature**: `009-judge-and-calibration` | **Date**: 2026-11-30 | **Plan**: [../plan.md](../plan.md)

Changes to `.github/workflows/acceptance.yml`, `.github/workflows/checks.yml`, `.github/scripts/read-run-request.sh` and `pyproject.toml`, on top of the contracts of specs 004, 006 and 007, which stay in force. The DevOps agent builds them; research.md, sections 12 and 13, gives the reasons.

## Labels

| Label | What it does | Key | Records |
|---|---|---|---|
| `run:calibration-001` | Free. The entry `calibration-001` of `specs/009-judge-and-calibration/runs.json`, kind `calibration`: fetches the dataset at the pinned revision, then types AC-015 as written: `python -m wixqa_rag calibration build --question-set golden-001 --size 100 --seed 20261130 --name calibration-001 && python -m wixqa_rag calibration check --name calibration-001` | Never | `evals/calibration/calibration-001.json`, in one commit `chore(evals): record the calibration set calibration-001 (workflow run <id>)`, when both commands end with exit code 0 |
| `run:judge-001` | Paid, at most 2.00 US dollars, with the owner's go-ahead. The entry `judge-001`, kind `judging`: fetches the dataset, then types AC-016 as written (the run and the calibration set from `PROJECT.md`, `--judge-config evals/judges/judge-001.json --name judge-001`), then `judge report --run "$r" --judging <id> --threshold none` and the same with `--per-item`, which change nothing | Only in the step of `judge make` | The four files of `evals/runs/<run id>/judgings/<judging id>/`, in one commit `chore(evals): record the judging <judging id> of <run id> (workflow run <id>)`, when `judge make` ended with exit code 0 or 3 and `judge check` passed. The judging is complete only when the exit code is 0 and its `summary.json` says `"complete": true`; after exit code 3, or after exit code 0 with `"complete": false`, the recording job fails after the commit ("What the workflow reads") |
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

## What the workflow reads (added on 2026-12-01)

The code review of commit `d3c8c21` found that the workflow took exit code 0 of `judge make` for a complete judging, while the command also ends with `done` and exit code 0 for a judging in which an item or an answered question ended as `error`, `timeout` or `call_limit` (contracts/cli.md, "What exit code 0 says"). Two ways were weighed: a new exit code of `judge make` for an incomplete judging that did not stop at its budget, or the workflow reading whether the judging is complete. The second is chosen: FR-027 gives `judge make` the verdicts and exit codes of specs 1 to 3 and no other, so a new exit code would be a change to the approved spec, while the record already says whether the judging is complete (FR-015, `summary.json`, `complete`); and the constitution asks only that an incomplete judging is never reported (Principle IX), which the report already ensures (FR-021).

| Exit code of `judge make` | `complete` in `summary.json` | What the job records | Does the workflow fail |
|---|---|---|---|
| 0 | `true` | The four files of the judging, in one commit | No |
| 0 | `false` | The four files of the judging, in one commit: the money was spent, and the record shows which items and questions failed | Yes: the recording job fails after the commit, with an error annotation titled `judging <name>` that names the judging, says that it is incomplete, and gives the counts of `error`, `timeout` and `call_limit` of the items and of the questions from `summary.json` |
| 3 | `false` | The same | Yes: as today, "it stopped at its budget" |
| anything else | | Nothing | Yes |

- The step "Hand the judging over to be recorded" reads `complete` from `summary.json` of the record with `jq` and hands it over as the output `complete` (`true` or `false`) of the job `make a run`, next to `code`; it stops, and nothing is recorded, when the line `judging complete:` of the output of `judge make` does not agree with it (`yes` with `true`, `no` with `false`), or when exit code 3 comes with `true`.
- The last step of `record the judging`, "An incomplete judging fails the workflow", runs when the code is `3` or `complete` is not `true`, and its message distinguishes the two cases.
- The reports `--threshold none` are made and published for an incomplete judging too: they withhold every figure and print no rate (FR-021), so nothing is reported.
- A recorded incomplete judging stays in the run's directory (FR-016: written once, never changed). A second judging of the baseline run then stands next to it, and the commands of AC-016 and AC-017, which read "the" judging with `ls evals/runs/"$r"/judgings`, would name two: before a second paid judging the owner decides how AC-016 and AC-017 name the judging they read (tasks.md, T067).

## The free build needs no key (added on 2026-12-01)

The code review found that the step "Read the label" refuses every `run:` label when the repository secret `OPENAI_API_KEY` is not set, before the kind of the request is known, so the free build of a calibration set could not start without the key; and that the annotations of the free build (the notice of `read-run-request.sh` and the notice of "Publish the commit") are titled `paid run`. Both are changed:

- "Read the label" keeps its two checks that hold for every kind (never for `main`; a name of the form of a run name) and no longer reads whether the key is set. Their annotations are titled `run label: not made`, since the kind is not known yet.
- `read-run-request.sh` titles its refusals `run label: not made` for the same reason, its notice for the kind `calibration` `calibration set` and for the kind `judging` `judging`; its other notices keep `paid run`.
- A new step right after "Read the request", "Confirm that the provider key is set", runs for every request whose kind is not `calibration`: the kind `run`, for which the script writes no `kind` output (so the condition is `steps.request.outputs.kind != 'calibration'`), `run:baseline`, `depth` and `judging`. It receives only whether the secret is set (`true` or `false`), never the key, and fails, before anything is installed, with the words of today's check, titled `paid run: not made` for `run` and `depth` and `judging: not made` for `judging`.
- Every annotation of a step that runs for the kind `calibration` is titled with `calibration set` (for example `calibration set: not made`, or the notice of "Publish the commit": `calibration set`); none says `paid run`. The kinds `run` and `depth` keep the titles they had, apart from the two checks of "Read the label" and the refusals of `read-run-request.sh`.
- Nothing else changes for the kind `calibration`: no step of it receives the key (today's rule).

## What stays as it is

For every label: never for `main` or a pull request from another repository; the key only where given above; the exit codes; the one recording commit; the job's limit of 240 minutes (a judging of 734 requests at the time limit of 60 seconds with 3 calls each could take longer at the very worst, which a time-out of the job would end without a record; the estimate is about 30 to 60 minutes); the concurrency group of the branch. `run:baseline`, `run:<name>` of kind `run` or `depth`, and every other label do byte for byte what they did, apart from where the key is confirmed and the titles of the two checks of "Read the label" ("The free build needs no key").

## The marker `judging`

`pyproject.toml` adds `judging: needs the recorded calibration set calibration-001, the judging of the baseline run, or the owner's calibration threshold`. `checks.yml` and the scopes `example` and `full` add `and not judging` to their selection until those are on the branch (T004); then the exclusion is removed in a commit of its own (T071), so that the workflows reach `main` as they are on `main` today apart from the jobs above.

## Changed on 2026-12-04: the baseline file

By the owner's decision of 2026-12-04 (issue #37), `.github/scripts/read-run-request.sh` and the step of `.github/workflows/acceptance.yml` that reads the run of a judging take the current baseline from `evals/baseline.json` (the one entry whose `replaced` is `null`) instead of the line `- Baseline run:` of `PROJECT.md`. A request refuses, before anything is installed, when that file is missing or does not name exactly one current baseline. Before anything is fetched or spent, the job of such a run or judging runs `python -m wixqa_rag baseline check`, which stops it when the file and the lines of `PROJECT.md` do not name the same runs and days; `checks` runs the same check on every pull request. So the run that is used is the one the text above names. Nothing else in this contract changes.

## Changed on 2026-12-06: the judging names its run

*Changed on 2026-12-06, issue #38, by the owner's decision of 2026-12-04 (task 2 of the plan of that day, without a spec of its own):* a `judging` entry also has the field `run`, the run identifier of the run it judges, with a record `evals/runs/<run>/run.json`, and may have `other_than_baseline`, only `true`: the owner's explicit choice to judge a run that is not the current baseline. `read-run-request.sh` refuses, before anything is installed, an entry without `run`, a run that is not recorded, and a run that is not the current baseline of `evals/baseline.json` unless `other_than_baseline` is `true`; its outputs do not change. The judging step passes that run to `judge make`, with `--other-than-baseline` when the entry says `true`, instead of reading the current baseline. In the registry of the study `judge make` refuses, before any call, a run that is not the current baseline without that option (step J1) and a run that already has a complete judging with a judge config of the same name (step J2). The judging entry of `specs/009-judge-and-calibration/` `runs.json` names the run it judged. It names `20261129T223523Z-baseline`, which is no longer the current baseline and has two complete judgings with `judge-001`, so its label is refused today.

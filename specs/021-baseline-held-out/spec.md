# Feature Specification: The baseline on the held-out sets

**Feature Branch**: `021-baseline-held-out`

**Created**: 2026-12-16

**Status**: Draft, awaiting the owner's approval. No test and no implementation is written before it.

**Input**: The owner's request of 2026-12-16: run the current baseline config on more than `golden-001`. On 2026-12-16 the owner chose, of three options, the two held-out sets already recorded: `held-out-001` (the other 200 questions of `wixqa_expertwritten` and `wixqa_simulated`) and `synthetic-001` (300 questions of `wixqa_synthetic`). Running all 6,221 synthetic questions was not chosen.

## Clarifications

1. **A milestone named by the owner.** Principle III allows a held-out set to be run at the baseline and at milestones the owner names. The fourth replacement of the baseline (spec 020, `20261216T125736Z-baseline-large`) is that milestone.
2. **The config is `baseline-005`, unchanged.** The two runs use the config of the current baseline; no setting is chosen on their numbers (Principle III).
3. **Two runs, one per set.** `baseline-large-held-out` on `held-out-001` and `baseline-large-synthetic` on `synthetic-001`. Each names no baseline, no experiment and no combination. Each is reported on its own; neither is compared with a run on another set (Principle III), so `run compare` is not used.
4. **The run request names the question set.** Today the job "make a run" of `.github/workflows/acceptance.yml` types `run make` with `--set golden-001` fixed. An entry of `specs/<branch>/runs.json` of the kind `run` may have a field `question_set`; without it the set is `golden-001`, so every recorded request keeps its meaning. An entry with a `question_set` other than `golden-001` MUST say `"baseline": false`.
5. **The index is not rebuilt.** `wixqa-003` holds all 6,221 articles of the corpus; `run make` audits it with the question set of the run (free) before any paid call.
6. **Budget** 1.00 US dollar per run, the value of the command. Estimates from the baseline run (0.000677 US dollar per question, 571 s of summed latency for 200 questions at concurrency 1): about 0.14 US dollar and 10 minutes for `held-out-001`, about 0.20 US dollar and 15 minutes for `synthetic-001`. Chosen as starting estimates, no run.
7. **The runs are not judged** in this spec.

## Requirements

- **FR-001**: `read-run-request.sh` accepts in an entry of the kind `run` an optional field `question_set`: a name of a question set whose record exists in `evals/golden/`. It writes the output `question_set`, `golden-001` when the field is absent. An entry with a `question_set` other than `golden-001` and `"baseline": true` is refused before anything is installed.
- **FR-002**: The step "Make the run" passes `--set` from that output. For `run:baseline` and for every entry without the field the command typed is the same as before.
- **FR-003**: `specs/021-baseline-held-out/runs.json` asks for exactly two runs: `baseline-large-held-out` (config `baseline-005`, `question_set` `held-out-001`, `baseline` false) and `baseline-large-synthetic` (config `baseline-005`, `question_set` `synthetic-001`, `baseline` false).
- **FR-004**: Each run is made once, by its label, with the owner's go-ahead for that label, at most 1.00 US dollar.
- **FR-005**: After the runs, each record is added to `evals/runs/` by the existing job "record the run", and `evals/README.md` and the results manifest name the two runs as runs on held-out sets. `evals/baseline.json`, `golden-001`, the dataset and the recorded runs are not changed.

## Acceptance Checks

- **AC-001**: `LABEL=run:baseline-large-held-out BRANCH=021-baseline-held-out bash .github/scripts/read-run-request.sh` → prints `question_set=held-out-001`, the config `evals/configs/baseline-005.json` and no baseline.
- **AC-002**: the same for `run:baseline-large-synthetic` → `question_set=synthetic-001`.
- **AC-003**: for a recorded entry of an earlier spec without the field (for example `run:baseline-large` on branch `020-baseline-large`) → `question_set=golden-001`, the other outputs unchanged.
- **AC-004**: an entry with `question_set` `held-out-001` and `"baseline": true`, or with a set that has no record → refused with exit code 1 and no output.
- **AC-005**: the step "Make the run" of `acceptance.yml` has no fixed `--set golden-001`, and takes `--set` from the request.
- **AC-006** (after the runs): each record has as many entries as its set (200 and 300), passes `run check`, names no experiment and no combination, records its question set, and spent at most 1.00 US dollar.

## Assumptions

- Cost and time per question of the synthetic questions are close to those of `golden-001`; estimate, no run.

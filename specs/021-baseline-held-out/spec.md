# Feature Specification: The baseline on the held-out sets

**Feature Branch**: `021-baseline-held-out`

**Created**: 2026-12-16

**Status**: Approved by the owner on 2026-12-16. Clarification 4 and FR-001 say since the approval that the output `question_set` is written only for an entry that has the field, so that the outputs of every recorded request stay as they were and the tests of specs 013 to 020 that read them stay unchanged.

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

- **FR-001**: `read-run-request.sh` accepts in an entry of the kind `run` an optional field `question_set`: a name of a question set whose record exists in `evals/golden/`. When the entry has the field, the script writes the output `question_set` with its value; without the field it writes no `question_set`, and the outputs are those of today. An entry with a `question_set` other than `golden-001` and `"baseline": true` is refused before anything is installed.
- **FR-002**: The step "Make the run" passes `--set` from that output, and `golden-001` when it is empty. For `run:baseline` and for every entry without the field the command typed is the same as before.
- **FR-003**: `specs/021-baseline-held-out/runs.json` asks for exactly two runs: `baseline-large-held-out` (config `baseline-005`, `question_set` `held-out-001`, `baseline` false) and `baseline-large-synthetic` (config `baseline-005`, `question_set` `synthetic-001`, `baseline` false).
- **FR-004**: Each run is made once, by its label, with the owner's go-ahead for that label, at most 1.00 US dollar.
- **FR-005**: After the runs, each record is added to `evals/runs/` by the existing job "record the run", and `evals/README.md` reports the two runs as runs on held-out sets. The results manifest lists each with a new role `held-out` (no decision, `compared_with` null), and `scripts/render_results.py` shows those runs in a table "Held-out sets" of their own in the Results section of `README.md`, apart from the tables of `golden-001`, compared with no run. `evals/baseline.json`, `golden-001`, the dataset and the recorded runs are not changed.

## Acceptance Checks

- **AC-001**: `LABEL=run:baseline-large-held-out BRANCH=021-baseline-held-out bash .github/scripts/read-run-request.sh` → exit code 0 and exactly the outputs `config=evals/configs/baseline-005.json`, `name=baseline-large-held-out`, `baseline=` (empty), `question_set=held-out-001`, `artifact=run-baseline-large-held-out`.
- **AC-002**: the same for `run:baseline-large-synthetic` → the same with the name `baseline-large-synthetic` and `question_set=synthetic-001`.
- **AC-003**: for a recorded entry of an earlier spec without the field (for example `run:baseline-large` on branch `020-baseline-large`) → the outputs of spec 020's AC-003, unchanged, with no `question_set`.
- **AC-004**: an entry with `question_set` `held-out-001` and `"baseline": true`, or with a set that has no record → refused with exit code 1 and no output.
- **AC-005**: the step "Make the run" of `acceptance.yml` has no fixed `--set golden-001`, and takes `--set` from the output `question_set` of the request, with `golden-001` when it is empty.
- **AC-006** (after the runs): each record has as many entries as its set (200 and 300), passes `run check`, names no experiment and no combination, records its question set, and spent at most 1.00 US dollar.

## Amended checks of earlier specs

By the owner's decision of 2026-12-16, after the two runs were recorded: the acceptance checks that read `runs on held-out sets: 0` from `run check` (spec 003 AC-034, spec 004 AC-010, spec 005 AC-009, spec 006 AC-008, spec 007 AC-009, spec 008 AC-010, spec 010 AC-003) and the check of spec 003 that the registry holds no run on a held-out set (FR-027, SC-010) were written before any held-out set was run. They now expect exactly the two runs of this spec, listed in `tests/acceptance/_held_out_runs.py`; any further run on a held-out set still fails them.

## Results

Both runs were made on 2026-12-16 with the owner's go-ahead of that day, and both pass `run check`.

- `20261216T175230Z-baseline-large-held-out` (workflow run 49864407886), `held-out-001`, 200 questions: answered 173, no_answer 27; on the generation list all_found 176 of 200 (0.880), single-article 150 of 162 (0.926), multi-article 26 of 38 (0.684); on the retrieved list 190 of 200; 0.13339925 US dollar; median latency 2.944 s, p95 9.625 s.
- `20261216T180657Z-baseline-large-synthetic` (workflow run 49867428554), `synthetic-001`, 300 questions, all single-article: answered 251, no_answer 49; on the generation list all_found 203 of 300 (0.677); on the retrieved list 300 of 300; 0.21064401 US dollar; median latency 2.380 s, p95 4.749 s.

These numbers are reported on their own and are not compared with a run on another set (Principle III), and no setting is chosen on them.

## Assumptions

- In the worst case, 300 questions at their time limit of 60 seconds each exceed the job's limit of 240 minutes; the baseline run's 2.9 seconds per question put `synthetic-001` near 15 minutes.
- Cost and time per question of the synthetic questions are close to those of `golden-001`; estimate, no run.

---

description: "Task list of spec 008: the combination run of the four retrieval changes"
---

# Tasks: The combination run, the four retrieval changes together

**Input**: Design documents from `/specs/008-exp-combination/`

**Prerequisites**: plan.md, spec.md, experiment.md, research.md, data-model.md, contracts/, quickstart.md, runs.json; `main` at `4103189` with specs 004 to 007 merged

**Tests**: REQUIRED for every feature of this project (constitution, "Development Workflow"). In every user story the tests come first: the testing agent writes one acceptance test for each check in the "Acceptance Checks" of spec.md, and the tests MUST fail before any implementation task of that story starts. The coding agent MUST NOT change an acceptance test; a test that is wrong goes back to the testing agent.

**Organization**: Tasks are grouped by user story, as in specs 004 to 007, with three departures from the order of the stories. (1) Every acceptance check of User Story 1 makes or refuses the example combination, whose config names both the method and a recipe, which the guard of spec 006 refuses at step 4 until User Story 2 removes it; so the acceptance tests of User Story 1 are written and shown red in its phase, its unit tests go green there, and its acceptance tests go green in T029, after the implementation of User Story 2. (2) The tests of User Stories 3 and 4 that read the recorded run (AC-010, AC-011) are written in their phases and stay red until the run; their green run is T045. (3) The paid run, the result and the decision stand last, in "Acceptance and evidence", after the review. AC-007 has no test of its own: it is the selection of tests itself. AC-009 is the command of a workflow step, made once (research.md, sections 12 and 13).

**Roles**: Every task names its role. Tasks under a "Tests" heading belong to the testing agent, tasks under a "CI/CD" heading to the DevOps agent, and the other tasks to the coding agent, unless a task names the spec agent, the orchestrator or the owner. The code review agent checks the diff against spec.md, experiment.md and the constitution 1.4.0 at the review checkpoint; that check is not a task in this list. A finding of the review is closed before the work goes on, and each fix has its test first. The tick boxes of this list are kept by the orchestrator.

## Format: `[ID] [P?] [Story] (role) Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1 to US4)
- **(paid)**: The task spends money at a provider. **(free)**: the task runs on GitHub Actions and calls no provider
- Exact file paths are in the descriptions

## Path Conventions

Single project: the package in `src/wixqa_rag/`, tests in `tests/`, workflows in `.github/workflows/`, configs in `evals/configs/`, the run registry in `evals/runs/`. The acceptance tests of this feature are named `tests/acceptance/test_s8_ac_NNN_<words>.py`. "contracts/" and "data-model.md" without a path mean the documents of this feature.

## How the tests are run

| Tier | What it runs | Where | How it starts |
|---|---|---|---|
| workspace | The tests without a marker; those marked `store` where a PostgreSQL is at hand | The agent's workspace | `uv run pytest -m "not provider and not real_data and not paid and not experiment and not reranker"` |
| `checks` | Also `store`; never `reranker`; never `experiment` from T004 until T045 | GitHub Actions | By itself, for every push |
| `acceptance`, scopes `example` and `full` | Also `provider`, and `real_data` for `full`; never `paid`, never `reranker`, never `experiment` from T004 until T045 | GitHub Actions | The labels `acceptance:example` and `acceptance:full` |
| `acceptance`, label `run:exp-combination` | AC-009 | GitHub Actions, with the key, the dataset, the snapshots of `wixqa-001` and `wixqa-002`, and the reranker's files | By hand; go-ahead of 2026-11-30 |

Rules learned from specs 3 to 007:

- **Before a label is added**: wait until the head of the pull request on GitHub is the commit that was pushed, compare the two hashes, and only then add the label; when the job has started, confirm that its commit is that head.
- **While a job that can record is in progress, nothing is pushed to the branch.** From the label of the paid run until its recording job has ended, no push; afterwards the branch is pulled before anything else is pushed.
- **The artifact of a run cannot be downloaded in the agents' workspaces.** Results are read from the recorded files on the branch and from the log of the job.
- **The description of the pull request is written before the owner merges.** It is checked against the head of the pull request, and the owner is asked to merge only after that.
- **Dates in texts** are read from the run they cite: its start time in UTC, or the owner's local date where the text says so.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: The plan is on the branch; the texts of FR-017 are marked; `experiment` is left out of the selections

- [ ] T001 (orchestrator) Pull `008-exp-combination`; confirm that its base is `main` at `4103189` and its head `bf1ef60` before the spec agent's files; commit the spec agent's documents of this step (`specs/008-exp-combination/plan.md`, `research.md`, `data-model.md`, `contracts/cli.md`, `contracts/records.md`, `quickstart.md`, `runs.json`, `tasks.md`) and the marks of T002, and push; confirm that `git diff origin/main --stat` touches nothing outside `specs/`; report the commit
- [x] T002 (spec agent) Mark the texts that FR-017 lists, in the note form of spec 007's FR-005, the old text kept: `specs/004-exp-more-passages/spec.md`, FR-004; `specs/004-exp-more-passages/data-model.md`, "Step 10a", row g; `specs/006-exp-hybrid-search/spec.md`, "Clarifications", the entry of the merge guard, FR-002, step 5, and FR-008; `specs/006-exp-hybrid-search/data-model.md`, the row of the guard; `specs/007-exp-reranker/spec.md`, FR-006; each `*(Changed on 2026-11-30 by spec 008, specs/008-exp-combination, FR-…: …)*` in one sentence; no other word changes. Done on 2026-11-30 with the plan, not committed until T001
- [ ] T003 (spec agent) After T001: set the status line of issue #24 to what exists (the approved spec, the plan, the task list) and what does not (tests, code, the run); update the description of pull request #25 to the same, ending with `Spec: specs/008-exp-combination`, `Closes #24` and `Run: none yet`

### CI/CD (DevOps agent)

- [ ] T004 [P] (DevOps agent) Add `and not experiment` to the selection of tests in `.github/workflows/checks.yml` and in the scopes `example` and `full` of `.github/workflows/acceptance.yml`, as spec 007's T004 did; nothing else in the workflows changes (research.md, section 12); report the lines changed
- [ ] T005 (DevOps agent) Push; when the head on GitHub equals the local head, confirm that `checks` is green on it; report its identifier

**Checkpoint**: The plan is on the branch; `checks` is green and leaves out `experiment`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The example data of every check of User Stories 1 and 2

### Tests for the foundation (testing agent) ⚠️

- [ ] T006 [P] (testing agent) Create `tests/data/configs/harness-titled.json`, `harness-combination.json`, `harness-combination-unmeasured.json` and `harness-hybrid-rerank-n2.json` as data-model.md, "Example data for the checks", gives them (UTF-8, LF, one final line feed, the key order of their base). Add them as the configs of spec 008 to the lists of `tests/unit/test_skeleton_example_data.py` (`EXPECTED_FILES`, with a tuple `CONFIG_NAMES_OF_SPEC_8` and its comment, and the count of files, 47 + 4) and of `tests/unit/test_exp_k4_example_data.py` (a tuple `CONFIGS_OF_SPEC_8` in the test of the configs directory). `harness-hybrid-rerank.json` stays until T025
- [ ] T007 [P] (testing agent) Unit tests in `tests/unit/test_combination_example_data.py`, which use no code of the package: each of the four configs differs from its base (`harness.json`, `harness-combination.json` or `harness-hybrid.json`) exactly in the fields of its row in data-model.md; the leaves of `harness-combination.json` differ from those of `harness.json` in exactly `index`, `reranking.enabled`, `retrieval.method`, `retrieval.top_k`, and each value equals that of `harness-titled.json`, `harness-rerank.json`, `harness-hybrid.json` and `harness-k4.json`; every article of `tests/data/harness/hx.jsonl` has fewer than 2,000 characters, so `harness-titled` has the passages of `harness`; from the stand-in scores of `tests/data/stand-in/rerank.json`, the first four of six candidates of `hxa-001` and `hxa-002` are the generation lists of the spec's table
- [ ] T008 (testing agent) Run the workspace tier and confirm that T007 and the two inventory tests of T006 pass and that no other test changed its outcome; report the counts

**Checkpoint**: The example data exists and agrees with the spec

---

## Phase 3: User Story 1 - Make a run that is recorded as a combination run on the baseline (Priority: P1) 🎯 MVP

**Goal**: With `--baseline` and two or more changed parameters, the command finds each measuring run, prints and records them, or refuses with spec 004's line and one line per parameter without exactly one; the check of a record verifies a combination against the registry

**Independent Test**: On the example with stand-ins: the example baseline, the four experiment runs and the combination run; four parameters with their measuring runs, `run check: passed`; each wrong request refused and nothing recorded

### Tests for User Story 1 (testing agent) ⚠️

- [ ] T009 [P] [US1] (testing agent) Acceptance test for check AC-001 in `tests/acceptance/test_s8_ac_001_combination_run.py` (marker `store`); the shorthands `MAKE`, `ID(x)` and `BUILD` written out word for word as the spec gives them
- [ ] T010 [P] [US1] (testing agent) Acceptance test for check AC-002 in `tests/acceptance/test_s8_ac_002_combination_check_and_compare.py` (marker `store`)
- [ ] T011 [P] [US1] (testing agent) Acceptance test for check AC-005 in `tests/acceptance/test_s8_ac_005_refused_combinations.py` (marker `store`)
- [ ] T012 [P] [US1] (testing agent) Acceptance test for check AC-006 in `tests/acceptance/test_s8_ac_006_check_edited_combination.py` (marker `store`): the two copies are made by the test in `data/runs-edited-a/` and `data/runs-edited-b/`, never under `evals/runs/`
- [ ] T013 [P] [US1] (testing agent) Unit tests in `tests/unit/test_against_baseline.py` for `runs.against_baseline` and `runs.measuring_runs` (contracts/records.md, "Python names"; data-model.md, "Step 10a, row g" and "The measuring run"), on registries made in a temporary directory: one parameter gives spec 004's experiment block and nothing else; two or more, each with one measuring run, give the combination entry in the order of the dotted paths; each step of the lookup excludes a run (the baseline itself; an unreadable `run.json`; another baseline; another parameter; another baseline value or value, `true` against `1` and `1` against `1.0` included; a record that fails its check; an incomplete record) and such a run is neither counted nor named; the reason lines and their order: no measuring run for any parameter gives row g's line alone, word for word; one without among others with gives row g's line and the line of contracts/cli.md; two or more give the line with the two values and the sorted identifiers (contracts/cli.md, "The refusals of AC-005"); rows a to f come first, and row g and the lookup are still examined then; `runs.measuring_runs` returns a `dict` keyed by the dotted paths in the order asked; `runs.experiment_against` gives exactly what it gave before for every case of `tests/unit/test_experiment_against.py`
- [ ] T014 [P] [US1] (testing agent) Unit tests in `tests/unit/test_runs_difference_22.py`: one record for each line of contracts/cli.md, "The lines of difference 22", built by the test from a combination record made with stand-ins and the config `harness-rerank-k4.json` with dense search, without the database (no marker), or written by hand, each reported with its text; a record without the key `combination` is not examined by it, and its check is that of before; `runs.config_differences` and the leaves of a config leave out `combination`; `run check --run` of a combination prints `baseline:` and `combination: <n> parameters` after `questions:`, and leaves out `combination:` when `changes` is not a list; the check of a registry with a failing combination run fails
- [ ] T015 [P] [US1] (testing agent) Unit tests in `tests/unit/test_making_combination.py` (no marker: the runs are made with stand-ins and the config `tests/data/configs/harness-rerank-k4.json`, two changed parameters with dense search, so no test needs the database; the place of the lines after `keyword side:` in a run of `hybrid-rrf-v1` is checked on the store by the test of AC-001, T009): the lines `baseline:`, `combination:` and the `changed parameter: …, measured by …` lines stand after `keyword side:` and before `reranking:`, in the order of the dotted paths; `run.json` of the combination has `config.experiment` `null` followed by `config.combination` with its keys in the order of contracts/records.md; the record of a run without `--baseline` and of an experiment run with one parameter is, key for key, what it is before this feature, with no key `combination`; a refused combination writes nothing under the runs directory or next to it; the help text of `--baseline` names the combination run
- [ ] T016 [US1] (testing agent) Run the tests of T009 to T015 and confirm that each fails because the code is missing, in the workspace with a PostgreSQL and in `checks`; for T009 to T012, report the line on which each fails; report the identifier of the `checks` run

**Checkpoint (red)**: Every test of User Story 1 exists and fails

### Implementation for User Story 1

- [x] T017 [US1] (coding agent) In `src/wixqa_rag/runs.py`: `_leaves`, and with it `config_differences`, leave out `combination` as they leave out `experiment`; add `measuring_runs` and `against_baseline` (contracts/records.md, "Python names"; data-model.md, "Step 10a, row g" and "The measuring run"; research.md, sections 2 and 3); `experiment_against` stays as it is; `runs.py` imports neither the store nor a provider
- [x] T018 [US1] (coding agent) Add difference 22 to the check of a run record in `src/wixqa_rag/runs.py` (data-model.md, "Difference 22", and "The combination entry": the form of `combination.baseline` and of `combination.changes[].parameter`, `.baseline_value`, `.value` and `.experiment_run`, and rules 1 to 3; contracts/cli.md, "The lines of difference 22"; research.md, section 5), examined only when `config` has the key `combination`, with the baseline and the measuring runs looked for in the baselines directory when one is given; in `check`, the line `combination: <n> parameters` after `baseline:` for a combination run (depends on T017)
- [x] T019 [US1] (coding agent) In `src/wixqa_rag/making.py`: step 10a calls `runs.against_baseline`; an experiment run prints and records as before; a combination run prints the lines of contracts/cli.md in their place and records `config.experiment` `null` and `config.combination` with `combination.baseline` and, for each item of `combination.changes`, `parameter`, `baseline_value`, `value` and `experiment_run`, in the order of the dotted paths (data-model.md, "The combination entry", rules 1 to 3; contracts/records.md); a refusal prints every reason line and `run make: refused`; the new record is checked with the baseline and measuring runs in the registry, as for an experiment run. In `src/wixqa_rag/cli.py`, the help text of `--baseline` (contracts/cli.md; depends on T017, T018)
- [ ] T020 [US1] (coding agent) Run the tests of T013 to T015 and every test of specs 1 to 007 of the workspace tier, and confirm that each passes with no acceptance test changed; confirm that T009 to T012 now fail only at step 4, with the reason `retrieval.method and reranking.enabled together are not defined by any spec yet` of the guard that T027 removes, and on no other line; report the counts

**Checkpoint**: The rules of User Story 1 are in the code; its acceptance tests wait for the guard's removal (T029)

---

## Phase 4: User Story 2 - The hybrid method hands its list to the reranker (Priority: P2)

**Goal**: A config with `hybrid-rrf-v1` and a recipe is sound; the first N of the fused list are the candidates; the first k of the reranked order go to generation; nothing changes for a config with one of the two or neither

**Independent Test**: In the example combination and in the run `cut`, every retrieved list is the first N of the fused list recomputed from the recorded lists, and every generation list the first k of the order restored from the scores

### Tests for User Story 2 (testing agent) ⚠️

- [ ] T021 [P] [US2] (testing agent) Acceptance test for check AC-003 in `tests/acceptance/test_s8_ac_003_fused_then_reranked.py` (marker `store`); the fusion recomputed with exact fractions by spec 006, FR-002, steps 3 and 4, from `results.jsonl` alone
- [ ] T022 [P] [US2] (testing agent) Acceptance test for check AC-004 in `tests/acceptance/test_s8_ac_004_fused_list_cut_at_n.py` (marker `store`)
- [ ] T023 [P] [US2] (testing agent) Unit tests in `tests/unit/test_pipeline_hybrid_rerank.py` for `pipeline.answer` with a stand-in `Settings.retrieve` and the stand-in reranker (data-model.md, "What a question does with the method and a recipe"; FR-009, FR-010, FR-012, FR-015): `retrieve` is called once with the recipe's N, and with `retrieval.top_k` without a reranker; the retrieved list is what `retrieve` returned, the request holds the first k of the reranked order, equal scores ordered by the earlier place; the entry's `retrieved` items have their keys in the order of contracts/records.md, `candidates` stands after `retrieved` and `reranked` last; a failure or the time limit during the searches gives `error` or `timeout` with no lists and `candidates` `null`; during the reranking, `timeout` or `error` with the retrieved list and `candidates`, `retrieved` without scores, no generation list, no context and `reranked` `null`; with only the method or only a recipe, the entry is key for key and byte for byte what it is before this feature. Two readings of this task: (1) the config of these tests is `tests/data/configs/harness-rerank-k4.json` (k = 4, `stand-in-rerank-n6`) read by `pipelineconfig.read`, with its `method` set to `hybrid-rrf-v1` by `dataclasses.replace`, because `harness-combination.json` is refused at reading until T027 removes the guard, and every field of a config that the pipeline reads (k, the limits, the models, the instructions, the recipe) is the same in the two (T024 tests the reading of `harness-combination.json` itself); (2) FR-016, "byte for byte as before", is checked by the fields and their key order that the contracts of spec 006 (method alone: `candidates` after `retrieved`, no `reranked`, items without `score`) and spec 007 (recipe alone: `reranked` last, no `candidates`, items of four keys) fix, by the number asked of `retrieve` or `search`, and by the tests of specs 006 and 007, which stay unchanged and pass (T029); no entry made before this feature is compared byte for byte
- [ ] T024 [P] [US2] (testing agent) Unit tests in `tests/unit/test_pipelineconfig_method_and_recipe.py`: a config with `"method": "hybrid-rrf-v1"` and a recipe name in `reranking.enabled` is sound and reads both values; `"method": "dense"` and an unknown method are refused with spec 006's reasons whether or not a recipe is named; every test of `tests/unit/test_pipelineconfig.py` and `tests/unit/test_pipelineconfig_method.py` passes unchanged
- [ ] T025 [US2] (testing agent) Remove the guard's two tests and their example config (FR-008; research.md, section 7): `tests/unit/test_pipelineconfig_method_with_reranking.py`, `tests/acceptance/test_s6_method_with_reranking_refused.py` and `tests/data/configs/harness-hybrid-rerank.json`; take `harness-hybrid-rerank` and its comment out of `CONFIG_NAMES_OF_SPEC_6` of `tests/unit/test_skeleton_example_data.py` (the count of files 47 − 1 + 4 = 50) and of `CONFIGS_OF_SPEC_6` of `tests/unit/test_exp_k4_example_data.py`; confirm with `grep` that no file under `tests/` names the removed files or the guard's reason
- [ ] T026 [US2] (testing agent) Run the tests of T021 to T024 and confirm that each fails because the guard and the hand-over are still in the code (T021, T022 and T024 at the guard's reason; T023 on the number passed to `retrieve`); confirm that the inventory tests pass after T025; report the identifier of the `checks` run

**Checkpoint (red)**: Every test of User Story 2 exists and fails

### Implementation for User Story 2

- [x] T027 [US2] (coding agent) In `src/wixqa_rag/pipelineconfig.py`, remove the refusal `retrieval.method and reranking.enabled together are not defined by any spec yet` and its comment; every other rule unchanged (FR-008)
- [x] T028 [US2] (coding agent) In `src/wixqa_rag/pipeline.py`, `_answer`: ask `Settings.retrieve` for `wanted` passages, the recipe's `candidates` with a reranker and `retrieval.top_k` without, as `Settings.search` is asked; nothing else of the pipeline or of `making.retrieval_of` changes (research.md, section 6; FR-009, FR-010)
- [ ] T029 [US2] (coding agent) Run the tests of T007, T009 to T015 and T021 to T024, and every test of specs 1 to 007 of the workspace tier, and confirm that each passes with no acceptance test changed; confirm the same in `checks` and report its identifier (SC-001, SC-002, SC-003)

**Checkpoint (green)**: User Stories 1 and 2 are done; nothing changed for a run with one or no changed parameter, nor for a config with one of the two or neither

---

## Phase 5: User Story 3 - The combination run on the golden set (Priority: P3)

**Goal**: The config `exp-combination` exists; the request file is read by the workflow; the test that reads the run is written

**Independent Test**: AC-008 passes; AC-010 fails because no run exists

### Tests for User Story 3 (testing agent) ⚠️

- [ ] T030 [P] [US3] (testing agent) Acceptance test for check AC-008 in `tests/acceptance/test_s8_ac_008_exp_combination_config.py` (no marker)
- [ ] T031 [P] [US3] (testing agent) Acceptance test for check AC-010 in `tests/acceptance/test_s8_ac_010_combination_run_record.py` (marker `experiment`); the fusion recomputed as in T021, for every entry of the 200
- [ ] T032 [US3] (testing agent) Run both tests and confirm that each fails: AC-008 because the config is missing, AC-010 because `experiment.md` names no combination run

**Checkpoint (red)**

### Implementation for User Story 3

- [x] T033 [US3] (coding agent) Create `evals/configs/exp-combination.json`: the bytes of `evals/configs/baseline-001.json` with the changes of contracts/records.md, "`evals/configs/exp-combination.json`", each value byte for byte from its experiment config; `diff` with `baseline-001.json` shows those lines only. `specs/008-exp-combination/runs.json` is already on the branch
- [ ] T034 [US3] (coding agent) Run T030 and confirm that it passes; confirm that `python -m wixqa_rag run make --config evals/configs/exp-combination.json --set golden-001 --name exp-combination --baseline 20261129T223523Z-baseline` without `OPENAI_API_KEY` ends as `run make: not carried out` with the reason that names the key, writing nothing; confirm that `LABEL=run:exp-combination BRANCH=008-exp-combination bash .github/scripts/read-run-request.sh` prints the config `evals/configs/exp-combination.json`, the name `exp-combination`, the baseline `20261129T223523Z-baseline` and the artifact `run-exp-combination`; AC-010 stays red until T043

**Checkpoint**: The config exists; the paid run waits for the review

---

## Phase 6: User Story 4 - The result and the decision are recorded in the experiment document (Priority: P4)

**Goal**: The test that compares section 7 of the experiment document with the commands exists

**Independent Test**: AC-011, red until T043 and T044; its green run is T045

### Tests for User Story 4 (testing agent) ⚠️

- [ ] T035 [US4] (testing agent) Acceptance test for check AC-011 in `tests/acceptance/test_s8_ac_011_experiment_document_result.py` (marker `experiment`): it reads section 7 of `specs/008-exp-combination/experiment.md` and compares it with the output of both `run compare` and both `run report`, both lists and the three breakdowns included, and checks the two statements of section 7 and the names of section 8 that AC-011 lists; the helpers of `tests/acceptance/_experiment_document.py` may be reused; run it and confirm that it fails because no run exists

**Checkpoint (red)**: The tests of AC-010 and AC-011 exist and fail. The task that runs them green and unchanged is T045, because they can pass only once the run is recorded ("Organization" above)

---

## Phase 7: Polish & Cross-Cutting Concerns

### Texts

- [x] T036 [P] (coding agent) Update `README.md`: the combination run among what `run make --baseline` makes; the status line true to that day (the code of the combination exists; its run is not made)
- [x] T037 [P] (coding agent) Update `evals/README.md`: `exp-combination.json` in the row for `configs/`; in the row for `runs/`, the field `config.combination` of a combination run and that a config may name the method and a recipe together
- [ ] T038 (coding agent) Run part A of `specs/008-exp-combination/quickstart.md` in a workspace with a PostgreSQL, step by step; correct in quickstart.md what does not match the commands as built, and replace its sentence on what has run with the identifier of the `checks` run of T029

**Checkpoint (review)**: The code review agent has checked the whole diff against spec.md, experiment.md (sections 1 to 6), the constitution 1.4.0 and contracts/, in particular that a run with no baseline or one changed parameter, and a config with only one of the method and a recipe, do and write what they did; that the four values of `exp-combination.json` are byte for byte those of the experiment configs; that no record, recipe, index record or earlier config changed; and that the guard and its tests are gone together. Every finding is closed, each fix with its test first; `checks` is green on the head. No paid run starts before this point

### Acceptance and evidence (REQUIRED - last)

- [ ] T039 (free) (coding agent) Confirm that `checks` is green on the head and the head on GitHub equals the local head; add the label `acceptance:example`, then `acceptance:full`, on that head; confirm that each is green and added no commit; report the identifiers
- [ ] T040 (coding agent) Run every check AC-001 to AC-006 and AC-008 of spec.md exactly as written, in a workspace with a PostgreSQL or by reading the runs of T039, and report each with its outcome; none is reported as passed that was not run
- [ ] T041 (paid) (coding agent) The combination run (AC-009; FR-018; go-ahead of 2026-11-30). Confirm that nothing is left to push, the local head equals the head on GitHub (hashes compared), `checks` is green on it, and T039 ended green. Add the label `run:exp-combination`; push nothing until the recording job has ended. Confirm that the commit of the run is that head; report the run identifier, the exit code of the step, and every result line of AC-009 as printed in the job log, among them `keyword side: hybrid-rrf-v1, 11656 passages, configuration english`, `combination: 4 parameters`, the four `changed parameter:` lines, `reranking: ce-minilm-l6-n50, 50 candidates, first 10 to generation`, `bound of a question: 0.00889776` and `spent_usd`; confirm that the recording job added exactly the three files of `evals/runs/<run id>/` in one commit; pull the branch. If the run is incomplete or failed, or a line differs from AC-009: stop, tell the owner through the orchestrator, and make no further attempt without the owner's word
- [ ] T042 (coding agent) Record an evaluation run in `evals/runs/` and compare it pairwise with the baseline run (constitution 1.4.0, "Development Workflow", step 4): on the branch with the record, run `python -m wixqa_rag run check`, `run check --run <id>`, `run compare --first 20261129T223523Z-baseline --second <id>`, `run compare --first 20261130T004700Z-exp-k10 --second <id>`, and `run report --run <id>` and `run report --run <id> --per-question` for both the baseline and the combination run; report every line as printed
- [ ] T043 (coding agent) Write sections 6 and 7 of `specs/008-exp-combination/experiment.md` from the output of T042 only (FR-023 to FR-025, FR-027): the line ``- Combination run: `<id>` `` and the run's row in section 6; in section 7, the comparison with the baseline run over all, single-article and multi-article questions, gained and lost with their identifiers, those of the two breakdowns counted from the identifiers and the gold counts of `--per-question`; both runs side by side on both lists in the three breakdowns, the status counts, the answers cut off, the cost total and per question, what each spent, the median and 95th percentile of the latency; *n* and *p* of the sign test; the verdict of the rule of section 5 as approved, stated to be about the four changes together and about none of them alone; next to it, marked as information that no decision rests on, the comparison with `20261130T004700Z-exp-k10`; and spec 004's measured difference between two runs of one config. Sections 1 to 5 are not changed. Set the status line to "Run recorded". Then run the tests of AC-010 and AC-011 in a workspace with `-m experiment`: AC-010 passes, and AC-011 passes in every part but the names of section 8, which T044 writes; report the outcome
- [ ] T044 (the owner; recorded by the spec agent) Present to the owner the verdict of the rule, the numbers of both lists, the comparison with the k = 10 run as information only, the cost and the latency, in plain words with a translation kept outside the repository; the owner decides. The spec agent writes section 8 of `experiment.md` with the decision, its day, the combination run, the baseline run, the four measuring runs and spec 004's repeat run, and sets the status line to "Decided by the owner on <day>" (FR-026)
- [ ] T045 (DevOps agent) Remove `and not experiment` from `.github/workflows/checks.yml` and from the scopes of `.github/workflows/acceptance.yml` where T004 added it, in a commit of its own, after T043 and T044 are on the branch, and confirm that `git diff origin/main -- .github/` is then empty, so that the workflows reach `main` unchanged (FR-018); confirm that AC-010 and AC-011 pass in the `checks` run of that commit, and that `python -m pytest -m "not real_data and not paid"` (AC-007), typed as written, passes in a workspace with a PostgreSQL, the tests marked `reranker` being skipped there for want of the model files; report the identifiers and the number of tests skipped
- [ ] T046 (coding agent) Update the texts to what the repository now contains: the status line of `README.md` and the row for `runs/` in `evals/README.md`, with the run identifier; the sentence on what has run in `quickstart.md`. Every day is read from the run it cites
- [ ] T047 (spec agent) Set the status line of issue #24 to what exists and what was decided, with the run identifier
- [ ] T048 (coding agent) Write the description of pull request #25 to what was built and found: the combination run as the constitution defines it, the four changes with their measuring runs, how the method hands its first 50 to the reranker, the guard removed, the run with its identifier, the comparison with the sign test, both lists, cost and latency, the comparison with the k = 10 run for information, the owner's decision, and what was not measured (answer quality; which change caused a gained or lost question); it ends with `Spec: specs/008-exp-combination`, `Closes #24`, `Run: <run id>` and `Compared-With: 20261129T223523Z-baseline`. Confirm that the head of the pull request on GitHub is the local head and that the description names that head's state; mark the pull request ready; only then tell the owner to merge by squash with the title and the description as the commit message

> **NOTE: The run's identifier goes into the pull request (`Run:` and `Compared-With:`). The combination run is compared with the baseline run**

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 first; T003 after T001; T004 after T001; T005 after T004
- **Foundational (Phase 2)**: after Setup; blocks Phases 3 and 4
- **Phase 3 (US1)**: after Phase 2; T016 before T017; T020 after T017 to T019
- **Phase 4 (US2)**: its tests (T021 to T025) can be written with Phase 3; T026 before T027; T029 after T020, T027 and T028
- **Phase 5 (US3)**: T030 and T031 can be written with Phase 3; T033 after T032
- **Phase 6 (US4)**: T035 can be written with Phase 5
- **Phase 7**: texts after T029 and T034; the review after the texts; then T039, T040, T041, T042, T043, T044 (the owner's decision), T045 in this order; T046 and T047 after T045; T048 last

### User Story Dependencies

- **US1 (P1)**: its unit tests need nothing else; its acceptance tests need US2's removal of the guard (T027)
- **US2 (P2)**: the example data of Phase 2
- **US3 (P3)**: needs US1 and US2 for its run (T041)
- **US4 (P4)**: needs the run of US3

### Parallel Opportunities

- T003 with T004; T006 with T007; T009 to T015; T021 to T024; T027 with T028 (different files; T029 after both); T030 with T031; T036 with T037
- Nothing in "Acceptance and evidence" runs in parallel: each job ends before the next step

---

## Parallel Example: User Story 1

```bash
Task: "Acceptance test for check AC-001 in tests/acceptance/test_s8_ac_001_combination_run.py"
Task: "Acceptance test for check AC-005 in tests/acceptance/test_s8_ac_005_refused_combinations.py"
Task: "Unit tests in tests/unit/test_against_baseline.py"
Task: "Unit tests in tests/unit/test_runs_difference_22.py"
```

---

## Implementation Strategy

1. The plan on the branch, the marks of FR-017, the deselection of `experiment` (T001 to T005).
2. The example data (T006 to T008).
3. User Story 1, red, then its rules in the code (T009 to T020).
4. User Story 2, red, then the guard removed and the hand-over (T021 to T029): the MVP, the example combination recorded and checked.
5. The config and the tests of the result (T030 to T035).
6. Texts and review (T036 to T038, checkpoint).
7. The paid run, the result, the owner's decision, the tests of the result green, the texts and the description (T039 to T048).

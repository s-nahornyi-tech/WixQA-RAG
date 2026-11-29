---

description: "Task list of spec 004, experiment 1: more passages (k = 10)"
---

# Tasks: Experiment 1, more passages (k = 10)

**Input**: Design documents from `/specs/004-exp-more-passages/`

**Prerequisites**: plan.md, spec.md, experiment.md, research.md, data-model.md, contracts/, quickstart.md, runs.json

**Tests**: REQUIRED for every feature of this project (constitution, "Development Workflow"). In every user story the tests come first: the testing agent writes one acceptance test for each check in the "Acceptance Checks" of spec.md, and the tests MUST fail before any implementation task of that story starts. The coding agent MUST NOT change an acceptance test; a test that is wrong goes back to the testing agent.

**Organization**: Tasks are grouped by user story, with two departures from plan.md, "How the work is delivered". The tests of User Stories 2 to 4 that read the recorded runs (AC-010, AC-011, AC-013) are written in their phases and stay red until the runs; the two paid runs and the result stand last, in "Acceptance and evidence", after the review. AC-007 and the two paid checks AC-009 and AC-012 have no test of their own (research.md, section 6): AC-007 is the selection of tests itself, and AC-009 and AC-012 are the one command of a workflow step, made once.

**Roles**: Tasks under a "Tests" heading belong to the testing agent, tasks under a "CI/CD" heading to the DevOps agent, and all other tasks to the coding agent, unless a task names another role or a person. The code review agent checks the diff against spec.md, experiment.md and the constitution 1.4.0 at the review checkpoint; that check is not a task in this list. A finding of the review is closed before the work goes on, and each fix has its test first. The tick boxes of this list are kept by the orchestrator.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1 to US4)
- **(paid)**: The task spends money at a provider
- Exact file paths are in the descriptions

## Path Conventions

Single project: the package in `src/wixqa_rag/`, tests in `tests/`, workflows in `.github/workflows/`, configs in `evals/configs/`, the run registry in `evals/runs/`. The acceptance tests of this feature are named `tests/acceptance/test_s4_ac_NNN_<words>.py`. "contracts/" and "data-model.md" without a path mean the documents of this feature.

## How the tests are run

| Tier | What it runs | Where | How it starts |
|---|---|---|---|
| workspace | The tests without a marker; those marked `store` where a PostgreSQL is at hand | The agent's workspace | `uv run pytest -m "not provider and not real_data and not paid and not experiment"` |
| `checks` | Also the tests marked `store`; never `experiment` until T037 | GitHub Actions | By itself, for every push |
| `acceptance`, scopes `example` and `full` | Also `provider`, and `real_data` for `full`; never `paid`, never `experiment` until T037 | GitHub Actions | The labels `acceptance:example` and `acceptance:full` |
| `acceptance`, label `run:baseline-repeat` | AC-012 | GitHub Actions, with the key, the dataset and the snapshot of `wixqa-001` | By hand; go-ahead of 2026-11-30 |
| `acceptance`, label `run:exp-k10` | AC-009 | The same | By hand; go-ahead of 2026-11-30 |

Rules learned from spec 3:

- **Before a label is added**: wait until the head of the pull request on GitHub is the commit that was pushed, compare the two hashes, and only then add the label; when the run has started, confirm that its commit is that head.
- **While a run that can record is in progress, nothing is pushed to the branch.** From the label of a paid run until its recording job has ended, no push; afterwards the branch is pulled before anything else is pushed.
- **The artifact of a run cannot be downloaded in the agents' workspaces.** Results are read from the recorded files on the branch and from the log of the job.
- **The description of the pull request is written before the owner merges.** It is checked against the head of the pull request, and the owner is asked to merge only after that.
- **Dates in texts** are read from the run they cite: its start time in UTC, or the owner's local date where the text says so.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: The workflow can make a named run with or without a baseline; the marker exists; the pull request exists

### CI/CD (DevOps agent)

- [x] T001 [P] Add the marker `experiment` to `pyproject.toml` (contracts/workflow.md, "The marker `experiment`"), and add `and not experiment` to the selection of tests in `.github/workflows/checks.yml` and in the scopes `example` and `full` of `.github/workflows/acceptance.yml` (research.md, section 6)
- [x] T002 Change `.github/workflows/acceptance.yml` so that the job that makes a paid run first reads its request: for `run:baseline` the fixed request of today, for any other `run:<name>` the entry `<name>` of `specs/<branch>/runs.json`, with the config, the name and, when the entry says so, the baseline read from the line `- Baseline run:` of `PROJECT.md`; the step that makes the run types the command built from that request and nothing else; the recording job accepts the identifier `-<name>`; the artifact is `run-<name>`, and `baseline-run` for `run:baseline`; a label without an entry fails before anything is installed. Everything else of the job stays (contracts/workflow.md; research.md, section 5; spec.md FR-008, FR-019; data-model.md, "The request file `runs.json`")
- [x] T003 In the change of T002, confirm by reading the diff that for `run:baseline` the command typed is byte for byte `run make --config evals/configs/baseline-001.json --set golden-001 --name baseline`, and that the conditions of the job (not `main`, the key, the clean checkout, the search for the key, the exit codes, the one commit) are unchanged; report the lines compared
- [ ] T004 Open the pull request from `004-exp-more-passages` to `main` as a draft, titled `exp(retrieval): more passages, k = 10` or of the same form, with a description that says what exists on that day and ends with `Spec: specs/004-exp-more-passages`, `Closes #16` and `Run: none yet`; confirm that `checks` runs and is green, and report its identifier

**Checkpoint**: The workflow change is on the branch; `checks` is green

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The example configs of every check of User Story 1

### Tests for the foundation (testing agent) ⚠️

- [ ] T005 [P] Create `tests/data/configs/harness-k4.json`, `tests/data/configs/harness-k4-two-changes.json` and `tests/data/configs/harness-budget-k4.json` (data-model.md, "Example data for the checks"; spec.md, "Acceptance Checks", the table of configs)
- [ ] T006 [P] Unit tests in `tests/unit/test_exp_k4_example_data.py`, which use no code of the package: each of the three configs differs from `harness.json` or `harness-budget.json` exactly in the fields of its row; and, from the stand-in vectors, the list of each question at k = 4 is the one of the spec's table, with `hxa-002` gaining `hx-002`
- [ ] T007 Run the workspace tier and confirm that the tests of T006 pass (they test data); report the counts

**Checkpoint**: The example data exists and agrees with the spec

---

## Phase 3: User Story 1 - A run that is recorded as an experiment on its baseline (Priority: P1) 🎯 MVP

**Goal**: `run make --baseline ID` records an experiment run, or refuses before anything is spent

**Independent Test**: On the example with stand-ins: k = 3, then k = 4 on it; the record names `retrieval.top_k`, 3 and 4; the comparison gives 7 compared, 1 left out, 1 gained, 0 lost; every wrong request is refused

### Tests for User Story 1 (testing agent) ⚠️

- [ ] T008 [P] [US1] Acceptance test for check AC-001 in `tests/acceptance/test_s4_ac_001_run_make_experiment.py` (marker `store`)
- [ ] T009 [P] [US1] Acceptance test for check AC-002 in `tests/acceptance/test_s4_ac_002_experiment_check_and_compare.py` (marker `store`)
- [ ] T010 [P] [US1] Acceptance test for check AC-003 in `tests/acceptance/test_s4_ac_003_refused_two_changes.py` (marker `store`)
- [ ] T011 [P] [US1] Acceptance test for check AC-004 in `tests/acceptance/test_s4_ac_004_refused_no_change.py` (marker `store`)
- [ ] T012 [P] [US1] Acceptance test for check AC-005 in `tests/acceptance/test_s4_ac_005_refused_absent_or_held_out.py` (marker `store`)
- [ ] T013 [P] [US1] Acceptance test for check AC-006 in `tests/acceptance/test_s4_ac_006_refused_incomplete_baseline.py` (marker `store`)
- [ ] T014 [P] [US1] Unit tests in `tests/unit/test_experiment_against.py` for `runs.experiment_against` (contracts/records.md, "Python names"): one reason line for each row a to g of data-model.md, "Step 10a", in the order of the table and with the wording of the table; every reason that can be examined is returned; the leaves under `question_set` are not counted when the sets differ; the experiment block has the four fields in the order of data-model.md, "The experiment block", with the values as JSON values (5, not "5")
- [ ] T015 [P] [US1] Unit tests in `tests/unit/test_run_make_baseline_option.py`: `run make` has the option `--baseline` (contracts/cli.md); without it the run's `config.experiment` is `null` and no line `baseline:` or `changed parameter:` is printed
- [ ] T016 [US1] Run the tests of User Story 1 and confirm that each fails because the option and the function are missing, in the workspace with a PostgreSQL and in `checks`; report the identifier of the `checks` run

**Checkpoint (red)**: Every test of User Story 1 exists and fails

### Implementation for User Story 1

- [ ] T017 [US1] Implement `runs.experiment_against` in `src/wixqa_rag/runs.py` (data-model.md, "Step 10a" and "The experiment block"; contracts/records.md, "Python names"), with one helper for the parameters that differ, used also by `_differences_of_an_experiment`, so that the command and the check count the same parameters; `runs.py` imports neither the store nor a provider
- [ ] T018 [US1] Add step 10a to `src/wixqa_rag/making.py`: after step 10, only with a baseline; the reason lines of `experiment_against`, then `run make: refused`; otherwise the lines `baseline:` and `changed parameter:` (values with `json.dumps`) and the experiment block in `run.json` in place of `null` (contracts/cli.md; data-model.md, "Step 10a"; depends on T017)
- [ ] T019 [US1] Add `--baseline ID` to `run make` in `src/wixqa_rag/cli.py` and pass it as the keyword `baseline` of `making.command` (contracts/cli.md; contracts/records.md, "Python names"; depends on T018)
- [ ] T020 [US1] Run the tests of User Story 1 and every test of specs 1 to 3 of the workspace tier, and confirm that each passes with no acceptance test changed; confirm the same in `checks` and report its identifier (SC-003)

**Checkpoint (green)**: User Story 1 is done; nothing changed for a run without a baseline

---

## Phase 4: User Story 2 - The experiment run of k = 10 (Priority: P2)

**Goal**: The config `exp-k10` exists; the tests that read its run are written

**Independent Test**: AC-008 passes; AC-010 fails because no run exists

### Tests for User Story 2 (testing agent) ⚠️

- [ ] T021 [P] [US2] Acceptance test for check AC-008 in `tests/acceptance/test_s4_ac_008_exp_k10_config.py` (no marker)
- [ ] T022 [P] [US2] Acceptance test for check AC-010 in `tests/acceptance/test_s4_ac_010_experiment_run_record.py` (marker `experiment`)
- [ ] T023 [US2] Run both tests and confirm that each fails: AC-008 because the config is missing, AC-010 because `experiment.md` names no run

**Checkpoint (red)**

### Implementation for User Story 2

- [ ] T024 [US2] Create `evals/configs/exp-k10.json`: the bytes of `evals/configs/baseline-001.json` with `"name": "exp-k10"` and `"top_k": 10` (contracts/records.md, "`evals/configs/exp-k10.json`"); `diff` of the two files shows two lines
- [ ] T025 [US2] Run T021 and confirm that it passes, and that `python -m wixqa_rag run make --config evals/configs/exp-k10.json --set golden-001 --name exp-k10 --baseline 20261129T223523Z-baseline` without `OPENAI_API_KEY` ends as `run make: not carried out` with the reason that names the key, writing nothing; AC-010 stays red until T034

**Checkpoint**: The config exists; the paid run waits for the review

---

## Phase 5: User Story 3 - The result in the experiment document (Priority: P3)

**Goal**: The test that compares section 7 of the experiment document with the commands exists

**Independent Test**: AC-011, red until T036; its green run is T037

### Tests for User Story 3 (testing agent) ⚠️

- [ ] T026 [US3] Acceptance test for check AC-011 in `tests/acceptance/test_s4_ac_011_experiment_document_result.py` (marker `experiment`): it reads section 7 of `specs/004-exp-more-passages/experiment.md` and compares it with the output of `run compare` and `run report` for the two runs; run it and confirm that it fails because no run exists

---

## Phase 6: User Story 4 - The difference between two runs of one config (Priority: P4)

**Goal**: The test of the repeat run and of the measured difference exists

**Independent Test**: AC-013, red until T036; its green run is T037

### Tests for User Story 4 (testing agent) ⚠️

- [ ] T027 [US4] Acceptance test for check AC-013 in `tests/acceptance/test_s4_ac_013_repeat_run.py` (marker `experiment`): the line `- Repeat run:` of `experiment.md`, the check, the comparison and the report of the repeat run, and the measured difference in section 7 before section 8; run it and confirm that it fails because no run exists

**Checkpoint (red)**: The tests of AC-010, AC-011 and AC-013 exist and fail. The task that runs them green and unchanged, which the template places at the end of each story's phase, is T037 for all three, because they can pass only once the runs are recorded ("Organization" above)

---

## Phase 7: Polish & Cross-Cutting Concerns

### Texts

- [ ] T028 [P] Update `README.md`: `run make --baseline` among the commands; the status line true to that day (the experiment's code exists; its runs are not made)
- [ ] T029 [P] Update `evals/README.md`: `exp-k10.json` in the row for `configs/`; in the row for `runs/`, that an experiment run names its baseline in `config.experiment`; the runs that exist on that day
- [ ] T030 Run part A of `specs/004-exp-more-passages/quickstart.md` in a workspace with a PostgreSQL, step by step; correct in quickstart.md what does not match the commands as built, and replace its sentence on what has run with the identifier of the `checks` run of T020

**Checkpoint (review)**: The code review agent has checked the whole diff against spec.md, experiment.md (sections 1 to 6), the constitution 1.4.0 and contracts/, the workflow change of T002 included, and in particular that `run:baseline` does what it did. Every finding is closed, each fix with its test first; `checks` is green on the head. No paid run starts before this point

### Acceptance and evidence (REQUIRED - last)

- [ ] T031 Confirm that `checks` is green on the head of the pull request; wait until the head on GitHub is the local head and compare the hashes; add the label `acceptance:example`, confirm that its commit is that head and that it is green; then add `acceptance:full` on the same head and confirm that it is green, that `wixqa-001` was restored, and that it added no commit; report the three run identifiers
- [ ] T032 Run every check AC-001 to AC-006 and AC-008 of spec.md exactly as written, in a workspace with a PostgreSQL or by reading the runs of T031, and report each with its outcome; none is reported as passed that was not run
- [ ] T033 (paid) The repeat run (AC-012; FR-019; go-ahead of 2026-11-30). Confirm that nothing is left to push, the local head equals the head on GitHub (hashes compared), `checks` is green on it. Add the label `run:baseline-repeat`; push nothing until the recording job has ended. Confirm that the commit of the run is that head; report the run identifier, the exit code of the step, and every result line of AC-012 as printed in the job log; confirm that the recording job added exactly the three files of `evals/runs/<run id>/` in one commit; pull the branch. If the run is incomplete or failed: stop, tell the owner, and do not go on to T034 without the owner's word
- [ ] T034 (paid) The experiment run (AC-009; FR-007; go-ahead of 2026-11-30), after T033 has ended and its commit is pulled. The same steps with the label `run:exp-k10`; report every result line of AC-009 as printed, among them `baseline: 20261129T223523Z-baseline`, `changed parameter: retrieval.top_k, 5 -> 10`, the three bounds and `spent_usd`; confirm the one commit of the recording job; pull the branch. If the run is incomplete or failed: stop and tell the owner
- [ ] T035 Record an evaluation run in `evals/runs/` and compare it pairwise with the baseline run (constitution 1.4.0, "Development Workflow", step 4): on the branch with both records run `python -m wixqa_rag run check`, `run check --run` for each new run, `run compare --first 20261129T223523Z-baseline --second <repeat>`, `run compare --first 20261129T223523Z-baseline --second <exp-k10>`, and `run report --run <id>` and `run report --run <id> --per-question` for the three runs; report every line as printed. Read nothing from an artifact
- [ ] T036 Write sections 6 and 7 of `specs/004-exp-more-passages/experiment.md` from the output of T035 only (FR-014, FR-015, FR-020): the lines `- Repeat run:` and `- Experiment run:` with the identifiers; first the measured difference between the baseline run and the repeat run (gained, lost, left out with their questions; the questions whose status differs; status counts, `no_answer`, cost, what each spent, latency); then the result of k = 10 (the tables of the template, gained and lost also among single- and multi-article questions, counted from the identifiers and the gold counts of `--per-question`), *n* and *p* of the sign test over all questions, and the verdict of the rule of section 5 as approved; sections 1 to 6 are otherwise not changed. Set the status line to "Run recorded"
- [ ] T037 (DevOps agent) Remove `and not experiment` from `.github/workflows/checks.yml` and from the scopes of `.github/workflows/acceptance.yml`, in a commit of its own, after T036 is on the branch; confirm that AC-010, AC-011 and AC-013 pass in the `checks` run of that commit, and that `python -m pytest -m "not real_data and not paid"` (AC-007) passes in a workspace with a PostgreSQL or in `acceptance`, scope `example`; report the identifiers
- [ ] T038 (the owner; recorded by the spec agent) Present to the owner the verdict of the rule, the measured difference and the cost, in plain words with a translation; the owner decides. The spec agent writes section 8 of `experiment.md` with the decision, its day and the three run identifiers, and sets the status line to "Decided by the owner on <day>" (FR-017, FR-021)
- [ ] T039 Update the texts to what the repository now contains: the status line of `README.md` and the row for `runs/` in `evals/README.md`, with the two run identifiers; the sentence on what has run in `quickstart.md`; the status line of issue #16. Every day is read from the run it cites
- [ ] T040 Write the description of the pull request to what was built and found: the option, the config, the two runs with their identifiers, the measured difference, the comparison of k = 10 with the sign test, the cost of both runs, the owner's decision, and what was not measured (answer quality); it ends with `Spec: specs/004-exp-more-passages`, `Closes #16`, `Run: <run id of exp-k10>` and `Compared-With: 20261129T223523Z-baseline`, and names the repeat run in its body. Confirm that the head of the pull request on GitHub is the local head and that the description names that head's state; mark the pull request ready; only then tell the owner to merge by squash with the title and the description as the commit message

> **NOTE: The run's identifier goes into the pull request (`Run:` and `Compared-With:`). The experiment run is compared with the baseline run; the repeat run is named in the description and in the experiment document**

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none; T003 checks T002; T004 after T001 to T003
- **Foundational (Phase 2)**: after Setup; blocks Phase 3
- **Phase 3 (US1)**: after Phase 2; blocks the paid runs
- **Phase 4 (US2)**: T021 and T022 can be written with Phase 3; T024 after T023
- **Phases 5 and 6**: their tests can be written with Phase 4
- **Phase 7**: texts after Phase 4; the review after the texts; T031 and T032 after the review; T033, then T034, then T035 to T037; T038 after T036; T039 and T040 after T038

### User Story Dependencies

- **US1 (P1)**: none beyond the example data
- **US2 (P2)**: needs US1 for its run (T034)
- **US3 (P3)**: needs the runs of US2 and US4
- **US4 (P4)**: needs US1's workflow change only; its run (T033) comes before that of US2 (plan.md, "Why the repeat comes first")

### Parallel Opportunities

- T001 with T002; T005 with T006; T008 to T015; T021 with T022; T028 with T029
- Nothing in "Acceptance and evidence" runs in parallel: each paid run and its recording end before the next step

---

## Parallel Example: User Story 1

```bash
Task: "Acceptance test for check AC-001 in tests/acceptance/test_s4_ac_001_run_make_experiment.py"
Task: "Acceptance test for check AC-003 in tests/acceptance/test_s4_ac_003_refused_two_changes.py"
Task: "Unit tests in tests/unit/test_experiment_against.py"
```

---

## Implementation Strategy

1. Setup and the example data (T001 to T007).
2. User Story 1, red then green (T008 to T020): the MVP; it is what every later experiment needs.
3. The config and the tests of the result (T021 to T027).
4. Texts and review (T028 to T030, checkpoint).
5. The two paid runs in order, then the result, the decision and the description (T031 to T040).

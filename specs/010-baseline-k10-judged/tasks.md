---

description: "Task list for spec 010: a new baseline with ten passages, judged"
---

# Tasks: A new baseline with ten passages, judged

**Input**: Design documents from `/specs/010-baseline-k10-judged/`

**Prerequisites**: plan.md, spec.md (approved by the owner on 2026-12-02), research.md, data-model.md, contracts/, quickstart.md

**Tests**: REQUIRED (constitution, "Development Workflow"). The testing agent writes one acceptance test for each check of spec.md, "Acceptance Checks", and the tests MUST fail before any implementation task they cover starts. The coding agent MUST NOT change an acceptance test; a test that is wrong goes back to the testing agent.

**Organization**: Grouped by user story, with three departures from the order of the stories, each for a reason. (1) Every test that can be written before the paid steps is written in one block (Phase 2) and shown red on GitHub Actions in one run (T016), before any code; this is the order of work asked for: setup, tests first with a red run, code, CI, then the paid run. (2) The 15 earlier tests of FR-009 are moved at the replacement, in User Story 2 (T027), not in Phase 2, so that they keep checking the former baseline through the line `- Baseline run:` until the owner accepts the new run (research.md, section 3). (3) The tests that need the records of this spec carry the marker `replacement`; they stay red from T016 until those records exist, are left out of CI from T021, and their green run is T035.

**Roles**: Every task names its role. Tasks under a "Tests" heading belong to the testing agent, tasks under a "CI/CD" heading to the DevOps agent, the other tasks to the coding agent, unless a task names the spec agent, the orchestrator or the owner. The code review agent checks the diff against spec.md, the constitution in force (2.2.0 since the merge of `main` on 2026-12-04; 2.1.0 before) and contracts/ at the review checkpoint; that check is not a task. The tick boxes are kept by the orchestrator.

## Format: `[ID] [P?] [Story] (role) Description`

- **[P]**: can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: US1 to US4 of spec.md
- **(paid)**: the task spends money at a provider and starts only with the owner's go-ahead for it. **(free)**: the task runs on GitHub Actions and calls no provider for money

## Path Conventions

Single project: the package in `src/wixqa_rag/`, tests in `tests/`, workflows in `.github/workflows/`. The acceptance tests of this feature are `tests/acceptance/test_s10_ac_NNN_<words>.py`. "contracts/", "data-model.md", "research.md" and "quickstart.md" without a path mean the documents of this feature.

## How the tests are run

| Tier | What it runs | Where | How it starts |
|---|---|---|---|
| workspace | `uv run pytest -m "not provider and not real_data and not paid and not reranker and not replacement"` | the agent's workspace | the agent |
| `checks` | also `store`; never `replacement` from T021 until T035 | GitHub Actions | by itself, for every push |
| `acceptance`, scopes `example`, `full` | also `provider`, and `real_data` for `full`; never `replacement` from T021 until T035 | GitHub Actions | the labels `acceptance:example`, `acceptance:full` (free) |
| `run:baseline-k10`, `run:judge-001` | AC-002, AC-009 | GitHub Actions, with the key | a person, after the owner's go-ahead |

Rules learned from specs 3 to 009: before a label is added, the head of the pull request on GitHub equals the commit pushed; while a job that can record is in progress, nothing is pushed, and the branch is pulled afterwards; artifacts cannot be downloaded in the workspaces, so results are read from the recorded files and the job logs; a day in a text is read from the record it cites.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: the approved documents on the branch and the marker

- [x] T001 (spec agent) Record the owner's approval of 2026-12-02 in `specs/010-baseline-k10-judged/spec.md` (`a9540ee`); apply C1 to C4 to `.specify/memory/constitution.md` (version 2.1.0, numbered 2.2.0 since T040) and P3, P5, P6, P7 to `PROJECT.md` (`818a0cd`); write plan.md, research.md, data-model.md, contracts/, quickstart.md (`2b28587`) and this list
- [ ] T002 (spec agent) Set the status line of issue #29 to what exists: the spec approved on 2026-12-02, the amendment applied (2.1.0, numbered 2.2.0 since T040), the plan and the task list written; no test, no code, no run, no judging; no paid step has a go-ahead
- [x] T002a (spec agent) Put amendments A (FR-012) and B ("Acceptance Checks", first paragraph) of plan.md, "Proposed amendments of spec.md", before the owner, one question at a time, with the recommended answer, a summary in plain words and a full translation kept outside the repository. After the owner's explicit word, write the approved words into `specs/010-baseline-k10-judged/spec.md` with the day in its status line and "Clarifications"; the orchestrator commits. Done: the owner approved both on 2026-12-03; spec.md carries their words
- [x] T003 (DevOps agent) Add to `pyproject.toml`, `[tool.pytest.ini_options] markers`, the marker `replacement` with the text of data-model.md, "The marker `replacement`"; change no selection of any workflow; push; when the head on GitHub equals the local head, confirm that `checks` is green; report its identifier

---

## Phase 2: Tests first (all stories, before any code)

**Purpose**: one test for each check of spec.md except AC-002, AC-009 (commands of a workflow job made once; their records are read by T006 and T010) and AC-007 (the whole suite), and the unit tests of the added report line. The 15 tests of FR-009 are not touched here (T027).

**⚠️ CRITICAL**: no task of Phase 3 starts before T016 has reported the red run

### Tests (testing agent)

- [x] T004 [P] [US1] Acceptance test for AC-001 in `tests/acceptance/test_s10_ac_001_config_baseline_002.py` (no marker): the command as written; exit code 0 expected; fails today because `evals/configs/baseline-002.json` does not exist (data-model.md, "The pipeline config `baseline-002`")
- [x] T005 [P] [US1] Acceptance test for AC-008 in `tests/acceptance/test_s10_ac_008_run_requests.py` (no marker), in the manner of `tests/unit/test_read_run_request.py` but on the repository's own files: `LABEL=run:baseline-k10`, `LABEL=run:judge-001` and `LABEL=run:baseline`, each with `BRANCH=010-baseline-k10-judged` and without `GITHUB_OUTPUT`; the outputs of data-model.md, "The request file `runs.json`"; fails today because `specs/010-baseline-k10-judged/runs.json` does not exist
- [x] T006 [P] [US1] Acceptance test for AC-003, with the record of AC-002, in `tests/acceptance/test_s10_ac_003_new_baseline_record.py` (marker `replacement`): the command of AC-003 as written and every observable result it lists; from the record of the run that `N` names, what AC-002 requires of it (`pipeline_config` `baseline-002`, `budget_usd` 1.0, `spent_usd` at most 1.0, the name `baseline-k10` in the identifier, `config.experiment` null; data-model.md, "The new baseline run")
- [x] T007 [P] [US1] Acceptance test for AC-004 in `tests/acceptance/test_s10_ac_004_compare_with_exp_k10.py` (marker `replacement`): the command as written; the lines `compared:`, `left out:`, `gained:`, `lost:` with their identifiers and `run compare: done`; the same counts and identifiers stand in the section `## Baselines` of `evals/README.md`, with the count of questions whose lists differ as the read of quickstart.md, step 6, gives it
- [x] T008 [P] [US2] Acceptance test for AC-005 in `tests/acceptance/test_s10_ac_005_baseline_lines.py` (marker `replacement`): the command as written; also, read by hand, that each of the two lines stands in the list under `### Decided` and has the form of data-model.md, "The two lines of `PROJECT.md`"
- [x] T009 [P] [US2] Acceptance test for AC-006 in `tests/acceptance/test_s10_ac_006_recorded_runs_unchanged.py` (no marker): the command as written; it passes today; it is shown able to fail in T016
- [x] T010 [P] [US3] Test of the record of AC-009 in `tests/acceptance/test_s10_ac_009_new_baseline_judging_record.py` (markers `real_data` and `replacement`), in the manner of `tests/acceptance/test_s9_ac_016_baseline_judging_record.py`: the run that `N` names has exactly one judging; `judge check --run "$N"` passes; the judging is complete, names `calibration-001` and `judge-001`, has 400 items judged, `budget_usd` 2.0 and `spent_usd` at most 2.0 (data-model.md, "The judging of the new baseline")
- [x] T011 [P] [US3] Acceptance test for AC-010 in `tests/acceptance/test_s10_ac_010_new_baseline_judging_report.py` (markers `real_data` and `replacement`): the command as written; every observable result it lists; a criterion is printed exactly when both its rates are at least 0.9000; when *correct* is printed, the line `correct, no_answer of the run:` follows it with the count of `no_answer` of the run's `results.jsonl` (contracts/commands.md)
- [x] T012 [P] [US3] Acceptance test for AC-011 in `tests/acceptance/test_s10_ac_011_former_baseline_judging.py` (marker `real_data`): the command as written; it passes today and is shown able to fail in T016
- [x] T013 [P] [US3] Unit tests of the added line of `judge report` in `tests/unit/test_judge_report_no_answer.py` (no marker), with the example world of `tests/unit/test_judge_report.py`: with a threshold that lets *correct* through, the line `correct, no_answer of the run: 1 of 8 questions` follows `correct, multi-article questions:` directly (contracts/commands.md, the example run `20261101T100000Z-example-a`); with *correct* withheld, no line starts with `correct, no_answer`; with `--threshold none`, the same as withheld; every other line of the report, in its order, is the one the code of `7fde34f` prints for the same input
- [x] T014 [P] [US4] Acceptance test for AC-012 in `tests/acceptance/test_s10_ac_012_texts_equal_reports.py` (markers `real_data` and `replacement`): the commands of AC-003 and AC-010; each number that AC-012 lists stands in `evals/README.md`, section `## Baselines`, and in `PROJECT.md` (P4) as the reports print it; the calibration note stands wherever TPR, TNR or a figure appears (data-model.md, "The texts")
- [x] T015 [P] Acceptance test for AC-013 in `tests/acceptance/test_s10_ac_013_amendment.py` (no marker): the command as written; it passes since `818a0cd` and is shown able to fail in T016
- [x] T016 (testing agent) The red run: push T004 to T015; when the head on GitHub equals the local head, confirm that `checks` ran and failed, and report its identifier and, for each test, the line on which it fails: T004 and T005 because the config and the request file do not exist; T006, T007, T008 because `N` still names the former baseline or `evals/README.md` lacks the section; T013 because the line does not exist. Add the label `acceptance:full` (free) on the same head and report the same for T010, T011, T014 (no new judging, no line). Show, in the workspace, that the three tests that pass today can fail: T009 on a clone in which one byte of a file of `evals/runs/20261130T004700Z-exp-k10/` is changed and committed; T015 at `a9540ee`, before the amendment; T012, whose `judge check` needs the pinned dataset copy, by its assertion on the list of judgings against a temporary registry with a second folder under `evals/runs/20261129T223523Z-baseline/judgings/`, in a workspace that holds the copy, or else reported as not shown. Confirm that every other test keeps its outcome. Done in `9de7b84`: `checks` run 47080566673 red with 12 failing new tests; `acceptance:full` run 47080582575 red with the same 12 and 6 more (the `real_data` tests); T009 and T015 shown failing in the workspace on broken copies; T012 shown only in part: the workspace cannot reach the dataset host (Hugging Face), which its `judge check` needs

**Checkpoint (red)**: every new test exists and fails for its reason, or is shown able to fail; no code is written before this point

---

## Phase 3: User Story 1 - The new baseline run is made (Priority: P1) 🎯 MVP

**Goal**: the run of `baseline-002` on `golden-001`, recorded on the branch

**Independent Test**: after T023, the record is in the registry with 200 entries, none `not_asked`, no experiment, the config of `baseline-002`, at most 1.00 spent; AC-001 and AC-008 pass at T020, AC-003 and AC-004 at T030

### Tests for User Story 1

T004 to T007 (Phase 2), red at T016.

### Implementation for User Story 1

- [x] T017 [P] [US1] (coding agent) Create `evals/configs/baseline-002.json`: `evals/configs/baseline-001.json` with `name` and `retrieval.top_k` changed as data-model.md, "The pipeline config `baseline-002`" gives them, every other byte the same; confirm `diff` shows exactly those two lines
- [x] T018 [P] [US1] (coding agent) Create `specs/010-baseline-k10-judged/runs.json` exactly as data-model.md, "The request file `runs.json`" gives it
- [x] T019 [P] [US3] (coding agent) In `src/wixqa_rag/judgereport.py`, print the line of contracts/commands.md, "The addition to `judge report`", after the three lines of *correct* when they are printed; count the entries of `context.run.entries` whose `status` is `no_answer`; change nothing else; update the docstring of the module
- [x] T019a [US3] (testing agent) Amendment C of spec.md, approved by the owner on 2026-12-03: in `tests/acceptance/test_s9_ac_011_judge_report_threshold_050.py::test_ac_011_the_lines_from_the_threshold_on_are_those_of_the_contract`, the list `FROM_THE_THRESHOLD` gains, right after `correct, multi-article questions: 1 of 4 (0.2500)`, the line `correct, no_answer of the run: 1 of 8 questions` (contracts/commands.md); nothing else in the file changes but a sentence of its docstring that names amendment C. Show it red on the code before `14e4d35` (in the workspace, the module `src/wixqa_rag/judgereport.py` of `a796609`) and green on `14e4d35`; push; report the identifier of the `checks` run Done: commit 5347e3f; red locally on the code of a796609, green on 14e4d35.
- [x] T020 (coding agent) Run T004, T005 and T013 and confirm that they pass with no test changed; run the workspace tier and confirm no other outcome changed (the tests marked `replacement` stay red); push; report the identifier of `checks`, which is still red only for the tests marked `replacement` Done: T004, T005, T013 pass unchanged (14e4d35); `checks` 47096646590 on 5347e3f fails only on the 7 tests marked `replacement` (AC-003 ×3, AC-004 ×2, AC-005 ×2).

### CI/CD (DevOps agent)

- [x] T021 (DevOps agent) Add `and not replacement` to the selection of `.github/workflows/checks.yml` and of the scopes `example` and `full` of `.github/workflows/acceptance.yml`, with the sentences of contracts/workflow.md, "What changes"; nothing else changes; push; confirm `checks` green; add `acceptance:example`, then `acceptance:full` (free) on that head and confirm both green; type AC-008 by hand and report its output

### The README's results section (amendment D, FR-020)

- [x] T021a [US1] (testing agent) Tests of contracts/results.md, written before the code, without changing the tests of `912ce14` in `tests/unit/test_render_results.py`: new unit tests in `tests/unit/test_render_results_baselines.py` (no marker), on a temporary registry and manifest made in the test (the module's `RUNS_DIR`, `MANIFEST` and `README` replaced for the test): the roles `candidate` and `former-baseline` and their rules; `compared_with` and its rules; a `change` or `combination` row compared with the baseline of its own `run.json`; the column `Compared with`; the three states of the manifest give the rows that contracts/results.md describes; an experiment row's `Δ` and gained/lost unchanged when a candidate or a replacement is added. The acceptance test of AC-014 in `tests/acceptance/test_s10_ac_014_results_section.py` (no marker): the command and every observable result as written, the cells of the five rows read from `README.md` at `912ce14` with `git show`. Push; confirm that `checks` fails on these tests for their reasons (no role, no field, no column) and that every other test keeps its outcome; report the identifier of the `checks` run Done in `a34a382`: `checks` run 47125190319 red for these tests
- [x] T021b [US1] (coding agent) In `scripts/render_results.py`, contracts/results.md, "The section" and the rules of "The manifest" (`ResultsManifest.baseline`, `ResultsManifest.runs[].role`, `ResultsManifest.runs[].decision`, `ResultsManifest.runs[].compared_with` of data-model.md); `evals/results-manifest.json` in state 1; run `python scripts/render_results.py` and commit the README with them, in one commit; change no test; confirm T021a and `tests/unit/test_render_results.py` pass and the workspace tier keeps its outcome; push; confirm `checks` green; report the identifier Done in `a218d10`: `checks` run 47128607603 green
- [x] T021c [US1] (testing agent) Tests for the four points of the re-review of `a218d10`, in `tests/unit/test_render_results_baselines.py` and `tests/acceptance/test_s10_ac_014_results_section.py`, without changing the tests of `912ce14`: (1) the header of the difference column is `Δ vs compared run` in states 1, 2 and 3; (2) in state 3 the repeat row's label is `Former baseline, repeated` and its change `none: the former baseline's config run again`; (3) each refusal of contracts/results.md, "Refusals, each a tested rule", among them an entry of the role `baseline`, `former-baseline`, `candidate` or `repeat` without `compared_with`; (4) the heading and the sentence under the chart of each state as contracts/results.md, "What each state prints", gives them, and no sentence about a row of another state. Push; confirm that `checks` fails on them for their reasons and that every other test keeps its outcome; report the identifier
- [x] T021d [US1] (coding agent) Make T021c pass: `scripts/render_results.py` (contracts/results.md, "The section" and "Refusals"), the README regenerated with `python scripts/render_results.py`, in one commit; the manifest of state 1 stays as it is; change no test; confirm the workspace tier keeps its outcome; push; confirm `checks` green; report the identifier

**Review checkpoint** (again after T021d, before T023): the code review agent checks the diff from `7fde34f` against spec.md, the constitution 2.1.0 and contracts/: in particular that `run make`, `judge make`, `judge check`, `read-run-request.sh` and the recording jobs are unchanged, that `judge report` changed by the one line only, that no file under `evals/runs/` changed, and that `render_results.py` compares every `change` and `combination` row with the baseline of its own `run.json`, with the cells of the five rows unchanged from `912ce14` (FR-020). Each finding is closed, test first, before T022

### The run (paid)

- [x] T022 [US1] (spec agent) Put before the owner, in plain words with a full translation kept outside the repository: the run (config `baseline-002`, name `baseline-k10`), its budget 1.00, its bound of a question 0.00877476 and the estimate of about 0.065 US dollar (research.md, section 2); ask for the go-ahead for this one run Done: the owner gave the go-ahead on 2026-12-03 (in the owner's words, translated: "I allow the paid run"; budget 1.00 US dollar, config `baseline-002`, run `baseline-k10`), recorded in the status line of spec.md
- [x] T023 [US1] (paid) (coding agent) After the owner's go-ahead (T022) and the review of T021d: confirm `checks` green on the head, the heads equal and nothing left to push; add the label `run:baseline-k10`; push nothing until the job "record the run" has ended; report the run identifier, the exit code, every line of AC-002 from the log and `spent_usd`; confirm that the recording job added exactly the three files of the run in one commit; pull. If the run stopped at its budget or failed, stop and tell the owner through the orchestrator; a further attempt needs the owner's word (FR-006) Done: workflow run 47142624513 (label added by the owner by hand); run `20261203T154719Z-baseline-k10`, exit code 0, complete (178 answered, 22 no_answer), `spent_usd` 0.06496252 of 1.00, `record check: passed`; recorded in `fc24ffd` (the three files of the run, one commit)
- [x] T023a [US1] (coding agent) Right after the pull of T023, before anything else is pushed or labelled: the manifest of state 2 (contracts/results.md, "The three states of the manifest"), with the run identifier of T023; run `python scripts/render_results.py`; commit the manifest and the README in one commit; push; confirm `checks` green on that head, the first head with the eighth run that a task uses (FR-020); report the identifier. If the run is incomplete, its entry is still added, with the role `candidate`, so that the README stays current, and the owner is told
- [x] T024 [US1] (coding agent) In the workspace, with the identifier of T023 typed: `run check --run <id>`, `run report --run <id>`, `run compare --first 20261130T004700Z-exp-k10 --second <id>` and the read of quickstart.md, step 6; report every line, the count of questions whose lists differ, and for each such question whether the recorded similarities differ; confirm that `checks` of T023a is green (research.md, "Not checked", 5) and report its identifier Done: `run check --run 20261203T154719Z-baseline-k10` passed; `run compare` with `exp-k10`: compared 200, left out 0, gained 0, lost 0; the generation lists of 3 questions differ (`wixqa_simulated-059`, `wixqa_simulated-152`, `wixqa_simulated-171`), and for each the recorded similarities differ (by less than 0.0001); `checks` 47144266051 green on `a937bdc`
- [x] T025 [US1] (spec agent) Put before the owner, in plain words with a full translation kept outside the repository: the report of the new run next to the former baseline's (status counts, `all_found` and `share_found` in the three breakdowns, cost, latency), the comparison with `exp-k10` and the lists, and the question whether this run is the new baseline (FR-007, FR-010) Done before T026: the owner had the report of the run when he accepted it.

**Checkpoint**: the run is recorded and complete. AC-003 and AC-004 pass only once `PROJECT.md` names the run (T030)

---

## Phase 4: User Story 2 - The owner accepts the new run as the baseline (Priority: P2)

**Goal**: `PROJECT.md` names the new baseline and the former one; the checks of specs 3 to 9 keep checking the former baseline

**Independent Test**: AC-005, AC-006 and AC-007 pass; no file of a recorded run changed

- [x] T026 [US2] (the owner) Says whether the run of T023 is the new baseline. If not, nothing below is done and the run stays a plain run of the registry (spec, Edge Cases) Done: the owner accepted `20261203T154719Z-baseline-k10` as the baseline on 2026-12-03 (translated: "Yes, I accept").

### Tests for User Story 2

- [x] T027 [US2] (testing agent) After T026, the move of FR-009: in the 15 test files of data-model.md, "The 15 checks of FR-009", read the line `- Former baseline run:` instead of `- Baseline run:`, with the shell expression of AC-005 and the Python reader of data-model.md; in `tests/acceptance/_judge_checks.py`, the expression `BASELINE_RUN` and `baseline_run_of_project`; in `tests/conftest.py`, `FORMER_BASELINE_LINE` and `read_former_baseline_record` beside the readers that exist; new unit tests of that reader on temporary files in `tests/unit/test_former_baseline_line.py`, in the manner of `tests/unit/test_baseline_line.py`. Every other assertion of the 15 tests stays as it is. Confirm with `grep -rln "Baseline run" tests/` that no other test reads the line of the repository's `PROJECT.md`, and report any found Done in `50cce05`.
- [x] T028 [US2] (testing agent) The red run: push T027; confirm that `checks` fails on the 12 tests of specs 3 to 8 because `PROJECT.md` has no line `- Former baseline run:`; show the same for the three tests of spec 009 in the workspace or with `acceptance:full`; report the identifiers and lines Done: `checks` run 47147477349 red (16 failed) and `acceptance:full` run 47147530680 red (16 and 4 of spec 009), all because `PROJECT.md` had no line `- Former baseline run:`.

### Implementation for User Story 2

- [x] T029 [US2] (spec agent) In `PROJECT.md`: P2, the line `- Baseline run:` naming the run of T023 with the day of the owner's word, followed by the line `- Former baseline run:` (data-model.md, "The two lines of `PROJECT.md`"); P1, the sentence at the end of the line "Reference of the experiments"; P4, "Cost of the baseline run" renamed "Cost of the former baseline run", followed by a line with the cost of the new run from its `run.json` (plan.md, "Points the spec leaves open", 5). In the 15 checks of FR-009, in `specs/003-end-to-end-skeleton/spec.md` to `specs/009-judge-and-calibration/spec.md`, replace the expression of `- Baseline run:` by that of `- Former baseline run:`, nothing else; the five checks of paid steps stay (research.md, section 3). With it, in the same commit (coding agent): the manifest of state 3 (contracts/results.md) and `README.md` regenerated with `python scripts/render_results.py` (FR-020: the manifest's `baseline` and the line `- Baseline run:` agree on every commit). The orchestrator commits and pushes Done by the spec agent on 2026-12-03, with the manifest of state 3 and the README regenerated in the same commit; the new run's change text in state 3 is fixed in contracts/results.md.
- [x] T029a [US2] (spec agent) Put amendment E (plan.md, "Proposed amendment E") before the owner, with the recommended answer, a summary in plain words and a full translation kept outside the repository; after the owner's word, write it into spec.md and, as the earlier changes of spec 009's texts, into the three checks of `specs/009-judge-and-calibration/spec.md` with a note; the orchestrator commits Done: the owner approved amendment E on 2026-12-03 (translated: "I approve"); spec.md ("Amendments", AC-011) and AC-016 to AC-018 of `specs/009-judge-and-calibration/spec.md`, each with a note that keeps the old text
- [ ] T029b [US2] (testing agent) After T029a: the tests of AC-011 (`tests/acceptance/test_s10_ac_011_former_baseline_judging.py`) and of spec 009's AC-016 to AC-018 (`tests/acceptance/test_s9_ac_016_baseline_judging_record.py`, `test_s9_ac_017_baseline_judging_report.py`, `test_s9_ac_018_threshold_recorded.py`, `_judge_checks.py`) read the judging as amendment E names it; show red on the code before it and green after (`acceptance:full`); report the identifiers
- [ ] T030 [US2] (testing agent) Run the 15 tests of T027 and T006, T007, T008 in the workspace and confirm that the 15 pass and that T006 and T008 pass (T007 waits for the texts of T034); confirm `checks` green on the head; report the identifiers. AC-003 and AC-005 are typed as written and reported

**Checkpoint**: the replacement is made; the earlier checks pass against the former baseline

---

## Phase 5: User Story 3 - The new baseline is judged (Priority: P3)

**Goal**: one complete judging of the new baseline with `judge-001` and `calibration-001`, and its report

**Independent Test**: AC-009 to AC-011 pass

### Tests for User Story 3

T010 to T013 (Phase 2), red at T016; T013 green at T020.

### Implementation for User Story 3

> **Recorded event (2026-12-03)**: the label `run:judge-001` was added before T029, so workflow run 47155227600 judged the former baseline a second time: judging `20261203T165018Z-judge-001`, complete, 0.999381 US dollar, recorded by `690e719`. Kept by the owner's decision as a check of the judge's repeatability (spec.md, "Recorded events"; `evals/README.md`, section `## Baselines`). FR-013 is not amended. AC-011 of this spec and AC-016 to AC-018 of spec 009 cannot pass as written until their tests follow amendment E (T029a done; T029b). Before T032, the label `run:judge-001` is added only on a head where the line `- Baseline run:` names `20261203T154719Z-baseline-k10`.

- [x] T031 [US3] (spec agent) Before the judging: ask a person to read the provider's page of `gpt-6.1-terra` and the Standard tab of the pricing page (research.md, "Not checked", 1) and record what was read with the day; recompute the estimate and the bound of research.md, section 7, from the run of T023 instead of `exp-k10`, marked as computed on that day; put before the owner, in plain words with a full translation kept outside the repository: the budget 2.00, the estimate, the bound above 2.00 by construction and why the stop keeps the spend within 2.00, and that the calibration set is judged again; ask for the go-ahead for this one judging Done on 2026-12-03: the Standard price of `gpt-6.1-terra` (1.00 and 5.00 per million) was read by the orchestrating agent, not by a person, from https://developers.openai.com/api/docs/pricing, matching `judge-001.json`; the estimate recomputed from the new run (research.md, section 7: about 1.28; bound about 20.71); the owner gave the go-ahead for the judging on 2026-12-03 (budget 2.00).
- [ ] T032 [US3] (paid) (coding agent) After T029 and the owner's go-ahead: confirm `checks` green, the heads equal, nothing left to push; add the label `run:judge-001`; push nothing until the job "record the judging" has ended; report the judging identifier, the exit code, every line of AC-009 and of the two reports from the log, and `spent_usd`; confirm that the recording job added exactly the four files of the judging in one commit; pull. If the judging stopped at its budget, failed, or is not complete, it is recorded and never reported; stop and tell the owner; nothing is judged again without the owner's word (FR-014)
- [ ] T033 [US3] (coding agent) AC-010 and AC-011: report every line of `judge report` for the new judging from the log of T032; in a workspace with the pinned dataset copy, if one is at hand, type AC-010 and AC-011 as written and report the outcome; report nothing as passed that was not run

**Checkpoint**: the judging is recorded and complete

---

## Phase 6: User Story 4 - The public texts say what was measured (Priority: P4)

**Goal**: README, `evals/README.md` and `PROJECT.md` give the numbers of the reports

**Independent Test**: AC-012 passes

### Tests for User Story 4

T014 (Phase 2), red at T016; T007 for the numbers of the comparison.

### Implementation for User Story 4

- [ ] T034 [US4] (coding agent) Write the section `## Baselines` of `evals/README.md` and the status paragraph of `README.md` (data-model.md, "The texts"; FR-015 to FR-017), every number copied from the output of `run report`, `run compare`, the read of quickstart.md step 6, and `judge report`, the calibration note wherever TPR, TNR or a figure appears, and the count of `no_answer` next to the figure of *correct*; then (spec agent) add the cost of the judging to the line of P4 in `PROJECT.md`. Every day is read from the record it cites
- [ ] T035 (DevOps agent) In a commit of its own, after T023, T029, T032 and T034 are on the branch: remove `and not replacement` from `.github/workflows/checks.yml` and the scopes of `.github/workflows/acceptance.yml`; confirm `checks` green; add `acceptance:full` (free) and confirm that T006 to T014 pass there; confirm that `git diff origin/main -- .github/` is empty; report the identifiers

**Checkpoint**: every test of this feature passes unchanged

---

## Phase 7: Polish & Cross-Cutting Concerns

### Acceptance and evidence (REQUIRED - last)

- [ ] T036 (coding agent) Type every check AC-001 to AC-014 of spec.md exactly as written and report each with its outcome; AC-002 and AC-009 from the logs of T023 and T032, as they were made once; AC-007 as `python -m pytest -m "not real_data and not paid"`; none is reported as passed that was not run
- [ ] T037 (coding agent) The evaluation run of this feature is the run of T023, recorded in `evals/runs/`. It is compared with `20261130T004700Z-exp-k10` only as the report of FR-018 (T024), which carries no decision; it is not an experiment. Its pull request names `Run: 20261203T154719Z-baseline-k10` and `Compared-With: 20261129T223523Z-baseline`, the run the README's results section compares it with (FR-020), with no decision, as FR-017 says since amendment F (approved by the owner on 2026-12-04): constitution 2.1.0 writes `Compared-With: none` only for the first run
- [ ] T038 (spec agent) Set the status line of issue #29 to what exists: the run, the replacement with its day, the judging, what the report prints and what it withholds, the spend; what was not done
- [ ] T039 (coding agent) Write the description of pull request #30 to what was built and found: the amendment 2.2.0 (approved as 2.1.0, renumbered at the merge of `main`), the config, the run and its cost, the replacement, the move of the 15 checks, the added report line, the judging with TPR and TNR and the note, the figures printed or withheld, the count of `no_answer`, what was not measured (no conclusion about the effect of k on answer quality, FR-019); it ends with `Spec: specs/010-baseline-k10-judged`, `Closes #29`, `Run: 20261203T154719Z-baseline-k10`, `Compared-With: 20261129T223523Z-baseline` (T037), and one line `Judge-Run: <judging id>` for each judging it cites, at least `20261204T085229Z-judge-001` (constitution 2.1.0, "Task tracking and commits"); nothing follows them but the footer of the agents' tool. Keep the pull request a draft; confirm its head on GitHub equals the local head; the owner is asked to merge only then

> **NOTE**: the run's identifier goes into the pull request (`Run:`); `Compared-With: 20261129T223523Z-baseline` (T037).

### Merge of `main` (2026-12-04)

- [x] T040 (spec agent) Merge `origin/main` into the branch (a merge commit) to resolve the conflict of pull request #30 in `.specify/memory/constitution.md` and `PROJECT.md`, as the owner asked on 2026-12-04: keep the pull-request rules of version 2.1.0 from `main` (#35) and this spec's paragraph "Replacing the baseline", numbered 2.2.0 (MINOR) and dated 2026-12-04; in `PROJECT.md` the history of versions in order; plan.md and this list name 2.2.0; propose amendment F (plan.md) to the owner; correct the closing lines of the description of #30 (T037, T039)
- [x] T040a (spec agent) After the owner's word on amendment F, write its words into `specs/010-baseline-k10-judged/spec.md` with the day in its status line and "Clarifications"
- [x] T041 (testing agent) After T040a: `AC_013` in `tests/acceptance/_s10_checks.py` and the docstring and message of `tests/acceptance/test_s10_ac_013_amendment.py` read `2.2.0` where they read `2.1.0`; nothing else changes. Show it red on the tree before T040 and green on the merge; push; report the identifier of the `checks` run. Until then `checks` fails on this one test Done in `7971fe1`: red in the workspace on the tree of `1e52cf8` (the constitution says `Version**: 2.1.0`), green on the merge; `checks` run 47360735491 green (4567 passed, 0 failed). At the owner's word of 2026-12-04 the name of the test function reads `2_2_0` too

### Constitution 2.3.0 (pull request #44, 2026-12-05)

- [x] T040b (spec agent) After the owner's word on amendment G (2026-12-05), write its words into `specs/010-baseline-k10-judged/spec.md` (status line, "Amendments", SC-005, AC-013) and `specs/010-baseline-k10-judged/plan.md` ("Amendment G")
- [x] T041a (testing agent) After T040b, on the branch of pull request #44: `AC_013` in `tests/acceptance/_s10_checks.py` reads the command of AC-013 as amended by G; the docstring, the name of the test function and its message in `tests/acceptance/test_s10_ac_013_amendment.py` say what the check now checks (the paragraph "Replacing the baseline" and the line of `PROJECT.md` that records the amendment to version 2.2.0), not a version of the constitution; nothing else changes. Show it red on a tree before the amendment (as in T016) and green on the head; push; report the identifier of the `checks` run. Until then `checks` fails on this one test. Done in `b758947` (only those two files): red in the workspace on temporary copies of the head tree, one with the paragraph `Replacing the baseline` removed and one with the line of `PROJECT.md` changed, 1 failed each (`a9540ee` is not in the shallow clone); green on the head, 1 passed; `ruff check` and `ruff format --check` passed; `checks` run 47562128000 (job 145805572846) green on `b758947` (4593 passed, 0 failed)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup**: T001 done; T002a done (2026-12-03); T002 and T003 at once
- **Tests first**: T004 to T015 after T003, in parallel; T016 after all of them
- **US1 code**: T017, T018, T019 after T016, in parallel; T019a after T019; T020 after them; T021 after T020; T021a after T021; T021b after T021a; T021c after T021b; T021d after T021c; review after T021d; T022 after the review; T023 after T022 and the owner's go-ahead; T023a at once after T023; T024 after T023a; T025 after T024
- **US2**: T026 after T025; T027 after T026; T028 after T027; T029 after T028; T029a after T029; T029b after T029a; T030 after T029
- **US3**: T031 after T030; T032 after T031 and the owner's go-ahead; T033 after T032
- **US4**: T034 after T033; T035 after T034
- **Acceptance and evidence**: T036 after T035; T037, T038, T039 after T036
- **Merge of `main`**: T040 done; amendment F approved by the owner on 2026-12-04, T040a and T041 done; T036 reports AC-013 after T041
- **Constitution 2.3.0**: amendment G approved by the owner on 2026-12-05, T040b and T041a done

### User Story Dependencies

- **US1**: needs Phase 2. Its paid run is independent of the other stories
- **US2**: needs the recorded run of US1 and the owner's word
- **US3**: needs US2, because the judging workflow judges the run that the line `- Baseline run:` names (FR-010)
- **US4**: needs US1 to US3, because it reports their numbers

### Within Each User Story

- Tests are written and red before the code they cover; the coding agent never changes an acceptance test
- No paid task starts without the owner's go-ahead for that task
- Nothing is pushed while a recording job runs

### Parallel Opportunities

- T002 and T003
- T004 to T015 (twelve files)
- T017, T018, T019

---

## Parallel Example: Phase 2

```bash
Task: "Acceptance test for AC-001 in tests/acceptance/test_s10_ac_001_config_baseline_002.py"
Task: "Acceptance test for AC-008 in tests/acceptance/test_s10_ac_008_run_requests.py"
Task: "Unit tests of the added line in tests/unit/test_judge_report_no_answer.py"
```

## Parallel Example: User Story 1

```bash
Task: "Create evals/configs/baseline-002.json"
Task: "Create specs/010-baseline-k10-judged/runs.json"
Task: "Add the line of no_answer to src/wixqa_rag/judgereport.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Setup, tests first, the red run
2. The config, the request file, the report line; CI; review
3. The run (paid, with the owner's go-ahead): the first slice, a recorded run that can be read and compared even if the owner does not accept it

### Incremental Delivery

1. US1: the run recorded
2. US2: the replacement, with the 15 earlier checks moved
3. US3: the judging (paid, with the owner's go-ahead)
4. US4: the texts; the exclusion removed; acceptance and evidence

---

## Notes

- Paid tasks: T023 (at most 1.00 US dollar) and T032 (at most 2.00). Free labels: `acceptance:example` and `acceptance:full` in T016, T021, T028, T035
- Moving the 15 earlier checks of FR-009 is task T027 (tests) and T029 (the command texts in specs 003 to 009)
- For the next spec, not this one: a change of the generation model adds a price entry to the config, which may change how `run make --baseline` and `run check` count changed parameters (research.md, section 10)

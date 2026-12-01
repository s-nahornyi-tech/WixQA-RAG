---

description: "Task list of spec 009: the judge and its calibration on known answers"
---

# Tasks: Judge and calibration

**Input**: Design documents from `/specs/009-judge-and-calibration/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (cli.md, records.md, workflow.md), quickstart.md, runs.json; the amendment of the constitution to 2.0.0 and the changes P1 to P11 of `PROJECT.md` in this branch; `main` at `4103189`

**Tests**: REQUIRED for every feature of this project (constitution, "Development Workflow"). In every user story the tests come first: the testing agent writes one acceptance test for each check in the "Acceptance Checks" of spec.md, and the tests MUST fail before any implementation task of that story starts. The coding agent MUST NOT change an acceptance test; a test that is wrong goes back to the testing agent.

**Organization**: Tasks are grouped by user story, with three departures from the order of the stories. (1) User Story 2 (the calibration set) is built before User Story 1 (the judging), because every check of User Story 1 starts with the build of AC-001 (plan.md, "Points the spec leaves open", 1). (2) The tests of User Story 4 that read recorded files (AC-015 to AC-018) are written in their phase and stay red until those files exist; their green run is T071. (3) The paid steps, the free build of `calibration-001` and the owner's threshold stand last, in "Acceptance and evidence", after the review. AC-015 and AC-016 have no test of their own: each is the command of a workflow step, made once; tests read their records (T048, T049).

**Roles**: Every task names its role. Tasks under a "Tests" heading belong to the testing agent, tasks under a "CI/CD" heading to the DevOps agent, and the other tasks to the coding agent, unless a task names the spec agent, the orchestrator or the owner. The code review agent checks the diff against spec.md, the constitution 2.0.0 and contracts/ at the review checkpoint; that check is not a task in this list. A finding of the review is closed before the work goes on, and each fix has its test first. The tick boxes of this list are kept by the orchestrator.

## Format: `[ID] [P?] [Story] (role) Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1 to US4)
- **(paid)**: The task spends money at a provider. **(free)**: the task runs on GitHub Actions and calls no provider
- Exact file paths are in the descriptions

## Path Conventions

Single project: the package in `src/wixqa_rag/`, tests in `tests/`, workflows in `.github/workflows/`, judge configs in `evals/judges/`, calibration sets and the threshold in `evals/calibration/`, judgings in `evals/runs/<run id>/judgings/`. The acceptance tests of this feature are named `tests/acceptance/test_s9_ac_NNN_<words>.py`. "contracts/" and "data-model.md" without a path mean the documents of this feature.

## How the tests are run

| Tier | What it runs | Where | How it starts |
|---|---|---|---|
| workspace | The tests without a marker | The agent's workspace | `uv run pytest -m "not provider and not real_data and not paid and not reranker and not judging"` |
| `checks` | Also `store`; never `reranker`; never `judging` from T004 until T071 | GitHub Actions | By itself, for every push |
| `acceptance`, scopes `example` and `full` | Also `provider`, and `real_data` for `full`; never `paid`, `reranker`, or `judging` from T004 until T071 | GitHub Actions | The labels `acceptance:example` and `acceptance:full` |
| `acceptance:paid` | The tests marked `paid`: AC-014 and spec 3's | GitHub Actions, with the key | By hand |
| `run:calibration-001`, `run:judge-001` | AC-015, AC-016 | GitHub Actions; the key for `run:judge-001` only | By hand |

Rules learned from specs 3 to 008:

- **Before a label is added**: wait until the head of the pull request on GitHub is the commit that was pushed, compare the two hashes, and only then add the label; when the job has started, confirm that its commit is that head.
- **While a job that can record is in progress, nothing is pushed to the branch.** From the label of the free build or the paid judging until its recording job has ended, no push; afterwards the branch is pulled before anything else is pushed.
- **The artifact of a job cannot be downloaded in the agents' workspaces.** Results are read from the recorded files on the branch and from the log of the job.
- **The description of the pull request is written before the owner merges.** It is checked against the head of the pull request, and the owner is asked to merge only after that.
- **Dates in texts** are read from the record they cite: its start time in UTC, or the owner's local date where the text says so.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: The amendment, the plan and the task list are on the branch; `judging` is left out of the selections

- [ ] T001 (orchestrator) Pull `009-judge-and-calibration`; confirm that its base is `main` at `4103189` and its head `59da851` before the spec agent's files; commit the amendment (`.specify/memory/constitution.md` at 2.0.0, without its Sync Impact Report comment if the orchestrator follows the constitution skill's rule that the report is removed before the commit; the report's content goes into the commit message) and `PROJECT.md` (P1 to P11) in one commit, and the spec agent's documents (`specs/009-judge-and-calibration/plan.md`, `research.md`, `data-model.md`, `contracts/cli.md`, `contracts/records.md`, `contracts/workflow.md`, `quickstart.md`, `runs.json`, `tasks.md`) in a second; push; confirm that `git diff origin/main --stat` touches nothing outside `.specify/memory/constitution.md`, `PROJECT.md` and `specs/009-judge-and-calibration/`; report the commits
- [ ] T002 (spec agent) After T001: set the status line of issue #27 to what exists (the approved spec, the amendment to 2.0.0 applied, the plan, the task list) and what does not (tests, code, the calibration set, the judging, the threshold); update the description of pull request #28 to the same, ending with `Spec: specs/009-judge-and-calibration`, `Closes #27` and `Run: none`
- [x] T002a (spec agent) Added on 2026-11-30 after the testing agent's report on the committed tests: put amendments A (the gold answer in a request of *grounded*: FR-007, User Story 1 scenario 2, AC-005) and B (the paths under `data/` that a check starts without) of `specs/009-judge-and-calibration/spec.md` before the owner, with the reason, a summary in plain words and a full translation kept outside the repository (plan.md, "Points the spec leaves open", 16 and 17). After the owner's explicit approval: write the approved words into `spec.md` and record the day of the approval in its status line; the orchestrator commits it. Until then `spec.md` is not changed, and the plan's reading of points 16 and 17 stands for the tests and the code
- [ ] T003 (orchestrator) Find whether pull request #25 (spec 008) is merged. If it is, rebase this branch onto `main` before T004 and report the new base; if it is not, go on from `4103189` and rebase at T060

### CI/CD (DevOps agent)

- [ ] T004 [P] (DevOps agent) Add the marker `judging: needs the recorded calibration set calibration-001, the judging of the baseline run, or the owner's calibration threshold` to `pyproject.toml`; add `and not judging` to the selection of tests in `.github/workflows/checks.yml` and in the scopes `example` and `full` of `.github/workflows/acceptance.yml` (contracts/workflow.md, "The marker `judging`"); nothing else changes; report the lines changed
- [ ] T005 (DevOps agent) Push; when the head on GitHub equals the local head, confirm that `checks` is green on it; report its identifier

**Checkpoint**: The documents are on the branch; `checks` is green and leaves out `judging`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The example data of every check of User Stories 1 to 3, and a test that it agrees with data-model.md

### Tests for the foundation (testing agent) ⚠️

- [ ] T006 [P] (testing agent) Create, as data-model.md, "Example data for the checks", gives them (UTF-8, LF, canonical form where a JSON document): `tests/data/calibration-sets/harness-s7.json` (296 lines, SHA-256 `0ceb0c845551a059b54065e3558787fc5898fcbcd267c5245a9cdfa6dc670687` under `known-labels-v1`; replaced under `known-labels-v2` in T076), `tests/data/calibration-sets-invalid/example.json`, `tests/data/judges/harness.json`, `tests/data/judges/harness-same-model.json`, `tests/data/stand-in/judge.json` (24 prescriptions, the replies' `reason` texts written by hand), `tests/data/calibration/threshold-050.json`, `tests/data/calibration/threshold-080.json`. Add `stand-in/judge.json` to the inventory of `tests/unit/test_skeleton_example_data.py` (a tuple `STAND_IN_FILES_OF_SPEC_9` with its comment; the count of files plus 1)
- [ ] T007 [P] (testing agent) Create `tests/data/judgings-invalid/20261101T100000Z-example-a/`: the three files of `tests/data/runs/20261101T100000Z-example-a/` byte for byte, and the four judgings of data-model.md, "`tests/data/judgings-invalid/`", each the complete example judging in the form of contracts/records.md with exactly one defect, and its `judging.json` and `summary.json` as J14 and J15 give them for its own entries
- [ ] T008 [P] (testing agent) Unit tests in `tests/unit/test_judge_example_data.py`, which use no code of the package: `harness-s7.json` has the top-level values and the 16 items of the table of data-model.md and its SHA-256; recomputing by `hashlib` the hashes of the texts that data-model.md names (the gold answers, the contexts of the run entries, the two `statement_added` answers and the item contexts made with the layout `passages-question-v1` written out in the test) gives the recorded values; the invalid copy differs from it in exactly the two fields; the stand-in has 24 prescriptions with distinct keys, the verdicts of the spec's table and of its two exceptions, and the token counts of data-model.md; the two judge configs differ in `name`, `model` and `prices[0].model` only; the four judgings of `judgings-invalid` each differ from the sound judging in the one place of the table
- [ ] T009 (testing agent) Run the workspace tier and confirm that T008 and the inventory test pass and that no other test changed its outcome; report the counts

**Checkpoint**: The example data exists and agrees with data-model.md

---

## Phase 3: User Story 2 - The calibration set is built from the golden set by a fixed rule (Priority: P2), built first

**Goal**: `calibration build` and `calibration check` on the example: the record of `harness-s7.json`, twice the same; the check passes on it and names the two defects of the invalid copy; held-out sets and existing names refused

**Independent Test**: AC-001 to AC-003 with no key

### Tests for User Story 2 (testing agent) ⚠️

- [ ] T010 [P] [US2] (testing agent) Acceptance test for check AC-001 in `tests/acceptance/test_s9_ac_001_calibration_build_twice.py`: the command as written; every line of the spec, and the record byte for byte equal to `tests/data/calibration-sets/harness-s7.json`
- [ ] T011 [P] [US2] (testing agent) Acceptance test for check AC-002 in `tests/acceptance/test_s9_ac_002_calibration_check.py`
- [ ] T012 [P] [US2] (testing agent) Acceptance test for check AC-003 in `tests/acceptance/test_s9_ac_003_calibration_build_refused.py`: both refusals, the reason naming the held-out set and the existing set, and nothing written (the files under `data/calibration/` before and after)
- [ ] T013 [P] [US2] (testing agent) Unit tests in `tests/unit/test_calibration_rules.py` for the names of contracts/records.md, "Python names", on texts written in the test: `choice_key` against `sha256sum` of the text of data-model.md; step lines, extents, lists, optional steps, removal of a middle, a last and a first step with renumbering of the same list only, with blank lines between steps and with continuation lines; numbers, and that step markers, Markdown links and web addresses are excluded; the doubling (12, 0, 2.5, 1,024, 007); sentences and list markers; words in lower case; places within a line and at line ends; which kinds apply; the drawing with skips and their reasons, and a part with too few questions; the even counts on hand-made cases where a greedy choice would be less even, and Hall's condition on all seven sets of kinds; the turns of the two kinds of *grounded*, also when one does not apply; the contexts in the layout of spec 3
- [ ] T014 [P] [US2] (testing agent) Unit tests in `tests/unit/test_calibration_record.py`: the canonical form and key order of contracts/records.md; the counts; a set whose rule does not draw from two parts, an odd or too small Q, a name of the wrong form, each refused with nothing written; the check names each changed top-level field and each changed item field with both values, one line per item; a record, a question set or a dataset copy that cannot be read ends as `not carried out`; `calibration.py` imports neither `store` nor `providers`
- [ ] T015 [US2] (testing agent) Run the tests of T010 to T014 and confirm that each fails because the code is missing, in the workspace and in `checks`; report the line on which each acceptance test fails and the identifier of the `checks` run

**Checkpoint (red)**: Every test of User Story 2 exists and fails

### Implementation for User Story 2

- [x] T016 [US2] (coding agent) In `src/wixqa_rag/settings.py`, the places of research.md, section 10 (`CALIBRATION_DIR`, `JUDGES_DIR`, `THRESHOLD_FILE`, `REJECTED_JUDGINGS_DIR`, `STAND_IN_REQUESTS_DIR`); in `src/wixqa_rag/cli.py`, the group `calibration` with `build` and `check`, their options and verdict lines (contracts/cli.md)
- [x] T017 [US2] (coding agent) In `src/wixqa_rag/calibration.py`, the rule `known-labels-v1` (data-model.md, "The rule `known-labels-v1`"; research.md, section 9): `choice_key`, `steps`, `numbers`, `sentences`, `places`, `applicable_kinds`, `correct_kinds`, `grounded_kinds`, `make_items`, the contexts through `pipeline.compose_context` (depends on T016). The rule became `known-labels-v2` on 2026-12-01: T083
- [x] T018 [US2] (coding agent) In `src/wixqa_rag/calibration.py`, `build`, `read` and `check`: the refusals, the drawing and skips, the record in the canonical form written once, the result lines including `gold articles:` and `item texts:`, the check by making every item again (data-model.md, "The calibration set record") (depends on T017)
- [ ] T019 [US2] (coding agent) Run the tests of T010 to T014 and every test of the workspace tier, and confirm that each passes with no acceptance test changed; confirm the same in `checks` and report its identifier (SC-003)

**Checkpoint (green)**: User Story 2 is done: the example calibration set is built, checked and refused as the spec says

---

## Phase 4: User Story 1 - The judge gives its verdicts on every answer of a run and on every calibration item (Priority: P1) 🎯 MVP

**Goal**: `judge make` and `judge check` with the stand-in judge on the example run: 16 items and 4 answered questions judged, nothing changed in the run or the calibration set, the requests blind to items, the budget kept, every refusal of AC-009

**Independent Test**: AC-004 to AC-009 with no key

### Tests for User Story 1 (testing agent) ⚠️

- [ ] T020 [P] [US1] (testing agent) Acceptance test for check AC-004 in `tests/acceptance/test_s9_ac_004_judge_make_example.py`: the command as written; the lines; `sha256sum -c`; one judging in `judgings/`; the verdicts of the table in the question entries, none for the other four
- [ ] T021 [P] [US1] (testing agent) Acceptance test for check AC-005 in `tests/acceptance/test_s9_ac_005_judge_requests_blind.py`: reads `data/stand-in-requests/<judging id>.jsonl`; each *correct* request holds its gold answer and no context, each *grounded* request its context and no gold answer as a reference (no `Reference answer:` part; the gold answer at most once, as the answer to check: plan.md, "Points the spec leaves open", 17); no request holds an item identifier, a kind name, `known-good`, `known-bad`, `known label` or `calibration` (any case)
- [ ] T022 [P] [US1] (testing agent) Acceptance test for check AC-006 in `tests/acceptance/test_s9_ac_006_judge_check_and_run_check.py`: the output of `run report` compared line by line with its output before the judging
- [ ] T023 [P] [US1] (testing agent) Acceptance test for check AC-007 in `tests/acceptance/test_s9_ac_007_judge_check_defects.py`: exit code 1, `judge check: failed`, exactly four `difference:` lines, each naming its judging and `hxa-002`, `hxb-003`, `hxa-001` and `hxa-003/correct/known-bad`
- [ ] T024 [P] [US1] (testing agent) Acceptance test for check AC-008 in `tests/acceptance/test_s9_ac_008_judge_make_budget.py`, with B = 0.015 (data-model.md, "The budget B of AC-008"): exit code 3, the lines of the spec, `spent_usd: 0.00896000`; then `judge report` of that judging withholds both figures with `the judging is incomplete` and prints no rate (no line that starts with `correct, ` or `grounded, `)
- [ ] T025 [P] [US1] (testing agent) Acceptance test for check AC-009 in `tests/acceptance/test_s9_ac_009_judge_make_refused.py`: the six commands, each with exit code 2, `judge make: refused` and the reason of contracts/cli.md; the calibration set of the fifth case built from `harness-one-more` into `data/calibration-other/`; nothing written under any runs directory, `data/stand-in-requests/` or `data/rejected-judgings/`
- [ ] T026 [P] [US1] (testing agent) Unit tests in `tests/unit/test_judgeconfig.py`: `read` accepts `tests/data/judges/harness.json` and `evals/judges/judge-001.json` and refuses each broken rule of data-model.md, "Judge config", naming the field; `judge-001.json` has the values of contracts/records.md, and neither rubric text holds `calibration`, `gold` or `known` in any case; `message` gives the layout `judge-v1` for both criteria; `SCHEMA_TEXT` is the 175 bytes of research.md, section 4; `input_limit` and `request_bound` give the bounds of data-model.md, "What the example judging gives", for the 16 items and 8 requests of the example; an input limit above 272,000 is reported; `read_reply` accepts exactly the replies of research.md, section 4, and refuses a missing or extra key, an empty reason, another verdict, a text that is not JSON
- [ ] T027 [P] [US1] (testing agent) Unit tests in `tests/unit/test_providers_judge.py` for `providers.OpenAIJudge` with a client written in the test (no network): exactly the arguments of contracts/records.md, "The request to the provider"; a completed reply gives `JudgeReply` with its text, tokens, model, tier and usage; a reply cut off at the output limit, one stopped by the content filter, one without text, each a failure for good; the classes of `providers.classify` for the provider's errors; the key read at the first call only
- [ ] T028 [P] [US1] (testing agent) Unit tests in `tests/unit/test_standin_judge.py`: the stand-in finds its reply by criterion and the two hashes; a request without a prescription fails for good; `fails` for good and temporarily; each request received is written to `data/stand-in-requests/<judging id>.jsonl` with its instructions and message; the stand-in never reads `OPENAI_API_KEY`. Added on 2026-11-30 (contracts/records.md, "The stand-in judge"): a reply reports the model of `judge.json`, the tier `default` and 0 cached, cache-write and reasoning tokens unless its entry holds `usage`; an entry with `usage` reports those values; `fails: "for the whole judging"` is read, and any other value of `fails` makes the stand-in directory unreadable, as for spec 3's stand-ins
- [ ] T029 [P] [US1] (testing agent) Unit tests in `tests/unit/test_judging_make.py`, on registries and calibration sets made in a temporary directory: the order of the 13 steps of data-model.md, each refusal before any call and with nothing written; the order of judging (items, then questions in the set's order); the statuses of FR-015 and data-model.md for failures for good, unreadable replies, temporary failures with retries up to `max_calls`, the time of a request, a question whose first request fails (the second not sent); the budget before each item and answered question, `not_judged` after the stop and `not_answered` kept; spent with calls counted at their bound; calls above their bound and replies off price counted; the record written next to its place, checked, moved, or kept in `data/rejected-judgings/` when its check fails; a failure about the whole judging writes no record; with `OPENAI_API_KEY` set to a known text, no line of the output and no file written holds it (SC-007). Added on 2026-11-30 (research.md, section 13, "What the example data cannot reach"): replies off price through stand-in entries with `usage` (the tier `flex`, `cached_tokens` above 0, `cache_write_tokens` above 0 each count 1; `reasoning_tokens` above 0 counts 0) in the line `replies off price:` and in `replies_off_price`; a failure about the whole judging through `fails: "for the whole judging"` (exit code 2, the last three lines of contracts/cli.md, no judging, no `judgings.writing`); the progress lines `<n> of <N>`, with *N* the items plus the questions of the set, after a stop at the budget too (contracts/cli.md). The record kept in `data/rejected-judgings/` stays without a test: no input brings it about (review)
- [ ] T030 [P] [US1] (testing agent) Unit tests in `tests/unit/test_judging_check.py`: one record for each difference J1 to J15 of data-model.md, each reported with the judging and the item or question; a sound judging passes; `run check` of spec 2 passes for a run directory with judgings
- [ ] T031 [US1] (testing agent) Run the tests of T020 to T030 and confirm that each fails because the code is missing, in the workspace and in `checks`; report the line on which each acceptance test fails and the identifier of the `checks` run

**Checkpoint (red)**: Every test of User Story 1 exists and fails

### Implementation for User Story 1

- [x] T032 [US1] (coding agent) `src/wixqa_rag/judgeconfig.py`: `read`, `message`, `SCHEMA_TEXT`, `input_limit`, `request_bound`, `read_reply` (data-model.md, "Judge config" and "The layout `judge-v1`"; research.md, sections 4 to 6), exact with fractions as `bounds.py`
- [x] T033 [US1] (coding agent) In `src/wixqa_rag/providers.py`, `Judge`, `JudgeReply` and `OpenAIJudge` (contracts/records.md, "The request to the provider"; research.md, sections 1 to 4 and 8); in `src/wixqa_rag/standin.py`, the stand-in judge of `judge.json`, what its replies report, the prescriptions `usage` and `fails: "for the whole judging"`, and its log of requests (research.md, section 11; contracts/records.md, "The stand-in judge") (depends on T032)
- [x] T034 [US1] (coding agent) `src/wixqa_rag/judging.py`, `make`: the 13 steps, the bounds printed, the loop with the budget, retries and the time of a request, the statuses, the record of contracts/records.md written next to its place, checked and moved; the result lines of contracts/cli.md (depends on T032, T033, T035 for the check of its own record)
- [x] T035 [US1] (coding agent) `src/wixqa_rag/judging.py`, `read` and `check`: J1 to J15 (depends on T032)
- [x] T036 [US1] (coding agent) In `src/wixqa_rag/cli.py`, the group `judge` with `make` and `check` (contracts/cli.md); create `evals/judges/judge-001.json` with the values and texts of contracts/records.md, byte for byte as the canonical form gives them (depends on T034, T035)
- [ ] T037 [US1] (coding agent) Run the tests of T020 to T030 and every test of the workspace tier, and confirm that each passes with no acceptance test changed; confirm the same in `checks` and report its identifier (SC-001, SC-005, SC-006, SC-007)

**Checkpoint (green)**: User Stories 2 and 1 are done: the MVP, a judging of the example run recorded, checked and refused as the spec says

---

## Phase 5: User Story 3 - TPR and TNR on every judging, and the judge's figures only after calibration passes (Priority: P3)

**Goal**: `judge report` gives the rates in the three breakdowns and per kind, the note, the threshold, each figure or its withholding line, and the items on which the judge erred

**Independent Test**: AC-010 to AC-013 on the judging of AC-004

### Tests for User Story 3 (testing agent) ⚠️

- [ ] T038 [P] [US3] (testing agent) Acceptance test for check AC-010 in `tests/acceptance/test_s9_ac_010_judge_report_no_threshold.py`: every line of the spec, and the lines of the breakdowns and kinds with the values of data-model.md, "The report of the complete judging"
- [ ] T039 [P] [US3] (testing agent) Acceptance test for check AC-011 in `tests/acceptance/test_s9_ac_011_judge_report_threshold_050.py`, with the three breakdowns of each figure of data-model.md
- [ ] T040 [P] [US3] (testing agent) Acceptance test for check AC-012 in `tests/acceptance/test_s9_ac_012_judge_report_threshold_080.py`
- [ ] T041 [P] [US3] (testing agent) Acceptance test for check AC-013 in `tests/acceptance/test_s9_ac_013_judge_report_per_item.py`: exactly the two items, each with its kind, question, known label, verdict and the reason written in `tests/data/stand-in/judge.json`
- [ ] T042 [P] [US3] (testing agent) Unit tests in `tests/unit/test_judge_report.py` for `judgereport`: rates as exact fractions, four places rounded half to even, `undefined (0 of 0)`; the breakdowns and kinds; the figures with *N* the questions of the set for `correct` and the answered questions for `grounded`; the order of the withholding conditions and their words (incomplete, no threshold, an undefined rate, TPR below, TNR below), per criterion; a rate exactly at the threshold reaches it; `threshold.json` read by default and refused when it breaks its form; `--threshold none`; a judging that fails its check refused; the note on every report, an incomplete judging's included; `run report` unchanged. Added on 2026-11-30, for what the example data cannot reach (research.md, section 13), with the signatures of contracts/records.md, "Signatures fixed by the tests": `judgereport.ratio` (`0.7500` for 3 of 4, `0.0312` for 1 of 32, `0.1562` for 5 of 32, `1.0000`, `0.0000`, `undefined` for 0 of 0); `judgereport.withheld` for each condition of data-model.md, "Withholding", in its order, with an undefined TPR and an undefined TNR, a rate exactly at the threshold, and `None` when both rates reach it
- [ ] T043 [US3] (testing agent) Run the tests of T038 to T042 and confirm that each fails because the code is missing; report the line on which each acceptance test fails and the identifier of the `checks` run

**Checkpoint (red)**: Every test of User Story 3 exists and fails

### Implementation for User Story 3

- [x] T044 [US3] (coding agent) `src/wixqa_rag/judgereport.py`: `rates`, `figures`, `ratio`, `withheld`, `report`, `NOTE` (data-model.md, "Calibration and the report"; contracts/cli.md, "`judge report`"; the signatures of `ratio` and `withheld` in contracts/records.md, "Signatures fixed by the tests"); every rate, figure, threshold and withholding line of the report is printed through `ratio` and `withheld`
- [x] T045 [US3] (coding agent) In `src/wixqa_rag/cli.py`, `judge report` with `--threshold` and `--per-item` (depends on T044)
- [ ] T046 [US3] (coding agent) Run the tests of T038 to T042 and every test of the workspace tier, and confirm that each passes with no acceptance test changed; confirm the same in `checks` and report its identifier (SC-002, SC-004)

**Checkpoint (green)**: User Stories 1 to 3 are done on the example data

---

## Phase 6: User Story 4 - The first calibration: the baseline run is judged with `calibration-001`, and the owner sets the threshold (Priority: P4)

**Goal**: The tests that read the free build, the judging and the threshold exist; the workflow can start the build and the judging from `runs.json`

**Independent Test**: The tests of AC-014 and AC-017, AC-018 and of the records of AC-015 and AC-016 exist and fail; `read-run-request.sh` reads both entries of `runs.json`

### Tests for User Story 4 (testing agent) ⚠️

- [ ] T047 [P] [US4] (testing agent) Acceptance test for check AC-014 in `tests/acceptance/test_s9_ac_014_judge_make_real_provider.py` (marker `paid`): the command as written, with the provider; the lines of the spec and `replies off price: 0`; what it left stays under `data/`
- [ ] T048 [P] [US4] (testing agent) Test of the record of AC-015 in `tests/acceptance/test_s9_ac_015_calibration_001_record.py` (markers `real_data` and `judging`): `evals/calibration/calibration-001.json` exists with 400 items, 100 known-good and 100 known-bad for each criterion, 50 questions of each part, the seed 20261130; `python -m wixqa_rag calibration check --name calibration-001` passes; `PROJECT.md` names it in exactly one line `- Calibration set:`
- [ ] T049 [P] [US4] (testing agent) Test of the record of AC-016 in `tests/acceptance/test_s9_ac_016_baseline_judging_record.py` (markers `real_data` and `judging`): the run that `PROJECT.md` names has exactly one judging; `python -m wixqa_rag judge check --run "$r"` passes; the judging is complete, names `calibration-001` and `judge-001`, has 400 items judged, and `spent_usd` is at most 2.00 and at most its `budget_usd`
- [ ] T050 [P] [US4] (testing agent) Acceptance test for check AC-017 in `tests/acceptance/test_s9_ac_017_baseline_judging_report.py` (markers `real_data` and `judging`): the command as written
- [ ] T051 [P] [US4] (testing agent) Acceptance test for check AC-018 in `tests/acceptance/test_s9_ac_018_threshold_recorded.py` (markers `real_data` and `judging`): the command as written; `calibration threshold:` with the two values of `evals/calibration/threshold.json`; for each criterion either its three figure lines or one withholding line that names a rate below the threshold; the note
- [ ] T052 [P] [US4] (testing agent) Unit tests in `tests/unit/test_read_run_request_kinds.py` for `.github/scripts/read-run-request.sh`, in the manner of `tests/unit/test_read_run_request.py`: the entries of kind `calibration` and `judging` give the outputs of contracts/workflow.md; each missing or extra field, a value of the wrong form, a judge config that does not exist, and a `PROJECT.md` without exactly one line `- Calibration set:` for a judging fail with an error naming the label; the kinds `run` and `depth` and `run:baseline` give what they gave
- [ ] T053 [US4] (testing agent) Run the tests of T047 to T052 and confirm that each fails: T047 with `OPENAI_API_KEY` unset, at the reason that names the key; T048 to T051 because the records do not exist; T052 because the script does not know the kinds; report the lines

**Checkpoint (red)**: Every test of User Story 4 exists and fails

### CI/CD (DevOps agent)

- [x] T054 [US4] (DevOps agent) In `.github/scripts/read-run-request.sh`, the kinds `calibration` and `judging` of contracts/workflow.md, "The request file and `read-run-request.sh`", and the comment at its head
- [x] T055 [US4] (DevOps agent) In `.github/workflows/acceptance.yml`: in the job "make a run", the steps of the kinds `calibration` and `judging` (contracts/workflow.md, "The jobs"), the key only in the step of `judge make`, the search for the key before anything is saved; the jobs "record the calibration set" and "record the judging"; the comment at the head of the file for the two labels and for `acceptance:paid` (two paid tests); every other label byte for byte as before
- [x] T056 [US4] (DevOps agent) Run T052 and confirm that it passes, with `tests/unit/test_read_run_request.py` unchanged and passing; confirm that `LABEL=run:calibration-001 BRANCH=009-judge-and-calibration bash .github/scripts/read-run-request.sh` and `LABEL=run:judge-001 …` print the outputs of contracts/workflow.md (the second fails until T065 adds the line `- Calibration set:` to `PROJECT.md`, naming that line); push and confirm that `checks` is green; report the identifiers

**Checkpoint**: The workflow can start the free build; the paid judging waits for the review, the build and the owner

---

## Phase 6b: The fixes of the code review of `d3c8c21` (added on 2026-12-01)

**Purpose**: The code review of commit `d3c8c21` found gaps G1 to G4 and S1 to S3. On 2026-12-01 the owner decided to fix the calibration rule before the set is built. The plan documents settle each (plan.md, "Points the spec leaves open", 19 to 23): the rule `known-labels-v2` (G1, G2; data-model.md, "The rule `known-labels-v2`"), steps 14 and 15 of `judge make` (G3, G4), the revision of the dataset copy (S1), what the workflow reads after `judge make` (S2) and the free build without the key (S3) (contracts/workflow.md). Tests first, red; then the code; then the workflow. The open tests of Phase 6 (T047, T049, T050, T051) and the texts (T057, T058) are done in this phase too, before the review: no paid step starts before them.

**Independent Test**: the tests of T076 to T081 exist and fail on `d3c8c21`'s code, then pass; T047 and T049 to T051 exist and fail for the reasons of T053

### Spec agent

- [x] T075 (spec agent) Put amendments C (FR-010) and D (FR-011) of `specs/009-judge-and-calibration/spec.md` before the owner, with the reason, a summary in plain words and a full translation kept outside the repository (plan.md, "Points the spec leaves open", 19). After the owner's explicit approval: write the approved words into `spec.md` (FR-010, FR-011, "Clarifications", the status line with the day, and the row of FR-010, FR-011 in "Evidence"); the orchestrator commits it. Until then `spec.md` is not changed; the tests and the code follow the plan's reading (data-model.md), as for amendments A and B (T002a); T064, the build of `calibration-001`, waits for the approval

### Tests (testing agent) ⚠️

- [x] T076 [P] (testing agent) The example data under `known-labels-v2` (data-model.md, "The example calibration set `example`" and "Example data for the checks"): replace `tests/data/calibration-sets/harness-s7.json` (297 lines, SHA-256 `360fca3b9092276f9d695a6a062dd8e16d58f032334cc3905e27c81be9e81c2d`, `rule` `known-labels-v2`, the five items marked "(v2)"); make `tests/data/calibration-sets-invalid/example.json` again from it with the same two defects; in `tests/data/stand-in/judge.json`, give the prescriptions of the five changed items their new hashes and reasons that fit them, keeping every verdict and token count; in the four judgings of `tests/data/judgings-invalid/`, the calibration set's fingerprint, the item hashes and `bound_of_the_judging_usd` 0.080754, each judging still with its one defect and its J14 and J15 values. Update `tests/unit/test_judge_example_data.py` (T008) to the new table, the new file hash, the five new stand-in keys (the 24 keys still all different) and the new item bounds of data-model.md, "What the example judging gives". Update the helpers and tests that hold values of v1 to the values of data-model.md, and nothing else: `tests/unit/_judge_helpers.py` (the item table and `CALIBRATION_SET_SHA256`), `tests/unit/test_calibration_record.py` (the context hash of `hxa-003/grounded/known-bad`), `tests/acceptance/test_s9_ac_001_calibration_build_twice.py` (`item texts: answers 3584 bytes, contexts 3913 bytes, longest context 762 bytes`), `tests/acceptance/test_s9_ac_004_judge_make_example.py` (`bound of the judging: 0.08075400`) and `tests/acceptance/test_s9_ac_015_calibration_001_record.py` (`rule` `known-labels-v2`); `tests/unit/_calibration_world.py` (the key text) belongs to T077. Before the change, list with `grep` every file under `tests/` that holds a v1 value (the old file hash `0ceb0c84…`, the three hashes that no item of v2 has, `1e2b29c4…`, `bf6514c1…` and `8025c718…`, `known-labels-v1`, `0.07962800`, `3446 bytes`; the old hashes of `hxb-001/correct/known-bad` and `hxb-001/grounded/known-bad` stay in use for other texts, the gold answer of `hxb-003` and the context of `hx-006`) and report that none is left; report every line changed
- [x] T077 [P] (testing agent) G1 and G2: in `tests/unit/test_calibration_rules.py`, through `calibration build` on hand-made worlds as today (`tests/unit/_calibration_world.py`): the rule is named `known-labels-v2` and the choice keys are those of data-model.md's key table (the test of the v1 name and v1 keys is replaced). *Steps*: a list written `1.`, `1.`, `1.` loses a step and keeps every other number (no `0.`); a list `1.`, `2.`, `3.` loses its first, middle and last step and is numbered 1, 2 after; an answer with a list numbered `3.`, `4.` after `1.`, `2.`, one with `1.`, `2.`, `4.`, one with `01.`, `02.`, and one whose lists are each of one step have no removable step, so `step_removed` does not apply; two lists each numbered from 1 both give removable steps; an optional step is never removed. *Web addresses*: no number of `www.wix.com/upgrade/42`, `support.wix.com/en/article/123`, `wix.com/42?x=7`, `https://x.com/9` or a Markdown link is chosen by `fact_changed`; `2.5` and `12` in `version 2.5` and `e.g. 12` are. *Eligible sentences*, each against a context written in the test: not eligible: `Let me know if you need help with step 2.` (a number that the context lacks, but a courtesy sentence), `Hi Anna, thanks for reaching out.`, `Feel free to contact Wix Customer Care.`, `Is it in **Billing**?`, `Enter the domain name and copy the two name servers.` (missing words, no number, no name), a sentence whose number or name the context holds, `Billing is in the menu.` (a capital only on its first word); eligible: `It can take up to 72 hours.`, `Open **Billing** to see it.`, `Then go to Billing and Payments.`; and `statement_added` does not apply to a question whose unrelated questions have only sentences that are not eligible, so the turns rule gives `other_context`
- [x] T078 [P] (testing agent) S1: in `tests/unit/test_calibration_record.py`: a copy of `tests/data/harness` whose manifest names another revision than the record's `dataset.revision` ends `calibration check` as `not carried out`, exit code 2, with the reason of contracts/cli.md and no `difference:` line; `calibration build` from a question set whose `dataset.revision` is not the copy's ends as `not carried out` with its reason, and nothing is written
- [x] T079 [P] (testing agent) G3 and G4: in `tests/unit/test_judging_make.py`, steps 14 and 15 of data-model.md, each before any call (no line in `data/stand-in-requests/`), with nothing written under the runs directory and no `judgings.writing`: with `GIT_DIR` set for the command to a folder that is no repository, `not carried out` and `the commit of the code cannot be read`, for a runs directory that is not the registry too; in the registry of a temporary repository root (as `registry_world`), with `GIT_DIR` and `GIT_WORK_TREE` naming a temporary checkout whose working tree differs from its commit, `refused` and `the code differs from its commit <hash>` with that checkout's commit, and with a clean one the command goes on to step 15 or further; with directories made for every judging identifier the command can get in the next seconds (as `occupy` of `tests/unit/test_making_steps.py`), in `judgings/`, in `judgings.writing/` and in `data/rejected-judgings/<run id>/`, each case `refused` with `the judging <id> exists in <directory>`; step 13 comes before step 14 and step 14 before step 15; a judging made with the stand-in records the commit that `git rev-parse HEAD` gives in the folder of the package
- [x] T080 [P] (testing agent) S2: a unit test of `.github/workflows/acceptance.yml` in `tests/unit/test_acceptance_judging_complete.py`, read as text in the manner of `tests/unit/test_acceptance_real_data_after_failed_tests.py` (no YAML library): the job `make a run` has the output `judging_complete`; the step "Hand the judging over to be recorded", typed with bash on a record written in the test, hands over `complete` `true` or `false` from `summary.json`, and stops with nothing handed over when the output's line `judging complete:` disagrees with it; the condition of "An incomplete judging fails the workflow" holds for (code `3`, `false`) and (code `0`, `false`) and not for (code `0`, `true`); its message names the counts of `error`, `timeout` and `call_limit` in the second case (contracts/workflow.md, "What the workflow reads")
- [x] T081 [P] (testing agent) S3: a unit test of `.github/workflows/acceptance.yml` in `tests/unit/test_acceptance_free_build_without_key.py`, in the same manner: "Read the label" neither reads whether the key is set nor names the secret; a step "Confirm that the provider key is set" stands right after "Read the request", its condition false for the kind `calibration` and true for the kind of a `run` entry (an empty output `kind`), for `depth` and for `judging`, and its script, typed with `PROVIDER_KEY_IS_SET=false`, fails with the title of contracts/workflow.md; no step whose condition holds for the kind `calibration` prints an annotation titled `paid run`. In `tests/unit/test_read_run_request_kinds.py` (T052): the notice of the kind `calibration` is titled `calibration set`, of the kind `judging` `judging`, and a refusal `run label: not made`
- [x] T082 (testing agent) The red run: run the tests of T076 to T081 and of T047, T049, T050 and T051 (written as Phase 6 gives them, if they are not on the branch yet) and confirm that each fails for its reason: T076's acceptance tests and data tests and T077 because the code still has `known-labels-v1`; T078 and T079 because the steps do not exist; T080 and T081 because the workflow is unchanged; T047 with `OPENAI_API_KEY` unset; T049 to T051 because the records do not exist. Confirm that every other test keeps its outcome. Report the line on which each fails, in the workspace and in `checks`, and the identifier of the `checks` run

**Checkpoint (red)**: every test of the fixes exists and fails for its reason

### Implementation (coding agent)

- [x] T083 (coding agent) In `src/wixqa_rag/calibration.py`: the rule `known-labels-v2` of data-model.md (`RULE`, the web address, the numbering of a list and the removable steps, the renumbering, the courtesy sentence, the names and the eligible sentence, the kinds that apply) and its module docstring; the revision of the dataset copy in `build` and in `check`/`examine`, before anything is made (data-model.md, "The check of a calibration set" and "The revision at the build") (depends on T082)
- [x] T084 (coding agent) In `src/wixqa_rag/judging.py`, `make`: steps 14 and 15 of data-model.md, after step 13 and before the bounds are printed; the commit read as data-model.md, "Step 14: how the commit is read" (depends on T082)
- [x] T085 (coding agent) Run the tests of T076 to T079 and every test of the workspace tier, and confirm that each passes with no acceptance test changed by the coding agent; type AC-001 to AC-013 as written and report each; confirm the same in `checks` and report its identifier. Done: `checks` run 46620443122, green on `48f17ee`

### CI/CD (DevOps agent)

- [x] T086 (DevOps agent) In `.github/workflows/acceptance.yml` and `.github/scripts/read-run-request.sh`: S2, the output `complete` of the hand-over step and `judging_complete` of the job, the agreement with the line `judging complete:`, the condition and the two messages of "An incomplete judging fails the workflow", and the comment at the head of the file ("Exit code 0, a complete judging" becomes what contracts/workflow.md, "What the workflow reads", says); S3, "Read the label" without the key, the new step "Confirm that the provider key is set", and the titles of contracts/workflow.md, "The free build needs no key". Every other label does byte for byte what it did (depends on T082)
- [x] T087 (DevOps agent) Run T080, T081, T052 and `tests/unit/test_read_run_request.py` and confirm that they pass; push; when the head on GitHub equals the local head, confirm that `checks` is green on it; report the identifiers. Done: `checks` run 46620443122, green on `48f17ee`

### Texts (coding agent)

T057 and T058 of Phase 7 are done here, after T085: `README.md`, and `evals/README.md` with the folder `evals/labels/` and its `.gitkeep` removed (research.md, section 10).

**Checkpoint (green)**: the fixes are in; `checks` is green; T047 and T049 to T051 exist and are red for the reasons of T053; then the review checkpoint of Phase 7 checks the fixes with the rest

---

## Phase 6c: The findings of the second code review, of `48f17ee` (added on 2026-12-01)

**Purpose**: The second code review closed every earlier finding and left five points, settled before `calibration-001` is built, because a calibration set is written once: the numbers of a sentence (data-model.md, *Numbers of a sentence*); a list marker that begins a sentence inside a line, which is the number of a step for *Number*, and a gold answer that has one has no removable step (data-model.md, *Number* and *Step line*; plan.md, "Points the spec leaves open", 24); the revision at steps 8 to 10 of `judge make` (data-model.md, "Steps 8 to 10: the revision"; contracts/cli.md); and two texts of `README.md`. No words of spec.md change. The example data does not change: `harness-s7.json` was built again with the amended *Number* and is byte for byte the same (data-model.md, "The example calibration set `example`"). Tests first, red; then the code and the texts.

**Independent Test**: the tests of T088 and T089 exist and fail on `48f17ee`'s code where it differs from data-model.md, then pass; AC-001 still gives `harness-s7.json` byte for byte

### Tests (testing agent) ⚠️

- [ ] T088 [P] (testing agent) In `tests/unit/test_calibration_rules.py`, through `calibration build` on hand-made worlds as T077 (`tests/unit/_calibration_world.py`), the marker inside a line of data-model.md, *Number*. *`fact_changed`*: no number is chosen and `fact_changed` does not apply for gold answers whose only digit runs are markers inside a line, such as `Open **Settings**. 2. Click **Save**.`, `Open **Settings**. 2) Click **Save**.` and `Is it on? 3) Restart it.`; in `Open **Settings**. 2. Wait 5 minutes.` the one number is `5` (occurrence 1, replacement `10`); these stay numbers and can be chosen: the `2` of `Version 2. Then open it.`, the `2.5` of `It is 2.5 GB.`, the `1` and `2` of `Steps: 1) Open it 2) Click it`. *`statement_added`*: against a context that holds none of their digits and all of their words, `Open the menu. 2. Click it.` gives no eligible sentence (neither `2.` nor its neighbours has a missing number), and `Open the menu. 2. Wait 72 hours.` gives one, the sentence `Wait 72 hours.`; so `statement_added` does not apply to a question whose unrelated questions have only the first kind of answer, and the turns rule gives `other_context`. *`step_removed`*: a gold answer that has a marker inside a line has no removable step, so `step_removed` does not apply to it: `1. Open the menu. 2. Click it. 3. Save it.` on one line; `1. Open the menu.` LF `2. Click it. 3. Save it.` (a line-start list `1.`, `2.` in order, whose removal of step 1 would leave `1. Click it. 3. Save it.`); `1. Open it. 2) Click it.` LF `2. Save it.` LF `3. Done.`; the same answers without the markers inside a line (`… Click it, then save it.`) do have removable steps, as T077. Each case names in its docstring the line of data-model.md it reads
- [ ] T089 [P] (testing agent) In `tests/unit/test_judging_make.py`, the revision at steps 8 and 9 of data-model.md, "Steps 8 to 10: the revision", and contracts/cli.md, each before any call (no line in `data/stand-in-requests/`) and with nothing written under the runs directory, no `judgings.writing` and nothing in `data/rejected-judgings/`: a copy of `tests/data/harness` whose manifest names another revision than the run ends `judge make` as `not carried out`, exit code 2, with `reason: the dataset copy <DIR> is at the revision <a>, and the run <run id> was made at the revision none`; a calibration set record whose `dataset.revision` is not the copy's (the run's), with every other field as built, ends it as `refused`, exit code 2, with `reason: the dataset copy <DIR> is at the revision none, and the calibration set example was made at the revision <b>`, the reason of step 9 and not one of step 10; `judge check` and `judge report` on a copy at another revision than the run end as `not carried out` with the reason of step 8. The case of step 9 may pass before T092: it checks what `48f17ee` already does, and T090 reports it as such
- [ ] T090 (testing agent) The red run: run the tests of T088 and T089 and confirm that each fails for its reason (T088: in `48f17ee`'s code the markers inside a line are still numbers and an answer that has one can still lose a step; T089: the reason of step 8 has other words), naming any case that passes already and why; confirm that every other test keeps its outcome; report the line on which each fails, in the workspace and in `checks`, and the identifier of the `checks` run

**Checkpoint (red)**: the tests of the second review exist and fail for their reasons

### Implementation and texts (coding agent)

- [x] T091 (coding agent) In `src/wixqa_rag/calibration.py`, `numbers`: the marker inside a line of data-model.md, *Number*, excluded as the line-start marker is; `removable_steps`: none for a gold answer that has a marker inside a line (data-model.md, *Removable step*), which `removable_steps` therefore needs the answer's text or a flag for; `steps` and `_without_step` unchanged; the docstrings of `numbers` and `_analysed` and the module docstring say what data-model.md says (*Number*, *Numbers of a sentence*) (depends on T090)
- [x] T092 (coding agent) In `src/wixqa_rag/judging.py`: the reason of step 8 in `make` and the same reason in `context_of` (for `judge check` and `judge report`) in the words of contracts/cli.md, `the dataset copy <DIR> is at the revision <a>, and the run <run id> was made at the revision <b>`, as `calibration.py` words it (`data.directory.as_posix()`, `none` for `null`); in step 10, remove the comparison of the revision and the words "and revision" of its comment, keeping the comparisons of `version` and `fingerprint` (data-model.md, "Steps 8 to 10: the revision"); J4 of the check is unchanged (depends on T090)
- [x] T093 (coding agent) In `README.md`: the line on the automatic judge (line 15) names both shares that are shown only when the judge's rates reach the owner's threshold, the share of correct answers and the share of grounded answers; the paragraph of the example commands (lines 87 to 95) says that `judge make` needs a Git checkout of the repository, because it records the commit of the code and ends as `not carried out` when it cannot read one (data-model.md, step 14), and that the other two commands do not (depends on T090)
- [ ] T094 (coding agent) Run the tests of T088 and T089 and every test of the workspace tier, and confirm that each passes with no test changed by the coding agent; type AC-001 to AC-013 as written and report each, AC-001 giving `tests/data/calibration-sets/harness-s7.json` byte for byte; confirm the same in `checks` and report its identifier (depends on T091 to T093)

**Checkpoint (green)**: the five points of the second review are closed; `checks` is green; the build of `calibration-001` (T064) may follow once the review agrees

---

## Phase 7: Polish & Cross-Cutting Concerns

### Texts

- [x] T057 [P] (coding agent) Update `README.md`: the judge and the calibration set among what exists, in the words of the constitution 2.0.0 (no hand labels; the line "an automatic judge whose verdicts are checked against human labels" and the row for `evals/` changed); the status line true to that day (the code exists; no calibration set, judging or threshold is recorded); wherever a rate is mentioned, the note of FR-012 in its own words with its two points
- [x] T058 [P] (coding agent) Update `evals/README.md`: rows for `judges/` and `calibration/`; in the row for `runs/`, the folder `judgings/` of a run; remove the row `labels/` and the folder `evals/labels/` with its `.gitkeep` (research.md, section 10); confirm with `grep` that no file names `evals/labels`
- [ ] T059 (coding agent) Type Part A of `specs/009-judge-and-calibration/quickstart.md` step by step in a workspace; correct in quickstart.md what does not match the commands as built, and replace its first sentence with what was typed, on which commit
- [ ] T060 (orchestrator) If #25 was merged after T003: rebase onto `main`, resolve the conflicts (`README.md`, `evals/README.md`, `tests/unit/test_skeleton_example_data.py`, the workflows), run the workspace tier, push, and confirm that `checks` is green; report the new base

**Checkpoint (review)**: The code review agent has checked the whole diff against spec.md, the constitution 2.0.0 and contracts/, in particular that `run make`, `run check`, `run report` and `run compare` do and write what they did; that no request shows an item, a kind or a known label; that the judging never writes under a run's three files; that `judge make` checks its record before the move and keeps a record that fails its check in `data/rejected-judgings/<run id>/<judging id>/` with the lines of contracts/cli.md (no test reaches it; research.md, section 13); that every rate, figure and withholding line of the report goes through `judgereport.ratio` and `judgereport.withheld`; that the key reaches only `judge make`; and that the amendment and `PROJECT.md` are exactly C1 to C11 and P1 to P11 of the spec. Every finding is closed, each fix with its test first; `checks` is green on the head. No paid step starts before this point

### Acceptance and evidence (REQUIRED - last)

- [ ] T061 (free) (coding agent) Confirm that `checks` is green on the head and the head on GitHub equals the local head; add the label `acceptance:example`, then `acceptance:full`, on that head; confirm that each is green and added no commit; report the identifiers
- [ ] T062 (coding agent) Run every check AC-001 to AC-013 of spec.md exactly as written, in a workspace, and report each with its outcome; none is reported as passed that was not run
- [ ] T063 (paid) (coding agent) AC-014: add the label `acceptance:paid` on the reviewed head (at most 0.10 US dollar for AC-014 and 0.01 for spec 3's paid test; go-ahead of the owner for paid runs within budget); report every line of AC-014 from the job log, `spent_usd` of both tests, and the replies' model name and `replies off price`. If the provider refuses a setting, stop and tell the owner through the orchestrator
- [ ] T064 (free) (coding agent) AC-015, after the owner has approved amendments C and D (T075): confirm that nothing is left to push and that the heads agree; add the label `run:calibration-001`; push nothing until the recording job has ended; report every line of AC-015 from the log, among them `gold articles:` and `item texts:`, and the skipped questions; confirm that the recording job added exactly `evals/calibration/calibration-001.json` in one commit; pull
- [ ] T065 (spec agent) Add to "Decided" of `PROJECT.md` the line `` - Calibration set: `calibration-001`, built on <day> from `golden-001`, 100 questions, seed 20261130. `` (spec, P8), the day read from the recording commit; the orchestrator commits it; then T056's second command passes
- [ ] T066 (spec agent) Before the paid judging: from the lines of T064, `evals/judges/judge-001.json` and the baseline run, compute the bound of the judging and the largest bound of one answer and one item, and recompute the estimate of research.md, section 7, with the real gold-article lengths; record both in research.md, section 7, marked as computed on that day; ask a person to read the Standard tab of the pricing page (research.md, "Not checked", 1). Put before the owner, in plain words with a translation kept outside the repository: the bound (above 2.00 by construction), the estimate, what a stop at the budget would mean, and the recommendation. The paid judging waits for the owner's word
- [ ] T067 (paid) (coding agent) AC-016, after T066 and the owner's word: confirm that nothing is left to push, the heads agree, `checks` is green, and T061 ended green; add the label `run:judge-001`; push nothing until the recording job has ended; report the judging identifier, the exit code, every line of AC-016 and of the two reports from the log, and `spent_usd`; confirm that the recording job added exactly the four files of the judging in one commit; pull. If the judging stopped at its budget, failed, or ended with exit code 0 and `judging complete: no` (recorded, and the workflow fails: contracts/workflow.md, "What the workflow reads"): stop, tell the owner through the orchestrator, and make no further attempt without the owner's word; a second judging would stand next to the first, and the owner decides first how AC-016 and AC-017 name the judging they read
- [ ] T068 (coding agent) AC-017: report every line of `judge report --threshold none` and of `--per-item` from the log of T067; if a workspace with the pinned dataset copy is at hand, type AC-017 as written and report its outcome; report nothing as passed that was not run
- [ ] T069 (the owner; prepared by the spec agent) Present to the owner TPR and TNR of each criterion in the three breakdowns and per kind, the note and its two points, every item on which the judge erred with its reason, and the options for the threshold with the one the spec agent recommends, in plain words with a translation kept outside the repository; the owner sets the threshold (FR-024)
- [ ] T070 (spec agent) Record the owner's threshold: `evals/calibration/threshold.json` (contracts/records.md), with the day and the judging; the amendment of the constitution that replaces `TODO(CALIBRATION_THRESHOLD)` by the owner's values or by the place of the file, with its version (PATCH or MINOR as the owner's text requires), the "Last Amended" date and its Sync Impact Report; the line of the threshold in "Decided" of `PROJECT.md`; the owner approves the amendment before it is committed
- [ ] T071 (DevOps agent) Remove `and not judging` from `.github/workflows/checks.yml` and the scopes of `.github/workflows/acceptance.yml` where T004 added it, in a commit of its own, after T064, T065, T067 and T070 are on the branch; add `acceptance:full` on that head and confirm that the tests of T048 to T051 pass there; confirm that `git diff origin/main -- .github/` shows only the changes of T054 and T055; report the identifiers
- [ ] T072 (coding agent) Update the texts to what the repository now holds: the status line of `README.md` and the rows of `evals/README.md`, with `calibration-001`, the judging of the baseline run, its rates and the threshold, and the note of FR-012 next to every rate; the first sentence of `quickstart.md` with what ran, by which workflow runs. Every day is read from the record it cites
- [ ] T073 (spec agent) Set the status line of issue #27 to what exists and what was decided, with the judging identifier and the threshold
- [ ] T074 (coding agent) Write the description of pull request #28 to what was built and found: the amendment to 2.0.0, the calibration set and its rule, the judge and its settings, the judging of the baseline run with its identifier, spend, TPR and TNR with the note and its two points, the owner's threshold and which figures it lets through, and what was not measured (the judge's error on real answers; any comparison of runs on verdicts); it ends with `Spec: specs/009-judge-and-calibration`, `Closes #27` and `Run: none`. Confirm that the head of the pull request on GitHub is the local head and that the description names that head's state; mark the pull request ready; only then tell the owner to merge by squash with the title `feat(judge): the judge and its calibration on known answers` and the description as the commit message

> **NOTE: This feature changes nothing that the pipeline retrieves or answers, so its pull request states `Run: none`. The judging of the baseline run is named in the description.**

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 first; T002, T002a and T003 after T001; T004 after T003; T005 after T004
- **Foundational (Phase 2)**: after Setup; blocks Phases 3 to 5
- **Phase 3 (US2)**: after Phase 2; T015 before T016; T019 after T016 to T018
- **Phase 4 (US1)**: its tests (T020 to T030) can be written with Phase 3; T031 after T019 (the acceptance tests need the build); T032 after T031; T037 after T032 to T036
- **Phase 5 (US3)**: its tests can be written with Phase 4; T043 before T044; T046 after T037, T044, T045
- **Phase 6 (US4)**: its tests can be written with Phase 5; T053 before T054; T056 after T054, T055
- **Phase 6b** (added on 2026-12-01): T075 at once (the owner's approval of amendments C and D blocks T064 only); T076 to T081, with T047 and T049 to T051, before T082; T083 and T084 after T082; T085 after T083 and T084; T086 after T082; T087 after T086; T057 and T058 after T085
- **Phase 6c** (added on 2026-12-01, after the second code review): T088 and T089 before T090; T091, T092 and T093 after T090; T094 after T091 to T093; the whole phase before T061 and T064
- **Phase 7**: texts after T046, T056, Phase 6b and Phase 6c; T060 before the review; then T061 to T074 in this order, T064 waiting for the owner's approval of amendments C and D (T075), T069 and T070 waiting for the owner

### User Story Dependencies

- **US2 (P2)**: the example data of Phase 2
- **US1 (P1)**: US2's build for its acceptance tests; its unit tests need nothing else
- **US3 (P3)**: US1's judging
- **US4 (P4)**: US1 to US3, the workflow, the review, and the owner

### Parallel Opportunities

- T002 with T003; T006 to T008; T010 to T014; T020 to T030; T038 to T042; T047 to T052; T054 with T055 (different files; T056 after both); T057 with T058; T076 to T081; T083 with T084 and T086 (different files); T088 with T089; T091 with T092 and T093 (different files)
- Nothing in "Acceptance and evidence" runs in parallel: each job ends before the next step

---

## Parallel Example: User Story 1

```bash
Task: "Acceptance test for check AC-004 in tests/acceptance/test_s9_ac_004_judge_make_example.py"
Task: "Acceptance test for check AC-005 in tests/acceptance/test_s9_ac_005_judge_requests_blind.py"
Task: "Unit tests in tests/unit/test_judgeconfig.py"
Task: "Unit tests in tests/unit/test_judging_check.py"
```

---

## Implementation Strategy

1. The documents and the amendment on the branch; the deselection of `judging` (T001 to T005).
2. The example data (T006 to T009).
3. User Story 2, red, then green (T010 to T019).
4. User Story 1, red, then green (T020 to T037): the MVP, a judging of the example run.
5. User Story 3, red, then green (T038 to T046).
6. User Story 4's tests and the workflow (T047 to T056).
6b. The fixes of the code review of `d3c8c21`: the owner's word on amendments C and D asked for, tests red, code and workflow green (T075 to T087), with the open tests T047 and T049 to T051 and the texts T057 and T058.
6c. The findings of the second code review, of `48f17ee`: tests red, then the code and the texts (T088 to T094).
7. Texts, rebase if needed, review (T057 to T060, checkpoint).
8. The paid check, the free build, the owner's word on the bound, the paid judging, the threshold, the texts and the description (T061 to T074).

## Task counts by role

| Role | Tasks | Count |
|---|---|---|
| Testing agent | T006 to T015, T020 to T031, T038 to T043, T047 to T053, T076 to T082, T088 to T090 | 45 |
| Coding agent | T016 to T019, T032 to T037, T044 to T046, T057 to T059, T061 to T064, T067, T068, T072, T074, T083 to T085, T091 to T094 | 31 |
| DevOps agent | T004, T005, T054 to T056, T071, T086, T087 | 8 |
| Spec agent | T002, T002a, T065, T066, T070, T073, T075 | 7 |
| Orchestrator | T001, T003, T060 | 3 |
| Owner | T069 (prepared by the spec agent) | 1 |
| **All** | T001 to T094, and T002a | **95** |

Paid: T063 (at most 0.10 + 0.01 US dollar) and T067 (at most 2.00). Free on GitHub Actions: T061, T064. The code review is the checkpoint before T061, not a task.

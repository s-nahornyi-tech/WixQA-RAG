---

description: "Task list of spec 006, experiment 3: hybrid retrieval (hybrid-rrf-v1)"
---

# Tasks: Experiment 3, hybrid retrieval

**Input**: Design documents from `/specs/006-exp-hybrid-search/`

**Prerequisites**: plan.md, spec.md, experiment.md, research.md, data-model.md, contracts/, quickstart.md, runs.json; spec 004 merged into `main`

**Tests**: REQUIRED for every feature of this project (constitution, "Development Workflow"). In every user story the tests come first: the testing agent writes one acceptance test for each check in the "Acceptance Checks" of spec.md, and the tests MUST fail before any implementation task of that story starts. The coding agent MUST NOT change an acceptance test; a test that is wrong goes back to the testing agent.

**Organization**: Tasks are grouped by user story, as in spec 004, with three departures from the order of the stories. The fusion and the keyword side, which User Stories 1 and 2 both need, are the foundation. The tests of User Story 1 that make a hybrid run (AC-001 to AC-003) can pass only once the owner's *N* is in the code, so their green run is T048, after the depth check of User Story 2 and the owner's choice. The tests that read the recorded results (AC-008, AC-009, AC-012) are written in their phases and stay red until the results; the paid steps stand last, in "Acceptance and evidence", after a review. AC-005 and the two paid checks AC-007 and AC-011 have no test of their own (research.md, section 10).

**Roles**: Tasks under a "Tests" heading belong to the testing agent, tasks under a "CI/CD" heading to the DevOps agent, and all other tasks to the coding agent, unless a task names another role or a person. The code review agent checks the diff against spec.md, experiment.md and the constitution 1.4.0 at the two review checkpoints; those checks are not tasks in this list. A finding of a review is closed before the work goes on, and each fix has its test first. The tick boxes of this list are kept by the orchestrator.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1 to US4)
- **(paid)**: The task spends money at a provider
- Exact file paths are in the descriptions

## Path Conventions

Single project: the package in `src/wixqa_rag/`, tests in `tests/`, workflows in `.github/workflows/`, configs in `evals/configs/`, the run registry in `evals/runs/`, the results of depth checks in `evals/diagnostics/`. The acceptance tests of this feature are named `tests/acceptance/test_s6_ac_NNN_<words>.py`. "contracts/" and "data-model.md" without a path mean the documents of this feature.

## How the tests are run

| Tier | What it runs | Where | How it starts |
|---|---|---|---|
| workspace | The tests without a marker; those marked `store` where a PostgreSQL is at hand | The agent's workspace | `uv run pytest -m "not provider and not real_data and not paid and not experiment"` |
| `checks` | Also the tests marked `store`; never `experiment` until T053 | GitHub Actions | By itself, for every push |
| `acceptance`, scopes `example` and `full` | Also `provider`, and `real_data` for `full`; never `paid`, never `experiment` until T053 | GitHub Actions | The labels `acceptance:example` and `acceptance:full` |
| `acceptance`, label `run:depth` | AC-011 | GitHub Actions, with the key, the dataset and the snapshot of `wixqa-001` | By hand; go-ahead of 2026-11-30 |
| `acceptance`, label `run:exp-hybrid` | AC-007 | The same | By hand; go-ahead of 2026-11-30; only after T047 |

Rules learned from specs 3 and 004:

- **Before a label is added**: wait until the head of the pull request on GitHub is the commit that was pushed, compare the two hashes, and only then add the label; when the job has started, confirm that its commit is that head.
- **While a job that can record is in progress, nothing is pushed to the branch.** From the label until its recording job has ended, no push; afterwards the branch is pulled before anything else is pushed.
- **The artifact of a job cannot be downloaded in the agents' workspaces.** Results are read from the recorded files on the branch and from the log of the job.
- **The description of the pull request is written before the owner merges**, checked against the head of the pull request.
- **Dates in texts** are read from the run or check they cite: its start time in UTC, or the owner's local date where the text says so.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: The branch stands on spec 004; the workflow can make a depth check; the pull request exists

- [ ] T001 (orchestrator) Confirm that spec 004 is merged into `main` (its squash commit and that `run make --baseline` and the label `run:<name>` exist there); bring `006-exp-hybrid-search` up to `main` and report the commit. No task below starts before this one

### CI/CD (DevOps agent)

- [x] T002 [P] Add `and not experiment` again to the selection of tests in `.github/workflows/checks.yml` and in the scopes `example` and `full` of `.github/workflows/acceptance.yml` (contracts/workflow.md, "The marker `experiment`"; research.md, section 10)
- [x] T003 Change `.github/workflows/acceptance.yml` so that the step that reads the request of a label `run:<name>` also reads `kind` from the entry of `specs/<branch>/runs.json` (`run` when absent); for kind `depth` the step that makes it types `python -m wixqa_rag retrieval depth --set golden-001 --index wixqa-001 --name <name>` and nothing else; the recording job, for kind `depth`, accepts exit code 0 only, confirms that `evals/diagnostics/<id>/` holds exactly `depth.json`, `places.jsonl` and `summary.json` with `<id>` ending in `-<name>`, searches every file for the key, and adds the three files in one commit `chore(evals): record the depth check <id> (workflow run <n>)`; the guard of paths accepts those three paths for kind `depth` and nothing else; the artifact is `depth-<name>`; an entry of kind `depth` with `config` or `baseline`, or of an unknown kind, fails before anything is installed. Everything else stays (contracts/workflow.md; research.md, section 8; spec.md FR-026; data-model.md, "The request file `runs.json`, kind `depth`")
- [x] T004 In the change of T003, confirm by reading the diff that for `run:baseline` and for every entry of kind `run` the command typed and the conditions of the job (not `main`, the key, the clean checkout, the snapshot restore, the search for the key, the exit codes, the one commit) are byte for byte those of spec 004; report the lines compared
- [ ] T005 Open the pull request from `006-exp-hybrid-search` to `main` as a draft, titled `exp(retrieval): hybrid retrieval, hybrid-rrf-v1` or of the same form, with a description that says what exists on that day and ends with `Spec: specs/006-exp-hybrid-search`, `Closes #<the issue of spec 006>` and `Run: none yet`; confirm that `checks` runs and is green, and report its identifier

**Checkpoint**: The workflow change is on the branch; `checks` is green

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The example data, the fusion and the keyword side, which User Stories 1 and 2 both use

### Tests for the foundation (testing agent) ⚠️

- [ ] T006 [P] Create `tests/data/configs/harness-hybrid.json`, `tests/data/configs/harness-method-dense.json` and `tests/data/configs/harness-method-unknown.json` (data-model.md, "Example data for the checks"; spec.md, "Acceptance Checks", the table of configs)
- [ ] T007 [P] On the PostgreSQL 18 image that the workflows pin (`pgvector/pgvector:0.8.7-pg18`), confirm for the six passages of `tests/data/harness/hx.jsonl` and the questions `hxb-002` and `hxa-004` the stems of the spec's table and that exactly the passages it names hold one of them (research.md, "Not confirmed here"); report the output. If anything differs, stop and report it as a gap of the spec; T015 to T018 are not written before the answer
- [ ] T008 [P] Unit tests in `tests/unit/test_hybrid_fuse.py` for `hybrid.fuse` and `hybrid.article_place` (contracts/records.md, "Python names"): the scores as exact fractions of 1 ÷ (60 + place); the order of step 4 of FR-002, with the ties of the example (`hxa-001`: `hx-002` before `hx-004`; `hxb-001`: `hx-004` before `hx-005`); a keyword list that is empty gives the dense order; a passage only in the keyword list comes after a passage of equal score in the dense list; the fused lists of `hxb-002` and `hxa-004` of the spec's table; `article_place` gives the smallest place of an article's passages, or `None`
- [ ] T009 [P] Unit tests in `tests/unit/test_keyword_side.py` (marker `store`) for `store.make_keyword_side`, `store.keyword_search` and `store.drop_keyword_side` (data-model.md, "The keyword side"; research.md, sections 1, 2 and 9): on the example index the keyword side has 6 passages, 0 missing, 0 extra; it is not visible from a second connection; it is gone after `drop_keyword_side` and after the connection closes; the schema `idx_harness` has the same tables and columns before and after; in a throwaway index made by the test with texts that hold quotes, backslashes, urls and e-mail addresses, every lexeme is matched as the configuration produced it; a question of stop words gives an empty list; equal ranks come by article id, then passage number; at most *n* rows; each row has the similarity of `store.search` for the same passage; a statement limit that passes raises `Unreachable`
- [ ] T010 [P] Unit tests in `tests/unit/test_hybrid_example_data.py`, which use no code of the package: each of the three configs of T006 differs from `harness.json` exactly in the fields of its row
- [ ] T011 Run the tests of T008 and T009 and confirm that each fails because `hybrid.py` and the store functions are missing, and that T010 passes; report the counts

**Checkpoint (red)**

### Implementation of the foundation

- [x] T012 Create `src/wixqa_rag/hybrid.py`: `METHOD`, `TEXT_SEARCH_CONFIGURATION`, `CONSTANT`, `CANDIDATES_PER_LIST = None`, `fuse`, `article_place` (data-model.md, "The recipe `hybrid-rrf-v1`"; research.md, sections 4 and 5); no import of the store or a provider
- [x] T013 Add `make_keyword_side`, `keyword_search` and `drop_keyword_side` to `src/wixqa_rag/store.py`, with the SQL of research.md, sections 1, 2 and 9, the schema name from `schema_name`, and the transaction and statement-limit rules of `search`; no statement other than `SELECT` touches the schema of an index
- [ ] T014 Run the tests of T008 to T010 and every test of specs 1 to 004 of the workspace tier, and confirm that each passes with no acceptance test changed; confirm the same in `checks` and report its identifier

**Checkpoint (green)**: Fusion and the keyword side exist; nothing else changed

---

## Phase 3: User Story 1 - Retrieve with the hybrid recipe on the example data (Priority: P1) 🎯 MVP

**Goal**: A config with `retrieval.method` `hybrid-rrf-v1` makes a hybrid run, recorded as an experiment on a dense run; every wrong setting is refused; dense runs are unchanged

**Independent Test**: AC-001 to AC-004 on the example with stand-ins; AC-004 green at T026, AC-001 to AC-003 green at T048, once *N* is set

### Tests for User Story 1 (testing agent) ⚠️

- [ ] T015 [P] [US1] Acceptance test for check AC-001 in `tests/acceptance/test_s6_ac_001_hybrid_run.py` (marker `store`)
- [ ] T016 [P] [US1] Acceptance test for check AC-002 in `tests/acceptance/test_s6_ac_002_fusion_recomputed.py` (marker `store`); the recomputation uses `hybrid.fuse`
- [ ] T017 [P] [US1] Acceptance test for check AC-003 in `tests/acceptance/test_s6_ac_003_index_unchanged.py` (marker `store`)
- [ ] T018 [P] [US1] Acceptance test for check AC-004 in `tests/acceptance/test_s6_ac_004_method_refused.py` (marker `store`)
- [ ] T019 [P] [US1] Unit tests in `tests/unit/test_pipelineconfig_method.py`: each row of data-model.md, "The setting `retrieval.method`", with its reason text; a config without the key gives the `document` of today, byte for byte as JSON
- [ ] T020 [P] [US1] Unit test in `tests/unit/test_hybrid_candidates_match_spec.py`: `hybrid.CANDIDATES_PER_LIST` is a whole number and equals the value written in FR-002, step 1, of `specs/006-exp-hybrid-search/spec.md` and in step 1 of the recipe in section 2 of `experiment.md`, in the form of contracts/records.md, "the lines that the checks read"; it fails while either reads "not chosen yet"
- [ ] T021 [P] [US1] Unit tests in `tests/unit/test_pipeline_hybrid_entry.py`, with stand-in search functions given as `Settings.retrieve` (contracts/records.md, "Python names"): for a dense run, with `retrieve` left `None` and spec 3's `search(vector, top_k, time_left)`, the entry is byte for byte that of spec 3 and has no `candidates` and no places; for a hybrid run, `retrieve(question, vector, top_k, time_left)` receives the question as published, and the entry has `candidates` and, in each item of `retrieved`, `dense_place`, `keyword_place` and `fused_score` (contracts/records.md, "An entry"); after a failed embedding neither function is called; a failed or timed-out `retrieve` ends the question as spec 3's "Search the index" does, with no lists and `candidates` `null`. The tests of spec 3 that use `search` (`tests/unit/test_pipeline_answer.py`, `tests/unit/test_making_abandoned.py`) are not changed
- [ ] T022 [US1] Run the tests of User Story 1 and confirm that each fails because the setting, the hybrid search and the record are missing, in the workspace with a PostgreSQL and in `checks`; report the identifier of the `checks` run

**Checkpoint (red)**: Every test of User Story 1 exists and fails

### Implementation for User Story 1

- [x] T023 [US1] Accept `retrieval.method` in `src/wixqa_rag/pipelineconfig.py` with the rules and reasons of data-model.md, "The setting `retrieval.method`", the refusal while `hybrid.CANDIDATES_PER_LIST` is `None` included; for a config without the key, `document` and every attribute stay as today
- [x] T024 [US1] Change `src/wixqa_rag/pipeline.py`: `Settings` gains the optional `retrieve(question, vector, top_k, time_left)`, which returns a `Retrieval` of passages and candidates and is called in place of `search` when it is set; `search(vector, top_k, time_left)` and its use stay as spec 3 has them; `Passage` gains `dense_place`, `keyword_place`, `fused_score`; the entry writes them and `candidates` only for a hybrid search (contracts/records.md, "Python names"; spec.md FR-008 to FR-011)
- [x] T025 [US1] Change `src/wixqa_rag/making.py`: for the method `hybrid-rrf-v1`, step 10h after step 10 and before spec 004's step 10a (make and check the keyword side, compare its article count with the audit's `articles_in_index`, print `keyword side: …`; research.md, section 9; contracts/cli.md); the search of step 13 as data-model.md, "The recipe", steps 1 to 5; `keyword_side` in `run.json` (data-model.md, "`run.json`"); `drop_keyword_side` after the last question; for a dense config `search` as today and `retrieve` left `None`, and nothing else (depends on T013, T023, T024)
- [ ] T026 [US1] Run the tests of User Story 1 and every test of specs 1 to 004 of the workspace tier: confirm that T018, T019, T021 and every earlier test pass with no acceptance test changed, and that T015, T016, T017 and T020 fail only with the reason that `hybrid-rrf-v1` has no number of candidates yet; confirm the same in `checks` and report its identifier (SC-004)

**Checkpoint (partly green)**: Refusals and dense runs are done; the hybrid run waits for *N* (T048)

---

## Phase 4: User Story 2 - The depth check (Priority: P2)

**Goal**: `retrieval depth` records where the gold articles stand in each list and in the fused list for 20, 50 and 100 candidates

**Independent Test**: AC-010 on the example; AC-012 red until T047

### Tests for User Story 2 (testing agent) ⚠️

- [ ] T027 [P] [US2] Acceptance test for check AC-010 in `tests/acceptance/test_s6_ac_010_depth_example.py` (marker `store`)
- [ ] T028 [P] [US2] Unit tests in `tests/unit/test_depth_summary.py` for `depth.entry_of` and `depth.summary_of` (contracts/records.md, "Python names"), on entries written by hand: places of articles with several passages; "beyond 200" as `null`; `has_stem`; fused places for each *N*; left-out questions counted apart; the fields `<name>_share` with their denominators, `null` for a denominator of 0, of data-model.md, "`summary.json`", in the three breakdowns; `dense_first_5_all_found`
- [ ] T029 [P] [US2] Acceptance test for check AC-012 in `tests/acceptance/test_s6_ac_012_depth_recorded_and_n.py` (marker `experiment`)
- [ ] T030 [US2] Run the three and confirm that each fails: T027 and T028 because `depth.py` is missing, T029 because no result exists

**Checkpoint (red)**

### Implementation for User Story 2

- [x] T031 [US2] Create `src/wixqa_rag/depth.py`: the steps of contracts/cli.md, "`retrieval depth`", the result files of data-model.md, "The result of a depth check", written under a temporary name and moved after the summary was recomputed from the written entries; no generator; the embedding model and its price as research.md, section 7, gives them; each *N* passed explicitly to `hybrid.fuse`
- [x] T032 [US2] Add the command group `retrieval` with `depth` to `src/wixqa_rag/cli.py` (contracts/cli.md; depends on T031)
- [ ] T033 [US2] Run T027 and T028 and every test of the workspace tier, and confirm that they pass, that `data/runs/` is not touched by the depth check, and that T029 stays red; confirm in `checks` and report its identifier

**Checkpoint (green)**: The depth check works on the example

### Amendment after the code review of `f9cd878` (before the paid depth check)

**Purpose**: Three findings of the review, fixed in data-model.md, "`summary.json`", and contracts/cli.md, "`retrieval depth`", steps 1a and 5a, on 2026-11-30: (S1) the share of `gold_without_stem` is taken of the gold articles, not of the questions; (S2) a result for `evals/diagnostics` comes only from the real providers, the pinned dataset and a golden set (FR-028; constitution, Principle III); (S3) the budget of the depth check is not above 1.00 (FR-026). The result of T045 is written once and recomputed by AC-012, so these tasks end before T043

#### Tests for the amendment (testing agent) ⚠️

- [x] T057 [P] [US2] In `tests/unit/test_depth_summary.py` (S1): `gold_without_stem_share` equals `gold_without_stem` divided by the `gold_articles` of the breakdown, as the exact fraction written once as a float, in the three breakdowns; on entries written by hand where the gold articles without a stem outnumber the listed questions (a multi-article question none of whose articles holds a stem), the share is the expected value and not above 1; it is `null` when the breakdown has no gold article; the summary has no field `questions_share`, `left_out_share` or `gold_articles_share`; the shares of the question counts and of `gold_in_fused_first_5` stay as they are tested. Replace the reading in the module docstring that leaves the share of `gold_without_stem` unchecked — Done: tests in commit `1bbce11`.
- [x] T058 [P] [US2] Unit tests in a new `tests/unit/test_depth_limits.py` for steps 1a and 5a of contracts/cli.md, "`retrieval depth`" (S2, S3), through `depth.command` or the command line: each case prints exactly its one `reason:` line of contracts/cli.md and then `depth check: refused`, returns the exit code 2, and writes nothing in the directory of results. Step 1a: `--budget-usd 1.5` and `--budget-usd 1.01` give `reason: the budget 1.5 is above the limit 1.00` and `reason: the budget 1.01 is above the limit 1.00`, both with the default `--out-dir` and with `--out-dir data/diagnostics`, and `--budget-usd 1.00` passes the step; `--stand-in tests/data/stand-in` with `--out-dir` absent, with `--out-dir evals/diagnostics`, with the absolute path of that directory and with `evals/../evals/diagnostics` gives `reason: a depth check with stand-ins is not written to evals/diagnostics`; `--data-dir tests/data/harness` without `--stand-in` and with `--out-dir` absent gives `reason: a depth check on other data than the pinned dataset is not written to evals/diagnostics`; both options together give the line of the stand-ins only; a budget of 1.5 together with `--stand-in` gives the line of the budget only; `--stand-in` with `--out-dir data/diagnostics` and with `--out-dir evals/diagnostics/sub` is not refused by step 1a. Step 5a (marker `real_data`, since it is reached only with the pinned dataset and a checkout that does not differ from its commit, as in `acceptance`, scope `full`): with `--set held-out-001` (the study's held-out set in `evals/golden`, only read; a set of `tests/data/sets` names the dataset `harness` and stops at step 5) and `--out-dir` absent, `reason: a depth check on the held-out set held-out-001 is not written to evals/diagnostics`, and the store is not reached and no provider is called; the provider setting that step 2 needs is set to a value that is not a key — Done: tests in commit `1bbce11`.
- [x] T059 Run T057 and T058 and confirm that each new test fails against `f9cd878` for the reason of its finding (the share above 1, no refusal, a budget above 1.00 accepted), and that every other test of `tests/unit/test_depth_summary.py` and AC-010 still passes; report the counts — Done: the new tests were red against `f9cd878` for the reasons of their findings.

**Checkpoint (red)**

#### Implementation of the amendment (coding agent)

- [x] T060 [US2] In `src/wixqa_rag/depth.py`, `_summary_of_breakdown`: `gold_without_stem_share` divided by the number of gold articles of the listed questions of the breakdown; the comment names data-model.md, "`summary.json`", as amended; nothing else of the summary changes (S1)
- [x] T061 [US2] In `src/wixqa_rag/depth.py`, `command`: step 1a after step 1, with the three conditions, their order and their reason lines of contracts/cli.md, the limit 1.00 as `run make` has it, and `evals/diagnostics` decided by the rule that contracts/cli.md, step 1a, states, which step 3 also uses; step 5a after step 5, with its reason line; both with the verdict `depth check: refused` and exit code 2 (S2, S3). `--help` of `--budget-usd` in `src/wixqa_rag/cli.py` names the limit
- [x] T062 Run the tests of T057 and T058, AC-010 and every test of the workspace tier, and confirm that each passes with no acceptance test changed; confirm in `checks` (and the `real_data` test of T058 in `acceptance`, scope `full`, at T043) and report the identifiers — Done: green in `checks` run 46384615657, except the 7 tests that depend on *N* (red until T048). Not done: the `real_data` test of step 5a did not run in `acceptance` on this branch, because the real-data step of `acceptance:full` did not run after the example step was red; it is confirmed at T049 or later.
- [x] T063 (spec agent; the owner approves) Present the amendment of AC-003 in "Clarifications" of `spec.md` (`audit: passed`, the verdict line of `index audit` in spec 1's contract) to the owner, in plain words with a translation; record the owner's approval and its day in that line before T043. The test of T017 already asserts `audit: passed` (commit `fec2448`) — Done: approved by the owner on 2026-11-30, recorded in commit `db6bd34`.

**Checkpoint (green)**: The summary and the limits of the depth check follow the amended documents; the code review agent checks the diff of T057 to T062 before T043

---

## Phase 5: User Story 3 - The experiment run (Priority: P3)

**Goal**: The config `exp-hybrid` exists; the test that reads its run is written

### Tests for User Story 3 (testing agent) ⚠️

- [ ] T034 [P] [US3] Acceptance test for check AC-006 in `tests/acceptance/test_s6_ac_006_exp_hybrid_config.py` (no marker)
- [ ] T035 [P] [US3] Acceptance test for check AC-008 in `tests/acceptance/test_s6_ac_008_experiment_run_record.py` (marker `experiment`)
- [ ] T036 [US3] Run both and confirm that each fails: AC-006 because the config is missing, AC-008 because `experiment.md` names no run

**Checkpoint (red)**

### Implementation for User Story 3

- [x] T037 [US3] Create `evals/configs/exp-hybrid.json` as contracts/records.md, "`evals/configs/exp-hybrid.json`", shows; `diff` with `baseline-001.json` shows the name line, the `top_k` line and one added line
- [x] T038 [US3] Run T034 and confirm that it passes, and that `python -m wixqa_rag run make --config evals/configs/exp-hybrid.json --set golden-001 --name exp-hybrid --baseline 20261129T223523Z-baseline` without `OPENAI_API_KEY` ends as `run make: refused` with the reason that `hybrid-rrf-v1` has no number of candidates yet, writing nothing; AC-008 stays red until T052

---

## Phase 6: User Story 4 - The result in the experiment document (Priority: P4)

### Tests for User Story 4 (testing agent) ⚠️

- [ ] T039 [US4] Acceptance test for check AC-009 in `tests/acceptance/test_s6_ac_009_experiment_document_result.py` (marker `experiment`): section 7 of `specs/006-exp-hybrid-search/experiment.md` against `run compare` and `run report` of both runs, section 8 naming spec 004's repeat run, and the note of FR-028; run it and confirm that it fails because no run exists

**Checkpoint (red)**: The tests of AC-008, AC-009 and AC-012 exist and fail. Their green run is T053

---

## Phase 7: Polish & Cross-Cutting Concerns

### Texts

- [x] T040 [P] Update `README.md`: the method `hybrid-rrf-v1` and `retrieval depth` among the commands; the status line true to that day
- [x] T041 [P] Update `evals/README.md`: `exp-hybrid.json` in the row for `configs/`; a row for `diagnostics/`, which is not a run registry; the runs and checks that exist on that day
- [ ] T042 Run steps 1, 2, 5 and 6 of part A of `specs/006-exp-hybrid-search/quickstart.md` in a workspace with a PostgreSQL; correct in quickstart.md what does not match the commands as built, and replace its sentence on what has run with the identifier of the `checks` run of T033

**Checkpoint (review A)**: The code review agent has checked the whole diff against spec.md, experiment.md (sections 1 to 6), the constitution 1.4.0 and contracts/, in particular that a dense config does, prints and writes what it did (FR-011), that no statement other than `SELECT` touches the schema of an index (FR-004), and that the workflow change of T003 leaves spec 004's runs as they were. Every finding is closed, each fix with its test first; `checks` is green on the head. No paid step starts before this point

### Acceptance and evidence (REQUIRED - last)

- [x] T043 Confirm that `checks` is green on the head of the pull request; wait until the head on GitHub is the local head and compare the hashes; add `acceptance:example`, confirm that its commit is that head and that it is green; then `acceptance:full` on the same head: green, `wixqa-001` restored, no commit added; report the three run identifiers — Done with one exception: `acceptance:full` run 46386016046 on `bbfa23c` was red only in the 7 tests that depend on *N*; its real-data step did not run, because the example step was red.
- [x] T044 Run the checks AC-004, AC-006 and AC-010 of spec.md exactly as written, and AC-001 to AC-003 to show that they are refused only for the missing *N*, in a workspace with a PostgreSQL or by reading the runs of T043; report each with its outcome; none is reported as passed that was not run — Superseded by T048: once *N* was set in commit 4408ac1, no check is refused for a missing *N*, so the refusals were not run as written. Instead, on 4408ac1, AC-001, AC-002, AC-003, AC-004, AC-006 and AC-010 passed in `checks` run 46388887572 (3483 passed, 0 failed) and in `acceptance`, scope `example`, run 46390603306 (3491 passed, 0 failed). AC-005, AC-007 and AC-011 are not part of this task.
- [x] T045 (paid) The depth check (AC-011; FR-021, FR-026; go-ahead of 2026-11-30). Confirm that nothing is left to push, the local head equals the head on GitHub (hashes compared), `checks` is green on it. Add the label `run:depth`; push nothing until the recording job has ended. Confirm that its commit is that head; report the identifier, the exit code, every result line of AC-011 as printed in the job log, the time and `spent_usd`; confirm that the recording job added exactly the three files of `evals/diagnostics/<id>/` in one commit; pull the branch. If the check failed or stopped: stop, tell the owner, and do not go on without the owner's word — Done: workflow run 46386798759 on `bbfa23c`, result `20261130T090238Z-depth`, recorded in commit `98e5e50`.
- [x] T046 (spec agent) Write the line ``- Depth check: `<id>` `` in section 6 of `experiment.md`. Present the result of T045 to the owner: the summary for 20, 50 and 100 in the three breakdowns, `dense, first 5, all found` against the baseline's 118, the gold articles without a stem, and the note of FR-028, in plain words, with a full translation into the owner's language kept outside the repository, and the value the spec agent recommends with its reason. The owner chooses *N* — Done on 2026-11-30: section 6 of experiment.md.
- [x] T047 (spec agent; the owner approves) Write the amendment of FR-027: in FR-002, step 1, of `spec.md` and in step 1 of the recipe in section 2 of `experiment.md`, `*N* = <value>, chosen by the owner on <day> from the depth check `<id>`` (contracts/records.md); a line in "Amendments" of `experiment.md` and in "Clarifications" of `spec.md` with the day and the owner's approval; the owner's explicit approval is recorded before T048 — Done: approved by the owner on 2026-11-30; *N* = 50.
- [x] T048 Set `hybrid.CANDIDATES_PER_LIST` in `src/wixqa_rag/hybrid.py` to the value of T047 and nothing else; run T015, T016, T017, T020 and T029 and every test of the workspace tier, and confirm that each passes with no acceptance test changed; run steps 3 and 4 of part A of quickstart.md; confirm in `checks` and report its identifier — Done: `CANDIDATES_PER_LIST = 50` set in commit 4408ac1 (that one line); AC-001 to AC-003 and T020 green in `checks` run 46388887572 on 4408ac1 (3483 passed, 0 failed). T029 (AC-012, marker `experiment`) is left out of every tier until T053 and passed locally at T052. Not reported here: a separate run of steps 3 and 4 of part A of quickstart.md.

**Checkpoint (review B)**: The code review agent has checked the diff of T047 and T048 against the spec and the amendment: the value in the code is the owner's, and nothing else changed. `checks` is green on the head

- [x] T049 Add `acceptance:example` on the head after review B (hashes compared), confirm that it is green and report its identifier — Done: `acceptance`, scope `example`, run 46390603306 on 4408ac1, green: 3491 passed, 0 failed, 20 deselected.
- [x] T050 (paid) The experiment run (AC-007; FR-012; go-ahead of 2026-11-30), only after T047 is on the branch. The same steps as T045 with the label `run:exp-hybrid`; report every result line of AC-007 as printed, among them `keyword side: hybrid-rrf-v1, 11656 passages, configuration english`, `baseline: 20261129T223523Z-baseline`, `changed parameter: retrieval.method, null -> "hybrid-rrf-v1"`, the three bounds and `spent_usd`; confirm the one commit of the recording job; pull the branch. If the run is incomplete or failed: stop and tell the owner — Done: workflow run 46391508178 on 4408ac1, run `20261130T093313Z-exp-hybrid`, exit code 0, recorded in commit 487f225 (exactly `results.jsonl`, `run.json` and `summary.json` of `evals/runs/20261130T093313Z-exp-hybrid/`). The job log printed `audit outcome: passed`, `keyword side: hybrid-rrf-v1, 11656 passages, configuration english`, `baseline: 20261129T223523Z-baseline`, `changed parameter: retrieval.method, null -> "hybrid-rrf-v1"`, `bound of an embedding call: 0.00000546`, `bound of a generation call: 0.00175660`, `bound of a question: 0.00527526`, `status, all questions: 200 questions, answered 167, no_answer 33, error 0, timeout 0, call_limit 0`, `questions asked: 200`, `questions not asked: 0`, `answers cut off: 0`, `calls counted at their bound: 0`, `calls above their bound: 0`, `replies off price: 0`, `budget_usd: 1.00000000`, `spent_usd: 0.03669842`, `record check: passed`, `run make: done`.
- [x] T051 Record an evaluation run in `evals/runs/` and compare it pairwise with the baseline run (constitution 1.4.0, "Development Workflow", step 4): on the branch with the record run `python -m wixqa_rag run check`, `run check --run <exp-hybrid>`, `run compare --first 20261129T223523Z-baseline --second <exp-hybrid>`, and `run report --run <id>` and `run report --run <id> --per-question` for both runs; report every line as printed. Read nothing from an artifact — Done on head 487f225 with `uv run`: `run check` printed `runs: 4`, `failed runs: 0`, `runs on golden sets: 4`, `runs on held-out sets: 0`, `run check: passed`; `run check --run 20261130T093313Z-exp-hybrid` printed `question set: golden-001 (golden)`, `questions: 200`, `baseline: 20261129T223523Z-baseline`, `run check: passed`; `run compare` printed `compared: 200`, `left out: 0`, `gained: 12`, `lost: 24`, `run compare: done`; `run report` of both runs ended with `run report: done` (all_found 118 of 200 and 106 of 200). Every exit code 0.
- [x] T052 Write sections 6 and 7 of `specs/006-exp-hybrid-search/experiment.md` from the output of T051 only (FR-016, FR-017, FR-028): the line ``- Experiment run: `<run id>` ``; the tables of the template, gained and lost also among single- and multi-article questions; *n* and *p* of the sign test; the verdict of the rule of section 5 as approved; spec 004's measured difference copied from its experiment document with the identifier of its repeat run; the note that *N* was chosen on `golden-001`. Sections 1 to 6 are otherwise not changed. Set the status line to "Run recorded" — Done: sections 6 and 7 of experiment.md; status line "Run recorded"; verdict of the rule: not adopted (gained 12, lost 24, *n* = 36, *p* ≈ 0.0652; multi-article gained 2, lost 6).
- [ ] T053 (DevOps agent) Remove `and not experiment` from `.github/workflows/checks.yml` and from the scopes of `.github/workflows/acceptance.yml`, in a commit of its own, after T052 is on the branch; confirm that AC-008, AC-009 and AC-012 pass in the `checks` run of that commit, and that `python -m pytest -m "not real_data and not paid"` (AC-005) passes in a workspace with a PostgreSQL or in `acceptance`, scope `example`; report the identifiers
- [ ] T054 (the owner; recorded by the spec agent) Present to the owner the verdict of the rule, spec 004's measured difference, the note on *N*, and the cost and latency, in plain words with a translation; the owner decides. The spec agent writes section 8 of `experiment.md` with the decision, its day, the experiment run, the baseline run and spec 004's repeat run, and sets the status line to "Decided by the owner on <day>" (FR-019)
- [ ] T055 Update the texts to what the repository now contains: the status line of `README.md` and the rows for `runs/` and `diagnostics/` in `evals/README.md`, with the identifiers; the sentence on what has run in `quickstart.md`; the status line of the issue of spec 006. Every day is read from the run or check it cites
- [ ] T056 Write the description of the pull request to what was built and found: the method and its recipe, the keyword side and that the index is unchanged, the depth check with its identifier and the owner's *N*, the run with its identifier, the comparison with the sign test, the cost of both paid steps, the owner's decision, and what was not measured (answer quality); it ends with `Spec: specs/006-exp-hybrid-search`, `Closes #<the issue of spec 006>`, `Run: <run id of exp-hybrid>` and `Compared-With: 20261129T223523Z-baseline`. Confirm that the head on GitHub is the local head and that the description names that head's state; mark the pull request ready; only then tell the owner to merge by squash

> **NOTE: The run's identifier goes into the pull request (`Run:` and `Compared-With:`). The experiment run is compared with the baseline run; the depth check and spec 004's repeat run are named in the description and in the experiment document**

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 first; T002 with T003; T004 checks T003; T005 after T002 to T004
- **Foundational (Phase 2)**: after Setup; T007 before T015 to T018; blocks Phases 3 and 4
- **Phase 3 (US1)**: after Phase 2; its green run of AC-001 to AC-003 is T048
- **Phase 4 (US2)**: after Phase 2; can run with Phase 3, except that T031 uses the keyword step that T025 puts in `making.py` only if the two share a helper (then T031 after T025)
- **Phases 5 and 6**: their tests can be written with Phase 3; T037 after T036
- **Amendment after the code review of `f9cd878`**: T057 and T058 in parallel, then T059, T060 and T061, T062; T063 at any time; all of them before T043, so before the paid depth check T045
- **Phase 7**: texts after Phases 3 to 5; review A after the texts and after T062 and T063; T043 and T044 after review A; T045; T046; T047; T048; review B; T049; T050; T051 to T053; T054 after T052; T055 and T056 after T054

### User Story Dependencies

- **US1 (P1)**: the foundation; its hybrid run needs *N* (T047, T048)
- **US2 (P2)**: the foundation only; its paid check (T045) comes before *N* and before the run
- **US3 (P3)**: US1 and *N* for its run (T050)
- **US4 (P4)**: the run of US3

### Parallel Opportunities

- T002 with T003; T006 to T010; T015 to T021; T027 to T029; T034 with T035; T040 with T041
- Nothing in "Acceptance and evidence" runs in parallel: each paid step and its recording end before the next step

---

## Parallel Example: Foundation and User Story 1

```bash
Task: "Unit tests in tests/unit/test_hybrid_fuse.py"
Task: "Unit tests in tests/unit/test_keyword_side.py (marker store)"
Task: "Acceptance test for check AC-004 in tests/acceptance/test_s6_ac_004_method_refused.py"
```

---

## Implementation Strategy

1. Spec 004 merged; setup (T001 to T005).
2. Foundation, red then green (T006 to T014): fusion and the keyword side.
3. User Story 1, red then partly green (T015 to T026): the setting, the hybrid search, the record; dense runs unchanged.
4. User Story 2, red then green (T027 to T033): the depth check.
4a. The amendment after the code review of `f9cd878`, red then green (T057 to T063): the share of `gold_without_stem`, the limits of the depth check, the line of AC-003.
5. The config and the tests of the result (T034 to T039); texts and review A (T040 to T042).
6. The paid depth check, the owner's *N*, the value in the code, review B (T043 to T049).
7. The paid experiment run, the result, the decision and the description (T050 to T056).

**Paid tasks**: T045 (the depth check, about 0.00007 US dollar) and T050 (the experiment run, about 0.037 to 0.054 US dollar), both estimates; the owner's go-ahead for both was given on 2026-11-30.

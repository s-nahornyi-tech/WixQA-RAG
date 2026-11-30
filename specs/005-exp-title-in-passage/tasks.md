---

description: "Task list of spec 005, experiment 2: the article title at the start of each passage"
---

# Tasks: Experiment 2, the article title at the start of each passage

**Input**: Design documents from `/specs/005-exp-title-in-passage/`

**Prerequisites**: plan.md, spec.md, experiment.md, research.md, data-model.md, contracts/, quickstart.md, runs.json; spec 004 merged into `main` (FR-021)

**Tests**: REQUIRED for every feature of this project (constitution, "Development Workflow"). In every user story the tests come first: the testing agent writes one acceptance test for each check in the "Acceptance Checks" of spec.md, and the tests MUST fail before any implementation task of that story starts. The coding agent MUST NOT change an acceptance test; a test that is wrong goes back to the testing agent.

**Organization**: Tasks are grouped by user story, as in spec 004, with three departures from plan.md, "How the work is delivered". The tests of User Story 2 (the corpus check and AC-006) are written before the implementation of User Story 1, because the run of the corpus check, which embeds nothing of the pinned corpus, is made on the red head (research.md, section 3). The tests that read the recorded index and run (AC-008 to AC-010) are written in their phases and stay red until the paid steps. The paid build, the paid run and the result stand last, in "Acceptance and evidence", after the review. AC-005 and AC-007 have no test of their own (research.md, section 8): AC-005 is the selection of tests itself, and AC-007 is the command of a workflow step, made once.

**Order of work**: No task that changes `src/`, `evals/configs/` or `.github/` starts before T001 has confirmed that spec 004 is merged into `main` and this branch starts from it (FR-021). The tasks of the testing agent in Phases 2 to 6 may be written before, in the agent's workspace; they reach the branch after T001.

**Roles**: Tasks under a "Tests" heading belong to the testing agent, tasks under a "CI/CD" heading to the DevOps agent, and all other tasks to the coding agent, unless a task names another role or a person. The code review agent checks the diff against spec.md, experiment.md and the constitution 1.4.0 at the review checkpoint; that check is not a task in this list. A finding of the review is closed before the work goes on, and each fix has its test first. The tick boxes of this list are kept by the orchestrator.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1 to US4)
- **(paid)**: The task spends money at a provider
- Exact file paths are in the descriptions

## Path Conventions

Single project: the package in `src/wixqa_rag/`, tests in `tests/`, workflows in `.github/workflows/`, configs in `evals/configs/`, index records in `evals/indexes/`, the run registry in `evals/runs/`. The acceptance tests of this feature are named `tests/acceptance/test_s5_ac_NNN_<words>.py`. "contracts/" and "data-model.md" without a path mean the documents of this feature.

## How the tests are run

| Tier | What it runs | Where | How it starts |
|---|---|---|---|
| workspace | The tests without a marker; those marked `store` where a PostgreSQL is at hand | The agent's workspace | `uv run pytest -m "not provider and not real_data and not paid and not experiment"` |
| `checks` | Also the tests marked `store`; never `experiment` until T040 | GitHub Actions | By itself, for every push |
| `acceptance`, scopes `example` and `full` | Also `provider`, and `real_data` for `full`; never `paid`, never `experiment` until T040 | GitHub Actions | The labels `acceptance:example` and `acceptance:full` |
| `acceptance`, scope `full`, red phase | The corpus check, which calls no provider; AC-006 fails at the unknown option, nothing of the pinned corpus is embedded | GitHub Actions, with the dataset and the snapshots | By hand (T016) |
| `acceptance`, scope `full`, after the review | AC-006: the build of `wixqa-002` | The same, with the key | By hand; go-ahead of 2026-11-30 (T035) |
| `acceptance`, label `run:exp-title` | AC-007 | GitHub Actions, with the key, the dataset and the snapshots | By hand; go-ahead of 2026-11-30 (T037) |

Rules learned from specs 3 and 004:

- **Before a label is added**: wait until the head of the pull request on GitHub is the commit that was pushed, compare the two hashes, and only then add the label; when the run has started, confirm that its commit is that head.
- **While a run that can record is in progress, nothing is pushed to the branch.** From the label until the recording job has ended, no push; afterwards the branch is pulled before anything else is pushed. This holds for the scope `full` too, which records an index.
- **The artifact of a run cannot be downloaded in the agents' workspaces.** Results are read from the recorded files on the branch and from the log of the job.
- **The description of the pull request is written before the owner merges**, checked against the head of the pull request.
- **Dates in texts** are read from the run they cite: its start time in UTC, or the owner's local date where the text says so.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: The branch starts from `main` with spec 004; the marker is left out again; the pull request exists

- [ ] T001 (orchestrator) After the owner has merged spec 004: rebase `005-exp-title-in-passage` on `main`; confirm that `main` has `run make --baseline` (`src/wixqa_rag/cli.py`), the job for `run:<name>` that reads `specs/<branch>/runs.json` and restores every recorded snapshot (`.github/workflows/acceptance.yml`), the marker `experiment` in `pyproject.toml`, and the line `- Repeat run:` in `specs/004-exp-more-passages/experiment.md`; compare each with research.md, "Facts checked", and report every difference to the owner before any further task (plan.md, "Risks")

### CI/CD (DevOps agent)

- [x] T002 Add `and not experiment` again to the selection of tests in `.github/workflows/checks.yml` and in the scopes `example` and `full` of `.github/workflows/acceptance.yml` (contracts/workflow.md, "The selection of tests"; research.md, section 8)
- [x] T003 Before T002 is pushed, run `uv run pytest -m experiment` in a workspace on the rebased branch and confirm that spec 004's tests marked `experiment` pass; report the counts. They are left out of the selections from T002 until T040
- [x] T004 Open the pull request from `005-exp-title-in-passage` to `main` as a draft, titled `exp(retrieval): the article title at the start of each passage` or of the same form, with a description that says what exists on that day and ends with `Spec: specs/005-exp-title-in-passage`, `Closes #<issue of spec 005>` and `Run: none yet`; confirm that `checks` runs and is green, and report its identifier

**Checkpoint**: The branch starts from `main` with spec 004; `checks` is green

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The example data of every check of User Story 1

### Tests for the foundation (testing agent) ⚠️

- [ ] T005 [P] Create the example data of data-model.md, "Example data": `tests/data/titled/` (`manifest.json`, `tt.jsonl`, `ttq.jsonl`), `tests/data/sets/titled.json`, the six entries added to `tests/data/stand-in/embedding.json` and the two replies added to `tests/data/stand-in/generation.json`, and `tests/data/configs/titled-a.json` and `tests/data/configs/titled-b.json`; no existing entry or file is changed
- [ ] T006 [P] Unit tests in `tests/unit/test_titled_example_data.py`, which use no code of the package except `splitting.split`: `tt-001` gives exactly two passages under `line-pack-v1`, the second starting with `Step 4. Confirm the transfer`, and `tt-002` one; the stand-in table holds the four passage texts, the titled one equal to `Move a site to another account` + `"\n"` + the second passage; at k = 1 the nearest passage of each question in each index is that of data-model.md's table of similarities; the two configs differ from `tests/data/configs/harness.json` exactly in the fields of their rows; the manifest's counts, sizes and SHA-256 match the files
- [ ] T007 Run the workspace tier and confirm that the tests of T006 pass and that every test of specs 1 to 004 still passes with the added stand-in entries; report the counts

**Checkpoint**: The example data exists and agrees with the spec

---

## Phase 3: User Story 1 - An index whose passages start with their article's title (Priority: P1) 🎯 MVP

**Goal**: `index build --splitting title-line-pack-v1` builds such an index; without the option nothing changes

**Independent Test**: On the example with stand-ins: two indexes, one per rule, whose records differ only in the rule and the facts of the build; a run with each, the second on the first; 2 compared, 0 left out, 1 gained (`ttq-001`), 0 lost

### Tests for User Story 1 (testing agent) ⚠️

- [ ] T008 [P] [US1] Acceptance test for check AC-001 in `tests/acceptance/test_s5_ac_001_build_with_each_rule.py` (marker `store`)
- [ ] T009 [P] [US1] Acceptance test for check AC-002 in `tests/acceptance/test_s5_ac_002_unknown_or_other_rule.py` (marker `store`)
- [ ] T010 [P] [US1] Acceptance test for check AC-003 in `tests/acceptance/test_s5_ac_003_experiment_on_the_index.py` (marker `store`); the second passage of `tt-001` under `line-pack-v1` is computed in the test with `splitting.split`
- [ ] T011 [P] [US1] Unit tests in `tests/unit/test_title_line_pack.py` that pin `splitting.split_with_title` on fixed inputs (FR-001, FR-003; data-model.md, consequences 1 to 5): an article of one passage is unchanged; every later passage is the title, `"\n"` and the passage of `split`; the number of passages equals that of `split`; a first line longer than `max_chars` gives its first piece as the title; a later passage that starts with the title line gets it again; `\r\n` and `\r` are normalised; an article without a non-empty line gives no passage; `splitting.RULES` has exactly the keys `line-pack-v1` and `title-line-pack-v1`. And the output of `split` on the inputs of spec 1's pinned tests is unchanged
- [ ] T012 [P] [US1] Unit tests in `tests/unit/test_index_build_splitting_option.py`: `index build` has the option `--splitting` with the two choices and the default `line-pack-v1` (contracts/cli.md); the record that `index.build` writes for each rule has `splitting` `{"rule": <rule>, "max_chars": 2000}`, and the line `splitting rule:` names that rule
- [ ] T013 [US1] Run the tests of User Story 1 and confirm that each fails because the option and the function are missing, in a workspace with a PostgreSQL and in `checks`; report the identifier of the `checks` run

**Checkpoint (red)**: Every test of User Story 1 exists and fails

---

## Phase 4: User Story 2 - The index `wixqa-002` (Priority: P2), its tests and the free corpus check

**Goal**: The facts of the whole corpus are known before the build; the tests of the build exist

### Tests for User Story 2 (testing agent) ⚠️

- [ ] T014 [P] [US2] The corpus check in `tests/acceptance/test_s5_corpus_titles.py` (marker `real_data`, not `provider`; research.md, section 3): it reads the corpus of the default data directory that spec 1's test of AC-001 fetched; it computes the rule itself from `splitting.split`; it prints, inside `with capsys.disabled():`, every number of the table of research.md, section 3, and the list of the articles whose first line is neither equal nor close to their url; it asserts that the longest passage under `title-line-pack-v1` has at most 8,192 UTF-8 bytes. It writes no file
- [ ] T015 [P] [US2] Acceptance test for check AC-006 in `tests/acceptance/test_s5_ac_006_index_build_real.py` (markers `real_data`, `store`, `provider`), as plan.md, "Points the spec leaves open", 1, reads it: after a build that embeds, the lines of AC-006; after a build that finds the index restored, `index: wixqa-002 (already complete)`, `articles: 6221`, `passages: 11656`, `tokens embedded: 0`, `index build: done`, and in `evals/indexes/wixqa-002/build.json` the rule `title-line-pack-v1`, `max_chars` 2000, no article without passages and a `cost_usd`. The build record under `evals/` is the one file it may leave
- [x] T016 (orchestrator) On the head with T005 to T015 and no code of this feature, add the label `acceptance:full` (hashes compared first). Confirm in the job log that the corpus check ran and passed or failed, that the test of AC-006 failed with `index build: not carried out` and no line `tokens embedded:`, and that no step for a new index found one. Report the identifier of the workflow run and copy every line that the corpus check printed into the report. No passage of the pinned corpus is embedded, because the option `--splitting` does not exist yet; the tests marked `provider` of earlier specs make their usual calls on the example data
- [x] T017 (spec agent) Write research.md, section 10, from the lines of T016 only, with the workflow run and its day as source: the numbers of the table of section 3; *L*, and the bound of a question and the largest request of section 6 for it; the estimate of the build of section 7 from *S*; the list of the unmatched first lines. Tell the owner, in plain words with a translation, the unmatched articles and the estimate (FR-009, FR-010). If the corpus check failed its assertion (a passage above 8,192 bytes), stop and ask the owner; no task of Phase 7's paid steps starts without the owner's word

  Done on 2026-11-30 (UTC): workflow run `46377672270`, label `acceptance:full`, on the commit `612e8c2`. The corpus check passed its assertion (longest passage 2,186 bytes) and printed its numbers; the test of AC-006 failed at the argument parser with `reason: unrecognized arguments: --splitting title-line-pack-v1` and `index build: not carried out`, and nothing of the pinned corpus was embedded. Section 10 of research.md holds the numbers, the bound for *L* = 141, the estimate from *S* and the 128 first lines that match their url neither way; none of them reads as anything other than a title, so there is no stop.

  **Order of events, recorded.** The order of this list was not kept at first: the code of User Story 1 (T018 to T020) was committed as `0601bb8` before T016 had run, so the head no longer lacked the feature's code. On the owner's decision of 2026-11-30 it was put right as follows: `99a357c` reverted that commit, so the head again held the tests and no code of the feature; the DevOps commit `612e8c2` let the real-data step of the scope `full` run after failing example tests, so that the corpus check and AC-006 could run on a red head; run `46377672270` was made on `612e8c2`; then `ef797dd` brought the code of `0601bb8` back unchanged. The ticks of T018 to T021 were set for `0601bb8`; `src/` of `ef797dd` is byte for byte that of `0601bb8`, and `checks` on the head is confirmed again at T033. The owner is told the 128 first lines and the estimate in plain words with a translation, outside the repository, before T035.

**Checkpoint**: The facts of the corpus are in research.md; the owner has been told

### Implementation for User Story 1

- [x] T018 [US1] Implement `split_with_title` and `RULES` in `src/wixqa_rag/splitting.py` (research.md, section 1; data-model.md, "The splitting rule"; contracts/cli.md, "Python names"); `split`, `RULE` and `MAX_CHARS` unchanged
- [x] T019 [US1] Take the rule as the keyword `rule` of `index.build` and `index.build_with_stand_ins` in `src/wixqa_rag/index.py`: the passages come from `splitting.RULES[rule]`; the record's `splitting` and the line `splitting rule:` name the rule; the comparison of settings is unchanged (depends on T018)
- [x] T020 [US1] Add `--splitting RULE` to `index build` in `src/wixqa_rag/cli.py`, with the choices of `splitting.RULES` and the default `line-pack-v1`, passed to both build functions; an unknown value is a wrong argument (contracts/cli.md; depends on T019)
- [x] T021 [US1] Run the tests of User Story 1 and every test of specs 1 to 004 of the workspace tier, and confirm that each passes with no acceptance test changed; confirm the same in `checks` and report its identifier (SC-003)

**Checkpoint (green)**: User Story 1 is done; a build without `--splitting` is unchanged

### Tests for User Story 2, after the build (testing agent) ⚠️

- [ ] T022 [US2] Acceptance test for check AC-008 in `tests/acceptance/test_s5_ac_008_index_records.py` (marker `experiment`); run it and confirm that it fails because `evals/indexes/wixqa-002/` does not exist

---

## Phase 5: User Story 3 - The experiment run (Priority: P3)

**Goal**: The config `exp-title` exists; the test that reads its run is written

**Independent Test**: AC-004 passes; AC-009 fails because no run exists

### Tests for User Story 3 (testing agent) ⚠️

- [ ] T023 [P] [US3] Acceptance test for check AC-004 in `tests/acceptance/test_s5_ac_004_exp_title_config.py` (no marker)
- [ ] T024 [P] [US3] Acceptance test for check AC-009 in `tests/acceptance/test_s5_ac_009_experiment_run_record.py` (marker `experiment`)
- [ ] T025 [US3] Run both tests and confirm that each fails: AC-004 because the config is missing, AC-009 because `experiment.md` names no run

**Checkpoint (red)**

### Implementation for User Story 3

- [x] T026 [US3] Create `evals/configs/exp-title.json`: the bytes of `evals/configs/baseline-001.json` with `"name": "exp-title"` and `"index": "wixqa-002"` (contracts/records.md); `diff` of the two files shows two lines. Confirm that `specs/005-exp-title-in-passage/runs.json` has the one entry of contracts/records.md
- [ ] T027 [US3] Run T023 and confirm that it passes, and that `python -m wixqa_rag run make --config evals/configs/exp-title.json --set golden-001 --name exp-title --baseline 20261129T223523Z-baseline` without `OPENAI_API_KEY` ends as `run make: not carried out` with the reason that names the key, writing nothing; AC-009 stays red until T039

---

## Phase 6: User Story 4 - The result and the decision (Priority: P4)

**Goal**: The test that compares section 7 of the experiment document with the commands exists

### Tests for User Story 4 (testing agent) ⚠️

- [ ] T028 [US4] Acceptance test for check AC-010 in `tests/acceptance/test_s5_ac_010_experiment_document_result.py` (marker `experiment`): section 7 of `specs/005-exp-title-in-passage/experiment.md` against `run compare` and `run report` of the two runs, and the line `- Repeat run (spec 004):` and its measured difference against spec 004's `experiment.md`; run it and confirm that it fails because no run exists

**Checkpoint (red)**: The tests of AC-008 to AC-010 exist and fail. The task that runs them green and unchanged is T040 for all three, because they can pass only once the index and the run are recorded ("Organization" above)

---

## Phase 7: Polish & Cross-Cutting Concerns

### Texts

- [x] T029 [P] Update `README.md`: `index build --splitting` among the commands; the status line true to that day (the rule exists; `wixqa-002` and the run are not made)
- [x] T030 [P] Update `evals/README.md`: `exp-title.json` in the row for `configs/`; in the row for `indexes/`, that an index's build record names its splitting rule and that `wixqa-002` is planned
- [ ] T031 [P] (spec agent) Add one note under `index build` in `specs/001-corpus-and-audit/contracts/cli.md` that points to `specs/005-exp-title-in-passage/contracts/cli.md` for the option `--splitting`; no rule of spec 1 changes
- [ ] T032 Run part A of `specs/005-exp-title-in-passage/quickstart.md` in a workspace with a PostgreSQL, step by step; correct in quickstart.md what does not match the commands as built, and replace its sentence on what has run with the identifier of the `checks` run of T021

**Checkpoint (review)**: The code review agent has checked the whole diff against spec.md, experiment.md (sections 1 to 6), the constitution 1.4.0 and contracts/, in particular that a build without `--splitting` gives the same passages, lines and record as before, and that the corpus check of T014 computes the rule independently of `split_with_title`. Every finding is closed, each fix with its test first; `checks` is green on the head. No paid step starts before this point

### Acceptance and evidence (REQUIRED - last)

- [x] T033 Confirm that `checks` is green on the head of the pull request; wait until the head on GitHub is the local head and compare the hashes; add the label `acceptance:example`, confirm that its commit is that head and that it is green; report the run identifiers
- [ ] T034 Run every check AC-001 to AC-004 of spec.md exactly as written, in a workspace with a PostgreSQL or by reading the runs of T033, and report each with its outcome; none is reported as passed that was not run
- [x] T035 (paid) The build of `wixqa-002` (AC-006; FR-005; go-ahead of 2026-11-30), after T017 with no stop and after the review. Confirm that nothing is left to push and the local head equals the head on GitHub. Add the label `acceptance:full`; push nothing until its jobs have ended. Report the identifier of the workflow run, every line of AC-006 as printed (among them `splitting rule: title-line-pack-v1 (max_chars=2000)`, `passages: 11656`, `tokens embedded:` and `cost_usd:`), the outcome of the audit of the new index, the release `index-wixqa-002`, and that one commit added exactly `evals/indexes/wixqa-002/build.json`, `audit.json` and `snapshot.json`; pull the branch. If the build failed, the audit failed or nothing was recorded: stop, tell the owner, and do not go on without the owner's word
- [x] T036 Run the command of AC-008 on the pulled head and report its outcome; compare `tokens_embedded` and `cost_usd` of the new build record with the estimate of research.md, sections 7 and 10, and report both
- [ ] T037 (paid) The experiment run (AC-007; FR-012; go-ahead of 2026-11-30), after T036 passed. The same steps as T035 with the label `run:exp-title`; report every result line of AC-007 as printed, among them `index: wixqa-002`, `baseline: 20261129T223523Z-baseline`, `changed parameter: index, "wixqa-001" -> "wixqa-002"`, `audit outcome: passed`, the bounds and `spent_usd`; confirm the one commit of the recording job; pull the branch. If the run is incomplete or failed: stop and tell the owner
- [ ] T038 Record an evaluation run in `evals/runs/` and compare it pairwise with the baseline run (constitution 1.4.0, "Development Workflow", step 4): on the branch with the record run `python -m wixqa_rag run check`, `run check --run <exp-title>`, `run compare --first 20261129T223523Z-baseline --second <exp-title>`, `run report --run <id>` and `run report --run <id> --per-question` for both runs, and the count of distinct articles of quickstart.md, part B, step 6, for both; report every line as printed. Read nothing from an artifact
- [ ] T039 Write sections 6 and 7 of `specs/005-exp-title-in-passage/experiment.md` from the output of T035, T036 and T038 and from spec 004's `experiment.md` only (FR-017, FR-019): in the form of data-model.md, "The form of section 7 of `experiment.md`": the lines `- Experiment run:` and `- Repeat run (spec 004):` with the identifiers; the two build records side by side and the audit of `wixqa-002`; the tables of the template (the comparison table, then the table `Baseline / Experiment`), gained and lost also among single- and multi-article questions (counted from the identifiers and the gold counts of `--per-question`), the count of distinct articles, *n* and *p* of the sign test over all questions, and the verdict of the rule of section 5 as approved; then the measured difference of the repeat run: the comparison table and the table `Baseline / Repeat` of section 7.1 of spec 004's `experiment.md`, copied cell for cell, with their source. Section 7 holds exactly two comparison tables, the experiment run's first. Sections 1 to 6 are otherwise not changed. Set the status line to "Run recorded"
- [ ] T040 (DevOps agent) Remove `and not experiment` from `.github/workflows/checks.yml` and from the scopes of `.github/workflows/acceptance.yml`, in a commit of its own, after T039 is on the branch; confirm that AC-008 to AC-010 and spec 004's tests marked `experiment` pass in the `checks` run of that commit, and that `python -m pytest -m "not real_data and not paid"` (AC-005) passes in a workspace with a PostgreSQL or in `acceptance`, scope `example`; report the identifiers
- [ ] T041 (the owner; recorded by the spec agent) Present to the owner the verdict of the rule, the measured difference of the repeat run, and the cost of the build and of the run, in plain words with a translation; the owner decides. The spec agent writes section 8 of `experiment.md` with the decision, its day and the three run identifiers, and sets the status line to "Decided by the owner on <day>" (FR-020)
- [ ] T042 Update the texts to what the repository now contains: the status line of `README.md`, the rows for `indexes/` and `runs/` in `evals/README.md` with `wixqa-002` and the run identifier, the sentence on what has run in `quickstart.md`, and the status line of the issue of spec 005. Every day is read from the run it cites
- [ ] T043 Write the description of the pull request to what was built and found: the rule and the option, the corpus check and its workflow run, the index `wixqa-002` with its cost and release, the run with its identifier, the comparison with the sign test, the measured difference of spec 004's repeat run, the cost of the run, the owner's decision, and what was not measured (answer quality; the vectors of the opening passages embedded again); it ends with `Spec: specs/005-exp-title-in-passage`, `Closes #<issue of spec 005>`, `Run: <run id of exp-title>` and `Compared-With: 20261129T223523Z-baseline`. Confirm that the head of the pull request on GitHub is the local head and that the description names that head's state; mark the pull request ready; only then tell the owner to merge by squash with the title and the description as the commit message

> **NOTE: The run's identifier goes into the pull request (`Run:` and `Compared-With:`). The experiment run is compared with the baseline run; the repeat run of spec 004 is named in the description and in the experiment document**

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 after the merge of spec 004; T002 and T003 after T001, T003 before T002 is pushed; T004 after T002
- **Foundational (Phase 2)**: written any time; on the branch after T004; blocks Phase 3
- **Phase 3 (US1) tests**: after Phase 2; T013 after T008 to T012
- **Phase 4**: T014 and T015 with Phase 3; T016 after T013 to T015 are on the branch and before T018; T017 after T016; T018 to T021 after T017; T022 after T021
- **Phases 5 and 6**: their tests can be written with Phase 4; T026 after T025 and after T001
- **Phase 7**: texts after Phase 5; the review after the texts; T033 and T034 after the review; T035 after T017 (no stop) and T034; then T036, T037, T038, T039, T040 in order; T041 after T039 and after spec 004's repeat run is recorded; T042 and T043 after T041

### User Story Dependencies

- **US1 (P1)**: the example data only
- **US2 (P2)**: needs US1's code for its build (T035); its corpus check (T016) needs none
- **US3 (P3)**: needs the index of US2 (T035, T036) and spec 004's option and workflow
- **US4 (P4)**: needs the run of US3 and spec 004's repeat run

### Parallel Opportunities

- T005 with T006; T008 to T012 with T014 and T015; T023 with T024; T029 to T031
- Nothing in "Acceptance and evidence" runs in parallel: each paid step and its recording end before the next step

---

## Parallel Example: User Story 1

```bash
Task: "Acceptance test for check AC-001 in tests/acceptance/test_s5_ac_001_build_with_each_rule.py"
Task: "Acceptance test for check AC-002 in tests/acceptance/test_s5_ac_002_unknown_or_other_rule.py"
Task: "Unit tests in tests/unit/test_title_line_pack.py"
Task: "The corpus check in tests/acceptance/test_s5_corpus_titles.py"
```

---

## Implementation Strategy

1. Spec 004 merged; the branch rebased; the marker left out; the pull request (T001 to T004).
2. The example data and every test of User Story 1 and of the build, red (T005 to T015).
3. The free corpus check on the red head, and its numbers in research.md for the owner (T016, T017).
4. User Story 1, green (T018 to T021): the MVP.
5. The config and the tests of the result (T022 to T028).
6. Texts and review (T029 to T032, checkpoint).
7. The paid build, the free check of its records, the paid run, then the result, the decision and the description (T033 to T043).

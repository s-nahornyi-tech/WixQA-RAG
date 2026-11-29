---

description: "Task list of spec 003, end-to-end skeleton"
---

# Tasks: End-to-end skeleton

**Input**: Design documents from `/specs/003-end-to-end-skeleton/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: REQUIRED for every feature of this project (constitution, "Development Workflow"). In every user story the tests come first: the testing agent writes one acceptance test for each check in the "Acceptance Checks" of spec.md, and the tests MUST fail before any implementation task of that story starts. The coding agent MUST NOT change an acceptance test; a test that is wrong goes back to the testing agent.

**Organization**: Tasks are grouped by user story. Two departures from one phase per story, both from plan.md, "How the work is delivered". The changes to spec 2's code come first, in a phase of their own (Phase 3), because the pipeline writes records that these rules check; their checks AC-024 to AC-031 cover User Stories 1 and 3. User Stories 1 and 2 share one phase (Phase 4), because the example run of AC-002 holds every way a question can end. User Story 4 has its tests and its config in Phase 6; its two paid steps stand last, in "Acceptance and evidence".

**Roles**: Tasks under a "Tests" heading belong to the testing agent, tasks under a "CI/CD" heading to the DevOps agent, and all other tasks to the coding agent, unless a task names another role or a person. The code review agent checks the diff against spec.md and the constitution at the review checkpoint; that check is not a task in this list. A finding of the review is closed before the work goes on, and each fix has its test first: the testing agent writes or corrects the test, a run shows it red, and then the coding agent changes the code. The tick boxes of this list are kept by the orchestrator.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1, US2, US3, US4)
- Exact file paths are in the descriptions

## Path Conventions

Single project: the package in `src/wixqa_rag/`, tests in `tests/`, workflows in `.github/workflows/`, pipeline configs in `evals/configs/`, the run registry in `evals/runs/`. The full tree is in plan.md, "Project Structure". The acceptance tests of this feature are named `tests/acceptance/test_s3_ac_NNN_<words>.py` (research.md, section 16). "contracts/" and "data-model.md" without a path mean the documents of this feature.

## How the tests are run

| Tier | What it runs | Where | How it starts |
|---|---|---|---|
| workspace | The tests without a marker; the tests marked `store` where a PostgreSQL is at hand | The agent's workspace | By the agent: `uv run pytest -m "not store and not provider and not real_data and not paid and not baseline"` |
| `checks` | Also the tests marked `store` | GitHub Actions, with PostgreSQL | By itself, for every push to the pull request |
| `acceptance`, scope `example` | Also the tests marked `provider`, never `paid` or `baseline` | GitHub Actions, with PostgreSQL and the provider key | By hand: the label `acceptance:example` |
| `acceptance`, scope `full` | Also the tests marked `real_data`, never `paid` or `baseline` | The same, with the dataset host | By hand: the label `acceptance:full` |
| `acceptance`, label `acceptance:paid` | The test marked `paid`: AC-032 | GitHub Actions, with PostgreSQL and the provider key | By hand, after the owner's go-ahead for this step |
| `acceptance`, label `run:baseline` | The one command of AC-033 | The same, with the dataset host and the snapshot of `wixqa-001` | By hand, after the owner's go-ahead for this run |

- A run on GitHub Actions is confirmed by its conclusion, the conclusions of its steps and its annotations, read on the page of the run or through the REST API of the repository. A task that confirms a run writes the identifier of the run into its report.
- **Before a label is added**: a label that is added within seconds of a push starts the run on the head before that push. A task that starts a workflow first waits until the head of the pull request on GitHub is the commit that was pushed, compares the two hashes, and only then adds the label. When the run has started, the task confirms that the commit of the run is that head.
- **While a run that can record is in progress, nothing is pushed to the branch**: the run started by `run:baseline` pushes a commit itself (T106 to T108).
- **The owner's go-ahead.** The runs of the scopes `example` and `full` embed the example datasets through the tests of spec 1, a few hundred tokens and less than one cent, and nothing else: one go-ahead of the owner, before T098, covers them. The two paid steps have a go-ahead each: T102, before the three-question check of T103, with a budget of 0.01 US dollar, and T105, before the baseline run of T107, with a budget of 1.00 US dollar. No agent starts either without it.
- **Dates in texts.** A text that names a day on which something ran cites the run, and the day is read from the run: its start time, in UTC, or the owner's local date where the text says so. No day is written from memory.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: The workflows can start the paid steps and record a run; the pull request exists

### CI/CD (DevOps agent)

- [x] T001 [P] Add the markers `paid` and `baseline` to `pyproject.toml`, and deselect both wherever tests are selected in `.github/workflows/checks.yml` and in the scopes `example` and `full` of `.github/workflows/acceptance.yml` (plan.md, "What the DevOps agent builds", point 1; research.md, section 16)
- [x] T002 [P] Add the verdict lines of `run make`, with the word `stopped`, to `.github/scripts/junit_annotations.py` (contracts/cli.md, "Verdict lines"; plan.md, point 2 of the same list)
- [x] T003 [P] Add to `.github/scripts/check-worktree.sh` the switch `--allow-new-run-record`: with it, the files `run.json`, `results.jsonl` and `summary.json` of one new directory `evals/runs/<run id>/` may appear, where the name is a run identifier; any other new or changed file is still reported, and so is a changed file of a record that existed; the usage message and the head of the script name the switch (plan.md, point 6)
- [x] T004 Add to `.github/workflows/acceptance.yml` the label `acceptance:paid`: the job of the scope `example` with the selection `-m "paid"`; the directory `data/runs-provider/` and the output of the test are saved as an artifact; nothing is recorded in the repository (plan.md, point 3)
- [x] T005 Add to `.github/workflows/acceptance.yml` the label `run:baseline` and the job `record-run`: checkout, installation from the lock file, the index `wixqa-001` restored from its snapshot, `dataset fetch`, then the one command of AC-033 as a step whose exit code is kept; by that code the check of the record, the notice with the result lines and the report, the artifact, the commit `chore(evals): record the run <run id> (workflow run <id>)` by a job that runs no code of the repository, never for `main`, and the last step that fails the workflow when the code was 3; nothing recorded after exit code 2, after a failed earlier step or after a failed check of the record; a job limit above 200 minutes; the concurrency group stays (plan.md, points 4, 5 and 7 to 9; research.md, section 15; FR-028; depends on T003)
- [x] T006 Open the pull request from `003-end-to-end-skeleton` to `main` as a draft, with the title `feat(pipeline): the end-to-end skeleton and its baseline run` or one of the same form, and a description that says what exists on that day and ends with `Spec: specs/003-end-to-end-skeleton`, `Closes #14` and `Run: none yet`. Confirm that `checks` runs for it and is green, and report the identifier of the run: the branch holds documents and the changes of T001 to T005 only

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The example data of every later phase, and the frame of the command

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for the foundation (written first by the testing agent) ⚠️

- [x] T007 [P] Create `tests/data/stand-in/embedding.json` and `tests/data/stand-in/generation.json`: the sixteen texts with their vectors and token counts, the nine questions that reach generation with their replies, delays and failures (`hxa-005` is not listed, as data-model.md says), the passage texts taken as `splitting.split` gives them for the six articles of `tests/data/harness/hx.jsonl` (data-model.md, "Stand-in directory" and "Example data", "`tests/data/stand-in/`"; contracts/records.md, "Stand-in directory")
- [x] T008 [P] Create the five configs `tests/data/configs/harness.json`, `harness-budget.json`, `harness-no-index.json`, `harness-other-embedding.json` and `example-provider.json` (data-model.md, "Pipeline config" and "Example data", "`tests/data/configs/`"; contracts/records.md, "Pipeline config")
- [x] T009 [P] Create the data directory `tests/data/harness-one-more-article/`: the files of `tests/data/harness/` with one more row, the article `hx-007`, in the corpus file, and a manifest with the new row count, size and fingerprint under the same dataset name (data-model.md, "Example data", "`tests/data/harness-one-more-article/`")
- [x] T010 [P] Create the registry `tests/data/runs-invalid-003/` with its seven records, each with its own `run_id`, `started_at` and summary; the summary of `20261105T100000Z-example-e` holds the numbers of the table (data-model.md, "Example data", "`tests/data/runs-invalid-003/`"; spec 2's contracts/records.md, as edited for `not_asked`)
- [x] T011 [P] Unit tests in `tests/unit/test_skeleton_example_data.py`, which compute everything themselves and use no code of the package but `splitting.split`: the stand-in vectors give, by cosine similarity, the three nearest passages of each question in the order of the spec's table, with no two of the three equal; every stand-in text of a passage is a passage of `tests/data/harness/`; the five configs have every field of data-model.md, "Pipeline config", and differ from `harness.json` only where their row says; the manifest of `tests/data/harness-one-more-article/` matches its files; in the seven records the fingerprints, the hashes of the answers and the costs hold, and the summary of `example-e` is the one of data-model.md
- [x] T012 [P] Add the verdict lines of `run make`, with `stopped`, to `VERDICT_LINE` in `tests/conftest.py`, and extend `tests/unit/test_command_helper.py` for them: a block ends at `run make: stopped`
- [x] T013 [P] Unit tests in `tests/unit/test_cli_run_make_frame.py`: the group `run` has the command `make` with the options of contracts/cli.md; `index build` has `--stand-in`; `cli.EXIT_CODES["stopped"]` is 3; an unknown option of `run make` and a missing required option end with a `reason:` line, `run make: not carried out` and exit code 2 (contracts/cli.md, "General rules" and "`run make`"; contracts/pipeline.md, "`wixqa_rag.cli`: additions")
- [x] T014 Run the workspace tier and confirm that the tests of T013 fail because the code is missing and that the tests of T011 and T012 pass, since they test the data and the helper; then confirm the same in the run of `checks` for the pull request and report its identifier

**Checkpoint (red)**: The example data exists and agrees with itself, and the tests of the foundation that test code fail

### Implementation of the foundation

- [x] T015 Add to `src/wixqa_rag/cli.py` the command `run make` with its options, the option `--stand-in` of `index build`, and `"stopped": 3` in `EXIT_CODES`; until Phase 4, `run make` and a build with `--stand-in` end as not carried out with the reason that they are not built yet (contracts/cli.md; contracts/pipeline.md, "`wixqa_rag.cli`: additions")
- [x] T016 Run the tests of the foundation and confirm that each passes, with no test changed; the run of `checks` is green

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: The rules that the run check and the numbers learn (spec 2's code)

**Goal**: `metrics.py` and `runs.py` know the sixth status, the incomplete run, the order of the entries and the context of an answered entry. For a complete run nothing that they compute or print changes

**Independent Test**: `run check` passes `example-e` and names it incomplete; it fails each of the five defective records of `tests/data/runs-invalid-003/` with exactly its defect; `run compare` refuses `example-e`; every test of spec 2 passes without a change

### Tests for Phase 3 (REQUIRED - written first by the testing agent) ⚠️

- [x] T017 [P] [US1] Acceptance test for check AC-024 in `tests/acceptance/test_s3_ac_024_run_check_other_order.py`
- [x] T018 [P] [US1] Acceptance test for check AC-025 in `tests/acceptance/test_s3_ac_025_run_check_no_context.py`
- [x] T019 [P] [US1] Acceptance test for check AC-026 in `tests/acceptance/test_s3_ac_026_run_check_registries.py`
- [x] T020 [P] [US3] Acceptance test for check AC-027 in `tests/acceptance/test_s3_ac_027_run_check_incomplete_passes.py`
- [x] T021 [P] [US3] Acceptance test for check AC-028 in `tests/acceptance/test_s3_ac_028_run_check_asked_after_not_asked.py`
- [x] T022 [P] [US3] Acceptance test for check AC-029 in `tests/acceptance/test_s3_ac_029_run_check_not_asked_with_latency.py`
- [x] T023 [P] [US3] Acceptance test for check AC-030 in `tests/acceptance/test_s3_ac_030_run_check_incomplete_baseline.py`
- [x] T024 [P] [US3] Acceptance test for check AC-031 in `tests/acceptance/test_s3_ac_031_run_compare_incomplete.py`
- [x] T025 [P] [US3] Unit tests in `tests/unit/test_metrics_incomplete.py`: `STATUSES` has `not_asked` last; `summarize` of the entries of `example-e` gives the numbers of data-model.md, with six status keys in each breakdown, the cost per question and the latency over the questions asked; `summarize` of the entries of spec 2's `example-a` gives its summary unchanged, with five status keys; a breakdown in which no question was asked has `null` for the cost per question and the latency; `per_question` gives `None` for both lists of a `not_asked` entry (spec 2's contracts/harness.md and data-model.md, as edited; FR-034)
- [x] T026 [P] [US3] Unit tests in `tests/unit/test_run_check_new_rules.py`: each of the differences 17 to 20 on a record built in a temporary registry, with the line of spec 2's contracts/cli.md; for difference 19 each field that a `not_asked` entry must not hold, an entry of another status without a latency, and an entry of another status after a `not_asked` entry; a `no_answer` entry without a context; `RunExamination.asked` and `.incomplete`; every one of the 13 example records of spec 2 gives the differences it gave before (spec 2's data-model.md, "Check of a run record", as edited; FR-023, FR-024, FR-032, FR-033)
- [x] T027 [P] [US3] Unit tests in `tests/unit/test_run_commands_incomplete.py`: the lines that `run report`, `run check --run` and `run check` of a registry print for an incomplete run, and that they do not print them for a complete one; the refusal of `run compare` with its reason, in either position of the incomplete run (spec 2's contracts/cli.md, as edited; FR-032, FR-034)
- [x] T028 Run the tests of Phase 3 in the workspace and confirm that each fails because the behaviour is missing, and that every test of specs 1 and 2 still passes; then confirm the same in the run of `checks` and report its identifier

**Checkpoint (red)**: Every test of Phase 3 exists and fails. No implementation task of this phase starts before this point

### Implementation for Phase 3

- [x] T029 [US3] Change `src/wixqa_rag/metrics.py`: `STATUSES` with `not_asked`, `NOT_ASKED`, `asked`, and in `summarize` the sixth status key for an incomplete run only, the cost per question and the latency over the entries that were asked (spec 2's contracts/harness.md, "`wixqa_rag.metrics`", as edited; spec 2's data-model.md, "Summary" and "The numbers, defined": `status`, `cost_usd`, `latency_seconds`, "the questions asked")
- [x] T030 [US3] Change the check of an entry and of a record in `src/wixqa_rag/runs.py`: `latency_seconds` may be `null` exactly for `not_asked`; the differences 17, 18 and 19; `RunExamination.asked` and `.incomplete`; the summary of an incomplete run is compared as that of any run (spec 2's data-model.md, "Results": `status`, `latency_seconds`, rules 1, 5 and 6, and "Check of a run record"; depends on T029)
- [x] T031 [US3] Add difference 20 to the check of an experiment and the refusal of an incomplete run to `compare` in `src/wixqa_rag/runs.py` (spec 2's data-model.md, "Check of a run record" and "Pairwise comparison"; FR-032; depends on T030)
- [x] T032 [US3] Add to `check` and `report` in `src/wixqa_rag/runs.py` the lines of an incomplete run: `incomplete run: <m> of <n> questions asked`, the sixth count of the `status,` lines, `<m> questions asked` in the cost and latency lines, and `incomplete runs: <n>` of the registry check when it is not zero (spec 2's contracts/cli.md, as edited; FR-034; depends on T030)
- [x] T033 Run the tests of Phase 3 in the workspace, and `checks` for the pull request, and confirm that each passes, with no test changed, and that every test of specs 1 and 2 passes unchanged: no number of an acceptance check of spec 2 moved (SC-006)

**Checkpoint (green)**: AC-024 to AC-031 pass. The run check is the one that a record of this feature has to pass

---

## Phase 4: User Story 1 - Answer the questions of a question set and record the run (Priority: P1) 🎯 MVP, and User Story 2 - Every way a question can end is recorded apart, and nothing waits without a limit (Priority: P2)

**Goal**: `run make` with stand-ins makes a run on the example question set and writes a record that passes the run check; every one of the five statuses of an asked question has its cause; no wait on a provider or on the store is without a limit

**Independent Test**: The commands of AC-001 to AC-015, AC-022 and AC-023, without a provider key

### Tests for User Stories 1 and 2 (REQUIRED - written first by the testing agent) ⚠️

- [x] T034 [P] [US1] Acceptance test for check AC-001 in `tests/acceptance/test_s3_ac_001_index_build_stand_in.py` (marker `store`)
- [x] T035 [P] [US1] Acceptance test for check AC-002 in `tests/acceptance/test_s3_ac_002_run_make_example.py` (marker `store`)
- [x] T036 [P] [US1] Acceptance test for check AC-003 in `tests/acceptance/test_s3_ac_003_run_check_made_run.py` (marker `store`)
- [x] T037 [P] [US1] Acceptance test for check AC-004 in `tests/acceptance/test_s3_ac_004_run_report_lists.py` (marker `store`)
- [x] T038 [P] [US1] Acceptance test for check AC-005 in `tests/acceptance/test_s3_ac_005_run_report_cost.py` (marker `store`)
- [x] T039 [P] [US2] Acceptance test for check AC-006 in `tests/acceptance/test_s3_ac_006_run_report_per_question.py` (marker `store`)
- [x] T040 [P] [US1] Acceptance test for check AC-007 in `tests/acceptance/test_s3_ac_007_entry_answered.py` (marker `store`); the similarities are compared with a tolerance (contracts/records.md, "`results.jsonl`")
- [x] T041 [P] [US2] Acceptance test for check AC-008 in `tests/acceptance/test_s3_ac_008_entries_by_status.py` (marker `store`)
- [x] T042 [P] [US1] Acceptance test for check AC-009 in `tests/acceptance/test_s3_ac_009_two_runs_compared.py` (marker `store`)
- [x] T043 [P] [US1] Acceptance test for check AC-010 in `tests/acceptance/test_s3_ac_010_run_make_held_out.py` (marker `store`)
- [x] T044 [P] [US1] Acceptance test for check AC-011 in `tests/acceptance/test_s3_ac_011_run_make_no_index.py` (marker `store`)
- [x] T045 [P] [US1] Acceptance test for check AC-012 in `tests/acceptance/test_s3_ac_012_run_make_audit_failed.py` (marker `store`)
- [x] T046 [P] [US1] Acceptance test for check AC-013 in `tests/acceptance/test_s3_ac_013_run_make_other_embedding.py` (marker `store`)
- [x] T047 [P] [US1] Acceptance test for check AC-014 in `tests/acceptance/test_s3_ac_014_stand_ins_not_in_registry.py`
- [x] T048 [P] [US1] Acceptance test for check AC-015 in `tests/acceptance/test_s3_ac_015_index_build_stand_in_pinned.py`
- [x] T049 [P] [US2] Acceptance test for check AC-022 in `tests/acceptance/test_s3_ac_022_audit_store_silent.py`
- [x] T050 [P] [US2] Acceptance test for check AC-023 in `tests/acceptance/test_s3_ac_023_run_make_store_silent.py`
- [x] T051 [P] [US2] Unit tests in `tests/unit/test_providers_classify.py`: every row of the table of research.md, section 5, with errors of the `openai` library built in the test: temporary, about the run, for good; an incomplete reply for `max_output_tokens` with text and without, and for `content_filter`; `reason` never holds the text of the library's error or a value of a setting (contracts/pipeline.md, "`wixqa_rag.providers`", rules 4 and 5; FR-007, FR-008, FR-030)
- [x] T052 [P] [US1] Unit tests in `tests/unit/test_providers_openai.py`, with a client double in place of the library's client: `OpenAIQuestionEmbedder.embed` sends one request with the model and the text and returns the vector, `usage.prompt_tokens` and the reported model; `OpenAIGenerator.generate` sends the instructions, one message, `reasoning.effort`, `max_output_tokens`, `prompt_cache_options` with the mode `explicit`, `service_tier`, no temperature and no seed, and returns the text, the two token counts, the model, the tier and the three detail counts; the client is made with no retries of the library and with `time_left` as its timeout; the key is read at the first call only (contracts/pipeline.md, rules 1 to 3; research.md, sections 1, 2, 4 and 6; FR-005)
- [x] T053 [P] [US1] Unit tests in `tests/unit/test_standin.py`: `standin.read` of `tests/data/stand-in/`; a prescribed vector and reply; a text without a prescription fails for good with the reason of data-model.md; `fails` in both kinds; a delay longer than `time_left` waits `time_left` and raises `TemporaryFailure`, with a clock of the test; `index_embedder` has the attributes of `embedding.Embedder` and raises for a text it does not know; a directory or a file of the wrong form raises `StandInError` that names the file; no network and no key (contracts/pipeline.md, "`wixqa_rag.standin`"; data-model.md, "Stand-in directory": every field of both tables)
- [x] T054 [P] [US1] Unit tests in `tests/unit/test_pipelineconfig.py`: `baseline-001` as contracts/records.md gives it and the five example configs read; for every field of data-model.md, "Pipeline config", a config without it and one with a value outside its rule raise `NotSound` whose reason names the field; a model without a price; a further field; a file that is not one JSON object raises `ConfigError` (contracts/pipeline.md, "`wixqa_rag.pipelineconfig`"; FR-002, FR-012 steps 3 and 4)
- [x] T055 [P] [US1] Unit tests in `tests/unit/test_pipeline_layout.py`: the bytes of `compose_context` for three passages, for one and for none, and of `compose_message`; `status_of` for the sentence alone, with white space around it, and inside other text; `sources_of` with two passages of one article (data-model.md, "The layout `passages-question-v1`"; contracts/pipeline.md, "`wixqa_rag.pipeline`"; FR-004 to FR-006)
- [x] T056 [P] [US2] Unit tests in `tests/unit/test_pipeline_answer.py`, with doubles for the embedder, the generator, the search, the wait and the clock: one test for every row of the table "How a question ends" of data-model.md, with the status, the fields of the entry that data-model.md, "An entry of `results.jsonl`", lists for it, the number of model calls and the `Call` values; the wait of the config between two attempts; no further attempt when the calls reach `max_calls` or the time is over; a reply after the time limit is discarded; `RunFailure` is raised and nothing else; an answered question makes exactly one embedding call, one search and one generation call (contracts/pipeline.md; FR-001, FR-007 to FR-010)
- [x] T057 [P] [US1] Unit tests in `tests/unit/test_bounds.py`: the four functions of `bounds` with numbers computed by hand, the two columns of the table of research.md, section 7, and the bounds of `harness-budget.json` among them: 0, 0.003 and 0.009 (contracts/pipeline.md, "`wixqa_rag.bounds`"; data-model.md, "The bounds")
- [x] T058 [P] [US1] Unit tests in `tests/unit/test_making_steps.py`, in a temporary repository root with doubles for the audit and the store: each of the steps 1 to 10 of data-model.md, "The steps before a run", fails with every earlier step holding, and gives its verdict, its reason line and exit code 2; every missing setting is named; the refusal when the code differs from its commit and when the run identifier exists, each in a temporary Git checkout; after each, the runs directory holds what it held and no model was called (FR-012, FR-014, FR-025, FR-030)
- [x] T059 [P] [US1] Unit tests in `tests/unit/test_making_record.py`: the three files are written next to the runs directory and appear in it by one rename; `run.json` has the fields of contracts/records.md with the config of the file without `name`; `results.jsonl` is in the order of the set; `summary.json` is the document of `runs.summary_document`; a record that fails its check goes to `data/rejected-runs/<run id>/` with `differences.txt`, the command ends as not carried out, and the registry holds what it held; `Budget.count` for a call with tokens, without tokens, and above its bound; a `RunFailure` in the middle of a run ends it as not carried out with no record and prints what was spent (contracts/pipeline.md, "`wixqa_rag.making`"; data-model.md, "The budget of a run", rules 2 and 3, and "`run.json`": `pipeline_config`, `budget_usd`, `spent_usd`, `calls_at_bound`, `calls_above_bound`, `bound_of_a_question_usd`, `replies_off_price`, `stand_ins`; FR-011, FR-013, FR-015, FR-021, FR-029)
- [x] T060 [P] [US1] Integration tests in `tests/integration/test_store_search.py` (marker `store`): `store.search` on an index built with the stand-in embedder returns the nearest passages in order with one minus the cosine distance; passages of equal distance come in the order of article id and passage number; an index with fewer passages than k returns all; `longest_passage_bytes`; a statement that runs longer than its limit raises `Unreachable` with the message that names the seconds (contracts/pipeline.md, "`wixqa_rag.store`: additions and changes"; research.md, sections 10 and 11; FR-003, FR-022)
- [x] T061 [P] [US1] Integration tests in `tests/integration/test_index_build_stand_in.py` (marker `store`): a build with the stand-in embedder writes six passages with the prescribed vectors and a build record that names the stand-in's model, size and price; a build without `--stand-in` is unchanged (spec 1's contracts/cli.md, as edited; FR-025)
- [x] T062 Run the tests of User Stories 1 and 2 and confirm that each fails because the behaviour is missing: the workspace tier for the tests without a marker; then `checks` for the tests marked `store`, and report the identifier of the run

**Checkpoint (red)**: Every test of User Stories 1 and 2 exists and fails. No implementation task of these stories starts before this point

### Implementation for User Stories 1 and 2

- [x] T063 [P] [US1] Create `src/wixqa_rag/providers.py`: the two reply values, the three exceptions, the two protocols and `classify` (contracts/pipeline.md, "`wixqa_rag.providers`"; research.md, section 5)
- [x] T064 [US1] Add `OpenAIQuestionEmbedder` and `OpenAIGenerator` to `src/wixqa_rag/providers.py`, with the request of research.md, sections 1, 2, 4 and 6 (contracts/pipeline.md, rules 1 to 5; data-model.md, "Pipeline config": `generation.reasoning_effort`, `generation.max_output_tokens`, `generation.temperature`, `generation.prompt_cache`, `generation.service_tier`; depends on T063)
- [x] T065 [P] [US1] Create `src/wixqa_rag/standin.py`: `StandInError`, `read` and `StandIns` with the three stand-ins (contracts/pipeline.md, "`wixqa_rag.standin`"; data-model.md, "Stand-in directory": of `embedding.json` the fields `model`, `dimensions`, `price_usd_per_million_tokens`, `texts[].text`, `texts[].vector`, `texts[].tokens` and `texts[].fails`; of `generation.json` the fields `model`, `questions[].question`, `questions[].text`, `questions[].input_tokens`, `questions[].output_tokens`, `questions[].cut_off`, `questions[].delay_seconds` and `questions[].fails`; and the rules under the two tables; FR-025; depends on T063)
- [x] T066 [US1] Wire `--stand-in` of `index build` in `src/wixqa_rag/cli.py` and add to `src/wixqa_rag/index.py` the refusal of stand-ins without `--data-dir`, before the data directory is looked at (spec 1's contracts/cli.md, as edited; FR-025; depends on T065)
- [x] T067 [P] [US1] Create `src/wixqa_rag/pipelineconfig.py`: `ConfigError`, `NotSound`, `PipelineConfig` and `read` (contracts/pipeline.md, "`wixqa_rag.pipelineconfig`"; data-model.md, "Pipeline config": `name`, `index`, `models.embedding`, `models.generation`, `prompts.instructions`, `prompts.layout`, `prompts.no_answer`, `retrieval.similarity`, `retrieval.search`, `retrieval.top_k`, `reranking.enabled`, `context.passages`, `context.passage_text`, `generation.reasoning_effort`, `generation.max_output_tokens`, `generation.temperature`, `generation.prompt_cache`, `generation.service_tier`, `limits.timeout_seconds`, `limits.max_calls`, `limits.retry_wait_seconds`, `seeds`, `concurrency` and `prices[]`, each with the rule of its row, and rules 1 to 3; FR-002)
- [x] T068 [P] [US1] Create `src/wixqa_rag/bounds.py` (contracts/pipeline.md, "`wixqa_rag.bounds`"; data-model.md, "The bounds")
- [x] T069 [US2] Change `connect` in `src/wixqa_rag/store.py` to the two time limits and the two messages of `Unreachable`, and add `search` and `longest_passage_bytes` (contracts/pipeline.md, "`wixqa_rag.store`: additions and changes"; research.md, sections 10 and 11; FR-003, FR-022)
- [x] T070 [P] [US1] Create `src/wixqa_rag/pipeline.py` with `LAYOUT`, `Passage`, `compose_context`, `compose_message`, `status_of` and `sources_of` (contracts/pipeline.md, "`wixqa_rag.pipeline`"; data-model.md, "The layout `passages-question-v1`")
- [x] T071 [US2] Add `Call`, `Outcome`, `Settings`, `answer` and `timed_out_entry` to `src/wixqa_rag/pipeline.py`: every way out of the table, the attempts with their wait, the time left of each call, and the entry for each status (data-model.md, "How a question ends" and "An entry of `results.jsonl`": `retrieved`, `sources`, `model_reported`, `answer_cut_off`, `model_calls`, `reason`, `generation_usage`, and in the table by status also `retrieved_list`, `generation_list`, `context`, `answer`, `answer_sha256`, `tokens` and `latency_seconds`; contracts/pipeline.md, rules 1 to 3; FR-001, FR-004, FR-006 to FR-010; depends on T063, T070)
- [x] T072 [US1] Create `src/wixqa_rag/making.py` with the steps 1 to 10 before a run and their reasons and verdicts (data-model.md, "The steps before a run"; contracts/cli.md, "`run make`"; FR-012, FR-014, FR-025; depends on T065, T067, T069)
- [x] T073 [US1] Add to `src/wixqa_rag/making.py` the bounds of the run, `Budget` with its counting, the loop over the questions with one thread per question awaited for the time limit, and the cost of each entry (data-model.md, "The bounds" and "The budget of a run", rules 2 and 3; research.md, sections 7 and 9; contracts/pipeline.md, "How `making.command` records a run", steps 4 and 5; data-model.md, "An entry of `results.jsonl`": `cost_usd`; FR-011, FR-016, FR-021; depends on T068, T071, T072)
- [x] T074 [US1] Add to `src/wixqa_rag/making.py` the writing of the record next to the registry, its check, the rename or the move to `data/rejected-runs/`, the result lines and the verdict `done`; wire `run make` in `src/wixqa_rag/cli.py` (data-model.md, "`run.json`": `pipeline_config`, `budget_usd`, `spent_usd`, `calls_at_bound`, `calls_above_bound`, `bound_of_a_question_usd`, `replies_off_price`, `stand_ins`; contracts/records.md, "Run record"; contracts/cli.md, the output of a complete run and the table of situations; research.md, section 13; FR-013, FR-015, FR-017, FR-029; depends on T073)
- [x] T075 Run the tests of User Stories 1 and 2 in the workspace, and `checks` for the pull request, and confirm that each passes, with no test changed: AC-001 to AC-015, AC-022 and AC-023 among them; every test of specs 1 and 2 passes

**Checkpoint (green)**: `run make` with stand-ins makes a complete run on the example data, and its record passes the run check

---

## Phase 5: User Story 3 - A run never spends more than its budget (Priority: P3)

**Goal**: A run that would spend more than its budget stops before the question, writes its record with `not_asked` for the rest, and ends with `stopped` and exit code 3

**Independent Test**: The commands of AC-017 to AC-021

### Tests for User Story 3 (REQUIRED - written first by the testing agent) ⚠️

> **Order changed on 2026-11-29.** The stop at the budget (T083, T084) was built with Phase 4, because tests of Phase 4 (the record of a run and step 11) already needed it. The tests of this phase were then written from the documents, without reading the code, and they pass at once: no red run of `checks` exists for them (T082). In its place the testing agent ran the unit tests of T081 with the stop switched off by a probe kept outside the repository: 19 of the 34 failed and 15 passed, the 15 being the complete runs and the refusals of steps 2 and 11.

- [x] T076 [P] [US3] Acceptance test for check AC-017 in `tests/acceptance/test_s3_ac_017_run_make_stops_at_budget.py` (marker `store`)
- [x] T077 [P] [US3] Acceptance test for check AC-018 in `tests/acceptance/test_s3_ac_018_run_make_budget_enough.py` (marker `store`)
- [x] T078 [P] [US3] Acceptance test for check AC-019 in `tests/acceptance/test_s3_ac_019_budget_above_limit.py`
- [x] T079 [P] [US3] Acceptance test for check AC-020 in `tests/acceptance/test_s3_ac_020_budget_below_one_question.py` (marker `store`)
- [x] T080 [P] [US3] Acceptance test for check AC-021 in `tests/acceptance/test_s3_ac_021_run_report_incomplete_run.py` (marker `store`)
- [x] T081 [P] [US3] Unit tests in `tests/unit/test_making_budget.py`, with a pipeline double: the run stops before the first question whose bound does not fit, with the numbers of the spec's example (0.012: three asked, five not asked, 0.004 spent; 0.05: complete, 0.01755 spent, five calls at their bound); the `not_asked` entries as contracts/records.md gives them; the pipeline is not called for them; step 11 refuses a budget below the bound of one question and step 2 a budget above 1.00, in this order of FR-012; the verdict `stopped`, its reason line and exit code 3; `spent_usd` is never below the total cost of the summary (data-model.md, "The budget of a run", rule 1; FR-018 to FR-021, FR-029)
- [x] T082 Run the tests of User Story 3 in the workspace and confirm that each fails because the behaviour is missing; then confirm the same in the run of `checks` and report its identifier
  *Done otherwise, as the owner accepted on 2026-11-29 after the code review:* no red run of `checks` exists for these tests, because the stop at the budget was built before them (note above). In its place, the behaviour was switched off by hand in copies outside the repository, and the tests caught it: the testing agent switched the stop off (19 of the 34 unit tests of T081 failed); the code review agent made four faults — the stop switched off, calls at their bound not added to what was spent (AC-018 failed on `spent_usd: 0.01755000`), step 11 switched off, `<` in place of `<=` at the budget's edge (the tests with the budgets 0.009, 0.01 and 0.011 failed). The constitution's rule is met in its purpose, that each test can fail, and not in its form for this phase.

**Checkpoint (red)**: Every test of User Story 3 exists and fails. No implementation task of this story starts before this point

### Implementation for User Story 3

- [x] T083 [US3] Add step 11 to the steps before a run in `src/wixqa_rag/making.py` (data-model.md, "The steps before a run", step 11; FR-018)
- [x] T084 [US3] Add to `src/wixqa_rag/making.py` the comparison before each question, the `not_asked` entries for the question at which the run stops and every later one, the lines `questions asked:` and `questions not asked:`, the reason line of a stop, and the verdict `stopped` with exit code 3 (data-model.md, "The budget of a run", rule 1, and "An entry of `results.jsonl`", the column `not_asked`; contracts/cli.md, the output of a run that stopped; FR-019, FR-020, FR-029; depends on T083)
- [x] T085 Run the tests of User Story 3 in the workspace, and `checks` for the pull request, and confirm that each passes, with no test changed; AC-001 to AC-031 pass, apart from AC-016

**Checkpoint (green)**: Stories 1 to 3 work on the example data

---

## Phase 6: User Story 4 - The baseline (Priority: P4): its config and its tests

**Goal**: The config of the baseline is in the repository, and the three checks of the story are written. The paid steps themselves are the last tasks of this list

**Independent Test**: The command of AC-016: without a key, `run make` with `baseline-001` ends as not carried out at the settings and writes nothing

### Tests for User Story 4 (REQUIRED - written first by the testing agent) ⚠️

- [x] T086 [P] [US4] Acceptance test for check AC-016 in `tests/acceptance/test_s3_ac_016_run_make_without_key.py`
- [x] T087 [P] [US1] Acceptance test for check AC-032 in `tests/acceptance/test_s3_ac_032_run_make_real_providers.py` (markers `store`, `provider` and `paid`); the test also leaves the output of the run and `data/runs-provider/` in place for the artifact
- [x] T088 [P] [US4] Acceptance test for check AC-034 in `tests/acceptance/test_s3_ac_034_baseline_record.py` (marker `baseline`): it reads `spent_usd`, `budget_usd` and the cost line as the check says, that the registry holds no run on a held-out set and no incomplete run, and that the directory of the run holds the three files and no other (FR-026, FR-027, FR-031, SC-008, SC-010). AC-033 has no test of its own: it is the step of the workflow of T005, made once (spec.md, AC-033), and T107 confirms its output line by line **Note of 2026-11-29**: AC-034 was corrected on that day (spec.md, "Clarifications", the fourth point after the approval), and this test is to be changed to the corrected check. It then types the corrected command; finds the run by the line of `PROJECT.md` and not by the pattern `*-baseline`; asserts that exactly one such line stands under "Decided" in the form of FR-026; asserts the lines of `run check --run`; no longer asserts that the registry holds no incomplete run or that the directory of the run holds no other file; asserts that the three files hold the fields of contracts/records.md, "Run record", and no other. The registry still holds no run on a held-out set. Run by name before the acceptance is recorded, it fails because `PROJECT.md` names no baseline: the command ends with exit code 1 and prints nothing
- [x] T089 [P] [US4] Unit test in `tests/unit/test_baseline_config.py`: `evals/configs/baseline-001.json` is, byte for byte, the document of contracts/records.md, "Pipeline config"; its instructions are the text of FR-005 of spec.md; `tests/data/configs/example-provider.json` differs from it in `name` and `index` only
- [x] T090 Run the tests of User Story 4 in the workspace and confirm that T086 and T089 fail because the config does not exist, and that T087 and T088, run by name, fail: the first for the missing key, the second because the registry holds no run. No run of `acceptance` is started for this

**Checkpoint (red)**: Every test of User Story 4 exists and fails

### Implementation for User Story 4

- [x] T091 [US4] Create `evals/configs/baseline-001.json` as contracts/records.md, "Pipeline config", gives it (data-model.md, "Pipeline config": the column `baseline-001`; FR-002)
- [x] T092 Run T086 and T089 in the workspace, and `checks` for the pull request, and confirm that both pass, with no test changed. T087 and T088 stay red until T103 and T111

**Checkpoint (green)**: AC-001 to AC-031 pass in `checks`. The two paid checks wait for the review and the owner

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: The texts, the review, and the acceptance of the feature with its one recorded run

### Texts

- [x] T093 [P] Update `README.md`: the status line, true to that day (the pipeline and `run make` exist; no run exists yet); the commands of this feature; the row for `evals/configs/`; a pointer to `specs/003-end-to-end-skeleton/quickstart.md`
- [x] T094 [P] Update `evals/README.md`: a row for `configs/`; in the row for `runs/` the fields that a run record gained and the statement "There is no run yet", which stays until T112; the sentence on file formats names contracts/records.md of this feature
- [x] T095 [P] Update `.env.example`: `DATABASE_URL` and `OPENAI_API_KEY` are also read by `run make`, the second only without `--stand-in`
- [x] T096 Run part A of `specs/003-end-to-end-skeleton/quickstart.md` in a workspace with a PostgreSQL, step by step, and confirm each expected outcome; correct in quickstart.md what does not match the commands as built, and update its sentence on what has run, with the identifier of the `checks` run of T092 and the day read from that run

**Checkpoint (review)**: Before T097 starts, the code review agent has checked the whole diff of the pull request against spec.md, the constitution in version 1.3.0 and the edited documents of specs 1 and 2, the workflow changes of T001 to T005 included. Every finding is closed, each fix with its test first, and `checks` is green on the head. No paid step starts before this point

### Acceptance and evidence (REQUIRED - last)

- [x] T097 Confirm that `checks` is green on the head of the pull request and report the identifier of the run; wait until the head on GitHub is the local head and compare the two hashes
- [x] T098 After the owner's go-ahead for the runs of the scopes `example` and `full`: add the label `acceptance:example`, confirm that the commit of the run is the head of T097 and that the run is green: every test of the feature but those marked `real_data`, `paid` and `baseline`, and every test of specs 1 and 2 of that scope
- [x] T099 Add the label `acceptance:full` on the same head and confirm that the run is green, that the index `wixqa-001` was restored and nothing was embedded for it, and that the run added no commit: this feature has no test marked `real_data`, and the tests of specs 1 and 2 pass with the changed `store.connect`, `metrics.py` and `runs.py`
- [ ] T100 Run every check AC-001 to AC-031 of the "Acceptance Checks" of spec.md exactly as written, in a workspace with a PostgreSQL or by reading the runs of T097 and T098, and confirm the observable result of each; report every check with its outcome, and none as passed that was not run
- [x] T101 (a person) Open the provider's pricing page, read on its Standard tab the prices of `gpt-6-luna` and `text-embedding-3-small`, and report them with the day. If they differ from `evals/configs/baseline-001.json`, the testing agent first changes T089 and the document of contracts/records.md is corrected by the spec agent, then the coding agent corrects `evals/configs/baseline-001.json` and `tests/data/configs/example-provider.json`, and `checks` is green again before T102 (research.md, section 3 and "Not checked"; quickstart.md, part B)
  *Done on 2026-11-30 (the owner's local date):* the owner read the Standard tab of https://developers.openai.com/api/docs/pricing and reported `gpt-6-luna` at 0.10 US dollar per million input tokens and 0.50 per million output tokens, as `evals/configs/baseline-001.json` states; no test and no config changed. `text-embedding-3-small` does not appear on that tab; the config keeps 0.02 per million tokens from the model's own page (research.md, section 4), unconfirmed by the pricing page.
- [x] T102 Ask the owner for the go-ahead for the three-question check with the real providers: what it does, its budget of 0.01 US dollar, and that it is the first request of this pipeline to the provider. Do not go on without it
  *Done on 2026-11-30:* the owner's go-ahead ("переходим к запуску", after the price check).
- [x] T103 Wait until the head on GitHub is the local head and compare the two hashes; add the label `acceptance:paid`; confirm that the commit of the run is that head, and report the identifier of the run and the outcome of AC-032
  *Done:* the head on GitHub was the local head, 0db6e7f, and run 46317986894 of `acceptance` with the scope `paid` ran on it and passed; AC-032 passed.
- [x] T104 Read the output and the three entries of the run of T103 from its artifact and report them as they are: `calls above their bound`, `replies off price`, the reasoning tokens, the reported model name, the service tier, and the input and output tokens of each question. If a question ended as `error`, or one of the two counts is not 0, stop: tell the owner what was found and change nothing by a guess (plan.md, "How the work is delivered", step 9; research.md, "Not checked")
  *Done in part:* the artifact could not be downloaded in the agents' workspaces (the storage host of GitHub's artifacts is not reachable from them), so the output was read from the job's log. As printed: `status, all questions: 3 questions, answered 3`, `answers cut off: 0`, `calls counted at their bound: 0`, `calls above their bound: 0`, `replies off price: 0`, `bound of an embedding call: 0.00000258`, `bound of a generation call: 0.00075420`, `bound of a question: 0.00226518`, `budget_usd: 0.01000000`, `spent_usd: 0.00026068`, `record check: passed`; the build of the example index cost `0.00000586`. The reasoning tokens, the reported model name and the service tier of each entry are in `results.jsonl` of the artifact and were not read; `replies off price: 0` says that no reply reported cached tokens or another tier than the one requested.
- [x] T105 Ask the owner for the go-ahead for the baseline run: the config `baseline-001` on `golden-001`, its budget of 1.00 US dollar, the estimate of research.md, section 8, named as an estimate, and the token counts of T104 next to it. Do not go on without it
  *Done on 2026-11-30:* the owner's go-ahead ("Да") for the baseline run, given after the result of the three-question check and the estimate of research.md, section 8 (0.06 to 0.16 US dollar), named as an estimate.
- [x] T106 Confirm that nothing is left to push: the local head is the head on GitHub, the two hashes compared, `checks` green on it, and `evals/runs/` holds nothing but the records of earlier attempts, each named (none at the first attempt). From this task until T108 nothing is pushed to the branch
  *Done:* the local head and the head on GitHub were 9fdbb45; run 46318196114 of `checks` passed on it; `evals/runs/` held nothing but `.gitkeep` (first attempt).
- [x] T107 Add the label `run:baseline`; confirm that the commit of the run is the head of T106; when the run has ended, report its identifier, the exit code of the step that made the run, and every result line of AC-033 as printed: the question set, the 200 questions, the index, the outcome of the audit, the three bounds, the `status,` line, `spent_usd`, the record check and the verdict
  *Done:* workflow run 46318578972 made the run `20261129T223523Z-baseline` on commit 9fdbb45; the command ended with exit code 0 and `run make: done`. As printed: `questions: 200`, `index: wixqa-001`, `audit outcome: passed`, bounds 0.00000546 (embedding), 0.00175660 (generation), 0.00527526 (question); `status, all questions: 200 questions, answered 167, no_answer 33, error 0, timeout 0, call_limit 0`; `questions not asked: 0`; `answers cut off: 0`; `calls counted at their bound: 0`; `calls above their bound: 0`; `replies off price: 0`; `budget_usd: 1.00000000`; `spent_usd: 0.03684222`; `record check: passed`.
- [x] T108 Confirm what the job `record-run` did: after exit code 0 or 3, one commit that adds exactly `evals/runs/<run id>/run.json`, `results.jsonl` and `summary.json` and changes no file of an earlier record; after exit code 2, no commit. Pull the branch. If the record is not on the branch although the run was made, add it by hand from the artifact and say so
  *Done:* the job `record-run` made one commit, e4d69d3 by `github-actions[bot]`, that adds exactly the three files of `evals/runs/20261129T223523Z-baseline/` and changes nothing else; the branch was pulled after it.
- [x] T109 Record an evaluation run in `evals/runs/` and compare it pairwise with the previous run, if one exists: the run is the one of T107; no earlier run exists, so nothing is compared. On the branch with the record, run `python -m wixqa_rag run check`, `python -m wixqa_rag run check --run <run id>` and `python -m wixqa_rag run report --run <run id>` and report every line as printed, a line `incomplete runs:` of an earlier attempt among them, with the retrieval metrics in the three breakdowns, the status counts, the cost and the latency. They are the first numbers of the study and are reported without a judgement
  *Done:* on e4d69d3 `run check` printed `runs: 1`, `failed runs: 0`, `runs on golden sets: 1`, `runs on held-out sets: 0`, `run check: passed`. No earlier run exists, so nothing is compared. From `results.jsonl`: every entry reports the model `gpt-6-luna`, the service tier `default`, 0 reasoning tokens, 0 cached and 0 cache-write tokens, 2 model calls; generation input 654 to 2,285 tokens (mean 1,432.7), output 8 to 262 (mean 81.2).
- [x] T110 Ask the owner whether the run of T107 is the baseline (FR-026). If the run is incomplete or the owner does not accept it: the record stays, `PROJECT.md` is not changed, the work returns to T105 for a new run with a new name, and this is said in the report. If the owner accepts it: the spec agent prepares the change of `PROJECT.md` that records the acceptance, for the owner's approval in this pull request: one new line in the list under "Decided", of exactly the form `` - Baseline run: `<run id>`, accepted by the owner on <YYYY-MM-DD>. `` (spec.md, FR-026; data-model.md, "The record of the baseline in `PROJECT.md`"), with the identifier of T107 and the owner's local date of the acceptance. Until this line is on the branch, AC-034 is red and T111 does not start
  *Done on 2026-11-30:* the owner accepted the run `20261129T223523Z-baseline` as the baseline ("Сохраняем этот замер как базовый"); `PROJECT.md` holds the line of FR-026 under "Decided". The test of AC-034 passed in a workspace on that line (4 passed).
- [x] T111 (DevOps agent) After the line of T110 is on the branch and the test of T088 has been changed to the corrected check: remove the deselection of the marker `baseline` from `.github/workflows/checks.yml` and from the scopes of `.github/workflows/acceptance.yml`, in a commit of its own; confirm that AC-034 passes in the run of `checks` for that commit, for the run that `PROJECT.md` names, and report the identifier of that run of `checks` (plan.md, "What the DevOps agent builds", point 10)
  *Done:* commit cba9c6f; run 46319811972 of `checks` on 64ecbb4 passed with 3049 tests, 4 more than before, the tests of AC-034 on the run `20261129T223523Z-baseline`.
- [x] T112 Update the texts to what the repository now contains: the status line of `README.md`, the row for `runs/` in `evals/README.md`, and the sentence on what has run in `specs/003-end-to-end-skeleton/quickstart.md`, each with the run identifier of the baseline; every day in these texts is read from the run it cites. Update the status line of issue #14
- [ ] T113 Rewrite the description of the pull request to what was built and found: the command, the config of the baseline, the numbers of T109 as they are, what the three-question check showed, the changes to the documents and the code of specs 1 and 2, and what was not done; it ends with `Spec: specs/003-end-to-end-skeleton`, `Closes #14`, `Run: <run id of the baseline>` and `Compared-With: none`. Mark the pull request as ready for review. Tell the owner: merge by squash with the title and the description of the pull request as the commit message

> **NOTE: The run's identifier goes into the pull request (`Run:` and `Compared-With:`). No earlier run exists, so the baseline is compared with none**

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T005 depends on T003
- **Foundational (Phase 2)**: After Setup. Blocks every later phase: it holds the example data
- **Phase 3 (spec 2's code)**: After Phase 2. Blocks Phases 4 and 5: the record that `run make` writes is checked by these rules
- **Phase 4 (User Stories 1 and 2)**: After Phase 3
- **Phase 5 (User Story 3)**: After Phase 4: it stops the loop that Phase 4 builds
- **Phase 6 (User Story 4, config and tests)**: After Phase 4 for T091 and T092; its tests can be written with those of Phase 4
- **Phase 7**: The texts after Phase 6; the review after the texts; T097 to T100 after the review; the paid steps T101 to T109 in their order, each after the one before; T110 to T113 after the owner's word

### User Story Dependencies

- **User Stories 1 and 2 (P1, P2)**: one phase; need the rules of Phase 3
- **User Story 3 (P3)**: needs the loop and the budget's counting of User Story 1
- **User Story 4 (P4)**: needs Stories 1 to 3, the review and the owner's two go-aheads

### Within Each Phase

- Tests are written and fail before implementation
- `providers.py` before `standin.py` and `pipeline.answer`; `pipelineconfig.py`, `bounds.py` and `store.search` before `making.py`; the steps before the loop; the loop before the record
- A phase is complete before the next one starts

### Parallel Opportunities

- T001 to T003; T007 to T013; T017 to T027; T034 to T061; T076 to T081; T086 to T089; T093 to T095
- In the implementation of Phase 4: T063, T067, T068 and T070 touch four different new files
- Phases are not worked on side by side: each builds on the one before

---

## Parallel Example: Phase 4

```bash
# The acceptance tests of User Stories 1 and 2, each in a file of its own:
Task: "Acceptance test for check AC-002 in tests/acceptance/test_s3_ac_002_run_make_example.py"
Task: "Acceptance test for check AC-008 in tests/acceptance/test_s3_ac_008_entries_by_status.py"

# Four new modules that import nothing of each other:
Task: "Create src/wixqa_rag/providers.py: the reply values, the exceptions, the protocols, classify"
Task: "Create src/wixqa_rag/pipelineconfig.py"
Task: "Create src/wixqa_rag/bounds.py"
Task: "Create src/wixqa_rag/pipeline.py with the layout, status_of and sources_of"
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: the rules of the run check
4. Complete Phase 4: `run make` with stand-ins
5. **STOP and VALIDATE**: AC-001 to AC-015, AC-022 and AC-023 pass unchanged; a run on the example data is recorded and passes its check, with no key and nothing spent

### Incremental Delivery

1. Phases 1 to 3 → the check that every record has to pass
2. Phase 4 → a complete run on example data
3. Phase 5 → the budget holds, and a stop leaves its record
4. Phase 6 → the config of the baseline is in the repository
5. Phase 7 → texts, review, the three-question check, the baseline

### One Pull Request

Everything reaches `main` through one pull request from `003-end-to-end-skeleton`. The paid steps come last, after the review, so that the baseline is made by the code that is merged (plan.md, "Why the baseline comes last").

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Verify tests fail before implementing; the coding agent never changes an acceptance test
- A run that was not made is reported as not made, never as passed
- A key never appears in a file, a log, a record or a message; nobody is asked to send one
- No agent merges, and no agent pushes to `main`
- Paid: T103 (at most 0.01 US dollar) and T107 (at most 1.00 US dollar). Every run of `acceptance` in T098 and T099 also embeds the example datasets of spec 1, less than one cent. Nothing else in this list spends money

---

description: "Task list of spec 007, experiment 4: a reranker over a wider set of candidates"
---

# Tasks: Experiment 4, a reranker over a wider set of candidates

**Input**: Design documents from `/specs/007-exp-reranker/`

**Prerequisites**: plan.md, spec.md, experiment.md, research.md, data-model.md, contracts/, quickstart.md, runs.json

**Tests**: REQUIRED for every feature of this project (constitution, "Development Workflow"). In every user story the tests come first: the testing agent writes one acceptance test for each check in the "Acceptance Checks" of spec.md, and the tests MUST fail before any implementation task of that story starts. The coding agent MUST NOT change an acceptance test; a test that is wrong goes back to the testing agent.

**Organization**: Tasks are grouped by user story, as in spec 004, with two departures from plan.md, "How the work is delivered". The tests of User Stories 2 and 3 that read the recorded run (AC-009, AC-010) are written in their phases and stay red until the run; the timing check, the paid run and the result stand last, in "Acceptance and evidence", after the review. AC-005 has no test of its own: it is the selection of tests itself. AC-007 and AC-008 are commands of workflow steps, made once (research.md, section 10).

**Before any code.** No task after T003 starts before spec 004 is merged into `main` and T001 has rebased this branch onto it (FR-018). The tests are written after the rebase too, because they use spec 004's option `--baseline` and its example data.

**Roles**: Tasks under a "Tests" heading belong to the testing agent, tasks under a "CI/CD" heading to the DevOps agent, and all other tasks to the coding agent, unless a task names another role or a person. The code review agent checks the diff against spec.md, experiment.md and the constitution 1.4.0 at the review checkpoint; that check is not a task in this list. A finding of the review is closed before the work goes on, and each fix has its test first. The tick boxes of this list are kept by the orchestrator.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1 to US3)
- **(paid)**: The task spends money at a provider. **(free)**: the task runs on GitHub Actions and calls no provider
- Exact file paths are in the descriptions

## Path Conventions

Single project: the package in `src/wixqa_rag/`, tests in `tests/`, workflows in `.github/workflows/`, configs in `evals/configs/`, recipes in `evals/rerankers/`, the run registry in `evals/runs/`. The acceptance tests of this feature are named `tests/acceptance/test_s7_ac_NNN_<words>.py`. "contracts/" and "data-model.md" without a path mean the documents of this feature.

## How the tests are run

| Tier | What it runs | Where | How it starts |
|---|---|---|---|
| workspace | The tests without a marker; those marked `store` where a PostgreSQL is at hand | The agent's workspace | `uv run pytest -m "not provider and not real_data and not paid and not experiment and not reranker"` |
| `checks` | Also `store`; never `reranker`; never `experiment` until T048 | GitHub Actions | By itself, for every push |
| `acceptance`, scopes `example` and `full` | Also `provider`, and `real_data` for `full`; never `paid`, never `reranker`, never `experiment` until T048 | GitHub Actions | The labels `acceptance:example` and `acceptance:full` |
| `acceptance`, label `rerank:digests` | The download and the digests | GitHub Actions, no key | By hand or by an agent; free |
| `acceptance`, label `rerank:check` | AC-007 and the tests marked `reranker` | GitHub Actions, no key, with the dataset, the snapshot of `wixqa-001` and the model files | By hand or by an agent; free |
| `acceptance`, label `run:exp-rerank-n50` | AC-008 | GitHub Actions, with the key, the dataset, the snapshot and the model files | By hand; go-ahead of 2026-11-30 |

Rules learned from specs 3 and 004:

- **Before a label is added**: wait until the head of the pull request on GitHub is the commit that was pushed, compare the two hashes, and only then add the label; when the job has started, confirm that its commit is that head.
- **While a job that can record is in progress, nothing is pushed to the branch.** From the label of the paid run until its recording job has ended, no push; afterwards the branch is pulled before anything else is pushed.
- **The artifact of a run cannot be downloaded in the agents' workspaces**, and the workspaces cannot reach `huggingface.co`. Results are read from the recorded files on the branch and from the log of the job.
- **The description of the pull request is written before the owner merges.** It is checked against the head of the pull request, and the owner is asked to merge only after that.
- **Dates in texts** are read from the run they cite: its start time in UTC, or the owner's local date where the text says so.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: The branch stands on spec 004; the model's digests are recorded; the workflow can fetch the model, time it and make the run; the extra exists

- [ ] T001 (the orchestrator) After spec 004 is merged into `main`: rebase this branch with `git rebase --onto origin/main 88b060b 007-exp-reranker`, so that it holds only the commits of spec 007; confirm that `git diff origin/main --stat` touches nothing outside `specs/007-exp-reranker/`; read spec 004's merged `contracts/cli.md`, `contracts/workflow.md` and `data-model.md` and confirm that the option `--baseline`, step 10a, the label `run:<name>`, `runs.json` and the marker `experiment` are as plan.md and contracts/workflow.md of this feature read them; confirm that no merged spec has taken difference 21 of the run check (data-model.md); report any difference to the spec agent before T004, and if 21 is taken, the spec agent gives this feature's difference the next free number in data-model.md and tasks.md before T018
- [ ] T002 (the spec agent) Open the issue of spec 007 in the GitHub Project, with a status line that says what exists (the approved spec, the plan, the task list) and what does not (code, the digests, the run); open the pull request from `007-exp-reranker` to `main` as a draft, titled `exp(retrieval): a reranker over fifty candidates` or of the same form, with a description that ends with `Spec: specs/007-exp-reranker`, `Closes #<issue>` and `Run: none yet`; report both numbers
- [ ] T003 (the spec agent) Mark the texts that FR-005 changes, on the merged texts: in `specs/003-end-to-end-skeleton/data-model.md`, the rows of `retrieval.top_k`, `reranking.enabled` and `context.passages` of "Pipeline config", and in `specs/004-exp-more-passages/spec.md`, FR-001's words on k, each with `*(Changed on 2026-11-30 by spec 007, specs/007-exp-reranker, FR-005: …)*` and the reading of FR-005; no value changes

### CI/CD (DevOps agent)

- [x] T004 [P] Add the marker `reranker` to `pyproject.toml` and `and not reranker` to the selection in `.github/workflows/checks.yml` and in the scopes `example` and `full` of `.github/workflows/acceptance.yml`; if the merged `main` no longer leaves out `experiment`, add `and not experiment` to the same selections again until T048 (plan.md, "Points the spec leaves open", 7); add the job of the label `rerank:digests` to `.github/workflows/acceptance.yml` (contracts/workflow.md, "Labels"): no key, no package code, `curl` of the two files at the revision, `sha256sum`, `git hash-object`, the Hugging Face API of the revision with `?blobs=true`, one printed line per file with the bytes, the SHA-256, the blob id and the API's `size`, `blobId` and `lfs.sha256`, and `agree: yes` or `agree: no`
- [ ] T005 (free) Push; when the head on GitHub equals the local head, add the label `rerank:digests`; report the identifier of the workflow run and every printed line. If a line says `agree: no`, or the bytes are not 91,011,230 for `onnx/model.onnx` and 711,396 for `tokenizer.json`, stop and tell the owner through the orchestrator

### Recipe and dependency

- [x] T006 Create `evals/rerankers/ce-minilm-l6-n50.json` in the form and key order of contracts/records.md, with the bytes and the SHA-256 of both files copied from the log of T005; name the workflow run of T005 in the commit message (depends on T005)
- [x] T007 (DevOps agent) In `.github/workflows/acceptance.yml`: the job of the label `rerank:check` (contracts/workflow.md, "Labels": the dataset and the snapshot as the paid-run job, `uv sync --locked --extra rerank`, `rerank fetch`, the command of AC-007 with `OPENAI_API_KEY` absent, then `pytest -m reranker`), and in spec 004's paid-run job the step that reads `reranking.enabled` of the config, the install with `--extra rerank` and the step `rerank fetch` when it is a recipe (contracts/workflow.md, "The paid-run job"). Confirm by reading the diff that for `run:baseline` and for a config without a recipe every step and every command typed is byte for byte what spec 004 left; report the lines compared
- [x] T008 Add the extra `rerank` to `pyproject.toml` (`onnxruntime>=1.32,<1.33`, `tokenizers>=0.23.3,<0.24`, `numpy>=2.5,<3`; research.md, section 2) and run `uv lock`; confirm that the change of `uv.lock` adds packages only and changes the version of no package that was locked before, and that `uv sync --locked` installs the same packages as before; report the packages added with their versions

**Checkpoint**: The recipe file holds digests from a download; the workflow can fetch and time the model; `checks` is green

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The example data of every check of User Story 1

### Tests for the foundation (testing agent) ⚠️

- [ ] T009 [P] Create `tests/data/stand-in/rerank.json` (data-model.md, "The stand-in reranker", with the texts of `hxa-001` and `hxa-002` from `tests/data/harness/`) and `tests/data/configs/harness-rerank.json`, `harness-rerank-k4.json`, `harness-rerank-unknown.json`, `harness-rerank-n2.json` (data-model.md, "Example data for the checks")
- [ ] T010 [P] Unit tests in `tests/unit/test_rerank_example_data.py`, which use no code of the package: each config differs from `harness.json` or `harness-rerank.json` exactly in the fields of its row; from the stand-in vectors and the stand-in scores, the retrieved list of six and the generation list of three of each question are those of the spec's table, with `hxa-002` gained and `hxa-001` lost
- [ ] T011 Run the workspace tier and confirm that the tests of T010 pass (they test data); report the counts

**Checkpoint**: The example data exists and agrees with the spec

---

## Phase 3: User Story 1 - A run whose pipeline reranks the candidates (Priority: P1) 🎯 MVP

**Goal**: A config that names a recipe makes the pipeline search N candidates, score them, pass the first k; the record holds both lists and the scores; the check restores the order; every wrong request is refused

**Independent Test**: On the example with stand-ins: the run without a reranker, then the run with `stand-in-rerank-n6` on it; 6 candidates and 3 passages per question; 7 compared, 1 left out, 1 gained, 1 lost

### Tests for User Story 1 (testing agent) ⚠️

- [ ] T012 [P] [US1] Acceptance test for check AC-001 in `tests/acceptance/test_s7_ac_001_run_make_rerank.py` (marker `store`)
- [ ] T013 [P] [US1] Acceptance test for check AC-002 in `tests/acceptance/test_s7_ac_002_rerank_check_report_compare.py` (marker `store`)
- [ ] T014 [P] [US1] Acceptance test for check AC-003 in `tests/acceptance/test_s7_ac_003_check_reranked_order.py` (marker `store`): the copy of the record is made by the test in `data/runs-edited/`, as the check says, never under `evals/runs/`
- [ ] T015 [P] [US1] Acceptance test for check AC-004 in `tests/acceptance/test_s7_ac_004_refused_recipes.py` (marker `store`)
- [ ] T016 [P] [US1] Unit tests in `tests/unit/test_reranking.py` for `reranking` (contracts/records.md, "Python names"): `read_recipe` for a known, an unknown and a not-sound recipe, one test per rule of data-model.md, "The recipe record", and stand-in recipes only with a stand-in; `reranked` orders by score descending and retrieved position ascending, with equal scores; `fetch` with a stand-in opener and no network: a file that matches is kept, one that does not is not kept and is reported, a recipe without a digest is refused, a failed fetch is not carried out, a present matching file is not fetched again; `ready` for a stand-in recipe imports no runtime (the test fails if `onnxruntime` is in `sys.modules`)
- [ ] T017 [P] [US1] Unit tests in `tests/unit/test_pipeline_rerank.py` for the step of the reranking in `pipeline.answer` with stand-ins: the search is asked for `candidates` passages; the request holds the first `top_k` of the reranked order; a reranker slower than the time left gives `timeout` with the retrieved list, `retrieved` without scores, no generation list, no context and no `reranked`; a reranker that raises gives `error` with a reason and the same lists; an abandoned question scores no further pair; `model_calls` and `tokens` are those of the same question without a reranker; an entry of a config without a recipe has, key for key and byte for byte, the form it has before this feature
- [ ] T018 [P] [US1] Unit tests in `tests/unit/test_runs_difference_21.py`: one record for each case of difference 21 (data-model.md), built from the record of AC-001 by the test, each reported with its question; a record without a recipe is not examined for it
- [ ] T019 [P] [US1] Unit tests in `tests/unit/test_steps_4b_10b.py`: every reason line of steps 4b and 10b of data-model.md, with its verdict and exit code, the files of a real recipe given as small stand-in files with their own digests in a temporary recipe directory and the runtime not imported; the line `reranking:` and the fields `reranking_recipe` and `reranking_runtime` of `run.json` (contracts/cli.md; contracts/records.md)
- [ ] T020 [P] [US1] Unit tests in `tests/unit/test_rerank_check.py` for `rerank check --stand-in` on the example index (marker `store`): the lines of contracts/cli.md, the two rounds, `scores equal: yes`, `above half the time limit: yes` with a stand-in that is made slow, exit code 1 with a stand-in whose second round differs; and for `store.longest_passages`: the `n` passages with the most bytes, ties by article id and passage number
- [ ] T021 [P] [US1] Unit tests of the real runtime in `tests/unit/test_reranker_runtime.py` (marker `reranker`; they need the extra and the files that `rerank fetch` puts under `data/models/ce-minilm-l6-n50/`; when the extra or the files are absent they are skipped with that reason, unless the environment variable `WIXQA_RERANKER_REQUIRED` is `1`, which the job of `rerank:check` sets and under which an absence fails them, so that the selection of AC-005 passes in a workspace without the files and the job cannot pass without running them): the session's inputs are `input_ids`, `attention_mask`, `token_type_ids` and its output `logits` has one number per pair; the session options read back are those of the recipe; a pair whose passage is longer than 512 tokens is cut to 512 with the question whole; the same pair scored twice gives the same float
- [ ] T022 [US1] Run the tests of T012 to T020 and confirm that each fails because the code is missing, in the workspace with a PostgreSQL and in `checks`; report the identifier of the `checks` run. T021 is not run here: it runs in the job of `rerank:check` (T043)

**Checkpoint (red)**: Every test of User Story 1 exists and fails

### Implementation for User Story 1

- [x] T023 [US1] Create `src/wixqa_rag/reranking.py`: `Recipe`, `read_recipe`, `UnknownRecipe`, `NotSound`, `NotReady`, `reranked`, `fetch` (standard library only), `installed_versions`, and `ready` for a stand-in recipe (contracts/records.md, "Python names"; data-model.md, "The recipe record"); it imports neither the store nor a provider
- [x] T024 [US1] Add the stand-in reranker to `src/wixqa_rag/standin.py`: read `rerank.json` with the checks of the other stand-in files, its recipes, and the scores by question text and article id, with 6 minus the position for pairs it does not name or that come without an article id (data-model.md, "The stand-in reranker"; contracts/records.md, `Reranker.score`). `standin.read` keeps working, as today, for a stand-in directory without `rerank.json`: it then knows no stand-in recipe (depends on T023)
- [x] T025 [US1] Add the onnxruntime reranker to `reranking.ready` in `src/wixqa_rag/reranking.py`: import `onnxruntime`, `tokenizers` and `numpy` there only; check every file's bytes and SHA-256; open the session with the settings of the recipe; tokenize with `tokenizer.json`, padding off and truncation at 512, `only_second`; one pair per pass; the score `logits[0]` as a 32-bit float; the session opened with `onnxruntime.InferenceSession(path, sess_options=..., providers=["CPUExecutionProvider"])` looked up when `ready` runs (contracts/records.md, `reranking.ready`; research.md, section 1; depends on T023)
- [x] T026 [US1] In `src/wixqa_rag/pipelineconfig.py`, accept `reranking.enabled` as `false` or a recipe name of the form of data-model.md, "The setting", which excludes the texts `false` and `true`; every other rule unchanged, and every test of `tests/unit/test_pipelineconfig.py` passes unchanged
- [x] T027 [P] [US1] Add `store.longest_passages(connection, index, n)` to `src/wixqa_rag/store.py` (contracts/records.md, "Python names")
- [x] T028 [US1] In `src/wixqa_rag/pipeline.py`: `Settings.reranker`; the search for `candidates` passages when there is a reranker; the step "the reranking of the candidates" between the search and the request, pair by pair, with `partial._go_on()` and the time left before each pair; the first `top_k` placed in the request; `retrieved[].score` and `reranked` in the entry only when there is a reranker (data-model.md, "What a question does", "An entry"; research.md, section 5; depends on T023)
- [x] T029 [US1] In `src/wixqa_rag/making.py`: step 4b after step 4 and step 10b after step 10a, with the reason lines of data-model.md; the option `models_dir`; the line `reranking:`; `reranking_recipe` and `reranking_runtime` in `run.json` after `stand_ins`; the reranker in the run's `Settings` (contracts/cli.md; depends on T023 to T028)
- [x] T030 [US1] Add difference 21 to the check of a run record in `src/wixqa_rag/runs.py` (data-model.md, "Difference 21"); the check goes on accepting the added fields `reranking_recipe` and `reranking_runtime` of `run.json` and `score` and `reranked` of an entry, as spec 2 accepts added fields, and examines them only for difference 21; `runs.py` imports neither the store nor a provider nor `reranking`'s runtime
- [x] T031 [US1] Create `src/wixqa_rag/rerankcheck.py` with `command`, the command `rerank check` (contracts/cli.md, "`rerank check`"; contracts/records.md, `rerankcheck.command`; research.md, section 8; depends on T023, T027): no line `model files:` for a stand-in recipe, a refusal for a config without a recipe, and the reranker reached as `reranking.ready`
- [x] T032 [US1] In `src/wixqa_rag/cli.py`: the group `rerank` with `rerank fetch` and `rerank check`, and `--models-dir` for `run make` (contracts/cli.md; depends on T029, T031)
- [ ] T033 [US1] Run the tests of T010 and T012 to T020 and every test of specs 1 to 3 and 004 of the workspace tier, and confirm that each passes with no acceptance test changed; confirm the same in `checks` and report its identifier (SC-003)

**Checkpoint (green)**: User Story 1 is done; nothing changed for a run without a recipe

---

## Phase 4: User Story 2 - The experiment run with the chosen recipe (Priority: P2)

**Goal**: The config `exp-rerank-n50` and the request file exist; the test that reads the run is written

**Independent Test**: AC-006 passes; AC-009 fails because no run exists

### Tests for User Story 2 (testing agent) ⚠️

- [ ] T034 [P] [US2] Acceptance test for check AC-006 in `tests/acceptance/test_s7_ac_006_exp_rerank_config.py` (no marker)
- [ ] T035 [P] [US2] Acceptance test for check AC-009 in `tests/acceptance/test_s7_ac_009_experiment_run_record.py` (marker `experiment`); it also confirms that `reranking_recipe` of the run's `run.json` equals `evals/rerankers/ce-minilm-l6-n50.json` (research.md, section 4)
- [ ] T036 [US2] Run both tests and confirm that each fails: AC-006 because the config is missing, AC-009 because `experiment.md` names no run

**Checkpoint (red)**

### Implementation for User Story 2

- [x] T037 [US2] Create `evals/configs/exp-rerank-n50.json`: the bytes of `evals/configs/baseline-001.json` with `"name": "exp-rerank-n50"` and `"enabled": "ce-minilm-l6-n50"` (contracts/records.md); `diff` of the two files shows two lines. `specs/007-exp-reranker/runs.json` is already in the branch
- [x] T038 [US2] Run T034 and confirm that it passes, and that `python -m wixqa_rag run make --config evals/configs/exp-rerank-n50.json --set golden-001 --name exp-rerank-n50 --baseline 20261129T223523Z-baseline` without `OPENAI_API_KEY` ends as `run make: not carried out` with the reason that names the key, writing nothing; AC-009 stays red until T047

**Checkpoint**: The config exists; the paid run waits for the review and the timing check

---

## Phase 5: User Story 3 - The result in the experiment document (Priority: P3)

**Goal**: The test that compares section 7 of the experiment document with the commands exists

**Independent Test**: AC-010, red until T047; its green run is T048

### Tests for User Story 3 (testing agent) ⚠️

- [ ] T039 [US3] Acceptance test for check AC-010 in `tests/acceptance/test_s7_ac_010_experiment_document_result.py` (marker `experiment`): it reads section 7 of `specs/007-exp-reranker/experiment.md` and compares it with the output of `run compare` and `run report` for the two runs, the numbers of both lists included; run it and confirm that it fails because no run exists

**Checkpoint (red)**: The tests of AC-009 and AC-010 exist and fail. The task that runs them green and unchanged is T048 for both, because they can pass only once the run is recorded ("Organization" above)

---

## Phase 6: Polish & Cross-Cutting Concerns

### Texts

- [x] T040 [P] Update `README.md`: the extra `rerank`, `rerank fetch` and `rerank check` among the commands; the status line true to that day (the experiment's code exists; its run is not made)
- [x] T041 [P] Update `evals/README.md`: a row for `rerankers/`; `exp-rerank-n50.json` in the row for `configs/`; in the row for `runs/`, the fields a run with a recipe adds
- [ ] T042 Run part A of `specs/007-exp-reranker/quickstart.md` in a workspace with a PostgreSQL, step by step; correct in quickstart.md what does not match the commands as built, and replace its sentence on what has run with the identifier of the `checks` run of T033

**Checkpoint (review)**: The code review agent has checked the whole diff against spec.md, experiment.md (sections 1 to 6), the constitution 1.4.0 and contracts/, the workflow change of T004 and T007 included, in particular that `run:baseline` and a run without a recipe do what they did, that no job without the paid label receives the key, and that the runtime is imported nowhere but in `reranking.ready`. Every finding is closed, each fix with its test first; `checks` is green on the head. No free job of T043 and no paid run starts before this point

### Acceptance and evidence (REQUIRED - last)

- [ ] T043 (free) The timing check (AC-007; FR-019). Confirm that `checks` is green on the head and the head on GitHub equals the local head; add the label `acceptance:example`, then `acceptance:full`, on that head, confirm each is green and added no commit; then add the label `rerank:check`; report the identifier of each workflow run, every line that `rerank fetch` and `rerank check` printed, and the outcome of the tests marked `reranker` (T021). If a round took more than 30 seconds, the scores differ, or a test of T021 fails: stop and tell the owner through the orchestrator, and do not go on to T045 without the owner's word
- [ ] T044 (the spec agent) List the timing check in section 6 of `specs/007-exp-reranker/experiment.md`: its workflow run, the two times, and whether the scores were equal, copied from the log of T043 (section 6 provides for it)
- [ ] T045 Run every check AC-001 to AC-004 and AC-006 of spec.md exactly as written, in a workspace with a PostgreSQL or by reading the runs of T043, and report each with its outcome; none is reported as passed that was not run
- [ ] T046 (paid) The experiment run (AC-008; FR-015; go-ahead of 2026-11-30). Confirm that nothing is left to push, the local head equals the head on GitHub (hashes compared), `checks` is green on it, and T043 ended as required. Add the label `run:exp-rerank-n50`; push nothing until the recording job has ended. Confirm that the commit of the run is that head; report the run identifier, the exit code of the step, and every result line of AC-008 as printed in the job log, among them `reranking: ce-minilm-l6-n50, 50 candidates, first 5 to generation`, `changed parameter: reranking.enabled, false -> "ce-minilm-l6-n50"`, `bound of a question: 0.00527526` and `spent_usd`; confirm that the recording job added exactly the three files of `evals/runs/<run id>/` in one commit; pull the branch. If the run is incomplete or failed: stop, tell the owner, and make no further attempt without the owner's word
- [ ] T047 Record an evaluation run in `evals/runs/` and compare it pairwise with the baseline run (constitution 1.4.0, "Development Workflow", step 4): on the branch with the record run `python -m wixqa_rag run check`, `run check --run <id>`, `run compare --first 20261129T223523Z-baseline --second <id>`, and `run report --run <id>` and `run report --run <id> --per-question` for both runs; report every line as printed. Then write sections 6 and 7 of `specs/007-exp-reranker/experiment.md` from that output only (FR-020, FR-021): the line `- Experiment run:` with the identifier; the tables of the template with both lists, gained and lost also among single- and multi-article questions counted from the identifiers and the gold counts of `--per-question`; *n* and *p* of the sign test; the verdict of the rule of section 5 as approved; and, when spec 004's repeat run is in the registry, its measured difference, read next to the verdict. Sections 1 to 5 are not changed. Set the status line to "Run recorded"
- [ ] T048 (DevOps agent) Remove `and not experiment` from `.github/workflows/checks.yml` and from the scopes of `.github/workflows/acceptance.yml` where T004 added it, in a commit of its own, after T047 is on the branch; confirm that AC-009 and AC-010 pass in the `checks` run of that commit, and that `python -m pytest -m "not real_data and not paid"` (AC-005), typed as written, passes in a workspace with a PostgreSQL, the tests marked `reranker` being skipped there for want of the model files (T021); report the identifiers and the number of tests skipped
- [ ] T049 (the owner; recorded by the spec agent) Present to the owner the verdict of the rule, the numbers of both lists, the cost and the latency, in plain words with a translation; the owner decides. The spec agent writes section 8 of `experiment.md` with the decision, its day and the run identifiers, and sets the status line to "Decided by the owner on <day>" (FR-023)
- [ ] T050 Update the texts to what the repository now contains: the status line of `README.md` and the row for `runs/` in `evals/README.md`, with the run identifier; the sentence on what has run in `quickstart.md`; the status line of the issue of spec 007. Every day is read from the run it cites
- [ ] T051 Write the description of the pull request to what was built and found: the recipe with its revision and digests, the extra, the two free jobs with their workflow runs, the run with its identifier, the comparison with the sign test, both lists, cost and latency, the owner's decision, and what was not measured (answer quality; scores on other processors); it ends with `Spec: specs/007-exp-reranker`, `Closes #<issue>`, `Run: <run id>` and `Compared-With: 20261129T223523Z-baseline`. Confirm that the head of the pull request on GitHub is the local head and that the description names that head's state; mark the pull request ready; only then tell the owner to merge by squash with the title and the description as the commit message

> **NOTE: The run's identifier goes into the pull request (`Run:` and `Compared-With:`). The experiment run is compared with the baseline run**

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 after spec 004's merge; T002 and T003 after T001; T004 after T001; T005 after T004 and T002 (it needs the pull request); T006 after T005; T007 and T008 after T004
- **Foundational (Phase 2)**: after Setup; blocks Phase 3
- **Phase 3 (US1)**: after Phase 2; T022 before T023; T033 after T023 to T032
- **Phase 4 (US2)**: T034 and T035 can be written with Phase 3; T037 after T036
- **Phase 5**: its test can be written with Phase 4
- **Phase 6**: texts after Phase 4; the review after the texts; T043, then T044 and T045, then T046, then T047 and T048; T049 after T047; T050 and T051 after T049

### User Story Dependencies

- **US1 (P1)**: the example data and the recipe file (T006) for T021 and T025; nothing else
- **US2 (P2)**: needs US1 for its run (T046) and the timing check (T043)
- **US3 (P3)**: needs the run of US2

### Parallel Opportunities

- T002 with T003 and T004; T009 with T010; T012 to T021; T026 with T027; T034 with T035; T040 with T041
- Nothing in "Acceptance and evidence" runs in parallel: each job ends before the next step

---

## Parallel Example: User Story 1

```bash
Task: "Acceptance test for check AC-001 in tests/acceptance/test_s7_ac_001_run_make_rerank.py"
Task: "Acceptance test for check AC-004 in tests/acceptance/test_s7_ac_004_refused_recipes.py"
Task: "Unit tests in tests/unit/test_reranking.py"
Task: "Unit tests in tests/unit/test_pipeline_rerank.py"
```

---

## Implementation Strategy

1. Wait for spec 004; rebase; the digests and the recipe file; the workflow and the extra (T001 to T008).
2. The example data, then User Story 1, red then green (T009 to T033): the MVP.
3. The config and the tests of the result (T034 to T039).
4. Texts and review (T040 to T042, checkpoint).
5. The free timing check, the paid run, the result, the decision and the description (T043 to T051).

# Tasks: The large embedding model at its full size

**Input**: [spec.md](spec.md), [plan.md](plan.md), [experiment.md](experiment.md). Tests come first and are shown failing. A task marked 💲 spends money and needs the owner's go-ahead for it.

## Phase 1: Tests (testing role)

- [x] T001 [US1] Unit tests of the models, the embedder and the option in `tests/unit/test_index_build_embedding_model.py`
- [x] T002 [US1] Store test of a column of 3072 numbers in `tests/integration/test_store_3072_dimensions.py` (marker `store`)
- [x] T003 [US2, US3] Acceptance tests of AC-002, AC-003 and AC-004 in `tests/acceptance/test_s18_ac_002_config_exp_large_k20.py`, `test_s18_ac_003_run_request.py`, `test_s18_ac_004_index_build_real.py` (markers `real_data`, `store`, `provider`), with `tests/acceptance/_s18_checks.py`
- [x] T004 The red run, in the agent's workspace with PostgreSQL 16 and pgvector 0.6.0: 16 failed, 3 passed. Every new unit test failed because `embedding.MODELS`, the keyword `model` or the option `--embedding-model` is missing, except the one that keeps today's embedder without a model; AC-002 and AC-003 failed because the config and `runs.json` are missing; the two store tests pass from the start, as they show that the store as it is takes 3072 numbers (spec.md, Clarification 3). AC-004 needs the dataset and the provider and is not run here; before T005 it ends at the parser (`unrecognized arguments`)

## Phase 2: Implementation (coding role)

- [x] T005 [US1] `MODELS`, `MODEL` and `Embedder(client, model)` with the check of the size in `src/wixqa_rag/embedding.py` (plan.md, Decisions 1 to 3)
- [x] T006 [US1] `--embedding-model MODEL` of `index build` in `src/wixqa_rag/cli.py`, and its wrong argument with `--stand-in` (Decision 4)
- [x] T007 [US3] `evals/configs/exp-large-k20.json` and `specs/018-exp-embedding-large/runs.json`
- [x] T008 The green run: `ruff check`, `ruff format --check` and the non-paid suite

## Phase 3: The index, the decision and the run

- [x] T009 💲 [US2] The owner's go-ahead, then the label `acceptance:full` on the pull request (about 0.38 US dollar for `wixqa-003`, estimate; plan.md, "The labels, in order", 1); the workflow adds the three records of `wixqa-003`
- [x] T010 [US2] Pull the branch; report every line of AC-004 as printed, the audit, the release `index-wixqa-003`, and `tokens_embedded` and `cost_usd` against the estimate
- [x] T011 [US2] Acceptance test of AC-005 in `tests/acceptance/test_s18_ac_005_index_records.py`, written now and shown green on the records (plan.md, Decision 5)
- [x] T012 [US3] The owner's decision on how the run is counted (plan.md, "The owner's decision"); for option A, its amendment and its tests first. Option A, chosen by the owner on 2026-12-16: `tests/unit/test_embedding_model_one_parameter.py` (26 tests, shown red: every test failed on the missing argument `indexes_dir` or the missing `settings.INDEXES_DIR`), then the rule in `src/wixqa_rag/runs.py` and `settings.INDEXES_DIR`; green with the tests of `runs.py`, of step 10a and of specs 2, 4, 8, 13, 16 and 18 that are not paid
- [x] T013 [US3] Merge `main` once spec 016 is merged, so that the current baseline of `evals/baseline.json` is the run of `baseline-004`; AC-003 names it
- [x] T014 💲 [US3] The owner's go-ahead, then the label `run:exp-large-k20` (at most 1.00 US dollar); the workflow adds the record
- [x] T015 [US3] Sections 6 and 7 of `experiment.md` from `run report` and `run compare`; the pull request's closing lines `Run:` and `Compared-With:`
- [x] T016 The owner's decision in `experiment.md`, section 8

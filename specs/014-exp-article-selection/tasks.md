# Tasks: One passage per article, feature requests left out

**Input**: [spec.md](spec.md), [plan.md](plan.md), [experiment.md](experiment.md). Tests come first and are shown failing. A task marked 💲 spends money and needs the owner's go-ahead for it.

## Phase 1: Tests (testing role)

- [x] T001 [US1] Unit tests of the recipe and `select` in `tests/unit/test_selection.py`
- [x] T002 [US1] Unit tests of `retrieval.selection` in `tests/unit/test_pipelineconfig_selection.py`
- [x] T003 [US1] Unit tests of the pipeline with the selection, with and without a reranker, in `tests/unit/test_pipeline_selection.py`
- [x] T004 [US1] Runs on the example with stand-ins, their record and difference 23, in `tests/unit/test_making_selection.py`
- [x] T005 [US2] Acceptance tests of AC-001 and AC-002 in `tests/acceptance/test_s14_ac_001_config_one_change.py`, `tests/acceptance/test_s14_ac_002_run_request.py`, with `tests/acceptance/_s14_checks.py`
- [x] T006 The red run: every new test failed because the behaviour was missing (commit `346ffbe`), except the tests that keep today's behaviour without the setting

## Phase 2: Implementation (coding role)

- [x] T007 [US1] `src/wixqa_rag/selection.py` (plan.md, Decisions 2 and 4)
- [x] T008 [US1] `retrieval.selection` in `src/wixqa_rag/pipelineconfig.py` (Decision 1)
- [x] T009 [US1] The selection step and `selected` in `src/wixqa_rag/pipeline.py` (Decisions 3 and 5)
- [x] T010 [US1] Article types, result line and `selection` of `run.json` in `src/wixqa_rag/making.py` (Decisions 4, 5 and 7)
- [x] T011 [US1] Difference 23 and difference 21 with the selection in `src/wixqa_rag/runs.py` (Decision 6)
- [x] T012 [US2] `evals/configs/exp-select-k20.json` and `specs/014-exp-article-selection/runs.json`
- [x] T013 The green run: `ruff check`, `ruff format --check` and the non-paid suite

## Phase 3: The run and the decision

- [ ] T014 💲 [US2] The owner's go-ahead, then the label `run:exp-select-k20` on the pull request (at most 1.00 US dollar); the workflow adds the record
- [ ] T015 [US2] Acceptance test of AC-005 (marked `experiment`) and experiment.md, section 7, with the numbers of `run report` and `run compare`; the pull request's line `Run:`
- [ ] T016 [US2] The owner's decision in experiment.md, section 8

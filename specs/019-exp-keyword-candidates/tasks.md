# Tasks: Keyword candidates added to the dense candidates of the reranker

**Input**: [spec.md](spec.md), [plan.md](plan.md). Tests come first and are shown failing. A task marked 💲 spends money and needs the owner's go-ahead for it.

## Phase 1: Tests (testing role)

- [x] T001 [US1, US2] `tests/unit/test_keyword_candidates.py` (the module, the setting, the pipeline) and `tests/unit/test_making_keyword_candidates.py` (a run with stand-ins and its check); shown failing (28 failed, 12 errors) before T002

## Phase 2: Implementation (coding role)

- [x] T002 [US1] `src/wixqa_rag/keywordcandidates.py`; the setting in `pipelineconfig.py`; `Settings.keyword` and the entry in `pipeline.py`
- [x] T003 [US1] `making.py`: the keyword side for the setting, the keyword search, `run.json`, the result line
- [x] T004 [US2] `runs.py`: the limits of differences 21 and 23, the check of the keyword candidates
- [x] T005 [US3] `evals/configs/exp-keyword-k20.json`; `runs.json`; the estimate of experiment.md, section 1, from `20261130T090238Z-depth` and `20261215T174007Z-exp-fused-k20`
- [x] T006 ruff check and format; the tests not marked `provider`, `real_data`, `paid`, `reranker` or `replacement` pass, except those that need a PostgreSQL through `DATABASE_URL`, which fail the same way on `016-baseline-fused` in the agent's container and run in CI

## Phase 3: The run

- [x] T007 The baseline of spec 016 is current in `evals/baseline.json`
- [x] T008 💲 [US3] The owner's go-ahead, then the label `run:exp-keyword-k20` (at most 1.00 US dollar)
- [x] T009 [US3] Sections 6 to 8 of `experiment.md`; the pull request's closing lines name the run

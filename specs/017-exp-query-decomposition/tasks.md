# Tasks: The decomposition of the question into search queries

**Input**: [spec.md](spec.md), [plan.md](plan.md). Tests come first and are shown failing. A task marked 💲 spends money and needs the owner's go-ahead for it.

## Phase 1: Tests (testing role)

- [x] T001 [US1, US2] `tests/unit/test_queries.py`, `test_pipelineconfig_queries.py`, `test_pipeline_queries.py`, `test_embed_all.py`, `test_making_queries.py`; `tests/acceptance/_s17_checks.py`, `test_s17_ac_001_config_one_change.py`, `test_s17_ac_002_run_request.py`; shown failing (56 failed, 11 errors, 1 passed) before T002

## Phase 2: Implementation (coding role)

- [x] T002 [US1] `src/wixqa_rag/queries.py`: the recipe, `parse`, `merge`, `order_of_places`, `document`
- [x] T003 [US1] `retrieval.queries` in `pipelineconfig.py`; `embed_all` in `providers.py` and `standin.py`
- [x] T004 [US1] The decomposition, the embedding of the queries and the merge in `pipeline.py`
- [x] T005 [US2] The bounds, the lines, the cost of the decomposition and `queries` of `run.json` in `making.py`; difference 24 in `runs.py`
- [x] T006 [US3] `evals/configs/exp-decompose-k20.json`; `runs.json`

## Phase 3: The run

- [x] T007 [US3] The baseline replaced by the run of `baseline-004` (spec 016)
- [x] T008 💲 [US3] The owner's go-ahead, then the label `run:exp-decompose-k20` (at most 1.00 US dollar)
- [x] T009 [US3] Sections 7 and 8 of `experiment.md`; the pull request's closing lines

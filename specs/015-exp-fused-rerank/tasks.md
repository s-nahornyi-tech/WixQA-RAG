# Tasks: The fused order of the search and a faster reranker, after the article selection

**Input**: [spec.md](spec.md), [plan.md](plan.md). Tests come first and are shown failing. A task marked 💲 spends money and needs the owner's go-ahead for it.

## Phase 1: Tests (testing role)

- [x] T001 [US1, US2] `tests/unit/test_rerank_fused_order.py`: the rule in a recipe record, the fused order, the pipeline with a recipe of the rule, difference 21 by the recorded rule, the recipe file; shown failing (16 failed, 5 passed) before T002

## Phase 2: Implementation (coding role)

- [x] T002 [US1] The rule in `src/wixqa_rag/reranking.py`, `pipeline.py`, `runs.py`, `making.py`
- [x] T003 [US2] The int8 file fetched at the pinned revision; its bytes and SHA-256 checked against the Hugging Face API; `evals/rerankers/ce-minilm-l6-int8-rrf-n50.json`
- [x] T004 [US2] The local timing of fp32 and int8 (experiment.md, section 2)
- [x] T005 [US3] `evals/configs/exp-rrf-int8-k20.json`; its entry in `runs.json`
- [x] T006 [US3] Merge `014-exp-article-selection` (at 8bb8059); the selection on the full fused order in `pipeline.py` and in difference 23 of `runs.py`, tests first (2 failed before the change of difference 23); `evals/configs/exp-fused-k20.json`; its entry in `runs.json`

## Phase 3: The runs

- [x] T007 💲 [US3] The owner's go-ahead, then the label `run:exp-rrf-int8-k20` (at most 1.00 US dollar)
- [x] T008 [US3] C's run `exp-select-k20` recorded on `014-exp-article-selection`, merged again into this branch
- [x] T009 💲 [US3] The owner's go-ahead, then the label `run:exp-fused-k20` (at most 1.00 US dollar)
- [x] T010 [US3] Sections 7 and 8 of `experiment.md`, with the comparisons of section 4; the pull request's closing lines

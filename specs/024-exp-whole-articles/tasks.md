# Tasks: 024-exp-whole-articles

Tests first; every paid step waits for the owner's go-ahead.

- [ ] T001 Tests of config reading for `context.passages` (AC-001), `tests/unit/test_pipelineconfig.py` (testing agent)
- [ ] T002 Tests of the context with whole articles on the example (AC-002), `tests/unit/test_pipeline.py` and the example index data (testing agent)
- [ ] T003 Test of the bound (AC-004), `tests/unit/test_bounds.py` (testing agent)
- [ ] T004 `context.passages` value `articles-whole-v1` in `src/wixqa_rag/pipelineconfig.py` (coding agent)
- [ ] T005 `passages_of_articles(connection, index, article_ids, limit)` in `src/wixqa_rag/store.py` (coding agent)
- [ ] T006 Context of whole articles in `src/wixqa_rag/pipeline.py` (coding agent)
- [ ] T007 Bound with 6 × top_k passages in `src/wixqa_rag/bounds.py` and its caller (coding agent)
- [ ] T008 Config `evals/configs/exp-whole-articles.json` and `runs.json` entry (coding agent)
- [ ] T009 Count of the articles of `wixqa-003` with more than 6 passages, recorded in the spec (coding agent, free)
- [ ] T010 [paid] Owner's go-ahead, then the label `run:exp-whole-articles` (run agent)
- [ ] T011 [paid] Judging entry `judge-002-whole`, owner's go-ahead, then its label (run agent)
- [ ] T012 `experiment.md`, sections 7 and 8; pull request description; code review agent

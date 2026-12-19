# Tasks: 027-exp-neighbor-passages

Tests first; every paid step waits for the owner's go-ahead.

- [x] T001 Tests of config reading for `context.passages` (AC-001), `tests/unit/test_neighbor_passages.py` (testing agent)
- [x] T002 Tests of the context of neighbor passages with stand-ins (AC-002), same file (testing agent)
- [x] T003 Test of `store.passages_by_number` (AC-003), `tests/integration/test_store_passages_by_number.py` (testing agent)
- [x] T004 Test of the bound (AC-004), `tests/unit/test_neighbor_passages.py` (testing agent)
- [x] T005 `context.passages` values `neighbors-1-v1` and `neighbors-2-v1` in `src/wixqa_rag/pipelineconfig.py` (coding agent)
- [x] T006 `passages_by_number(connection, index, wanted)` in `src/wixqa_rag/store.py` (coding agent)
- [x] T007 Context of neighbor passages in `src/wixqa_rag/pipeline.py` (coding agent)
- [x] T008 Bound with `(2w + 1) × top_k` passages and the reader of the index in `src/wixqa_rag/making.py` (coding agent)
- [x] T009 Config `evals/configs/exp-neighbor-passages.json` and `runs.json` entry (coding agent)
- [x] T010 [paid] Owner's go-ahead, then the label `run:exp-neighbor-passages` (run agent)
- [x] T011 [paid] Judging entry `judge-002-neighbors`, owner's go-ahead, then its label (run agent)
- [x] T012 `experiment.md`, sections 6 to 8; pull request description; code review agent

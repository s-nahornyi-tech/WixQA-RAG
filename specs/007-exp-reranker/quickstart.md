# Quickstart: Experiment 4, a reranker over a wider set of candidates

**Feature**: `007-exp-reranker` | **Date**: 2026-11-30 | **Plan**: [plan.md](plan.md)

Nothing below has been run yet: no reranker, no recipe file and no command `rerank` exist. The steps are written against the contracts of this feature and of spec 004, which has to be merged first.

## Part A: without a key, nothing spent

In a checkout with a PostgreSQL with pgvector, `DATABASE_URL` set and `OPENAI_API_KEY` unset; start with `data/runs/` absent. The extra `rerank` is not needed.

1. Build the example index and make a run without a reranker:
   `python -m wixqa_rag index build --data-dir tests/data/harness --index harness --stand-in tests/data/stand-in`, then `python -m wixqa_rag run make --config tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name base`.
2. Make the run with the stand-in reranker on it: the same `run make` with `--config tests/data/configs/harness-rerank.json --name rerank --baseline "$(ls data/runs | grep -- '-base$')"`. The output has `changed parameter: reranking.enabled, false -> "stand-in-rerank-n6"` and `reranking: stand-in-rerank-n6, 6 candidates, first 3 to generation`, and ends with `run make: done`.
3. `python -m wixqa_rag run report --runs-dir data/runs --sets-dir tests/data/sets --run <rerank>` gives `all_found` 7 of 7 on the retrieved list and 4 of 7 on the generation list.
4. `python -m wixqa_rag run compare --runs-dir data/runs --sets-dir tests/data/sets --first <base> --second <rerank>` prints `compared: 7`, `left out: 1` (`hxa-005`), `gained: 1` (`hxa-002`), `lost: 1` (`hxa-001`).
5. The refusals of AC-004 each end with `run make: refused` and leave `data/runs/` as it was.
6. `python -m pytest -m "not real_data and not paid and not experiment and not reranker"` passes.

## Part B: on GitHub, in order

Each label is set only when the head of the pull request on GitHub equals the local head (compare the hashes). No push is made from the moment a label is set until its job has ended.

1. **`rerank:digests`** (free). The log gives the bytes and the SHA-256 of `onnx/model.onnx` and `tokenizer.json` at the revision, and whether they agree with the Hugging Face API. They are written into `evals/rerankers/ce-minilm-l6-n50.json`.
2. **`rerank:check`** (free; AC-007). The log has `model files: matched`, `pairs: 50`, two rounds in seconds and `scores equal: yes`; the tests marked `reranker` pass. If a round took more than 30 seconds, or the scores differ, the owner is told before the paid run.
3. **`run:exp-rerank-n50`** (paid; go-ahead of 2026-11-30; AC-008). The job installs the extra, fetches the model files, makes the run with `--baseline 20261129T223523Z-baseline`, and adds the record to the branch.
4. **Read the result** from the recorded files: `python -m wixqa_rag run check`, `run check --run <id>`, `run compare --first 20261129T223523Z-baseline --second <id>`, `run report --run <id>` and `--per-question` for both runs. Section 7 of `experiment.md` is written from that output only.

# Quickstart: The combination run, the four retrieval changes together

**Feature**: `008-exp-combination` | **Date**: 2026-11-30 | **Plan**: [plan.md](plan.md)

What has run. The code of this feature exists. The steps of part A are those of the acceptance checks AC-001 to AC-006 and AC-008, whose tests passed in `checks` (workflow run 46457275193) and in `acceptance:full` (workflow run 46458974643) on commit `5f0828c`; part A has not been typed step by step as a guide. Part B has run: the combination run [`20261130T162118Z-exp-combination`](../../evals/runs/20261130T162118Z-exp-combination/) was made by workflow run 46460788168 on commit `5f0828c`, started on 2026-11-30, and recorded by commit `fa8f7b7`; its result and the owner's decision of 2026-11-30 are in sections 7 and 8 of [experiment.md](experiment.md). The lines below are those that the contracts fix ([contracts/cli.md](contracts/cli.md)); identifiers are written as `<base>`, `<k4>` and so on.

## Part A: without a key, nothing spent

In a checkout with a PostgreSQL with pgvector, `DATABASE_URL` set and `OPENAI_API_KEY` unset; start with `data/runs/` absent. The extra `rerank` is not needed. `MAKE` stands for `env -u OPENAI_API_KEY python -m wixqa_rag run make --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs`, as in the spec.

1. Build the two example indexes:
   `python -m wixqa_rag index build --data-dir tests/data/harness --index harness --stand-in tests/data/stand-in`, then the same with `--index harness-titled --splitting title-line-pack-v1`.
2. Make the example baseline and the four experiment runs on it:
   `MAKE --config tests/data/configs/harness.json --name base`, then, each with `--baseline <base>`, `harness-k4.json` as `k4`, `harness-titled.json` as `titled`, `harness-hybrid.json` as `hybrid`, `harness-rerank.json` as `rerank`. Each prints one `changed parameter:` line and ends with `run make: done`.
3. Make the combination run: `MAKE --config tests/data/configs/harness-combination.json --name comb --baseline <base>`. The output has `index: harness-titled`, `keyword side: hybrid-rrf-v1, 6 passages, configuration english`, `baseline: <base>`, `combination: 4 parameters`, the four `changed parameter: …, measured by …` lines of [contracts/cli.md](contracts/cli.md), `reranking: stand-in-rerank-n6, 6 candidates, first 4 to generation`, `record check: passed` and `run make: done`.
4. `python -m wixqa_rag run check --runs-dir data/runs --sets-dir tests/data/sets --run <comb>` prints `baseline: <base>`, `combination: 4 parameters` and `run check: passed`; without `--run`, `failed runs: 0`.
5. `python -m wixqa_rag run compare --runs-dir data/runs --sets-dir tests/data/sets --first <base> --second <comb>` prints `compared: 7`, `left out: 1` (`hxa-005`), and `hxa-002`, `hxa-004` and `hxb-002` under `gained:`.
6. A run whose recipe has fewer candidates than the fused list: `MAKE --config tests/data/configs/harness-hybrid-rerank-n2.json --name cut` prints `reranking: stand-in-rerank-n2, 2 candidates, first 2 to generation`; each retrieved list in its `results.jsonl` holds the first two of the fused list.
7. The refusals of AC-005 (a combination before its measuring runs exist, a fifth parameter that no run measured, a parameter measured twice) each end with `run make: refused` and leave `data/runs/` as it was.
8. `python -m pytest -m "not provider and not real_data and not paid and not experiment and not reranker"` passes.

## Part B: on GitHub, in order

Each label is set only when the head of the pull request on GitHub equals the local head (compare the hashes). No push is made from the moment a label is set until its job has ended.

1. **`acceptance:example`**, then **`acceptance:full`** (free), on the reviewed head.
2. **`run:exp-combination`** (paid; go-ahead of 2026-11-30; AC-009). The job reads `specs/008-exp-combination/runs.json`, restores `wixqa-001` and `wixqa-002` from their snapshots, installs the extra `rerank`, fetches the model files of `ce-minilm-l6-n50`, makes the run with `--baseline 20261129T223523Z-baseline`, and adds the record to the branch. The log shows the lines of [contracts/cli.md](contracts/cli.md), "The paid run, AC-009", among them `bound of a question: 0.00889776`.
3. **Read the result** from the recorded files: `python -m wixqa_rag run check`, `run check --run <id>`, `run compare --first 20261129T223523Z-baseline --second <id>`, `run compare --first 20261130T004700Z-exp-k10 --second <id>`, and `run report --run <id>` and `--per-question` for both the baseline and the combination run. Sections 6 and 7 of [experiment.md](experiment.md) are written from that output only.
4. `python -m pytest -m "not real_data and not paid"` (AC-007) passes once the record and section 7 are on the branch.

# Implementation Plan: The decomposition of the question into search queries

**Branch**: `017-exp-query-decomposition` | **Date**: 2026-12-15 | **Spec**: [spec.md](spec.md)

## Summary

A new module `src/wixqa_rag/queries.py` holds the recipe `decompose-luna-v1`: its instructions, the strict reading of the reply (`parse`), the merge of the per-query lists (`merge`), the merged order restored from recorded places (`order_of_places`) and the document of `run.json` (`document`). The pipeline, the config reader, the embedders, `run make` and the run check each get a small, self-contained addition, guarded by the setting, so that a config without it is handled byte for byte as before. No new command; no change of `limits.max_calls`.

## Technical Context

Python 3.14 with uv; pytest; ruff. Nothing new is installed. The branch starts from `016-baseline-fused` (config `baseline-004`). The run uses `.github/workflows/acceptance.yml`, job "make a run", unchanged.

## Constitution Check

- Principle VI: `exp-decompose-k20` differs from `baseline-004` in one parameter, `retrieval.queries`; its run is an experiment run against the baseline run of `baseline-004`.
- Principle X: 3 queries, 1,000 bytes, 15 seconds, c = 60 and the prediction are chosen as a starting point or estimated, no run; marked as such.
- Development Workflow: tests first (commit `test(017-exp-query-decomposition): ...`, shown red), then the implementation; the paid run only with the owner's go-ahead.

## The recipe `decompose-luna-v1`

| Part | Value |
|---|---|
| Model | the generation model of the config (`gpt-6-luna` in `exp-decompose-k20`), its reasoning effort (`none`), output limit (1,000) and service tier; the same client, key and prices |
| Instructions | `queries.INSTRUCTIONS` (485 bytes), recorded whole in `run.json` |
| Message | the question as published |
| Reply | strict JSON `{"queries": [...]}`, 1 to 3 texts, at most 1,000 bytes together; one code fence allowed; a repeated query kept once |
| Attempts | 1; its time limit 15 seconds within the time left of the question |
| On a failure | the question itself as the one query, with the reason in `fallback` |
| Embedding | all queries in one call (`embed_all`, a list as `input`); one query by `embed` |
| Search | each query for N candidates: the reranker's (50), else the selection's (50), else k |
| Merge `rrf-c60-v1` | score = sum over the queries of 1/(60 + rank), exact fractions; ties by the best rank, then the earlier query; one item per (article, passage number), its passage from the list of its best rank; the first N |
| After the merge | the rest of `baseline-004`: the fused int8 reranker against the original question, the selection `articles-v1`, the first 20 |

## The record

- An entry has `queries`, last: `{"queries": [...], "decomposed": true|false, "fallback": null|reason, "input_tokens", "output_tokens", "cost_usd"}`; `null` when the question ended before the decomposition ended or was not asked. Each item of `retrieved` has `query_places`, one place (from 1, or `null`) per query. The tokens of the decomposition are also in `tokens`, added to those of the generation model, so `cost_usd` of the entry holds them.
- `run.json` has `queries`: the recipe (`queries.document`) and the totals of the run: `decomposed`, `fallbacks`, `input_tokens`, `output_tokens`, `cost_usd`.
- `run make` prints `queries: decompose-luna-v1, at most 3 queries by gpt-6-luna, 50 candidates per query, merged by rrf-c60-v1, the question on a failure` and `bound of a decomposition call: ...`.

## The calls, the bounds and the budget

- **The call limit.** With nothing failing a question makes 3 calls (decomposition, one embedding, generation); `limits.max_calls` = 4 leaves one further attempt of the embedding or the generation (today: two). The decomposition is never tried again, so it cannot use up the limit. The config reader refuses the setting with `max_calls` below 3. Changing `max_calls` is not needed; whether one spare attempt is enough is seen in the run's `call_limit` count.
- **The time limit.** The decomposition gets at most 15 seconds of the question's 60; a late reply past the question's limit ends the question as `timeout`, as for any call.
- **The bounds.** The embedding bound covers the longest question or 1,000 bytes of queries, whichever is larger. The decomposition bound is that of a generation call of the instructions, the longest question and the allowance, with the config's output limit; every call to the generation model is counted at the larger of the two generation-model bounds. The bound of a question, `embedding + 3 × generation` for 4 calls, still holds: at most three of the four calls go to the generation model, since every question embeds before it generates. A decomposition call without token counts is charged at that bound, as every such call (`calls_at_bound`).
- **The budget.** 1.00 US dollar per run, unchanged. The rule "spent + bound of a question <= budget" before each question is unchanged; the bound of a question grows only if the decomposition bound exceeds the generation bound, which with 20 passages it does not.

## The check of a run record: difference 24

For a run whose `config.retrieval.queries` is a text: `run.json` has `queries` with that name; its totals are the sums of the entries; every entry with a retrieved list has `queries` of its form; its `cost_usd` is what its tokens and the prices give; no retrieved list holds more than the candidates; every item of `retrieved` has `query_places` of the number of queries, at least one place; no query names a place twice; and the order of `retrieved` is the merged order restored by `queries.order_of_places`. Differences 21 (the fused reranker order) and 23 (the selection) apply unchanged: for them the merged list is the "order of the search". The number 24 is the next free one on this branch; a sibling spec that also adds a difference takes the next number at its merge.

## Project Structure

```text
src/wixqa_rag/queries.py                 new: the recipe, parse, merge, order_of_places, document
src/wixqa_rag/pipelineconfig.py          the optional setting retrieval.queries
src/wixqa_rag/pipeline.py                the decomposition, the embedding of the queries, the merge
src/wixqa_rag/providers.py               EmbeddingsReply, OpenAIQuestionEmbedder.embed_all
src/wixqa_rag/standin.py                 the stand-in's embed_all
src/wixqa_rag/making.py                  the bounds, the lines, the cost of the decomposition, run.json
src/wixqa_rag/runs.py                    difference 24
evals/configs/exp-decompose-k20.json     new: baseline-004 + retrieval.queries
tests/unit/test_queries.py, test_pipelineconfig_queries.py, test_pipeline_queries.py,
tests/unit/test_embed_all.py, test_making_queries.py
tests/acceptance/_s17_checks.py, test_s17_ac_001_config_one_change.py, test_s17_ac_002_run_request.py
specs/017-exp-query-decomposition/       spec, plan, tasks, experiment, checklists, runs.json
```

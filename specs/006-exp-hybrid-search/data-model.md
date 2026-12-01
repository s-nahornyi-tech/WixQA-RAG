# Data Model: Experiment 3, hybrid retrieval

**Feature**: `006-exp-hybrid-search` | **Date**: 2026-11-30 | **Plan**: [plan.md](plan.md)

Only what this feature adds. The run record, the pipeline config and the steps before a run are those of specs 2, 3 and 004 ([spec 2 data-model.md](../002-evaluation-harness/data-model.md), [spec 3 data-model.md](../003-end-to-end-skeleton/data-model.md), spec 004's data-model.md). Reasons: [research.md](research.md).

## The setting `retrieval.method`

A fourth, optional key of `retrieval` in a pipeline config (spec, FR-001). It changes spec 3's rule 2 ("a further field is not sound") for this one key; spec 3's data model carries a note that says so.

| Value in the config file | Sound | Method | What is recorded in `config` of `run.json` |
|---|---|---|---|
| The key is absent | Yes | `dense`: spec 3, unchanged | No key `method`: byte for byte as before |
| `"hybrid-rrf-v1"` | Yes, once `hybrid.CANDIDATES_PER_LIST` is set (research.md, section 5) | `hybrid-rrf-v1` | `"method": "hybrid-rrf-v1"` |
| `"dense"` | No | | Refused: `retrieval.method: dense is the method of a config without this setting; write no setting for it` |
| Any other value, `null` included | No | | Refused: `retrieval.method: <value as JSON> is not a method; the one method that is written is hybrid-rrf-v1` |
| `"hybrid-rrf-v1"` while *N* is not set | No | | Refused: `retrieval.method: the recipe hybrid-rrf-v1 has no number of candidates per list yet (spec 006, FR-027)` |
| `"hybrid-rrf-v1"` (or any other method) with `reranking.enabled` other than `false` | No | | Refused: `retrieval.method and reranking.enabled together are not defined by any spec yet` (added when spec 007 was merged in, 2026-11-30; the combination of the two is left to a later spec) *(Changed on 2026-11-30 by spec 008, `specs/008-exp-combination`, FR-008: the refusal of this row no longer applies; a config with the method `hybrid-rrf-v1` and a reranking recipe is sound, and the two work together as spec 008, FR-009 and FR-010, says.)* |

A refusal is a config that is not sound (spec 3, step 4): `run make: refused`, exit code 2, nothing retrieved, nothing written.

**In an experiment block.** The baseline has no `retrieval.method`; the run has `"hybrid-rrf-v1"`. `config_differences` gives one parameter, `retrieval.method`; the block is

```json
{"baseline": "20261129T223523Z-baseline", "parameter": "retrieval.method", "baseline_value": null, "value": "hybrid-rrf-v1"}
```

and difference 16 of spec 2 passes it. Because the leaf `retrieval.method` is never `null` in a sound config, `baseline_value: null` for this path means "absent in the baseline" and nothing else; the baseline's `run.json` shows it (research.md, section 6).

## The recipe `hybrid-rrf-v1`

Module `src/wixqa_rag/hybrid.py`, with no file, store or provider access.

| Name | Value |
|---|---|
| `METHOD` | `"hybrid-rrf-v1"` |
| `TEXT_SEARCH_CONFIGURATION` | `"english"` |
| `CONSTANT` | `60` |
| `CANDIDATES_PER_LIST` | `None` until FR-002, step 1, of the spec records the owner's value; then that whole number, and never another under this name |
| `fuse(dense, keyword)` | Steps 3 and 4 of FR-002 on two lists of `(article_id, passage_no)`; returns the fused list of `Fused(article_id, passage_no, dense_place, keyword_place, score)`, `score` a `Fraction` |

The steps of one question, with *n* = `CANDIDATES_PER_LIST` and k = `retrieval.top_k`:

1. dense list: `store.search(connection, index, vector, n, time_left)` (spec 3, unchanged);
2. keyword list: `store.keyword_search(connection, index, question, vector, n, time_left)` (research.md, section 2);
3. and 4. `hybrid.fuse(dense, keyword)`;
5. the first k fused passages, with their text and similarity, are the retrieved list and the passages of the request.

If the time of the question passes in either search, or either fails, the question ends as spec 3's table says for "Search the index" (FR-010): no lists, no `candidates`.

## The keyword side

| Where | What |
|---|---|
| Table | `pg_temp.keyword_side (article_id text, passage_no integer, stems tsvector)`, made by `CREATE TEMPORARY TABLE ... AS SELECT` from the `passages` table of the index (research.md, section 1); no index |
| When | Step 10h of `run make` and the same step of the depth check: after step 10, before step 10a of spec 004; in a transaction of its own, committed |
| Checked | By the query of research.md, section 9: no passage missing, none extra, the same count, and the number of distinct article ids equal to `articles_in_index` of the audit the run passed |
| Dropped | `DROP TABLE pg_temp.keyword_side` after the last question; in any case at the end of the session |
| Never | A table, column or index in the schema `idx_…` of the index; a file |

Store functions (all SQL stays in `store.py`):

| Function | Contract |
|---|---|
| `make_keyword_side(connection, index) -> KeywordSide` | Makes and checks the table; returns `passages`, `articles`, `missing`, `extra`, `without_stems`, `postgresql` (the server's `server_version`). Raises `Unreachable` as every function of the store |
| `keyword_search(connection, index, question, vector, n, time_left) -> list[(article_id, passage_no, text, keyword_rank_value, similarity)]` | The query of research.md, section 2, under the same statement limit and transaction rules as `search` |
| `drop_keyword_side(connection)` | `DROP TABLE IF EXISTS pg_temp.keyword_side` |

## The run record of a hybrid run

Additions to spec 3's record (spec, "Acceptance Checks", the table of the record). A run without `retrieval.method` has none of them (FR-011).

### `run.json`

| Field | Type | Content |
|---|---|---|
| `keyword_side` | object | In this order: `method` (`"hybrid-rrf-v1"`), `index`, `text_search_configuration` (`"english"`), `passages` (whole number), `passages_without_stems` (whole number), `candidates_per_list` (*N*), `postgresql` (text, the server's `server_version`) |

`keyword_side` stands outside `config`: it is not a parameter (spec, FR-007).

### An entry of `results.jsonl`

| Field | Type | Content |
|---|---|---|
| `candidates` | object or `null` | `dense`: list of `{article_id, passage_no, similarity}`; `keyword`: list of `{article_id, passage_no, keyword_rank_value}`; each in its order, each of at most *N* items. `null` exactly when `retrieved` is `null` |
| `retrieved[]` | list of objects | Spec 3's `article_id`, `passage_no`, `similarity`, and `dense_place`, `keyword_place` (whole numbers from 1, or `null`), `fused_score` (`float` of the exact score) |

`retrieved_list` and `generation_list` are the article ids of `retrieved`, in order; they are the same list (spec, FR-008). `similarity` and `keyword_rank_value` are written as the floating-point numbers that the store returns (`ts_rank` is `real`).

## The result of a depth check

`evals/diagnostics/<id>/`, or `<out-dir>/<id>/` with `--out-dir`. `<id>` has the form of a run identifier: `<UTC start time>-<name>` (spec 2). Three files, written once, under a temporary name and moved into place after the summary was recomputed and compared.

### `depth.json`

| Field | Content |
|---|---|
| `id`, `started_at`, `commit`, `uncommitted_changes` | As in `run.json` |
| `kind` | `"depth"` |
| `dataset` | `name`, `revision` |
| `question_set` | `version`, `role`, `fingerprint` |
| `index` | The index identifier |
| `embedding` | `model` (from the build record of the index), `usd_per_million_input_tokens` |
| `limits` | `timeout_seconds` 60, `max_calls` 4, `retry_wait_seconds` 2 (those of `baseline-001`) |
| `keyword_side` | As in `run.json`, without `candidates_per_list` |
| `maximum_place` | 200 |
| `candidates_per_list` | `[20, 50, 100]` |
| `audit` | The audit result, as in a run record |
| `budget_usd`, `spent_usd`, `tokens` (embedding input tokens), `cost_usd`, `seconds` | What the check spent and how long it took |
| `stand_ins` | `true` when made with stand-ins |

### `places.jsonl`, one line per question of the set, in its order

| Field | Content |
|---|---|
| `question_id` | |
| `status` | `listed`, or `left_out` when the embedding or a search failed or the time passed |
| `reason` | For `left_out`: one line, without a secret; else `null` |
| `gold` | List, one per gold article in the order of `article_ids`: `article_id`; `dense_place` and `keyword_place` (1 to 200, or `null` when beyond 200); `has_stem` (`true` when some passage of the article holds a stem of the question); `fused_place`, an object `{"20": p, "50": p, "100": p}`, each the place in the fused list of the first *N* places of both lists, or `null` |
| `tokens` | The embedding's input tokens |

The place of an article in a list is the smallest place of its passages. For `left_out`, `gold` lists the articles with every place `null` and `has_stem` `null`.

### `summary.json`

For each breakdown `all`, `single`, `multi` (constitution, Principle VIII), over the questions with status `listed`:

| Field | Content |
|---|---|
| `questions`, `left_out` | Counts |
| `dense_first_5_all_found` | Questions whose gold articles all have a dense place of at most 5; with the same question vectors, the baseline's `all_found` count (spec, FR-023) |
| `by_candidates` | For each of `"20"`, `"50"`, `"100"`: `all_in_dense`, `all_in_keyword`, `all_in_either` (each gold article within the first *N* places of at least one list), `all_in_both` (of both), `gold_in_fused_first_5` and `gold_articles` (the count of gold articles with a fused place of at most 5, of all gold articles), `all_in_fused_first_5` (questions) |
| `gold_without_stem` | Gold articles that no passage of their own holds a stem of the question for |

Each count is a whole number. Next to each count `<name>` of questions, that is `dense_first_5_all_found`, `all_in_dense`, `all_in_keyword`, `all_in_either`, `all_in_both` and `all_in_fused_first_5`, stands `<name>_share`: the count divided by the `questions` of the breakdown. Next to each count of gold articles stands its share of the gold articles: `gold_in_fused_first_5_share` is `gold_in_fused_first_5` divided by the `gold_articles` of the same *N*, and `gold_without_stem_share` is `gold_without_stem` divided by the number of gold articles of the listed questions of the breakdown, which is the `gold_articles` of each *N* (the same for 20, 50 and 100), so that no share is above 1. `questions`, `left_out` and `gold_articles` have no share. Each share is computed exactly as a fraction and written once as a floating-point number, as spec 2 writes its shares; `null` when the denominator is 0. *(Amended on 2026-11-30 after the code review of `f9cd878`: `gold_without_stem` counts gold articles, and divided by `questions` its share could be above 1.)* `depth.entry_of` makes the line of one question (contracts/records.md, "Python names"). `depth.summary_of(entries)` computes the summary from the entries; the check writes the summary it computes and compares it with a second computation from the written `places.jsonl` before it moves the files into place.

## The request file `runs.json`, kind `depth`

Spec 004's file `specs/<branch>/runs.json`, with one optional field (research.md, section 8):

| Field | Type | Rule |
|---|---|---|
| `runs[].kind` | string | `"run"` (the default: spec 004's entry, with `config` and `baseline`) or `"depth"` (no `config`, no `baseline`) |

The file of this feature: [runs.json](runs.json).

## Example data for the checks

| File | Content |
|---|---|
| `tests/data/configs/harness-hybrid.json` | `harness.json` with `name` `harness-hybrid` and `retrieval.method` `hybrid-rrf-v1`, the key placed after `top_k` |
| `tests/data/configs/harness-method-dense.json` | The same with `name` `harness-method-dense` and `retrieval.method` `dense` |
| `tests/data/configs/harness-method-unknown.json` | The same with `name` `harness-method-unknown` and `retrieval.method` `hybrid-rrf-v2` |

What the example gives: the spec's table for `hxb-002` and `hxa-004`. Six passages are fewer than any *N* the depth check reports, so every list of the example holds all six dense candidates, and the fused lists do not depend on *N*.

## The experiment config

`evals/configs/exp-hybrid.json`: the bytes of `evals/configs/baseline-001.json` with `"name": "exp-hybrid"` and the line `"method": "hybrid-rrf-v1"` added after `"top_k": 5` (with the comma that JSON needs), so that `diff` shows the name line and the `top_k` line changed and one line added.

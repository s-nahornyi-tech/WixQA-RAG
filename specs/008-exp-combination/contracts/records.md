# Contract: files

**Feature**: `008-exp-combination` | **Date**: 2026-11-30 | **Plan**: [../plan.md](../plan.md)

The fields are defined in [../data-model.md](../data-model.md); this file fixes their names, their order and the Python names.

## `evals/configs/exp-combination.json`

`evals/configs/baseline-001.json` with four values changed and one line added, nothing else, so that `diff` shows:

```diff
-  "name": "baseline-001",
-  "index": "wixqa-001",
+  "name": "exp-combination",
+  "index": "wixqa-002",
...
-    "top_k": 5
+    "top_k": 10,
+    "method": "hybrid-rrf-v1"
...
-    "enabled": false
+    "enabled": "ce-minilm-l6-n50"
```

Each value is byte for byte that of its experiment config: `"index": "wixqa-002",` of `exp-title.json`, `"top_k": 10` of `exp-k10.json`, `"method": "hybrid-rrf-v1"` of `exp-hybrid.json` (in the same place, after `top_k`), `"enabled": "ce-minilm-l6-n50"` of `exp-rerank-n50.json`. UTF-8, LF line endings, one final line feed, as the other configs.

## `run.json` of the combination run

As specs 2, 3, 004, 006 and 007 fix it, with:

```json
"experiment": null,
"combination": {
  "baseline": "20261129T223523Z-baseline",
  "changes": [
    {"parameter": "index", "baseline_value": "wixqa-001", "value": "wixqa-002", "experiment_run": "20261130T085525Z-exp-title"},
    {"parameter": "reranking.enabled", "baseline_value": false, "value": "ce-minilm-l6-n50", "experiment_run": "20261130T080441Z-exp-rerank-n50"},
    {"parameter": "retrieval.method", "baseline_value": null, "value": "hybrid-rrf-v1", "experiment_run": "20261130T093313Z-exp-hybrid"},
    {"parameter": "retrieval.top_k", "baseline_value": 5, "value": 10, "experiment_run": "20261130T004700Z-exp-k10"}
  ]
}
```

as the last two keys of `config`, in this order, and the keys of each item in the order shown. Besides: `pipeline_config` `exp-combination`; `reranking_recipe` and `reranking_runtime` as spec 007 writes them; `keyword_side` as spec 006 writes it, with `index` `wixqa-002`, `passages` 11656 and `candidates_per_list` 50; `config.index` `wixqa-002`, `config.retrieval.top_k` 10, `config.retrieval.method` `hybrid-rrf-v1`, `config.reranking.enabled` `ce-minilm-l6-n50`. Every other field has the form it has today.

The `run.json` of a run that is not a combination run has no key `combination`.

## An entry of `results.jsonl` with the method and a recipe

The fields of spec 3 with those of specs 006 and 007, no other: `candidates` after `retrieved`, `reranked` last, and in each item of `retrieved` the keys in this order:

```json
"retrieved": [
  {"article_id": "hx-002", "passage_no": 0, "similarity": 0.9, "dense_place": 1, "keyword_place": 2, "fused_score": 0.032522474881015334, "score": 6.0},
  ...
],
"candidates": {
  "dense": [{"article_id": "hx-002", "passage_no": 0, "similarity": 0.9}, ...],
  "keyword": [{"article_id": "hx-001", "passage_no": 0, "keyword_rank_value": 0.1}, ...]
},
...
"reranked": [
  {"article_id": "hx-002", "passage_no": 0, "score": 6.0, "retrieved_position": 1},
  ...
]
```

(The numbers are illustrations.)

## `specs/008-exp-combination/runs.json`

The request file of [../data-model.md](../data-model.md), "The request file", in spec 004's form; its content is fixed there. The label `run:exp-combination` reads it.

## `experiment.md`, the line that the checks read

``- Combination run: `<run id>` `` in section 6, once the record is on the branch; until then `- Combination run: not made yet`, which the expression of AC-010 does not match. The line stands once (FR-028, the second departure from the template).

## Python names

| Name | Kind | Contract |
|---|---|---|
| `runs.experiment_against(config, baseline, runs_dir, sets_dir)` | function | Unchanged: spec 004's contract. It knows nothing of measuring runs; for two or more parameters it returns `None` and the line of row g, as before |
| `runs.against_baseline(config, baseline, runs_dir=None, sets_dir=None)` | function | Step 10a with row g as [../data-model.md](../data-model.md) gives it. Returns `(experiment, combination, reasons)`: exactly one of the three is not `None` or not empty. `experiment` is spec 004's block for one changed parameter; `combination` is the combination entry for two or more, each with one measuring run; `reasons` every reason line of the step in the order of the data model. Reads files only; imports neither the store nor a provider |
| `runs.measuring_runs(baseline, of_baseline, config, parameters, runs_dir, sets_dir)` | function | Returns a `dict` with one key per dotted path of `parameters`, inserted in the order of `parameters`; the value of each key is the list of the identifiers of its measuring runs in `runs_dir`, sorted, empty when it has none ([../data-model.md](../data-model.md), "The measuring run"). `of_baseline` and `config` are the two `config` objects. Reads files only |
| `runs.config_differences(first, second)` | function | As before, with `combination` left out as `experiment` is |
| `runs` difference 22 | check | [../data-model.md](../data-model.md), "Difference 22"; the texts of contracts/cli.md |
| `making.command(..., baseline=None)` | function | Calls `runs.against_baseline` at step 10a when `baseline` is not `None`; prints and records as [cli.md](cli.md) shows |
| `pipeline._answer` | function | Asks `Settings.retrieve` for the recipe's `candidates` passages when `Settings.reranker` is set, and for `retrieval.top_k` otherwise, as it asks `Settings.search` |
| `pipelineconfig.read` | function | No longer refuses `retrieval.method` with a recipe in `reranking.enabled`; every other rule unchanged |

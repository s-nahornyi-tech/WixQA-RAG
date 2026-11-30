# Contract: files

**Feature**: `006-exp-hybrid-search` | **Date**: 2026-11-30 | **Plan**: [../plan.md](../plan.md)

## `evals/configs/exp-hybrid.json`

`evals/configs/baseline-001.json` with its name changed and one line added, so that `diff` shows:

```diff
-  "name": "baseline-001",
+  "name": "exp-hybrid",
...
-    "top_k": 5
+    "top_k": 5,
+    "method": "hybrid-rrf-v1"
```

## `run.json` of the experiment run

As specs 2, 3 and 004 fix it, with:

```json
"config": {
  "retrieval": {"similarity": "cosine", "search": "exact", "top_k": 5, "method": "hybrid-rrf-v1"},
  "experiment": {
    "baseline": "20261129T223523Z-baseline",
    "parameter": "retrieval.method",
    "baseline_value": null,
    "value": "hybrid-rrf-v1"
  }
},
"keyword_side": {
  "method": "hybrid-rrf-v1",
  "index": "wixqa-001",
  "text_search_configuration": "english",
  "passages": 11656,
  "passages_without_stems": 0,
  "candidates_per_list": 50,
  "postgresql": "18.7 (Debian 18.7-1.pgdg12+2)"
}
```

The values of `passages_without_stems`, `candidates_per_list` and `postgresql` are illustrations: the first is what the run counts, the second the owner's value of FR-002, the third what the server reports. `pipeline_config` is `exp-hybrid`. `baseline_value` `null` means that the baseline has no `retrieval.method` (data-model.md, "The setting `retrieval.method`").

## An entry of `results.jsonl` of a hybrid run

The entry of `hxb-002` in the example. The keyword rank values are illustrations; each `fused_score` is `float` of the exact score (for `hx-006`, 1/66 + 1/61 = 127/4026):

```json
{
  "question_id": "hxb-002",
  "status": "call_limit",
  "retrieved_list": ["hx-002", "hx-006", "hx-003"],
  "generation_list": ["hx-002", "hx-006", "hx-003"],
  "retrieved": [
    {"article_id": "hx-002", "passage_no": 0, "similarity": 0.5345224838248488, "dense_place": 2, "keyword_place": 2, "fused_score": 0.03225806451612903},
    {"article_id": "hx-006", "passage_no": 0, "similarity": 0.0, "dense_place": 6, "keyword_place": 1, "fused_score": 0.03154495777446597},
    {"article_id": "hx-003", "passage_no": 0, "similarity": 0.8017837257372732, "dense_place": 1, "keyword_place": null, "fused_score": 0.01639344262295082}
  ],
  "candidates": {
    "dense": [
      {"article_id": "hx-003", "passage_no": 0, "similarity": 0.8017837257372732},
      {"article_id": "hx-002", "passage_no": 0, "similarity": 0.5345224838248488},
      {"article_id": "hx-001", "passage_no": 0, "similarity": 0.2672612419124244},
      {"article_id": "hx-004", "passage_no": 0, "similarity": 0.0},
      {"article_id": "hx-005", "passage_no": 0, "similarity": 0.0},
      {"article_id": "hx-006", "passage_no": 0, "similarity": 0.0}
    ],
    "keyword": [
      {"article_id": "hx-006", "passage_no": 0, "keyword_rank_value": 0.0065},
      {"article_id": "hx-002", "passage_no": 0, "keyword_rank_value": 0.0024}
    ]
  }
}
```

The other fields of the entry are spec 3's. The field order within `retrieved[]` and `candidates` is the order above.

## `evals/diagnostics/<id>/`

`depth.json`, `places.jsonl` and `summary.json` of data-model.md, "The result of a depth check". UTF-8 JSON and JSON Lines, two-space indentation for the JSON files, as the run records. The directory is not a run registry: `run check`, `run compare` and `run report` do not read it.

## `specs/006-exp-hybrid-search/runs.json`

```json
{
  "runs": [
    {"name": "depth", "kind": "depth"},
    {"name": "exp-hybrid", "config": "exp-hybrid", "baseline": true}
  ]
}
```

## `experiment.md` and `spec.md`, the lines that the checks read

| Line | Form | Written |
|---|---|---|
| The experiment run | ``- Experiment run: `<run id>` `` (experiment.md, section 6) | When the record of `exp-hybrid` is on the branch |
| The depth check | ``- Depth check: `<id>` `` (experiment.md, section 6) | When the result is on the branch |
| *N* in the spec | FR-002, step 1: `*N* = <whole number>, chosen by the owner on <YYYY-MM-DD> from the depth check `<id>`` in place of `*N* = not chosen yet` | By the amendment of FR-027 |
| *N* in the experiment document | Section 2, the recipe, step 1: the same words | By the same amendment |

## Python names

| Name | Kind | Contract |
|---|---|---|
| `hybrid.METHOD`, `hybrid.CONSTANT`, `hybrid.TEXT_SEARCH_CONFIGURATION`, `hybrid.CANDIDATES_PER_LIST` | constants | data-model.md, "The recipe" |
| `hybrid.fuse(dense, keyword)` | function | Steps 3 and 4 of FR-002; lists of `(article_id, passage_no)`; returns the fused list with places and exact scores |
| `hybrid.article_place(items, article_id)` | function | The smallest place of a passage of the article in a list of items, or `None` |
| `store.make_keyword_side`, `store.keyword_search`, `store.drop_keyword_side` | functions | data-model.md, "The keyword side" |
| `pipeline.Settings.search` | callable | Unchanged: `search(vector, top_k, time_left)` returning `Passage` values (spec 3). A run of the method `dense` sets only this one |
| `pipeline.Settings.retrieve` | callable or `None` | New, with the default `None`: `retrieve(question, vector, top_k, time_left)` returning a `Retrieval` of `passages` and `candidates`. A run of the method `hybrid-rrf-v1` sets it, and the pipeline then calls it in place of `search`; when it is `None`, the pipeline calls `search` and writes the entry as today |
| `pipeline.Passage` | value | Gains `dense_place`, `keyword_place`, `fused_score`, all `None` for dense; an entry writes them only when they are not `None` |
| `depth.command(...)` | function | The command `retrieval depth` |
| `depth.entry_of(question_id, gold, dense, keyword, has_stem)` | function | The line of `places.jsonl` of one listed question: `gold` its gold article ids in order; `dense` and `keyword` its two lists to 200 places as `(article_id, passage_no)`; `has_stem` a mapping from each gold article id to `true` or `false`. It computes every place, the fused places for 20, 50 and 100 included, with `hybrid.fuse` and `hybrid.article_place` |
| `depth.summary_of(entries)` | function | The summary of data-model.md from the entries |

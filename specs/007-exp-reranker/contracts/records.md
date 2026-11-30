# Contract: files

**Feature**: `007-exp-reranker` | **Date**: 2026-11-30 | **Plan**: [../plan.md](../plan.md)

The fields are defined in [../data-model.md](../data-model.md); this file fixes their names, their order and the Python names.

## `evals/configs/exp-rerank-n50.json`

`evals/configs/baseline-001.json` with two values changed and nothing else, so that `diff` shows two lines:

```diff
-  "name": "baseline-001",
+  "name": "exp-rerank-n50",
...
-    "enabled": false
+    "enabled": "ce-minilm-l6-n50"
```

## `evals/rerankers/ce-minilm-l6-n50.json`

The keys in this order; the two `sha256` values are written by T006 from the job of T005, and the file is created only then.

```json
{
  "name": "ce-minilm-l6-n50",
  "reranker": {
    "kind": "cross-encoder",
    "repository": "cross-encoder/ms-marco-MiniLM-L6-v2",
    "revision": "233902d25c440f23af6f7d6e94d2946bac0bee0a",
    "files": [
      {"path": "onnx/model.onnx", "role": "model", "bytes": 91011230, "sha256": "<from T005>"},
      {"path": "tokenizer.json", "role": "tokenizer", "bytes": 711396, "sha256": "<from T005>"}
    ]
  },
  "runtime": {
    "name": "onnxruntime",
    "execution_provider": "CPUExecutionProvider",
    "intra_op_threads": 4,
    "inter_op_threads": 1,
    "execution_mode": "sequential",
    "graph_optimization": "all",
    "pairs_per_pass": 1
  },
  "candidates": 50,
  "input": {"order": "question, passage", "passage_text": "as-indexed", "max_tokens": 512, "truncation": "only_second"},
  "score": "logits[0]",
  "ties": "earlier-retrieved-first",
  "to_generation": "first-top_k"
}
```

If the bytes that T005 reports differ from those above, which the Hugging Face API gave on 2026-11-30, the work stops and the owner is told: the revision would not be what the spec approved.

## `run.json` of the experiment run

As specs 2, 3 and 004 fix it, with:

```json
"experiment": {
  "baseline": "20261129T223523Z-baseline",
  "parameter": "reranking.enabled",
  "baseline_value": false,
  "value": "ce-minilm-l6-n50"
}
```

and, after `stand_ins`, the two fields `reranking_recipe` (the recipe record above, as read) and `reranking_runtime` (`{"onnxruntime": "1.32.0", "tokenizers": "0.23.3", "numpy": "2.5.5"}`, the versions installed; the values shown are those of the lock file planned in research.md, section 2). `pipeline_config` is `exp-rerank-n50`. Every other field has the form it has today.

## An entry of `results.jsonl` of a run with a recipe

The fields of spec 3, with `score` as the fourth key of each item of `retrieved` and `reranked` after `generation_usage`:

```json
"retrieved": [
  {"article_id": "hx-001", "passage_no": 0, "similarity": 0.9, "score": 3.0},
  ...
],
...
"reranked": [
  {"article_id": "hx-002", "passage_no": 0, "score": 6.0, "retrieved_position": 2},
  {"article_id": "hx-003", "passage_no": 0, "score": 5.0, "retrieved_position": 3},
  {"article_id": "hx-004", "passage_no": 0, "score": 4.0, "retrieved_position": 4}
]
```

(The entry of `hxa-001` in AC-001; the similarities are illustrations.)

## `experiment.md`, the line that the checks read

``- Experiment run: `<run id>` `` in section 6, once the record is on the branch; until then `- Experiment run: not made yet`, which the expression of AC-009 does not match.

## Python names

| Name | Kind | Contract |
|---|---|---|
| `reranking.Recipe` | value | The fields of the recipe record; `stand_in` (bool); `candidates` |
| `reranking.read_recipe(name, rerankers_dir, stand_in)` | function | The recipe of that name: from `stand_in` (a `standin.StandIns`) when given, else from `rerankers_dir`. Raises `reranking.UnknownRecipe` or `reranking.NotSound`; each of the three exceptions of the module (`UnknownRecipe`, `NotSound`, `NotReady`) carries its one-line text as `.reason`, as `pipelineconfig.NotSound` does |
| `reranking.ready(recipe, models_dir)` | function | A `Reranker` for the recipe: the stand-in reranker for a stand-in recipe, reading no models directory; for a real one, checks the files and opens the runtime, importing `onnxruntime`, `tokenizers` and `numpy` only here, and opening the model with `onnxruntime.InferenceSession(path, sess_options=<the options of the recipe>, providers=["CPUExecutionProvider"])`, looked up on the module when `ready` runs, so that a test may put a subclass in its place. Raises `reranking.NotReady` |
| `Reranker.score(question, text, *, article_id=None, position=0) -> float` | method | The score of one pair. `text` is the passage text; `article_id` the candidate's article id when known; `position` its place among the candidates, counted from 0. The model reranker reads `question` and `text` only; the stand-in reads `question`, `article_id` and `position` (data-model.md, "The stand-in reranker"). The pipeline passes all four; `rerank check` passes `question`, `text` and `position`, since it scores texts |
| `reranking.reranked(passages, scores, top_k)` | function | Returns the pair `(order, first)`: `order` the whole list of passages by score descending and retrieved position ascending, `first` its first `top_k` (all of them when there are fewer). Changes neither argument |
| `reranking.fetch(recipe, models_dir, opener)` | function | The work of `rerank fetch`: prints every line of contracts/cli.md, "`rerank fetch`", the verdict line included, and returns the exit code of that table. `opener` is called as `urllib.request.urlopen` is, with the address; the standard library's in use, a stand-in in tests |
| `reranking.installed_versions()` | function | `reranking_runtime` |
| `rerankcheck.command(config_file, set_version, models_dir, stand_in, data_dir, sets_dir)` | function | The command `rerank check`, called by `cli.py`; prints its lines and returns its exit code. It reaches the reranker through `reranking.ready`, looked up on the module `reranking` when the command runs, as `making.command` does |
| `making.examined_data(name, question_set, data_dir, sets_dir)` | function | Step 8 of the steps before a run: the data directory passes the dataset check and the question set its check. Returns the data directory, its manifest and the question set; when a check does not hold, prints the differences, the reason and the verdict line of the command `name`, and returns its exit code. Used by `run make` and `rerank check` |
| `making.question_texts(directory, manifest)` | function | The text of every question of the question parts of a data directory, as published, under its question identifier. Used by `run make` and, for the longest question, by `rerank check` |
| `store.longest_passages(connection, index, n)` | function | The `n` passage texts of the index with the most bytes, ties by article id then passage number |
| `pipeline.Settings.reranker` | field | The `Reranker` of the run, or `None` without a recipe |
| `runs` difference 21 | check | data-model.md, "Difference 21" |

`reranking.py` imports neither the store nor a provider; it imports the runtime only inside `ready`.

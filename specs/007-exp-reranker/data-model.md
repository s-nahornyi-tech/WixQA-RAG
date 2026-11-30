# Data Model: Experiment 4, a reranker over a wider set of candidates

**Feature**: `007-exp-reranker` | **Date**: 2026-11-30 | **Plan**: [plan.md](plan.md)

Only what this feature adds or changes. The run record, the pipeline config and the steps before a run are those of specs 2, 3 and 004 ([spec 2 data-model.md](../002-evaluation-harness/data-model.md), [spec 3 data-model.md](../003-end-to-end-skeleton/data-model.md), spec 004's data-model.md). No run exists; every number below is a value of the spec, a recorded fact, or example data written by hand.

## Overview

| Entity | Where | Written by | Read by |
|---|---|---|---|
| Recipe record | `evals/rerankers/<name>.json` | An agent, in a pull request; the digests from the job of `rerank:digests` | `run make`, `rerank fetch`, `rerank check` |
| Stand-in reranker | `tests/data/stand-in/rerank.json` | The testing agent | `run make --stand-in`, `rerank check --stand-in` |
| Model files | `data/models/<recipe>/<path>`, outside version control | `rerank fetch`, on the runner | Step 10b; `rerank check` |
| Run record with a recipe | `evals/runs/<run id>/`, spec 2's three files with the additions below | `run make`, once | `run check`, `run report`, `run compare` |
| Request file | `specs/007-exp-reranker/runs.json`, spec 004's form | The spec agent | The workflow |
| Experiment config | `evals/configs/exp-rerank-n50.json` | The coding agent | `run make`, the workflow |

## The setting `reranking.enabled`

The rule of spec 3's data-model.md for this field changes; every other field of a pipeline config keeps its rule.

| Field | Type | Rule | `baseline-001` | `exp-rerank-n50` |
|---|---|---|---|---|
| `reranking.enabled` | `false` or string | `false`: no reranker. A string: the name of a recipe, lower-case letters, digits and single hyphens, and neither `false` nor `true`, so that a boolean written as text is not sound, as spec 3's rule has it. Which names are known is decided at step 4b, not by the form | `false` | `"ce-minilm-l6-n50"` |

The meaning of two fields is read as FR-005 says, with the same values: `retrieval.top_k` is the number of passages passed to generation, and the number of candidates when there is no recipe; `context.passages` `all-retrieved` is every passage that retrieval hands on: the retrieved list without a recipe, the first k of the reranked order with one.

## The recipe record

`evals/rerankers/ce-minilm-l6-n50.json`, UTF-8 JSON. The run copies it into `run.json` as `reranking_recipe`.

| Field | Type | Value for `ce-minilm-l6-n50` |
|---|---|---|
| `name` | string | `ce-minilm-l6-n50`; equal to the file name without `.json` |
| `reranker.kind` | string | `cross-encoder` |
| `reranker.repository` | string | `cross-encoder/ms-marco-MiniLM-L6-v2` |
| `reranker.revision` | string | `233902d25c440f23af6f7d6e94d2946bac0bee0a` |
| `reranker.files` | list of objects | One per file: `path` (in the revision), `role` (`model` or `tokenizer`), `bytes`, `sha256`. `onnx/model.onnx`, `model`, 91,011,230 bytes; `tokenizer.json`, `tokenizer`, 711,396 bytes. The `sha256` values are written by T006 from the job of T005; until then the file does not exist |
| `runtime.name` | string | `onnxruntime` |
| `runtime.execution_provider` | string | `CPUExecutionProvider` |
| `runtime.intra_op_threads` | integer | 4 |
| `runtime.inter_op_threads` | integer | 1 |
| `runtime.execution_mode` | string | `sequential` |
| `runtime.graph_optimization` | string | `all` |
| `runtime.pairs_per_pass` | integer | 1 |
| `candidates` | integer | 50 |
| `input.order` | string | `question, passage` |
| `input.passage_text` | string | `as-indexed`: the text of the passage as the index stores it, without url or title |
| `input.max_tokens` | integer | 512 |
| `input.truncation` | string | `only_second`: the passage is shortened, the question kept |
| `score` | string | `logits[0]`: the single output, a 32-bit float |
| `ties` | string | `earlier-retrieved-first` |
| `to_generation` | string | `first-top_k` |

Rules:

1. Every field is required; no other field, at any level and in any file object. A record that breaks a rule of this list makes the config that names it not sound at step 4b, and the reason starts with `the reranking recipe <name> is not sound: ` and names the field. `name` is the name of the file without `.json`.
2. A recipe record is never changed once a run has used it (FR-002). A change is a new file with a new name.
3. `candidates` is a whole number of 1 or more; a config whose `retrieval.top_k` is above `candidates` is not sound (FR-001; AC-004).
4. The fields that the code carries out in one way only accept that one value, exactly as the table gives it: `reranker.kind` `cross-encoder`, `runtime.name` `onnxruntime`, `runtime.execution_provider` `CPUExecutionProvider`, `runtime.execution_mode` `sequential`, `runtime.graph_optimization` `all`, `runtime.pairs_per_pass` 1, `input.order` `question, passage`, `input.passage_text` `as-indexed`, `input.truncation` `only_second`, `score` `logits[0]`, `ties` `earlier-retrieved-first`, `to_generation` `first-top_k`. Any other value is not sound: the record would state a recipe that no run follows.
5. `reranker.repository` is a text that is not empty; `reranker.revision` is 40 lower-case hexadecimal characters; `runtime.intra_op_threads`, `runtime.inter_op_threads` and `input.max_tokens` are whole numbers of 1 or more.
6. `reranker.files` is a list of file objects with exactly the four fields `path`, `role`, `bytes`, `sha256`: `path` a relative path, each path once; `role` `model` or `tokenizer`, with exactly one file of each role; `bytes` a whole number of 1 or more; `sha256` 64 lower-case hexadecimal characters. So a record without a digest, or with a placeholder in its place, is not sound.

## The stand-in reranker

`tests/data/stand-in/rerank.json`:

```json
{
  "recipes": [
    {"name": "stand-in-rerank-n6", "candidates": 6},
    {"name": "stand-in-rerank-n2", "candidates": 2}
  ],
  "questions": [
    {"question": "<the text of hxa-001>", "scores": {"hx-001": 3, "hx-002": 6, "hx-003": 5, "hx-004": 4, "hx-005": 2, "hx-006": 1}},
    {"question": "<the text of hxa-002>", "scores": {"hx-001": 5, "hx-002": 6, "hx-003": 4, "hx-004": 3, "hx-005": 2, "hx-006": 1}}
  ]
}
```

The texts are those of `hxa-001` and `hxa-002` in `tests/data/harness/`. A stand-in recipe has no files and no runtime: it scores a pair from the table, by the question's text and the candidate's article id; a pair that the table does not name, or that comes without an article id (as in `rerank check`, which scores texts), gets 6 minus the position of the pair, counted from 0: in a run its position in the retrieved list, in `rerank check` its place among the passages it scores. It makes no model call and costs nothing. Its recipe record in `run.json` is the object of its row, with `"stand_in": true`.

## The steps before a run

Two steps are added to spec 3's "The steps before a run" (and to step 10a of spec 004). A run whose config has `reranking.enabled` `false` passes both without a line or a check, so nothing changes for it (FR-007).

| Step | Holds when | Verdict otherwise | Reason line |
|---|---|---|---|
| 4b, after 4 | `reranking.enabled` names a known recipe (with `--stand-in`: a recipe of the stand-in file; without: a file of `evals/rerankers/` under the current directory, as `evals/runs/` is), the recipe record follows its rules, and `retrieval.top_k` is not above its `candidates` | Refused | `the config <FILE> has a reranking.enabled that names no reranking recipe: <name>`; `the reranking recipe <name> is not sound: <what>`; `the config <FILE> has a reranking.enabled whose recipe <name> has <N> candidates, fewer than k = <k>` |
| 10b, after 10a | For a recipe that is not a stand-in: the runtime is installed; every file of the recipe is in the models directory and matches its `bytes` and `sha256`; the runtime opens the model with the settings of the recipe | Not carried out | `the runtime of the reranker is not installed: uv sync --extra rerank`; `the file <path> of the reranking recipe <name> is missing in <models directory>`, where the models directory is the one given with `--models-dir`, or `data/models`, as typed; `the file <path> of the reranking recipe <name> does not match its recorded digest`; `the reranker <name> could not be opened (<type of the error>)` |

When step 10b holds, the command prints `reranking: <name>, <N> candidates, first <k> to generation` after `index:` and its other lines (contracts/cli.md).

## What a question does

Spec 3's table "How a question ends", with one step between "Search the index" and "Compose the context":

| Step | Way out | Status | What the entry holds |
|---|---|---|---|
| Search the index | As in spec 3; it asks for `candidates` passages instead of `top_k` | | |
| Rerank the candidates | The time limit passes before the last pair is scored; the reason is `the time limit of <T> seconds passed during the reranking of the candidates` | `timeout` | The retrieved list and `retrieved` without scores; no generation list, no context, no `reranked` |
| | The runtime fails for a pair | `error` | The same, and a reason |
| | Every pair is scored | Go on | The scores, the reranked order; the first `top_k` are the passages of the request |
| Compose the context, send the request | As in spec 3, with the first `top_k` of the reranked order | | `reranked` is set when the generation list comes into being |

The reranking is not a model call: `model_calls` counts the embedding and generation calls only (FR-011).

## Additions to the run record

### `run.json`

| Field | Type | Present | Meaning |
|---|---|---|---|
| `reranking_recipe` | object | Only when `config.reranking.enabled` is a string | The recipe record as read at step 4b, or the stand-in row |
| `reranking_runtime` | object | The same; `null` for a stand-in recipe | The installed versions: `onnxruntime`, `tokenizers`, `numpy`, read from the installed packages' metadata |

### An entry of `results.jsonl`

| Field | Type | Present | Meaning |
|---|---|---|---|
| `retrieved[].score` | number | In a run with a recipe, when the question's candidates were all scored | The score of that candidate |
| `reranked` | list of objects, or `null` | In a run with a recipe: a list when the generation list exists, `null` otherwise | One per passage of the generation list, in its order: `article_id`, `passage_no`, `score`, `retrieved_position` (counted from 1) |

An entry of a run without a recipe has neither field and no `score` key, so its bytes are those of spec 3 (FR-007).

### The check of a run record: difference 21

Added to spec 2's table, for a run whose `config.reranking.enabled` is a string; examined when `run.json` and the entries can be read:

| # | Difference |
|---|---|
| 21 | `reranking_recipe` is absent, or its `name` is not `config.reranking.enabled`; a retrieved list has more than `candidates` items; an entry with a generation list lacks a score of a retrieved item or `reranked`; the generation list is not the article ids of the first `top_k` candidates of the order by score descending and retrieved position ascending; `reranked` does not name those candidates with their scores and positions. Each is reported with the question: `<question id>: the generation list is not the first <k> of its reranked order` |

## The request file

`specs/007-exp-reranker/runs.json`, in the form of spec 004's data-model.md, "The request file `runs.json`":

```json
{
  "runs": [
    {"name": "exp-rerank-n50", "config": "exp-rerank-n50", "baseline": true}
  ]
}
```

## Example data for the checks

Written by hand; the content is in the spec's "Acceptance Checks".

| File | Content |
|---|---|
| `tests/data/stand-in/rerank.json` | Above |
| `tests/data/configs/harness-rerank.json` | `harness.json` with `name` `harness-rerank` and `reranking.enabled` `stand-in-rerank-n6` |
| `tests/data/configs/harness-rerank-k4.json` | `harness-rerank.json` with `name` `harness-rerank-k4` and `retrieval.top_k` 4 |
| `tests/data/configs/harness-rerank-unknown.json` | `harness.json` with `name` `harness-rerank-unknown` and `reranking.enabled` `no-such-recipe` |
| `tests/data/configs/harness-rerank-n2.json` | `harness.json` with `name` `harness-rerank-n2` and `reranking.enabled` `stand-in-rerank-n2` |

What the example gives is the table of the spec: on the generation list `hxa-002` is gained and `hxa-001` lost; the retrieved lists of six hold every gold article; statuses and costs are those of spec 3's example.

## The experiment config

`evals/configs/exp-rerank-n50.json`: the bytes of `evals/configs/baseline-001.json` with `"name": "exp-rerank-n50"` and `"enabled": "ce-minilm-l6-n50"`, in the same key order and layout, so that `diff` of the two files shows exactly two lines.

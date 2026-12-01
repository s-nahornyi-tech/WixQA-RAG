# Data Model: The combination run, the four retrieval changes together

**Feature**: `008-exp-combination` | **Date**: 2026-11-30 | **Plan**: [plan.md](plan.md)

Only what this feature adds or changes. The run record, the pipeline config and the steps before a run are those of specs 2, 3, 004, 006 and 007 ([spec 2 data-model.md](../002-evaluation-harness/data-model.md), [spec 3 data-model.md](../003-end-to-end-skeleton/data-model.md), [spec 004 data-model.md](../004-exp-more-passages/data-model.md), [spec 006 data-model.md](../006-exp-hybrid-search/data-model.md), [spec 007 data-model.md](../007-exp-reranker/data-model.md)). Reasons: [research.md](research.md). No run of this feature exists; every number below is a value of the spec, a recorded fact, or example data written by hand.

## Overview

| Entity | Where | Written by | Read by |
|---|---|---|---|
| Combination config | `evals/configs/exp-combination.json` | The coding agent | `run make`, the workflow |
| Measuring run | A run of the registry, `evals/runs/<run id>/`, already recorded | `run make`, by specs 004 to 007 | Step 10a of `run make`; difference 22 |
| Combination entry | `config.combination` of `run.json` of a combination run | `run make`, once | `run check` (difference 22); readers |
| Run record of the combination run | `evals/runs/<run id>/`, spec 2's three files | `run make`, once, on GitHub Actions | `run check`, `run report`, `run compare` |
| Request file | `specs/008-exp-combination/runs.json`, spec 004's form | The spec agent | The workflow |
| Example configs | `tests/data/configs/harness-titled.json`, `harness-combination.json`, `harness-combination-unmeasured.json`, `harness-hybrid-rerank-n2.json` | The testing agent | The checks |

## The combination config

`evals/configs/exp-combination.json`: the bytes of `evals/configs/baseline-001.json` with five changes and nothing else (FR-001), each value that of its experiment config:

| Line of `baseline-001.json` | In `exp-combination.json` | From |
|---|---|---|
| `"name": "baseline-001",` | `"name": "exp-combination",` | |
| `"index": "wixqa-001",` | `"index": "wixqa-002",` | `exp-title.json` |
| `"top_k": 5` | `"top_k": 10,` | `exp-k10.json` (with the comma that the next line needs) |
| (none) | `"method": "hybrid-rrf-v1"`, added after `top_k` | `exp-hybrid.json`, same place |
| `"enabled": false` | `"enabled": "ce-minilm-l6-n50"` | `exp-rerank-n50.json` |

So `diff` of the two files shows four lines changed and one added, in the same key order and layout. Its leaves differ from those of `baseline-001` in exactly `index`, `reranking.enabled`, `retrieval.method` and `retrieval.top_k`, the order of `config_differences` (AC-008).

## Step 10a, row g, for two or more parameters

Spec 004's step 10a is unchanged in rows a to f and in their lines. Row g becomes:

| # | Holds when | Reason line otherwise | Examined when |
|---|---|---|---|
| g | The configs differ in at most one parameter, or they differ in two or more and every changed parameter has exactly one measuring run in the runs directory of the run | `the config differs from the baseline <ID> in <k> parameters: <p1>, <p2>, …; an experiment run differs in exactly one` (spec 004, unchanged), then, when at least one changed parameter has a measuring run, one line of the table below for each changed parameter that does not have exactly one, in the order of the dotted paths | As e |

| A changed parameter has | Reason line |
|---|---|
| No measuring run | `no experiment run on the baseline <ID> measured <path> with these values: <baseline value as JSON> -> <value as JSON>` |
| Two or more | `more than one experiment run on the baseline <ID> measured <path> with these values: <baseline value as JSON> -> <value as JSON>; the runs are <run id>, <run id>, …`, the identifiers sorted |

When no changed parameter has a measuring run, row g's line is the only line about the parameters, word for word as before this feature (FR-004). When rows a to f give lines too, they come first, in their order; row g and the lookup of the measuring runs are still examined whenever spec 004 examines row g, and when every changed parameter has exactly one measuring run, row g holds and gives no line (the order in full: contracts/cli.md, "The refusals of AC-005"). Every refusal ends with `run make: refused`, exit code 2; nothing is retrieved, no model is called and nothing is written.

When row g holds with two or more parameters, the run is a *combination run*. The step prints, after `audit outcome:` and `keyword side:`, and before `reranking:` and the bounds:

```text
baseline: <ID>
combination: <n> parameters
changed parameter: <path>, <baseline value as JSON> -> <value as JSON>, measured by <run id>
```

one `changed parameter:` line per parameter, in the order of the dotted paths, and the record's `config.experiment` is `null` and `config.combination` is the entry below. With zero or one parameter, the step does what spec 004 says, and prints and writes exactly what it did.

## The measuring run of a changed parameter

For a changed parameter *p* of a run naming the baseline *B*, a run *M* of the runs directory (a directory whose name is a run identifier, as the check of the registry counts them) is a measuring run when (FR-003; research.md, section 3):

1. *M* is not *B*;
2. `run.json` of *M* can be read, and its `config.experiment` is an object with `baseline` = *B*, `parameter` = *p*, `baseline_value` the same JSON value as the leaf *p* of *B*'s config (`null` when absent there), and `value` the same JSON value as the leaf *p* of the config of the run being made (`null` when absent);
3. the record of *M* passes its whole check (every difference, 22 included, as FR-003 and FR-007 require), and is complete. A run is never examined again inside its own check, so two records that name each other cannot make the check loop (amended after the code review of d3cc37b).

Steps 1 and 2 read `run.json` only; step 3 is made only for the runs that pass them. A run that fails any step is neither counted nor named. `runs.measuring_runs` gives, for the changed parameters it is asked about, a mapping from each dotted path to the sorted identifiers of its measuring runs, empty when it has none (contracts/records.md).

## The combination entry

`config.combination` of `run.json`, after `config.experiment`, only in a combination run:

| Field | Type | Content |
|---|---|---|
| `baseline` | string | The run identifier of the baseline |
| `changes` | list of objects | One per changed parameter, in the order of the dotted paths, at least two |
| `changes[].parameter` | string | The dotted path of the parameter |
| `changes[].baseline_value` | any JSON value | Its value in the baseline's config; `null` when absent there |
| `changes[].value` | any JSON value | Its value in the config of this run |
| `changes[].experiment_run` | string | The run identifier of its measuring run |

Rules:

1. In a combination run, `config.experiment` is `null`.
2. The record of any other run has no key `combination` in `config`.
3. `combination` is not a parameter: `config_differences` and the leaves of a config leave it out, as they leave out `experiment`.

For the combination run of the study the entry is:

```json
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

## The check of a run record: difference 22

Added to spec 2's table of differences, examined for a record whose `config` has the key `combination`, when `run.json` can be read; every other record is checked exactly as before (FR-007):

| # | Difference |
|---|---|
| 22 | The combination entry is not of the form of the table above (an object with exactly `baseline` and `changes`; each item with exactly its four fields, `parameter` and `experiment_run` texts; the parameters in the order of their dotted paths, each once; at least two); `config.experiment` is not `null`; the run is not on a golden set; the baseline does not exist, does not pass its check, is incomplete, or is on another question set or another record of it (the lines of differences 13, 14 and 20); the config differs from the baseline's in a parameter that the entry does not name, or not in one that it names; a recorded `baseline_value` or `value` is not the value of the respective config; a named `experiment_run` does not exist, does not pass its check, is incomplete, or is not an experiment run on that baseline that changed that parameter with those two values |

The words of each line are in contracts/cli.md, "`run check`". The baseline and the measuring runs are looked for in the baselines directory when one is given (`run make` checking a new record next to the registry), otherwise in the runs directory of the record. The check does not look for further measuring runs.

`run check --run ID` of a combination run prints `baseline: <ID>` and `combination: <n> parameters` after the lines of the question set, where it prints `baseline:` for an experiment run.

## The setting `retrieval.method` with a reranking recipe

The row of spec 006's data model that refused `retrieval.method` with `reranking.enabled` other than `false` no longer applies (FR-008). A config with `"method": "hybrid-rrf-v1"` and a recipe in `reranking.enabled` is sound when each of the two is sound by its own rules (spec 006, "The setting `retrieval.method`"; spec 007, step 4b, with `retrieval.top_k` not above the recipe's `candidates`).

## What a question does with the method and a recipe

Spec 006's steps of one question, with *n* = `hybrid.CANDIDATES_PER_LIST` (50), N = the recipe's `candidates`, k = `retrieval.top_k` (FR-009, FR-010):

| Step | What | Way out |
|---|---|---|
| 1, 2 | The dense list of *n* and the keyword list of up to *n*, over the index of the config | A failure or the time limit: `error` or `timeout`, no lists, `candidates` `null` (spec 006) |
| 3, 4 | The fused list, 50 to 100 passages on `wixqa-002` | |
| 5 with a recipe | The first N of the fused list are the retrieved list, in the fused order, each with `dense_place`, `keyword_place`, `fused_score` | |
| Rerank | Each of the N scored once, in the fused order, from the passage text as the index stores it | The time limit or a failure: `timeout` or `error`, with the retrieved list and `retrieved` without scores; no generation list, no context, `reranked` `null` (spec 007) |
| To generation | The first k by score, equal scores by the earlier place in the fused list, in one request, each passage whole, in the layout of the baseline | As spec 3 |

Without a recipe, step 5 is spec 006's: the first k of the fused list go to generation. Without the method, the search is spec 007's.

## An entry of `results.jsonl` with the method and a recipe

No field is added (FR-012). The entry has the fields of spec 3, with:

| Field | From | Content |
|---|---|---|
| `candidates` | Spec 006 | `dense` and `keyword`, each in its order, each at most *n* items; `null` exactly when `retrieved` is `null` |
| `retrieved[]` | Specs 006 and 007 | `article_id`, `passage_no`, `similarity`, `dense_place`, `keyword_place`, `fused_score`, `score`, in this order; N items |
| `reranked` | Spec 007 | The k passages of the generation list, each with `article_id`, `passage_no`, `score`, `retrieved_position` (counted from 1) |

From the entry alone, the fused list (recomputed from `candidates` by spec 006, FR-002, steps 3 and 4), the candidates (its first N) and the reranked order (from the scores) can be restored. Difference 21 checks the order; the acceptance checks AC-003, AC-004 and AC-010 recompute the fusion (FR-013).

## The request file

`specs/008-exp-combination/runs.json`, in the form of spec 004's data model, "The request file `runs.json`":

```json
{
  "runs": [
    {
      "name": "exp-combination",
      "config": "exp-combination",
      "baseline": true
    }
  ]
}
```

## Example data for the checks

Written by hand; the content is in the spec's "Acceptance Checks", "The example data".

| File | Content |
|---|---|
| `tests/data/configs/harness-titled.json` | `harness.json` with `"name": "harness-titled"` and `"index": "harness-titled"` |
| `tests/data/configs/harness-combination.json` | `harness.json` with `"name": "harness-combination"`, `"index": "harness-titled"`, `"top_k": 4,` followed by `"method": "hybrid-rrf-v1"`, and `"enabled": "stand-in-rerank-n6"` |
| `tests/data/configs/harness-combination-unmeasured.json` | `harness-combination.json` with `"name": "harness-combination-unmeasured"` and `"max_output_tokens": 200` |
| `tests/data/configs/harness-hybrid-rerank-n2.json` | `harness-hybrid.json` with `"name": "harness-hybrid-rerank-n2"`, `"top_k": 2,` and `"enabled": "stand-in-rerank-n2"` |
| `tests/data/configs/harness-hybrid-rerank.json` | Removed (FR-008) |

The index `harness-titled` is not a file: each check that needs it builds it with `index build --splitting title-line-pack-v1` on `tests/data/harness/`. Its six passages are those of `harness`. Because `BUILD` builds both `harness` and `harness-titled`, and every check starts with a store that holds no index of the names it builds (spec, "Acceptance Checks"), the fixture of the acceptance tests of this spec (`combination_indexes_absent` in `tests/conftest.py`) removes both before a check, their schemas in the store and their build records under `data/indexes/`, and not only `harness-titled`. After the check it removes `harness-titled` and leaves `harness`, which the tests of specs 3 to 007 build again themselves. No index of the study has either name, and no other schema is touched.

What the example gives (spec, the table of the example): the combination run of the example records four parameters measured by `titled`, `rerank`, `hybrid` and `k4`; every retrieved list holds six passages; the generation lists of `hxa-001` and `hxa-002` are those of the table; compared with the example baseline, 7 questions compared, `hxa-005` left out, and `hxa-002`, `hxa-004` and `hxb-002` among the gained. With `stand-in-rerank-n2` and k = 2 on `harness`, every retrieved list holds the first two of a fused list of six.

## The inventory of the example data

The two unit tests that list the files of `tests/data/configs/` (research.md, section 7) list the four configs above as this spec's and no longer list `harness-hybrid-rerank`.

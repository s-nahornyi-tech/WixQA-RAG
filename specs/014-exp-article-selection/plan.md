# Implementation Plan: One passage per article, feature requests left out

**Branch**: `014-exp-article-selection` | **Date**: 2026-12-15 | **Spec**: [spec.md](spec.md) | **Experiment document**: [experiment.md](experiment.md)

## Summary

A new module `src/wixqa_rag/selection.py` holds the recipe `articles-v1` (its name, 50 candidates, the dropped type `feature_request`) and one function, `select(passages, article_types, top_k)`. `pipelineconfig` reads the optional `retrieval.selection`; `pipeline` asks the search for the candidates and applies `select` to them, or to the full reranked order with a reranker; `making` reads the article types from the corpus file, prints the line `selection:` and records `selection` in `run.json`; `runs` checks the record (difference 23). No new dependency, no new command, no change to the metrics, the index or `reranking.py`.

## Technical Context

Python 3.14 with uv, pytest, ruff, as in `PROJECT.md`. Nothing new is installed. The run is made by `.github/workflows/acceptance.yml`, job "make a run", unchanged: it reads `specs/014-exp-article-selection/runs.json` (AC-002).

## Constitution Check

- Principle II: the retrieved list is the 50 candidates, the generation list the selected passages; both are measured by the metrics code as it is.
- Principle VI: the experiment config differs from `baseline-003` in `retrieval.selection` alone (AC-001); the run check confirms it at the run.
- Principle X: 50 candidates and the decision rule are "chosen as a starting point, no run"; the prediction is a replay of recorded lists, named as such.
- Development Workflow: tests first, shown red (commit `346ffbe`); paid run only with the label after the owner's go-ahead; `main` only by the owner's merge.

Passes.

## Decisions

1. **The setting `retrieval.selection`, optional, one value.** Alternatives: a field `context.passages` with a new value (rejected: `context.passages: all-retrieved` stays true of the request, which holds all selected passages); a filter in the index (rejected: a new index, and a reranker could not see the dropped passages' order). Absent keeps every earlier record byte for byte, as `retrieval.method` did in spec 006.
2. **50 candidates in the recipe, not in the config.** As the reranker's N is in its recipe: a config states one change. With a reranker, the search is asked for the reranker's candidates and the selection works on them; `run.json` records the number the search was asked for.
3. **Selection on the full reranked order.** `reranking.reranked` already returns the full order and its first k; the pipeline takes the full order and selects from it when the setting is present. `reranking.py` is not changed, so experiment E (spec 015) can change its fusion without a conflict.
4. **Article types from the corpus file.** `making` reads `article_type` with the urls, from the rows it already reads, only for a config with the setting, and passes them to the pipeline through `Settings.article_types`. An article without a type raises `KeyError`: no silent pass.
5. **What the record holds.** Each entry of a run with the setting gets `selected` (last key): for each passage of the generation list its `article_id`, `passage_no` and `retrieved_position` (from 1); `null` when there is no generation list. `run.json` gets `selection`: `name`, `candidates`, `dropped_article_types`, `per_article` `first-passage`, `to_generation` `first-top_k`. With a reranker, `reranked` names the selected passages with their scores, as before for the first k.
6. **The check (difference 23).** For a config with the setting: `run.json` names it; no retrieved list above its candidates; every entry with a generation list has `selected`, which names retrieved passages at their positions, at most k, no article twice, each the first passage of its article in the order of the candidates, in that order; the generation list is the articles of `selected`. With a reranker, difference 21 checks `reranked` against `selected` instead of against the first k of the order. The article types are not in the record, so their check is a reading of the corpus file, not part of the run check.
7. **The result line** `selection: articles-v1, <candidates> candidates, dropped article types feature_request, first passage of each article, first <k> to generation`, printed with the bounds.

## Project Structure

```text
src/wixqa_rag/selection.py                new: the recipe and select()
src/wixqa_rag/pipelineconfig.py           retrieval.selection, PipelineConfig.selection
src/wixqa_rag/pipeline.py                 Settings.article_types; the selection step; entry key selected
src/wixqa_rag/making.py                   article types, result line, run.json selection, not-asked entries
src/wixqa_rag/runs.py                     difference 23; difference 21 with the selection
evals/configs/exp-select-k20.json         new: baseline-003 + retrieval.selection
specs/014-exp-article-selection/runs.json new: the request run:exp-select-k20
tests/unit/test_selection.py, test_pipelineconfig_selection.py, test_pipeline_selection.py, test_making_selection.py   new
tests/acceptance/_s14_checks.py, test_s14_ac_001_config_one_change.py, test_s14_ac_002_run_request.py                 new
```

The example configs with the selection are built inside the tests from `tests/data/configs/harness.json` and `harness-rerank.json`, so the inventories of the example data of specs 003 and 004 stay as they are.

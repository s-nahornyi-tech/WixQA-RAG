# Implementation Plan: Keyword candidates added to the dense candidates of the reranker

**Branch**: `019-exp-keyword-candidates` | **Date**: 2026-12-15 | **Spec**: [spec.md](spec.md)

## Summary

A new module `src/wixqa_rag/keywordcandidates.py` holds the rule (`NAME`, `COUNT`, `add`, `document`). A new optional setting `retrieval.keyword_candidates` is read by `pipelineconfig.py`. `pipeline.answer` calls a new `Settings.keyword` after the search. `run make` builds the keyword side of spec 006 for the setting, passes `store.keyword_search` as `Settings.keyword` and records `keyword_candidates`. The run check allows the added candidates in differences 21 and 23 and checks the keyword candidates of every entry. There is no new command and no change of the workflow. The branch starts from `016-baseline-fused` (`baseline-004`).

## Technical Context

Python 3.14 with uv; pytest; ruff. Nothing new is installed. The run uses `.github/workflows/acceptance.yml`, job "make a run", unchanged. Its PostgreSQL service already served spec 006's keyword side, and `rerank fetch` runs for the recipe that `reranking.enabled` names.

## Constitution Check

- Principle VI: one parameter against the baseline `baseline-004`. `run make` names it as the experiment's one change once that baseline is current.
- Principle II: the retrieved list is every candidate, the added ones included; the generation list is unchanged in form. The metrics code is not changed.
- Principle X: 10 passages, the rank after the dense candidates and the prediction are marked "chosen as a starting point, no run" or "estimate, no run".
- Development Workflow: tests first (commit `test(019-exp-keyword-candidates): ...` before the implementation, 28 failed and 12 errors); the paid run only with the owner's go-ahead.

## Decisions

1. **The rank of an added passage is its position.** `reranking.order_positions` ranks a candidate in the search by its position. Appending the added passages after the dense ones therefore gives them ranks 51 to 60, and differences 21 and 23 recompute the fused order and the selection from the record without change.
2. **Where the record lives.** `keyword_candidates` of an entry names every keyword passage, also those that were already dense candidates, with `added`. A reader sees both the keyword list and its effect. `retrieved` keeps the form of spec 007 (with `score`), so no reader of `retrieved` changes.
3. **The check of the keyword candidates is part of difference 21** (`_differences_of_keyword_candidates` in `runs.py`). The setting needs a recipe, and a number of its own could collide with the parallel experiments 017 and 018.
4. **Shared files are touched in small, separate blocks.** `pipeline.py`, `pipelineconfig.py`, `making.py` and `runs.py` each get a block guarded by the setting, so the merges with the sibling branches stay simple.

## Project Structure

```text
src/wixqa_rag/keywordcandidates.py        new: the rule
src/wixqa_rag/pipelineconfig.py           the setting
src/wixqa_rag/pipeline.py                 Settings.keyword, the added candidates, the entry
src/wixqa_rag/making.py                   keyword side, keyword search, run.json, result line
src/wixqa_rag/runs.py                     differences 21 and 23, the keyword check
evals/configs/exp-keyword-k20.json        new
tests/unit/test_keyword_candidates.py     new
tests/unit/test_making_keyword_candidates.py  new
specs/019-exp-keyword-candidates/         spec, plan, tasks, experiment, checklists, runs.json
```

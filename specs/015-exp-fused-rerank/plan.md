# Implementation Plan: The fused order of the search and a faster reranker, after the article selection

**Branch**: `015-exp-fused-rerank` | **Date**: 2026-12-15 | **Spec**: [spec.md](spec.md)

## Summary

A second rule of `to_generation` for reranking recipes, `rrf-c60-first-top_k`, in `src/wixqa_rag/reranking.py` (`order_positions`, `reranked(..., rule)`, `Recipe.to_generation`), used by `pipeline.answer` and by difference 21 of `runs.examine`. A new recipe `ce-minilm-l6-int8-rrf-n50` and two configs. The branch merges `014-exp-article-selection` so that the config `exp-fused-k20` can name `retrieval.selection`. No new command and no new field of an entry.

## Technical Context

Python 3.14 with uv; pytest; ruff. Nothing new is installed: the extra `rerank` of spec 007 runs the int8 model as it runs the fp32 one. The runs use `.github/workflows/acceptance.yml`, job "make a run", unchanged: it installs the extra `rerank` and runs `rerank fetch` for any recipe that `reranking.enabled` names.

## Constitution Check

- Principle VI: `exp-rrf-int8-k20` is an experiment run (one parameter); `exp-fused-k20` is a combination run against the baseline, each of its two parameters measured alone (C's run and `exp-rrf-int8-k20`); `run make` enforces it. Passes once both measuring runs are recorded.
- Principle X: c = 60, N = 50, the decision rule: chosen as a starting point, no run; the prediction is marked as such.
- Development Workflow: tests first (commit `test(rerank): ...` before the implementation); paid runs only with the owner's go-ahead.

## Decisions

1. **Where the rule lives.** `reranking.order_positions(scores, rule)` gives the positions of either order; `reranked` and difference 21 both use it, so the run and the check cannot disagree.
2. **Exact sums.** Fused scores are `fractions.Fraction`, so ties are decided by the search order and never by rounding.
3. **What the record holds.** `reranked` of an entry keeps its form (article, passage, reranker score, position in the search), in the fused order. The recorded recipe states the rule, so the check restores the order from the scores. A recorded recipe without `to_generation` (a stand-in) means `first-top_k`.
4. **The int8 file.** The signed int8 file (spec.md, Clarification 2), from a local timing; the label `rerank:check` cannot time it as it stands (below).
5. **With the selection (after the merge of spec 014).** The selection is made on the full order of the rule, fused or reranked; spec 014's check of the selection reads that order through `order_positions`.

## What `run make` does with the two configs today

Checked on 2026-12-15 with `runs.against_baseline` on the recorded config of the baseline run: `exp-rrf-int8-k20` is an experiment run (`reranking.enabled`, `false` -> `"ce-minilm-l6-int8-rrf-n50"`); `exp-fused-k20` is refused with `the config differs from the baseline 20261215T142345Z-baseline-k20 in 2 parameters: reranking.enabled, retrieval.selection; an experiment run differs in exactly one`, before any spend, until C's run and `exp-rrf-int8-k20` are recorded on this branch, complete and passing their checks; it is then a combination run.

## The timing check on the runner

The job of the label `rerank:check` fixes `RECIPE: ce-minilm-l6-n50` and `CONFIG: evals/configs/exp-rerank-n50.json` in `acceptance.yml`, and refuses before any install when the config does not name that recipe. So the label on this branch would time only the fp32 recipe of spec 007, not `ce-minilm-l6-int8-rrf-n50`, and it is not used here. To time the new recipe on the runner, the job would read the recipe and the config from the branch, for example from an entry of `specs/<branch>/runs.json` with `"kind": "rerank-check"`, or a `workflow_dispatch` input, in a change of the workflow outside this spec (type `ci`). Until then, the latency of the run `exp-rrf-int8-k20` is the measurement on the runner.

## Project Structure

```text
src/wixqa_rag/reranking.py               the rule, order_positions, Recipe.to_generation
src/wixqa_rag/pipeline.py                the order of the recipe's rule
src/wixqa_rag/runs.py                    difference 21 by the recorded rule
src/wixqa_rag/making.py                  the line "reranking:" names the fused order
evals/rerankers/ce-minilm-l6-int8-rrf-n50.json   new
evals/configs/exp-rrf-int8-k20.json      new
evals/configs/exp-fused-k20.json         new, after the merge of 014-exp-article-selection
tests/unit/test_rerank_fused_order.py    new
specs/015-exp-fused-rerank/              spec, plan, tasks, experiment, checklists, runs.json
```

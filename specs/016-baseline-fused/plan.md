# Implementation Plan: A new baseline with the article selection and the fused reranker

**Branch**: `016-baseline-fused` | **Date**: 2026-12-15 | **Spec**: [spec.md](spec.md)

## Summary

The adoption of E is already on `main` (pull request #55): the run `20261215T174007Z-exp-fused-k20` and its manifest entry, `combination`, `adopted`. A config `baseline-004` and a request `runs.json` let the label `run:baseline-fused` make the new run with the existing workflow, which installs the reranker for a config that names a recipe. `scripts/render_results.py` already shows several former baselines and a candidate next to them (spec 013, Decisions 2 and 3), so it does not change. The approved checks of spec 013 that find their run as "the current baseline" find it as the third baseline of `evals/baseline.json` instead (FR-009). No new command and no change of the run record format.

## Technical Context

Python 3.14 with uv, as in `PROJECT.md`, "Stack"; pytest. Nothing new is installed. The run is made by `.github/workflows/acceptance.yml`, job "make a run", unchanged: it reads `specs/<branch>/runs.json` (checked by AC-003 on this branch), and, since `reranking.enabled` of `baseline-004` is the recipe `ce-minilm-l6-int8-rrf-n50`, it installs the extra `rerank` and fetches the model files of the recipe before the run, as for the run of E.

## Constitution Check

- Principle VI, "Replacing the baseline": a spec approved by the owner (2026-12-15); the new run names no experiment and no combination (AC-006); its config differs from `baseline-003`, the config of the former baseline run, only in its name and in `retrieval.selection` and `reranking.enabled` (AC-002), whose change the owner adopted by the decision of section 8 of `specs/015-exp-fused-rerank/experiment.md`, citing the combination run `20261215T174007Z-exp-fused-k20` measured against `20261215T142345Z-baseline-k20` (FR-001, AC-001). `retrieval.selection` was also measured alone by `20261215T171657Z-exp-select-k20` (adopted). `reranking.enabled` alone, measured by `20261215T171658Z-exp-rrf-int8-k20`, was not adopted on its own; the owner adopted it together with the selection, on the combination run that measured the two together. Passes.
- Principle X: no numeric quality target; the two changed parameters cite their run; the other parameters are those of `exp-fused-k20`. Passes.
- Development Workflow: tests of spec 016 first, shown red; paid run only with the owner's go-ahead; `main` only by the owner's merge. Passes.

## Decisions

1. **No new manifest entry for the decision.** The run of E keeps its entry of spec 015. Its row is compared with `20261215T142345Z-baseline-k20`, the manifest's `baseline` today and a `former-baseline` after the replacement.
2. **No change of `render_results.py`.** Spec 013 dropped the limits on former baselines and allowed a candidate next to them. The sentence under the chart for a former baseline ("each change and the combination stay compared with the baseline that they name") stays true. Found by a trial on 2026-12-15 (below).
3. **The candidate row.** After the run, the new run enters the manifest as `candidate`, label `Baseline candidate (selection + fused reranker)`, `compared_with` `20261215T142345Z-baseline-k20`, no decision, spec `specs/016-baseline-fused/spec.md`. After the acceptance its role is `baseline`, its label `Baseline (selection + fused reranker)`, `compared_with` unchanged; `20261215T142345Z-baseline-k20` becomes `former-baseline`, label `Former baseline (20 passages)`.
4. **Where checks find their runs (FR-009).** The checks of spec 013 used `N`, the current baseline, to mean `20261215T142345Z-baseline-k20`; they now read the third baseline of `evals/baseline.json`, by its place in the order of acceptance (spec 013 changed the checks of spec 010 to read a day of acceptance; a place gives the same run and needs no day). The checks of this spec read the fourth baseline, so that the next replacement does not change them; AC-010 of both specs requires the earlier baselines to be among the former baselines rather than equal to them, for the same reason.
5. **The day of the acceptance.** `evals/baseline.json` admits no two baselines accepted on the same day (`src/wixqa_rag/baselines.py`), and `20261215T142345Z-baseline-k20` was accepted on 2026-12-15; the new run is accepted on a later day, which the trial below used (2026-12-16). The rule is kept.
6. **The two lines of `PROJECT.md`** keep their forms; `baseline check` already compares the current and the former baseline of the file with them, so no code changes there.
7. **The run's budget and cost.** Budget 1.00 US dollar; estimate about 0.13 from the run of E (0.13247682), no run yet.

## The checks changed under FR-009

Found by a trial on 2026-12-15: the suite of `checks` (markers `provider`, `real_data`, `paid`, `reranker`, `store` left out; `replacement` included) on a copy of the branch whose `evals/baseline.json` and `PROJECT.md` named a fourth baseline (accepted on 2026-12-16; on 2026-12-15 `baseline check` refuses the file). Five tests failed: spec 010's AC-014 first test (the manifest's `baseline`, which the update of the manifest after the acceptance makes pass again), spec 013's AC-006, AC-009 and AC-010, and spec 010's AC-004 record test, which already fails on `main` at `94ddabb` and is not changed by this spec (marker `replacement`; it is left out of `checks`).

| Test | Change |
|---|---|
| `tests/acceptance/_s13_checks.py` (`N`, AC-006, AC-010) | `N` reads the third baseline; AC-006 compares the first three entries of the file; AC-010 requires the two earlier baselines, and `N` once replaced, among the former baselines |
| `tests/acceptance/test_s13_ac_006_new_baseline_accepted.py` | the line `former baseline: 20261203T154719Z-baseline-k10` is required while `N` is the current baseline, and `former baseline: <N>` while the fourth baseline is |

A second trial on 2026-12-15 put a stand-in record of the new run (a copy of the run of E under another identifier, named `baseline-004`, no combination) first as `candidate` and then, accepted on 2026-12-16, as the baseline: with the changes below, every test of specs 010, 013 and 016 passed in both states, but for spec 010's AC-004 record test and the tests that require `evals/runs/` to hold no uncommitted folder.

Each changed test keeps a note with the old text, as spec 013 did. The tests of spec 010 that spec 013 changed find their runs by the days 2026-11-30 and 2026-12-03 and need no change.

## Project Structure

```text
evals/configs/baseline-004.json          new
specs/016-baseline-fused/runs.json       new
evals/results-manifest.json              after the run, the candidate; after the acceptance, the roles
evals/baseline.json                      after the acceptance only
tests/acceptance/_s16_checks.py, test_s16_ac_*.py   new
tests/acceptance/_s13_checks.py, test_s13_ac_006    FR-009
pyproject.toml                           the description of the marker `replacement` names spec 016 too
PROJECT.md, README.md, evals/README.md   after the run and the acceptance
```

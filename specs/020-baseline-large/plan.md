# Implementation Plan: A new baseline with the large embedding model

**Branch**: `020-baseline-large` | **Date**: 2026-12-16 | **Spec**: [spec.md](spec.md)

## Summary

As spec 016: a config `baseline-005` (the config of J under a new name) and a request `runs.json` let the label `run:baseline-large` make the new run with the existing workflow, which restores the index `wixqa-003` from its release. After the run, the new run enters the manifest as `candidate`; after the owner's acceptance, the baseline is replaced in `evals/baseline.json`, the manifest, `PROJECT.md`, `README.md` and `evals/README.md`.

## Constitution Check

- Principle VI, "Replacing the baseline": approved by the owner on 2026-12-16; the new run names no experiment; `baseline-005` differs from `baseline-004` only in its name and in `models.embedding` (with its index and price), whose change the owner adopted in section 8 of `specs/018-exp-embedding-large/experiment.md`, citing `20261216T093041Z-exp-large-k20`. Passes.
- Development Workflow: paid run only with the owner's go-ahead (2026-12-16); `main` only by the owner's merge. Passes.

## Decisions

1. **The candidate row**: label `Baseline candidate (large embedding model)`, `compared_with` `20261215T223438Z-baseline-fused`; after the acceptance, role `baseline`, label `Baseline (large embedding model)`; `20261215T223438Z-baseline-fused` becomes `former-baseline`, label `Former baseline (selection + fused reranker)`.
2. **The checks of spec 016** read the fourth baseline by its place (spec 016, plan, Decision 4), so they need no change; the checks of this spec read the fifth.
3. **Budget** 1.00 US dollar; estimate about 0.14, no run yet.

## Project Structure

```text
evals/configs/baseline-005.json          new
specs/020-baseline-large/                spec, plan, tasks, runs.json
tests/acceptance/_s20_checks.py, test_s20_ac_*.py   new
evals/results-manifest.json, evals/baseline.json, PROJECT.md, README.md, evals/README.md   after the run and the acceptance
```

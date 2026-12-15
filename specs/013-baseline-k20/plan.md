# Implementation Plan: A new baseline with twenty passages

**Branch**: `013-baseline-k20` | **Date**: 2026-12-15 | **Spec**: [spec.md](spec.md)

## Summary

The records of the ARGO run come with the commits of pull request #52 (already on the branch). The owner's adoption of k = 20 is entered in `evals/results-manifest.json`. A config `baseline-003` and a request `runs.json` let the label `run:baseline-k20` make the new run with the existing workflow. `scripts/render_results.py` learns to show two former baselines and a candidate next to a former baseline. The approved checks that find a run as "the current baseline" or "the former baseline" find it by the day of its acceptance instead (FR-009). No new command and no change of the run record format.

## Technical Context

Python 3.14 with uv, as in `PROJECT.md`, "Stack"; pytest. Nothing new is installed. The run is made by `.github/workflows/acceptance.yml`, job "make a run", unchanged: it reads `specs/<branch>/runs.json` (checked by AC-004 on this branch).

## Constitution Check

- Principle VI, "Replacing the baseline": a spec approved by the owner (2026-12-15); the new run names no experiment (AC-006); its config differs from `baseline-002` only in its name and k (AC-003), whose change the owner adopted citing the ARGO run measured against `20261203T154719Z-baseline-k10` (FR-001, AC-002). Passes.
- Principle X: no numeric quality target; k = 20 cites its run; the other parameters are "chosen as a starting point, no run". Passes.
- Development Workflow: tests of spec 013 first, shown red; paid run only with the owner's go-ahead; `main` only by the owner's merge. Passes.

## Decisions

1. **The manifest entry of the ARGO run.** Role `change`, decision `adopted`, spec `specs/013-baseline-k20/spec.md`, label `20 passages (ARGO)`. Its row is compared with the baseline that its `run.json` names, `20261203T154719Z-baseline-k10`, which is the manifest's `baseline` today and a `former-baseline` after the replacement. Alternative considered: a new role for runs of ARGO; rejected, the run is a change of one parameter like the experiments of 2026-11-30.
2. **Several former baselines.** `render_results.py` drops the rule "at most one former baseline" and the rule "a candidate or a former baseline, never both"; it keeps "exactly one baseline" and "at most one candidate". Each former baseline row may name nothing or a former baseline in `compared_with` (unchanged rule: a baseline or a former baseline, not itself).
3. **The sentence under the chart when a former baseline exists.** Spec 010 printed: "The row of the baseline compares it with the former baseline and carries no decision; the changes stay compared with the former baseline, which they name." With the ARGO run compared with the current baseline, its second half would be false. It becomes: "The row of the baseline compares it with the former baseline that it replaced and carries no decision; each change and the combination stay compared with the baseline that they name." The sentence of the candidate and the headings stay as they are. This changes one expected sentence of spec 010's checks (FR-010; listed below).
4. **Where checks find their runs (FR-009).** The checks of spec 010 used `N`, the current baseline, to mean `20261203T154719Z-baseline-k10`; they now read the baseline accepted on 2026-12-03. The checks of the specs 003 to 009 already read the baseline accepted on 2026-11-30 (issue #37) and need no change.
5. **The two lines of `PROJECT.md`** keep their forms; `baseline check` already compares the current and the former baseline of the file with them, so no code changes there.
6. **The run's budget and cost.** Budget 1.00 US dollar; estimate about 0.12 from the ARGO run (0.12077062), no run yet.

## The checks changed under FR-009 and FR-010

Found by a trial on 2026-12-15: the suite of `checks`, with the markers `store` left out, on a copy of the branch whose `evals/baseline.json` and `PROJECT.md` named a third baseline. Ten tests failed; with the manifest entry of Decision 1, the two of `test_render_results.py` and spec 010's AC-014 first test pass again.

| Test | Change |
|---|---|
| `tests/acceptance/_s10_checks.py` (`N`, `new_baseline_run`), used by spec 010's AC-003, AC-004, AC-009, AC-010, AC-012 | `N` reads the baseline accepted on 2026-12-03, and `new_baseline_run` returns it |
| `tests/acceptance/test_s10_ac_005_baseline_lines.py` | the former line names the baseline that the current one replaced, as `evals/baseline.json` lists them; the first baseline stays in the file with its days 2026-11-30 and 2026-12-03 |
| `tests/acceptance/test_s10_ac_008_run_requests.py`, the request `run:judge-001` | while `20261203T154719Z-baseline-k10` is the current baseline, the request is as before; after the replacement it is refused before anything is installed, as spec 010's FR-010 (change of 2026-12-06) requires for a run that is not the current baseline |
| `tests/acceptance/test_s10_ac_014_results_section.py` | the new run of spec 010 is the run accepted on 2026-12-03; its row is the baseline's while it is current, and a former baseline's after; the sentence of Decision 3 |
| `tests/unit/test_baselines.py::test_baseline_check_passes_on_the_repository` | expects the current and the former baseline of the repository's file |
| `tests/unit/test_render_results_baselines.py` | the two refusal tests of Decision 2 are replaced by tests that render two former baselines, and a candidate with a former baseline; the sentence of Decision 3 |

Each changed test keeps a note with the old text, as spec 010 did.

## Project Structure

```text
evals/configs/baseline-003.json          new
evals/results-manifest.json              ARGO entry; after the run, the candidate; after the acceptance, the roles
evals/baseline.json                      after the acceptance only
specs/013-baseline-k20/runs.json         new
scripts/render_results.py                Decisions 2 and 3
tests/acceptance/_s13_checks.py, test_s13_ac_*.py   new
tests/acceptance/_s10_checks.py, test_s10_ac_005, _008, _014; tests/unit/test_baselines.py, test_render_results_baselines.py   FR-009, FR-010
pyproject.toml                           the description of the marker `replacement` names spec 013 too
PROJECT.md, README.md, evals/README.md   after the run and the acceptance
```

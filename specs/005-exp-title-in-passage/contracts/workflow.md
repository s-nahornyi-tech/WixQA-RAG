# Contract: the workflow

**Feature**: `005-exp-title-in-passage` | **Date**: 2026-11-30 | **Plan**: [../plan.md](../plan.md)

This feature changes `.github/workflows/acceptance.yml` and `checks.yml` only in the selection of tests (the marker `experiment`, research.md, section 8). It uses two things that exist once spec 004 is merged; the facts behind each are in research.md, "Facts checked".

| Step | Started by | What the workflow does, unchanged |
|---|---|---|
| The corpus check (research.md, section 3) | The label `acceptance:full`, in the red phase | Fetches the dataset, restores every recorded snapshot, runs the tests marked `real_data`; the corpus check prints its numbers to the job log; the test of AC-006 fails at the unknown option, nothing is embedded |
| The build of `wixqa-002` (AC-006), paid | The label `acceptance:full`, after the review | The same; the test of AC-006 builds `wixqa-002`; the steps for a new index audit it, dump it, create the release `index-wixqa-002`, write `snapshot.json`, and add `build.json`, `audit.json` and `snapshot.json` in one commit, for a branch other than `main` only |
| The experiment run (AC-007), paid | The label `run:exp-title` (spec 004) | Reads the entry `exp-title` of `specs/005-exp-title-in-passage/runs.json`; restores every index with a snapshot record, `wixqa-001` and `wixqa-002`; types `run make --config evals/configs/exp-title.json --set golden-001 --name exp-title --baseline <the run that PROJECT.md names>`; records the run in one commit |

## The selection of tests

The first task adds `and not experiment` to the selection of `checks.yml` and of the scopes `example` and `full` of `acceptance.yml`, as spec 004 did; the last removes it in a commit of its own, after the records and section 7 of `experiment.md` are on the branch.

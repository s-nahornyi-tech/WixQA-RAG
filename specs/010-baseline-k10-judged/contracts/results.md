# Contract: the section `## Results` of the README (amendment D, FR-020, AC-014)

`scripts/render_results.py` (pull request #31, `912ce14`) builds the section between `<!-- results:start -->` and `<!-- results:end -->` of `README.md` from `evals/runs/` and `evals/results-manifest.json`; `--check` fails when the section is out of date, and `tests/unit/test_render_results.py::test_readme_results_section_is_current` runs it in `checks`. This contract says what changes in both for spec 010. Nothing of it changes a recorded run.

## The manifest

`evals/results-manifest.json` keeps its form: the key `baseline` and the list `runs`. Changes:

| Field | Rule |
|---|---|
| `baseline` | the run of the line `- Baseline run:` of `PROJECT.md` (new rule, checked by AC-014) |
| `runs[].role` | one of `baseline`, `former-baseline`, `candidate`, `repeat`, `change`, `combination`. Exactly one `baseline`, the run of the key `baseline`; at most one `former-baseline`; at most one `candidate`; never a `candidate` and a `former-baseline` together. `baseline`, `former-baseline`, `candidate` and `repeat` name no experiment and no combination in `run.json`; `change` names an experiment; `combination` names a combination (the check of `912ce14`, extended to the two new roles) |
| `runs[].decision` | `null` for every role but `change` and `combination` (as before, extended to the two new roles) |
| `runs[].compared_with` | new. For `change` and `combination`: the key MUST be absent, and the run compared with is the `baseline` of `config.experiment` or `config.combination` of the run's own `run.json`, which must be an entry of the manifest. For `baseline`, `former-baseline`, `candidate` and `repeat`: the key MUST be present; its value is the identifier of an entry of the manifest with the role `baseline` or `former-baseline`, not the run itself, or `null` for no comparison; `null` is allowed for `baseline` and `former-baseline` only, so a `candidate` and a `repeat` always name the run they are compared with |

**Refusals, each a tested rule** (the script stops with an error that names the run, and writes nothing): an entry of the role `baseline`, `former-baseline`, `candidate` or `repeat` without the key `compared_with`; a `candidate` or a `repeat` whose `compared_with` is `null`; an entry of the role `change` or `combination` with the key `compared_with`; a `compared_with` that names no entry of the manifest, an entry of another role than `baseline` or `former-baseline`, or the run itself.

## The three states of the manifest

| State | When | Entries that differ from `912ce14` |
|---|---|---|
| 1 | from T021b, before the new run | `20261130T003933Z-baseline-repeat` gains `"compared_with": "20261129T223523Z-baseline"`; `20261129T223523Z-baseline` gains `"compared_with": null`. The README section shows the same numbers as at `912ce14` |
| 2 | from T023a, the commit right after the record of the run | a new entry for the new run: role `candidate`, label `Baseline with 10 passages, waiting for the owner's acceptance`, change `the baseline's config with 10 passages, adopted on 2026-11-30`, decision `null`, spec `specs/010-baseline-k10-judged/spec.md`, `"compared_with": "20261129T223523Z-baseline"` |
| 3 | from T029, in the same commit as the two lines of `PROJECT.md` | key `baseline`: the new run; the new run's role `baseline`, label `Baseline (10 passages)`; `20261129T223523Z-baseline`: role `former-baseline`, label `Former baseline (5 passages)`, `compared_with` `null`. The new run's `compared_with` stays `20261129T223523Z-baseline`, and its change reads `the former baseline's config with 10 passages, adopted on 2026-11-30` (in state 2 it read `the baseline's config …`, true while the former run was the baseline). The repeat run keeps `compared_with` the former baseline, and its label becomes `Former baseline, repeated` and its change `none: the former baseline's config run again`, since it repeats the former baseline, not the new one |

## The section

- Every row computes its difference and its questions gained / lost against the run in its own `Compared with` cell (above); a row with no such run shows `—` in both.
- The table of retrieval gains a column `Compared with`, holding the label of that run, linked as the run link is, or `—`. The header of the difference column is `Δ vs compared run` in every state, since each row's difference is against the run in its own `Compared with` cell (it was `Δ vs baseline`).
- The line "Best single change" compares the best `change` with the run it is compared with, by the same rule.
- In "How the numbers are measured", gained / lost are "compared with the run named in the column `Compared with`" in every state.
- For every row of a `change` or `combination` run, the cells `Δ vs compared run` and `Questions gained / lost` hold the same text as the cells `Δ vs baseline` and `Questions gained / lost` at `912ce14` (FR-008, FR-020). Every other cell of those rows, and the other tables, are as at `912ce14` but for the new rows.

**What each state prints.** The text describes only rows that exist in that state:

| State | Heading of the retrieval part | Sentence under the chart |
|---|---|---|
| 1 (no `candidate`, no `former-baseline`) | `### Retrieval: baseline vs changes` | `Each change alters **one** setting of the baseline it names and is compared with it; the combination row alters all four changes together.` |
| 2 (a `candidate`) | `### Retrieval: baseline vs changes` | the sentence of state 1, then `The row of the run that waits for the owner's acceptance as the baseline compares it with the baseline and carries no decision.` |
| 3 (a `former-baseline`) | `### Retrieval: baselines and changes` | the sentence of state 1, then `The row of the baseline compares it with the former baseline and carries no decision; the changes stay compared with the former baseline, which they name.` |

No state prints a sentence about a row of another state: in particular, states 1 and 2 print nothing about a former baseline, and state 1 nothing about a run waiting for acceptance.

## The order of commits (FR-020: `checks` green on every head a task uses)

1. T021b: the script and the manifest of state 1, with the README regenerated, in one commit.
2. T023: the job "record the run" adds the run folder in its own commit. On that head the test of the README fails (the folder has no entry). No task uses that head: the commit is pushed with the workflow's token, which by GitHub's rule starts no new workflow run, and the next task's commit follows at once.
3. T023a: the manifest of state 2 and the README regenerated, in one commit, before anything else is pushed or labelled; `checks` green on it. T024 and every later task use this head or a later one.
4. T029: the lines of `PROJECT.md`, the manifest of state 3 and the README regenerated, in one commit.
5. The judging adds a folder under the run's folder, which the script does not read as a run; no manifest change.

The recording jobs do not change: they copy files and call git, and run no code of the repository. Running the script in them would give the job that may write to the repository code to run.

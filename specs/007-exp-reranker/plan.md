# Implementation Plan: Experiment 4, a reranker over a wider set of candidates

**Branch**: `007-exp-reranker` | **Date**: 2026-11-30 | **Spec**: [spec.md](spec.md) | **Experiment document**: [experiment.md](experiment.md)

**Input**: Feature specification from `/specs/007-exp-reranker/spec.md`, approved by the owner on 2026-11-30 (the text of commit `cc21a66`)

## Summary

The feature makes the fourth experiment of row 5a: the dense search returns 50 candidates instead of 5, the local cross-encoder `cross-encoder/ms-marco-MiniLM-L6-v2` at revision `233902d25c440f23af6f7d6e94d2946bac0bee0a` scores each pair of the question and a candidate on the CPU of the GitHub runner, and the first 5 by that score go to generation as in the baseline. The one changed parameter is `reranking.enabled`, from `false` to the recipe `ce-minilm-l6-n50`. One paid run is made on `golden-001`, recorded as an experiment run on the baseline run, compared pairwise with it, and its result is written into the experiment document before the owner decides. No run of this feature exists today, and this plan contains no result: every number below is a value of the spec, a fact read from a named source, an estimate that is called one, or example data written by hand.

The technical approach:

- **A recipe file**, `evals/rerankers/ce-minilm-l6-n50.json`, states the model, the revision, the two files with their sizes and SHA-256, the runtime settings, N, the input rule, the score and the order of ties. The run copies it into `run.json`. Contract: [contracts/records.md](contracts/records.md).
- **The runtime is `onnxruntime` 1.32.0 on the CPU**, reading `onnx/model.onnx` of the revision, with the `tokenizers` library 0.23.3 reading `tokenizer.json`; one pair per pass, four threads, sequential execution. About 47 MB of wheels against about 539 MB for the PyPI build of `torch` (research.md, section 1).
- **An optional dependency `rerank`** in `pyproject.toml`, locked in `uv.lock`; only the two jobs that use the reranker install it. The runtime is imported only when a real recipe is made ready, so every other command and every test with stand-ins runs without it (research.md, section 2).
- **The model files are fetched on the runner**, from Hugging Face at the pinned revision, by a new command `rerank fetch` that keeps a file only when its size and SHA-256 match the recipe; not cached between runs (research.md, section 3).
- **The digests come from a free job on GitHub Actions**, the label `rerank:digests`, because the agents' workspaces cannot reach Hugging Face; the job compares its download with the Hugging Face API, and task T006 writes the digests into the recipe file.
- **The pipeline gains one step** between the search and the request: score the candidates one by one, stop between two pairs when the time limit passes, keep the first k. The reranker is not a model call; the call limit, the bound of a question and the cost are those of the baseline (research.md, section 5).
- **The record gains the scores** (`retrieved[].score`, `reranked`), and the run check gains difference 21, which restores the order from the scores and checks the generation list against it (research.md, section 6). A run without a recipe writes exactly what it writes today.
- **A free timing check**, `rerank check`, started by the label `rerank:check`, scores the 50 longest passages of `wixqa-001` against the longest question of `golden-001` twice on the runner and reports both times and whether the scores repeat (FR-019, AC-007; research.md, section 8).
- **The paid run uses spec 004's mechanism**: the label `run:exp-rerank-n50` and `specs/007-exp-reranker/runs.json`, with `--baseline`. The job installs the extra and fetches the model files when the config names a recipe, and only then (contracts/workflow.md).

## Technical Context

**Language/Version**: Python 3.14 (unchanged)

**Primary Dependencies**: new optional extra `rerank`: `onnxruntime>=1.32,<1.33`, `tokenizers>=0.23.3,<0.24`, `numpy>=2.5,<3`, locked in `uv.lock` with their requirements. No change to the required dependencies.

**Storage**: files: `evals/rerankers/ce-minilm-l6-n50.json`, `evals/configs/exp-rerank-n50.json`, one new run record under `evals/runs/`, all in version control; `specs/007-exp-reranker/runs.json`, read by the workflow; the model files under `data/models/ce-minilm-l6-n50/` on the runner, outside version control; the stand-in file and four example configs under `tests/data/`. The index `wixqa-001`, restored from its snapshot by the workflow, unchanged.

**Testing**: pytest, with the tiers of specs 1 to 3 and 004. One acceptance test per check, `tests/acceptance/test_s7_ac_NNN_<words>.py`, except AC-005 (the selection itself) and AC-007 and AC-008 (commands of workflow steps, made once). Unit tests of the recipe, the order, the fetch, the pipeline step, difference 21 and `rerank check`, all with stand-ins and no network. A new marker `reranker` for the unit tests of the real runtime, which run only in the job of `rerank:check`. The marker `experiment` of spec 004 for AC-009 and AC-010 (research.md, section 10).

**Target Platform**: Linux; the GitHub-hosted runner `ubuntu-24.04` of a public repository (4 CPUs, 16 GB) for the two free jobs and the paid run; the agents' workspaces for everything that needs neither a key nor Hugging Face.

**Project Type**: cli: one Python package with a command-line entry point.

**Performance Goals**: none as a target. Estimated, not measured: 2 to 6 seconds of reranking per question, a run of about 12 to 25 minutes; the time limit of 60 seconds per question and the job's limit of 240 minutes stay (research.md, section 7). The timing check measures the worst case before the paid run.

**Constraints**:

- No code of this feature is written before spec 004 is merged into `main`, and this branch is rebased onto `main` first (FR-018; task T001). Tests may be written after the rebase; this plan and the task list are written now.
- A paid run starts only with the owner's go-ahead; the one paid run of this feature has it (2026-11-30). A further attempt is told to the owner first (FR-015).
- For a config with `reranking.enabled` `false`, nothing that `run make` does, prints or writes changes (FR-007); no number of an acceptance check of specs 1 to 3 and 004 changes.
- `runs.py` and `reranking.py` import neither the store nor a provider; nothing outside `reranking.ready` imports the runtime.
- No new key, no new secret, no new provider.
- The line `- Baseline run:` of `PROJECT.md` does not change. Sections 1 to 6 of `experiment.md` are approved and are not changed by this plan, apart from the listing of the timing check in section 6, which section 6 itself provides for.

**Scale/Scope**: one recipe, one config, one optional extra, two new subcommands, one pipeline step, one new difference of the check, two free jobs and one paid run of 200 questions. 24 functional requirements, 6 success criteria, 10 acceptance checks.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

Checked against version 1.4.0, approved by the owner on 2026-11-30.

| Rule of the constitution | Applies | How this plan meets it |
|---|---|---|
| I. Index Audit | Yes | The paid run passes the audit gate of step 9 before anything is retrieved; unchanged. The timing check reads the index but retrieves for no question and decides nothing |
| II. Article-level metrics on the actual lists | Yes | The retrieved list holds the 50 candidates as searched, the generation list the 5 passages placed in the request; both are recorded and both are measured by the summary of spec 2, in the three breakdowns. The check restores the order from the recorded scores (difference 21) |
| III. Fixed golden set; pairwise comparison; incomplete runs | Yes | The run is on `golden-001` and is compared with the baseline run by `run compare`, gained and lost with their questions. An incomplete run is not compared (FR-024) |
| IV, V. Labels and the judge | No | No label and no judge; every context and answer is kept for spec 4 |
| VI. One change, one run; reference | Yes | `exp-rerank-n50` differs from `baseline-001` in `reranking.enabled` only; the recipe is the value of that one leaf, and its parts stand in `reranking_recipe`, outside `config`, so they are not further parameters. The baseline is the run that `PROJECT.md` names; step 10a of spec 004 refuses any other difference before anything is spent |
| VII. Failures are separate | Yes | A reranking that runs out of time is `timeout`, a failure of the runtime is `error`, each with its retrieved list and without a generation list; neither is a retrieval miss, since a miss needs a generation list |
| VIII. Breakdowns | Yes | Every number of both lists in the three breakdowns |
| IX. Cost and latency; budget | Yes | Cost and latency of both runs side by side; the reranker's time is inside the latency of each question; the budget stays 1.00; the bound stays that of the baseline because the reranker adds no call and no cost. Both runs have concurrency 1 |
| X. Evidence before decisions | Yes | The reranker and N = 50 are recorded as chosen as a starting point, no run; the decision rule is fixed and relative to the baseline; the estimates are named estimates |
| Scope and non-goals | Yes | The model is used as published, not trained; nothing changes in the data; no service |
| Stack: "a run config names each model by the most specific identifier its provider offers" | Yes, read | The config names the recipe; the recipe, copied into `run.json`, names the repository, the revision and the SHA-256 of every file, which is more specific than a model name. A field `models.reranking` would be a second changed parameter (spec, Assumptions, approved) |
| Stack: dependencies pinned by the lock file | Yes | The extra is locked in `uv.lock`; the run records the installed versions in `reranking_runtime` |
| Stack: secrets from the environment | Yes | No new secret; the free jobs receive no key |
| Run Record Format | Yes | Additions only, which spec 2 allows; `config.experiment` in spec 2's form with `baseline_value` `false` |
| Workflow: approved spec; tests first | Yes | Approved on 2026-11-30. Every test of US1 is written and shown red before its implementation; the tests of AC-009 and AC-010 before the run |
| Workflow step 4: comparison with the baseline run | Yes | The run is compared with the baseline run |
| Workflow: one branch, one pull request; `exp` | Yes | The pull request from `007-exp-reranker` has the type `exp`; its description ends with `Spec: specs/007-exp-reranker`, `Closes #<issue of spec 007>`, `Run:` and `Compared-With: 20261129T223523Z-baseline` |
| Public texts | Yes | README and `evals/README.md` are changed to what the repository contains at each stage |
| Governance | Yes | No amendment follows from this plan |

**Result before research**: pass. **Result after design**: pass. The design adds things the spec does not name: the recipe file and its directory, the subcommands `rerank fetch` and `rerank check`, the option `--models-dir`, the labels `rerank:digests` and `rerank:check`, the marker `reranker`, and difference 21. Each serves a requirement (FR-002, FR-016, FR-019, FR-009) and conflicts with no rule.

## Project Structure

### Documentation (this feature)

```text
specs/007-exp-reranker/
├── spec.md              # Approved by the owner on 2026-11-30
├── experiment.md        # Sections 1-6 approved with the spec; 7 and 8 after the run
├── plan.md              # This file
├── research.md          # Choices, facts with sources, estimates
├── data-model.md        # The recipe, steps 4b and 10b, the record, difference 21, example data
├── quickstart.md        # Part A without a key; part B on GitHub in order
├── runs.json            # The one run of this feature, for the workflow
├── contracts/
│   ├── cli.md           # run make with a recipe; rerank fetch; rerank check
│   ├── records.md       # exp-rerank-n50.json, the recipe file, the record, Python names
│   └── workflow.md      # rerank:digests, rerank:check, the paid-run job with a recipe
├── checklists/
│   └── requirements.md
└── tasks.md             # Written by /speckit-tasks

specs/003-end-to-end-skeleton/data-model.md   # Edited by the spec agent (T003): the rules of reranking.enabled, retrieval.top_k, context.passages, marked as changed by spec 007
specs/004-exp-more-passages/spec.md           # Edited by the spec agent (T003): FR-001's words on k, marked as changed by spec 007
```

### Source Code (repository root)

```text
.github/workflows/acceptance.yml   # Changed by the DevOps agent: rerank:digests, rerank:check, the extra and the fetch in the paid-run job
.github/workflows/checks.yml       # Changed: and not reranker; and not experiment until the result (T004, T048)
pyproject.toml, uv.lock            # The extra rerank; the marker reranker
src/wixqa_rag/
├── reranking.py                   # New: recipes, the order, the fetch, the stand-in and the onnxruntime reranker
├── rerankcheck.py                 # New: the command rerank check
├── standin.py                     # The stand-in reranker read from rerank.json
├── pipelineconfig.py              # reranking.enabled: false or a recipe name
├── pipeline.py                    # The search for N; the step of the reranking; the entry fields
├── store.py                       # longest_passages()
├── making.py                      # Steps 4b and 10b; the line reranking:; run.json fields; --models-dir
├── runs.py                        # Difference 21
└── cli.py                         # rerank fetch, rerank check, --models-dir
evals/rerankers/ce-minilm-l6-n50.json  # New, with the digests of T005
evals/configs/exp-rerank-n50.json      # New
evals/runs/<run id>/                   # The record of exp-rerank-n50
tests/
├── acceptance/                    # test_s7_ac_001_… to test_s7_ac_010_…, except 005, 007, 008
├── unit/                          # Recipes, order, fetch, pipeline step, difference 21, rerank check; runtime (marker reranker)
└── data/                          # stand-in/rerank.json; configs/harness-rerank*.json
README.md, evals/README.md         # The texts
```

**Structure Decision**: Everything that knows about rerankers is in `reranking.py`, which reads files only and imports the runtime inside one function; the pipeline receives a `Reranker` in its `Settings`, as it receives its embedder and its generator, so the stand-in and the real reranker are the same to it. `rerank check` needs the store and the dataset and therefore lives in a module of its own, next to `making.py`. Nothing in `bounds.py`, `providers.py`, `metrics.py` or `questionsets.py` changes.

## Where the commands run

| Workflow | Starts | What runs |
|---|---|---|
| An agent's workspace | By the agent | AC-001 to AC-004 with a PostgreSQL; AC-006; unit tests without the marker `reranker`; after the run AC-009, AC-010 |
| `checks.yml` | By itself | The same, without `reranker` and, until T048, without `experiment` |
| `acceptance.yml`, scopes `example` and `full` | A person | The same tests with the provider tests of earlier specs |
| `acceptance.yml`, label `rerank:digests` | A person or an agent; free | The download and the digests (T005) |
| `acceptance.yml`, label `rerank:check` | A person or an agent; free | AC-007 and the tests marked `reranker` (T043) |
| `acceptance.yml`, label `run:exp-rerank-n50` | A person, go-ahead of 2026-11-30 | AC-008: the experiment run, budget 1.00 |

**Cost.** Nothing but the paid run calls a provider. It is estimated at about 0.037 US dollar, as the baseline (research.md, section 7), and stops before it could spend more than 1.00. The model files are fetched twice, about 92 MB each time, at no charge.

## How the work is delivered

One pull request from `007-exp-reranker`, opened as a draft at T002.

1. **Wait for spec 004.** Once it is merged, the branch is rebased onto `main` so that it holds only the commits of spec 007 (T001), and the spec agent marks the texts that FR-005 changes (T003).
2. **Setup** (DevOps agent, coding agent): the markers and their deselection; the job of `rerank:digests`, run at once (T004, T005); the recipe file with the digests (T006); the job of `rerank:check` and the changes of the paid-run job (T007); the extra and the lock file (T008).
3. **Tests first** (testing agent): the stand-in file and the example configs; the tests of AC-001 to AC-004; unit tests of every new function; the runtime tests marked `reranker`. A run shows them red.
4. **Implementation** (coding agent), until green in a workspace and in `checks`.
5. **The config and the tests of the result** (AC-006, AC-009, AC-010).
6. **Texts**, then **review** (code review agent): the diff against the spec, the experiment document and the constitution 1.4.0, the workflow change included, and in particular that `run:baseline` and a run without a recipe do what they did. Findings are closed, each fix test first.
7. **`acceptance`, scopes `example` and `full`**, on the reviewed head.
8. **The timing check** (`rerank:check`, free) on the reviewed head; its outcome is listed in section 6 of `experiment.md`. If a round took more than 30 seconds, or the scores differ, the owner is told before the paid run.
9. **The experiment run** (`run:exp-rerank-n50`, paid), from the reviewed head. The job adds its record to the branch.
10. **The result**: `run check`, `run compare` and `run report` on the record; sections 6 and 7 of the experiment document from that output only; the deselection of `experiment` removed.
11. **The owner's decision**, recorded in section 8 by the spec agent on the owner's word.
12. **The pull-request description**, written to what was built and found and checked against the head, before the owner merges by squash.

**Why the timing check comes after the review and before the paid run.** It measures the code that the run will use, and it is the last moment at which a time close to the limit can still change the plan without spending money.

## Requirement coverage

| Requirement | Met by | Checked by |
|---|---|---|
| FR-001 | `pipelineconfig.py`: `false` or a recipe name; no other leaf | AC-001, AC-004, AC-006 |
| FR-002 | The recipe file; `reranking_recipe` in `run.json` | AC-001, AC-009 |
| FR-003 | `evals/rerankers/ce-minilm-l6-n50.json` with the digests of T005 | AC-007, AC-009 |
| FR-004 | `evals/configs/exp-rerank-n50.json` | AC-006, AC-009 |
| FR-005 | The meaning in data-model.md; the texts of specs 3 and 004 marked (T003) | Review |
| FR-006 | The search for N; the step of the reranking; the request with the first k | AC-001; unit tests |
| FR-007 | No recipe: no step, no field, no line | AC-001 (first run), AC-005; unit test of the bytes of an entry |
| FR-008 | `retrieved[].score`, `reranked` | AC-001 |
| FR-009 | Spec 2's summary, unchanged; difference 21 | AC-002, AC-003 |
| FR-010 | The time check between pairs; `timeout` with the retrieved list | Unit tests of the pipeline step |
| FR-011, FR-012 | The reranker is not a model call and calls no provider | Unit tests; AC-001 (the status line and costs of spec 3) |
| FR-013 | The bound computed as before | AC-008 (`bound of a question: 0.00527526`) |
| FR-014 | research.md, sections 1, 2 and 7 | Plan check |
| FR-015 | `runs.json`; the label `run:exp-rerank-n50` | AC-008, AC-009 |
| FR-016 | `rerank fetch`; step 10b | AC-007, AC-008; unit tests of the fetch |
| FR-017 | The recording job; `PROJECT.md` unchanged | AC-009 |
| FR-018 | T001: the rebase after spec 004's merge | Review |
| FR-019 | `rerank check`; the label `rerank:check` | AC-007 |
| FR-020, FR-021 | `run compare`, `run report`; section 7 | AC-009, AC-010 |
| FR-022, FR-023 | Sections 5 and 8 of the experiment document | AC-010; the owner's decision |
| FR-024 | `run compare` refuses an incomplete run | AC-009 |
| SC-001 | The example, k = 3, N = 6 | AC-001, AC-002 |
| SC-002 | Steps 4b and 10a | AC-004 |
| SC-003 | No change without a recipe | AC-005 |
| SC-004 | The experiment run | AC-008, AC-009 |
| SC-005 | Section 7 | AC-010 |
| SC-006 | Registry check; `PROJECT.md` | AC-009 |

All 10 checks appear in the table.

## Points the spec leaves open

The plan reads them as follows. If the owner or the code review agent reads a point differently, the spec is amended first.

1. **Where the two new steps stand.** Step 4b (the recipe) right after step 4, since a recipe that does not exist makes the config not sound; step 10b (the reranker ready) after step 10a of spec 004, so that a wrong baseline is reported before anything is downloaded or opened, and before the bounds and any question.
2. **A real recipe with `--stand-in`** is refused as naming no recipe (research.md, section 11).
3. **"At most N" in the check**, "exactly 50" in AC-009 (research.md, section 11).
4. **How the reranker is cut when the time limit passes**: between two pairs; a pair in progress is not interrupted (research.md, section 5).
5. **The scores of a question that timed out during reranking** are not recorded, since not all candidates were scored; FR-008's "the scores of the other candidates" applies to a question whose reranking ended. 
6. **The changes of FR-005** are made in the texts of specs 3 and 004 after the rebase (T003).
7. **The experiment marker after spec 004.** Spec 004 removes the deselection of `experiment` once its own results are in; this feature then adds it again for its own tests until its result is in (T004, T048).
8. **AC-005 has no acceptance test of its own**, as AC-007 of spec 004: its command is the selection; it is typed in T048. AC-007 and AC-008 are steps of a workflow job, made once.

## The owner's part

1. Nothing before the paid run: its go-ahead was given on 2026-11-30.
2. Set the labels when an agent cannot (`rerank:digests`, `rerank:check`, `run:exp-rerank-n50`).
3. Decide if the timing check reports a round above 30 seconds, scores that do not repeat, or digests that do not agree with the Hugging Face API.
4. Read the result in the experiment document and decide; the spec agent records the decision.
5. Merge the pull request by squash.

## Risks

| Risk | What happens | What is done |
|---|---|---|
| The files disappear from Hugging Face or the revision is rewritten | The run cannot be repeated | The digests make a changed file visible; a copy as a release asset, as for the index dump, is a later choice of the owner, allowed by the licence |
| The reranking takes longer on the runner than estimated | Questions end as `timeout` | The timing check measures the worst case first; above 30 seconds the owner is told before the paid run |
| `onnxruntime` gives slightly different scores on another processor of the runner pool | Near-equal candidates may swap between two runs | Not measured by this feature; the timing check shows whether scores repeat on one machine, and the record keeps every score |
| An abandoned question keeps the CPUs busy | The next question's latency grows | The reranking stops between two pairs once abandoned |
| Spec 004 changes before it is merged | The `--baseline` option or the job differ from what this plan reads | T001 compares spec 004's merged contracts with the references of this plan before the first test; a difference is reported |
| The extra makes the lock file move other packages | Other commands change | T008 confirms that `uv sync --locked` without the extra installs the same versions as before |
| A push while a recording job runs | The branch diverges | No push from a label until its job has ended; then the branch is pulled |
| The description of the pull request is stale at the merge | The squash commit describes another state | Written and checked against the head before the owner is asked to merge |

## Complexity Tracking

No rule of the constitution is violated; nothing needs a justification here.

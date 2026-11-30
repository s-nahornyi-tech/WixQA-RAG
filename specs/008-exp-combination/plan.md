# Implementation Plan: The combination run, the four retrieval changes together

**Branch**: `008-exp-combination` | **Date**: 2026-11-30 | **Spec**: [spec.md](spec.md) | **Experiment document**: [experiment.md](experiment.md)

**Input**: Feature specification from `/specs/008-exp-combination/spec.md`, approved by the owner on 2026-11-30 (the text of commit `bf1ef60`)

## Summary

The feature makes run 5 of the owner's plan of 2026-11-30: one run of the config `exp-combination` on `golden-001`, which differs from the baseline run `20261129T223523Z-baseline` in the four parameters that specs 004 to 007 each measured alone: k = 10, the index `wixqa-002`, the method `hybrid-rrf-v1` and the reranking recipe `ce-minilm-l6-n50`. Under the constitution 1.4.0 (Principle VI) it is a *combination run*: it is recorded with the baseline and, for each parameter, its two values and its measuring run, compared pairwise with the baseline run, and its verdict is about the four changes together and about none of them alone. No run of this feature exists today, and this plan contains no result: every number below is a value of the spec, a fact read from a named source, an estimate that is called one, or example data written by hand.

The technical approach:

- **Step 10a of `run make` recognises a combination run** (research.md, section 2). With `--baseline` and a config that differs in two or more parameters, the command looks in the registry for the measuring run of each changed parameter: an experiment run on the same baseline that changed that parameter with the same two values, passes its check and is complete (section 3). When each has exactly one, the run is made; otherwise it is refused with spec 004's reason line unchanged and, when at least one changed parameter has a measuring run, one further line per parameter that has none or more than one. No option is added; the workflow is not changed.
- **The record gains `config.combination`**, with `config.experiment` `null`; `combination`, like `experiment`, is not a parameter (section 4).
- **The run check gains difference 22**, the check of a combination run against the registry: its baseline, its parameters and values, and each named measuring run (section 5).
- **The hybrid method hands its first N to the reranker**: the pipeline asks `Settings.retrieve` for the recipe's N candidates when a reranker is set, as it already asks the dense search; everything else of the two steps exists (section 6).
- **The guard of the merge of spec 006 is removed** with its two tests, its example config and its entries in the lists of the example data (section 7).
- **The paid run uses spec 004's mechanism unchanged**: the label `run:exp-combination` and `specs/008-exp-combination/runs.json` (section 11). The job restores `wixqa-002`, installs the extra `rerank` and fetches the reranker's files because the config names the recipe.

## Technical Context

**Language/Version**: Python 3.14 (unchanged)

**Primary Dependencies**: none added. The optional extra `rerank` of spec 007 is installed by the paid-run job, as for spec 007's run.

**Storage**: files: `evals/configs/exp-combination.json` and one new run record under `evals/runs/`, in version control; `specs/008-exp-combination/runs.json`, read by the workflow; four example configs under `tests/data/configs/`, one removed. The indexes `wixqa-001` and `wixqa-002`, restored from their snapshots by the workflow, unchanged; the example index `harness-titled`, built by the checks in their store.

**Testing**: pytest, with the tiers of specs 1 to 007. One acceptance test per check, `tests/acceptance/test_s8_ac_NNN_<words>.py`, except AC-007 (the selection itself) and AC-009 (the command of a workflow step, made once). Unit tests of the lookup of measuring runs, step 10a's reason lines, difference 22, the leaves of a config, the pipeline's hand-over and the config reading, all with stand-ins and no network. The marker `experiment` for AC-010 and AC-011 (research.md, section 12).

**Target Platform**: Linux; the GitHub-hosted runner `ubuntu-24.04` of a public repository for the paid run; the agents' workspaces for everything that needs neither a key nor the dataset host.

**Project Type**: cli: one Python package with a command-line entry point.

**Performance Goals**: none as a target. Estimated, not measured: a median of about 3.7 seconds per question, a run of about 12 to 15 minutes; the time limit of 60 seconds per question and the job's limit of 240 minutes stay (research.md, section 10).

**Constraints**:

- A paid run starts only with the owner's go-ahead; the one paid run of this feature has it (2026-11-30). A further attempt is told to the owner first (FR-018).
- For a run that names no baseline, or whose config differs from the baseline's in one parameter, nothing that `run make` does, prints or writes changes; for a config with only the method, only a recipe, or neither, nothing that a run does changes (FR-006, FR-016). No number of an acceptance check of specs 1 to 3 and 004 to 007 changes (SC-003).
- No record of `evals/runs/`, `evals/indexes/` or `evals/diagnostics/`, no config of specs 004 to 007, no recipe changes (FR-021). The line `- Baseline run:` of `PROJECT.md` stays (FR-022).
- `runs.py` imports neither the store nor a provider; the lookup reads files only.
- No new key, no new secret, no new provider, no workflow change for the run.
- Sections 1 to 6 of `experiment.md` are approved and are not changed by this plan, apart from section 6's run line, which section 6 itself provides for.

**Scale/Scope**: one config, one request file, one extended step, one new difference of the check, one changed line of the pipeline, one guard removed; one paid run of 200 questions. 28 functional requirements, 6 success criteria, 11 acceptance checks.

## The bound of a question, the largest request and the cost (FR-019)

Stated before the paid run, as FR-019 requires; the arithmetic is in research.md, section 9.

| What | Value | How |
|---|---|---|
| Bound of a question | **0.00889776 US dollar** | The k = 10 run's recorded bound 0.00877476, plus 3 generation calls × 10 passages × 41 bytes (the longest passage of `wixqa-002` is 41 bytes longer than that of `wixqa-001`, from the title run's recorded bound) × 0.10 ÷ 1,000,000 = 0.00012300. AC-009 checks the printed line |
| Upper limit of the input of one generation request | **24,641 tokens** | 356 (instructions) + 32 + 10 × 2,333 (longest passage, url and 16) + 257 (longest question) + 256 = 24,231 on `wixqa-001`, plus 10 × 41 |
| The provider's input limit of `gpt-6-luna` | 922,000 tokens | The model page, read again on 2026-11-30 (research.md, "Facts checked"). 24,641 is within it, about 37 times over |
| Estimate of the cost of the run | about 0.065 to 0.11 US dollar, middle about 0.077 | An estimate from the five records (experiment.md, section 2); the run stops before it could spend more than 1.00 |

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

Checked against version 1.4.0, approved by the owner on 2026-11-30.

| Rule of the constitution | Applies | How this plan meets it |
|---|---|---|
| I. Index Audit | Yes | The paid run passes the audit gate of step 9 on `wixqa-002` before anything is retrieved; unchanged. The keyword side is checked to hold exactly the 11,656 passages of the index (spec 006) |
| II. Article-level metrics on the actual lists | Yes | The retrieved list holds the 50 candidates as the reranker received them, the generation list the 10 passages placed in the request; both are recorded and measured by spec 2's summary in the three breakdowns (FR-011). No metric is computed on the dense, keyword or whole fused list |
| III. Fixed golden set; pairwise comparison; incomplete runs | Yes | On `golden-001`; compared with the baseline run by `run compare`, gained and lost with their questions; an incomplete run is not compared (FR-027). Difference 22 refuses a combination on a held-out set |
| IV, V. Labels and the judge | No | No label and no judge; every context and answer is kept for spec 4 (FR-026) |
| VI. One change, one run; combination run | Yes | The config differs from `baseline-001` in four parameters, each measured alone by a complete experiment run against the same baseline on the same set; the record names the baseline and, for each parameter, its two values and its measuring run; step 10a refuses any other run that differs in two or more parameters; difference 22 verifies the record against the registry. The verdict justifies a decision about the four together and about none of them alone (FR-025). Each value keeps the meaning it had when measured (FR-002, FR-010) |
| VII. Failures are separate | Yes | Statuses as in specs 006 and 007 (FR-015); a question that ends in the reranking keeps its retrieved list and has no generation list, so it is not a retrieval miss |
| VIII. Breakdowns | Yes | Every number of both lists in the three breakdowns; gained and lost also among single- and multi-article questions (FR-023) |
| IX. Cost and latency; budget | Yes | Cost and latency of both runs side by side; the budget stays 1.00; the bound is stated before the run (above). Both runs have concurrency 1 |
| X. Evidence before decisions | Yes | Each value cites its measuring run (spec, "Evidence"); the composition of FR-010 is recorded as the owner's choice, chosen as a starting point, no run; the estimates are named estimates; no numeric quality target |
| Scope and non-goals | Yes | No model trained, no data edited, no service |
| Stack | Yes | No new dependency; the recipe file records the reranker's revision and digests; no new secret |
| Run Record Format | Yes | `config.combination` in the form that "Run Record Format" describes for a combination run; additions only, which spec 2 allows; the record of every other run is unchanged |
| Workflow: approved spec; tests first | Yes | Approved on 2026-11-30. Every test of a story is written and shown red before its implementation; the tests of AC-010 and AC-011 before the run |
| Workflow step 4: a combination run is compared with the baseline run | Yes | `run compare --first 20261129T223523Z-baseline --second <id>`; the comparison with the k = 10 run stands next to it, for information only (FR-024) |
| Workflow: one branch, one pull request; `exp` | Yes | Pull request #25 from `008-exp-combination`, type `exp`; its description ends with `Spec: specs/008-exp-combination`, `Closes #24`, `Run:` and `Compared-With: 20261129T223523Z-baseline` |
| Public texts | Yes | README and `evals/README.md` are changed to what the repository contains at each stage |
| Governance | Yes | No amendment follows from this plan; the texts of specs 004, 006 and 007 that this spec changes are marked by FR-017 |

**Result before research**: pass. **Result after design**: pass. The design adds things the spec does not name: the function `runs.against_baseline`, the lookup `runs.measuring_runs`, the number 22 of the new difference, and the words of the new reason and difference lines. Each serves a requirement (FR-003, FR-004, FR-007) and conflicts with no rule.

## Project Structure

### Documentation (this feature)

```text
specs/008-exp-combination/
├── spec.md              # Approved by the owner on 2026-11-30
├── experiment.md        # Sections 1-6 approved with the spec; 7 and 8 after the run
├── plan.md              # This file
├── research.md          # Choices, facts with sources, estimates
├── data-model.md        # Row g, the measuring run, the combination entry, difference 22, the example data
├── quickstart.md        # Part A without a key; part B on GitHub in order
├── runs.json            # The one run of this feature, for the workflow
├── contracts/
│   ├── cli.md           # run make with two or more parameters; run check; the paid run's lines
│   └── records.md       # exp-combination.json, run.json, an entry, Python names
├── checklists/
│   └── requirements.md
└── tasks.md             # Written by /speckit-tasks

specs/004-exp-more-passages/spec.md, data-model.md   # Marked by the spec agent (FR-017): FR-004; Step 10a, row g
specs/006-exp-hybrid-search/spec.md, data-model.md   # Marked (FR-017): Clarifications, the guard; FR-002, step 5; FR-008; the row of the guard
specs/007-exp-reranker/spec.md                       # Marked (FR-017): FR-006
```

The texts of FR-017 are marked with this plan, in the note form that spec 007 used for its FR-005: the old text kept, a note `*(Changed on 2026-11-30 by spec 008, …)*` after it.

### Source Code (repository root)

```text
.github/workflows/checks.yml       # and not experiment until the result (DevOps agent)
.github/workflows/acceptance.yml   # The same in the scopes example and full; nothing else
src/wixqa_rag/
├── runs.py                        # against_baseline, measuring_runs, _leaves without combination, difference 22, run check's lines
├── making.py                      # Step 10a through against_baseline; the lines; config.combination
├── pipeline.py                    # retrieve asked for the recipe's candidates when a reranker is set
├── pipelineconfig.py              # The guard removed
└── cli.py                         # The help text of --baseline
evals/configs/exp-combination.json # New
evals/runs/<run id>/               # The record of exp-combination
tests/
├── acceptance/                    # test_s8_ac_001_… to test_s8_ac_011_…, except 007 and 009; test_s6_method_with_reranking_refused.py removed
├── unit/                          # test_combination_example_data.py, test_against_baseline.py, test_runs_difference_22.py, test_making_combination.py,
│                                  # test_pipeline_hybrid_rerank.py, test_pipelineconfig_method_and_recipe.py; test_pipelineconfig_method_with_reranking.py removed;
│                                  # test_skeleton_example_data.py and test_exp_k4_example_data.py updated (the inventory)
└── data/configs/                  # Four configs added; harness-hybrid-rerank.json removed
README.md, evals/README.md         # The texts
```

**Structure Decision**: Everything about baselines, experiments and combinations stays in `runs.py`, which reads files only: step 10a of `run make` calls `runs.against_baseline`, as it called `runs.experiment_against`, and the check of a record calls the same lookup rules. `experiment_against` is kept as it is, so its unit tests stand unchanged. Nothing in `hybrid.py`, `reranking.py`, `store.py`, `bounds.py`, `metrics.py`, `providers.py` or `questionsets.py` changes.

## Where the commands run

| Workflow | Starts | What runs |
|---|---|---|
| An agent's workspace | By the agent | AC-001 to AC-006 with a PostgreSQL; AC-008; unit tests without the marker `reranker`; after the run AC-010 and AC-011 |
| `checks.yml` | By itself | The same, without `reranker` and, until the result, without `experiment` |
| `acceptance.yml`, scopes `example` and `full` | A person | The same tests with the provider tests of earlier specs |
| `acceptance.yml`, label `run:exp-combination` | A person, go-ahead of 2026-11-30 | AC-009: the combination run, budget 1.00 |

**Cost.** Nothing but the paid run calls a provider. It is estimated at about 0.065 to 0.11 US dollar and stops before it could spend more than 1.00. The model files of the reranker are fetched once, about 92 MB, at no charge.

## How the work is delivered

One pull request, #25 from `008-exp-combination`, already open as a draft; issue #24.

1. **The plan and the task list** with the marks of FR-017, committed by the orchestrator.
2. **Setup** (DevOps agent): the deselection of `experiment` again.
3. **Tests first** (testing agent): the example configs and the inventory; the tests of AC-001 to AC-006 and AC-008; unit tests of every new rule; the guard's tests removed and their example config with them. A run shows the new tests red.
4. **Implementation** (coding agent): the guard removed, the hand-over, step 10a, the record, difference 22, the config; until green in a workspace and in `checks`.
5. **The tests of the result** (AC-010, AC-011), red until the run.
6. **Texts**, then **review** (code review agent): the diff against the spec, the experiment document and the constitution 1.4.0, in particular that a run with one or no changed parameter, and a config with only one of the method and the recipe, do what they did. Findings are closed, each fix test first.
7. **`acceptance`, scopes `example` and `full`**, on the reviewed head.
8. **The combination run** (`run:exp-combination`, paid), from the reviewed head. The job adds its record to the branch.
9. **The result**: `run check`, the two `run compare` and the two `run report` on the record; sections 6 and 7 of the experiment document from that output only.
10. **The owner's decision**, recorded in section 8 by the spec agent on the owner's word.
11. **The deselection of `experiment` removed**, once sections 7 and 8 are on the branch, so that AC-010 and AC-011 run green in `checks` (AC-011 reads the names of section 8).
12. **The texts and the pull-request description**, written to what was built and found and checked against the head, before the owner merges by squash.

## Requirement coverage

| Requirement | Met by | Checked by |
|---|---|---|
| FR-001 | `evals/configs/exp-combination.json` | AC-008, AC-009 |
| FR-002 | No recipe, method or index changes; the config's values byte for byte from the experiment configs | AC-008; review |
| FR-003 | `runs.measuring_runs`; `runs.against_baseline` | AC-001, AC-005, AC-009; unit tests |
| FR-004 | Row g's lines | AC-005; unit tests |
| FR-005 | The lines `baseline:`, `combination:`, `changed parameter: …, measured by …` | AC-001, AC-009 |
| FR-006 | `config.combination`; `config.experiment` `null`; no key for other runs | AC-001, AC-010 |
| FR-007 | Difference 22; `run check`'s lines | AC-002, AC-006, AC-010; unit tests |
| FR-008 | The guard removed; its tests and config removed | AC-001, AC-004; the selection (AC-007) |
| FR-009, FR-010 | `retrieve` asked for N with a reranker | AC-001, AC-003, AC-004, AC-010; unit tests |
| FR-011 | Spec 2's summary on the two lists, unchanged | AC-002, AC-003, AC-010 |
| FR-012 | The fields of specs 006 and 007, none added | AC-001, AC-003 |
| FR-013 | Difference 21 for the order; fusion recomputed by the checks | AC-003, AC-004, AC-010 |
| FR-014 | The keyword side and the reranker's input from the index's passage texts, unchanged | AC-009 (`keyword side: …, 11656 passages`) |
| FR-015 | Statuses of specs 006 and 007 | Unit tests of the pipeline |
| FR-016 | No change for a config with only one of the two or neither | AC-007; unit tests |
| FR-017 | The marks in specs 004, 006 and 007 | Review |
| FR-018 | `runs.json`; the label; the workflow unchanged | AC-009 |
| FR-019 | This plan, "The bound of a question …"; the command's line | AC-009 |
| FR-020 | The config: every other value of `baseline-001` | AC-008 |
| FR-021, FR-022 | Nothing else written; `PROJECT.md` unchanged | AC-010 (fingerprints, baseline line) |
| FR-023, FR-024 | `run compare` twice, `run report` twice; section 7 | AC-010, AC-011 |
| FR-025, FR-026 | Sections 7 and 8 | AC-011; the owner's decision |
| FR-027 | `run compare` refuses an incomplete run | AC-009, AC-010 |
| FR-028 | The experiment document's form | Review; AC-010 (`- Combination run:`) |
| SC-001 | The example | AC-001, AC-002 |
| SC-002 | Row g, difference 22 | AC-005, AC-006 |
| SC-003 | No change elsewhere; the guard's test removed | AC-007 |
| SC-004 | The combination run | AC-009, AC-010 |
| SC-005 | Section 7 | AC-011 |
| SC-006 | Registry check; fingerprints; `PROJECT.md` | AC-010 |

All 11 checks appear in the table.

## Points the spec leaves open

The plan reads them as follows (research.md, section 13). If the owner or the code review agent reads a point differently, the spec is amended first.

1. **AC-009 has no test**, as the paid checks of specs 004 to 007: AC-007's words "which is marked as paid" are read as "AC-009 is not in the selection". A test marked `paid` would run in the job of `acceptance:paid` and could make a second paid run into the registry; AC-009 says the run is made once and not repeated by a test suite.
2. **The order of reason lines** of a refused run: rows a to f, row g, then this spec's lines in the order of the dotted paths.
3. **The measuring runs are looked for whenever row g is examined**, also when rows a to f fail, so that every reason is shown at once.
4. **The words of the new lines**, which the spec describes by what they name and state, are fixed in contracts/cli.md.
5. **A record with `config.combination` of any value** is examined by difference 22; one without the key is not.
6. **`run report`** prints nothing of the combination.
7. **AC-007 has no test of its own**, as in specs 004 to 007: its command is the selection; it is typed once the deselection of `experiment` is removed.
8. **"The workflow is not changed" (FR-018)** is read as: no step, job or request of the workflow changes, and the workflow files reach `main` as they are on `main`. While the work is in progress, the selections of `checks.yml` and of the scopes of `acceptance.yml` leave out the marker `experiment`, as in specs 004, 006 and 007, so that `checks` stays green while the tests of AC-010 and AC-011 wait for the run; the line is removed again before the merge, and the diff of `.github/` against `main` is then empty (T004, T045).

## The owner's part

1. Nothing before the paid run: its go-ahead was given on 2026-11-30.
2. Set the label `run:exp-combination` when an agent cannot.
3. Decide if the run is incomplete or fails, before any further attempt (FR-018).
4. Read the result in the experiment document and decide; the spec agent records the decision.
5. Merge the pull request by squash.

## Risks

| Risk | What happens | What is done |
|---|---|---|
| A further experiment run on the baseline with one of the four parameters and the same values is recorded before the paid run | Step 10a refuses the combination as measured twice | None is planned; if one appears, the owner is told before the run (spec, edge cases) |
| The lookup takes a run on another baseline for a measuring run | The record would name a run that did not measure against this baseline | Step 2 of the lookup compares the baseline; difference 22 verifies it again |
| The reranking of 50 passages of `wixqa-002` takes longer than estimated | Questions end as `timeout` | The record shows it; the timing check of spec 007 measured 2.0 to 2.5 seconds for the 50 longest passages, far within 60 |
| `results.jsonl` larger than estimated | The commit of the record is larger | 8 to 10 MB estimated; GitHub refuses files above 100 MB only |
| A push while the recording job runs | The branch diverges | No push from the label until its job has ended; then the branch is pulled |
| The guard's tests removed without the guard, or the reverse | A red selection, or a guard without a test | Both in the same phase, the tests' removal first, the guard's removal right after (tasks.md) |
| The description of the pull request is stale at the merge | The squash commit describes another state | Written and checked against the head before the owner is asked to merge |

## Complexity Tracking

No rule of the constitution is violated; nothing needs a justification here.

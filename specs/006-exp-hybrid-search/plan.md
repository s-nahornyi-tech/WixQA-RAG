# Implementation Plan: Experiment 3, hybrid retrieval (dense and keyword search, fused by rank)

**Branch**: `006-exp-hybrid-search` | **Date**: 2026-11-30 | **Spec**: [spec.md](spec.md) | **Experiment document**: [experiment.md](experiment.md)

**Input**: Feature specification from `/specs/006-exp-hybrid-search/spec.md`, approved by the owner on 2026-11-30 (text of commit `2c0588d`)

## Summary

The feature makes the third experiment of row 5a: retrieval changes from dense search alone to the fixed recipe `hybrid-rrf-v1`, which fuses the dense list with a keyword list of PostgreSQL's built-in full-text search by Reciprocal Rank Fusion, and passes the first five fused passages to generation as the baseline passes its five. Before the paid run, a depth check of retrieval alone shows where the gold articles of `golden-001` stand in each list; the owner chooses the number of candidates per list from it, and only then is the experiment run made, compared with the baseline run, and recorded in the experiment document. No run or check of this feature exists today, and this plan contains no result: every number below is a value of the spec, a fact read from a named source, an estimate that is called one, or example data written by hand.

The technical approach:

- **One optional config key**, `retrieval.method`, whose one written value is `hybrid-rrf-v1`; absent means dense search as today. `"dense"`, `null` and every other value are refused, so the leaf is never `null` and `baseline_value: null` in the experiment block means "absent" (research.md, section 6).
- **The keyword side is a temporary table** of the run's own database session, made from the `passages` table of the audited index with `to_tsvector('english', text)`, checked against that table and against the audit, and dropped after the run. The schema of `wixqa-001`, its snapshot and its records do not change (research.md, sections 1 and 9).
- **The search in the pipeline**: spec 3's `Settings.search(vector, top_k, time_left)` stays as it is for dense search, so spec 3's tests and their doubles keep checking the dense path unchanged; a hybrid run sets a new, optional `Settings.retrieve(question, vector, top_k, time_left)` (contracts/records.md, "Python names").
- **The keyword list** is one SQL query: the distinct stems of the question joined by OR, matched with `@@`, ranked by `ts_rank(stems, query, 1)`, ties by article id and passage number (research.md, section 2). **The dense list** is spec 3's search with *N* in place of k.
- **Fusion** is a pure function with exact fractions in a new module `hybrid.py` (research.md, section 4). *N* is a constant of that module, unset until the owner's choice is recorded in the spec; until then a hybrid config is refused (research.md, section 5).
- **The depth check** is a new command, `retrieval depth`, built from the same functions; its result goes to `evals/diagnostics/<id>/`, apart from the run registry (research.md, section 7).
- **The workflow**: spec 004's label `run:<name>` and request file `runs.json`, with one optional field `kind` (`run` or `depth`) for the depth check (research.md, section 8; contracts/workflow.md). The experiment run uses spec 004's `--baseline` option.

## Technical Context

**Language/Version**: Python 3.14 (unchanged)

**Primary Dependencies**: none added; `uv.lock` does not change. PostgreSQL's built-in full-text search needs no extension (research.md, F2 to F6).

**Storage**: files: `evals/configs/exp-hybrid.json`; one result of the depth check under `evals/diagnostics/`; one new run record under `evals/runs/`; `specs/006-exp-hybrid-search/runs.json`; three example configs under `tests/data/configs/`. The index `wixqa-001` in PostgreSQL 18 with pgvector 0.8.7, restored from its snapshot, unchanged; a temporary table per run session.

**Testing**: pytest, with the tiers of specs 1 to 004. One acceptance test per check without a paid call, `tests/acceptance/test_s6_ac_NNN_<words>.py`; unit tests of fusion, of the setting, of the keyword side and of the depth summary. Spec 004's marker `experiment` for the tests that read the recorded results (research.md, section 10). AC-007 and AC-011 are commands of a workflow step, made once; AC-005 is the selection itself.

**Target Platform**: Linux; GitHub-hosted runner `ubuntu-24.04` for the paid steps; the agents' workspaces for everything that needs no key.

**Project Type**: cli: one Python package with a command-line entry point.

**Performance Goals**: none as a target. A run of 200 questions at concurrency 1 and 60 seconds per question ends within 200 minutes at the very most; the job's limit of 240 minutes stays. The keyword side and the keyword query are expected to add seconds to the run and milliseconds to tens of milliseconds to a question (an estimate; research.md, section 1); the record gives the latency.

**Constraints**:

- No code before spec 004 is merged into `main` and this branch is brought up to it: the option `--baseline`, step 10a and the workflow's `runs.json` come from it.
- Both paid steps have the owner's go-ahead of 2026-11-30. The experiment run starts only after the owner's choice of *N* is recorded in the spec (FR-027). A further attempt is told to the owner first.
- For a config without `retrieval.method`, nothing that `run make` does, prints or writes changes (FR-011); no number of an acceptance check of specs 1 to 004 changes.
- `hybrid.py` and `runs.py` import neither the store nor a provider; all SQL stays in `store.py`.
- Nothing is written into the schema of an index; the snapshot of `wixqa-001` and its restore are not changed.
- The line `- Baseline run:` of `PROJECT.md` does not change.
- The experiment document's sections 1 to 6 are approved and are changed only by the amendment of FR-027.

**Scale/Scope**: one config key, one recipe, one new command, one paid check (about 0.00007 US dollar) and one paid run of 200 questions (about 0.037 to 0.054), one experiment document. 28 functional requirements, 9 success criteria, 12 acceptance checks.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

Checked against version 1.4.0.

| Rule of the constitution | Applies | How this plan meets it |
|---|---|---|
| I. Index Audit | Yes | The run and the depth check pass the audit gate first. The keyword side, which retrieval also queries, is checked against the `passages` table and against `articles_in_index` of that audit; a difference stops before anything is spent (research.md, section 9) |
| II. Article-level metrics on the actual lists | Yes | The retrieved list and the generation list are both the fused first five; both sets of numbers are reported. The lists before fusion are kept in `candidates`, and no metric is computed on them. The depth check's numbers are diagnostics, written apart and never reported as retrieval metrics (FR-025) |
| III. Fixed golden set; pairwise comparison; incomplete runs | Yes | The run is on `golden-001`, compared pairwise with the baseline run by `run compare`. The choice of *N* on `golden-001` is said next to the verdict (FR-028); no held-out set is used |
| IV, V. Labels and the judge | No | No label and no judge; every context and answer is kept |
| VI. One change, one run | Yes | `exp-hybrid` differs from `baseline-001` in `retrieval.method` only; the recipe's values stand under its name, as `line-pack-v1` does, and are not config leaves. `keyword_side` stands outside `config`. The record's block is `retrieval.method`, `null` → `"hybrid-rrf-v1"`, and its `null` is unambiguous for this path (research.md, section 6) |
| VII. Failures are separate | Yes | A failed or timed-out search ends the question as today; the statuses keep their meaning (FR-010) |
| VIII. Breakdowns | Yes | The experiment document and the depth summary give every number for all, single-article and multi-article questions |
| IX. Cost and latency; budget | Yes | The run has the budget of 1.00; its bound is the baseline's. The depth check has a budget and records its cost. The keyword side costs nothing at the provider |
| X. Evidence before decisions | Yes | Every value of the recipe is chosen as a starting point, no run, except 60 (the paper) and *N* (the owner, from the depth check, named with its identifier). The decision rule is the template's default, fixed before the run |
| Scope and non-goals | Yes | No dataset change; no extension; no service |
| Stack | Yes | PostgreSQL with pgvector, as decided; the models and prices of `baseline-001` |
| Run Record Format | Yes | The experiment block in spec 2's form; additions (`keyword_side`, `candidates`, the places in `retrieved`) are allowed by spec 2's rule that its check ignores additions |
| Workflow: approved spec; tests first | Yes | Approved on 2026-11-30. Tests of each story are written first and shown red |
| Workflow step 4 | Yes | The run is compared with the baseline run |
| Workflow: one branch, one pull request; `exp` | Yes | The pull request from `006-exp-hybrid-search` has the type `exp`; it ends with `Spec:`, `Closes #<issue>`, `Run:` and `Compared-With: 20261129T223523Z-baseline` |
| Public texts | Yes | README and `evals/README.md` follow what the repository contains |
| Governance | Yes | No amendment of the constitution. Notes added to spec 2's and spec 3's documents, marked "Added on 2026-11-30 by spec 006", record two clarifications; no rule of those specs changes |

**Result before research**: pass. **Result after design**: pass. The design adds three things the spec does not name: the field `kind` of `runs.json` (FR-026), the refusal of a hybrid config while *N* is unset (FR-027), and the comparison of the keyword side with the audit's article count (FR-005). Each serves a requirement and conflicts with no rule.

## Project Structure

### Documentation (this feature)

```text
specs/006-exp-hybrid-search/
├── spec.md              # Approved by the owner on 2026-11-30
├── experiment.md        # Sections 1-6 approved with the spec; N by amendment; 7 and 8 after the run
├── plan.md              # This file
├── research.md          # Choices, SQL, facts with sources, cost
├── data-model.md        # The setting, the recipe, the keyword side, the records, the depth result
├── quickstart.md        # Part A without a key; part B the paid steps in order
├── runs.json            # The depth check and the experiment run, for the workflow
├── contracts/
│   ├── cli.md           # run make with the method; retrieval depth
│   ├── records.md       # exp-hybrid.json, the record additions, Python names
│   └── workflow.md      # The kind depth of runs.json
├── checklists/
│   └── requirements.md
└── tasks.md             # Written by /speckit-tasks

specs/002-evaluation-harness/data-model.md          # Note: baseline_value null (research.md, section 6)
specs/002-evaluation-harness/contracts/records.md   # The same note
specs/003-end-to-end-skeleton/data-model.md         # Note: retrieval.method, an optional fourth key
```

### Source Code (repository root)

```text
.github/workflows/acceptance.yml   # DevOps agent: kind depth of runs.json; recording of evals/diagnostics/
.github/workflows/checks.yml       # DevOps agent: "and not experiment" again until the results
src/wixqa_rag/
├── hybrid.py                      # New: the recipe's constants, fuse, article_place
├── depth.py                       # New: retrieval depth, summary_of
├── store.py                       # Adds make_keyword_side, keyword_search, drop_keyword_side
├── pipelineconfig.py              # Accepts retrieval.method (the one written value)
├── pipeline.py                    # Settings.retrieve (optional) -> Retrieval; places in retrieved; candidates; search unchanged
├── making.py                      # Step 10h; the hybrid search; keyword_side in run.json; drop at the end
└── cli.py                         # Adds the command group retrieval, with depth
evals/configs/exp-hybrid.json      # New
evals/diagnostics/<id>/            # New: the result of the depth check
evals/runs/<run id>/               # New: the record of exp-hybrid
tests/
├── acceptance/                    # test_s6_ac_001_… to test_s6_ac_012_…, except 005, 007 and 011
├── unit/                          # fuse, the setting, the keyword query's quoting, the depth summary, N against the spec
└── data/configs/                  # harness-hybrid.json, harness-method-dense.json, harness-method-unknown.json
README.md, evals/README.md         # The texts
```

**Structure Decision**: Fusion is pure and shared by the run and the depth check, so it gets a module of its own with no access to the store. The SQL of the keyword side joins the rest of the SQL in `store.py`. The depth check is a command of its own module, because it is not a run and writes no run record; it calls the audit gate, the store and the embedder as `run make` does.

## Where the commands run

| Workflow | Starts | Of this feature |
|---|---|---|
| An agent's workspace | By the agent | AC-001 to AC-004, AC-006, AC-010 with a PostgreSQL; unit tests; after the results AC-008, AC-009, AC-012 |
| `checks.yml` | By itself | The same tests without `experiment` until the results are on the branch |
| `acceptance.yml`, scopes `example` and `full` | A person | The same tests, with the provider tests of earlier specs |
| `acceptance.yml`, label `run:depth` | A person, go-ahead of 2026-11-30 | AC-011: the depth check |
| `acceptance.yml`, label `run:exp-hybrid` | A person, go-ahead of 2026-11-30, after *N* is recorded | AC-007: the experiment run |

**Cost.** No check without a key calls a provider. The depth check is estimated at about 0.00007 US dollar, the experiment run at about 0.037 to 0.054 (research.md, section 11); each stops before it could spend more than its budget. The index is restored from its snapshot; nothing is embedded again.

## How the work is delivered

One pull request from `006-exp-hybrid-search`, opened as a draft when the implementation starts, after spec 004 is merged and the branch is brought up to `main`.

1. **Setup** (DevOps agent): kind `depth` in the job that reads `runs.json`; recording of `evals/diagnostics/<id>/`; `and not experiment` again on this branch.
2. **Foundation** (testing agent, then coding agent): the example configs; the stems of the example confirmed on PostgreSQL 18; `hybrid.fuse` and the keyword side, tests first.
3. **User Story 1** (tests, then implementation): the setting, the hybrid search in `run make`, the record. The tests that make a hybrid run stay red until *N* is set (step 9 below); the refusals and the unchanged dense runs are green.
4. **User Story 2**: `retrieval depth`, tests first; green, since it passes each *N* itself.
5. **User Stories 3 and 4**: `exp-hybrid.json`, `runs.json`, and the tests that read the results (red).
6. **Texts**; **review A** of the whole diff by the code review agent. Findings closed, each fix test first.
7. **`acceptance`**, scopes `example` and `full`, on the reviewed head.
8. **The depth check** (paid), label `run:depth`; its result is added to the branch.
9. **The owner chooses *N*.** The spec agent presents the result in plain words with a translation; the owner chooses; the spec agent writes the amendment of FR-002 and of section 2 of `experiment.md`, with the identifier of the result; the owner approves it. The coding agent sets `hybrid.CANDIDATES_PER_LIST`; the tests of User Story 1 and the test of *N* against the spec turn green; **review B** of that diff.
10. **The experiment run** (paid), label `run:exp-hybrid`, from the reviewed head.
11. **The result**: `run check`, `run compare`, `run report`; sections 6 and 7 of the experiment document; the DevOps agent removes the deselection of `experiment`.
12. **The owner's decision**, recorded by the spec agent; the texts; the pull-request description; the owner merges by squash.

**Why the depth check comes before *N* is in the code.** The spec requires the choice from its result (FR-027), and the check passes each *N* itself, so it needs no value. **Why the runs come after a review.** A record names the commit of its code, and a run for the study's registry is refused when the checkout differs from it; a result made before the review would name code that the review then changes.

## Requirement coverage

| Requirement | Met by | Checked by |
|---|---|---|
| FR-001 | `pipelineconfig`: the setting and its refusals | AC-001, AC-004; unit tests |
| FR-002 | `hybrid.fuse`; `store.search` with *N*; `store.keyword_search` | AC-001, AC-002; unit tests |
| FR-003 | `evals/configs/exp-hybrid.json` | AC-006, AC-008 |
| FR-004 | A temporary table; no statement on the schema `idx_…` other than `SELECT` | AC-003, AC-008 |
| FR-005 | Step 10h and its check | AC-001, AC-003; unit tests |
| FR-006 | The workflow's restore unchanged | AC-007, AC-008 |
| FR-007 | `keyword_side` in `run.json` | AC-001, AC-008 |
| FR-008, FR-009 | `pipeline`: `Settings.retrieve`, `Retrieval`, the places, `candidates` | AC-001, AC-002 |
| FR-010 | `pipeline`: no search after a failed embedding; a failed search ends as today | AC-001 (`hxa-005`) |
| FR-011 | Without the key, the dense path of today; no new field written | AC-001, AC-003, AC-005 |
| FR-012, FR-013 | `runs.json`; label `run:exp-hybrid` | AC-007, AC-008 |
| FR-014 | The bound, printed as before; research.md, section 11 | AC-007 (`bound of a question: 0.00527526`) |
| FR-015 | `exp-hybrid.json` differs in the name and the setting only | AC-006 |
| FR-016 to FR-020 | `run compare`, `run report`; sections 5, 7, 8 | AC-008, AC-009; the owner's decision |
| FR-021 to FR-025 | `depth.py` | AC-010, AC-011, AC-012 |
| FR-026 | Kind `depth` of `runs.json`; label `run:depth` | AC-011 |
| FR-027 | The amendment; `hybrid.CANDIDATES_PER_LIST`; the refusal while unset; the test against the spec | AC-012; AC-008 (`candidates_per_list`) |
| FR-028 | Section 7 of the experiment document | AC-009 |
| SC-001 to SC-003 | The example | AC-001 to AC-004 |
| SC-004 | No change for a dense config | AC-005 |
| SC-005 | The experiment run | AC-007, AC-008 |
| SC-006 | Section 7 | AC-009 |
| SC-007 | Registry check; `PROJECT.md` | AC-008 |
| SC-008 | The example depth check | AC-010 |
| SC-009 | The depth check on `golden-001` and *N* recorded | AC-011, AC-012 |

All 12 checks appear in the table.

## Points the spec leaves open

The plan reads them as follows. If the owner or the code review agent reads a point differently, the spec is amended first.

1. **Where the keyword side is kept during a run (FR-004, FR-005).** A temporary table of the run's session (research.md, section 1).
2. **What "the stems of the question" are (FR-002, step 2).** The distinct stems that `to_tsvector('english', question)` gives; a repeated word counts once (research.md, section 2).
3. **How the keyword side is checked (FR-005).** Against the `passages` table both ways, by count, and against `articles_in_index` of the audit (research.md, section 9).
4. **The line order.** `keyword side:` right after `audit outcome:`, before spec 004's `baseline:` and `changed parameter:`.
5. **`baseline_value` `null` (FR-003).** The record and the check stay as they are; for `retrieval.method` the `null` means "absent", because the leaf can never be `null` (research.md, section 6). Notes are added to spec 2's documents.
6. **The depth check without a pipeline config (AC-010, AC-011).** The embedding model from the build record of the index, its price from the embedder as `index build` takes it, the limits of `baseline-001` written into the result (research.md, section 7). FR-021 asks for "the embedding model of `baseline-001`": for `wixqa-001` the build record names `text-embedding-3-small`, which is that model, and the check prints and records the model it used; for the example it is the stand-in, as for every run of the example.
7. **A depth check that stops at its budget (FR-026).** Exit code 3, nothing written; the owner is told before another attempt.
8. **How the request names the depth check on GitHub (FR-026).** Kind `depth` of `runs.json`, label `run:depth` (research.md, section 8).
9. **Where AC-012's "not later than the start time" is read.** The day of the amendment in FR-002 against `started_at` of the experiment run's `run.json`.
10. **The wording of "Terms" in the spec.** It says that keyword search ranks "by how often and how densely those words occur"; the recipe (FR-002, step 2) fixes the frequency ranking, which does not use density. The recipe governs; the wording of the terms is reported to the owner as a finding of the consistency check and is not changed by this plan.

## The owner's part

1. Nothing before the depth check: the go-ahead was given on 2026-11-30.
2. After the depth check: choose *N* from its result (20, 50 or 100, or another value with its reason), and approve the amendment that records it.
3. Set the labels when an agent cannot.
4. Read the result in the experiment document and decide; the spec agent records the decision.
5. Merge the pull request by squash.

## Risks

| Risk | What happens | What is done |
|---|---|---|
| The stems of the example differ on PostgreSQL 18 from those computed on 16.15 | AC-001's fixed lists would not hold | The testing agent confirms them on 18 before writing the tests; a difference is a gap of the spec, reported |
| Many passages of `wixqa-001` share a common stem such as `wix` or `site` | The keyword query ranks thousands of rows per question; the latency rises | Reported with the latency; not a part of the rule |
| The question vectors differ from the baseline's | The dense first five differ; `lost` rises for reasons not of fusion | The depth check's `dense, first 5, all found` shows it against 118 before the run; spec 004's repeat run measures it |
| The keyword side brings in passages much longer than the baseline's | Cost up to about 0.054 | Reported; the budget is far above |
| *N* is chosen on the golden set | The verdict may favour the experiment on these questions | Said next to the verdict (FR-028) |
| A push while a recording job runs | The job's commit is rejected | No push from a label until its recording job has ended |
| The general job changes what spec 004's runs do | A later run differs | The review compares the commands typed for kind `run` before and after |

## Complexity Tracking

No rule of the constitution is violated; nothing needs a justification here.

# Implementation Plan: Experiment 1, more passages (k = 10)

**Branch**: `004-exp-more-passages` | **Date**: 2026-11-30 | **Spec**: [spec.md](spec.md) | **Experiment document**: [experiment.md](experiment.md)

**Input**: Feature specification from `/specs/004-exp-more-passages/spec.md`, approved by the owner on 2026-11-30 (issue #16)

## Summary

The feature makes the first experiment of row 5a: k, the number of passages retrieved for a question and passed to generation, goes from 5 to 10, and nothing else changes. Two paid runs are made on `golden-001`: the repeat of the baseline config, which measures how much two runs of one config differ, and the run of k = 10, which is recorded as an experiment run on the baseline run. Both are compared pairwise with the baseline run, and the result is recorded in the experiment document before the owner decides. No run of this feature exists today, and this plan contains no result: every number below is a value of the spec, a fact read from a named source, an estimate that is called one, or example data written by hand.

The technical approach:

- **One option**, `--baseline ID`, for `run make`. With it, the command finds the one parameter in which the config differs from the config of the baseline run, refuses the run before anything is retrieved when that is not exactly one or when the baseline cannot be used, prints the parameter with both values, and writes `config.experiment` in the form that spec 2 already fixed. The check of a run record of spec 2 already verifies such a record; it is not changed. Contract: [contracts/cli.md](contracts/cli.md).
- **The comparison is the one of the run check**, moved into a function of `runs.py` that both use, so that the command and the check cannot disagree on what a parameter is.
- **One config file**, `evals/configs/exp-k10.json`, which is `baseline-001.json` with another name and `top_k` 10.
- **The workflow learns one general way to make a run**: a label `run:<name>` makes the run that the file `specs/<branch>/runs.json` names under that name, with its config and with or without the baseline that `PROJECT.md` names. The label `run:baseline` keeps making the run it makes today. Contract: [contracts/workflow.md](contracts/workflow.md).
- **No change to the pipeline** and no new dependency. k is already a field of the config, and the bounds already grow with it.
- **The results are read with the commands that exist**: `run check`, `run report` (with `--per-question` for the questions whose status differs) and `run compare`.

The reasons for each choice, the facts with their sources, the bounds and the estimate of the cost are in [research.md](research.md).

## Technical Context

**Language/Version**: Python 3.14 (unchanged)

**Primary Dependencies**: none added; `uv.lock` does not change.

**Storage**: files: `evals/configs/exp-k10.json` and two new run records under `evals/runs/` in version control; `specs/004-exp-more-passages/runs.json`, read by the workflow; three example configs under `tests/data/configs/`. The index `wixqa-001` in PostgreSQL with pgvector, restored from its snapshot by the workflow, unchanged.

**Testing**: pytest, with the tiers of specs 1 to 3. One acceptance test per check without a paid call, `tests/acceptance/test_s4_ac_NNN_<words>.py`; unit tests for the comparison of two configs and the reasons of each refusal. One new marker, `experiment`, for the tests that read the recorded runs of this feature (research.md, section 6). AC-009 and AC-012 are the commands of a workflow step, made once, with no test that repeats them, as AC-033 of spec 3.

**Target Platform**: Linux; GitHub-hosted runner `ubuntu-24.04` for the paid runs; the agents' workspaces for everything that needs no key.

**Project Type**: cli: one Python package with a command-line entry point.

**Performance Goals**: none as a target. A run of 200 questions at concurrency 1 and 60 seconds per question ends within 200 minutes at the very most; the job's limit of 240 minutes stays. The baseline's median latency was 1.445 seconds per question; the latency at k = 10 is not estimated.

**Constraints**:

- A paid run starts only with the owner's go-ahead; both paid runs of this feature have it (2026-11-30). A further attempt is told to the owner first (FR-007, FR-021).
- For a run that names no baseline, nothing that `run make` does, prints or writes changes (FR-006); no number of an acceptance check of specs 1 to 3 changes.
- `runs.py` keeps importing neither the store nor a provider.
- The line `- Baseline run:` of `PROJECT.md` does not change.
- The experiment document's sections 1 to 6 are approved and are not changed by this plan.

**Scale/Scope**: one option, one config, two paid runs of 200 questions, one experiment document. 21 functional requirements, 7 success criteria, 13 acceptance checks.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

Checked against version 1.4.0, approved by the owner on 2026-11-30.

| Rule of the constitution | Applies | How this plan meets it |
|---|---|---|
| I. Index Audit | Yes | Both paid runs pass the audit gate of step 9 before anything is retrieved; unchanged |
| II. Article-level metrics on the actual lists | Yes | Unchanged: both lists recorded; at k = 10 they are still the same list, and both sets of numbers are reported |
| III. Fixed golden set; pairwise comparison; incomplete runs | Yes | Both runs are on `golden-001`. Each is compared pairwise with the baseline run with `run compare`, which reports gained and lost with their questions. An incomplete run is not compared (FR-018, FR-021) |
| IV, V. Labels and the judge | No | No label and no judge; every context and answer is kept for spec 4 |
| VI. One change, one run; reference; combination run | Yes | `exp-k10` differs from `baseline-001` in `retrieval.top_k` only; the name stands outside `config`. The record names the baseline run, the parameter and both values; the command refuses any other difference before anything is spent, and the run check verifies the record again. The baseline is the run that `PROJECT.md` names. The repeat run differs in no parameter and names no baseline: it is neither an experiment run nor a combination run, and it justifies no decision on its own; it is read next to the verdict |
| VII. Failures are separate | Yes | Unchanged; the status counts of both runs are recorded side by side |
| VIII. Breakdowns | Yes | The experiment document gives every number for all, single-article and multi-article questions |
| IX. Cost and latency; budget | Yes | Each run has the budget of 1.00; cost and latency of both runs stand next to the result. Both runs have concurrency 1, so their latencies are compared |
| X. Evidence before decisions | Yes | The value 10 is recorded as chosen as a starting point, no run. The decision rule is relative to the baseline run and fixed before the runs; the decision cites the experiment run, the baseline run and the repeat run. The cost figures are named estimates |
| Scope and non-goals | Yes | Nothing changes in the data; no service |
| Stack | Yes | The models, the prices and the store of `baseline-001`, unchanged; the prices still match the provider's model pages (research.md, "Facts checked") |
| Run Record Format | Yes | `config.experiment` of an experiment run names the baseline run and the one parameter with both values, in spec 2's form; the repeat run has `experiment: null` |
| Workflow: approved spec; tests first | Yes | Approved on 2026-11-30. The tests of AC-001 to AC-008 are written first and shown red; the tests of AC-010, AC-011 and AC-013 are written before the runs |
| Workflow step 4: comparison with the baseline run | Yes | Both runs are compared with the baseline run (version 1.4.0) |
| Workflow: one branch, one pull request; `exp` | Yes | The pull request from `004-exp-more-passages` has the type `exp`; its description ends with `Spec:`, `Closes #16`, `Run:` (the experiment run) and `Compared-With: 20261129T223523Z-baseline` |
| Public texts | Yes | README and `evals/README.md` are changed to what the repository contains at each stage |
| Governance | Yes | No amendment follows from this plan |

**Result before research**: pass. **Result after design**: pass. The design adds two things the spec does not name: the file `runs.json`, which tells the workflow which runs the feature makes (FR-008, FR-019), and the marker `experiment` (AC-007). Both serve a requirement and conflict with no rule.

## Project Structure

### Documentation (this feature)

```text
specs/004-exp-more-passages/
├── spec.md              # Approved by the owner on 2026-11-30
├── experiment.md        # Sections 1-6 approved with the spec; 7 and 8 after the runs
├── plan.md              # This file
├── research.md          # Choices, facts with sources, bounds, cost
├── data-model.md        # The experiment block, step 10a, runs.json, example data
├── quickstart.md        # Part A without a key; part B the paid runs and the result
├── runs.json            # The two runs of this feature, for the workflow
├── contracts/
│   ├── cli.md           # run make --baseline: lines, reasons, verdicts
│   ├── records.md       # exp-k10.json, config.experiment as written, runs.json
│   └── workflow.md      # The label run:<name>; run:baseline unchanged
├── checklists/
│   └── requirements.md
└── tasks.md             # Written by /speckit-tasks

specs/003-end-to-end-skeleton/contracts/cli.md   # Edited: one note under run make that points to this feature's contract
```

### Source Code (repository root)

```text
.github/workflows/acceptance.yml   # Changed by the DevOps agent: the job that makes a run reads its request; run:<name>
pyproject.toml                     # Adds the marker experiment
src/wixqa_rag/
├── cli.py                         # Adds --baseline to run make
├── making.py                      # Step 10a; config.experiment in run.json; two result lines
└── runs.py                        # Adds experiment_against(); the check of an experiment uses the same comparison
evals/configs/exp-k10.json         # New
evals/runs/<run id>/               # Two new records: baseline-repeat and exp-k10
tests/
├── acceptance/                    # Adds test_s4_ac_001_… to test_s4_ac_013_…, except 009 and 012
├── unit/                          # Adds: experiment_against, step 10a
└── data/configs/                  # Adds harness-k4.json, harness-k4-two-changes.json, harness-budget-k4.json
README.md, evals/README.md         # Changed: the texts
```

**Structure Decision**: The comparison of two configs is pure file work and belongs to `runs.py`, next to the check that already does it; `making.py` calls it in one new step and writes its result. Nothing in `pipeline.py`, `store.py`, `bounds.py`, `providers.py` or `pipelineconfig.py` changes.

## Where the commands run

| Workflow | Starts | Runs of this feature |
|---|---|---|
| An agent's workspace | By the agent | AC-001 to AC-006 with a PostgreSQL; AC-008; unit tests; after the runs AC-010, AC-011, AC-013 |
| `checks.yml` | By itself | AC-001 to AC-006 and AC-008; the marker `experiment` is left out until the results are on the branch |
| `acceptance.yml`, scopes `example` and `full` | A person | The same tests, with the provider tests of earlier specs |
| `acceptance.yml`, label `run:baseline-repeat` | A person, go-ahead of 2026-11-30 | AC-012: the repeat run, budget 1.00 |
| `acceptance.yml`, label `run:exp-k10` | A person, go-ahead of 2026-11-30 | AC-009: the experiment run, budget 1.00 |
| Everywhere, once both records and section 7 are on the branch | | AC-010, AC-011, AC-013, and AC-007 as a whole |

**Cost.** No check without a key calls a provider. The two paid runs are estimated at about 0.037 and about 0.063 to 0.065 US dollar, together about 0.10 (research.md, section 4); each stops before it could spend more than 1.00. The index is restored from its snapshot; nothing is embedded again.

## How the work is delivered

One pull request from `004-exp-more-passages`, opened as a draft when the implementation starts.

1. **Setup** (DevOps agent): the marker `experiment`, deselected in `checks.yml` and in the scopes; the general job in `acceptance.yml` that reads `runs.json` (contracts/workflow.md); `run:baseline` unchanged.
2. **Tests first** (testing agent): the three example configs; the tests of AC-001 to AC-008; unit tests of the comparison and of each refusal. A run shows them red, AC-007 included.
3. **Implementation** (coding agent): `runs.experiment_against`, step 10a and the record in `making.py`, the option in `cli.py`, `evals/configs/exp-k10.json`. Green in a workspace and in `checks`.
4. **The tests of the result** (testing agent): AC-010, AC-011 and AC-013, marked `experiment`; red, since no run exists.
5. **Texts** (coding agent): README and `evals/README.md`.
6. **Review** (code review agent): the diff against the spec, the experiment document and the constitution 1.4.0, the workflow change included. Findings are closed, each fix test first, before any paid run.
7. **`acceptance`, scopes `example` and `full`**, on the reviewed head.
8. **The repeat run** (AC-012), then **the experiment run** (AC-009), each by its label, from the reviewed head, one after the other. Each job adds its record to the branch.
9. **The result** (coding agent): `run check`, `run compare` and `run report` on both records; section 6 and section 7 of the experiment document, the measured difference first. The DevOps agent removes the deselection of `experiment`.
10. **The owner's decision**, recorded in section 8 by the spec agent on the owner's word.
11. **The pull-request description** is written to what was built and found, and checked against the head, before the owner merges by squash.

**Why the runs come after the review.** A record names the commit of its code, and a run for the study's registry is refused when the checkout differs from it. Runs made before the review would name code that the review then changes.

**Why the repeat comes first.** The spec asks that the measured difference be recorded before the decision (FR-021). Made first, it is in the registry before the result of k = 10 is read, and the reading of k = 10 cannot influence how it is described.

## Requirement coverage

| Requirement | Met by | Checked by |
|---|---|---|
| FR-001 | `evals/configs/exp-k10.json` | AC-008, AC-010 |
| FR-002, FR-003 | `runs.experiment_against`; `config.experiment` in `making.py` | AC-001, AC-002, AC-010; unit tests |
| FR-004 | Step 10a | AC-003 to AC-006; a unit test per reason |
| FR-005 | The two result lines | AC-001, AC-009 |
| FR-006 | Without `--baseline`, step 10a is skipped and `experiment` is `null` | AC-001, AC-007 |
| FR-007, FR-008 | `runs.json`; the label `run:exp-k10`; the general job | AC-009, AC-010 |
| FR-009 | The recording job; `PROJECT.md` unchanged | AC-010 |
| FR-010 | The bound, printed and recorded as before; research.md, section 3 | AC-009 (`bound of a question:`) |
| FR-011 | research.md, "Facts checked": 922,000 input tokens | Plan check |
| FR-012 | research.md, section 4 | Plan check |
| FR-013 | `exp-k10.json` differs in `top_k` only | AC-008, AC-010 |
| FR-014, FR-015 | `run compare`, `run report`; section 7 | AC-010, AC-011 |
| FR-016, FR-017 | Section 5 of the experiment document; section 8 | AC-011; the owner's decision |
| FR-018 | `run compare` refuses an incomplete run | AC-006 (refusal of an incomplete baseline); AC-010 |
| FR-019 | `runs.json`; the label `run:baseline-repeat` | AC-012, AC-013 |
| FR-020, FR-021 | Section 7, the measured difference first | AC-013 |
| SC-001 | The example k = 3 → k = 4 | AC-001, AC-002 |
| SC-002 | Step 10a | AC-003 to AC-006 |
| SC-003 | No change for a run without a baseline | AC-007 |
| SC-004 | The experiment run | AC-009, AC-010 |
| SC-005 | Section 7 | AC-011 |
| SC-006 | Registry check; `PROJECT.md` | AC-010, AC-013 |
| SC-007 | The repeat run and its comparison | AC-012, AC-013 |

All 13 checks appear in the table.

## Points the spec leaves open

The plan reads them as follows. If the owner or the code review agent reads a point differently, the spec is amended first.

1. **Where the baseline step stands (FR-004).** After step 10 (the embedding model of the index) and before step 11 (the budget): after the audit, before the bounds and before any question. The spec requires "before anything is retrieved and before any model is called" and puts the two new lines after `index:`; both hold. Every reason of the step is printed, each on its own line, before `run make: refused`.
2. **A baseline identifier that is not of the form of a run identifier.** Treated as a run that does not exist: refused with `the baseline <ID> does not exist in <runs directory>`.
3. **How the request names the run on GitHub (FR-008).** By the label `run:<name>` and the entry `<name>` of `specs/<branch>/runs.json`. The file is in the commit that is run, so what a label will run can be read before it is set (research.md, section 5).
4. **The questions whose status differs (FR-020).** Read from `run report --per-question` of both runs; no new command.
5. **Gained and lost among single- and multi-article questions (FR-014).** Counted from the identifiers that `run compare` prints and the number of gold articles that `run report --per-question` shows for each question.
6. **AC-007 has no acceptance test of its own.** Its command is the selection of every test, this feature's included; a test that ran it would run itself. The command is run as written in T037, and it is the selection that `acceptance`, scope `example`, types once the marker `experiment` is no longer left out; that run is its evidence. AC-009 and AC-012 have no test either, as the spec says ("made once, not repeated by a test suite").

## The owner's part

1. Nothing before the paid runs: the go-ahead for both was given on 2026-11-30.
2. Set the labels when an agent cannot.
3. Read the result in the experiment document and decide; the spec agent records the decision.
4. Merge the pull request by squash.

## Risks

| Risk | What happens | What is done |
|---|---|---|
| The repeat run differs from the baseline in many questions | The result of k = 10 is hard to read | It is recorded as measured, and the owner reads k = 10 against it; the rule stays as approved |
| A question loses a gold article at k = 10 | `lost` is not 0 | The recorded similarities of both runs show whether its vector differed; reported, not repaired |
| A run stops at its budget or fails | No comparison | Recorded as it is; the owner is told before a further attempt |
| A push while a recording job runs | The job's commit is rejected or the branch diverges | No push from the moment a label is set until the recording job has ended; then the branch is pulled |
| A label set within seconds of a push | The run starts on the old head | The label is set only after the head of the pull request on GitHub equals the local head |
| The artifact of a run cannot be downloaded in an agent's workspace | The output of the command is not at hand | The result is read from the recorded files and the log of the job |
| The general job changes what `run:baseline` does | A later baseline would differ | `run:baseline` types the same command as today; the review compares the two |
| The description of the pull request is stale at the merge | The squash commit describes another state | The description is written and checked against the head before the owner is asked to merge |

## Complexity Tracking

No rule of the constitution is violated; nothing needs a justification here.

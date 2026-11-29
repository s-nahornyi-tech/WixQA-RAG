# Implementation Plan: End-to-end skeleton

**Branch**: `003-end-to-end-skeleton` | **Date**: 2026-11-29 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/003-end-to-end-skeleton/spec.md`

## Summary

The feature builds the first pipeline of the study and the command that makes a run with it: one dense search per question, the passages found go to the generation model in one request, and the answer comes back with its sources. A run on a question set leaves a run record in the form of spec 2. The first complete run on `golden-001` that the owner accepts is the baseline. No run exists today, and this plan contains no result; every number in these documents is a value that the spec fixes, a fact read from a named source, an estimate that is called one, or example data written by hand.

The technical approach:

- **One command**, `python -m wixqa_rag run make`, and one option, `--stand-in`, for `index build`. Output, verdicts and exit codes are fixed in [contracts/cli.md](contracts/cli.md). A run that stopped at its budget ends with exit code 3.
- **The pipeline config is a file** in the repository, `evals/configs/baseline-001.json`, with the same key names as the config of a run record ([contracts/records.md](contracts/records.md)).
- **The providers stand behind a seam of two calls**, embed a question and generate an answer ([contracts/pipeline.md](contracts/pipeline.md)). The real side calls OpenAI's Embeddings and Responses endpoints through the pinned `openai` library, one request per call and with the library's retries switched off, so that the pipeline counts every model call itself. The other side is a stand-in that returns what a directory of two JSON files prescribes; with it every status, the budget stop and the repeatability are shown without a key.
- **The search is exact**: one SQL statement orders all passages of the index by cosine distance. No approximate index exists or is created.
- **The budget is kept by bounds** that are computed before the first question from the config, the index, the corpus and the question set, with no call to a provider. The run compares before every question; a question is asked with every call it may need, or not at all.
- **The record is written next to the registry, checked there, and moved in** as a whole.
- **Spec 2's code learns four things**, with tests first: the sixth status `not_asked`, the incomplete run, the order of the entries, and the context of an answered entry. For a complete run nothing that it computes or prints changes.
- **No new dependency.** `openai` and `psycopg` are already pinned.
- **Where it runs**: 31 of the 34 acceptance checks need no key and run in the checks that start by themselves. The three-question check with the real providers and the baseline run are started on GitHub by a person, by a label of their own, each with the owner's go-ahead.

The reasons for each choice, the facts with their sources, and the estimate of the cost are in [research.md](research.md).

## Technical Context

**Language/Version**: Python 3.14 (unchanged)

**Primary Dependencies**: none added. `openai` 3.59.0 and `psycopg` 3.3.9 with its binary package, both pinned in `uv.lock`; `concurrent.futures`, `fractions`, `json`, `hashlib`, `time`, `subprocess` and `shutil` of the standard library.

**Storage**: PostgreSQL with pgvector for the index, read by the search and by the audit. Files for everything else: `evals/configs/<name>.json` and `evals/runs/<run id>/` in version control; `tests/data/` for the example data; `data/runs*/`, `data/indexes/` and `data/rejected-runs/`, outside version control, for what the checks and a rejected record leave.

**Testing**: pytest, with the three folders of specs 1 and 2. One acceptance test per check, `tests/acceptance/test_s3_ac_NNN_<words>.py`; unit tests on plain values for the bounds, the layout, the classification of a reply, the config, the stand-ins, the budget and the pipeline with a clock of its own; integration tests for the search and the time limits against PostgreSQL. Two new markers, `paid` and `baseline` (research.md, section 16).

**Target Platform**: Linux, on the GitHub-hosted runner `ubuntu-24.04`; the commands without a key also run in an agent's workspace that has a PostgreSQL. Commands are typed in a POSIX shell.

**Project Type**: cli: one Python package with a command-line entry point.

**Performance Goals**: none as a target; the study operates no service. Not measured: the latency of a search over 11,656 passages and of a question. The time limit of a question is 60 seconds by the config; a run of 200 questions at concurrency 1 therefore ends within 200 minutes at the very most, and the workflow's job gets a limit above that.

**Constraints**:

- A run never spends more than its budget, provided the bounds hold; every run reports whether a call cost more than its bound (research.md, section 7).
- A paid run starts only with the owner's go-ahead, on GitHub Actions, with the key from the repository secret. No key is ever in a file, a log, a record or a message.
- The agents' workspaces reach neither the dataset host nor a provider.
- `metrics.py` and `runs.py` import neither the store, nor a provider, nor a module of this feature (spec 2, FR-031).
- A record enters the registry only as a whole and only when it passes the run check; no command changes a record that exists.
- For a complete run, nothing that spec 2's commands compute, print or write changes; no number of an acceptance check of spec 2 changes.
- Exit code 1 means only "a check found a difference"; exit code 3 means only "the run stopped at its budget, and its record was written".
- The spec is approved and is not edited by this plan. A gap found here goes to the owner ("Points the spec leaves open").

**Scale/Scope**: one config and, at the baseline, one run of 200 questions on an index of 11,656 passages. One command and one option, 34 functional requirements, 10 success criteria, 34 acceptance checks. Example data: a stand-in directory of two files, five configs, one more data directory, and one registry of seven run records.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

Checked against version 1.3.0, which the owner approved together with the spec on 2026-11-29.

| Rule of the constitution | Applies | How this plan meets it |
|---|---|---|
| I. Index Audit | Yes | Step 9 before a run calls the gate of spec 1 with the run's question set. Any outcome other than passed ends the command before anything is retrieved or any model is called. The audit result goes into the summary; the run check fails without it |
| II. Article-level metrics on the actual lists | Yes | The retrieved list is built from what the search returned, the generation list from the passages placed in the request. Both are recorded for every question that reached them, and spec 2's one computation gives both sets of numbers. Nothing reorders or cuts between the two, so they are equal, and both are still reported |
| III. Fixed golden set; held-out sets; incomplete runs | Yes | The baseline is a run on `golden-001`. No held-out set is run by this feature (owner's answer of 2026-11-29). An incomplete run is not compared and is not the baseline: `run compare` refuses it, and the acceptance of the baseline requires a complete run |
| IV. A label belongs to one answer | In part | Every answer is recorded with its SHA-256; labels arrive with spec 4 |
| V. Judge and calibration | In part | No judge here. Every `answered` and `no_answer` entry holds the context that the generator received, and the run check enforces it, so that spec 4 can check groundedness against it |
| VI. One change, one run | Yes | The config is in `run.json` next to the results, with every parameter of the pipeline as a leaf. The name of the config and the budget stand outside `config`, so that a later experiment differs from the baseline in its one parameter only. No experiment is made here: `experiment` is `null`. The run check refuses an experiment whose baseline is incomplete. `TODO(REFERENCE_AFTER_ADOPTION)` is not touched |
| VII. Failures are separate; not asked | Yes | Six statuses, one per question, each with a defined cause. A failure before a list existed leaves the list absent and is never a retrieval miss. `not_asked` is given only when the run stopped at its budget before the pipeline received the question |
| VIII. Breakdowns | Yes | Spec 2's computation gives every number for all, single-article and multi-article questions; this feature writes exactly its document |
| IX. Cost, latency and the budget | Yes | Every entry has its token counts, its cost and its latency. Every run has a budget; a run that would spend more stops, its record is still written, and the record states the budget and what was spent |
| X. Evidence before decisions | Yes | Every value of the config is recorded as chosen as a starting point, with no run. The plan states no quality target. The cost figure of research.md is named an estimate |
| Scope and non-goals | Yes | No service. The dataset is not edited: questions are sent as published. The seam to the providers serves this pipeline and its checks and is not support for other providers |
| Stack: decided models and store | Yes | `text-embedding-3-small`, `gpt-6-luna`, PostgreSQL with pgvector |
| Stack: pinned revision | Yes | A run records the dataset name and revision and the fingerprint of its question set |
| Stack: most specific model identifier | Yes | `gpt-6-luna` and `text-embedding-3-small` are the only identifiers that the provider's pages list for the two models on 2026-11-29. Every entry records the name that the reply reports |
| Stack: lock file | Yes | No dependency is added; `uv.lock` does not change |
| Stack: secrets | Yes | The key and the connection string are read from the environment. The reason of a failed question is written by the pipeline and never copies a library's text; the workflows receive the key only when a person starts them |
| Metric Definitions | Yes | Status, cost and latency as defined in 1.3.0: the cost per question and the latency over the questions asked. The cost is the reported tokens times the recorded prices; section 4 of research.md keeps the provider from charging another price for a token |
| Run Record Format | Yes | Identity with the budget, config, one entry per question, summary; a run id that is unique; files written once; the entry of a question that was not asked as the format describes it |
| Workflow: approved spec | Yes | The owner approved the spec on 2026-11-29 |
| Workflow: tests first | Yes | For each story the testing agent writes the acceptance tests and the example data first, and a run shows them red. The changes to spec 2's code have their tests first as well. The coding agent does not change a test |
| Workflow: evaluation run | Yes | This feature changes what the pipeline retrieves and answers: it creates the pipeline. The baseline run is recorded; `Run: <run id>` and `Compared-With: none`, because no earlier run exists |
| Workflow: one branch, one pull request | Yes | One pull request from `003-end-to-end-skeleton`. The recording job adds one commit per recorded run; it never runs for `main` |
| Workflow: paid runs | Yes | Two labels, one per paid step; each needs the owner's go-ahead |
| Workflow: no link to a private agent session | Yes | The commit that the workflow adds names the run identifier and the workflow run |
| Public texts | Yes | The README and `evals/README.md` are changed in the same pull request, at each stage to what the repository then contains |
| Governance | Yes | No amendment of the constitution follows from this plan. Two points went to the owner and are recorded in the spec as clarifications of 2026-11-29, made after the approval: the two settings of the request, and the wording of FR-019 |

**Result before research**: pass. No rule is violated, and nothing needs a justification under "Complexity Tracking".

**Result after design**: pass. The design adds things that the spec does not name: two settings of the request that fix the price of a token; three counters of a run (`calls_above_bound`, `replies_off_price`, `bound_of_a_question_usd`) and two more fields of its identity (`pipeline_config`, `stand_ins`); one more field of an entry (`generation_usage`); a place for a rejected record; and the refusal of a config with an unknown field. Each serves a requirement (FR-016 and FR-019; FR-021; FR-002 and FR-025; FR-010; FR-013; FR-002) and conflicts with no rule above. The first of them touched the wording of FR-005; the owner answered on 2026-11-29, and FR-002 and FR-005 now name the two settings.

## Project Structure

### Documentation (this feature)

```text
specs/003-end-to-end-skeleton/
├── spec.md              # The specification, approved by the owner on 2026-11-29
├── plan.md              # This file
├── research.md          # Each choice with its reasons; facts checked; the cost estimate
├── data-model.md        # Config, bounds, budget, statuses, record, stand-ins, example data
├── quickstart.md        # Part A with stand-ins; part B the paid runs on GitHub
├── contracts/
│   ├── cli.md           # run make, index build --stand-in, exit code 3, the lines of an incomplete run
│   ├── records.md       # The config file, the stand-in files, the additions to a run record
│   └── pipeline.md      # The Python names: providers, stand-ins, bounds, pipeline, making
├── checklists/
│   └── requirements.md  # Quality checklist of the spec
└── tasks.md             # Created by /speckit-tasks, not by this plan

specs/001-corpus-and-audit/contracts/
├── cli.md               # Edited: --stand-in of index build; the time limits on the store
└── audit-gate.md        # Edited: rule 7, the time limits

specs/002-evaluation-harness/
├── spec.md              # Edited: the sentences that the spec of this feature lists
├── data-model.md        # Edited: status, latency, rules 5 and 6, differences 17 to 20, order
└── contracts/
    ├── cli.md           # Edited: run make, the lines of an incomplete run, the new differences
    ├── records.md       # Edited: not_asked, null latency, the sixth status key, three fields of run.json
    └── harness.md       # Edited: STATUSES, the numbers of an incomplete run, RunExamination
```

Every edit in the documents of specs 1 and 2 is marked "Added on 2026-11-29 by spec 3" or "Changed on 2026-11-29 by spec 3" and is one of those that the spec lists under "Changes to the constitution and to earlier specs", which the owner approved with it.

### Source Code (repository root)

```text
.github/
├── workflows/
│   └── acceptance.yml      # Changed by the DevOps agent: the labels acceptance:paid and run:baseline; the job record-run
└── scripts/
    ├── check-worktree.sh   # Changed: may allow the three files of one new run
    └── junit_annotations.py # Changed: the verdict lines of run make, with "stopped"

pyproject.toml              # Adds the markers paid and baseline

src/
└── wixqa_rag/
    ├── cli.py              # Adds run make, --stand-in of index build, exit code 3
    ├── store.py            # Adds the time limits, the search, the longest passage
    ├── metrics.py          # Changed: the sixth status; the numbers of an incomplete run
    ├── runs.py             # Changed: differences 17 to 20; the lines and the refusal of an incomplete run
    ├── index.py            # Changed: the refusal of stand-ins with the pinned dataset
    ├── audit.py            # Unchanged in what it does; reaches the store through the new connect
    ├── providers.py        # New: the seam, and the two real providers
    ├── standin.py          # New: the stand-ins and their directory
    ├── pipelineconfig.py   # New: reading and checking a pipeline config
    ├── bounds.py           # New: the bounds; pure functions
    ├── pipeline.py         # New: one question
    └── making.py           # New: the command run make

tests/
├── conftest.py             # Changed by the testing agent: the verdict lines of run make
├── acceptance/             # Adds test_s3_ac_001_… to test_s3_ac_034_…, one per check
├── integration/            # Adds: the search, the time limits, a stand-in build
├── unit/                   # Adds: bounds, layout, classification, config, stand-ins, budget, pipeline, the new rules of the run check
└── data/
    ├── stand-in/           # New: embedding.json and generation.json
    ├── configs/            # New: five pipeline configs
    ├── harness-one-more-article/  # New: tests/data/harness with the article hx-007
    └── runs-invalid-003/   # New: a registry of seven run records, five with one defect each

evals/
├── configs/
│   └── baseline-001.json   # New: the pipeline config of the baseline
└── runs/
    └── <run id>/           # Written by the baseline run: run.json, results.jsonl, summary.json

data/                       # Outside version control
├── runs/, runs-budget/, runs-provider/   # Runs made by acceptance checks
└── rejected-runs/          # A record that did not pass its check
```

**Structure Decision**: The package grows by six modules, one per concern, and the dependencies point one way. `making.py` is the only module that knows all the others; it carries the steps before a run, the loop with the budget and the writing of the record. `pipeline.py` works on one question and reaches the world through three things that are handed to it: a provider seam, a search function and a clock, so it is tested without a store and without waiting. `bounds.py` and `pipelineconfig.py` import nothing of the project. `providers.py` is the only new module that imports the `openai` library. `metrics.py` and `runs.py` are changed in place, because spec 2 made them the one computation and the one check, and they keep importing neither the store nor a provider, so that `run check`, `run report` and `run compare` still need no credential. `store.py` keeps every SQL statement of the project.

## Where the commands run

| Workflow | Starts | Uses | Runs of this feature |
|---|---|---|---|
| An agent's workspace | By the agent | The checkout; a PostgreSQL where one is at hand | AC-014 to AC-016, AC-019 and AC-022 to AC-031 without a store; AC-001 to AC-013, AC-017, AC-018, AC-020 and AC-021 with one; every unit test |
| `checks.yml` | By itself, for every pull request | PostgreSQL; no secret | AC-001 to AC-031 and every unit and integration test. The workflow file changes in one place: its selection of tests leaves out the markers `paid` and `baseline` |
| `acceptance.yml`, scopes `example` and `full` | When a person starts it | PostgreSQL and the key; `full` also the dataset host | The same tests. Neither scope runs a test marked `paid` or `baseline` |
| `acceptance.yml`, label `acceptance:paid` | When a person sets the label, after the owner's go-ahead | PostgreSQL and the key | AC-032: three questions with the real providers, a budget of 0.01 US dollar |
| `acceptance.yml`, label `run:baseline` | When a person sets the label, after the owner's go-ahead | PostgreSQL, the key, the dataset host, the snapshot of `wixqa-001` | AC-033, once: the baseline run, a budget of 1.00 US dollar. The job `record-run` adds its record to the branch |
| Everywhere, after the record is on the branch and `PROJECT.md` names it as the baseline | | The checkout | AC-034 |

**Cost.** AC-001 to AC-031 call no provider. AC-032 embeds the five passages of the example index of spec 1 when no earlier test of the run has built it, a few hundred tokens, and asks three questions; its budget of 0.01 US dollar is the most it can spend on them. AC-033 is the baseline run with a budget of 1.00 US dollar; research.md, section 8, estimates its cost between 0.06 and 0.16 US dollar, and that is an estimate. The real corpus is not embedded again: the index is restored from its snapshot. Every run of `acceptance` also runs the provider tests of spec 1, which embed the example datasets, less than one cent.

### What the DevOps agent builds

By the pattern of the index record and of the question sets (research.md, section 15).

1. `pyproject.toml`: the markers `paid` and `baseline`. `checks.yml` and the scopes `example` and `full` deselect both; the expression is changed in the workflow files where the tests are selected.
2. `junit_annotations.py`: the verdict lines of `run make`, with the word `stopped`. The ten cases that issue #13, item 7, lists for this script are not part of this feature.
3. `acceptance.yml`, the label `acceptance:paid`: the job of the scope `example`, with the selection `-m "paid"`. The directory `data/runs-provider/` and the output of the test are saved as an artifact. Nothing is recorded in the repository.
4. `acceptance.yml`, the label `run:baseline`: checkout of the branch; installation from the lock file; the index `wixqa-001` restored from its snapshot, as the scope `full` does; `dataset fetch`; then the one command of AC-033 as a step of its own, whose exit code is kept. The step does not run when an earlier step failed.
5. After that step, by its exit code. 0 or 3: `run check --run <run id>` on the new record; its lines, the result lines of the run and `run report --run <run id>` are published as a notice; the directory is copied outside the checkout and saved as an artifact. 2: the output is published, and nothing else happens.
6. `check-worktree.sh` gets the switch `--allow-new-run-record`: with it, the files `run.json`, `results.jsonl` and `summary.json` of one new directory `evals/runs/<run id>/` may appear, where the name is a run identifier. Any other new or changed file is still reported, and so is a changed file of a record that existed.
7. A job `record-run`, with the right to write to the contents of the repository and with no code of the repository run in it, adds the record to the branch in one commit, `chore(evals): record the run <run id> (workflow run <id>)`. It runs only when the step of point 4 ended with 0 or 3 and the check of point 5 passed, and never for `main`. After it, a last step fails the workflow when the exit code was 3, with a message that the recorded run is incomplete.
8. Nothing is recorded when a step before the run failed, when the run ended with exit code 2, or when the check of the record failed.
9. The limit of the job that makes the run is set above 200 minutes (200 questions at 60 seconds), and the concurrency group of the workflow stays, so that two runs for one branch never run side by side.
10. When the baseline record is on the branch and the owner's acceptance is recorded in `PROJECT.md` (FR-026, as corrected on 2026-11-29): the deselection of `baseline` is removed from `checks.yml` and from the scopes, in a commit of its own.

A commit that a job pushes with its own token starts no workflow; AC-034 therefore first runs in `checks` with the commit of point 10, which an agent pushes.

## How the work is delivered

One pull request from the branch `003-end-to-end-skeleton`, which exists with the spec and this plan; it is opened as a draft when the implementation starts.

1. **Setup** (DevOps agent): the two markers; `junit_annotations.py`; the labels, the steps and the job `record-run` in `acceptance.yml`, and the switch of `check-worktree.sh`. The pull request is opened as a draft. The workflow change is reviewed with the rest; its paid paths are first used in steps 9 and 10.
2. **Foundation** (testing agent, then coding agent): the example data, `tests/data/stand-in/`, `tests/data/configs/`, `tests/data/harness-one-more-article/` and `tests/data/runs-invalid-003/`, copied from data-model.md and contracts/records.md, with unit tests that the data agrees with itself: the stand-in vectors give the nearest passages of the spec's table, the fingerprints and hashes of the seven records hold, and the summary of `example-e` is the one of data-model.md. `tests/conftest.py` learns the verdict lines of `run make`. Then the frame in `cli.py`: the command `run make` and the option `--stand-in`, each still ending as not carried out, and `"stopped": 3` in the exit codes.
3. **Spec 2's code, first** (testing agent, then coding agent): the tests of AC-024 to AC-031 and the unit tests of the sixth status, of the numbers of an incomplete run, of the differences 17 to 20 and of the refusal of `run compare`; a run shows them red. Then `metrics.py` and `runs.py`. Every test of spec 2 stays green without a change; the 13 example records of spec 2 pass as before. This comes first because the pipeline writes records that these rules check.
4. **User Stories 1 and 2 together, the run on the example**: the two stories share one phase, because the example run of AC-002 holds every way a question can end, so its check is green only when both are built. The tests of AC-001 to AC-015, AC-022 and AC-023 and the unit and integration tests of the seam, the stand-ins, the config, the layout, the bounds, every way out of the table "How a question ends", the search, the time limits, the steps before a run and the writing of the record, red. Then `providers.py`, `standin.py`, `pipelineconfig.py`, `bounds.py`, the search and the time limits in `store.py`, `pipeline.py`, and `making.py` with the steps 1 to 10, the bounds, the counting of what was spent, the loop and the record. The bounds and the counting belong here and not to the budget's story, because the lines of AC-002 already state what the run spent and how many calls were counted at their bound. Green in a workspace with a PostgreSQL and in `checks`.
5. **User Story 3, the budget**: the tests of AC-017 to AC-021 and the unit tests of the stop, red. Then step 11, the comparison before each question, the `not_asked` entries, and the verdict `stopped` with exit code 3.
6. **User Story 4, the config and the tests of the baseline**: the tests of AC-016, AC-032 and AC-034 and a unit test that the config file is the document of the contract, red. Then `evals/configs/baseline-001.json`. AC-016 is green; AC-032 and AC-034 wait for steps 9 and 10. AC-033 is the one command of the workflow, made once, and has no test that repeats it.
7. **Texts** (coding agent): the README's table of commands and its status line, `evals/README.md` with `configs/` and the fields that a run record gained, `.env.example` with what `run make` reads. Each is kept true to the repository at its stage: until step 10, "no run exists".
8. **Review** (code review agent): the whole diff against the spec, the constitution 1.3.0 and the edited documents of specs 1 and 2, the workflow change included. Its findings are closed before any paid step, each fix with its test first.
9. **The three-question check** (AC-032): a person reads the provider's pricing page first (quickstart.md, part B). With the owner's go-ahead, the label `acceptance:paid`. An agent reads the output and the three entries: no call above its bound, no reply off price, the reported model, the real token counts. If a count is not zero, or a question ended as `error`, the work stops, and the owner is told what was found; nothing is repaired by a guess.
10. **The baseline, last** (AC-033, AC-034): with the owner's go-ahead for this run, the label `run:baseline`. The job records the run. An agent runs `run check` and `run report` on the branch and reports the numbers as they are. The owner says whether the run is the baseline; the acceptance is recorded in `PROJECT.md` with the run identifier, in the one line of data-model.md, "The record of the baseline in `PROJECT.md`", by which AC-034 finds the run. The DevOps agent's commit of point 10 above lets AC-034 run in `checks`.
11. **Merge**: the description of the pull request is rewritten to what was built and found, and the pull request is marked ready. The owner squash-merges. The description ends with `Spec: specs/003-end-to-end-skeleton`, `Closes #<the issue of this spec>`, `Run: <run id of the baseline>` and `Compared-With: none`.

The tasks are in [tasks.md](tasks.md), which `/speckit-tasks` writes after this plan.

**Why the baseline comes last.** A run record names the commit of the code that made it, and a run for the study's registry is refused when the code differs from its commit (FR-014). A baseline made before the review would name code that the review then changes; the one run that every later experiment is compared with should be made by the code that is merged. The three-question check comes just before it for the same reason and one more: it is the first time that the real provider sees a request of this pipeline, and it costs a fraction of what a failed baseline would.

**If the baseline does not complete.** A run that stopped at its budget is recorded and is not the baseline. A run in which many questions failed is complete and valid; whether it is the baseline is the owner's decision (FR-026). In both cases a second run is a new run with a new identifier and a new go-ahead, and the first record stays.

## Requirement coverage

| Requirement | Met by | Checked by |
|---|---|---|
| FR-001 | `pipeline.answer`: one embedding, one search, one request | AC-002, AC-009; a unit test that counts the calls of an answered question |
| FR-002 | `evals/configs/baseline-001.json`; `pipelineconfig.read`; the copy in `run.json` | AC-016, AC-033, AC-034; unit tests of every field of the config |
| FR-003 | `store.search`; step 10 before a run | AC-004, AC-009, AC-013; integration tests of the order, of equal distances and of fewer passages than k |
| FR-004 | The two lists from the search and from the request | AC-004, AC-007 |
| FR-005 | `pipeline.compose_context`, `compose_message`; `providers.OpenAIGenerator` | AC-007, AC-032, AC-033; unit tests that compare the bytes of a context and the arguments of the request |
| FR-006 | `pipeline.status_of`, `sources_of` | AC-007, AC-008; unit tests of the sentence alone, with white space, and inside other text |
| FR-007 | The table "How a question ends"; `providers.classify` | AC-002, AC-006, AC-008, AC-017; a unit test for each row and for a failure about the run |
| FR-008 | The attempts in `pipeline.answer`; the library's retries off | AC-006, AC-008, AC-032; unit tests of the count and of the wait |
| FR-009 | The thread of a question and the time left of each call | AC-006, AC-008; a unit test with a clock of its own |
| FR-010 | The entry of contracts/records.md | AC-005 to AC-008; unit tests of the fields for each status |
| FR-011 | The loop of `making.command` | AC-002, AC-010 |
| FR-012 | The eleven steps | AC-002, AC-011, AC-012, AC-016, AC-023; unit tests of the order: each step with every earlier one holding |
| FR-013 | Writing next to the registry, `runs.examine`, the rename | AC-002, AC-003, AC-034; a unit test of a record that fails its check |
| FR-014 | Steps 6 and 7 | AC-034; unit tests of both refusals, in a temporary checkout |
| FR-015 | `config` of `run.json` | AC-003, AC-034 |
| FR-016 | `metrics.entry_cost`; the settings of research.md, section 4 | AC-005, AC-032 |
| FR-017 | The result lines of `run make` | AC-002, AC-010 |
| FR-018 | Steps 1, 2 and 11; `budget_usd` in the record | AC-017, AC-019, AC-020, AC-034 |
| FR-019 | `bounds.py`; the comparison before each question | AC-017, AC-018, AC-020; unit tests of the bounds with numbers computed by hand |
| FR-020 | The `not_asked` entries; the verdict `stopped` | AC-017 |
| FR-021 | `making.Budget`; `spent_usd` and `calls_at_bound` in the record | AC-017, AC-018, AC-034 |
| FR-022 | `store.connect`, `store.search` | AC-022, AC-023; an integration test of the statement limit |
| FR-023 | Difference 17 of the run check; the writer keeps the order | AC-008, AC-024, AC-026 |
| FR-024 | Difference 18 | AC-025, AC-026 |
| FR-025 | `standin.py`; `--stand-in`; step 2; the refusal in `index.build` | AC-001, AC-014, AC-015 |
| FR-026 | The baseline run; the owner's acceptance in `PROJECT.md`, one line of a fixed form | AC-033, AC-034 |
| FR-027 | Only `golden-001` is run | AC-033, AC-034 |
| FR-028 | The two labels of `acceptance.yml` | AC-016, AC-033 |
| FR-029 | The four verdicts and the three exit codes of `run make` | AC-002, AC-011, AC-017 |
| FR-030 | Settings from the environment; reasons written by the pipeline | AC-016; a unit test that the reason of a failure holds no value of a setting |
| FR-031 | No judge's number is written | AC-034 |
| FR-032 | Difference 20; the refusal of `run compare` | AC-030, AC-031, AC-034 |
| FR-033 | Difference 19; the sixth status | AC-026 to AC-030 |
| FR-034 | `metrics.summarize`; the lines of an incomplete run | AC-017, AC-021, AC-026, AC-027 |
| SC-001 | The run on the example | AC-002 to AC-005, AC-007 |
| SC-002 | The five statuses of the example | AC-002, AC-006, AC-008 |
| SC-003 | The budget of 0.012 and of 0.05 | AC-017, AC-018 |
| SC-004 | Two runs with the same stand-ins | AC-009 |
| SC-005 | The listener that never answers | AC-022, AC-023 |
| SC-006 | The five defective records | AC-024 to AC-026, AC-028 to AC-030 |
| SC-007 | `env -u OPENAI_API_KEY` in every check on example data | AC-001, AC-002 |
| SC-008 | The baseline record | AC-033, AC-034 |
| SC-009 | The marks of an incomplete run | AC-017, AC-021, AC-027, AC-030, AC-031 |
| SC-010 | No held-out run in the registry at the acceptance of this feature | AC-034 |

All 34 checks appear in the table. The edge cases of the spec are covered by unit tests where no check reads them: fewer passages than k, several passages of one article, equal similarities, a reply without text, an answer cut off, the sentence inside other text, a late reply, a failure about the run, a call without token counts, an identifier that exists, and a config without a price.

## Points the spec leaves open

The plan reads the points below as follows, in each case in the direction of the requirement named. If the owner or the code review agent reads a point differently, the spec is amended first. Points 1 and 2 are closed: the owner answered them on 2026-11-29, and the spec records the answers under "Clarifications", session "2026-11-29, after the approval".

1. **Closed. Two more settings in the request (FR-002, FR-005, FR-016).** The request carries the caching mode `explicit` with no breakpoint, which switches prompt caching off, and the service tier `default`. The spec now names both; the config records them as `generation.prompt_cache` and `generation.service_tier` (research.md, section 4).
2. **Closed. What the bound of a question follows from (FR-019).** The config, the index and the question set, with the corpus file for the longest article url. The spec's sentence now says so.
3. **The upper limit of the input tokens (FR-019).** The number of UTF-8 bytes of the text, plus 16 for an embedding call and 256 for a generation call. Every run counts the calls that cost more than their bound and records the count (research.md, section 7).
4. **Which bound an abandoned call counts with (FR-021).** The bound of a call of its kind, which is the same for every call of the run.
5. **Which failures concern the run (FR-007).** A rejected key and an unknown model, as the spec names them, and a quota or a spend limit that is exhausted: no later question can succeed either. The run then ends as not carried out without a record, also when questions were already answered; the command prints what was spent.
6. **Which failures are temporary (FR-008).** The table of research.md, section 5.
7. **When the lists of a failed question exist (FR-010).** The retrieved list from the moment the search returned; the generation list and the context from the moment the first request to the generation model was sent.
8. **A config with a field that the command does not know (FR-002, FR-012).** Not sound: the run is refused, and the reason names the field.
9. **The key names** of the config, of the additions to `run.json` and of the additions to an entry (spec, "Assumptions"): contracts/records.md.
10. **Further fields of a record.** `pipeline_config`, `stand_ins`, `bound_of_a_question_usd`, `calls_above_bound` and `replies_off_price` in `run.json`, and `generation_usage` in an entry. Spec 2 allows a later spec to add fields.
11. **Where a rejected record goes (FR-013, FR-029).** `data/rejected-runs/<run id>/`, outside version control, with the lines of the check.
12. **The runs directory in step 2 (FR-025).** `evals/runs` is the registry of the study when `--runs-dir` is absent or names that directory, under any spelling that leads to it (data-model.md, "The steps before a run").
13. **The step that refuses another embedding model (FR-003, FR-012).** Step 10, after the audit, as FR-012 orders it; AC-013 reads its reason.
14. **A second run in the same second with the same name.** Refused by step 7. No check makes it happen.
15. **The answers of the provider are stored by the provider.** The request does not ask the provider to keep or to discard the reply; the provider's default applies, which is to keep a reply for at least 30 days. The questions and the passages are published data.

## The owner's part

1. Before the first paid step: open the provider's pricing page and read the standard prices of `gpt-6-luna` and `text-embedding-3-small`, or ask an agent to report what a person read. The plan could confirm them on the provider's model pages only (research.md, section 3).
2. Give the go-ahead for the three-question check (a budget of 0.01 US dollar) and set the label `acceptance:paid` when an agent cannot.
3. Give the go-ahead for the baseline run (a budget of 1.00 US dollar) and set the label `run:baseline`.
4. Read the report of the baseline run and say whether the run is the baseline.
5. Merge the pull request by squash.

No new secret and no new account: the key is the repository secret of spec 1. It has to be allowed to call `gpt-6-luna`; the three-question check shows whether it is.

## Risks

| Risk | What happens | What is done |
|---|---|---|
| The standard price of a model is not the one in the config | The recorded cost and the bounds are off by the same factor | A person reads the pricing page before the first paid step. The plan took the higher of the two prices that it saw, so an error makes the run stop early and never spend more |
| The provider does not accept one of the request's settings for this model | AC-032 ends with errors on three questions | It costs at most its budget of 0.01. The work stops, and the owner is told; the request is changed only with the owner's word |
| A reply reports cache tokens or another tier in spite of the settings | The price of a token is not the recorded one | The run counts such replies, prints the count and records it; AC-032 shows it on three questions first |
| A call costs more than its bound | The budget could be passed by that amount | The run counts such calls and records the count; what was spent is still the true sum. AC-032 shows it first |
| The baseline stops at its budget | An incomplete run is recorded | It is not the baseline. Its record shows what a question cost; the owner decides between a second run and a new decision on the budget |
| The provider fails on many questions during the baseline | A complete run with many `error` or `call_limit` entries | The record is valid and shows it. The owner decides whether it is the baseline |
| An abandoned call keeps a thread alive while the next question runs | Two calls at once for a short time | Every call has the time left of its question as its own limit, so it ends within that time |
| The recording job cannot push the run record | The record is in the artifact and not on the branch | It is added by hand from the artifact; `run check` confirms it |
| A stale directory under `data/` in a workspace | A check finds two runs where it expects one | `data/` is outside version control; the directories are removed (quickstart.md). CI starts from a clean checkout |
| The change to `metrics.py` or `runs.py` alters a number of a complete run | A test of spec 2 turns red | Step 3 of the delivery runs every test of spec 2 unchanged before anything else is built on the change |

## Complexity Tracking

No rule of the constitution is violated; nothing needs a justification here.

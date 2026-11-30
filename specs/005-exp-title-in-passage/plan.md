# Implementation Plan: Experiment 2, the article title at the start of each passage

**Branch**: `005-exp-title-in-passage` | **Date**: 2026-11-30 | **Spec**: [spec.md](spec.md) | **Experiment document**: [experiment.md](experiment.md)

**Input**: Feature specification from `/specs/005-exp-title-in-passage/spec.md`, approved by the owner on 2026-11-30

## Summary

The feature makes the second experiment of row 5a: every passage after the first of an article gets the article's title before its text, and nothing else changes. A second splitting rule, `title-line-pack-v1`, gives the passages of `line-pack-v1` with the title put before every later one; `index build` takes the rule as an option; the index `wixqa-002` is built with it from the pinned dataset, audited and kept as `wixqa-001` is; one paid run of the config `exp-title`, which is `baseline-001` with the index `wixqa-002`, is recorded as an experiment run on the baseline run with the changed parameter `index`; its result is recorded in the experiment document next to the measured difference of spec 004's repeat run. No index or run of this feature exists today, and this plan contains no result: every number below is a value of the spec, a fact read from a named source, an estimate that is called one, or example data written by hand.

The technical approach:

- **One function and one table** in `splitting.py`: `split_with_title`, built on `split`, so the cuts are those of `line-pack-v1` by construction; `RULES` maps the two names to their functions (research.md, section 1).
- **One option**, `--splitting RULE`, for `index build`, default `line-pack-v1`; an unknown rule is a wrong argument of spec 1 and spends nothing; spec 1's comparison of settings already covers the rule (section 2; [contracts/cli.md](contracts/cli.md)).
- **The facts of the whole corpus are counted for free before the build**: a test marked `real_data`, which calls no provider, prints the longest title, the longest passage of the new rule, the added bytes and the match of first lines with urls in the job log of the first run of the scope `full`, and asserts that every passage has at most 8,192 bytes, which proves that it fits the provider's limit of 8,192 tokens (section 3).
- **The build is the scope `full` of today's workflow**: a real-data test builds `wixqa-002`, and the workflow audits, dumps, releases (`index-wixqa-002`) and records it, with no change (section 4).
- **The run is spec 004's**: one entry in `runs.json`, the label `run:exp-title`, the option `--baseline`; the job restores every recorded index, `wixqa-002` included (section 5).
- **No change to the pipeline, the run command or the run check**, and no new dependency. The generator receives the stored text, title included, because `context.passage_text` is `whole`.

The reasons for each choice, the facts with their sources, the bounds and the estimate of the cost are in [research.md](research.md).

## Technical Context

**Language/Version**: Python 3.14 (unchanged)

**Primary Dependencies**: none added; `uv.lock` does not change.

**Storage**: the index `wixqa-002` in PostgreSQL with pgvector (schema `idx_wixqa_002`), its dump as an asset of the release `index-wixqa-002`; files in version control: `evals/indexes/wixqa-002/{build,audit,snapshot}.json`, `evals/configs/exp-title.json`, one run record under `evals/runs/`, `specs/005-exp-title-in-passage/runs.json`; example data `tests/data/titled/`, `tests/data/sets/titled.json`, entries in `tests/data/stand-in/`, two configs in `tests/data/configs/`. `wixqa-001` unchanged.

**Testing**: pytest, with the tiers of specs 1 to 004. One acceptance test per check, `tests/acceptance/test_s5_ac_NNN_<words>.py`, except AC-005 (the selection itself) and AC-007 (the command of a workflow step); the corpus check `tests/acceptance/test_s5_corpus_titles.py`; unit tests that pin `title-line-pack-v1` and check the example data. The marker `experiment` of spec 004 for AC-008 to AC-010 (research.md, section 8).

**Target Platform**: Linux; GitHub-hosted runner `ubuntu-24.04` for the corpus check, the build and the run; the agents' workspaces for everything that needs no key and no dataset.

**Project Type**: cli: one Python package with a command-line entry point.

**Performance Goals**: none as a target. The build of `wixqa-001` took under 3 minutes to its snapshot within the 60 minutes of the scope `full`; the run of 200 questions at concurrency 1 stays within the 240 minutes of the run job.

**Constraints**:

- No code before spec 004 is merged into `main` and this branch starts from that `main` (FR-021). Tests and documents may be written before.
- A paid step starts only with the owner's go-ahead; the build and the run have it (2026-11-30). A further attempt is told to the owner first (FR-005, FR-012).
- The paid build starts only after the corpus check has run, its numbers are in research.md, section 10, and the owner has been told of the first lines that do not match their url (FR-008 to FR-010).
- For a build without `--splitting`, nothing that `index build` does, prints or writes changes; `line-pack-v1` gives the same passages (FR-003, FR-004).
- `wixqa-001`, its three records, `baseline-001` and the line `- Baseline run:` of `PROJECT.md` do not change (FR-006, FR-016).
- The experiment document's sections 1 to 6 are approved and are not changed by this plan.

**Scale/Scope**: one function, one option, one index of 11,656 passages, one config, one paid run of 200 questions. 21 functional requirements, 7 success criteria, 10 acceptance checks.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

Checked against version 1.4.0, approved by the owner on 2026-11-30.

| Rule of the constitution | Applies | How this plan meets it |
|---|---|---|
| I. Index Audit | Yes | `wixqa-002` is audited right after its build against every corpus id and every `article_ids` of the question parts, and the result is kept; the run audits it again against `golden-001` before anything is retrieved |
| II. Article-level metrics on the actual lists | Yes | Unchanged: both lists recorded and reported; nothing reorders them |
| III. Fixed golden set; pairwise comparison; incomplete runs | Yes | The run is on `golden-001` and compared pairwise with the baseline run; an incomplete run is not compared |
| IV, V. Labels and the judge | No | No label, no judge; every context and answer is kept for spec 4 |
| VI. One change, one run | Yes | `exp-title` differs from `baseline-001` in `index` only. The run record names the baseline run, `index` and both values; the build records of the two indexes, both in the repository, are equal in every setting but the rule, which AC-008 checks once (owner's answer of 2026-11-30). The baseline is the run that `PROJECT.md` names; `baseline-001` keeps `wixqa-001` |
| VII. Failures are separate | Yes | Unchanged |
| VIII. Breakdowns | Yes | The experiment document gives every number in the three breakdowns |
| IX. Cost and latency; budget | Yes | The run has the budget of 1.00; its cost and latency stand next to the result; the build has its own cost in its build record ("Building an index is recorded with its own cost") |
| X. Evidence before decisions | Yes | The rule is recorded as chosen as a starting point, no run; the decision rule is relative to the baseline run and fixed before the run; the decision cites the experiment run, the baseline run and the repeat run; cost figures are named estimates; the numbers of the corpus come from a named workflow run |
| Scope and non-goals: the dataset is not edited | Yes | The title is read from `contents`; articles whose first line does not match their url are reported, not changed (FR-009) |
| Stack | Yes | The models, prices and store of `baseline-001`; the prices still match the provider's pages ("Facts checked") |
| Run Record Format | Yes | `config.index` names the index; the record of the index names its rule; `config.experiment` in spec 2's form |
| Workflow: approved spec; tests first | Yes | Approved on 2026-11-30. The tests are written first and shown red; the tests of AC-008 to AC-010 before the build and the run |
| Workflow: one branch, one pull request; `exp` | Yes | The pull request from `005-exp-title-in-passage` has the type `exp`; its description ends with `Spec:`, `Closes #<issue>`, `Run:` (the experiment run) and `Compared-With: 20261129T223523Z-baseline` |
| Public texts | Yes | README and `evals/README.md` follow what the repository contains |
| Governance | Yes | No amendment follows from this plan |

**Result before research**: pass. **Result after design**: pass. The design adds what the spec does not name: the corpus check as a test (FR-008 to FR-010), the entry of `runs.json` (FR-012), and the reuse of the marker `experiment`. Each serves a requirement and conflicts with no rule.

## Project Structure

### Documentation (this feature)

```text
specs/005-exp-title-in-passage/
├── spec.md              # Approved by the owner on 2026-11-30
├── experiment.md        # Sections 1-6 approved with the spec; 7 and 8 after the run
├── plan.md              # This file
├── research.md          # Choices, facts with sources, bounds, cost; section 10 after the corpus check
├── data-model.md        # The title, the rule, the two build records, the example data
├── quickstart.md        # Part A without a key; part B on GitHub
├── runs.json            # The one run of this feature, for spec 004's workflow
├── contracts/
│   ├── cli.md           # index build --splitting
│   ├── records.md       # build.json of wixqa-002, exp-title.json, run.json, runs.json
│   └── workflow.md      # What the workflow does, unchanged; the selection of tests
├── checklists/
│   └── requirements.md
└── tasks.md             # Written by /speckit-tasks

specs/001-corpus-and-audit/contracts/cli.md   # Edited: one note under index build that points to this feature's contract
```

### Source Code (repository root)

```text
.github/workflows/checks.yml, acceptance.yml   # DevOps agent: "and not experiment" added, then removed
src/wixqa_rag/
├── splitting.py         # Adds split_with_title and RULES
├── index.py             # The rule as a keyword of build and build_with_stand_ins; record and lines
└── cli.py               # Adds --splitting to index build
evals/configs/exp-title.json                   # New
evals/indexes/wixqa-002/                       # New: three records, written by the workflow
evals/runs/<run id>/                           # New: the experiment run
tests/
├── acceptance/          # test_s5_ac_001…004, 006, 008…010; test_s5_corpus_titles.py
├── unit/                # The pinned rule; the example data
└── data/                # titled/, sets/titled.json, stand-in entries, configs titled-a/-b
README.md, evals/README.md                     # The texts
```

**Structure Decision**: The rule is text work and belongs to `splitting.py`, next to `line-pack-v1`; `index.py` takes the rule as a value and writes it where it writes the rule today. Nothing in `pipeline.py`, `making.py`, `runs.py`, `store.py`, `bounds.py`, `providers.py` or `pipelineconfig.py` changes.

## Where the commands run

| Workflow | Starts | What of this feature |
|---|---|---|
| An agent's workspace | By the agent | AC-001 to AC-004 with a PostgreSQL; unit tests; after the paid steps AC-008 to AC-010 |
| `checks.yml` | By itself | AC-001 to AC-004 and the unit tests; `experiment` left out until the end |
| `acceptance.yml`, scope `full`, red phase | A person | The corpus check, which calls no provider; AC-006 fails at the unknown option, nothing of the pinned corpus embedded |
| `acceptance.yml`, scope `full`, after the review | A person, go-ahead of 2026-11-30 | AC-006: the build of `wixqa-002`; its three records committed by the workflow |
| `acceptance.yml`, label `run:exp-title` | A person, go-ahead of 2026-11-30 | AC-007: the experiment run, budget 1.00 |
| Everywhere, once the records and section 7 are on the branch | | AC-008 to AC-010, and AC-005 as a whole |

**Cost.** No check without a key calls a provider. The build is estimated at about 0.060 US dollar and the run at about 0.037 to 0.039, together about 0.097 to 0.100 (research.md, section 7). The run stops before it could spend more than 1.00; the build has no budget of its own in spec 1, and its cost is bounded by the tokens of the corpus.

## How the work is delivered

One pull request from `005-exp-title-in-passage`, opened as a draft once spec 004 is merged and the branch starts from that `main`.

1. **Setup** (DevOps agent and the orchestrator): the branch is rebased on `main` after the merge of spec 004; `and not experiment` is added to the selections again; the pull request is opened.
2. **Tests first** (testing agent; may be written before the merge of spec 004): the example data and its unit test; the tests of AC-001 to AC-004 and AC-006, the corpus check, and the unit tests that pin `title-line-pack-v1`. Red in a workspace and in `checks`.
3. **The corpus check** (orchestrator, then spec agent): `acceptance`, scope `full`, on the red head; the spec agent copies the numbers into research.md, section 10, with the bound and the estimate for the measured *L* and *S*, and reports the unmatched first lines to the owner. If a passage exceeds 8,192 bytes, the work stops here for the owner.
4. **Implementation** (coding agent): `splitting.split_with_title` and `RULES`, the rule in `index.py`, the option in `cli.py`, `evals/configs/exp-title.json`; `runs.json` is written with this plan. Green in a workspace and in `checks`.
5. **The tests of the result** (testing agent): AC-008 to AC-010, marked `experiment`; red.
6. **Texts** (coding agent): README, `evals/README.md`, the note in spec 1's contract.
7. **Review** (code review agent): the diff against the spec, the experiment document and the constitution 1.4.0; in particular that a build without `--splitting` is unchanged. Findings closed, each fix test first, before any paid step.
8. **`acceptance`, scope `example`**, then **scope `full`**, on the reviewed head: the paid build of `wixqa-002` and its records.
9. **AC-008** on the head with the index records; then **the experiment run** by the label `run:exp-title`.
10. **The result** (coding agent): `run check`, `run compare`, `run report`, the count of distinct articles; sections 6 and 7 of the experiment document. The DevOps agent removes the exclusion of `experiment`.
11. **The owner's decision**, recorded in section 8 by the spec agent on the owner's word.
12. **The pull-request description**, written to what was built and found and checked against the head, before the owner merges by squash.

**Why the build comes after the review.** The build record names the commit of its code and whether the checkout differed from it; an index built before the review would name code that the review may change, and the index could not be rebuilt under the same identifier.

**Why the corpus check comes before the implementation.** It needs no code of this feature, and its numbers must exist before money is spent. Made in the red phase, the run that makes it cannot embed: the option of the build does not exist yet.

## Requirement coverage

| Requirement | Met by | Checked by |
|---|---|---|
| FR-001 | `splitting.split_with_title` | AC-001, AC-003; the pinned unit tests |
| FR-002 | The stored text; `context.passage_text` `whole` | AC-003 (the context of `ttq-001`) |
| FR-003 | The pinned unit tests of both rules | AC-005 |
| FR-004 | `--splitting`; the record; the comparison of settings | AC-001, AC-002 |
| FR-005 | The scope `full`; the steps for a new index | AC-006, AC-008 |
| FR-006 | No write to `evals/indexes/wixqa-001/` | AC-008 (`git diff` against `67e2066`) |
| FR-007 | The rule changes only `splitting.rule` | AC-001 (example), AC-008 (the two real records) |
| FR-008, FR-009, FR-010 | The corpus check; research.md, sections 3, 7, 10 | Plan check before the build (tasks.md, T017) |
| FR-011 | `evals/configs/exp-title.json` | AC-004, AC-009 |
| FR-012, FR-013 | `runs.json`; the label `run:exp-title`; the restore of every snapshot | AC-007, AC-009 |
| FR-014 | The bound, printed and recorded; research.md, sections 6 and 10 | AC-007 (`bound of a question:`); plan check |
| FR-015 | `exp-title.json` differs in `index` only | AC-004, AC-009 |
| FR-016 | The recording jobs; `PROJECT.md` and `baseline-001` unchanged | AC-008, AC-009 |
| FR-017 | `run compare`, `run report`; section 7 | AC-009, AC-010 |
| FR-018, FR-020 | Section 5; section 8 | AC-010; the owner's decision |
| FR-019 | The line `- Repeat run (spec 004):` and the copied difference | AC-010 |
| FR-021 | The order of the tasks | Review of the branch history |
| SC-001, SC-002 | The example | AC-001, AC-003 |
| SC-003 | No change without `--splitting` | AC-005 |
| SC-004 | `wixqa-002` and its records | AC-006, AC-008 |
| SC-005 | The experiment run | AC-007, AC-009 |
| SC-006 | Section 7 | AC-010 |
| SC-007 | Registry check; `PROJECT.md`; `wixqa-001` | AC-008, AC-009 |

All 10 checks appear in the table.

## Points the spec leaves open

The plan reads them as follows. If the owner or the code review agent reads a point differently, the spec is amended first.

1. **AC-006 in later runs of the scope `full`.** The spec says the build is "made once, not repeated by a test suite", and lists lines that only a build that embeds prints. The repository builds an index of the pinned dataset only through a test of the scope `full`, which runs again in every later run of that scope; there the index is restored and found complete, nothing is embedded, and the command prints `index: wixqa-002 (already complete)`. The plan reads "made once" as "embedded once": the test asserts the lines of AC-006 when the command built the index, and otherwise asserts `index: wixqa-002 (already complete)`, `articles: 6221`, `passages: 11656`, `tokens embedded: 0`, `index build: done`, and the rule, the articles without passages and the cost in the build record (research.md, section 4). This is how spec 1's AC-004 is tested. The spec carries this reading as an amendment of AC-006, prepared on 2026-11-30 and approved by the owner on 2026-11-30 (spec, "Clarifications").
2. **The reason line of an unknown rule (FR-004).** The wrong-argument line of spec 1, rule 7, which names the value and the two rules.
3. **Where the numbers of FR-008 to FR-010 come from.** A free real-data test in the red phase, printed to the job log (research.md, section 3); the workflow run is their source.
4. **"Fits the provider's limit" (FR-008).** At most 8,192 UTF-8 bytes, which bounds the tokens; a passage above it stops the work for the owner before the build.
5. **"The last part of the url" and "share at least half of their words" (FR-009).** The slug and the word sets of research.md, section 3.
6. **The distinct articles of each list (experiment.md, section 4).** Counted with the command of quickstart.md, part B, step 6, which gives for the baseline the counts that spec 004's experiment document gives.
7. **The repeat run (FR-019).** Copied from spec 004's experiment document, section 7, with its identifier; if it is not recorded when this run is, the verdict is written and the decision waits (spec, "Edge Cases").
8. **The form of section 7 of the experiment document (FR-017, FR-019, AC-010).** The spec does not fix it. The plan fixes it in data-model.md, "The form of section 7 of `experiment.md`": exactly two comparison tables, the experiment run's first and the repeat run's second; a side-by-side table `Baseline / Experiment`; and the measured difference as the comparison table and the `Baseline / Repeat` table of spec 004's section 7.1, copied cell for cell. The test of AC-010 reads section 7 in this form.

## The owner's part

1. Nothing before the paid steps: the go-ahead for the build and the run was given on 2026-11-30.
2. Answer point 1 of "Points the spec leaves open" (the reading of AC-006).
3. Read the list of first lines that do not match their url, after the corpus check; and decide, if a passage is longer than 8,192 bytes, how to go on.
4. Set the labels when an agent cannot.
5. Read the result in the experiment document and decide; the spec agent records the decision.
6. Merge the pull request by squash.

## Risks

| Risk | What happens | What is done |
|---|---|---|
| Spec 004 changes before its merge | The option, the workflow or the marker differ from this plan | T001 compares the merged files with the facts of research.md; a difference goes to the owner before any code |
| A passage under the new rule exceeds 8,192 bytes | The provider could refuse it, and the build would fail after paying for part of it | The corpus check asserts it before the build; the work stops for the owner |
| Many first lines are not titles | The rule puts another line before the passages of those articles | Reported to the owner before the build; the data stays as it is |
| The build fails or stops in the job | No index; part of the cost may be spent | The transaction is rolled back and nothing is recorded (spec 1); the owner is told before another attempt |
| Another test of the scope `full` fails in the run that builds `wixqa-002` | The index is built and paid for, but the workflow does not publish it; its dump and records stay in the run's artifact for 7 days | T033 and T034 show every other test green on the same head first; if it happens, the owner is told before another build, which would embed again |
| A full run records the index while a push lands | The recording commit is rejected | No push from the label until the recording job has ended; then pull |
| The opening passages get slightly different vectors when embedded again | A question can be gained or lost for that reason | Reported as gained or lost; not measured (experiment.md, section 4) |
| The run starts before the index records are on the head | The index is not restored; the audit is not carried out | The label `run:exp-title` is set only after AC-008 passes on that head |
| The description of the pull request is stale at the merge | The squash commit describes another state | Written and checked against the head before the owner is asked to merge |

## Complexity Tracking

No rule of the constitution is violated; nothing needs a justification here.

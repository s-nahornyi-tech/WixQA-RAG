# Implementation Plan: Judge and calibration

**Branch**: `009-judge-and-calibration` | **Date**: 2026-11-30 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/009-judge-and-calibration/spec.md`, approved by the owner on 2026-11-30 together with the amendment of the constitution to 2.0.0 and the changes to `PROJECT.md` that it lists (the text of commit `59da851`)

## Summary

The feature adds the judge of row 4 of "Spec order" and the means to know how far to trust it. A *calibration set* is built from the golden set by a fixed rule with a seed: for each drawn question, the gold answer (to be accepted) and a copy with one error put in on purpose (to be rejected), for each of the two criteria, *correct* and *grounded*. A *judging* sends the judge every calibration item and, for every answered question of a complete run on the golden set, one request per criterion; it records the verdicts beside the run, within a budget. The report gives TPR and TNR of each criterion on the calibration set, always with the note that these errors are easier to find than real ones, and prints the judge's figures of the run only when the owner's threshold is reached. No judging and no calibration set exists, and this plan contains no result: every number below is a value of the spec, a fact read from a named source, an estimate that is called one, or example data computed for this plan by its rules.

The technical approach:

- **The calibration set** (`calibration build`, `calibration check`; module `calibration.py`): the rule `known-labels-v2` of data-model.md (version 1 was fixed on 2026-12-01 before any set was built; point 19): spec 2's draw order with the seed, one SHA-256 key per choice (a step, a number, another question, a sentence, a place), an exact rule that makes the three kinds of *correct* as even as the gold answers allow, and contexts in spec 3's layout `passages-question-v1`. The record holds hashes and what was changed, not the texts, which are made again whenever needed. No model is called (research.md, section 9).
- **The judge** (`judgeconfig.py`, `providers.OpenAIJudge`): `gpt-6.1-terra` on the Responses endpoint, reasoning `none`, at most 400 output tokens, no cache writes, the standard tier, and a strict JSON reply `{"reason", "verdict"}`. One request per criterion, so the *correct* request never holds the context and the *grounded* request never holds the gold answer; items and run answers share one layout, `judge-v1` (research.md, sections 1 to 5).
- **The judging** (`judge make`, `judge check`; module `judging.py`): spec 3's budget rule with a bound per request from its own bytes, the items first, then the answered questions, at most 2.00 US dollars; four files under `<run>/judgings/<judging id>/`, which spec 2's run check does not read (research.md, sections 6, 8 and 10).
- **The report** (`judge report`; module `judgereport.py`): TPR and TNR in the three breakdowns and per kind, the note, the threshold from `evals/calibration/threshold.json` or `--threshold`, each figure or its withholding line, and `--per-item` (data-model.md, "Calibration and the report").
- **The first calibration** on GitHub: the free label `run:calibration-001` builds and records `calibration-001`; the paid label `run:judge-001` judges the baseline run; both read `specs/009-judge-and-calibration/runs.json` through two new kinds of spec 004's request file (contracts/workflow.md). The owner then sets the threshold, recorded in the repository and in the constitution.
- **The amendment** of the constitution to 2.0.0 and the changes P1 to P11 of `PROJECT.md` are made in this branch, as the spec lists them.

## Technical Context

**Language/Version**: Python 3.14 (unchanged)

**Primary Dependencies**: none new. The `openai` library 3.59.0 of `uv.lock` (Responses endpoint, `text.format`); the standard library for the rule (`hashlib`, `re`, `fractions`, `itertools`).

**Storage**: files only. `evals/judges/judge-001.json`; `evals/calibration/calibration-001.json` (free build) and `evals/calibration/threshold.json` (after the owner's decision); `evals/runs/20261129T223523Z-baseline/judgings/<judging id>/` (paid judging); all in version control. `data/stand-in-requests/` and `data/rejected-judgings/` outside it. The example data under `tests/data/`. No store: no command of this feature opens PostgreSQL.

**Testing**: pytest with the tiers of specs 1 to 008. One acceptance test per check, `tests/acceptance/test_s9_ac_NNN_<words>.py`, except AC-015 and AC-016, steps of a workflow job made once, whose records are read by T048 and T049. Unit tests of the rule, the record and its check, the judge config and its bounds, the reply, the provider seam, the stand-in, the judging, its check and the report, all without a key. A new marker `judging` for the tests that need the recorded calibration set, judging or threshold; AC-014 is marked `paid` (research.md, section 13).

**Target Platform**: Linux; the agents' workspaces for everything without a key and without the dataset host; the GitHub-hosted runner `ubuntu-24.04` for the dataset, the free build and the two paid steps.

**Project Type**: cli: one Python package with a command-line entry point.

**Performance Goals**: none as a target. Estimated, not measured: a judging of the baseline run with `calibration-001` makes 734 requests, one at a time, at a few seconds each, about 30 to 60 minutes (research.md, section 8).

**Constraints**:

- The spec is approved; no other approval is needed to start the tests.
- The paid steps (AC-014 at most 0.10 US dollar, AC-016 at most 2.00) run only with the owner's go-ahead; the owner gave it for paid runs within their budget, and the spec asks that the bound of the judging be put before the owner first (T066).
- Nothing of what `run make`, `run check`, `run report` and `run compare` do, print or write changes (FR-026); no acceptance check of specs 1 to 007 changes.
- `calibration.py`, `judgeconfig.py`, `judging.py` and `judgereport.py` import neither the store nor the reranker; only `providers.OpenAIJudge` imports the `openai` library, at its first call.
- No new secret, no new provider; the key is read as spec 3 reads it.
- Spec 008 (pull request #25) is not merged; this branch starts from `main` at `4103189`. The two touch the same texts and the inventory test of the example data (T003, T060).

**Scale/Scope**: 2 new command groups with 5 commands, 4 new modules and additions to 4, 1 judge config, 1 calibration set of 400 items, 1 paid judging of 734 requests. 28 functional requirements, 8 success criteria, 18 acceptance checks.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

Checked against version 2.0.0, approved by the owner on 2026-11-30 with the spec and applied in this branch.

| Rule of the constitution | Applies | How this plan meets it |
|---|---|---|
| I. Index Audit | No | No retrieval; a judging reads a run whose record holds its audit |
| II. Article-level retrieval metrics | No | No retrieval metric is computed or changed |
| III. Fixed golden set; held-out sets | Yes | The calibration set is built from `golden-001` only, a held-out set is refused (AC-003); a judging of a held-out run is refused (AC-009); an incomplete run is refused (AC-009). No two runs are compared (FR-028) |
| IV. A label belongs to one text | Yes | Every item's known label stores the hashes of its texts; a verdict counts only when the judging shows exactly those texts (J6, FR-019); a run answer is identified by its hash (J8) |
| V. Judge calibrated in every judging | Yes | Every judging judges every item of the calibration set that `PROJECT.md` names (step 11, J5) with the same config; two criteria; TPR and TNR in every report of a complete judging; figures only at or above the threshold; the note on every report and text that prints a rate; *grounded* against the context recorded in the run (layout `judge-v1`). `TODO(CALIBRATION_THRESHOLD)` stays until the owner decides (T069, T070) |
| VI. One change, one run | No | No run is made; a judge config is a document of its own, and changing it is a new config (FR-002) |
| VII. Failures are separate | Yes | Judging statuses keep failures apart from verdicts; a question that the run did not answer is `not_answered` and counts as 0 for `correct`, as the constitution defines |
| VIII. Breakdowns | Yes | TPR, TNR and the figures over all, single-article and multi-article, each with its denominator |
| IX. Cost, latency, budget | Yes | Cost of judging the answers and of the calibration set apart, total and per question or per item; latency per entry; the budget of a judging, at most 2.00, recorded in `PROJECT.md`; the stop at the budget; an incomplete judging recorded and never reported |
| X. Evidence before decisions | Yes | Every setting of the judge and of the rule is recorded as chosen as a starting point, no run; no numeric target; the threshold is the owner's after the first calibration; estimates are named estimates |
| Scope: editing the dataset | Yes | Items are new texts made from the dataset and recorded as made on purpose; nothing in the data changes |
| Stack: judge model; most specific identifier | Yes | `gpt-6.1-terra`, which has no dated snapshot; the reply's model name is recorded per entry; never the run's generation model (step 7) |
| Stack: secrets | Yes | The key only from the environment, only in the step of `judge make`; searched for in every file before it is saved |
| Run Record Format | Yes | A calibration set in `evals/calibration/`; a judging in the run's directory, naming its calibration set; the files of the run are not changed (AC-004, AC-006) |
| Metric Definitions: answer quality, calibration, cost | Yes | As 2.0.0 defines them (C6, C7, C8) |
| Workflow: approved spec; tests first | Yes | Every acceptance check has its test, written and shown red before its implementation |
| Workflow: one branch, one pull request | Yes | `009-judge-and-calibration`, draft pull request #28, type `feat(judge)`; its description ends with `Spec: specs/009-judge-and-calibration`, `Closes #27`, `Run: none` (no change to what the pipeline retrieves or answers) |
| Public texts | Yes | README and `evals/README.md` changed to what the repository holds at each stage, with the note wherever a rate appears (FR-012) |
| Governance | Yes | The amendment to 2.0.0 is in this branch; the later amendment for the threshold is the owner's (T070) |

**Result before research**: pass. **Result after design**: pass. The design adds what the spec does not name: the rule's name `known-labels-v2`, the layout `judge-v1`, the reply format `verdict-reason-v1`, the bound per request, the files of a judging, the folders `evals/judges/` and `evals/calibration/`, the marker `judging`, and two kinds of the request file. Each serves a requirement (FR-001, FR-007, FR-008 to FR-011, FR-016, FR-017, FR-027) and conflicts with no rule. **Re-check after the fixes of 2026-12-01** (points 19 to 23): pass. The rule `known-labels-v2` keeps every choice to a fixed rule with a seed and no model (Principle V, FR-008); steps 14 and 15 make every judging record a commit that can be read and refuse, in the registry, code that differs from it ("Run Record Format": the commit of the code), and keep a record from being written twice ("written once"); the workflow records an incomplete judging and never reports it (Principle IX); the free build receives no key ("Stack": secrets). The narrowing of FR-010 and FR-011 is amendments C and D of spec.md, approved by the owner on 2026-12-01.

## Project Structure

### Documentation (this feature)

```text
specs/009-judge-and-calibration/
├── spec.md              # Approved by the owner on 2026-11-30
├── plan.md              # This file
├── research.md          # Choices, facts with sources and days, estimates
├── data-model.md        # Judge config, the rule known-labels-v2, the calibration set, the judging, the report, the example data
├── quickstart.md        # Part A without a key; Part B on GitHub, in order
├── runs.json            # The free build and the paid judging, for the workflow
├── contracts/
│   ├── cli.md           # calibration build/check; judge make/check/report
│   ├── records.md       # judge-001.json with its rubric, the records, the stand-in, Python names
│   └── workflow.md      # run:calibration-001, run:judge-001, acceptance:paid, the marker judging
├── checklists/
│   └── requirements.md
└── tasks.md             # Written by /speckit-tasks

.specify/memory/constitution.md   # Amended to 2.0.0 (C1 to C11), in this branch
PROJECT.md                        # P1 to P11, in this branch; later the line "- Calibration set:" (T065)
```

### Source Code (repository root)

```text
.github/workflows/acceptance.yml   # DevOps: the two kinds in "make a run", two recording jobs, the comment of acceptance:paid
.github/workflows/checks.yml       # DevOps: and not judging, until T071
.github/scripts/read-run-request.sh  # DevOps: the kinds calibration and judging
pyproject.toml                     # The marker judging
src/wixqa_rag/
├── calibration.py                 # New: the rule known-labels-v2, build, read, check
├── judgeconfig.py                 # New: the judge config, layout judge-v1, reply format, bounds
├── judging.py                     # New: judge make (steps, budget, record), judge check
├── judgereport.py                 # New: rates, figures, withholding, the report
├── providers.py                   # Judge, JudgeReply, OpenAIJudge
├── standin.py                     # The stand-in judge (judge.json), its log of requests
├── settings.py                    # The places of research.md, section 10
└── cli.py                         # The groups calibration and judge
evals/judges/judge-001.json        # New
evals/calibration/                 # calibration-001.json (T064); threshold.json (T070)
evals/runs/20261129T223523Z-baseline/judgings/<id>/   # The judging (T067)
evals/labels/                      # Removed (research.md, section 10)
tests/
├── acceptance/                    # test_s9_ac_001_… to test_s9_ac_018_…; for 015 and 016, tests of their records (T048, T049)
├── unit/                          # Rule, record, config, provider, stand-in, judging, check, report, request file
└── data/                          # calibration-sets/, calibration-sets-invalid/, judges/, calibration/, judgings-invalid/, stand-in/judge.json
README.md, evals/README.md         # The texts
```

**Structure Decision**: Each new module reads files and computes; only `judging.make` calls the judge, through a `Judge` that comes in as the pipeline's generator does, so the stand-in and the provider are the same to it. `calibration.py` depends on `pipeline.compose_context` and `questionsets` and on nothing that opens a connection. `run make` and the modules of the pipeline do not change.

## Where the commands run

| Where | Starts | What runs |
|---|---|---|
| An agent's workspace | The agent | AC-001 to AC-013; the unit tests; no key, no PostgreSQL needed |
| `checks.yml` | By itself | The same tier, without `judging` until T071 |
| `acceptance.yml`, scopes `example` and `full` | A person or an agent | The same with the provider and real-data tests of earlier specs; after T071, the tests of AC-015 to AC-018 in `full` |
| `acceptance.yml`, label `acceptance:paid` | A person; go-ahead for paid runs within budget | AC-014 (at most 0.10) and spec 3's paid test (at most 0.01) |
| `acceptance.yml`, label `run:calibration-001` | A person or an agent; free | AC-015, the record of `calibration-001` |
| `acceptance.yml`, label `run:judge-001` | A person, after T066; paid | AC-016, the judging of the baseline run, at most 2.00 |

**Cost.** AC-014 about 0.03 US dollar (estimate), stopped at 0.10; the judging of the baseline run about 1.2 to 1.45 (estimate, research.md, section 7), stopped at 2.00. Nothing else calls a provider.

## How the work is delivered

One pull request from `009-judge-and-calibration`, #28, open as a draft.

1. **The documents on the branch** (orchestrator, spec agent): the amendment, `PROJECT.md`, the plan and its documents, the task list (T001, T002); the state of #25 (T003).
2. **Setup** (DevOps agent): the marker `judging` and its deselection (T004, T005).
3. **Example data** (testing agent): every file of data-model.md, "Example data for the checks", and the test that they agree with it (T006 to T009).
4. **User Story 2, then User Story 1, then User Story 3**, each tests first and red, then the code until green (T010 to T046). User Story 2 comes first because every check of User Story 1 starts with its build.
5. **User Story 4's tests and the workflow** (T047 to T056).
6. **Texts** (T057 to T059); the rebase onto `main` if #25 was merged (T060); then **review** (code review agent): the diff against the spec, the constitution 2.0.0 and these contracts, in particular that `run make` and the run check are unchanged, that no request shows an item, and that the workflow gives the key only to `judge make`. Findings are closed, each fix test first.
7. **`acceptance:example` and `acceptance:full`** on the reviewed head; every check AC-001 to AC-013 typed as written (T061, T062).
8. **`acceptance:paid`** (AC-014) (T063).
9. **`run:calibration-001`** (AC-015) and the line of `PROJECT.md` (T064, T065).
10. **The bound and the estimate before the owner** (T066); then **`run:judge-001`** (AC-016) (T067); the report read (AC-017) (T068).
11. **The owner's threshold** (T069) and its record and amendment (T070); the deselection removed (T071).
12. **Texts, the issue and the pull-request description** (T072 to T074), checked against the head before the owner merges by squash.

## Requirement coverage

| Requirement | Met by | Checked by |
|---|---|---|
| FR-001, FR-002 | `judgeconfig.read`; `judge_config` copied into `judging.json`; new name for a new value | AC-004, AC-014; unit tests (T026) |
| FR-003 | Step 7 | AC-009 |
| FR-004 to FR-006 | The rubric of `judge-001` (contracts/records.md) and the reply format | Review; AC-014 (the provider reads the reply) |
| FR-007 | Layout `judge-v1`, one request per criterion, the same words for items and answers; no reference answer in a request of *grounded* (point 17) | AC-005 |
| FR-008 | The record of a calibration set; written once; held-out refused | AC-001, AC-003 |
| FR-009 | The drawing, Q/2 per part, skips | AC-001, AC-015; unit tests (T013) |
| FR-010, FR-011 | The kinds of `known-labels-v2`; amendments C and D (point 19); the marker inside a line (point 24) | AC-001; unit tests (T013, T077, T088) |
| FR-012 | `judgereport.NOTE`; the texts (T057, T072) | AC-010, AC-011, AC-017; review of the texts |
| FR-013 | `calibration.check`; the dataset copy at the recorded revision, or `not carried out` (point 21) | AC-002, AC-015; unit tests (T078; T089 for steps 8 and 9 of `judge make`) |
| FR-014 | Steps 3 to 5, 9 to 11 | AC-009 |
| FR-016 (the commit; written once) | Steps 14 and 15 (point 20) | Unit tests (T079) |
| FR-015 | Judging statuses; items first | AC-004, AC-008 |
| FR-016 | The four files; the check J1 to J15; written whole and moved | AC-004, AC-006, AC-007 |
| FR-017 | Bounds per request; the stop; at most 2.00 | AC-008, AC-016 |
| FR-018 | `judge-001.json`; research.md, sections 1 to 3 | AC-014, AC-016 |
| FR-019 | J6; no report for a judging that fails its check | AC-007 |
| FR-020 | `judgereport.rates` | AC-010, AC-017 |
| FR-021, FR-022 | `judgereport.withheld`, per criterion | AC-010 to AC-012, AC-008 |
| FR-023 | `judgereport.figures` | AC-011 |
| FR-024 | `threshold.json`; `--threshold`; the amendment | AC-010, AC-018 |
| FR-025 | `judge report`, `--per-item` | AC-010, AC-013 |
| FR-026 | The judging in `judgings/`; no change to `runs.py` | AC-006 |
| FR-027 | Exit codes; stand-ins; key; GitHub Actions; the workflow reads `complete` (point 22); the free build without the key (point 23) | AC-004, AC-008, AC-009; the workflow; unit tests of the workflow (T080, T081) |
| FR-028 | Nothing of it is built | Review |
| SC-001 | | AC-004 |
| SC-002 | | AC-010 |
| SC-003 | | AC-001, AC-002 |
| SC-004 | | AC-010 to AC-012 |
| SC-005 | | AC-008 |
| SC-006 | | AC-005 |
| SC-007 | `env -u OPENAI_API_KEY` in every example check | AC-001, AC-004 |
| SC-008 | | AC-015 to AC-018 |

All 18 checks appear in the table.

## Points the spec leaves open

The plan reads them as follows. If the owner or the code review agent reads a point differently, the spec is amended first.

1. **The order of the stories.** Every check of User Story 1 starts with the build of AC-001, so User Story 2 is built first; the priorities stay as the spec gives them.
2. **"the bound of one request" (AC-008) and "in the way spec 3 defines for a run" (FR-017)** are read as spec 3's method (an upper limit of the input tokens from bytes, the output limit, the comparison before each unit, spent with calls at their bound), applied to each request with its own bytes; spec 3's property that one bound serves every question is not carried over, because the requests of a judging differ in length many times over (research.md, section 6). B is 0.015 by that rule (data-model.md).
3. **Whether the check of a judging reads the dataset.** The check compares the question and the gold answer that each entry records as shown with the dataset copy (J10), so `judge check` and `judge report` read the pinned copy, as the options of AC-006, AC-007 and AC-010 suggest. The spec's Assumption that "AC-017 and AC-018 read only what the judging left" is read as: they call no provider and write nothing. Their tests are marked `real_data` and run in the scope `full`, where the dataset is fetched.
4. **Statuses after a stop.** A question whose run entry is not `answered` keeps `not_answered` after the stop; only items and answered questions become `not_judged`. This gives AC-008's `not_judged: 2` and `not_answered: 4`.
5. **The lines `not_answered:` and `not_judged:` of `judge make`** count questions; the counts of items have lines of their own that start with `items` (contracts/cli.md).
6. **A budget above 2.00** is refused (FR-017, "at most 2.00 US dollars").
7. **A question's second request** is not sent when its first failed; the question has the status of the failure.
8. **Where the stand-in records the requests**: `data/stand-in-requests/<judging id>.jsonl`, outside version control; nothing is written under `tests/data/`.
9. **The name inside `harness-s7.json`** is `example`, so that the build of AC-001 can be compared with it byte for byte.
10. **"Q/2 from each part"**: the question set's rule must draw from exactly two parts; the parts are those of its `take`, so the record `harness-one-more`, whose extra question is in no part of its rule, gives a calibration set (AC-009, fifth case).
11. **"the name of a calibration set that already exists" (US2, scenario 6)** is a record of that name in the output directory.
12. **AC-015 and AC-016** are commands of a workflow job, made once, as spec 004's AC-007 and spec 008's AC-009; their records are read by tests marked `judging` (T048, T049).
13. **`evals/labels/`** is removed (research.md, section 10).
14. **The constitution's line `TODO(CALIBRATION_THRESHOLD)`** keeps its words, "after the first labelling (spec 4)", because C3 says "unchanged"; the later amendment replaces the whole line (T070). The owner may prefer "after the first calibration" now: that is a change to the approved amendment.
15. **The pull-request footer** is `Run: none`: the feature changes nothing that the pipeline retrieves or answers; the judging of the baseline run is named in the description.
16. **"Every check starts with `data/` absent"** (spec, "Acceptance Checks", "The example data") is read as: the paths under `data/` that the checks of this feature name or write are absent: `data/calibration/`, `data/calibration-other/`, `data/runs-judge/`, `data/runs-invalid-003/`, `data/first.json`, `data/before.txt`, `data/stand-in-requests/` and `data/rejected-judgings/` (the fixture `judge_check_data` of `tests/conftest.py` removes exactly these, and `data/runs-judge.writing`, before and after each check). The rest of `data/` stays, the pinned dataset copy `data/wixqa/` above all, which the checks of other specs need. The words are made exact by amendment B of spec.md, approved by the owner on 2026-12-01 and written into spec.md (point 17); the reading does not change what is built.
17. **The gold answer in a request of *grounded*** (FR-007; User Story 1, scenario 2; AC-005). FR-011 makes the gold answer itself the answer to check of the items of the kinds `gold_with_articles` and `other_context`, so their requests of *grounded* cannot be free of its text, as the words "not the gold answer" and "without the gold answer" ask. The plan reads them as: the gold answer is never shown to *grounded* as a reference; it occurs at most once in such a request, as the answer to check (data-model.md, "The gold answer in a request of *grounded*"); the test of AC-005 (T021) reads it the same way. This changed the words of the approved spec, so amendment A of spec.md, which says this in the three places, was put before the owner (T002a); the owner approved it on 2026-12-01, and spec.md now carries its words.
18. **The counts and the divisors of a judging's summary** (FR-016, "derived from the entries"): the counts are those of the entries as they stand, and the cost per question divides by the questions the run asked, as the constitution's "Cost" defines it, not by the entries (data-model.md, "What J15 recomputes"). For the judging of `tests/data/judgings-invalid/` without the entry of `hxb-003` that gives `questions.total` 7 and a cost per question over 8.

19. **The rule `known-labels-v2`** (code review of commit `d3c8c21`; owner's decision of 2026-12-01 to fix the rule before the set is built). FR-011 says that the added sentence is chosen "among those of its sentences that hold a number or a word that occurs nowhere in the context"; read literally, that admits a greeting or an offer of help, which FR-006 says is not a statement, so the known label bad of such an item would be wrong. FR-010 says that the step is chosen "among the steps that the gold answer does not mark as optional" and that "the later steps are numbered again so that no gap shows"; numbering again "minus 1" leaves a step "0." in a list written "1. 1. 1.". The plan narrows both (data-model.md, "The rule `known-labels-v2`"; research.md, section 9). Because the narrowing changes which sentences and which steps the approved words allow, it is put before the owner as amendments C (FR-010) and D (FR-011) of spec.md, with their text in the report of the spec agent of 2026-12-01; the owner approved them on 2026-12-01, and spec.md carries their words (T075). The rest of FR-010, numbers in a link without a scheme included, is what v1 failed to do and needs no amendment ("not part of a link").
20. **Steps 14 and 15 of `judge make`** (code review of `d3c8c21`). FR-016 requires the commit of the code in the record and a record written once; spec 3 refuses a run before any call when the commit cannot be read, when the code differs from it in the registry, or when the identifier exists (spec 3, steps 6 and 7). The plan adds the same two steps to `judge make`, before any call (data-model.md, "The steps of `judge make`"), and reads the commit in the folder of the package, so a command typed in a temporary folder reads the checkout that holds the code. No words of the spec change: User Story 1, scenario 6, lists the refusals the spec requires, and these two are refusals of the same kind, made for the same reason as in spec 3.
21. **The revision of the dataset copy in `calibration build` and `calibration check`** (code review of `d3c8c21`). FR-013 says that the check makes every item again "from the dataset copy at the recorded revision"; the plan reads it as: a copy at another revision ends the check as `not carried out` before anything is made again, and the build likewise confirms that the copy is at the question set's revision (data-model.md, "The check of a calibration set"). In `judge make` that check is step 9, after step 8 has held the copy at the run's revision; so step 10 no longer compares the revision, a comparison that could not fail after step 9 (second code review, of `48f17ee`; data-model.md, "Steps 8 to 10: the revision").
22. **Exit code 0 of `judge make` and an incomplete judging** (code review of `d3c8c21`). FR-015 makes a judging with a failed request incomplete; FR-027 gives `judge make` the verdicts of specs 1 to 3, and `stopped` only for the stop at the budget. The command therefore ends with `done` and exit code 0 for a judging with failed requests and says `judging complete: no`; the workflow reads `complete` from the record and fails the job after recording such a judging (contracts/workflow.md, "What the workflow reads"; research.md, section 12). A new exit code was set aside because it would change the approved spec.
23. **The free build without the key** (code review of `d3c8c21`). FR-027 says that building a calibration set calls no model and spends nothing; the workflow confirmed the key for every label before reading its kind. The key is now confirmed only for the kinds that call a provider (contracts/workflow.md, "The free build needs no key").
24. **A list marker inside a line** (second code review, of commit `48f17ee`; decided by the orchestrator on 2026-12-01, within FR-010 as approved). FR-010 defines a step as "an item of a numbered list" and excludes "the number of a step" from `fact_changed`; it does not say whether a list written inside a line, as in `Open **Settings**. 2. Click **Save**.`, numbers steps. The plan reads it as follows. A list marker that begins a sentence inside a line is the number of a step: `fact_changed` never doubles it, since that would change the numbering of the steps and not a fact, and `statement_added` never counts it as a missing number, since a step's number states no fact that a context could lack (data-model.md, *Number*, *Numbers of a sentence*). It is not a step that `step_removed` can remove: only a line that starts with its marker starts a step, because where a step written inside a line ends cannot be told by a fixed rule without guessing. And a gold answer that has such a marker has no removable step at all, as one with a list numbered *other*: removing a step of its lines could leave a gap or a repeated number among the markers inside a line (`1. Open the menu.` LF `2. Click it. 3. Save it.` would become `1. Click it. 3. Save it.`), and FR-010 says that "the removal leaves no mark in the numbering" (research.md, section 9). This carries out the approved words of FR-010 and needs no decision of the owner (orchestrator, 2026-12-01). A marker that does not begin a sentence (`Steps: 1) Open it 2) Click it`) is still a number. No words of the spec change: FR-010 already excludes the numbers of steps from `fact_changed`; FR-011 takes only a sentence that states "a fact which the context does not hold", and a step's number states none; and `step_removed` never removes a step that FR-010 allows it to keep: FR-010's "item of a numbered list" is read, as since v1, as an item whose line starts with its marker (data-model.md, *Step line*), and the answers with a marker inside a line are left out under FR-010's own condition that the removal leave no mark. The rule keeps the name `known-labels-v2`: no calibration set other than the example of the checks has been built with it, and the example gives the same record (data-model.md, "Marker inside a line").

## The owner's part

1. **Amendments A and B of spec.md** (points 16 and 17 above; task T002a): approved on 2026-12-01.
1a. **Amendments C and D of spec.md** (point 19; task T075): approved on 2026-12-01.
2. **Before the paid judging (T066)**: read the bound of the judging, which is above 2.00 by construction (about 16 US dollars with three calls per request; research.md, section 7), the estimate of about 1.2 to 1.45, and the gold-article lengths from the free build; the spec asks that this is reported before any paid judging. The stop at the budget keeps the spend at or below 2.00; the risk is a judging that stops before its end and cannot be reported. Confirm the paid judging, or raise the budget, or shorten the rubric.
3. Read the Standard tab of the provider's pricing page for `gpt-6.1-terra`, if no agent can (research.md, "Not checked", 1).
4. Set the labels when an agent cannot.
5. **Set the calibration threshold** after reading the rates, the note and every error of the judge (T069), and approve the amendment that records it, with its version number.
6. Decide the order of merging #25 and #28.
7. Point 14 above, if the words of the TODO line should change now.
8. Merge the pull request by squash.

## Risks

| Risk | What happens | What is done |
|---|---|---|
| The provider rejects the combination of settings for this model | The paid judging fails at its first request | AC-014 sends the same requests on the example for at most 0.10 first (T063) |
| The judging costs more than estimated | It stops before its end; the money spent gives no report | The estimate leaves 0.55 to 0.8; T066 puts the real lengths before the owner; the items come first, so a stop loses answers, not calibration |
| Few gold answers have step lines of the form `1.` | `step_removed` is rare, the kinds less even | The rule takes them as even as the answers allow; the counts are printed and recorded; a different step form is a new rule and a new calibration set |
| A known label is wrong (a step that was not needed, a gold answer that its articles do not support) | TPR or TNR lower than the judge deserves | Stated in the note and the texts (FR-012); the owner reads every error with `--per-item` |
| The judge favours answers of its own model family | Verdicts on `gpt-6-luna`'s answers lean to accept | FR-003 excludes the same model only; the spec accepts this; the calibration set, made of gold answers, does not measure it |
| The job of the judging passes its limit of 240 minutes | No record; the money is spent | Estimated at 30 to 60 minutes; a request has 60 seconds |
| Under `known-labels-v2` few sentences of WixQA's gold answers are eligible, or few gold answers have a removable step | `statement_added` or `step_removed` is rare; the known-bad items of *grounded* lean to `other_context`, which is easier to find | The counts are printed by the free build and recorded; T066 puts them before the owner with the bound; a different rule is a new rule and a new calibration set (research.md, section 9, "What v2 costs") |
| The first paid judging is incomplete because of failed requests | It is recorded, the workflow fails, and a second judging would stand next to it, so AC-016 and AC-017 would read two | The owner decides before any second paid judging how AC-016 and AC-017 name the judging they read (contracts/workflow.md, "What the workflow reads"; T067) |
| #25 is merged first | Conflicts in README, `evals/README.md`, the inventory test and the workflows | T060 rebases and resolves before the review |
| The description of the pull request is stale at the merge | The squash commit describes another state | Written and checked against the head before the owner is asked to merge (T074) |

## Complexity Tracking

No rule of the constitution is violated; nothing needs a justification here.

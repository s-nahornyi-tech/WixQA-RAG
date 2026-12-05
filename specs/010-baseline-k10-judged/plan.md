# Implementation Plan: A new baseline with ten passages, judged

**Branch**: `010-baseline-k10-judged` | **Date**: 2026-12-02 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/010-baseline-k10-judged/spec.md`, approved by the owner on 2026-12-02 with all six choices answered "yes, as written", together with the amendment of the constitution to 2.1.0 and the changes to `PROJECT.md` that it lists (commits `a9540ee` and `818a0cd`). Since the merge of `main` into the branch on 2026-12-04, the amendment is numbered 2.2.0: `main` gained version 2.1.0, the pull-request rules, first (see "Amendment F")

## Summary

One new run of the former baseline's pipeline with k = 10, made on GitHub Actions within 1.00 US dollar; the owner accepts it as the baseline, and `PROJECT.md` names it beside the former baseline; it is then judged with `judge-001` and `calibration-001` within 2.00 US dollars, and the results are written into the public texts. The 15 earlier checks that find the former baseline through the line `- Baseline run:` read the line `- Former baseline run:` instead. No run and no judging of this spec exists; every number in these documents is a recorded value, a value computed from records by a stated method, or an estimate that is called one (research.md).

The technical approach:

- **The run**: a new config `evals/configs/baseline-002.json` (`baseline-001` with its name and `top_k` 10) and the request file `specs/010-baseline-k10-judged/runs.json` with the entries `baseline-k10` and `judge-001`; the labels `run:baseline-k10` and `run:judge-001` use the workflow and the script of specs 004 and 009 unchanged (research.md, section 1; contracts/workflow.md).
- **The replacement**: two lines of `PROJECT.md`, written by the spec agent after the owner's word; the 15 tests move to the new line at that moment (research.md, sections 3 and 4).
- **The report**: one added line of `judge report`, the count of `no_answer` after the figure of *correct* (FR-016, AC-010; research.md, section 6; contracts/commands.md). It is the only change to the code.
- **The README's results section** (amendment D): `scripts/render_results.py` and `evals/results-manifest.json` of `main` (`912ce14`) learn two baselines; each experiment stays compared with the baseline its `run.json` names; the manifest entry of the new run follows its record at once (research.md, section 11; contracts/results.md).
- **The tiers**: a marker `replacement` for the tests that need the records of this spec, left out of CI between the red run and the records (research.md, section 5).
- **The amendment** to 2.1.0, numbered 2.2.0 since the merge of `main` on 2026-12-04, and P3, P5, P6, P7 of `PROJECT.md` are on the branch (`818a0cd`); P1, P2 and P4 wait for the owner's acceptance of the new run.

## Technical Context

**Language/Version**: Python 3.14 (unchanged)

**Primary Dependencies**: none new

**Storage**: files only: `evals/configs/baseline-002.json`; `specs/010-baseline-k10-judged/runs.json`; the run `evals/runs/<id>-baseline-k10/` and its judging under `judgings/`, written by the workflow; `PROJECT.md`; the texts

**Testing**: pytest with the tiers of specs 1 to 009 and the new marker `replacement`. One acceptance test per check, `tests/acceptance/test_s10_ac_NNN_<words>.py`, except AC-002 and AC-009, commands of a workflow job made once, whose records are read by the tests of T006 and T010; AC-007 is the whole suite. One unit test file for the added line of `judge report`. The 15 tests of FR-009 change (data-model.md)

**Target Platform**: Linux; the agents' workspaces without the provider key and without the dataset host; GitHub-hosted `ubuntu-24.04` for the two paid steps and the tests marked `real_data`

**Project Type**: cli: one Python package with a command-line entry point

**Performance Goals**: none. Estimated, not measured: the run about 10 minutes (200 questions, median latency 1.6 s in `exp-k10`); the judging about 756 requests, one at a time, about an hour, within the job's limit of 240 minutes

**Constraints**:

- The spec is approved; tests may be written.
- Each paid step needs the owner's go-ahead for that step, asked after the approval (FR-001): the run (at most 1.00, estimate 0.065) and the judging (at most 2.00, estimate about 1.28).
- `run:baseline` and every recorded file under `evals/runs/` stay as they are (FR-005, FR-008, AC-006).
- No change to `run make`, `judge make`, `judge check`, `read-run-request.sh` or the recording jobs.
- `main` is at `7fde34f`, the parent of this branch's first commit.

**Scale/Scope**: 1 config, 1 request file, 1 added report line, 2 lines of `PROJECT.md`, 15 tests and 15 command texts moved, 11 new test files, 1 marker, 2 paid steps. 20 functional requirements, 6 success criteria, 14 acceptance checks.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

Checked against version 2.1.0, approved by the owner on 2026-12-02 and applied in `818a0cd`. Checked again on 2026-12-04 against version 2.2.0, after the merge of `main`: `main` gained version 2.1.0 (pull request #35, the owner's decisions of 2026-12-04 on pull requests), so this spec's amendment is numbered 2.2.0, a MINOR change by "Governance" (it adds the paragraph "Replacing the baseline" to Principle VI and redefines nothing). The new rules of 2.1.0 change one row below, "Workflow: one branch, one pull request".

| Rule of the constitution | Applies | How this plan meets it |
|---|---|---|
| I. Index Audit | Yes | `run make` audits `wixqa-001` before retrieval; AC-002 requires `audit outcome: passed` |
| II. Article-level retrieval metrics | Yes | Unchanged; `run report` prints them on the generation and the retrieved list (FR-015) |
| III. Fixed golden set | Yes | The run and the judging are on `golden-001`; nothing on a held-out set; the comparison with `exp-k10` is on one set and carries no decision (FR-018) |
| IV. A label belongs to one text | Yes | The judging records the hashes of what it judged, as in spec 009 |
| V. Judge calibrated in every judging | Yes | The calibration set is judged again (choice 4, FR-012); TPR and TNR, the note, figures only at or above 0.90 (AC-010) |
| VI. One change, one run; replacing the baseline (2.2.0) | Yes | The new run names no experiment and no combination; its config differs from `baseline-001` only in its name and `top_k`, adopted by the owner on 2026-11-30 on `20261130T004700Z-exp-k10` (AC-001, AC-003); the replacement takes effect at the owner's acceptance (T026, T029); the former baseline and every recorded run stay (AC-006); the experiments keep their baseline (FR-008, the 15 checks) |
| VII. Failures are separate | Yes | An incomplete run is recorded and not accepted; an incomplete judging is recorded and never reported (Edge Cases; the recording jobs of specs 004 and 009) |
| VIII. Breakdowns | Yes | All, single-article, multi-article, with denominators (FR-015) |
| IX. Cost and latency | Yes | Budgets 1.00 and 2.00; cost of answering, of judging the answers and the calibration set apart; latency (FR-015) |
| X. Evidence before decisions | Yes | k = 10 cites `20261130T004700Z-exp-k10`; the other parameters are recorded as chosen; no numeric target; estimates are named (research.md) |
| Scope: the dataset is never edited | Yes | Nothing in the data changes |
| Stack: judge model never the generation model | Yes | `gpt-6.1-terra` judges `gpt-6-luna` |
| Stack: secrets | Yes | The key only in the step of `run make` or `judge make`, as today |
| Run Record Format: written once | Yes | New folders only; AC-006 |
| Metric Definitions | Yes | Unchanged; `no_answer` counts as 0 in `correct`, and its count is printed next to it (FR-016) |
| Workflow: approved spec, tests first | Yes | Every check has its test, written and shown red on GitHub Actions before its implementation (T016, T028); the three checks that hold before any implementation (AC-006, AC-011, AC-013) are shown failing on a state where what they check does not hold, as amendment B of the spec, approved on 2026-12-03, says |
| Workflow: one branch, one pull request | Yes | `010-baseline-k10-judged`, draft pull request #30, `feat(evals)`; its description ends with `Spec: specs/010-baseline-k10-judged`, `Closes #29`, `Run: 20261203T154719Z-baseline-k10`, `Compared-With: 20261129T223523Z-baseline`, `Judge-Run: 20261204T085229Z-judge-001`. FR-017 says `Compared-With: none`; since constitution 2.1.0 (2026-12-04) that line is written only for the first run, which has nothing to compare with, and the constitution prevails ("Governance"); amendment F, approved by the owner on 2026-12-04, gives FR-017 these words |
| Public texts | Yes | README, `evals/README.md`, `PROJECT.md` with the numbers of the commands and the note (AC-012) |
| Governance | Yes | The amendment, numbered 2.2.0 since the merge of `main` on 2026-12-04 and dated that day, is in this pull request with its reason, version and date, and `PROJECT.md` changes with it |

**Result before research**: pass. **Result after design**: pass. The design adds what the spec does not name: the marker `replacement`, the line `correct, no_answer of the run:`, the reader of `- Former baseline run:` for tests, and the read of step 6 of quickstart.md. Each serves a requirement (FR-009, FR-016, FR-018, the order of work) and conflicts with no rule.

## Project Structure

### Documentation (this feature)

```text
specs/010-baseline-k10-judged/
├── spec.md              # Approved by the owner on 2026-12-02
├── plan.md              # This file
├── research.md          # Choices, facts with sources and days, estimates
├── data-model.md        # Config, request file, the two lines and their readers, the 15 checks, the report line, the marker, the texts
├── quickstart.md        # Part A without a key; Part B on GitHub, in order
├── runs.json            # T018: the run and the judging, for the workflow
├── contracts/
│   ├── commands.md      # Commands typed; the added line of judge report; the read of the lists
│   ├── workflow.md      # What does not change; the selection for the marker; the labels in order
│   └── results.md       # The manifest, its three states, the README section, the order of commits
├── checklists/
│   └── requirements.md
└── tasks.md

.specify/memory/constitution.md   # 2.1.0 (C1 to C4), 818a0cd; numbered 2.2.0 at the merge of main, 2026-12-04
PROJECT.md                        # P3, P5, P6, P7 (818a0cd); P1, P2, P4 after the acceptance (T029, T034)
```

### Source Code (repository root)

```text
evals/configs/baseline-002.json            # New (T017)
src/wixqa_rag/judgereport.py               # The line of no_answer (T019)
scripts/render_results.py                  # Two baselines, compared_with (T021b)
evals/results-manifest.json                # States 1, 2, 3 (T021b, T023a, T029)
pyproject.toml                             # The marker replacement (T003)
.github/workflows/checks.yml               # and not replacement, T021 to T035
.github/workflows/acceptance.yml           # the same, scopes example and full
evals/runs/<id>-baseline-k10/              # Written by the workflow (T023), its judging (T032)
tests/
├── acceptance/test_s10_ac_*.py            # New (T004 to T012, T014, T015)
├── acceptance/test_s3_…, test_s4_… to test_s9_…  # The 15 of FR-009 (T027)
├── acceptance/_judge_checks.py            # The reader of the former baseline (T027)
├── conftest.py                            # FORMER_BASELINE_LINE, read_former_baseline_record (T027)
└── unit/test_judge_report_no_answer.py, test_former_baseline_line.py   # New (T013, T027)
specs/003-… to specs/009-…/spec.md         # The 15 command texts (T029)
README.md, evals/README.md                 # The texts (T034)
```

**Structure Decision**: The feature reuses the package, the workflow and the request file of earlier specs. The only code change is in `judgereport.py`, which reads files and calls no model.

## Where the commands run

| Where | Starts | What runs |
|---|---|---|
| An agent's workspace | The agent | AC-001, AC-005, AC-006, AC-008, AC-013; AC-003 and AC-004 once the records and lines exist; the unit tests |
| `checks.yml` | By itself | The tier without `provider`, `real_data`, `paid`, `reranker`, and without `replacement` from T021 to T035 |
| `acceptance.yml`, scopes `example`, `full` | A person or an agent, free | The same with `real_data` in `full`: AC-010, AC-011, AC-012 and the record test of AC-009 |
| `acceptance.yml`, label `run:baseline-k10` | A person, after the owner's go-ahead | AC-002, at most 1.00 |
| `acceptance.yml`, label `run:judge-001` | A person, after the replacement and the owner's go-ahead | AC-009, at most 2.00 |

**Cost.** Run about 0.065 (estimate), stopped at 1.00; judging about 1.28 (estimate; research.md, section 7), stopped at 2.00; its bound about 20.7 by construction. Nothing else calls a provider.

## How the work is delivered

One pull request, #30, kept as a draft until the owner asks to merge.

1. **Documents** (spec agent): approval, amendment, plan, task list (T001); the issue (T002).
2. **Setup** (DevOps agent): the marker (T003).
3. **Tests first** (testing agent): every new test (T004 to T015); the red run on GitHub Actions (T016).
4. **Code and data** (coding agent): the config, the request file, the report line (T017 to T020).
5. **CI** (DevOps agent): the exclusion of `replacement`; `checks`, `acceptance:example`, `acceptance:full` green (T021).
5a. **The README's results section** (amendment D): tests first, red (T021a); the script and the manifest (T021b); the four points of the re-review of `a218d10`, tests first (T021c), then the script (T021d). **Review** (code review agent), again after T021d.
6. **The run** (paid, owner's go-ahead): T022 to T025.
7. **The replacement**: the owner's word (T026); the 15 tests moved, red (T027, T028); the lines and the command texts (T029); green (T030).
8. **The judging** (paid, owner's go-ahead): T031 to T033.
9. **Texts and CI**: T034, T035.
10. **Acceptance and evidence**: T036 to T039.

## Requirement coverage

| Requirement | Met by | Checked by |
|---|---|---|
| FR-001 | Status line of spec.md; T022, T031 | AC-013; review |
| FR-002 | `baseline-002`; `runs.json` without baseline | AC-001, AC-003 |
| FR-003 | `baseline-002.json` (T017) | AC-001 |
| FR-004 | `runs.json`; the budget of `run make` | AC-002, AC-003 |
| FR-005 | Label `run:baseline-k10` (T023); `run:baseline` unchanged | AC-008, AC-002 |
| FR-006 | The recording job; T023 stops on an incomplete run | AC-003 (`failed runs: 0`); T023's report |
| FR-007 | The two lines (T029) | AC-005 |
| FR-008 | No recorded file changes | AC-006, AC-007 |
| FR-009 | The 15 tests (T027) and command texts (T029) | AC-007 |
| FR-010 | Task order: T023 → T026, T029 → T032 | The judging workflow reads `- Baseline run:`; AC-009 |
| FR-011 | `runs.json` entry `judge-001`; label `run:judge-001` (T032) | AC-008, AC-009 |
| FR-012 | Research.md, section 7; T031 | AC-009 (`items judged: 400`) |
| FR-013 | Nothing judges the former baseline | AC-011 |
| FR-014 | No judge, rubric, set, threshold or config file changes | AC-001, AC-010; review |
| FR-015 | `run report`, `judge report`; the texts (T034) | AC-003, AC-010, AC-012 |
| FR-016 | The line of `judge report` (T019) | AC-010; T013 |
| FR-017 | The texts (T034); the pull-request description (T039) | AC-012; review |
| FR-018 | `run compare` and the read of quickstart.md, step 6 (T024) | AC-004 |
| FR-019 | Nothing of it is built | Review |
| FR-020 | `render_results.py`, the manifest, the order of commits (T021b, T023a, T029) | AC-014; T021a |
| SC-001 | | AC-002, AC-003 |
| SC-002 | | AC-005, AC-006, AC-007 |
| SC-003 | | AC-009, AC-010 |
| SC-004 | | AC-012 |
| SC-005 | | AC-013 |
| SC-006 | | AC-014 |

All 14 checks appear in the table.

## Points the spec leaves open

The plan reads them as follows. If the owner or the code review agent reads a point differently, the spec is amended first.

1. **When the 15 checks move** (FR-009 gives no moment). At the replacement, tests first: T027 after the owner's word, the lines in T029 (research.md, section 3).
2. **"shows that it fits the budget with a margin" (FR-012)** cannot be met as written. The estimate (about 1.28) fits 2.00 with a margin of about 0.72; the bound of the judging (about 20.7) cannot, by construction, as in spec 009; the stop at the budget keeps the spend within 2.00, and an early stop would need a spend about 0.6 above the estimate. The input limit fits: the largest request is about 21,100 tokens against the level of 272,000 that `judge make` refuses before any call (research.md, section 7). The words of the approved spec said that the bound fits; the owner approved **amendment A** on 2026-12-03 (T002a), and FR-012 now says what is read here.
3. **The count of `no_answer` (FR-016, AC-010)** needs one line in `judge report`, which spec 009 did not print. The spec's Assumption that the commands are used "as they are" is read as applying to the paid steps, which do not change (research.md, section 6). The line changes the fixed list of lines of one test of spec 009 (AC-011 with `threshold-050.json`); the owner approved that change as **amendment C** on 2026-12-03 (T019a).
4. **"whether the same config gives the same lists" (FR-018)** is read from the two records with the read of quickstart.md, step 6, beside `run compare` (research.md, section 8).
5. **The timing of P4.** The spec ties P1 and P2 to the owner's acceptance and says nothing for P4. Renaming "Cost of the baseline run" to "Cost of the former baseline run" is true only once the baseline is replaced, so the rename and the cost of the new run come with the acceptance (T029), and the cost of its judging after the judging (T034).
6. **The five checks of paid steps** that also contain the line `- Baseline run:` (AC-009 of spec 004, AC-007 of specs 005 and 006, AC-008 of spec 007, AC-009 of spec 008) are not in FR-009's list; they record a command typed once and stay as written (research.md, section 3).
7. **The command texts of the 15 checks** in the specs 003 to 009 are changed with their tests (T029), so that each spec says what its test checks; FR-009 approves the change.
8. **AC-006, AC-011 and AC-013 pass before the implementation.** AC-006 and AC-011 guard what must not change and pass from the start; AC-013 passes since `818a0cd` made the amendment, which the owner's approval required before the plan. The spec's sentence "Every check fails before the feature is implemented" is therefore not true of these three, and the constitution requires that acceptance tests fail when written ("Development Workflow", step 2). Their tests are shown failing on a state where what they check does not hold (T016: a changed copy of a recorded run, a second judging, the tree of `a9540ee` before the amendment). The owner approved **amendment B** of the spec's words on 2026-12-03 (T002a); the constitution is not changed.
9. **The pull-request footer** names the new run as `Run:` (FR-017). FR-017 names `Compared-With: none`; constitution 2.1.0, merged from `main` on 2026-12-04, allows `none` only for the first run, so the footer names the run that the README's results section compares the new run with, the former baseline `20261129T223523Z-baseline` (FR-020), and the judging of the new run on a line `Judge-Run:`. Neither comparison, with the former baseline or with `exp-k10`, carries a decision. Amendment F, approved by the owner on 2026-12-04, gives FR-017 these words.
10. **For the next spec only**: a change of the generation model adds a price entry to the config, which may change how `run make --baseline` and `run check` count the changed parameters (research.md, section 10). Not planned here.

## Amendments of spec.md (T002a)

Found by the consistency check of 2026-12-02. Neither changes what is built or measured; each makes the words of the approved spec true. The owner approved both on 2026-12-03, amendment C (found at T019, recorded in spec.md: one check of spec 009 gains the line of FR-016) and amendment D (found by the review of `542f9be`: the README's results section shows two baselines, FR-020, AC-014) on the same day, and spec.md carries their words ("Clarifications", "Amendments").

- **Amendment A (FR-012)**, approved on 2026-12-03. Before: "The plan states the bound of the judging, shows that it fits the budget with a margin, and checks …". After: "The plan states the bound of the judging and the estimate of its cost, shows that the estimate fits the budget with a margin and how the stop at the budget keeps the spend within it when the bound does not, and checks …". Alternative: keep the words, which would forbid the judging, since its bound is above 2.00 by construction (as for the former judging, bound 16.66).
- **Amendment B ("Acceptance Checks", first paragraph)**, approved on 2026-12-03. Before: "Every check fails before the feature is implemented and passes once it is implemented." After: "Every check fails before the feature is implemented and passes once it is implemented, except AC-006 and AC-011, which check that recorded files and the former judging stay as they are, and AC-013, which the amendment made at the approval satisfies; their tests are shown failing on a state where what they check does not hold." Alternative: drop the three checks, which would leave SC-002 and SC-005 and FR-013 without a check.

## Amendment E (approved by the owner on 2026-12-03)

Found on 2026-12-03 after the second judging of the former baseline (spec.md, "Recorded events"). Four approved checks find the former baseline's judging by listing `evals/runs/20261129T223523Z-baseline/judgings/` and expect one entry; there are now two. Approved on 2026-12-03 (translated: "I approve"): each check names the judging it means, as below; spec.md and spec 009's spec.md carry the words (T029a).

- AC-011 of this spec. Before: `test "$(ls evals/runs/20261129T223523Z-baseline/judgings)" = 20261201T161935Z-judge-001`. After: the folder holds exactly `20261201T161935Z-judge-001` and `20261203T165018Z-judge-001`, and `judge check --run 20261129T223523Z-baseline` passes; no other judging is added.
- AC-016 of spec 009 (its test asserts exactly one judging): the judging `20261201T161935Z-judge-001` exists and passes its check, among the judgings of the former baseline.
- AC-017 and AC-018 of spec 009: `--judging "$(ls evals/runs/"$r"/judgings)"` becomes `--judging 20261201T161935Z-judge-001`.

Alternative: move the second judging out of the registry. It would remove a record, which the constitution forbids ("Run Record Format": written once), and the owner decided to keep it. Until T029b changes their tests, the tests of these four checks fail in the scope `full` of `acceptance` (run 47193946868: 6 tests); `checks` does not run them (`real_data`).

## Amendment F (approved by the owner on 2026-12-04)

Found when `main` was merged into the branch on 2026-12-04, to resolve the conflict of pull request #30. `main` gained version 2.1.0 of the constitution (pull request #35, the pull-request rules), so this spec's amendment, approved on 2026-12-02 as 2.1.0, is numbered 2.2.0 and dated 2026-12-04 in `.specify/memory/constitution.md` and `PROJECT.md`. MINOR, as choice 6 of the spec says: it adds a paragraph and redefines nothing. Nothing is built or measured differently. Proposed words of spec.md:

- Status line, choice 6 of "Clarifications", SC-005, the heading "Constitution, amendment to version 2.1.0" and the rows C4 and P3: `2.1.0` becomes `2.2.0`, with a sentence in "Clarifications" that says why. Row C4: `2.2.0`, Last Amended 2026-12-04, the day the amendment was made in the file after version 2.1.0 of `main` (before: the day of the owner's approval, 2026-12-02, which would put the date before that of 2.1.0).
- AC-013. Before: `grep -q 'Version\*\*: 2.1.0' .specify/memory/constitution.md && grep -q 'Replacing the baseline' .specify/memory/constitution.md && grep -q 'version 2.1.0' PROJECT.md`. After: the same with `2.2.0` in both places. Its test (`tests/acceptance/_s10_checks.py`, `AC_013`, and `tests/acceptance/test_s10_ac_013_amendment.py`) is changed by the testing agent after the approval (T041). Until then the test fails in `checks`, because the constitution no longer says `Version**: 2.1.0`.
- FR-017. Before: "The pull request names the run and, as `Compared-With`, none." After: "The pull request names the run and, as `Compared-With`, the former baseline `20261129T223523Z-baseline`, the run that the README's results section compares it with (FR-020); the comparison carries no decision. It names each judging of the new run on a line `Judge-Run:`." Reason: constitution 2.1.0 writes `Compared-With: none` only for the first run, which has nothing to compare with.

Alternatives considered. Keep `2.1.0` in the spec: AC-013 would then check a number that names another amendment, and it fails. Give both amendments the number 2.1.0: two different texts would carry one version, which "Governance" forbids. Name `20261130T004700Z-exp-k10` as `Compared-With`: it is compared in FR-018 only to see whether the same config gives the same lists, and the README compares the new run with the former baseline.

## Amendment G (approved by the owner on 2026-12-05)

Found on 2026-12-05: pull request #44 amends the constitution from 2.2.0 to 2.3.0 (the shape of a pull-request description), and the test of AC-013 (`tests/acceptance/test_s10_ac_013_amendment.py`) fails in `checks`, because AC-013 and SC-005 require the constitution to be at version 2.2.0. Any later amendment breaks them in the same way. Approved by the owner on 2026-12-05 (translated: "I approve"), inside pull request #44. Nothing is built or measured differently, and no requirement changes. Words of spec.md:

- AC-013. Before: `grep -q 'Version\*\*: 2.2.0' .specify/memory/constitution.md && grep -q 'Replacing the baseline' .specify/memory/constitution.md && grep -q 'version 2.2.0' PROJECT.md`. After: `grep -q 'Replacing the baseline' .specify/memory/constitution.md && grep -q 'the amendment to version 2.2.0, approved by the owner' PROJECT.md`. Checked on 2026-12-05 at `397c77c`: the constitution holds `Replacing the baseline` once, `PROJECT.md` holds exactly one line with `the amendment to version 2.2.0, approved by the owner`, and the command exits with code 0. Its test (`tests/acceptance/_s10_checks.py`, `AC_013`, and `tests/acceptance/test_s10_ac_013_amendment.py`) is changed by the testing agent after the approval (T041a). Until then the test fails in `checks` on the head of pull request #44.
- SC-005. Before: "The constitution is at version 2.2.0 with the text approved by the owner, and `PROJECT.md` has the changes listed here." After: "The constitution holds the amendment of version 2.2.0 with the text approved by the owner, and `PROJECT.md` records that amendment and has the changes listed here."

Alternatives considered. Write `2.3.0` into AC-013: the next amendment breaks it again, and the check would name a version that is not this spec's. Drop the version line from the command and keep `version 2.2.0` for `PROJECT.md`: that text stands in the history of versions whatever the current version is, but it does not say that the owner approved it; the line of the amendment does.

## The owner's part

0. Amendments A and B: approved on 2026-12-03 (T002a).
1. The go-ahead for the run (T022): at most 1.00 US dollar, estimate 0.065. Given on 2026-12-03.
2. Whether the new run is the baseline (T026), after reading its report and its comparison with `exp-k10`. Accepted on 2026-12-03.
3. The go-ahead for the judging (T031): at most 2.00, estimate about 1.28, bound about 20.7 by construction. Given on 2026-12-03.
3a. Amendment E (above): approved on 2026-12-03.
3b. Amendment F (above): approved on 2026-12-04 (T040a).
3c. Amendment G (above): approved on 2026-12-05 (T040b).
4. The merge of pull request #30.

## Complexity Tracking

No violation of the constitution; nothing to justify.

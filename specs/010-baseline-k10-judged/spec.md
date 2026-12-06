# Feature Specification: A new baseline with ten passages, judged

**Feature Branch**: `010-baseline-k10-judged`

**Created**: 2026-12-02

**Status**: Approved by the owner on 2026-12-02, together with the amendment of the constitution to version 2.2.0 (approved as 2.1.0; numbered 2.2.0 since the merge of `main` on 2026-12-04, amendment F) and the changes to `PROJECT.md` listed in "Changes to the constitution and to PROJECT.md"; the owner answered "yes, as written" to all six choices under "Clarifications". Amended on 2026-12-03 (amendments A, B, C, D and E, approved by the owner on 2026-12-03) on 2026-12-04 (amendment F, approved by the owner on 2026-12-04) and on 2026-12-05 (amendment G, approved by the owner on 2026-12-05); see "Clarifications". The owner gave the go-ahead for the run on 2026-12-03 (in the owner's words, translated: "I allow the paid run"; budget 1.00 US dollar, config `baseline-002`, run `baseline-k10`). The run `20261203T154719Z-baseline-k10` was made (workflow run 47142624513) and accepted by the owner as the baseline on 2026-12-03 (translated: "Yes, I accept"); `PROJECT.md` names it since then. The owner gave the go-ahead for the judging of the new baseline on 2026-12-03 (budget 2.00 US dollars). On 2026-12-03 the former baseline was judged a second time by mistake; the record is kept (see "Recorded events").

**Input**: The owner's request of 2026-12-02, in his words: "first, one new measurement: the baseline with k = 10 and judged by the judge; next, as an experiment, change the generation model." This spec is only the first part. A new baseline run is made on `golden-001` with the config of the former baseline and k = 10, the value adopted in experiment 1; the owner accepts it as the baseline; it is judged with `judge-001` and `calibration-001` under the threshold 0.90; and the report gives the retrieval metrics and the judge's share of correct answers. The experiment on the generation model is a spec of its own.

## Clarifications

### Choices of this spec, confirmed by the owner on 2026-12-02

Each is the answer the spec recommended. On 2026-12-02 the owner approved the spec and answered "yes, as written" to all six; they are decided as written below.

1. **A new run, not the existing run of `exp-k10`.** The run `20261130T004700Z-exp-k10` has the same config apart from its name, but its record says that it is an experiment on the former baseline, and its name says the same. A baseline names no experiment (Principle VI as amended below). A new run costs about 0.065 US dollar and also shows whether k = 10 gives the same lists a second time.
2. **A new config `baseline-002`, a run named `baseline-k10`.** `baseline-002` is `baseline-001` with its name and k = 10, and nothing else changed. A baseline is made from a config named `baseline-NNN`; `exp-k10` is an experiment config.
3. **The owner accepts the new run as the baseline before it is judged.** The judging workflow judges the run that the line `- Baseline run:` names. Accepting first also means that the judge's verdicts cannot decide which run is the baseline.
4. **The calibration set is judged again** in this judging. The constitution requires it (Principle V: every judging judges every item of the set). Using the rates of the first judging instead would need an amendment of Principle V, which this spec does not propose.
5. **The former baseline is not judged again.** It already has a complete judging, `20261201T161935Z-judge-001`. It is not needed for the next experiment, which compares with the new baseline.
6. **The amendment is MINOR, version 2.2.0.** It adds a way to replace the baseline and changes no definition. If the owner reads the change to the sentence of 2026-11-30 as a redefinition, the number is 3.0.0 and no other text changes. *(Changed by amendment F, approved by the owner on 2026-12-04; it was: version 2.1.0. The owner confirmed the number 2.1.0 on 2026-12-02; `main` gained version 2.1.0 first, the pull-request rules of pull request #35, so this amendment is numbered 2.2.0.)*

### Amendments

- Amendment of 2026-12-03 (A and B), approved by the owner on 2026-12-03. Found by the consistency check of the plan on 2026-12-02 (plan.md, "Proposed amendments of spec.md"). A (FR-012): the bound of the judging is about 20.7 US dollars by construction (every byte counted as a token, every reply at its output limit, every request at three calls; the former judging's bound was 16.66), so it cannot fit the budget of 2.00; what fits with a margin is the estimate, and the stop at the budget keeps the spend within 2.00. B ("Acceptance Checks", first paragraph): AC-006 and AC-011 guard what must not change and pass from the start, and AC-013 is satisfied by the amendment of the constitution made at the approval; their tests are shown failing on a state where what they check does not hold. No requirement changes, and nothing that is built or measured changes.
- Amendment of 2026-12-03 (C), approved by the owner on 2026-12-03. Found when the line of FR-016 was implemented (commit `14e4d35`): the line `correct, no_answer of the run: <n> of <d> questions`, which `judge report` prints right after the three lines of *correct* (contracts/commands.md), breaks the test `tests/acceptance/test_s9_ac_011_judge_report_threshold_050.py::test_ac_011_the_lines_from_the_threshold_on_are_those_of_the_contract` of spec 009, which requires the lines of the report from `calibration threshold:` on to be exactly the list of spec 009's contracts/cli.md, "`judge report`" (AC-011 with `threshold-050.json`). The line stays where contracts/commands.md puts it. As FR-009 does for the 15 checks, this spec changes that one check of spec 009: its fixed list gains, after `correct, multi-article questions: 1 of 4 (0.2500)`, the line `correct, no_answer of the run: 1 of 8 questions` (the example run `20261101T100000Z-example-a` has one entry with the status `no_answer`). The text of spec 009's AC-011 is unchanged, since it lists lines the report contains; spec 009's contracts/cli.md is marked as changed by this spec, the old text kept. No requirement of spec 009 changes.
- Amendment of 2026-12-03 (D), approved by the owner on 2026-12-03. Found by the code review of head `542f9be`: `main` gained pull request #31 (`912ce14`), whose `scripts/render_results.py` builds the section `## Results` of `README.md` from `evals/runs/` and `evals/results-manifest.json`, and whose test `tests/unit/test_render_results.py::test_readme_results_section_is_current` (in `checks`) fails as soon as a run folder has no manifest entry. The manifest allowed exactly one role `baseline` and computed every row's difference and gained/lost against it, so the new run could be entered only falsely: as `baseline`, which would compare the five experiments with it (against FR-008, FR-019 and Principle VI), or not at all. D adds FR-020 and AC-014: the section shows two baselines, each experiment and the combination stay compared with the baseline that their own `run.json` names, and the new run's row shows its comparison with the former baseline, which carries no decision. No other requirement changes.
- Amendment of 2026-12-03 (E), approved by the owner on 2026-12-03. After the second judging of the former baseline ("Recorded events"), four approved checks that found its judging by listing `evals/runs/20261129T223523Z-baseline/judgings/` and expected one entry could not pass. E makes each name the judging it means: AC-011 of this spec checks that the folder holds exactly `20261201T161935Z-judge-001` and `20261203T165018Z-judge-001`, both passing their check, and that no other judging is added; AC-016 of spec 009 checks `20261201T161935Z-judge-001` among the judgings of the former baseline; AC-017 and AC-018 of spec 009 use `--judging 20261201T161935Z-judge-001`. The texts of spec 009 carry a note of the change with the old text. FR-013 is not amended, and nothing that is built or measured changes.
- Amendment of 2026-12-04 (F), approved by the owner on 2026-12-04. Found when `main` was merged into the branch on 2026-12-04 to resolve the conflict of pull request #30 (plan.md, "Amendment F"). `main` gained version 2.1.0 of the constitution first (pull request #35, the pull-request rules of 2026-12-04), so the amendment of this spec, approved on 2026-12-02 as 2.1.0, is numbered 2.2.0 and dated 2026-12-04 in `.specify/memory/constitution.md` and `PROJECT.md`: two different texts cannot carry one version ("Governance"). It stays MINOR, as choice 6 says: it adds a paragraph and redefines nothing. F writes `2.2.0` where this spec wrote `2.1.0` for this amendment: the status line, choice 6, SC-005, AC-013, the heading of the amendment and the rows C4 and P3. Version 2.1.0 writes `Compared-With: none` only for the first run, which has nothing to compare with, so F also gives FR-017 the former baseline as `Compared-With` and a line `Judge-Run:` for each judging of the new run. Each changed text carries a note with the old text. Nothing that is built or measured changes.
- Amendment of 2026-12-05 (G), approved by the owner on 2026-12-05. Found when version 2.3.0 of the constitution (pull request #44, the shape of a pull-request description) made AC-013 fail in `checks` (plan.md, "Amendment G"): AC-013 and SC-005 required the constitution to be at version 2.2.0, so every later amendment of the constitution breaks them. G makes them check what this spec's amendment is, not the current number: AC-013 checks that the constitution holds the paragraph "Replacing the baseline" and that `PROJECT.md` records the amendment to version 2.2.0 approved by the owner; SC-005 says the same in words. Each changed text carries a note with its old text. No requirement changes, and nothing that is built or measured changes.

### Recorded events

- 2026-12-03, a second judging of the former baseline. The label `run:judge-001` was added to pull request #30 at 16:49 UTC, before the line `- Baseline run:` of `PROJECT.md` named the new baseline, so workflow run 47155227600 judged the run that the line then named, `20261129T223523Z-baseline`: judging `20261203T165018Z-judge-001`, complete, 0.475163 US dollar on the answers and 0.524218 on the calibration set, 0.999381 in all, recorded by commit `690e719`. FR-013 says that the former baseline is not judged again; this judging was not intended, and FR-013 is not amended: it is recorded as a fact. The owner decided on 2026-12-03 to keep the record as a check of the judge's repeatability, stated truthfully. Against the first judging `20261201T161935Z-judge-001`: *correct* differs on 5 of 167 judged questions (57 and 58 of 200 accepted); on the calibration set, *correct* has TPR 100 of 100 and TNR 95 of 100 both times, *grounded* TPR 45 and 42 of 100 and TNR 99 of 100 both times, so *grounded* is withheld both times. Nothing is tuned (FR-014), and no decision rests on it. Because the former baseline now has two judgings, four approved checks that find its judging by listing the folder cannot pass as written: AC-011 of this spec and AC-016, AC-017 and AC-018 of spec 009 (amendment E, approved by the owner on 2026-12-03).

## User Scenarios & Testing *(mandatory)*

The person who runs a command is the *operator*: the owner, an agent, or a reader of the repository.

**Words of this spec.**

- The *former baseline run* is `20261129T223523Z-baseline`: the run of `baseline-001` (five passages) on `golden-001`, accepted by the owner on 2026-11-30.
- The *new baseline run* is the run that this spec makes: the run of `baseline-002` (ten passages) on `golden-001`.
- A *judging* and the other words of the judge (verdict, calibration set, TPR, TNR, threshold) are those of `specs/009-judge-and-calibration`.

**What exists today.**

- The registry holds seven runs. Five of them (the experiments and the combination run) name the former baseline as their baseline, and their decisions rest on comparisons with it. Experiment 1 (`specs/004-exp-more-passages`) measured k = 10 against it: 23 questions gained and 0 lost on `all_found`; the owner adopted it on 2026-11-30. Answer quality was not measured then.
- The former baseline run has 167 answered questions and 33 with the status `no_answer`. It has one complete judging, `20261201T161935Z-judge-001`: on `calibration-001`, *correct* has TPR 100 of 100 and TNR 95 of 100, and *grounded* has TPR 45 of 100 and TNR 99 of 100. The owner set the threshold at 0.90 on 2026-12-02, so the figure of *correct* may be reported and the figure of *grounded* is withheld. No share of correct answers is reported for any run yet.
- On 2026-11-30 the owner decided that an adopted change does not become the starting point of the other experiments. That was right for the four retrieval experiments: they had to be measured against one common reference. The next experiment, the generation model, has to start from a pipeline that already has k = 10, so the reference has to be replaced. The constitution and `PROJECT.md` do not provide for that: Principle VI says an adopted change is not a starting point, and the glossary and spec 3 define the baseline as the first run of `baseline-001`. The owner has to amend them explicitly.

### User Story 1 - The new baseline run is made (Priority: P1)

The operator makes one run of `baseline-002` on `golden-001`, on GitHub Actions, with the owner's go-ahead for that run. The run names no baseline and no experiment.

**Why this priority**: It is the measurement the owner asked for first. Every later step needs it.

**Independent Test**: After the run, its record is in the registry: 200 entries, none `not_asked`; it passes its check; it names no experiment; its config equals that of `baseline-001` in everything but its name and k, which is 10; and it spent no more than 1.00 US dollar.

**Acceptance Scenarios**:

1. **Given** the owner's go-ahead and the approved spec, **When** the operator starts the run, **Then** exactly one run is made, with the config `baseline-002`, the question set `golden-001`, the index `wixqa-001` and the budget 1.00 US dollar.
2. **Given** a run that ended complete, or stopped at its budget, **When** its record passes its check, **Then** the record is added to the branch; a run that stopped at its budget is recorded, is named incomplete, and is not accepted as the baseline.
3. **Given** the record, **When** it is compared with the run `20261130T004700Z-exp-k10`, **Then** gained and lost are reported with their questions. Nothing is decided on this comparison.

---

### User Story 2 - The owner accepts the new run as the baseline, and the former baseline keeps its place for the old comparisons (Priority: P2)

After the owner approves the amendment and sees that the new run is complete and passes its check, the owner accepts it as the baseline. `PROJECT.md` then names the new run in the line `- Baseline run:` and the former one in a line of its own. No recorded run changes. The experiments and the combination run stay compared with the former baseline.

**Why this priority**: The judging and the next experiment need to know which run is the baseline. It comes after the run it accepts and before the judging.

**Independent Test**: The two lines are in `PROJECT.md`; the registry passes its check; no file of a recorded run is changed; every check of the specs 003 to 009 that passed before passes after.

**Acceptance Scenarios**:

1. **Given** the accepted run, **When** `PROJECT.md` is read, **Then** it holds exactly one line `- Baseline run:` that names the new run, and exactly one line `- Former baseline run:` that names `20261129T223523Z-baseline`.
2. **Given** the five runs that name the former baseline, **When** their checks run, **Then** they pass as before, with the former baseline as their baseline.
3. **Given** a run made after the replacement, **When** it names a baseline, **Then** it names the new one.

---

### User Story 3 - The new baseline is judged and the result is reported (Priority: P3)

With the owner's go-ahead for the judging, the operator judges the new baseline with `judge-001` and `calibration-001`, on GitHub Actions, within 2.00 US dollars. The report gives TPR and TNR of each criterion on the calibration set, with the note, and the judge's share of correct answers when its rule allows.

**Why this priority**: It is the second half of the owner's request. It needs the first two stories and money.

**Independent Test**: The judging is recorded beside the new baseline run, passes its check, is complete, has 400 items judged, and spent no more than 2.00. The report prints the rates, the note, and for each criterion either its figures or one line that says why it is withheld.

**Acceptance Scenarios**:

1. **Given** the owner's go-ahead, **When** the operator starts the judging, **Then** one judging is made: the run that the line `- Baseline run:` names, `calibration-001`, `judge-001`, the budget 2.00.
2. **Given** the judging, **When** the report is printed, **Then** the figure of *correct* is printed when TPR and TNR of *correct* in this judging are both at least 0.90, and is withheld with the reason otherwise; the same rule decides for *grounded*.
3. **Given** the first judging of the former baseline (TPR of *grounded* 45 of 100), **When** this report is printed, **Then** the figure of *grounded* is expected to be withheld again, and the report says so with the rate. The rule decides on the rates of this judging, not on the expectation. Nothing is tuned (FR-014).

---

### User Story 4 - The public texts say what was measured (Priority: P4)

The README, `evals/README.md` and `PROJECT.md` say what the new baseline is, how it was made and judged, and what was found, with every number copied from the output of the commands.

**Why this priority**: The study's claim is that each number can be traced and repeated (constitution, "Public texts"). It comes last because it needs the numbers.

**Independent Test**: Every number about the new baseline in those texts equals the one printed by `run report` or `judge report`.

**Acceptance Scenarios**:

1. **Given** the recorded run and judging, **When** the texts are written, **Then** each number equals the output of the report, and every place that prints TPR, TNR or a judge figure carries the calibration note.

### Edge Cases

- The new run is incomplete (stopped at its budget): it is recorded, not compared, not accepted; the owner is told before another attempt.
- The new run is complete but has another count of `no_answer` than `exp-k10` (22 of 200) or than the former baseline (33 of 200). The repeat run of experiment 1 showed that 20 of 200 questions change status between two runs of one config. A different count is reported, and is not a defect.
- The lists of the new run differ from those of `exp-k10` for some question. It is reported with the question; it is not a failure of this spec. The recorded similarities show whether a question vector differed.
- The owner does not accept the new run as the baseline: the line is not changed, the judging is not started, and the new run stays in the registry as a plain run.
- The judging stops at its budget, or an item or answer ends as `error`, `timeout` or `call_limit`: the judging is incomplete, recorded, and never reported. A further judging needs the owner's go-ahead.
- In this judging TPR or TNR of *correct* falls below 0.90 (the judge is not repeatable word for word, and the first judging gave TNR 95 of 100): the figure of *correct* is withheld, the owner is told, and nothing is judged again to reach the threshold. The next experiment then has no reportable baseline figure of *correct*, and the owner decides what follows.
- The judge's rates differ from those of the first judging: both stand; each belongs to its judging.
- A question with the status `no_answer` gets no verdict and counts as 0 in `correct` (constitution, "Metric Definitions"), so the share of `correct` mixes "did not answer" with "answered wrongly". The report puts the count of `no_answer` next to it.
- The owner does not approve the amendment: nothing in this spec is made.

## Requirements *(mandatory)*

### Functional Requirements

**Approval and the replacement rule**

- **FR-001**: Nothing of the following MUST be made before the owner approves this spec, with the amendment of the constitution and the changes to `PROJECT.md` that it lists; the day of the approval is recorded in the status line. Each paid step (FR-005, FR-012) needs the owner's go-ahead for that step, asked after the approval.
- **FR-002**: The new baseline run MUST satisfy the rule of the amendment (Principle VI as amended): complete; on the golden set; passing its run check; naming no experiment and no combination; its config differing from that of the former baseline run only in its name and `retrieval.top_k`, whose change the owner adopted on 2026-11-30 on the experiment run `20261130T004700Z-exp-k10`.

**The config and the run**

- **FR-003**: The pipeline config of the new baseline MUST be named `baseline-002` and MUST be `baseline-001` with two differences only: its name, and k (the number of passages passed to generation) of 10 in place of 5. The value 10 is not chosen as a starting point: the owner adopted it, and the runs behind it are cited under "Evidence".
- **FR-004**: The run MUST be of `baseline-002` on `golden-001` with the index `wixqa-001`, named `baseline-k10`, with the budget of 1.00 US dollar, and MUST name no baseline. The bound of a question and the largest request are those of the run of `exp-k10`, which has the same config apart from its name and recorded a bound of 0.00877476 US dollar; the plan confirms that the same bound is computed.
- **FR-005**: The run MUST be made on GitHub Actions, started by a person, with the provider key from the repository secret, under the conditions of the earlier paid runs (spec 004, FR-008; spec 009, FR-027), with the owner's go-ahead for that run. The request names the run and its config in `specs/010-baseline-k10-judged/runs.json`. The way of starting the former baseline run (`run:baseline`) MUST keep doing what it does today.
- **FR-006**: Every attempt, also one that failed or stopped at its budget, MUST stay in the registry or be listed with its outcome. A further attempt after a run that is not complete is started only after the owner is told.

**The replacement**

- **FR-007**: When the owner accepts the new run, the line of `PROJECT.md` that starts with `- Baseline run: ` MUST name it, in the form of spec 3, FR-026: `` - Baseline run: `<run id>`, accepted by the owner on <YYYY-MM-DD>. ``. A second line MUST name the former baseline, in this form: `` - Former baseline run: `<run id>`, accepted by the owner on <YYYY-MM-DD>, replaced on <YYYY-MM-DD>. ``, with the run `20261129T223523Z-baseline`, the day 2026-11-30 and the day of the replacement. `PROJECT.md` holds exactly one line of each form. No command writes either line; the owner approves the change in the pull request of this spec.
- **FR-008**: No file of a recorded run, no recorded comparison and no recorded decision MUST change. The experiment runs and the combination run keep the former baseline as their baseline and are compared only with it; their experiment documents stay valid against it. No decision cites a comparison between runs that have different baselines.
- **FR-009**: The checks of the specs 003 to 009 that read the line `- Baseline run:` to find the baseline of recorded runs MUST keep checking what they check today, the former baseline and its records, by reading the line `- Former baseline run:` instead. They are, at the commit of this spec: AC-034 of spec 003; AC-010, AC-011 and AC-013 of spec 004; AC-009 and AC-010 of spec 005; AC-008 and AC-009 of spec 006; AC-009 and AC-010 of spec 007; AC-010 and AC-011 of spec 008; AC-016, AC-017 and AC-018 of spec 009. The plan finds every other check and test that depends on the line. These changes to approved checks are approved with this spec. They change no requirement of those specs. *(Changed on 2026-12-04, issue #37, by the owner's decision of 2026-12-04, to be approved with its pull request: the same checks keep checking the former baseline and its records, but they find it in `evals/baseline.json`, as the baseline accepted on 2026-11-30, and no longer by reading the line `- Former baseline run:`; `python -m wixqa_rag baseline check` confirms that the file and the line agree. It was: "by reading the line `- Former baseline run:` instead".)*
- **FR-010**: The order MUST be: the new run is recorded; the owner accepts it (FR-007); the judging is made. The judging workflow judges the run that the line `- Baseline run:` names, so it judges the new baseline only after the replacement. *(Changed on 2026-12-04, issue #37, by the owner's decision of 2026-12-04, to be approved with its pull request: the judging workflow reads the run from `evals/baseline.json` and first runs `python -m wixqa_rag baseline check`, which refuses unless the file and the line `- Baseline run:` name the same run; so it still judges the run that the line names, and only after the replacement.)*

**The judging**

- **FR-011**: The new baseline MUST be judged once with the judge config `judge-001`, the calibration set `calibration-001` (named in the line `- Calibration set:` of `PROJECT.md`) and the threshold in `evals/calibration/threshold.json` (TPR 0.90, TNR 0.90), on GitHub Actions, with the owner's go-ahead for that judging, as in spec 009, FR-027. The budget is 2.00 US dollars, covering the run's answers and the calibration set together (spec 009, FR-017).
- **FR-012**: The calibration set MUST be judged again in this judging (Principle V; spec 009, FR-015). The estimate of the cost is in "Assumptions". The plan states the bound of the judging and the estimate of its cost, shows that the estimate fits the budget with a margin and how the stop at the budget keeps the spend within it when the bound does not, and checks, with source and day, that the largest request (ten passages as context) fits the input limit that the provider documents for the judge model. If the plan finds that it does not fit, it reports to the owner and does not start.
- **FR-013**: The former baseline MUST NOT be judged again. Its recorded judging is read as it is. No number of the two judgings is compared pairwise and no decision is taken on a difference between them: the pairwise comparison on `correct` does not exist (spec 009, FR-028), and the first spec that needs it adds it.
- **FR-014**: Nothing MUST be tuned. The judge config, the rubric, `calibration-001`, the threshold and the pipeline config stay as they are. A judging is not repeated to reach the threshold.

**What is reported and recorded**

- **FR-015**: For the new baseline run the report MUST give, from the records: the retrieval metrics of `run report` (`all_found` and mean `share_found` of the generation and the retrieved list, in the three breakdowns, with denominators), the status counts, the cost and the latency; and from the judging: the cost of judging the answers and of judging the calibration set apart, TPR and TNR of each criterion with numerator and denominator, the note of spec 009, FR-012, and for each criterion either its figures (all, single-article and multi-article questions, with denominators) or one line that names the rate below 0.90. For the former baseline the same numbers are read from its records and printed next to them, at no cost.
- **FR-016**: Where the share of `correct` is printed, the count of `no_answer` of the run MUST be printed next to it. This changes the expected lines of one check of spec 009, the lines from `calibration threshold:` on of its AC-011 (amendment C); that change is approved with this spec. The verdict *grounded* is withheld whenever the rule of FR-011 says so: in the first judging its TPR was 45 of 100, below 0.90, and this spec says so explicitly and does nothing to change it.
- **FR-017**: `PROJECT.md`, the README and `evals/README.md` MUST record the new baseline run, its cost, its judging and its result, with the numbers of the commands, and carry the calibration note wherever TPR, TNR or a judge figure appears. The pull request names the run and, as `Compared-With`, the former baseline `20261129T223523Z-baseline`, the run that the README's results section compares it with (FR-020); the comparison carries no decision. It names each judging of the new run on a line `Judge-Run:`. *(Changed by amendment F, approved by the owner on 2026-12-04; it was: "The pull request names the run and, as `Compared-With`, none.")*
- **FR-018**: The comparison with `20261130T004700Z-exp-k10` (User Story 1, scenario 3) MUST be recorded as a report of whether the same config gives the same lists. It carries no decision rule.

**The results section of the README** (amendment D)

- **FR-020**: The section `## Results` of `README.md`, which `scripts/render_results.py` builds from the run registry and `evals/results-manifest.json`, MUST show the new run truthfully at every commit that holds it. Before the owner's acceptance it is shown as a run that waits for the owner's acceptance as the baseline; after it, the new run is shown as the baseline and `20261129T223523Z-baseline` as the former baseline. Every experiment run and the combination run MUST keep, in their row, the difference and the questions gained and lost against the baseline that their own `run.json` names, the same numbers as at commit `912ce14`, and never against the new run. The row of the new run MUST show its comparison with the former baseline, which carries no decision. The run named as the baseline in the manifest MUST be the run of the line `- Baseline run:` of `PROJECT.md`. Every commit that a task of this spec uses MUST keep `checks` green: the manifest entry of the new run is added with the README right after its record, before anything else is done with it.

**Not part of this feature**

- **FR-019**: Not part: the experiment on the generation model; any change of the judge, its rubric, the calibration set or the threshold; judging `exp-k10` or any other run; a held-out run; a new comparison of any recorded experiment with the new baseline; any change of a recorded run; a pairwise comparison on `correct`; a numeric quality target; a conclusion about the effect of k on answer quality.

### Key Entities *(include if feature involves data)*

- **New baseline run**: the run of `baseline-002` on `golden-001`, with no experiment.
- **Former baseline run**: `20261129T223523Z-baseline`, the reference of the recorded experiments.
- **Judging of the new baseline**: one judging beside the new run, with `judge-001` and `calibration-001`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The new baseline run is in the registry: 200 entries, none `not_asked`, no experiment, a config that differs from `baseline-001` only in its name and k = 10, and at most 1.00 US dollar spent.
- **SC-002**: `PROJECT.md` has one line `- Baseline run:` naming the new run and one line `- Former baseline run:` naming `20261129T223523Z-baseline`; the registry passes its check with no failed run; no file of the seven earlier runs differs from main at the commit of 2026-12-02; every check of the specs 003 to 009 that passed before still passes.
- **SC-003**: The judging of the new run is complete with 400 items judged, passes its check, and spent at most 2.00 US dollars; its report prints TPR and TNR of both criteria with denominators and the note, and prints or withholds each figure exactly as the threshold 0.90 requires.
- **SC-004**: Every number about the new baseline in `PROJECT.md`, the README and `evals/README.md` equals the output of the reports.
- **SC-005**: The constitution holds the amendment of version 2.2.0 with the text approved by the owner, and `PROJECT.md` records that amendment and has the changes listed here. *(Changed by amendment F, approved by the owner on 2026-12-04; it was: version 2.1.0.)* *(Changed by amendment G, approved by the owner on 2026-12-05; it was: "The constitution is at version 2.2.0 with the text approved by the owner, and `PROJECT.md` has the changes listed here.")*
- **SC-006**: In the section `## Results` of `README.md`, the five experiment and combination runs show the same differences and gained/lost as at `912ce14`; the new run is shown as waiting for acceptance or, after it, as the baseline next to the former baseline; `python scripts/render_results.py --check` passes on every head that a task uses.

This spec states no numeric quality target (Principle X).

## Acceptance Checks *(mandatory)*

Each check is one command and the result a reader can observe. Every check fails before the feature is implemented and passes once it is implemented, except AC-006 and AC-011, which check that recorded files and the former judging stay as they are, and AC-013, which the amendment made at the approval satisfies; their tests are shown failing on a state where what they check does not hold. The testing agent turns each check into an automated acceptance test before any implementation is written (constitution, "Development Workflow"). This section alone names commands; the sections above stay technology-agnostic. Exit codes and verdict lines are those of specs 1 to 3 and 9. In the commands, `N` is the current baseline of `evals/baseline.json`: `` N=$(jq -r '.baselines[] | select(.replaced == null) | .run' evals/baseline.json) `` *(changed on 2026-12-04 by the owner's decision of 2026-12-04, issue #37: it was the identifier read from the line `- Baseline run:` of `PROJECT.md`, `` N=$(sed -n 's/^- Baseline run: `\([^`]*\)`, accepted by the owner on [0-9]\{4\}-[0-9]\{2\}-[0-9]\{2\}\.$/\1/p' PROJECT.md) ``; `python -m wixqa_rag baseline check` confirms that the file and the line agree)*.

- **AC-001** (covers US1, FR-003, SC-001): `python -c "import json, sys; L = lambda n: json.load(open('evals/configs/' + n + '.json')); a, b = L('baseline-001'), L('baseline-002'); assert b['name'] == 'baseline-002' and b['retrieval']['top_k'] == 10; [d.pop('name') for d in (a, b)]; [d['retrieval'].pop('top_k') for d in (a, b)]; sys.exit(0 if a == b else 1)"` → exit code 0
- **AC-002** (covers US1, FR-004, FR-005, SC-001; spends at most 1 US dollar; made once, not repeated by a test suite): `python -m wixqa_rag run make --config evals/configs/baseline-002.json --set golden-001 --name baseline-k10` → exit code 0; the output contains `question set: golden-001 (golden)`, `questions: 200`, `index: wixqa-001`, `audit outcome: passed`, a line that starts with `status, all questions: 200 questions,`, a line `spent_usd:` not above `1.00000000`, `record check: passed` and `run make: done`, and no line that starts with `baseline:` or `changed parameter:`
- **AC-003** (covers US1, FR-002, FR-004, SC-001; spends nothing): `N=…; test "$N" != 20261129T223523Z-baseline && python -m wixqa_rag run check && python -m wixqa_rag run check --run "$N" && python -m wixqa_rag run report --run "$N"` → exit code 0; the check of the registry prints `failed runs: 0`, `runs on held-out sets: 0` and `run check: passed`; the check of the run prints `question set: golden-001 (golden)` and `questions: 200` and no line that starts with `baseline:` or `incomplete run:`; `run.json` of the run names the pipeline config `baseline-002`, k = 10, the index `wixqa-001`, `config.experiment` is `null`, `config` has no key `combination`, and it states that the code did not differ from its commit; no entry of `results.jsonl` has the status `not_asked`; `spent_usd` is not above the budget 1.00
- **AC-004** (covers US1, FR-018; spends nothing): `N=…; python -m wixqa_rag run compare --first 20261130T004700Z-exp-k10 --second "$N"` → exit code 0; the output prints `compared:`, `left out:`, `gained:` and `lost:` with their identifiers, and `run compare: done`; the numbers stand in `evals/README.md`
- **AC-005** (covers US2, FR-007, SC-002): `` N=…; F=$(jq -r '.baselines[] | select(.accepted == "2026-11-30") | .run' evals/baseline.json) && test "$F" = 20261129T223523Z-baseline && test -n "$N" && test "$N" != "$F" && python -m wixqa_rag baseline check `` → exit code 0; `baseline check` ends with `baseline check: passed`, so `PROJECT.md` holds exactly one line of each form of FR-007, naming the same runs and days as `evals/baseline.json` *(changed on 2026-12-04 by the owner's decision of 2026-12-04, issue #37; it was: `` N=…; F=$(sed -n 's/^- Former baseline run: `\([^`]*\)`, accepted by the owner on 2026-11-30, replaced on [0-9]\{4\}-[0-9]\{2\}-[0-9]\{2\}\.$/\1/p' PROJECT.md) && test "$F" = 20261129T223523Z-baseline && test -n "$N" && test "$N" != "$F" && test "$(grep -c '^- Baseline run: ' PROJECT.md)" = 1 && test "$(grep -c '^- Former baseline run: ' PROJECT.md)" = 1 ``; FR-007 does not change)*
- **AC-006** (covers US2, FR-008, SC-002; needs the history up to commit `7fde34f`): `test -z "$(git diff --name-status 7fde34f HEAD -- evals/runs | grep -v '^A')"` → exit code 0: under `evals/runs/`, files were added and none was changed or removed
- **AC-007** (covers US2, FR-009, SC-002): `python -m pytest -m "not real_data and not paid"` → exit code 0 with no test failed; the tests of the checks listed in FR-009 read `- Former baseline run:` and so keep passing; the same tests marked `real_data` and `judging` pass in the scope `full` of the workflow, which needs no provider key for them *(Changed on 2026-12-04, issue #37: the tests of the checks listed in FR-009 now find the former baseline in `evals/baseline.json` and no longer read the line `- Former baseline run:`.)*
- **AC-008** (covers US1, US3, FR-005, FR-011): `LABEL=run:baseline-k10 BRANCH=010-baseline-k10-judged bash .github/scripts/read-run-request.sh` and then the same with `LABEL=run:judge-001` → both exit with code 0; the first prints the config `evals/configs/baseline-002.json`, the name `baseline-k10` and no baseline; the second prints the kind `judging`, the judge config `evals/judges/judge-001.json`, and no config of a run; with `LABEL=run:baseline` the request is the one it is today
- **AC-009** (covers US3, FR-011, FR-012, SC-003; spends at most 2.00 US dollars; made once): `N=…; C=$(sed -n 's/^- Calibration set: `\([^`]*\)`.*$/\1/p' PROJECT.md) && python -m wixqa_rag judge make --run "$N" --calibration-set "$C" --judge-config evals/judges/judge-001.json --name judge-001 && python -m wixqa_rag judge check --run "$N"` → exit code 0; the output contains `items judged: 400`, `judging complete: yes`, a line `spent_usd:` not above 2.00, `judge make: done` and `judge check: passed`; `ls evals/runs/"$N"/judgings` names one judging
- **AC-010** (covers US3, FR-013, FR-014, FR-015, FR-016, SC-003; spends nothing): `N=…; python -m wixqa_rag judge report --run "$N" --judging "$(ls evals/runs/"$N"/judgings)"` → exit code 0; the report prints `calibration set: calibration-001`, `calibration threshold: TPR 0.9000, TNR 0.9000`, the lines `correct, all items: TPR` and `grounded, all items: TPR` with denominators of 100, the calibration note, and for each criterion either its three figure lines with denominators or one line `<criterion>: withheld:` that names a rate below 0.9000; a criterion is printed exactly when both its rates are at least 0.9000; the figure of *correct* is followed by the count of `no_answer` of the run
- **AC-011** (covers US3, FR-013; spends nothing): `python -m wixqa_rag judge check --run 20261129T223523Z-baseline && test "$(ls evals/runs/20261129T223523Z-baseline/judgings | tr '\n' ' ')" = "20261201T161935Z-judge-001 20261203T165018Z-judge-001 "` → exit code 0: the former baseline has exactly its two recorded judgings, `20261201T161935Z-judge-001` and the second judging `20261203T165018Z-judge-001` of 2026-12-03 ("Recorded events"), both pass their check, and no other judging is added *(changed by amendment E, approved by the owner on 2026-12-03; it was: `test "$(ls evals/runs/20261129T223523Z-baseline/judgings)" = 20261201T161935Z-judge-001`, the former baseline has its one recorded judging and no other)*
- **AC-012** (covers US4, FR-015, FR-017, SC-004): the commands of AC-003 and AC-010 → exit code 0; in `evals/README.md` and `PROJECT.md`, the status counts, `all_found` and mean `share_found` of the generation list in the three breakdowns, the cost of answering, the cost of judging the answers and the calibration set, TPR and TNR of each criterion and each printed or withheld figure are those of the two reports, and the calibration note stands wherever TPR, TNR or a figure appears
- **AC-013** (covers SC-005, FR-001): `grep -q 'Replacing the baseline' .specify/memory/constitution.md && grep -q 'the amendment to version 2.2.0, approved by the owner' PROJECT.md` → exit code 0; it fails until the owner approves the amendment and it is made *(changed by amendment G, approved by the owner on 2026-12-05; it was: `grep -q 'Version\*\*: 2.2.0' .specify/memory/constitution.md && grep -q 'Replacing the baseline' .specify/memory/constitution.md && grep -q 'version 2.2.0' PROJECT.md`, which fails once the constitution is at a later version)* *(changed by amendment F, approved by the owner on 2026-12-04; it was: `grep -q 'Version\*\*: 2.1.0' .specify/memory/constitution.md && grep -q 'Replacing the baseline' .specify/memory/constitution.md && grep -q 'version 2.1.0' PROJECT.md`)*

- **AC-014** (covers US1, US2, US4, FR-020, SC-006; spends nothing): `python scripts/render_results.py --check` → exit code 0 and the line `README.md Results section is up to date`; `evals/results-manifest.json` names as `baseline` the current baseline of `evals/baseline.json` *(changed on 2026-12-04, issue #37; it was: "the run of the line `- Baseline run:` of `PROJECT.md`")*; in the section `## Results` of `README.md`, the row of each of the five runs `20261130T004700Z-exp-k10`, `20261130T085525Z-exp-title`, `20261130T093313Z-exp-hybrid`, `20261130T080441Z-exp-rerank-n50` and `20261130T162118Z-exp-combination` names `20261129T223523Z-baseline` as the run it is compared with, and its difference and its questions gained / lost are those of the same row at `912ce14`; when the registry holds the new run, its row names `20261129T223523Z-baseline` as the run it is compared with and carries no decision, and it is labelled as waiting for the owner's acceptance while the current baseline is `20261129T223523Z-baseline`, and as the baseline once it is the new run *(changed on 2026-12-04, issue #37; it was: "while the line `- Baseline run:` names `20261129T223523Z-baseline`, and as the baseline once it names the new run")*, with the row of `20261129T223523Z-baseline` labelled as the former baseline

## Evidence *(mandatory)*

| Decision or numeric target in this spec | Justified by run | Compared with run |
|---|---|---|
| FR-003: k = 10 in the pipeline of the new baseline | `20261130T004700Z-exp-k10` (adopted by the owner on 2026-11-30: 23 gained, 0 lost on `all_found`) | `20261129T223523Z-baseline`, read next to the repeat run `20261130T003933Z-baseline-repeat` (0 gained, 0 lost) |
| FR-003: every other parameter equal to `baseline-001` | chosen as a starting point, no run | none |
| FR-004, FR-011: budgets of 1.00 and 2.00 US dollars | the owner's decisions of 2026-11-29 and 2026-11-30, no run | none |
| FR-011: the judge `judge-001`, the calibration set `calibration-001`, the threshold 0.90 | the owner's decisions of 2026-11-30 and 2026-12-02, after the judging `20261201T161935Z-judge-001` | none |

This spec states no numeric quality target (Principle X). The run and the judging recorded while it is implemented are named in the pull request, not here. This spec is not an experiment: it has no hypothesis and no decision rule, so it has no experiment document.

## Changes to the constitution and to PROJECT.md

Approved by the owner on 2026-12-02 with this spec. The changes marked as taking effect on approval are made in the pull request of this spec; the changes that the table ties to the owner's acceptance of the new baseline run (P1, P2 and P4) are made after that acceptance.

**Constitution, amendment to version 2.2.0** (MINOR; the owner confirmed it on 2026-12-02 as version 2.1.0, see "Clarifications", choice 6; numbered 2.2.0 by amendment F, approved by the owner on 2026-12-04; the heading was: "Constitution, amendment to version 2.1.0"). Reason: the owner wants the next experiment to start from a pipeline that has the adopted change k = 10 (2026-12-02), which Principle VI as written does not allow.

| # | Place | Now | After |
|---|---|---|---|
| C1 | Principle VI, second paragraph, last sentence | "A change that an experiment adopts does not become the starting point of later experiments (owner's decision of 2026-11-30)." | "A change that an experiment adopts does not become the starting point of later experiments (owner's decision of 2026-11-30), except by a replacement of the baseline under the next paragraph." |
| C2 | Principle VI, a new paragraph after it | none | "**Replacing the baseline.** Only the owner replaces the baseline, by a spec that the owner approves; the replacement takes effect when the owner accepts the new baseline run in `PROJECT.md`. The new baseline run MUST be a complete run (Principle VII) on the golden set that passes its run check and names no experiment and no combination. Its config MUST differ from the config of the former baseline run only in its name and in parameters whose change the owner has adopted by a decision that cites the experiment run that measured it against the former baseline (Principle X). The former baseline run, every other recorded run and every recorded comparison stay as they are. An experiment run or a combination run keeps the baseline that it names, is compared only with that run, and its decision stands against it. A run made after the replacement names the new baseline, and no decision cites a comparison between runs that have different baselines. `PROJECT.md` names the new baseline and the former baseline." |
| C3 | Principle X, third bullet | "The configuration that produces the baseline is a starting point. It is recorded as chosen, not as found." | "The configuration that produces the baseline is a starting point. It is recorded as chosen, not as found; the changes of a baseline that replaced a former baseline are recorded with the runs that justified them." |
| C4 | Version line | `2.0.1`, Last Amended 2026-12-02 | `2.2.0`, Last Amended 2026-12-04, the day the amendment was made in the file after version 2.1.0 of `main` *(changed by amendment F, approved by the owner on 2026-12-04; it was: `2.1.0`, Last Amended on the day of the owner's approval)* |

Comparability: the amendment changes no metric definition and no part of the run record format. Every recorded run and every recorded comparison stays valid against the baseline that it names.

**`PROJECT.md`**:

| # | Place | After |
|---|---|---|
| P1 | "Decided", the line "Reference of the experiments" | Adds at its end: "Replacement of the baseline (owner's decision of 2026-12-02, spec `specs/010-baseline-k10-judged`): the owner replaces the baseline by a run of `baseline-001` with the adopted change k = 10, config `baseline-002`, so that the next experiment, the generation model, starts from it. The experiments of 2026-11-30 stay compared with the former baseline." |
| P2 | "Decided", the line `- Baseline run:` | Names the new run, with the day of the owner's acceptance, and is followed by `` - Former baseline run: `20261129T223523Z-baseline`, accepted by the owner on 2026-11-30, replaced on <day>. `` |
| P3 | "Decided", the constitution line | Adds: "version 2.2.0; the amendment of <day> adds the replacement of the baseline." *(Changed by amendment F, approved by the owner on 2026-12-04; it was: "version 2.1.0; …".)* |
| P4 | "Decided", the line "Cost of the baseline run" | Reads "Cost of the former baseline run"; a line follows with the cost of the new baseline run and of its judging, copied from their records. |
| P5 | "Spec order", row 5b, after the list of experiment candidates | Adds: "First in row 5b (owner's decision of 2026-12-02): the new baseline with k = 10, judged (`specs/010-baseline-k10-judged`); then the experiment on the generation model, compared with it." |
| P6 | "Glossary", *Baseline* | "The complete run on the golden set that passes its check and that the owner has accepted as the reference of the experiments: first the run of `baseline-001`, and after a replacement under Principle VI the run named in the line `- Baseline run:`; the reference point for thresholds." |
| P7 | "Glossary", new entry | "**Former baseline** — a baseline run that the owner replaced; the reference of the experiments that were measured against it." |

## Assumptions

- The cost is an estimate, not a measurement. The run: about 0.065 US dollar, the recorded cost of `20261130T004700Z-exp-k10`, which has the same config. The judging, from the recorded judging of the former baseline (0.475033 for 167 answered questions at five passages, 0.524968 for the 400 items): the calibration set again costs about 0.53; the answers cost about 0.7 to 0.8, because the context of the *grounded* request is about 1.6 to 2 times longer with ten passages (its input was 282,949 tokens for 167 answers at five) and about 178 answers are expected (178 in `exp-k10`; the count changes between runs). Together about 1.2 to 1.4 US dollars of the budget 2.00. The plan confirms it with the bound.
- The judge is not repeatable word for word, so a second judging of the calibration set can give other rates. Principle V therefore requires the set to be judged in every judging.
- The calibration set is easier than real answers: its rates are likely too high, TPR of *correct* is measured only on answers identical to the gold answer, and a known label can itself be wrong (spec 009, FR-012). A report or text by a person or an agent says so in its own words.
- The paid steps and the build use the commands of specs 003 and 009 as they are; the agents' workspaces cannot reach `api.openai.com` or `huggingface.co`, so both run on GitHub Actions.
- A different `no_answer` count between the former and the new baseline is partly the effect of k and partly the difference between two runs of one config; this spec does not separate them (FR-019).
- The next spec, the experiment on the generation model, will need to check how the parameters of a config that changes the model are counted, since a model also has a price entry in the config; this is for that spec, not this one.
- Open decision 5 of `PROJECT.md` is not touched.

# Feature Specification: The answers of the baseline and of the former baseline k20 judged on *correct*

**Feature Branch**: `022-judge-correct-j-vs-k20`

**Created**: 2026-12-16

**Status**: Approved by the owner: the choice of *correct* alone and the go-ahead for the two paid judgings on 2026-12-16 (in chat, in Russian, with the recommended answers of the open choices), the amendment of the constitution to version 2.4.0 on 2026-12-17. Made in this pull request: FR-002 to FR-012 (`judge-002`, a judging of the criteria of its config, `budget_usd` of a judging entry), both judgings, the amendment and P1 to P4. The command `judge compare` of FR-013 to FR-018 is not made yet; the comparison in "Results" is computed from the records.

**Input**: The owner's decisions of 2026-12-16, given in chat (in Russian; recorded here in English under "Clarifications", "Decisions of the owner of 2026-12-16"): judge the quality of the answers, not only the retrieval, of two recorded runs on `golden-001`, from their saved answers only, with no new run of retrieval or generation: the current baseline J, `20261216T125736Z-baseline-large`, and the former baseline k20, `20261215T142345Z-baseline-k20`. Judge only the criterion *correct*, then compare the two runs question by question: which questions became better or worse, with special attention to the answers "I don't know" (status `no_answer`). The comparison is a report and not a decision.

## Clarifications

### Decisions of the owner of 2026-12-16

Given in chat on 2026-12-16. They are the frame of this spec; the spec does not reopen them.

1. **What is judged.** The saved answers of the two runs on `golden-001` (200 questions each), with no new run of retrieval or generation. J has better retrieval on multi-article questions than k20 and more answers `no_answer` (20 against 17); the question is whether J's better retrieval pays off in its answers.
2. **Only *correct*, not *grounded*.** The owner chose a judging of *correct* alone over a full judging with `judge-001`, for three reasons:
   - A full judging with `judge-001` is estimated at about 1.9 US dollars for k20 and about 2.05 for J, about 4 in all (estimate, no run): scaled from the judging `20261204T085229Z-judge-001` of the run `20261203T154719Z-baseline-k10`, which spent 1.274561 US dollars (0.750153 on the answers, 0.524408 on the calibration set), because the contexts of k20 and J are about 2.0 and 2.3 times as long in characters as those of the k10 run, and *grounded* reads the context.
   - The judging of J would then likely stop at the budget of one judging, 2.00 US dollars, and be incomplete; an incomplete judging is never reported (Principle IX).
   - *grounded* failed the owner's calibration threshold in every judging so far (TPR 45, 42 and 43 of 100; "Evidence"), so its figure would be withheld anyway, while *correct* passed (TPR 100 of 100, TNR 95 of 100, in each of the three).

   The judging of *correct* alone is estimated at about 0.35 US dollar per judging and about 0.7 for both, including the calibration of each on the *correct* items of `calibration-001`; the owner's request put it at about 0.9 for both (estimates, no run; "Assumptions").
3. **One criterion needs support in the code and a judge config of its own.** Today a judge config, a calibration and a judging require both criteria. The judge model stays that of `judge-001`, `gpt-6.1-terra` (PROJECT.md, "Decided"); no other model is introduced. The calibration on the *correct* items of `calibration-001` stays part of every judging (invariant 5), and the report states TPR and TNR with the warning that they are likely too high.
4. **Budget.** Each judging at most 2.00 US dollars (the owner's decision of 2026-11-30, unchanged); for this comparison at most 2.00 US dollars for both judgings together, chosen as a starting point from the owner's request, no run.
5. **Where the judgings run.** On GitHub Actions through the existing mechanism: entries of the kind `judging` in `specs/022-judge-correct-j-vs-k20/runs.json` and labels `run:<name>` on this spec's pull request, each only after the owner's yes to that label.
6. **A report, not a decision.** No baseline changes. No file of a recorded run, `evals/baseline.json`, the golden set or the dataset changes. The pairs of outcomes are reported for all questions, single-article and multi-article questions (invariant 8, Principle VIII), with `no_answer` as a category of its own. No numeric quality target (Principle X).

### Choices of this spec, to be confirmed by the owner with the approval

Each is the answer this spec recommends. The owner confirms or changes each with the approval.

1. **A new judge config `judge-002`, not an option of `judge make`.** `judge-002` is `judge-001` with its name and without the rubric of *grounded*: the same model, layout, rubric of *correct* (byte for byte), reply format, request, limits, concurrency and prices. The criteria a judging judges are then those its config holds, and the config is copied into the record of the judging, so the record alone says what was judged. An option of `judge make` that skips a criterion was weighed and set aside: two judgings with the same config name would then judge different things, and the guard of `judge make` against a second judging of a run with a config of the same name (issue #38) would block a later full judging with `judge-001`. With `judge-002` that later judging stays possible.
2. **The constitution is amended (Principle V), version 2.4.0.** Principle V says that every judging judges every item of the calibration set and that the report carries TPR and TNR of each criterion; a judging of *correct* alone breaks both. The amendment, under "Proposed amendment of the constitution", lets a judge config judge one criterion or both, and keeps the calibration of every criterion that is judged in every judging. Alternative, not recommended: no amendment, and each judging also judges the 200 *grounded* items of `calibration-001`, which keeps Principle V word for word but spends about 0.35 US dollar more per judging (about 1.4 for both; estimate, no run) on rates of a criterion that is not judged on the answers. The amendment is MINOR: it widens a rule and redefines no metric. If the owner reads the change of "every item" as a redefinition, the number is 3.0.0 and no other text changes. If another amendment reaches `main` first, the number moves to the next free one, as in spec 010, amendment F.
3. **A budget per judging in the request: 1.00 US dollar each.** Today a `judging` entry of `runs.json` has no budget, and `judge make` uses 2.00, so two judgings could together spend up to 4.00. A new optional field `budget_usd` of a `judging` entry, passed to `judge make --budget-usd`, makes the limit of 2.00 for both together hold by construction: 1.00 for each, about three times the estimate. Alternative, not recommended: no new field, and the second label is asked only when the spend of the first leaves room; that does not bound the second judging below 2.00.
4. **J first, then k20.** The label of J is asked first. The label of k20 is asked after the judging of J is recorded. If the figure of *correct* is withheld in the judging of J (TPR or TNR below 0.90), the owner is told before the label of k20 is asked, since the comparison would be withheld.
5. **Two entries, `judge-002-large` and `judge-002-k20`.** The first judges J, the current baseline. The second judges k20 and says `"other_than_baseline": true`, the owner's explicit choice to judge a run that is not the current baseline (issue #38).
6. **A free command for the comparison, `judge compare`.** It reads two recorded judgings, calls no model and writes nothing, so anyone can repeat the comparison from the repository. A one-off script was set aside: the study's claim is that every number can be re-run with a command of the repository.
7. **The list of changed questions shows retrieval and the judge's reasons.** For each question whose outcome differs between the two runs, the comparison lists, besides the two outcomes, `all_found` of the generation list in each run and the judge's reason in each run. This answers the owner's question whether better retrieval pays off, and it costs nothing.
8. **Where the result goes.** A section "Results" of this spec and a paragraph of `evals/README.md`, with every number copied from the output of the commands; `PROJECT.md` records the two judgings and their cost. The results table of `README.md`, which shows retrieval, stays as it is apart from statements that the judgings make false (FR-022).

## User Scenarios & Testing *(mandatory)*

The person who runs a command is the *operator*: the owner, an agent, or a reader of the repository.

**Words of this spec.**

- *J* is the run `20261216T125736Z-baseline-large`: the current baseline, the run of `baseline-005` (`text-embedding-3-large`, index `wixqa-003`, the fused int8 reranker, 20 passages, one per article), accepted by the owner with the day 2026-12-17 (spec 020).
- *k20* is the run `20261215T142345Z-baseline-k20`: a former baseline, the run of `baseline-003` (index `wixqa-001`, `top_k` 20), accepted on 2026-12-15 and replaced on 2026-12-16.
- A *judging*, a *verdict*, the *calibration set*, *TPR*, *TNR*, the *threshold* and the *note* are those of `specs/009-judge-and-calibration`.
- A *correct-only judging* is a judging whose judge config holds the rubric of *correct* alone.
- The *outcome* of a question in a judged run is `accept` or `reject` under *correct* when the question was answered, and its status otherwise (`no_answer`; in other runs also `error`, `timeout` or `call_limit`).
- A *pair* is the outcome of one question in k20 and in J, in this order.

**What exists today.**

- Both runs are complete, on `golden-001`, with 200 entries each; both pass their check. Neither has a judging.
- Retrieval, all_found of the generation list (`summary.json` of each run): k20 158 of 200 (single-article 132 of 159, multi-article 26 of 41); J 180 of 200 (single-article 151 of 159, multi-article 29 of 41).
- Status `no_answer`: k20 17 (single-article 10, multi-article 7); J 20 (single-article 14, multi-article 6). Measured from `results.jsonl` of the two runs on 2026-12-16: 9 questions are `no_answer` in both, 11 only in J, 8 only in k20; 172 are answered in both.
- The two runs differ in more than one parameter: the article selection, the fused int8 reranker and the embedding model with its index. Each was measured alone against the baseline of its day (specs 014, 015, 018), never against k20 alone. By Principle VI no decision cites a comparison of these two runs.
- Three judgings exist, all with `judge-001` and `calibration-001`: `20261201T161935Z-judge-001` and `20261203T165018Z-judge-001` of `20261129T223523Z-baseline`, and `20261204T085229Z-judge-001` of `20261203T154719Z-baseline-k10`. In each, *correct* passed the threshold and *grounded* did not.
- The judge config, the calibration, the judging, its check and its report each require the two criteria *correct* and *grounded* (`src/wixqa_rag/judgeconfig.py`, `calibration.py`, `judging.py`, `judgereport.py`). No command compares two judgings; the pairwise comparison on `correct` does not exist (spec 009, FR-028; spec 010, FR-013).

### User Story 1 - A judging of *correct* alone (Priority: P1)

The operator judges a run with a judge config that holds only the rubric of *correct*. The judging judges the run's answered questions and the *correct* items of the calibration set under *correct* only, passes its check, and its report gives TPR and TNR of *correct* with the note, the figure of *correct* when the threshold allows, and one line that says *grounded* was not judged.

**Why this priority**: Every other story needs it, and it can be built and tested on the example data at no cost.

**Independent Test**: On the example data with the stand-in judge and an example config of *correct* alone, `judge make` ends `done`, judges the 8 *correct* items of the 16 of the example calibration set and the 4 answered questions under *correct* only, sends no context in any request, and `judge check` and `judge report` pass and print as stated.

**Acceptance Scenarios**:

1. **Given** a judge config with the rubric of *correct* alone, **When** a run is judged with it, **Then** every item of the calibration set of the criterion *correct* is judged, no item of *grounded* is judged, and every answered question has a verdict under *correct* and none under *grounded*.
2. **Given** that judging, **When** its report is printed, **Then** it gives TPR and TNR of *correct* with numerators and denominators, the note, and the figure of *correct* or the line that withholds it; for *grounded* it prints one line that says it was not judged in this judging, and no rate and no figure.
3. **Given** the three recorded judgings with `judge-001`, **When** they are checked and reported after the change, **Then** the check passes and the report prints what it printed before, byte for byte.

---

### User Story 2 - The two runs are judged on *correct* (Priority: P2)

With the owner's go-ahead for each label, the operator judges J and then k20 with `judge-002` and `calibration-001`, on GitHub Actions, each within 1.00 US dollar and both within 2.00 together.

**Why this priority**: It is the measurement the owner asked for. It spends money and needs the first story.

**Independent Test**: Two judgings are recorded, one in the folder of each run, each complete, with 200 items judged and every answered question judged (180 for J, 183 for k20), each passing its check, each having spent at most 1.00 US dollar, together at most 2.00.

**Acceptance Scenarios**:

1. **Given** the approved spec and the owner's yes to the label `run:judge-002-large`, **When** the workflow runs, **Then** one judging of J is made with `judge-002`, `calibration-001` and the budget 1.00, and recorded on the branch.
2. **Given** the judging of J recorded and the owner's yes to the label `run:judge-002-k20`, **When** the workflow runs, **Then** one judging of k20 is made the same way, as a run that is not the current baseline.
3. **Given** a judging that stops at its budget or has an item or answer ending as `error`, `timeout` or `call_limit`, **When** it is recorded, **Then** it is incomplete, is never reported, and another attempt needs the owner's go-ahead.

---

### User Story 3 - The two runs compared question by question (Priority: P3)

The operator compares the two judgings with a free command. It prints the rates of *correct* of each judging with the note, the figure of *correct* of each run, the table of pairs for all, single-article and multi-article questions with `no_answer` as its own category, the questions gained and lost with their identifiers, the questions answered "I don't know" in only one run with the other run's verdict, and, for each question whose outcome changed, its retrieval and the judge's reasons.

**Why this priority**: It is the answer to the owner's question. It needs the two judgings.

**Independent Test**: On the example data, two example runs judged with the stand-in and the example config of *correct* alone are compared, and the command prints the values that the plan computes from the stand-in's verdicts; on the recorded judgings the numbers printed equal those in "Results" and in `evals/README.md`.

**Acceptance Scenarios**:

1. **Given** two complete judgings with the same judge config of two runs on the same version of the same question set, **When** they are compared, **Then** the counts of the pairs of each breakdown add up to its number of questions, and gained and lost are given with the identifiers of their questions.
2. **Given** a judging in which TPR or TNR of *correct* is below the threshold, **When** it is compared, **Then** every count that rests on verdicts is withheld with the reason, and only the table of statuses is printed.
3. **Given** two judgings with different judge configs, of runs on different question sets, or one that is incomplete, **When** they are compared, **Then** the command refuses with a reason that names the difference, and writes nothing.

---

### User Story 4 - The public texts say what was measured (Priority: P4)

The spec's "Results", `evals/README.md` and `PROJECT.md` say what was judged, how, at what cost and what was found, with every number copied from the output of the commands, the note wherever TPR, TNR or a judge figure appears, and the statement that the comparison carries no decision.

**Why this priority**: Every number can be traced and repeated (constitution, "Public texts"). It needs the numbers.

**Independent Test**: Every number about the two judgings and the comparison in those texts equals the one printed by `judge report`, `judge compare` or `run compare`.

**Acceptance Scenarios**:

1. **Given** the recorded judgings, **When** the texts are written, **Then** each number equals the output of a command, and each statement that the judgings make false is corrected.

### Edge Cases

- The figure of *correct* is withheld in one judging (TPR or TNR below 0.90; the earlier judgings gave TNR 95 of 100, close to the threshold): the comparison withholds every verdict count, the owner is told, and nothing is judged again to reach the threshold (FR-012).
- The judging of J stops at its budget of 1.00: it is recorded, incomplete and not reported; the owner decides whether to try again, within what is left of the 2.00 for both.
- The judge is not repeatable word for word: two judgings of the same answers of `20261129T223523Z-baseline` differed on *correct* for 5 of 167 questions; and two runs of one config differed in status for 20 of 200 questions (`20261130T003933Z-baseline-repeat`). A difference of a few questions between J and k20 may come from either. The report states both facts next to gained and lost.
- A question with the status `no_answer` gets no verdict and counts as 0 in `correct` (constitution, "Metric Definitions"); the table of pairs shows it as its own category, and the count of `no_answer` of each run stands next to its figure.
- An answer of a run whose hash differs from the one the judging recorded: the judging fails its check, and the comparison refuses it.
- The owner does not approve the amendment of the constitution and chooses the alternative of choice 2: each judging also judges the *grounded* items of the calibration set; the figure and the rates of *grounded* on the calibration set are then printed and nothing of *grounded* is judged on the answers. The spec is amended before the plan.
- The owner does not approve this spec: nothing of it is made.

## Requirements *(mandatory)*

### Functional Requirements

**Approval**

- **FR-001**: Nothing of the following MUST be made before the owner approves this spec, with the amendment of the constitution and the changes to `PROJECT.md` that it proposes; the day of the approval is recorded in the status line. Each paid judging (FR-011) needs the owner's go-ahead for its own label, asked after the approval.

**The judge config**

- **FR-002**: A judge config `judge-002` MUST be added that equals `judge-001` in everything but its name, `judge-002`, and the absence of the rubric of *grounded*. Its judge model is `gpt-6.1-terra`, which is not the generation model of J or of k20 (`gpt-6-luna`). `judge-001` stays as it is.
- **FR-003**: A judge config MUST be accepted when its rubric holds *correct*, *grounded*, or both; the criteria it holds are the criteria its judgings judge. A rubric with no criterion, or with a criterion other than these two, MUST be refused before anything is judged, with a reason that names the file and the field.

**A judging of one criterion**

- **FR-004**: A judging MUST judge only the criteria of its judge config: every item of the calibration set that belongs to one of those criteria, and every answered question of the run under each of those criteria. With `judge-002` and `calibration-001` that is the 200 items of *correct* (100 known-good, 100 known-bad) and every answered question under *correct*. No request of a judging that does not judge *grounded* holds the context of a run or of an item.
- **FR-005**: The bound of a judging and its stop at the budget MUST be computed over the requests that the judging makes. A judging of one criterion keeps every other rule of a judging of spec 009: the order of the units, the statuses, the limits, the record written once, the refusals.
- **FR-006**: The record of a judging MUST say which criteria it judged. Its check MUST confirm that the items judged are exactly the items of the calibration set of those criteria, and that every answered question has a verdict under each of those criteria and under no other.
- **FR-007**: The report of a judging MUST give, for each criterion it judged, what spec 009 gives today (TPR and TNR over all items, single-article and multi-article items and each kind, with numerators and denominators; the figure or the line that withholds it), the note, and next to the figure of *correct* the count of `no_answer` of the run (spec 010, FR-016). For a criterion it did not judge it MUST print one line that says the criterion was not judged in this judging, and no rate and no figure of it.
- **FR-008**: For a judging whose config holds both criteria nothing MUST change: `judge make`, `judge check` and `judge report` do what they do today, and on the three recorded judgings `judge check` passes and `judge report` prints byte for byte what it printed at commit `5baec06`.

**The two judgings**

- **FR-009**: `specs/022-judge-correct-j-vs-k20/runs.json` MUST ask for exactly two judgings: `judge-002-large`, of J, with the judge config `judge-002` and the budget 1.00; and `judge-002-k20`, of k20, with the judge config `judge-002`, the budget 1.00 and `"other_than_baseline": true`.
- **FR-010**: An entry of the kind `judging` MAY have a field `budget_usd`: a number above 0 and at most 2.00. The request step MUST refuse any other value before anything is installed, and MUST pass the value to `judge make --budget-usd`; an entry without the field gives the outputs of today and the budget of today, 2.00.
- **FR-011**: Each judging MUST be made on GitHub Actions by its label, with the provider key from the repository secret, as the judgings of specs 009 and 010, after the owner's yes to that label: J first, then k20 (choice 4). Each uses `calibration-001` and the threshold of `evals/calibration/threshold.json` (TPR 0.90, TNR 0.90). Each spends at most 1.00 US dollar, and both together at most 2.00. Each run is judged once with `judge-002`. Every attempt stays in the registry or is listed with its outcome; a further attempt needs the owner's go-ahead and fits what is left of the 2.00.
- **FR-012**: Nothing MUST be tuned. `judge-002`, its rubric, `calibration-001`, the threshold and the pipeline configs stay as they are, and a judging is not repeated to reach the threshold.

**The comparison**

- **FR-013**: A free command MUST compare two judgings on *correct*: the judging of a first run and the judging of a second run. It MUST refuse, with a reason that names the difference and writing nothing, when the two runs are not on the same version of the same question set, when either judging is incomplete or fails its check, when the two judgings have different judge configs or different calibration sets, or when either does not judge *correct*. It reads the records, calls no model and spends nothing.
- **FR-014**: It MUST print, for each judging, TPR and TNR of *correct* over all items with numerators and denominators, the threshold and the note. When TPR or TNR of *correct* of either judging is below the threshold, every count that rests on a verdict MUST be withheld with one line that names the judging and the rate; the table of statuses (answered or not, by status) is still printed.
- **FR-015**: It MUST print, for all questions, single-article and multi-article questions, each with its number of questions: the figure of *correct* of each run (accepted questions over all questions of the set) with its count of `no_answer`; and the table of pairs: the count of every combination of the outcome in the first run and the outcome in the second, `accept`, `reject` and each status of an unanswered question as categories of their own. The counts of a breakdown add up to its number of questions.
- **FR-016**: It MUST print `gained` and `lost` of *correct* as the constitution defines them (first run k20, second run J), each with the identifiers of its questions, in the three breakdowns; never their difference alone.
- **FR-017**: It MUST list the questions that are `no_answer` in exactly one of the two runs, each with the outcome in the other run, and give the count of the questions that are `no_answer` in both.
- **FR-018**: On request it MUST list every question whose outcome differs between the two runs: its identifier, its part, whether it is single-article or multi-article, its outcome in each run, `all_found` of the generation list in each run, and the judge's reason in each run where there is one.

**What is reported and recorded**

- **FR-019**: The report of this spec MUST give, from the records: for each judging, the output of its report (rates, note, figure of *correct* with its breakdowns and its count of `no_answer`, cost of judging the answers and of judging the calibration set apart, as totals and per question or per item); the output of the comparison of k20 and J; and, for context, gained and lost on `all_found` of the generation list from `run compare` of k20 and J. It MUST state that the comparison carries no decision, that the two runs differ in several parameters (Principle VI), and the two facts on repeatability of the edge cases.
- **FR-020**: The numbers MUST be written in the section "Results" of this spec and in `evals/README.md`, each copied from the output of a command, with the note wherever TPR, TNR or a judge figure appears.
- **FR-021**: No file of a recorded run, no recorded judging, `evals/baseline.json`, the golden set, the calibration set, the threshold, `judge-001` and the dataset MUST change. No baseline changes and no decision about the pipeline is taken.
- **FR-022**: `PROJECT.md`, `README.md` and `evals/README.md` MUST record the two judgings and their cost, and every statement in them that the judgings make false MUST be corrected (for example "It is not judged" of J and k20 in `PROJECT.md`, and the counts of judge configs and judgings in `README.md` and `evals/README.md`). The pull request names `Run: none`, since nothing it changes alters what the pipeline retrieves or answers, and each judging of this spec on a line `Judge-Run:`.

### Key Entities

- **Judge config**: a recorded file that names the judge model, the request, the limits, the prices and the rubric of each criterion it judges, one or two.
- **Judging**: the verdicts of one judge config on the answers of one run and on the items of the calibration set of the criteria it judges, with its cost, recorded once in the folder of the run.
- **Outcome**: for one question of one judged run, `accept` or `reject` under *correct*, or the status of an unanswered question.
- **Pair table**: for two judged runs on one question set, the count of each combination of outcomes, per breakdown.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Two complete judgings with `judge-002` are recorded, one of J and one of k20; each passes its check and spent at most 1.00 US dollar, and both together at most 2.00.
- **SC-002**: The comparison prints the rates of *correct* of both judgings with the note, the figure of *correct* of each run, the table of pairs in the three breakdowns with counts that add up to 200, 159 and 41, gained and lost with their questions, and the questions answered "I don't know" in only one run with the other run's outcome.
- **SC-003**: No recorded file changed; only files were added under `evals/runs/`.
- **SC-004**: Every check of the specs 001 to 021 that passed before this spec passes after it, and the three recorded judgings report what they reported before.
- **SC-005**: Every number about the judgings and the comparison in the public texts equals the output of a command.

This spec states no numeric quality target (Principle X): it reports, and the owner decides what follows.

## Acceptance Checks *(mandatory)*

Each check is one command and the result a reader can observe. Every check fails before the feature is implemented and passes once it is implemented, except AC-005 and AC-014, which guard what must not change and pass from the start; their tests are shown failing on a state where what they check does not hold. The testing agent turns each check into an automated acceptance test before any implementation is written. In the commands, `J=20261216T125736Z-baseline-large`, `K=20261215T142345Z-baseline-k20`, and "the build of spec 009" is the command of AC-001 of `specs/009-judge-and-calibration/spec.md` followed by the copy `cp -r tests/data/runs data/runs-judge` of its AC-004. The example judge config of *correct* alone, `tests/data/judges/harness-correct.json`, is `tests/data/judges/harness.json` without the rubric of *grounded*; the plan names any further test data, and the exact output lines are fixed by the plan's contracts.

- **AC-001** (covers US1, FR-002): `python -c "import json, sys; a, b = (json.load(open('evals/judges/' + n + '.json')) for n in ('judge-001', 'judge-002')); assert b['name'] == 'judge-002' and list(b['rubric']) == ['correct']; a.pop('name'); b.pop('name'); a['rubric'].pop('grounded'); sys.exit(0 if a == b else 1)"` → exit code 0
- **AC-002** (covers US1, FR-003): the build of spec 009, followed by `judge make` on `20261101T100000Z-example-a` with the stand-in, once with a judge config whose rubric is empty and once with one whose rubric holds a third criterion → each ends with exit code 2 and `judge make: refused`, with a reason that names the file and the field `rubric`; nothing is written
- **AC-003** (covers US1, FR-004, FR-005, FR-006, SC-004): the build of spec 009, followed by `env -u OPENAI_API_KEY python -m wixqa_rag judge make --run 20261101T100000Z-example-a --calibration-set example --calibration-dir data/calibration --judge-config tests/data/judges/harness-correct.json --name correct --stand-in tests/data/stand-in --data-dir tests/data/harness --sets-dir tests/data/sets --runs-dir data/runs-judge && python -m wixqa_rag judge check --run 20261101T100000Z-example-a --calibration-dir data/calibration --runs-dir data/runs-judge --sets-dir tests/data/sets --data-dir tests/data/harness` → exit code 0; the output contains `items: 8`, `items judged: 8`, `questions judged: 4`, `not_answered: 4`, `bound of the judging:` with the value the plan computes from the requests of *correct* alone, `judging complete: yes`, `record check: passed`, `judge make: done` and `judge check: passed`; the item entries of the judging are exactly the 8 items of *correct* of the example set; each question entry holds a verdict under *correct* and none under *grounded*; and, as the stand-in records its requests, no request holds the heading of a context
- **AC-004** (covers US1, FR-007): the commands of AC-003, followed by `python -m wixqa_rag judge report --run 20261101T100000Z-example-a --judging "$(ls data/runs-judge/20261101T100000Z-example-a/judgings)" --calibration-dir data/calibration --runs-dir data/runs-judge --sets-dir tests/data/sets --data-dir tests/data/harness --threshold tests/data/calibration/threshold-050.json` → exit code 0; the report contains `correct, all items: TPR 1.0000 (4 of 4), TNR 0.7500 (3 of 4)` and `correct, all questions: 3 of 8 (0.3750)` (the requests of *correct* are those of spec 009's AC-010 and AC-011, so the stand-in gives the same verdicts), the line of the count of `no_answer`, the calibration note, a line that says *grounded* was not judged in this judging, no other line that starts with `grounded`, and `judge report: done`
- **AC-005** (covers US1, FR-008, SC-004; needs the pinned dataset copy where the command reads it): for each of `20261129T223523Z-baseline` with `20261201T161935Z-judge-001` and with `20261203T165018Z-judge-001`, and `20261203T154719Z-baseline-k10` with `20261204T085229Z-judge-001`: `python -m wixqa_rag judge check --run <run>` and `python -m wixqa_rag judge report --run <run> --judging <judging>`, with and without `--per-item` → exit code 0; the check prints `judge check: passed`, and each report is byte for byte the output of the same command at commit `5baec06`, which the testing agent records as test data before any implementation
- **AC-006** (covers US2, FR-009, FR-010): `LABEL=run:judge-002-large BRANCH=022-judge-correct-j-vs-k20 bash .github/scripts/read-run-request.sh` and the same with `LABEL=run:judge-002-k20` → exit code 0 each; the outputs are `kind=judging`, the name, `judge_config=evals/judges/judge-002.json`, `budget_usd` with the value 1.00 in the form the plan fixes, and `artifact=judging-<name>`; `jq -e '[.runs[] | {name, run, judge_config, budget_usd, other: (.other_than_baseline // false)}] == [{"name": "judge-002-large", "run": "20261216T125736Z-baseline-large", "judge_config": "judge-002", "budget_usd": 1.00, "other": false}, {"name": "judge-002-k20", "run": "20261215T142345Z-baseline-k20", "judge_config": "judge-002", "budget_usd": 1.00, "other": true}]' specs/022-judge-correct-j-vs-k20/runs.json` → exit code 0
- **AC-007** (covers FR-010): the request step for a `judging` entry with `budget_usd` 0, -1, 2.01 or `"1.00"` → exit code 1 and no output, with a reason that names the field; for a `judging` entry without the field → the outputs of today, with no `budget_usd`; and the step of `.github/workflows/acceptance.yml` that types `judge make` passes `--budget-usd` with the output `budget_usd` when it is not empty, and no `--budget-usd` otherwise
- **AC-008** (covers US2, FR-011, SC-001; spends at most 1.00 US dollar; made once on GitHub Actions by the label `run:judge-002-large`, not repeated by a test suite): `python -m wixqa_rag judge make --run "$J" --calibration-set calibration-001 --judge-config evals/judges/judge-002.json --name judge-002-large --budget-usd 1.00 && python -m wixqa_rag judge check --run "$J"` → exit code 0; the output contains `items judged: 200`, `questions judged: 180`, `not_answered: 20`, `judging complete: yes`, a line `spent_usd:` not above 1.00, `judge make: done` and `judge check: passed`
- **AC-009** (covers US2, FR-011, SC-001; spends at most 1.00 US dollar; made once on GitHub Actions by the label `run:judge-002-k20`, not repeated by a test suite): `python -m wixqa_rag judge make --run "$K" --calibration-set calibration-001 --judge-config evals/judges/judge-002.json --name judge-002-k20 --budget-usd 1.00 --other-than-baseline && python -m wixqa_rag judge check --run "$K"` → exit code 0; the output contains `items judged: 200`, `questions judged: 183`, `not_answered: 17`, `judging complete: yes`, a line `spent_usd:` not above 1.00, `judge make: done` and `judge check: passed`
- **AC-010** (covers US2, FR-011, SC-001; after both judgings): `jq -s -e 'length == 2 and all(.[]; .budget_usd == 1 and .spent_usd <= 1) and (map(.spent_usd) | add) <= 2' evals/runs/"$J"/judgings/*-judge-002-large/judging.json evals/runs/"$K"/judgings/*-judge-002-k20/judging.json` → exit code 0
- **AC-011** (covers US3, FR-013, FR-014, FR-015, FR-016, FR-017, FR-018): the build of spec 009, then the example runs `20261101T100000Z-example-a` and `20261102T100000Z-example-b` each judged as in AC-003, then `python -m wixqa_rag judge compare --first 20261101T100000Z-example-a --first-judging <its judging> --second 20261102T100000Z-example-b --second-judging <its judging> --threshold tests/data/calibration/threshold-050.json --per-question` with the directories of AC-004 → exit code 0; the output gives TPR and TNR of *correct* of each judging, the calibration note, the figure of *correct* of each run with its count of `no_answer`, the table of pairs for all, single-article and multi-article questions with counts that add up to the number of questions of each, `gained` and `lost` with their questions, the questions without an answer in exactly one run, one line per question whose outcome differs, with the values that the plan computes from the stand-in's verdicts, and `judge compare: done`; nothing is written
- **AC-012** (covers US3, FR-013, FR-014): the command of AC-011 (a) with `--threshold tests/data/calibration/threshold-080.json` → exit code 0, a line that withholds the verdict counts and names the judging and its TNR 0.7500 below 0.8000, the table of statuses, no line of `gained` or `lost`; (b) with the second judging made with `tests/data/judges/harness.json`, (c) with a second run on another question set and its judging, from test data that the plan names (no example run on a held-out set can be judged), and (d) with the incomplete judging of spec 009's AC-008 → each exit code 2 and `judge compare: refused`, with a reason that names the two judge configs, the two question sets and the incomplete judging respectively; nothing is written
- **AC-013** (covers US3, US4, FR-015 to FR-020, SC-002, SC-005; spends nothing; after both judgings): `` python -m wixqa_rag judge compare --first "$K" --first-judging "$(basename evals/runs/"$K"/judgings/*-judge-002-k20)" --second "$J" --second-judging "$(basename evals/runs/"$J"/judgings/*-judge-002-large)" --per-question && python -m wixqa_rag judge report --run "$J" --judging "$(basename evals/runs/"$J"/judgings/*-judge-002-large)" && python -m wixqa_rag judge report --run "$K" --judging "$(basename evals/runs/"$K"/judgings/*-judge-002-k20)" && python -m wixqa_rag run compare --first "$K" --second "$J" `` → exit code 0; the comparison prints the table of pairs with counts that add up to 200, 159 and 41, the count 9 of questions `no_answer` in both runs, the 11 questions `no_answer` only in J and the 8 only in k20, each with the outcome in the other run; when the rates of both judgings reach the threshold it prints gained and lost with their questions, and otherwise the line that withholds them; every number printed stands with the same value in the section "Results" of this spec and in `evals/README.md`
- **AC-014** (covers FR-021, SC-003): `test -z "$(git diff --name-status 5baec06 HEAD -- evals/runs evals/golden evals/calibration evals/baseline.json evals/judges/judge-001.json dataset.json | grep -v '^A')"` → exit code 0: files were added and none was changed or removed
- **AC-015** (covers SC-004): `python -m pytest -m "not real_data and not paid"` → exit code 0 with no test failed
- **AC-016** (covers FR-001; after the owner's approval): `grep -q 'that belongs to a criterion its judge config judges' .specify/memory/constitution.md && grep -q 'specs/022-judge-correct-j-vs-k20' PROJECT.md` → exit code 0: the constitution holds the amended Principle V and `PROJECT.md` records the amendment with this spec

## Evidence *(mandatory)*

This spec takes no decision about the pipeline and states no numeric quality target. The choices it makes about the judging rest on these records:

| Decision or estimate in this spec | Justified by run or judging | Compared with |
|---|---|---|
| Judge *correct* alone: *grounded* fails the threshold, *correct* passes | Judgings `20261201T161935Z-judge-001` (*correct* TPR 100 of 100, TNR 95 of 100; *grounded* TPR 45 of 100, TNR 99 of 100), `20261203T165018Z-judge-001` (*correct* the same; *grounded* TPR 42 of 100, TNR 99 of 100), `20261204T085229Z-judge-001` (*correct* TPR 100 of 100, TNR 95 of 100; *grounded* TPR 43 of 100, TNR 99 of 100), counted from their `items.jsonl` on 2026-12-16 | the threshold 0.90 of `evals/calibration/threshold.json` |
| FR-002: `judge-002` keeps the model, the rubric of *correct* and every setting of `judge-001` | the owner's decisions of 2026-11-30 (judge model) and the three judgings above; no new run | none |
| Cost of a full judging with `judge-001`: about 1.9 (k20) and 2.05 (J) US dollars, estimate, no run | `20261204T085229Z-judge-001`: 1.274561 spent (0.750153 answers, 0.524408 calibration set); characters of the contexts of the answered questions, counted on 2026-12-16: k10 2,347,231, k20 4,869,280 (2.07 times), J 5,427,427 (2.31 times) | none |
| Cost of a judging of *correct* alone: about 0.35 per judging, about 0.7 for both (the owner's request: about 0.9), estimate, no run | `20261204T085229Z-judge-001`: the requests of *correct* cost 0.159244 for 178 answers and 0.178726 for the 200 items of *correct*, counted from `questions.jsonl` and `items.jsonl` on 2026-12-16 | none |
| FR-009, FR-011: 1.00 per judging, 2.00 for both | chosen as a starting point from the owner's request of 2026-12-16, no run | none |

The judgings recorded while this spec is implemented are named in the pull request on lines `Judge-Run:`, not here. This spec is not an experiment: it has no hypothesis and no decision rule, so it has no experiment document.

## Proposed amendment of the constitution

Made in the pull request of this spec only after the owner approves it. Version 2.3.0 to 2.4.0 (MINOR; choice 2), "Last Amended" the day of the approval.

| # | Place | Now | After |
|---|---|---|---|
| C1 | Principle V, first bullet | "Every judging of a run MUST also judge every item of that calibration set with the same judge config." | "Every judging of a run MUST also judge, with the same judge config, every item of that calibration set that belongs to a criterion its judge config judges." |
| C2 | Principle V, second bullet | "The rubric has two criteria, *correct* and *grounded*, each a verdict of its own." | "The rubric has two criteria, *correct* and *grounded*, each a verdict of its own. A judge config judges both criteria or one of them, and names the ones it judges; a criterion that a judging does not judge has no verdict, no rate and no score in that judging, and its report says that it was not judged." |
| C3 | Principle V, third bullet | "For every judging the report MUST carry TPR and TNR of each criterion on the calibration set." | "For every judging the report MUST carry TPR and TNR on the calibration set of each criterion it judges." |
| C4 | "Stack", the judge model | "Judge model of `judge-001`: OpenAI `gpt-6.1-terra` (owner's decision of 2026-11-30)." | "Judge model of `judge-001` and `judge-002`: OpenAI `gpt-6.1-terra` (owner's decision of 2026-11-30)." |

Reason: a judging of *correct* alone (this spec) keeps the calibration of every criterion that it reports, which is what Principle V protects, and does not spend on rates of a criterion that it does not judge. Comparability: no metric definition changes. Every recorded judging stays as it is and keeps its meaning; a figure of *correct* of a judging of *correct* alone is computed under the same definition as one of a judging of both criteria. Two judgings are compared only when they have the same judge config (FR-013).

## Changes to PROJECT.md

Made in the pull request of this spec: P1 to P4 with the amendment, after the owner's approval; P5 and P6 after the judgings are recorded.

| # | Place | After |
|---|---|---|
| P1 | "Measurement invariants", invariant 5 | "...the report carries TPR and TNR of each criterion it judges, ..." in place of "...of each criterion, ..." |
| P2 | "Decided", the line "Constitution" | Adds the amendment to version 2.4.0, approved by the owner on the day of the approval with spec `specs/022-judge-correct-j-vs-k20`: a judge config judges one criterion or both, and every judging calibrates every criterion it judges. |
| P3 | "Decided", the line "Verdicts" | Adds: "A judging may judge *correct* alone, with the judge config `judge-002`, which is `judge-001` without the rubric of *grounded* (owner's decision of 2026-12-16, spec `specs/022-judge-correct-j-vs-k20`)." |
| P4 | "Glossary", "Judging" | "one execution of the judge over the answers of one run and over the items of one calibration set of the criteria its judge config judges, ..." |
| P5 | "Decided", the lines of the cost of J and of k20 | "It is not judged" becomes the identifier, the cost and the rates of *correct* of its judging with `judge-002`, copied from its record and its report, with the note. |
| P6 | "Decided", the line of the cost of `20261203T154719Z-baseline-k10` | "Its judging is not made yet" becomes the identifier of its recorded judging `20261204T085229Z-judge-001` and its cost, 1.274561 US dollars, as its record states. Found while this spec was written; the line is wrong today. |

## Results

The two judgings are recorded on this branch: `20261216T231234Z-judge-002-large` of J (spent 0.339285 US dollar) and `20261216T232526Z-judge-002-k20` of k20 (spent 0.342071), 0.681356 together, both complete. The numbers below are computed from their records (`questions.jsonl`, `items.jsonl`) and from `evals/golden/golden-001.json` and each run's `results.jsonl`, until the command `judge compare` of FR-013 exists; that command must print the same values.

Calibration on the 200 items of *correct* of `calibration-001`: J TPR 1.0000 (100 of 100), TNR 0.9500 (95 of 100); k20 TPR 1.0000 (100 of 100), TNR 0.9400 (94 of 100). Both reach the threshold of 0.90. Note: the errors in the calibration set are made on purpose and are easier to find than the errors of real answers, so TPR and TNR are likely higher than on real answers.

| Breakdown | Questions | *correct*, k20 | *correct*, J | `no_answer`, k20 | `no_answer`, J | gained (J vs k20) | lost |
|---|---|---|---|---|---|---|---|
| all | 200 | 85 (0.425) | 75 (0.375) | 17 | 20 | 12 | 22 |
| single-article | 159 | 74 (0.465) | 67 (0.421) | 10 | 14 | 11 | 18 |
| multi-article | 41 | 11 (0.268) | 8 (0.195) | 7 | 6 | 1 | 4 |

Pairs over all 200 questions (k20 outcome / J outcome): accept/accept 63, accept/reject 20, accept/no_answer 2, reject/accept 10, reject/reject 79, reject/no_answer 9, no_answer/accept 2, no_answer/reject 6, no_answer/no_answer 9.

Answers "I don't know.": 9 questions in both runs; 11 only in J (k20 answered 2 of them correctly and 9 wrongly; `all_found` of J's generation list holds for 9 of the 11); 8 only in k20 (J answered 2 correctly, 6 wrongly).

For context, `all_found` of the generation list: k20 158 of 200, J 180 of 200. Among the questions whose gold articles all reached the generator: k20 accepted 78 of 158 (8 `no_answer`), J 70 of 180 (15 `no_answer`). Of the 22 questions lost by J, 19 have all gold articles in both runs' generation lists.

The comparison carries no decision. The two runs differ in several parameters (embedding model and index, article selection, fused reranker), so the difference is not attributed to one of them (Principle VI). An exact two-sided sign test on the 34 questions whose outcome differs (12 against 22) gives p = 0.12; the judge is not repeated, so the run-to-run variation of the verdicts is not measured.

## Assumptions

- The cost of a judging of *correct* alone is about 0.35 US dollar (estimate, no run): about 0.0009 per answered question (the k10 judging's requests of *correct* cost 0.159244 for 178 answers; the answers of k20 and J are about 5 percent longer on average, 457.6 and 449.6 characters against 433.3, and a request of *correct* holds the question, the reference answer and the answer, never the context), so about 0.16 to 0.17 for the 180 or 183 answers, plus about 0.18 for the 200 items of *correct*, which do not depend on the run. About 0.7 for both; the owner's request put it at about 0.9, which this spec keeps as the upper figure.
- The bound of a judging of *correct* alone, by construction (every byte counted as a token, every reply at its output limit, three calls per request), exceeds 1.00 US dollar, as the bound of every earlier judging exceeded its budget (20.689314 for the k10 judging); the plan computes it, and the stop at the budget keeps the spend within 1.00.
- A request of *correct* is smaller than the requests of `judge-001` already accepted by the provider for these questions, since it holds no context; the plan confirms the input limit of the judge model with source and day.
- The workflow `acceptance.yml` reads a `judging` entry of `specs/<branch>/runs.json` and its run, with `other_than_baseline`, as it does since issue #38; the plan confirms it for this branch and adds the field `budget_usd` (choice 3) through the DevOps agent.
- `judge make` refuses a run that already has a complete judging with a judge config of the same name (issue #38). Neither J nor k20 has a judging, so neither is refused; a later full judging with `judge-001` of either stays possible.
- `golden-001` has 159 single-article and 41 multi-article questions (the run summaries of J and k20).

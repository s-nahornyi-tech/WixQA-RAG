# Feature Specification: Experiment 1, more passages (k = 10)

**Feature Branch**: `004-exp-more-passages`

**Created**: 2026-11-30

**Status**: Approved by the owner on 2026-11-30

**Input**: User description: "The first retrieval experiment of the owner's plan of 2026-11-30 (row 5a of "Spec order" in PROJECT.md): more passages. The one changed parameter is k, the number of passages retrieved for a question and passed to generation, from 5 to 10. Everything else equals the config `baseline-001`: a new pipeline config differs from it in k and in its name only. The run is made on `golden-001` with the budget of one run (1.00 US dollar), on GitHub, recorded as the baseline run was; check whether the existing workflow can make a run with another config, and require the change if it cannot. Acceptance: the run is complete, passes its check, is compared pairwise with the baseline run `20261129T223523Z-baseline` (`run compare`), and the result is recorded in the experiment document. The owner gave the go-ahead for the paid run on 2026-11-30. Keep it small: k is already a field of the config. Name every place where a larger k changes something: the bound of a question, the size of the largest request, the estimate of the cost from the baseline's token counts."

The experiment document of this feature is [experiment.md](experiment.md): the hypothesis, the one change, the baseline, what is measured, the decision rule and the runs. The owner approves it together with this spec.

## Clarifications

### Session 2026-11-30

- The owner approved on 2026-11-30 the amendment of the constitution to version 1.4.0 (answer "A"). Principle VI now states that the baseline run of every experiment is the run that `PROJECT.md` names, that an adopted change does not become the starting point of later experiments, and what a combination run is; the run record format and step 4 of the development workflow say the same. `TODO(REFERENCE_AFTER_ADOPTION)` is answered and removed. This experiment, one parameter against the baseline run, is allowed by version 1.3.0 and by version 1.4.0 alike; no requirement of this spec changes.
- Q: Does the decision rule require a margin beyond "gained is greater than lost"? → A: Yes (answer "B"). Owner's answer of 2026-11-30: the plain rule plus an exact two-sided sign test (McNemar's exact test) at the level 0.05, chosen as a starting point, no run, applied over all questions only; among the multi-article questions the rule requires that lost is not greater than gained, without the test. The test is stated exactly in section 5 of the experiment document, and the experiment template makes it the default rule of the experiments of row 5a (FR-016).
- Q: How large is the difference between two runs of the same config, against which the result of k = 10 is read? → A: It is measured (answer "B"). Owner's answer of 2026-11-30: the config `baseline-001` is run once more on `golden-001`, under the name `baseline-repeat`, made and recorded as the run of k = 10 is, about 0.037 US dollar. It is neither an experiment run, since no parameter differs, nor a baseline; it is compared pairwise with the baseline run, and its result is recorded in the experiment document as the measured difference between two runs of one config, before the decision on k = 10 (User Story 4, FR-019 to FR-021).

## User Scenarios & Testing *(mandatory)*

The person who runs a command is the *operator*: the owner, an agent, or a reader of the repository. The *baseline run* is the run that `PROJECT.md` names in its line `- Baseline run:`; today that is `20261129T223523Z-baseline`, the run of the config `baseline-001` on `golden-001`, accepted by the owner on 2026-11-30.

**What exists today.** The pipeline config already has the field k, and the command that makes a run accepts any whole k of 1 or more. The record of a run has a place for an experiment, which names the baseline run, the one parameter, its value in the baseline and its new value, and the check of a run record already verifies such an experiment against its baseline: the baseline exists, passes its own check, is complete and on the same question set, and the two configs differ in exactly the named parameter. What does not exist: the command that makes a run always records "no experiment", so no run can be recorded as an experiment run; and the workflow that makes paid runs on GitHub makes one run only, that of `baseline-001` under the name `baseline`. This feature adds those two things, makes the one experiment run, and records its result. Nothing in the pipeline changes.

### User Story 1 - Make a run that is recorded as an experiment on the baseline (Priority: P1)

The operator makes a run with a pipeline config and names a baseline run. Before anything is retrieved or any model is called, the command compares the config with the config recorded in the baseline run. When they differ in exactly one parameter, the run is made as any run is, and its record names the baseline run, the parameter, its value in the baseline and its value in this run. When they differ in no parameter or in more than one, or the baseline run cannot be used, the run is refused and nothing is spent or recorded.

**Why this priority**: Without it no run can be an experiment run (constitution, Principle VI), and every later experiment of row 5a needs it too.

**Independent Test**: On the example data with stand-ins, and no key: make a run with the example config (k = 3), then a run with a copy of it that has k = 4, naming the first run as its baseline. The second record names the baseline, `retrieval.top_k`, 3 and 4, and passes the check; the comparison of the two runs gives the numbers determined by hand from the example's table. Each way the request can be wrong is refused, and the registry holds no further record.

**Acceptance Scenarios**:

1. **Given** a complete baseline run that passes its check and a config that differs from its config in exactly one parameter, **When** the operator makes a run naming that baseline, **Then** the command prints the baseline and the changed parameter with both values before the first question, the run is made, and the record names the baseline run, the parameter, the baseline value and the new value.
2. **Given** a config that differs from the baseline's in two or more parameters, **When** the operator makes the run, **Then** it is refused before anything is retrieved, with a reason that names every parameter that differs, and nothing is recorded.
3. **Given** a config that differs from the baseline's in no parameter, **When** the operator makes the run, **Then** it is refused, with a reason that says so.
4. **Given** a named baseline that is not in the registry, does not pass its check, is incomplete, or is on another question set or another record of it, **When** the operator makes the run, **Then** it is refused, with a reason that names the baseline and what is wrong with it.
5. **Given** a question set that is a held-out set, **When** the operator makes a run naming a baseline, **Then** it is refused: an experiment run is made on the golden set.
6. **Given** a run that names no baseline, **When** the operator makes it, **Then** it is made exactly as before this feature, and its record names no experiment.

---

### User Story 2 - The experiment run of k = 10 on the golden set (Priority: P2)

With the owner's go-ahead of 2026-11-30, the operator makes the run of the config of this experiment on `golden-001`, naming the baseline run, on GitHub Actions, in the same way the baseline run was made: started by a person from the pull request of this spec, with the provider key from the repository secret, and with the record added to the branch. The config is `baseline-001` with k = 10 and another name.

**Why this priority**: It is the measurement the feature exists for. It comes second because it needs User Story 1, the workflow and money.

**Independent Test**: After the run, the record is in the registry: 200 entries, none with the status `not_asked`; it passes its check as an experiment run on the baseline run; it spent no more than 1 US dollar; and the registry as a whole passes its check.

**Acceptance Scenarios**:

1. **Given** the go-ahead and the branch of this spec, **When** the operator starts the experiment run on GitHub, **Then** exactly one run is made: the config of this experiment, on `golden-001`, with the index `wixqa-001`, the budget of 1.00 US dollar, and the baseline run that `PROJECT.md` names.
2. **Given** a run that ended complete, or stopped at its budget, **When** its record passes its check, **Then** the three files of the record are added to the branch in one commit, as for the baseline run; a run that stopped at its budget is recorded, is named incomplete, and is not compared.
3. **Given** the request to make the baseline run, **When** it is started as before, **Then** it does what it did before this feature.
4. **Given** a run that is not complete, **When** the operator wants to make it again, **Then** the owner is told before the next attempt is started, and the first record stays in the registry as it is.

---

### User Story 3 - The result and the decision are recorded in the experiment document (Priority: P3)

After the run, the experiment document records the identifier of the run, the pairwise comparison with the baseline run (gained and lost, each with its questions, and the questions left out, overall and among single-article and multi-article questions), both runs' retrieval numbers, status counts, cost and latency, side by side, and the verdict of the decision rule that was fixed before the run. The owner then records the decision.

**Why this priority**: The study's claim is that every decision can be traced to a run (constitution, Principle X). It comes last because it needs the run.

**Independent Test**: The run identifier in the experiment document is the run in the registry; the numbers of its comparison equal what the comparison command prints for the two runs; its cost and latency equal those of the two summaries.

**Acceptance Scenarios**:

1. **Given** a complete experiment run, **When** its result is recorded, **Then** the experiment document names the run and the baseline run, and every number in it is copied from the records or from the comparison.
2. **Given** the comparison, **When** the verdict is written, **Then** it follows the decision rule of the experiment document as approved, and says so when the difference between gained and lost is small enough to be chance.
3. **Given** the verdict, **When** the owner decides, **Then** the decision, its day and the two run identifiers stand in the experiment document, and the pull request names the run and the baseline run.

---

### User Story 4 - The difference between two runs of the same config is measured (Priority: P4)

With the owner's go-ahead of 2026-11-30, the operator makes one more run of `baseline-001` on `golden-001`, named `baseline-repeat`, in the same way as the experiment run. It names no baseline and changes nothing. Its pairwise comparison with the baseline run, and the differences of its status counts, cost and latency, show how much two runs of one config differ when nothing is changed. The experiment document records it before the owner decides on k = 10.

**Why this priority**: The decision rule bounds the chance that comes from the draw of questions, not the difference between two runs of one config, which no run has measured. It comes after User Story 3 in priority, and before the decision in time.

**Independent Test**: After the run, its record is in the registry, complete, passing its check, with no experiment, and its config is that of the baseline run; the comparison with the baseline run is carried out, and its numbers stand in the experiment document.

**Acceptance Scenarios**:

1. **Given** the go-ahead and the branch of this spec, **When** the operator starts the repeat run on GitHub, **Then** exactly one run of `baseline-001` on `golden-001` is made, with the budget of 1.00 US dollar, naming no baseline, and its record is added to the branch as the experiment run's is.
2. **Given** the repeat run, **When** it is compared with the baseline run, **Then** gained and lost are reported with their questions; with the same question vectors, both are expected to be 0, because the search is exact.
3. **Given** the comparison, **When** it is recorded, **Then** the experiment document gives gained and lost, the questions whose status differs between the two runs, the `no_answer` counts, the cost and the latency of both runs, and calls it the measured difference between two runs of one config.
4. **Given** the repeat run, **When** the registry is read, **Then** the baseline is still the run that `PROJECT.md` names, and the repeat run is not used as the baseline of an experiment.

### Edge Cases

- What happens when a question loses a gold article at k = 10 that it had at k = 5? With the same question vector, the exact search returns at k = 10 the five passages of k = 5 first, in the same order, so a question is not expected to lose an article. A question vector that differs between the two runs, because the provider does not return exactly the same embedding twice, can change the order. Such a question is reported as lost, as every lost question is; the recorded similarities of both runs show whether this was the cause.
- What happens when several of the ten passages come from one article? All ten are passed to generation, and the article is counted once by the metrics, as at k = 5.
- What happens when the longer request makes a question exceed its time limit of 60 seconds? It ends as `timeout`, as at k = 5, and is counted under that status, not as a retrieval miss.
- What happens when the answer is longer than at k = 5? The limit on output tokens stays 1,000; an answer cut off at it is counted, as at k = 5.
- What happens when the run stops at its budget? It is recorded as incomplete and is not compared (constitution, Principle III), and no decision is taken on it.
- What happens when the experiment run fails for a reason of the whole run, such as a rejected key? No record is written, as at the baseline.
- What happens when the baseline line of `PROJECT.md` names another run by the time the experiment run is made? The experiment run names the run that the line names when it starts; the experiment document records that run.
- What happens when the repeat run differs from the baseline run in many questions? The difference is recorded as measured; the decision rule stays as approved, and the owner reads the result of k = 10 against it.
- What happens when the operator names as baseline a run that is itself an experiment run? The command accepts it if it is complete, passes its check and differs from the config in one parameter, as the check of spec 2 does; this feature uses only the baseline run that `PROJECT.md` names.

## Requirements *(mandatory)*

### Functional Requirements

**The experiment config**

- **FR-001**: The pipeline config of this experiment MUST be named `exp-k10` and MUST be `baseline-001` with two differences only: its name, and k (the number of passages retrieved for one question, all of which are passed to generation) of 10 in place of 5 *(Changed on 2026-11-30 by spec 007, `specs/007-exp-reranker`, FR-005: k is the number of passages passed to generation; without a reranker, as in this experiment, it is also the number retrieved.)*. The value 10 is chosen as a starting point, no run (constitution, Principle X).

**A run that names its baseline**

- **FR-002**: The command that makes a run MUST accept the identifier of a baseline run. When it is given, the run is an *experiment run*: its record names the baseline run, the one parameter in which its config differs from the config of the baseline run, the value of that parameter in the baseline and its value in this run, in the place that the record format of spec 2 has for them. A parameter is what spec 2 calls a parameter: one leaf of the config of a run record, named by its dotted path.
- **FR-003**: The parameter and its two values MUST be found by the command, by comparing the config that the run will record with the config recorded in the baseline run, in the way the check of a run record compares them. The operator does not type them.
- **FR-004**: Before anything is retrieved and before any model is called, the command MUST refuse an experiment run, with a reason, and record nothing, when: the baseline is not in the registry the run is written to; the record of the baseline does not pass its check; the baseline is incomplete; the baseline is on another question set, or on another record of the same version; the question set of the run is not a golden set; or the two configs differ in no parameter, or in two or more. Every condition that does not hold and can be examined is named on a reason line of its own; a reason about the parameters names every parameter that differs. *(Changed on 2026-11-30 by spec 008, `specs/008-exp-combination`, FR-003 and FR-004: a config that differs from the baseline's in two or more parameters is refused unless every changed parameter has exactly one measuring run in the registry, in which case the run is made and recorded as a combination run.)*
- **FR-005**: Before the first question, the command MUST print the baseline run and the changed parameter with its two values. The result lines of a run that names no baseline MUST stay as they are.
- **FR-006**: A run that names no baseline MUST be made, recorded and reported exactly as before this feature. No change of this feature MUST change what the pipeline does with a question for any config: the same config, question set, index and stand-ins give the same statuses, lists, contexts, answers and token counts as before.

**The run of the experiment**

- **FR-007**: The experiment run MUST be the run of `exp-k10` on `golden-001` with the index `wixqa-001`, the budget of 1.00 US dollar (`PROJECT.md`, "Decided"), named `exp-k10`, with the baseline run that the line `- Baseline run:` of `PROJECT.md` names. The owner's go-ahead for this paid run was given on 2026-11-30. When a further attempt is needed, the owner is told before it is started.
- **FR-008**: The experiment run MUST be made on GitHub Actions, started by a person from the pull request of this spec, with the provider key from the repository secret, under the same conditions as the baseline run: never for `main`, never without the key, only from a checkout that does not differ from its commit, with the record checked before it is added, with every file searched for the key before anything is published or saved, and with the three files of the record added to the branch in one commit when the run is complete or stopped at its budget. A run that stopped at its budget is recorded, and the job then fails, as for the baseline run. Today the workflow can make only the run of `baseline-001` named `baseline`; it MUST be able to make this run, and the way of starting the run of the baseline MUST keep doing what it does today. The request names the config of the run and whether the run names a baseline; the question set, the budget and the baseline are not chosen by the request: the set is `golden-001`, the budget the default of 1.00, and the baseline, when one is named, the run that `PROJECT.md` names. The workflow MUST be able to make both runs of this feature: `exp-k10` naming the baseline, and the repeat run of FR-019 naming none.
- **FR-009**: The record of the experiment run MUST reach `main` through the pull request of this spec. The line `- Baseline run:` of `PROJECT.md` MUST stay as it is: the experiment run does not become the baseline.

**Everything that a larger k changes**

- **FR-010**: The bound of a question (spec 3, FR-019) grows with k, because it allows for k of the longest passages in every generation request. The command computes it from the config, the index and the question set, as before, and the run records it. The plan MUST state it for `exp-k10` before the paid run, with its arithmetic.
- **FR-011**: The largest request that the layout can produce grows by five passages. The plan MUST check, with source and day, that the largest request of `exp-k10` fits within the input limit that the provider documents for the generation model; the repository records no such limit today.
- **FR-012**: The plan MUST give an estimate of the cost of the experiment run from the token counts of the baseline run, written as an estimate. The estimate of the experiment document is the starting point.
- **FR-013**: No other value of the pipeline changes with k: the limit on output tokens stays 1,000, the time limit for one question 60 seconds, the limit on model calls 4, the concurrency 1, and the instructions and the layout of the request stay those of `baseline-001`.

**The result**

- **FR-014**: The experiment run MUST be compared pairwise with the baseline run, the baseline first, on `all_found` of the generation list, with the command of spec 2. The experiment document MUST record gained and lost with the identifiers of their questions and the questions left out, and gained and lost among the single-article and among the multi-article questions, counted from those identifiers.
- **FR-015**: The experiment document MUST record, for both runs side by side and from their summaries: `all_found` and mean `share_found` of the generation list in the three breakdowns, the status counts, the number of answers cut off, the cost of answering, total and per question, what each run spent, and the median and the 95th percentile of the latency. Both runs have concurrency 1, so their latencies are compared.
- **FR-016**: The verdict MUST follow the decision rule of the experiment document, section 5, as approved before the run. The rule: the change is adopted when, over all questions, gained is greater than lost and an exact two-sided sign test on the questions whose outcome changed gives a probability below 0.05, and when, among the multi-article questions, lost is not greater than gained; the sign test is applied over all questions only, and its level is chosen as a starting point, no run. With no question lost over all questions this needs at least 6 gained, with 1 lost 8, with 2 lost 10.
- **FR-017**: The decision MUST be the owner's and MUST be recorded in the experiment document with its day and the identifiers of both runs (constitution, Principle X). The decision is about retrieval and cost: this feature judges no answer. Whether ten passages give better answers than five is not measured here; the records of both runs keep every context and answer, so the judge of spec 4 can score them later.
- **FR-018**: A run that is not complete MUST NOT be compared, and no decision MUST be taken on it (constitution, Principle III).

**The repeat of the baseline**

- **FR-019**: Before the decision on k = 10, a *repeat run* MUST be made: the config `baseline-001`, unchanged, on `golden-001` with the index `wixqa-001` and the budget of 1.00 US dollar, named `baseline-repeat`, naming no baseline, on GitHub Actions under the conditions of FR-008 (owner's answer and go-ahead of 2026-11-30). Its record reaches `main` through the pull request of this spec. It is not an experiment run, since its config differs from the baseline's in no parameter, and it does not become the baseline: the line `- Baseline run:` of `PROJECT.md` stays as it is.
- **FR-020**: The repeat run MUST be compared pairwise with the baseline run, the baseline first, with the command of spec 2. The experiment document MUST record, as the measured difference between two runs of one config: gained and lost with their questions and the questions left out; the questions whose status differs between the two runs; the status counts, among them `no_answer`, of both runs; the cost of answering and what each run spent; and the median and the 95th percentile of the latency of both runs.
- **FR-021**: The measured difference MUST be recorded before the owner's decision on k = 10, and the decision MUST name the repeat run next to the experiment run and the baseline run. It does not change the decision rule of the experiment document: it is read next to the verdict. A repeat run that is not complete is not compared (FR-018); the owner is told before a further attempt.

### Key Entities *(include if feature involves data)*

- **Experiment config**: the pipeline config `exp-k10`; `baseline-001` with k = 10 and its own name.
- **Experiment run**: a run whose record names its baseline run, the one changed parameter and its two values; the run of `exp-k10` on `golden-001` is the run of this feature.
- **Baseline run**: the run that `PROJECT.md` names; the reference of every experiment of row 5a (owner's decision of 2026-11-30).
- **Repeat run**: a second run of `baseline-001` on `golden-001`, named `baseline-repeat`; neither an experiment run nor a baseline; it measures how much two runs of one config differ.
- **Experiment document**: `experiment.md` next to this spec. Its sections 1 to 6 are fixed before the run; the result and the decision are added after it.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On the example data with stand-ins, an experiment run with k = 4 on a baseline run with k = 3 is recorded with the baseline, the parameter `retrieval.top_k` and the values 3 and 4; its record passes its check; and its comparison with the baseline gives the values determined by hand: 7 questions compared, 1 left out, 1 gained, 0 lost.
- **SC-002**: Each of the ways in which an experiment run can be wrong (FR-004) is refused before anything is retrieved, and the registry holds no record of it.
- **SC-003**: Every acceptance check of specs 1, 2 and 3 that needs no provider passes after this feature, with the same numbers as before.
- **SC-004**: The experiment run of `exp-k10` on `golden-001` is in the registry: 200 entries, none with the status `not_asked`; its record passes its check as an experiment run whose only changed parameter is `retrieval.top_k`, from 5 to 10; what it spent is not above 1 US dollar.
- **SC-005**: The experiment document names the run, and its comparison, its retrieval numbers, its status counts, its cost and its latency equal those of the records and of the comparison command, for both runs.
- **SC-006**: After the feature, the registry of the study passes its check with no failed run, holds no run on a held-out set, and `PROJECT.md` names the same baseline run as before.
- **SC-007**: The repeat run is in the registry, complete, passing its check, with no experiment and with the config of the baseline run; its comparison with the baseline run and the differences of FR-020 stand in the experiment document, recorded before the decision on k = 10.

## Acceptance Checks *(mandatory)*

Each check is one command and the result a reader can observe. Every check fails before the feature is implemented and passes once it is implemented. The testing agent turns each check into an automated acceptance test before any implementation is written (constitution, "Development Workflow"). This section alone names commands; the sections above stay technology-agnostic.

Exit codes and verdict lines are those of specs 1 to 3: `0` done or passed, `1` a check found a difference, `2` refused or not carried out, `3` (for `run make`) stopped at its budget; before `refused`, `stopped` or `not carried out` a `reason:` line is printed. The new option of `run make` is `--baseline ID`, the identifier of the baseline run in the runs directory of the run. Two new result lines of `run make` follow the line `index:` of an experiment run: `baseline: <run id>` and `changed parameter: <dotted path>, <baseline value> -> <value>`, the values written as JSON. Every check starts with the directories under `data/` that it names absent or empty.

**The example data.** Everything below is written by hand and is not taken from `Wix/WixQA`. The checks use the example of spec 3: the data `tests/data/harness/`, the question sets `harness` (golden, eight questions) and `harness-hxc` (held-out) in `tests/data/sets/`, the stand-ins `tests/data/stand-in/`, and the config `tests/data/configs/harness.json` (k = 3). This feature adds three configs to `tests/data/configs/`:

| File | Content |
|---|---|
| `harness-k4.json` | `harness.json` with `name` `harness-k4` and k = 4 |
| `harness-k4-two-changes.json` | `harness.json` with `name` `harness-k4-two-changes`, k = 4 and a limit on output tokens of 200 in place of 300 |
| `harness-budget-k4.json` | `harness-budget.json` of spec 3 with `name` `harness-budget-k4` and k = 4 |

Every passage of the example is one article, and every question vector has three numbers above 0, so the fourth passage of a question has the similarity 0, as do the fifth and the sixth; of passages with equal similarity the one with the lower article id comes first (spec 3, FR-003). So at k = 4 each question's list is its three nearest passages of spec 3's table followed by the passage with the lowest article id among the other three:

| Question | Gold articles | List at k = 3 | Fourth passage at k = 4 | `all_found` at k = 3 → k = 4 |
|---|---|---|---|---|
| `hxa-001` | `hx-001` | `hx-001`, `hx-002`, `hx-003` | `hx-004` | 1 → 1 |
| `hxa-002` | `hx-002` | `hx-003`, `hx-001`, `hx-004` | `hx-002` | 0 → 1: gained |
| `hxa-003` | `hx-001`, `hx-003` | `hx-001`, `hx-004`, `hx-003` | `hx-002` | 1 → 1 |
| `hxa-004` | `hx-002`, `hx-003`, `hx-004` | `hx-002`, `hx-003`, `hx-005` | `hx-001` | 0 → 0 |
| `hxa-005` | `hx-005` | none: the embedding fails | none | left out |
| `hxb-001` | `hx-004`, `hx-005` | `hx-004`, `hx-005`, `hx-001` | `hx-002` | 1 → 1 |
| `hxb-002` | `hx-006` | `hx-003`, `hx-002`, `hx-001` | `hx-004` | 0 → 0 |
| `hxb-003` | `hx-001`, `hx-006` | `hx-006`, `hx-001`, `hx-002` | `hx-003` | 1 → 1 |

The stand-in prescribes the same reply and the same token counts for a question whatever its context, so each status and each cost is that of spec 3's table.

**Without a key, nothing spent**

- **AC-001** (covers US1, FR-002, FR-003, FR-005, SC-001): `env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness --index harness --stand-in tests/data/stand-in && env -u OPENAI_API_KEY python -m wixqa_rag run make --config tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name base && env -u OPENAI_API_KEY python -m wixqa_rag run make --config tests/data/configs/harness-k4.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name k4 --baseline "$(ls data/runs | grep -- '-base$')"` → exit code 0; the output of the second run contains `baseline: ` followed by the identifier of the first run, `changed parameter: retrieval.top_k, 3 -> 4`, `status, all questions: 8 questions, answered 4, no_answer 1, error 1, timeout 1, call_limit 1`, `record check: passed` and `run make: done`; `data/runs/` holds exactly two directories; in `run.json` of the second run, `pipeline_config` is `harness-k4` and `config.experiment` has `baseline` the identifier of the first run, `parameter` `retrieval.top_k`, `baseline_value` 3 and `value` 4; in its `results.jsonl` the generation list of `hxa-002` is `hx-003`, `hx-001`, `hx-004`, `hx-002`. The output of the first run contains no line that starts with `baseline:` or `changed parameter:`, and in its `run.json` `config.experiment` is `null`
- **AC-002** (covers US1, FR-002, FR-014, SC-001): the commands of AC-001, followed by `&& python -m wixqa_rag run check --runs-dir data/runs --sets-dir tests/data/sets --run "$(ls data/runs | grep -- '-k4$')" && python -m wixqa_rag run compare --runs-dir data/runs --sets-dir tests/data/sets --first "$(ls data/runs | grep -- '-base$')" --second "$(ls data/runs | grep -- '-k4$')"` → exit code 0; the check prints `baseline: ` with the identifier of the first run and `run check: passed`; the comparison prints `compared: 7`, `left out: 1` followed by `  hxa-005`, `gained: 1` followed by `  hxa-002`, `lost: 0` and `run compare: done`
- **AC-003** (covers US1, FR-004, SC-002): the first two commands of AC-001, followed by `&& { env -u OPENAI_API_KEY python -m wixqa_rag run make --config tests/data/configs/harness-k4-two-changes.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name two --baseline "$(ls data/runs | grep -- '-base$')"; test $? -eq 2; }` → exit code 0; the output of the third command contains a `reason:` line that names `generation.max_output_tokens` and `retrieval.top_k`, and the line `run make: refused`, and no line that starts with `status,`; `data/runs/` holds exactly one directory
- **AC-004** (covers US1, FR-004, SC-002): the first two commands of AC-001, followed by `&& { env -u OPENAI_API_KEY python -m wixqa_rag run make --config tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name same --baseline "$(ls data/runs | grep -- '-base$')"; test $? -eq 2; }` → exit code 0; the output of the third command contains a `reason:` line that states that the config does not differ from the baseline in any parameter, and `run make: refused`; `data/runs/` holds exactly one directory
- **AC-005** (covers US1, FR-004, SC-002): the first two commands of AC-001, followed by `&& { env -u OPENAI_API_KEY python -m wixqa_rag run make --config tests/data/configs/harness-k4.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name absent --baseline 20261101T100000Z-no-such-run; test $? -eq 2; } && { env -u OPENAI_API_KEY python -m wixqa_rag run make --config tests/data/configs/harness-k4.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness-hxc --stand-in tests/data/stand-in --runs-dir data/runs --name held --baseline "$(ls data/runs | grep -- '-base$')"; test $? -eq 2; }` → exit code 0; the first refused command prints a `reason:` line that names `20261101T100000Z-no-such-run`; the second prints a `reason:` line that names `harness-hxc` and states that an experiment run is made on a golden set; both print `run make: refused`; `data/runs/` holds exactly one directory
- **AC-006** (covers US1, FR-004, FR-018, SC-002): `env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness --index harness --stand-in tests/data/stand-in && { env -u OPENAI_API_KEY python -m wixqa_rag run make --config tests/data/configs/harness-budget.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs-budget --budget-usd 0.012 --name stopped; test $? -eq 3; } && { env -u OPENAI_API_KEY python -m wixqa_rag run make --config tests/data/configs/harness-budget-k4.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs-budget --name on-stopped --baseline "$(ls data/runs-budget | grep -- '-stopped$')"; test $? -eq 2; }` → exit code 0; the output of the last command contains a `reason:` line that names the identifier of the stopped run as an incomplete run, and `run make: refused`; `data/runs-budget/` holds exactly one directory
- **AC-007** (covers US1, FR-006, SC-003): `python -m pytest -m "not real_data and not paid"` → exit code 0, with no test failed. The selection holds every acceptance test of specs 1, 2 and 3 that needs no provider, unchanged, and the tests of this spec except those of AC-009 and AC-012, which are marked as paid. So the command fails before this feature is implemented, and it passes only once the record of the experiment run and its result are in the branch, because the tests of AC-010, AC-011 and AC-013 read them
- **AC-008** (covers US2, FR-001): `python -c "import json, sys; a = json.load(open('evals/configs/baseline-001.json')); b = json.load(open('evals/configs/exp-k10.json')); assert b['name'] == 'exp-k10' and b['retrieval']['top_k'] == 10 and a['retrieval']['top_k'] == 5; [d.pop('name') for d in (a, b)]; a['retrieval'].pop('top_k'); b['retrieval'].pop('top_k'); sys.exit(0 if a == b else 1)"` → exit code 0

**With the real providers.** These checks call the providers and spend money. It runs on GitHub Actions, started by a person from the pull request of this spec; the owner's go-ahead for them was given on 2026-11-30 (FR-007, FR-008, FR-019). No such run has been made.

- **AC-009** (covers US2, FR-002, FR-007, FR-008, FR-010, SC-004; spends at most 1 US dollar; made once, not repeated by a test suite): `` r=$(sed -n 's/^- Baseline run: `\([^`]*\)`, accepted by the owner on [0-9]\{4\}-[0-9]\{2\}-[0-9]\{2\}\.$/\1/p' PROJECT.md) && test -n "$r" && python -m wixqa_rag run make --config evals/configs/exp-k10.json --set golden-001 --name exp-k10 --baseline "$r" `` → exit code 0; the output contains `question set: golden-001 (golden)`, `questions: 200`, `index: wixqa-001`, `baseline: 20261129T223523Z-baseline`, `changed parameter: retrieval.top_k, 5 -> 10`, `audit outcome: passed`, a line `bound of a question:`, a line that starts with `status, all questions: 200 questions,`, a line `spent_usd:` with a value that is not above `1.00000000`, `record check: passed` and `run make: done`. A run that ends with `run make: stopped` and exit code 3 leaves the record of an incomplete run and does not pass this check

- **AC-012** (covers US4, FR-008, FR-019, SC-007; spends at most 1 US dollar; made once, not repeated by a test suite): `python -m wixqa_rag run make --config evals/configs/baseline-001.json --set golden-001 --name baseline-repeat` → exit code 0; the output contains `question set: golden-001 (golden)`, `questions: 200`, `index: wixqa-001`, `audit outcome: passed`, a line that starts with `status, all questions: 200 questions,`, a line `spent_usd:` with a value that is not above `1.00000000`, `record check: passed` and `run make: done`, and no line that starts with `baseline:` or `changed parameter:`

**After the run, nothing spent**

- **AC-010** (covers US2, US3, FR-009, FR-014, FR-018, SC-004, SC-006): `` b=$(jq -r '.baselines[] | select(.accepted == "2026-11-30") | .run' evals/baseline.json) && e=$(sed -n 's/^- Experiment run: `\([^`]*\)`$/\1/p' specs/004-exp-more-passages/experiment.md) && test "$b" = 20261129T223523Z-baseline && test -n "$e" && python -m wixqa_rag run check && python -m wixqa_rag run check --run "$e" && python -m wixqa_rag run compare --first "$b" --second "$e" `` → exit code 0; `experiment.md` holds exactly one line that starts with `- Experiment run: `; the check of the registry prints `failed runs: 0`, `runs on held-out sets: 0` and `run check: passed`; the check of the run prints `question set: golden-001 (golden)`, `questions: 200`, `baseline: 20261129T223523Z-baseline` and `run check: passed`, and no line that starts with `incomplete run:`; `run.json` of the run names the pipeline config `exp-k10`, k = 10, and `config.experiment` with the baseline `20261129T223523Z-baseline`, the parameter `retrieval.top_k`, the baseline value 5 and the value 10, and states that the code did not differ from its commit; the comparison prints `compared:`, `left out:`, `gained:`, `lost:` and `run compare: done` *(Changed on 2026-12-03 by spec 010, `specs/010-baseline-k10-judged`, FR-009: the check reads the line `- Former baseline run:` instead of `- Baseline run:`, which names the new baseline since the replacement of 2026-12-03.)* *(Changed on 2026-12-04, issue #37, by the owner's decision of 2026-12-04: the check finds the baseline accepted on 2026-11-30 in `evals/baseline.json` instead of the line `- Former baseline run:` of `PROJECT.md`; `python -m wixqa_rag baseline check` confirms that the two agree. It was: `` b=$(sed -n 's/^- Former baseline run: `\([^`]*\)`, accepted by the owner on 2026-11-30, replaced on [0-9]\{4\}-[0-9]\{2\}-[0-9]\{2\}\.$/\1/p' PROJECT.md) ``.)*
- **AC-011** (covers US3, FR-014, FR-015, SC-005): the commands of AC-010, followed by `&& python -m wixqa_rag run report --run "$b" && python -m wixqa_rag run report --run "$e"` → exit code 0; in section 7 of `experiment.md`, the counts of compared, left out, gained and lost over all questions and the identifiers under gained and lost are those that the comparison printed; gained and lost among the single-article and the multi-article questions add up to those over all questions; and for each run, the `all_found` and mean `share_found` of the generation list in the three breakdowns, the status counts, the total cost of answering and the median and 95th percentile of the latency are those of its report *(Changed on 2026-12-03 by spec 010, `specs/010-baseline-k10-judged`, FR-009: through the commands of the check it continues, it reads the line `- Former baseline run:`.)* *(Changed on 2026-12-04, issue #37, by the owner's decision of 2026-12-04: through the commands of the check it continues, it finds the baseline in `evals/baseline.json`, the baseline accepted on 2026-11-30, and no longer reads the line `- Former baseline run:`; the note of 2026-12-03 just before describes what it did until then.)*
- **AC-013** (covers US4, FR-019, FR-020, FR-021, SC-006, SC-007): `` b=$(jq -r '.baselines[] | select(.accepted == "2026-11-30") | .run' evals/baseline.json) && q=$(sed -n 's/^- Repeat run: `\([^`]*\)`$/\1/p' specs/004-exp-more-passages/experiment.md) && test "$b" = 20261129T223523Z-baseline && test -n "$q" && python -m wixqa_rag run check --run "$q" && python -m wixqa_rag run compare --first "$b" --second "$q" && python -m wixqa_rag run report --run "$q" `` → exit code 0; `experiment.md` holds exactly one line that starts with `- Repeat run: `; the check prints `question set: golden-001 (golden)`, `questions: 200` and `run check: passed`, and no line that starts with `baseline:` or `incomplete run:`; `run.json` of the run names the pipeline config `baseline-001`, `config.experiment` is `null`, and every parameter of its `config` equals that of the baseline run; in `experiment.md`, the counts of compared, left out, gained and lost, the identifiers under gained and lost, the status counts, the total cost of answering and the median and 95th percentile of the latency of the repeat run are those that the comparison and the report printed, and the measured difference stands before section 8 *(Changed on 2026-12-03 by spec 010, `specs/010-baseline-k10-judged`, FR-009: the check reads the line `- Former baseline run:` instead of `- Baseline run:`, which names the new baseline since the replacement of 2026-12-03.)* *(Changed on 2026-12-04, issue #37, by the owner's decision of 2026-12-04: the check finds the baseline accepted on 2026-11-30 in `evals/baseline.json` instead of the line `- Former baseline run:` of `PROJECT.md`; `python -m wixqa_rag baseline check` confirms that the two agree. It was: `` b=$(sed -n 's/^- Former baseline run: `\([^`]*\)`, accepted by the owner on 2026-11-30, replaced on [0-9]\{4\}-[0-9]\{2\}-[0-9]\{2\}\.$/\1/p' PROJECT.md) ``.)*

## Evidence *(mandatory)*

| Decision or numeric target in this spec | Justified by run | Compared with run |
|---|---|---|
| FR-001: the new value k = 10 | chosen as a starting point, no run | none |
| FR-016 and experiment document, section 5: the decision rule, relative to the baseline's numbers | `20261129T223523Z-baseline` (its numbers are the reference) | none |
| FR-007: the budget of 1.00 US dollar | owner's decision of 2026-11-29, `PROJECT.md` | none |
| FR-019: the repeat of the baseline | owner's answer of 2026-11-30; its result is recorded in the experiment document | `20261129T223523Z-baseline` |
| Experiment document, section 2: the estimate of the cost of the two paid runs, about 0.063 to 0.065 US dollar for k = 10 and about 0.037 for the repeat | an estimate from the token counts of `20261129T223523Z-baseline`, not a measurement | none |

The decision on k is taken after the run, in the experiment document, and the pull request names the run (`Run:`) and the baseline run (`Compared-With:`).

## Assumptions

- The constitution in force is version 1.4.0. This experiment changes one parameter and is compared with the baseline run, as Principle VI requires; the amendment of 2026-11-30 does not change what this feature builds.
- The baseline run is `20261129T223523Z-baseline`, as `PROJECT.md` names it today.
- The code of this feature is merged before or with the record of the run: the run is made from the head of the branch of this spec, its record names that commit, and a run for the registry of the study is refused when the checkout differs from its commit (spec 3, FR-014).
- The provider may not return exactly the same vector for the same question twice. No run has measured how often that happens; the comparison reports whatever it causes as gained or lost.
- The estimate of the cost assumes that the passages ranked 6 to 10 are on average as long as those ranked 1 to 5, and that the answers are as long as at k = 5. Neither is measured.
- Not part of this feature: a judge or any answer-quality number (spec 4); the other experiments of row 5a; the combination run; a run on a held-out set; any change of the index, the instructions or the layout of the request.

# Feature Specification: Experiment 4, a reranker over a wider set of candidates

**Feature Branch**: `007-exp-reranker`

**Created**: 2026-11-30

**Status**: Approved by the owner on 2026-11-30

**Input**: User description: "The fourth retrieval experiment of the owner's plan of 2026-11-30 (row 5a of "Spec order" in PROJECT.md): a reranker over a wider set of candidates. The dense search returns N candidates (for example 50), a reranker scores each pair of the question and a passage, and the first k = 5 by that score go to generation, as in the baseline. Lay out the options for the reranker model for the owner, with cost per run, latency, reproducibility and what each adds to the project: (A) a local open cross-encoder from Hugging Face at a pinned revision, run on the CPU of the GitHub runner; (B) the generation model `gpt-6-luna` used as a reranker; (C) a hosted rerank service such as Cohere. Put the choice to the owner as an open question, with a recommendation. The one parameter is one setting with the value of the baseline and a named recipe; changing any value of a recipe is a new name and a new experiment. Both lists are recorded and measured: the N candidates before reranking and the k passages after. Say how the reranker's time and, for B and C, its cost and calls enter the bound of a question, the call limit and the time limit of 60 seconds. Decision rule: the template's default, compared with the baseline run. Depends on spec 004 being merged first. The owner gave the go-ahead for the paid runs of the plan on 2026-11-30; a new key for option C would need the owner to add a secret."

The experiment document of this feature is [experiment.md](experiment.md): the hypothesis, the one change, the baseline, what is measured, the decision rule and the runs. The owner approves it together with this spec.

## Clarifications

### Session 2026-11-30

- Q: Which reranker does the experiment use: (A) a local open cross-encoder on the CPU of the GitHub runner, (B) `gpt-6-luna` used as a reranker, or (C) a hosted rerank service? → A: A (owner's answer of 2026-11-30): the small free model on the GitHub runner, option A1 of `experiment.md`: `cross-encoder/ms-marco-MiniLM-L6-v2` at the revision `233902d25c440f23af6f7d6e94d2946bac0bee0a`, N = 50, k = 5, recipe `ce-minilm-l6-n50` (FR-003). What applied only to options B and C is removed; `experiment.md`, section 2, keeps one note of why they were set aside.
- The owner approved this spec, with sections 1 to 6 of `experiment.md`, on 2026-11-30 (the text of commit `cc21a66`). The plan starts from that text.

## User Scenarios & Testing *(mandatory)*

The person who runs a command is the *operator*: the owner, an agent, or a reader of the repository. The *baseline run* is the run that `PROJECT.md` names in its line `- Baseline run:`; today that is `20261129T223523Z-baseline`, the run of the config `baseline-001` on `golden-001`, accepted by the owner on 2026-11-30.

**Words of this spec.**

- A *candidate* is one passage that the dense search returns for a question. The *number of candidates*, N, is how many passages the search returns when a reranker is used.
- A *reranker* gives each pair of the question and one candidate a score. The candidates are then put in the order of their scores, highest first; this is the *reranked list*. The first k of it are passed to generation. k stays 5, the value of the baseline.
- A *reranking recipe* is everything that decides the reranked list: the reranker (the model and its exact version), N, how a long passage is shortened before it is scored, and how equal scores are ordered. A recipe has a name, and this spec fixes what the name stands for. A recipe is never changed: a different value of any of its parts is a new recipe with a new name, and a new experiment.
- The *retrieved list* is the N candidates in the order of the search, before reranking; the *generation list* is the k passages passed to generation, in the order of the reranked list (constitution, Principle II).

**What exists today.** The record of a run has a setting for reranking, and the baseline run records it as "no reranker". The record already keeps the retrieved list and the generation list apart, with no rule that they have the same length, and the summary already computes the retrieval numbers of both lists; in the baseline they are the same list. Spec 004 adds the way to make a run that names its baseline and the workflow that makes a run of any config on GitHub. What does not exist: any reranker, a search that returns more candidates than are passed to generation, and the record of the reranker's scores. This feature adds them, makes the one experiment run, and records its result.

### User Story 1 - A run whose pipeline reranks the candidates before generation (Priority: P1)

The operator makes a run with a pipeline config that names a reranking recipe. For each question the pipeline searches the index once for N candidates, gives each candidate its score, keeps the first k of the reranked list, and passes them to generation in that order, exactly as the baseline passes its k passages. The record keeps the N candidates as the retrieved list, the k passages as the generation list, and the score of every candidate. A config that names no reranker gives the same run as before this feature.

**Why this priority**: Without it there is nothing to measure. It is tested on the example data with no key and no money.

**Independent Test**: On the example data with stand-ins, and no key: make the run of the example config (k = 3), then the run of a copy that names the stand-in reranking recipe of six candidates, naming the first run as its baseline. The second record holds six candidates in each retrieved list and three passages in each generation list, in the order the stand-in scores prescribe; its record passes the check as an experiment run whose one changed parameter is the reranking setting; and the comparison of the two runs gives the numbers determined by hand from the example's table.

**Acceptance Scenarios**:

1. **Given** a config that names a reranking recipe, **When** a question is asked, **Then** the search returns the N candidates of the recipe, each candidate is scored once, and the generation request holds the first k of the reranked list, each whole, in that order, in the layout of the baseline.
2. **Given** that run, **When** its record is read, **Then** every entry that has a retrieved list holds the N candidates in the order of the search with their similarities, and every entry that has a generation list holds the k passages in the reranked order, each with its score and its position in the retrieved list.
3. **Given** the two runs of the Independent Test, **When** the summary of the second is read, **Then** the retrieval numbers of the retrieved list and of the generation list are given separately, in the three breakdowns, and they differ.
4. **Given** a config that names no reranker, **When** a run is made, **Then** it is made, recorded and reported exactly as before this feature.
5. **Given** a config that names a recipe that this spec does not define, or a recipe whose N is below k, **When** the operator makes the run, **Then** it is refused before anything is retrieved, with a reason that names the reranking setting, and nothing is recorded.
6. **Given** a reranker that cannot be made ready before the first question (its files are missing or are not the pinned version), **When** the operator makes the run, **Then** the run is not carried out, with a reason, before any question is asked, and nothing is recorded.

---

### User Story 2 - The experiment run with the chosen recipe on the golden set (Priority: P2)

With the owner's go-ahead of 2026-11-30, the operator makes the run of the config of this experiment on `golden-001`, naming the baseline run, on GitHub Actions, in the same way as the runs of spec 004. The config is `baseline-001` with the reranking setting changed from "no reranker" to the recipe that the owner chooses (FR-003), and another name.

**Why this priority**: It is the measurement the feature exists for. It needs User Story 1 and the owner's choice of the reranker.

**Independent Test**: After the run, the record is in the registry: 200 entries, none with the status `not_asked`; it passes its check as an experiment run on the baseline run whose one changed parameter is the reranking setting; it spent no more than 1 US dollar; and the registry as a whole passes its check.

**Acceptance Scenarios**:

1. **Given** the go-ahead, the owner's choice of the recipe and the branch of this spec, **When** the operator starts the experiment run on GitHub, **Then** exactly one run is made: the config of this experiment, on `golden-001`, with the index `wixqa-001`, the budget of 1.00 US dollar, and the baseline run that `PROJECT.md` names.
2. **Given** a run that ended complete, or stopped at its budget, **When** its record passes its check, **Then** the three files of the record are added to the branch in one commit, as for the runs of spec 004; a run that stopped at its budget is recorded, is named incomplete, and is not compared.
3. **Given** a run that is not complete, **When** the operator wants to make it again, **Then** the owner is told before the next attempt is started, and the first record stays in the registry as it is.

---

### User Story 3 - The result and the decision are recorded in the experiment document (Priority: P3)

After the run, the experiment document records the identifier of the run, the pairwise comparison with the baseline run, both runs' retrieval numbers on both lists, status counts, cost and latency, side by side, and the verdict of the decision rule fixed before the run. The owner then records the decision.

**Why this priority**: Every decision has to be traced to a run (constitution, Principle X). It needs the run.

**Independent Test**: The run identifier in the experiment document is the run in the registry; the numbers of its comparison equal what the comparison command prints for the two runs; its retrieval numbers, cost and latency equal those of the two summaries.

**Acceptance Scenarios**:

1. **Given** a complete experiment run, **When** its result is recorded, **Then** the experiment document names the run and the baseline run, and every number in it is copied from the records or from the comparison.
2. **Given** the comparison, **When** the verdict is written, **Then** it follows the decision rule of the experiment document as approved, and the retrieved list of N candidates is reported next to it as the most that any reranker with this N could put into the generation list.
3. **Given** the verdict, **When** the owner decides, **Then** the decision, its day and the run identifiers stand in the experiment document, and the pull request names the run and the baseline run.

### Edge Cases

- What happens when a gold article is among the first five candidates of the search and the reranker moves it below the fifth place? The question can lose the article: it is reported as lost, as every lost question is. With k unchanged, every gain and every loss comes from the order the reranker gives.
- What happens when several candidates come from one article? Each is scored on its own; the generation list may hold several passages of one article, and the metrics count the article once, as in the baseline.
- What happens when two candidates get the same score? The one that stands earlier in the retrieved list comes first, so the reranked list is fixed by the scores and the search.
- What happens when the index holds fewer passages than N? The search returns every passage, and the retrieved list is shorter than N; this cannot happen with `wixqa-001`, which holds 11,656 passages.
- What happens when a passage is longer than the reranker can read? It is shortened as the recipe says before it is scored; the generation request still holds the whole passage, as in the baseline.
- What happens when the reranking of a question does not finish within its time limit of 60 seconds? The question ends as `timeout`; its entry holds the retrieved list, because the search had returned, and no generation list, because no generation request was sent. It is not counted as a retrieval miss.
- What happens when the reranker fails for one question? The question ends as `error`, with its retrieved list and without a generation list. The pipeline does not fall back to the order of the search: a fallback would mix two pipelines in one run.
- What happens when the reranker gives a slightly different score to the same pair on another machine? An order can change only where two scores are nearly equal. The plan checks, at no cost, that scoring the same pairs twice on the runner gives the same scores (FR-019); a difference between machines is not measured by this feature.
- What happens when the run stops at its budget? It is recorded as incomplete and is not compared (constitution, Principle III).
- What happens when the experiment run fails for a reason of the whole run, such as a reranker that cannot be made ready or a rejected key? No record is written, as at the baseline.

## Requirements *(mandatory)*

### Functional Requirements

**The one parameter and the recipes**

- **FR-001**: The reranking setting of the pipeline config MUST be one value: either "no reranker", which is the value that the baseline run records, or the name of a reranking recipe that this spec defines. The setting is the leaf of the config that the record of the baseline run already holds for reranking (its value there is `false`); no other leaf is added for the reranker, so that a run with a recipe differs from the baseline in this one parameter, as spec 2 counts parameters.
- **FR-002**: Each recipe MUST fix, under its name: the reranker, named by the most specific identifier its maker offers (for a downloaded model, the repository and the revision, with a digest of every file used); N; how the pair of the question and a passage is shortened when it is longer than the reranker reads; how equal scores are ordered (the earlier candidate of the retrieved list first); and that the first k of the reranked list, with k the value of the config, are passed to generation. The record of a run with a recipe MUST also state these parts in full, next to the config. A recipe is never changed after a run has used it.
- **FR-003**: The recipe of this experiment MUST be `ce-minilm-l6-n50` (owner's answer of 2026-11-30), which stands for:
  - the reranker: the cross-encoder `cross-encoder/ms-marco-MiniLM-L6-v2` of Hugging Face, at the revision `233902d25c440f23af6f7d6e94d2946bac0bee0a`, run on the CPU of the runner that makes the run, with no provider;
  - its files: the weights and the tokenizer files of that revision that the runtime chosen by the plan reads (the revision holds the weights as `onnx/model.onnx`, 91,011,230 bytes, and as `model.safetensors`, 90,870,598 bytes, as the Hugging Face API reports them on 2026-11-30); the plan names the files and records the SHA-256 digest of each, taken from a download, before any run uses the recipe, and from then on they are part of the recipe;
  - N = 50 candidates, chosen as a starting point, no run (constitution, Principle X);
  - the input: the question, then the passage text as the index stores it, the pair cut at 512 tokens of the model's tokenizer by shortening the passage only;
  - the score: the single number that the model gives for the pair, higher meaning more relevant;
  - equal scores: the candidate that stands earlier in the retrieved list first;
  - generation: the first k of the reranked order, with k = 5 from the config.
- **FR-004**: The pipeline config of this experiment MUST be named `exp-rerank-n50` and MUST be `baseline-001` with two differences only: its name, and the reranking setting, from "no reranker" to the recipe of FR-003. k stays 5, and every other value stays that of `baseline-001`.
- **FR-005**: The meaning of two settings that spec 3 wrote for a pipeline without a reranker MUST be read as follows, with the same values: k is the number of passages passed to generation, which is also the number of candidates when no reranker is used; and "every retrieved passage" passed to generation means every passage of the list that retrieval hands on, which is the retrieved list without a reranker and the first k of the reranked list with one. The records of earlier runs keep their meaning: none of them has a reranker. The texts of specs 3 and 004 that define the two settings are marked as changed by this spec.

**What a question does with a recipe**

- **FR-006**: For a question, with a recipe, the pipeline MUST do exactly this: embed the question once, search the index once for N candidates in the order of the baseline's search (similarity, then article id, then position in the article), score every candidate once with the reranker, put the candidates in the reranked order, and pass the first k to generation in one request, in the layout of the baseline. The text of a passage in the generation request is the whole passage, as in the baseline; only the input of the reranker is shortened. *(Changed on 2026-11-30 by spec 008, `specs/008-exp-combination`, FR-010: with the method `hybrid-rrf-v1`, the N candidates are the first N passages of the fused list, not the N most similar passages of a dense search.)*
- **FR-007**: With no reranker, a question MUST be handled exactly as before this feature: the same config, question set, index and stand-ins give the same statuses, lists, contexts, answers and token counts as before.
- **FR-008**: The entry of a question MUST hold the N candidates as the retrieved list, each with its similarity and its position in its article as today, and, for each passage of the generation list, its score from the reranker and its position in the retrieved list. The scores of the other candidates MUST be recorded as well, so that the reranked order of all N can be restored from the record. An entry without a reranker holds none of these additions.
- **FR-009**: The retrieval numbers MUST be computed and reported for the retrieved list of N candidates and for the generation list of k passages, separately, in the three breakdowns (constitution, Principle II). The record format of spec 2 already allows a retrieved list longer than the generation list, and its summary already computes both; this feature changes neither. The check of a run record MUST also verify, for a run with a recipe, that the generation list of every entry is the first k of the reranked order restored from the recorded scores.

**Statuses, the call limit, the time limit and the budget**

- **FR-010**: The time that the reranker takes for a question MUST count within the time limit of that question, 60 seconds, and within its latency, from the moment the pipeline receives the question until it returns an answer or fails. The time limit stays 60 seconds. When the limit passes during reranking, the question ends as `timeout`, with its retrieved list and without a generation list.
- **FR-011**: A reranker that runs on the runner itself, with no provider, is a step of the pipeline, not a model call (spec 3, FR-008 defines a model call as one request to a provider). It does not count toward the limit of 4 model calls, is not tried again when it fails, costs nothing, and adds nothing to the bound of a question. A failure of it for one question ends the question as `error` with a reason.
- **FR-012**: The reranker of this experiment MUST call no provider: it needs no key, adds no entry to `tokens` or to the price list of the config, and leaves the cost of answering to the embedding and the generation calls, which are those of the baseline. The limit of 4 model calls keeps its meaning: one embedding call and up to three attempts at generation.
- **FR-013**: The bound of a question (spec 3, FR-019) MUST stay as it is: the reranker adds no call and no cost, and the generation request holds k = 5 passages, as in the baseline. The bound of `exp-rerank-n50` is therefore that of the baseline run, 0.00527526 US dollar, and the command prints it before the first question. The budget of the run stays 1.00 US dollar, and the rule of the budget stays that of spec 3.
- **FR-014**: The plan MUST give an estimate of the cost of the experiment run from the records of the baseline run and an estimate of the time of the reranker per question from the model and the runner, each written as an estimate. The plan MUST also choose the runtime that executes the model on the CPU, with its reason and the alternatives (among them a model runtime of about 28 MB and a general machine-learning library of about 540 MB, as section 2 of `experiment.md` gives them), and pin it in the lock file.

**The run of the experiment**

- **FR-015**: The experiment run MUST be the run of `exp-rerank-n50` on `golden-001` with the index `wixqa-001`, the budget of 1.00 US dollar, named `exp-rerank-n50`, with the baseline run that the line `- Baseline run:` of `PROJECT.md` names, made on GitHub Actions under the conditions that spec 004 (FR-008) sets for its runs. The owner's go-ahead for this paid run was given on 2026-11-30. When a further attempt is needed, the owner is told before it is started.
- **FR-016**: Before the experiment run, everything the reranker needs MUST be made ready on the runner and checked: the files of the recipe at the pinned revision, each matching its recorded digest. No new key or secret is needed. When a check fails, the run is not carried out.
- **FR-017**: The record of the experiment run MUST reach `main` through the pull request of this spec. The line `- Baseline run:` of `PROJECT.md` MUST stay as it is.
- **FR-018**: This feature MUST be implemented on top of spec 004 as merged into `main`: it uses the run that names its baseline and the workflow that spec 004 adds, and it changes neither.
- **FR-019**: Before the paid run, the plan MUST provide a check that costs nothing: on the runner that makes the run, the reranker scores the N longest passages of `wixqa-001` against the longest question of `golden-001` twice; the check reports the time of each round and whether the scores of the two rounds are equal. The time is the upper estimate of the reranking time of one question; when it is above half the time limit, the owner is told before the paid run.

**The result**

- **FR-020**: The experiment run MUST be compared pairwise with the baseline run, the baseline first, on `all_found` of the generation list, with the command of spec 2. The experiment document MUST record gained and lost with the identifiers of their questions and the questions left out, and gained and lost among the single-article and among the multi-article questions.
- **FR-021**: The experiment document MUST record, for both runs side by side and from their summaries: `all_found` and mean `share_found` of the generation list and of the retrieved list in the three breakdowns, the status counts, the number of answers cut off, the cost of answering, total and per question, what each run spent, and the median and the 95th percentile of the latency. Both runs have concurrency 1, so their latencies are compared.
- **FR-022**: The verdict MUST follow the decision rule of the experiment document, section 5, which is the default rule of the experiment template: adopted when, over all questions, gained is greater than lost and the exact two-sided sign test on the questions whose outcome changed gives a probability below 0.05, and when, among the multi-article questions, lost is not greater than gained.
- **FR-023**: The decision MUST be the owner's and MUST be recorded in the experiment document with its day and the identifiers of the runs (constitution, Principle X). It is about retrieval and cost: no answer is judged by this feature, and the records keep every context and answer for the judge of spec 4.
- **FR-024**: A run that is not complete MUST NOT be compared, and no decision MUST be taken on it (constitution, Principle III).

### Key Entities *(include if feature involves data)*

- **Reranking recipe**: a named, never-changed set of choices: the reranker and its exact version, N, the shortening of a long pair, the order of equal scores, and the first k to generation.
- **Experiment config**: the pipeline config `exp-rerank-n50`; `baseline-001` with the recipe of FR-003 in the reranking setting and its own name.
- **Experiment run**: the run of `exp-rerank-n50` on `golden-001`, naming the baseline run, the reranking setting and its two values.
- **Retrieved list and generation list**: the N candidates before reranking and the k passages after it, both recorded and both measured.
- **Experiment document**: `experiment.md` next to this spec. Its sections 1 to 6 are fixed before the run; the result and the decision are added after it.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On the example data with stand-ins, an experiment run with the stand-in recipe of six candidates on a baseline run without a reranker is recorded with the baseline, the reranking setting and its two values; it passes its check; every retrieved list that exists holds six candidates and every generation list three passages; and its comparison with the baseline gives the values determined by hand: 7 questions compared, 1 left out, 1 gained, 1 lost.
- **SC-002**: Each wrong request of FR-001 to FR-004 (an unknown recipe, an N below k, a second changed parameter) is refused before anything is retrieved, and the registry holds no record of it.
- **SC-003**: Every acceptance check of specs 1, 2, 3 and 004 that needs no provider passes after this feature, with the same numbers as before.
- **SC-004**: The experiment run of `exp-rerank-n50` on `golden-001` is in the registry: 200 entries, none with the status `not_asked`; its record passes its check as an experiment run whose only changed parameter is the reranking setting; every retrieved list that exists holds 50 candidates and every generation list 5 passages; what it spent is not above 1 US dollar.
- **SC-005**: The experiment document names the run, and its comparison, its retrieval numbers on both lists, its status counts, its cost and its latency equal those of the records and of the comparison command, for both runs.
- **SC-006**: After the feature, the registry of the study passes its check with no failed run, holds no run on a held-out set, and `PROJECT.md` names the same baseline run as before.

## Acceptance Checks *(mandatory)*

Each check is one command and the result a reader can observe. Every check fails before the feature is implemented and passes once it is implemented. The testing agent turns each check into an automated acceptance test before any implementation is written (constitution, "Development Workflow"). This section alone names commands; the sections above stay technology-agnostic.

Exit codes and verdict lines are those of specs 1 to 3 and 004: `0` done or passed, `1` a check found a difference, `2` refused or not carried out, `3` (for `run make`) stopped at its budget; before `refused`, `stopped` or `not carried out` a `reason:` line is printed. The option `--baseline ID` and the result lines `baseline:` and `changed parameter:` are those of spec 004. The reranking setting is the leaf `reranking.enabled` of the config: `false` is "no reranker", and a text is the name of a recipe. One new result line of `run make` follows the line `index:` of a run with a recipe: `reranking: <recipe>, <N> candidates, first <k> to generation`. Every check starts with the directories under `data/` that it names absent or empty.

**The example data.** Everything below is written by hand and is not taken from `Wix/WixQA`. The checks use the example of spec 3 and spec 004: the data `tests/data/harness/`, the question set `harness` (golden, eight questions) in `tests/data/sets/`, the stand-ins `tests/data/stand-in/`, and the config `tests/data/configs/harness.json` (k = 3, no reranker). This feature adds:

| File | Content |
|---|---|
| `tests/data/stand-in/rerank.json` | The scores of the stand-in reranker, below |
| `tests/data/configs/harness-rerank.json` | `harness.json` with `name` `harness-rerank` and `reranking.enabled` `stand-in-rerank-n6` |
| `tests/data/configs/harness-rerank-k4.json` | `harness-rerank.json` with `name` `harness-rerank-k4` and k = 4 |
| `tests/data/configs/harness-rerank-unknown.json` | `harness.json` with `name` `harness-rerank-unknown` and `reranking.enabled` `no-such-recipe` |
| `tests/data/configs/harness-rerank-n2.json` | `harness.json` with `name` `harness-rerank-n2` and `reranking.enabled` `stand-in-rerank-n2` |

The recipe `stand-in-rerank-n6` is defined for the example only: the stand-in reranker of `tests/data/stand-in/`, which runs without a provider, costs nothing and makes no model call; N = 6; no shortening; equal scores in the order of the retrieved list. `stand-in-rerank-n2` is the same with N = 2, below k = 3. A command uses a stand-in recipe only with `--stand-in`. The stand-in reranker gives `hxa-001` the scores 3, 6, 5, 4, 2, 1 for `hx-001` to `hx-006`, and `hxa-002` the scores 5, 6, 4, 3, 2, 1; every other pair gets the score 6 minus its position in the retrieved list, counted from 0, so that its order stays that of the search.

The example index holds six passages, one per article. Every question vector has three numbers above 0, so the fourth to sixth passages have the similarity 0 and come in the order of their article ids (spec 3, FR-003; spec 004, "The example data"). So at N = 6:

| Question | Gold articles | Retrieved list (6) | Generation list without reranker (k = 3) | Generation list with `stand-in-rerank-n6` | `all_found`: baseline → experiment |
|---|---|---|---|---|---|
| `hxa-001` | `hx-001` | `hx-001`, `hx-002`, `hx-003`, `hx-004`, `hx-005`, `hx-006` | `hx-001`, `hx-002`, `hx-003` | `hx-002`, `hx-003`, `hx-004` | 1 → 0: lost |
| `hxa-002` | `hx-002` | `hx-003`, `hx-001`, `hx-004`, `hx-002`, `hx-005`, `hx-006` | `hx-003`, `hx-001`, `hx-004` | `hx-002`, `hx-001`, `hx-003` | 0 → 1: gained |
| `hxa-003` | `hx-001`, `hx-003` | `hx-001`, `hx-004`, `hx-003`, `hx-002`, `hx-005`, `hx-006` | `hx-001`, `hx-004`, `hx-003` | the same | 1 → 1 |
| `hxa-004` | `hx-002`, `hx-003`, `hx-004` | `hx-002`, `hx-003`, `hx-005`, `hx-001`, `hx-004`, `hx-006` | `hx-002`, `hx-003`, `hx-005` | the same | 0 → 0 |
| `hxa-005` | `hx-005` | none: the embedding fails | none | none | left out |
| `hxb-001` | `hx-004`, `hx-005` | `hx-004`, `hx-005`, `hx-001`, `hx-002`, `hx-003`, `hx-006` | `hx-004`, `hx-005`, `hx-001` | the same | 1 → 1 |
| `hxb-002` | `hx-006` | `hx-003`, `hx-002`, `hx-001`, `hx-004`, `hx-005`, `hx-006` | `hx-003`, `hx-002`, `hx-001` | the same | 0 → 0 |
| `hxb-003` | `hx-001`, `hx-006` | `hx-006`, `hx-001`, `hx-002`, `hx-003`, `hx-004`, `hx-005` | `hx-006`, `hx-001`, `hx-002` | the same | 1 → 1 |

On the retrieved list of six, every gold article of every question with a list is found: `all_found` 7 of 7. On the generation list, 4 of 7 in both runs. The stand-in generation prescribes the same reply and the same token counts for a question whatever its context, so each status and each cost is that of spec 3's table.

**Without a key, nothing spent**

- **AC-001** (covers US1, FR-001, FR-002, FR-006, FR-008, SC-001): `env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness --index harness --stand-in tests/data/stand-in && env -u OPENAI_API_KEY python -m wixqa_rag run make --config tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name base && env -u OPENAI_API_KEY python -m wixqa_rag run make --config tests/data/configs/harness-rerank.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name rerank --baseline "$(ls data/runs | grep -- '-base$')"` → exit code 0; the output of the second run contains `reranking: stand-in-rerank-n6, 6 candidates, first 3 to generation`, `changed parameter: reranking.enabled, false -> "stand-in-rerank-n6"`, `status, all questions: 8 questions, answered 4, no_answer 1, error 1, timeout 1, call_limit 1`, `record check: passed` and `run make: done`; in its `run.json`, `config.reranking.enabled` is `stand-in-rerank-n6`, `config.retrieval.top_k` is 3, and the recipe is stated in full next to the config with N = 6; in its `results.jsonl` the retrieved list and the generation list of each question are those of the table above, and the entry of `hxa-001` records the scores 3, 6, 5, 4, 2, 1 for its candidates `hx-001` to `hx-006` and, for its generation list, the positions 2, 3, 4 in the retrieved list, counted from 1; the output of the first run contains no line that starts with `reranking:`
- **AC-002** (covers US1, FR-009, FR-020, SC-001): the commands of AC-001, followed by `&& python -m wixqa_rag run check --runs-dir data/runs --sets-dir tests/data/sets --run "$(ls data/runs | grep -- '-rerank$')" && python -m wixqa_rag run report --runs-dir data/runs --sets-dir tests/data/sets --run "$(ls data/runs | grep -- '-rerank$')" && python -m wixqa_rag run compare --runs-dir data/runs --sets-dir tests/data/sets --first "$(ls data/runs | grep -- '-base$')" --second "$(ls data/runs | grep -- '-rerank$')"` → exit code 0; the check prints `run check: passed`; the report gives, over all questions, `all_found` 7 of 7 on the retrieved list and 4 of 7 on the generation list; the comparison prints `compared: 7`, `left out: 1` followed by `  hxa-005`, `gained: 1` followed by `  hxa-002`, `lost: 1` followed by `  hxa-001`, and `run compare: done`
- **AC-003** (covers US1, FR-009): the commands of AC-001, then a copy of the record of the second run into `data/runs-edited/` in which the generation list of `hxa-002` is `hx-003`, `hx-001`, `hx-004` and the context and summary are left as they are, followed by `python -m wixqa_rag run check --runs-dir data/runs-edited --sets-dir tests/data/sets --run "$(ls data/runs-edited | grep -- '-rerank$')"` → exit code 1; a `difference:` line names `hxa-002` and states that its generation list is not the first 3 of its reranked order; `run check: failed`. The copy is made by the test with the record of AC-001 and is never placed in `evals/runs/`
- **AC-004** (covers US1, FR-001, FR-002, FR-004, SC-002): the first two commands of AC-001, followed by `&& { env -u OPENAI_API_KEY python -m wixqa_rag run make --config tests/data/configs/harness-rerank-unknown.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name unknown; test $? -eq 2; } && { env -u OPENAI_API_KEY python -m wixqa_rag run make --config tests/data/configs/harness-rerank-n2.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name n2; test $? -eq 2; } && { env -u OPENAI_API_KEY python -m wixqa_rag run make --config tests/data/configs/harness-rerank-k4.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name two --baseline "$(ls data/runs | grep -- '-base$')"; test $? -eq 2; }` → exit code 0; the first refused command prints a `reason:` line that names `reranking.enabled` and `no-such-recipe`; the second a `reason:` line that names `reranking.enabled` and states that its 2 candidates are fewer than k = 3; the third a `reason:` line that names `reranking.enabled` and `retrieval.top_k`; each prints `run make: refused` and no line that starts with `status,`; `data/runs/` holds exactly one directory
- **AC-005** (covers US1, FR-007, SC-003): `python -m pytest -m "not real_data and not paid"` → exit code 0, with no test failed. The selection holds every acceptance test of specs 1, 2, 3 and 004 that needs no provider, unchanged, and the tests of this spec except those of AC-007 and AC-008, which are marked as paid or as needing the runner. So the command fails before this feature is implemented, and it passes only once the record of the experiment run and its result are in the branch, because the tests of AC-009 and AC-010 read them
- **AC-006** (covers US2, FR-004): `python -c "import json, sys; a = json.load(open('evals/configs/baseline-001.json')); b = json.load(open('evals/configs/exp-rerank-n50.json')); assert b['name'] == 'exp-rerank-n50' and a['reranking'] == {'enabled': False} and b['reranking']['enabled'] == 'ce-minilm-l6-n50' and b['retrieval']['top_k'] == 5; [d.pop('name') for d in (a, b)]; a['reranking'].pop('enabled'); b['reranking'].pop('enabled'); sys.exit(0 if a == b else 1)"` → exit code 0

**On the runner, before the paid run, nothing spent**

- **AC-007** (covers US2, FR-016, FR-019): on GitHub Actions, from the pull request of this spec, with the index `wixqa-001` restored as for a run and no provider key in the environment: `env -u OPENAI_API_KEY python -m wixqa_rag rerank check --config evals/configs/exp-rerank-n50.json --set golden-001` → exit code 0; the output contains `recipe: ce-minilm-l6-n50`, `model files: matched`, `pairs: 50`, two lines `round 1: <seconds> seconds` and `round 2: <seconds> seconds`, `scores equal: yes` and `rerank check: done`; no provider is called. When a round takes more than 30 seconds, the output also contains `above half the time limit: yes`, and the owner is told before the paid run

**With the real providers.** This check calls the providers and spends money. It runs on GitHub Actions, started by a person from the pull request of this spec; the owner's go-ahead was given on 2026-11-30 (FR-015). No such run has been made.

- **AC-008** (covers US2, FR-010 to FR-016, SC-004; spends at most 1 US dollar; made once, not repeated by a test suite): `` r=$(sed -n 's/^- Baseline run: `\([^`]*\)`, accepted by the owner on [0-9]\{4\}-[0-9]\{2\}-[0-9]\{2\}\.$/\1/p' PROJECT.md) && test -n "$r" && python -m wixqa_rag run make --config evals/configs/exp-rerank-n50.json --set golden-001 --name exp-rerank-n50 --baseline "$r" `` → exit code 0; the output contains `question set: golden-001 (golden)`, `questions: 200`, `index: wixqa-001`, `reranking: ce-minilm-l6-n50, 50 candidates, first 5 to generation`, `baseline: 20261129T223523Z-baseline`, `changed parameter: reranking.enabled, false -> "ce-minilm-l6-n50"`, a line `bound of a question: 0.00527526`, `audit outcome: passed`, a line that starts with `status, all questions: 200 questions,`, a line `spent_usd:` with a value that is not above `1.00000000`, `record check: passed` and `run make: done`. A run that ends with `run make: stopped` and exit code 3 leaves the record of an incomplete run and does not pass this check

**After the run, nothing spent**

- **AC-009** (covers US2, US3, FR-009, FR-017, FR-020, FR-024, SC-004, SC-006): `` b=$(jq -r '.baselines[] | select(.accepted == "2026-11-30") | .run' evals/baseline.json) && e=$(sed -n 's/^- Experiment run: `\([^`]*\)`$/\1/p' specs/007-exp-reranker/experiment.md) && test "$b" = 20261129T223523Z-baseline && test -n "$e" && python -m wixqa_rag run check && python -m wixqa_rag run check --run "$e" && python -m wixqa_rag run compare --first "$b" --second "$e" `` → exit code 0; `experiment.md` holds exactly one line that starts with `- Experiment run: `; the check of the registry prints `failed runs: 0`, `runs on held-out sets: 0` and `run check: passed`; the check of the run prints `question set: golden-001 (golden)`, `questions: 200`, `baseline: 20261129T223523Z-baseline` and `run check: passed`, and no line that starts with `incomplete run:`; `run.json` of the run names the pipeline config `exp-rerank-n50`, k = 5, `config.experiment` with the baseline `20261129T223523Z-baseline`, the parameter `reranking.enabled`, the baseline value `false` and the value `ce-minilm-l6-n50`, and states that the code did not differ from its commit; in `results.jsonl`, every retrieved list that exists has 50 items and every generation list 5; the comparison prints `compared:`, `left out:`, `gained:`, `lost:` and `run compare: done` *(Changed on 2026-12-03 by spec 010, `specs/010-baseline-k10-judged`, FR-009: the check reads the line `- Former baseline run:` instead of `- Baseline run:`, which names the new baseline since the replacement of 2026-12-03.)* *(Changed on 2026-12-04, issue #37, by the owner's decision of 2026-12-04: the check finds the baseline accepted on 2026-11-30 in `evals/baseline.json` instead of the line `- Former baseline run:` of `PROJECT.md`; `python -m wixqa_rag baseline check` confirms that the two agree. It was: `` b=$(sed -n 's/^- Former baseline run: `\([^`]*\)`, accepted by the owner on 2026-11-30, replaced on [0-9]\{4\}-[0-9]\{2\}-[0-9]\{2\}\.$/\1/p' PROJECT.md) ``.)*
- **AC-010** (covers US3, FR-020, FR-021, SC-005): the commands of AC-009, followed by `&& python -m wixqa_rag run report --run "$b" && python -m wixqa_rag run report --run "$e"` → exit code 0; in section 7 of `experiment.md`, the counts of compared, left out, gained and lost over all questions and the identifiers under gained and lost are those that the comparison printed; gained and lost among the single-article and the multi-article questions add up to those over all questions; and for each run, the `all_found` and mean `share_found` of the generation list and of the retrieved list in the three breakdowns, the status counts, the total cost of answering and the median and 95th percentile of the latency are those of its report *(Changed on 2026-12-03 by spec 010, `specs/010-baseline-k10-judged`, FR-009: through the commands of the check it continues, it reads the line `- Former baseline run:`.)* *(Changed on 2026-12-04, issue #37, by the owner's decision of 2026-12-04: through the commands of the check it continues, it finds the baseline in `evals/baseline.json`, the baseline accepted on 2026-11-30, and no longer reads the line `- Former baseline run:`; the note of 2026-12-03 just before describes what it did until then.)*

## Evidence *(mandatory)*

| Decision or numeric target in this spec | Justified by run | Compared with run |
|---|---|---|
| FR-003: N = 50 candidates | chosen as a starting point, no run | none |
| FR-003: the reranker `cross-encoder/ms-marco-MiniLM-L6-v2` at its pinned revision | the owner's answer of 2026-11-30 among the options of `experiment.md`, section 2; chosen as a starting point, no run | none |
| FR-004: k = 5, unchanged | the value of `20261129T223523Z-baseline` | none |
| FR-022 and experiment document, section 5: the decision rule, relative to the baseline's numbers | `20261129T223523Z-baseline` (its numbers are the reference) | none |
| FR-015: the budget of 1.00 US dollar | owner's decision of 2026-11-29, `PROJECT.md` | none |
| Experiment document, section 2: the estimates of cost and time | estimates from the records of `20261129T223523Z-baseline` and of `wixqa-001`, not measurements | none |

The decision on the reranker is taken after the run, in the experiment document, and the pull request names the run (`Run:`) and the baseline run (`Compared-With:`).

## Assumptions

- The constitution in force is version 1.4.0. This experiment changes one parameter and is compared with the baseline run, as Principle VI requires.
- Spec 004 is merged into `main` before this feature is implemented (FR-018). The baseline is `20261129T223523Z-baseline`, as `PROJECT.md` names it today.
- The reranking setting is the leaf `reranking.enabled` that the baseline run records with the value `false`, and not a new leaf such as `retrieval.rerank`. Spec 2 counts every leaf that is present in only one of two configs as a difference, and the record of the baseline run cannot be edited. A new leaf next to `reranking.enabled: false` would be a second difference, or would leave a record that says "no reranker" for a run with one.
- What the record shows for the one parameter: the baseline run records `reranking.enabled` with the value `false`, so the experiment run records `config.experiment` with `parameter` `reranking.enabled`, `baseline_value` `false` and `value` `ce-minilm-l6-n50`. Spec 2 writes `baseline_value` as `null` only when the baseline does not have the parameter (spec 2, contracts/records.md); that case does not arise here.
- The runtime that executes the model is chosen by the plan (FR-014); the scores may differ in their last digits between runtimes, so the runtime and its version are pinned before the run and recorded with it.
- The reranker sees the passage text as the index stores it, without its url or title; whether a title helps is experiment 2 (spec 005).
- The provider may not return exactly the same question vector twice; no run has measured how often. The repeat run of spec 004 measures the difference between two runs of one config, and its result is read next to this verdict.
- Not part of this feature: a judge or any answer-quality number (spec 4); the other experiments of row 5a; the combination run; a run on a held-out set; any change of the index, the instructions, the layout of the request, k, the limits or the concurrency; training a reranker.

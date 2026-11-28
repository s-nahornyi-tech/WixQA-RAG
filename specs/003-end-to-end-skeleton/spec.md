# Feature Specification: End-to-end skeleton

**Feature Branch**: `003-end-to-end-skeleton`

**Created**: 2026-11-29

**Status**: Draft

**Input**: User description: "End-to-end skeleton (spec 3 of the "Spec order" table in PROJECT.md). For each question of a question set: dense retrieval from the index `wixqa-001`, the index that the audit checks, with the audit gate of spec 1 first; then generation of an answer with the generation model; the result is an answer with its sources. A run over a question set writes a run record in the form fixed by spec 2 (`run.json`, `results.jsonl`, `summary.json` under `evals/runs/<run id>/`) that passes `run check`. The first full run on the golden set `golden-001` becomes the baseline. Owner's decisions that bind this spec: the generation model of the baseline is OpenAI `gpt-6-luna`; one full evaluation run spends at most 1 US dollar, and a run that would spend more stops; the embedding model is `text-embedding-3-small` and the vector store is PostgreSQL with pgvector; commands that need the provider run on GitHub Actions, started by a person, and a paid run starts only with the owner's go-ahead. The skeleton stays primitive: one dense query per question, a fixed k, no reranker, no hybrid search, no query rewriting; improvements come only after the baseline's numbers. Close item 1 of issue #10 (no time limit on the connection to the store) and settle items 4 and 5 of issue #13 (the order of `results.jsonl`; an answered entry needs its context). No judge, no hand labels and no numeric quality target. Acceptance: the run completes and the run file is valid."

## User Scenarios & Testing *(mandatory)*

The person who runs a command is called the *operator* in this spec: the owner, an agent, or a reader of the repository.

This feature builds the first pipeline of the study and the command that makes a run with it. Today the repository holds the dataset pin, the index `wixqa-001` with its audit, three question sets and the means of measuring a run; nothing retrieves from the index and nothing generates an answer. No run exists, the run registry `evals/runs/` is empty, and this spec contains no result number. Every number in it belongs to an example that was written by hand so that the right answer is known in advance.

The pipeline is the most primitive one that answers a question from the index, by the owner's stated preference: every improvement is a later experiment that is compared with the baseline this feature produces. A *run* is one execution of the pipeline on one question set, with its config and its results recorded (glossary of `PROJECT.md`).

**What Principle III of the constitution requires at the baseline.** It requires that every pipeline version is evaluated on the same golden set and that the baseline run of an experiment is on the golden set: the baseline is a run on `golden-001`. About held-out sets it says that a held-out set "is run only at the baseline and at milestones that the owner names". That sentence limits when a held-out set may be run; it does not order a held-out run at the baseline. It forbids choosing a setting on a held-out set and comparing runs on different question sets. So a run on `held-out-001` or on `synthetic-001` at the baseline is allowed and is the owner's choice; User Story 4 and FR-027 carry that choice.

### User Story 1 - Answer the questions of a question set and record the run (Priority: P1)

The operator names a question set, a pipeline config and a name for the run. The index is audited against the dataset and the question set first. Then, for each question of the set in the order of the set, the pipeline searches the index once with the question, passes the passages it found to the generation model, and gets an answer with its sources. When every question has ended, the run is in the run registry as a run record in the form of spec 2, and that record passes the run check.

**Why this priority**: This is the feature. Without a recorded run there is no baseline, and no later decision about retrieval or models has anything to be compared with.

**Independent Test**: With the stand-ins of "Acceptance Checks" in place of the two model providers, make a run on the example question set of eight questions. The command needs no key. The record passes the run check, and its statuses, lists, retrieval numbers and cost equal the numbers determined by hand from the example's table.

**Acceptance Scenarios**:

1. **Given** a complete index, a question set that passes its check and a config, **When** the operator makes a run, **Then** the audit of the index with that question set is made before anything is retrieved, and its result is part of the run record.
2. **Given** a question, **When** the pipeline answers it, **Then** the index is searched once, the k most similar passages are passed to the generation model in the order in which they were found, and the entry of the question holds the retrieved list, the generation list, the context exactly as it was passed, the answer with its hash, the sources, the token counts, the cost and the latency.
3. **Given** a run in which every question has ended, **When** the command finishes, **Then** the registry holds one new record with the three files of spec 2, the record passes the run check, and the command prints the run identifier, the question set with its role, the count of each status and what the run spent.
4. **Given** an index whose audit does not pass or cannot be carried out, **When** the operator makes a run, **Then** nothing is retrieved, no model is called, no record is written, and the command states the audit's outcome.
5. **Given** the same example, config and stand-ins, **When** the run is made a second time, **Then** the second record has the same status, the same lists, the same context, the same answer and the same token counts for every question; it differs in its identity and its latencies.
6. **Given** a held-out set, **When** the operator makes a run on it, **Then** the command and the record name the set and state that it is a held-out set.

---

### User Story 2 - Every way a question can end is recorded apart, and nothing waits without a limit (Priority: P2)

A question of a run ends in exactly one of the five statuses of the constitution: the pipeline answered, it stated that it cannot answer, it met an error, the time limit for one question passed, or the limit on model calls for one question was exhausted. The operator sees the count of each. No step waits without a limit: neither a model call, nor a search, nor the connection to the vector store.

**Why this priority**: A timeout, an error and a wrong document call for different fixes (Principle VII). A run of 200 questions that hangs on one of them, or that counts a provider failure as a retrieval miss, gives numbers that cannot be used. This story also closes item 1 of issue #10: until now a store that does not answer made the audit wait for the operating system's limit.

**Independent Test**: The stand-ins prescribe one cause for each status. The run on the example ends with every status present, each on the question that was prescribed for it. A vector store that accepts a connection and never answers ends the audit and the run as not carried out within the limit.

**Acceptance Scenarios**:

1. **Given** a question whose passages do not contain the answer, **When** the generation model replies with the agreed sentence, **Then** the question has the status `no_answer`, and its lists, its context and that sentence are recorded.
2. **Given** a question for which a model call fails in a way that is not tried again, **When** the run goes on, **Then** the question has the status `error`, the lists that did not come into being are recorded as absent, and the next question is asked.
3. **Given** a question whose answer does not arrive within the time limit for one question, **When** the limit passes, **Then** the question has the status `timeout`, its latency is about the limit, and what existed by then is recorded.
4. **Given** a question whose model call fails temporarily again and again, **When** the limit on calls for one question is reached, **Then** the question has the status `call_limit`.
5. **Given** a question that failed before its lists existed, **When** the run is reported, **Then** the question is counted under its status and is not a retrieval miss.
6. **Given** a vector store that does not answer, **When** the operator audits an index or makes a run, **Then** the command ends as not carried out within the limit for connecting and states the reason.

---

### User Story 3 - A run never spends more than its budget (Priority: P3)

A run has a budget in US dollars: 1.00 by the owner's decision of 2026-11-29. Before every call to a model the run compares what it has spent with what the call can cost at most. A run that would spend more than its budget stops before that call and says so.

**Why this priority**: The owner's limit has to hold without anybody watching the run. It is third because it needs the pipeline and the cost of a call.

**Independent Test**: With stand-ins whose prices and token counts are prescribed, make a run with a budget that is enough for three questions. The run stops before the fourth, reports three questions and what it spent, and spends no more than its budget.

**Acceptance Scenarios**:

1. **Given** a run whose next model call could take its spending over the budget, **When** the run reaches that call, **Then** the call is not made, the run stops, and the command reports the budget, what was spent and how many questions had ended.
2. **Given** a run that stopped for its budget, **When** the operator looks at the run registry, **Then** the stop is recorded as FR-020 says. That requirement is open until the owner answers; under the recommended answer the registry holds no record of that run.
3. **Given** a request for a budget above 1.00 US dollar, **When** the operator makes the run, **Then** the request is refused before anything is spent.
4. **Given** a budget that is enough, **When** the run ends, **Then** what the command reports as spent is not above the budget and not below the cost that the record gives.

---

### User Story 4 - The baseline (Priority: P4)

With the owner's go-ahead, the operator makes the run of the config `baseline-001` on the golden set `golden-001` with the index `wixqa-001`, on GitHub Actions. The first such run that completes, passes the run check and is accepted by the owner is the baseline: the reference point of every later experiment. The same config is run on the held-out sets as far as the owner decides (FR-027).

**Why this priority**: It is the purpose of the first three stories and comes last because it needs all of them, real data and money.

**Independent Test**: After the run, the registry passes its check, and the report of the baseline names `golden-001`, 200 questions with one status each, both retrieval metrics in the three breakdowns, a cost of answering that is not above 1 US dollar, and the latency.

**Acceptance Scenarios**:

1. **Given** the owner's go-ahead, **When** the operator makes the run of `baseline-001` on `golden-001`, **Then** the run ends with a record of 200 entries that passes the run check, and its cost is not above 1 US dollar.
2. **Given** the baseline record, **When** a reader opens it, **Then** the config names the dataset revision, the question set with its fingerprint, the index, both models, the prompt, every retrieval setting, the limits, the wait before a further attempt, the concurrency and the prices, and nothing else is needed to repeat the run.
3. **Given** no go-ahead of the owner, **When** an agent reaches a command that calls a model provider, **Then** the agent stops and asks; no workflow that receives the provider key starts by itself.
4. **Given** a completed run that the owner does not accept as the baseline, for example because the provider failed on many questions, **When** a new run is made, **Then** the first record stays in the registry as it is, and the new run has its own identifier.

---

### Edge Cases

- What happens when the index holds fewer passages than k? Every passage is retrieved, and the lists are shorter than k.
- What happens when several of the k passages come from one article? Every passage is passed to generation. The lists hold that article's id once per passage, as spec 2 records lists, and the metrics count the article once.
- What happens when two passages are equally similar to a question? The order is still fixed: FR-003 names the rule.
- What happens when the generation model returns no text? The output cannot be read: the status is `error`.
- What happens when the answer is cut off at the limit on output tokens? A text that is not empty is an answer: the status is `answered`, and the entry states that the answer was cut off. The command reports the number of such answers.
- What happens when the answer contains the agreed sentence among other text? The status is `answered`. Only an answer that consists of that sentence is `no_answer`.
- What happens when a reply arrives after the time limit of its question has passed? It is ignored. The entry was already written with the status `timeout`.
- What happens when a failure concerns the run and not one question: the provider rejects the key, or does not know the model? The run ends as not carried out and writes no record. Counting it as an `error` on every question would put a record of 200 errors into the registry for good.
- What happens when a model call ends without token counts, as a call that timed out does? The record holds the token counts that were reported, so it may show less than the provider charges. For the budget such a call counts with the most it can cost (FR-021), and the command reports the number of such calls.
- What happens when the run is interrupted, for example because the machine stops? The registry holds no record of it. The run is made again from the first question, under a new identifier, with a new go-ahead when it spends money. This feature does not continue an interrupted run.
- What happens when the name and the start second give a run identifier that the registry already holds? The run is refused before anything is retrieved.
- What happens when the config names another embedding model than the one the index was built with? The run is refused: a question has to be embedded by the model of the index.
- What happens when the config lacks the price of a model it names? The run is refused before any call: without the price neither the cost nor the budget can be computed.
- What happens when the local copy of the dataset is absent, or the question set does not pass its check? The run is not carried out and states the reason, as the audit of spec 2 does.
- What happens when every question of a run fails for a cause that is not about the run as a whole, for example a provider outage in the middle? The run completes, and its record is valid: it shows the failures by status. Whether such a run is the baseline is the owner's decision (FR-026).

## Requirements *(mandatory)*

### Functional Requirements

**The pipeline**

- **FR-001**: For one question the pipeline MUST do exactly this: embed the question once, search the index once, pass the passages found to the generation model in one request, and return the answer with its sources. It has no reranker, no keyword or hybrid search, no rewriting or splitting of the question, no second search, and no tool that the model can call. Each of these is a candidate for a later experiment (`PROJECT.md`, "Spec order").
- **FR-002**: Everything that the pipeline does with a question MUST follow from one *pipeline config*: a document kept in the repository, so that what a paid run will do can be read before it starts. A run copies the config into its record. The config of the baseline is `baseline-001`:

  | Parameter | Value in `baseline-001` | Origin |
  |---|---|---|
  | Index | `wixqa-001` | Spec 1; the index that the audit checks |
  | Embedding model for questions | `text-embedding-3-small`, the model that the index was built with | Decided in `PROJECT.md` |
  | Similarity | Cosine similarity; exact comparison with every passage of the index | Starting point |
  | k: passages retrieved for one question | 5 | Starting point |
  | Reranking | None | Owner's preference: the primitive pipeline first |
  | Passages passed to generation | All k, in the order retrieved, each whole as the index stores it | Starting point |
  | Generation model | OpenAI `gpt-6-luna` | Owner's decision of 2026-11-29 |
  | Reasoning effort of the generation model | Open: the question in FR-005 | Open |
  | Temperature and other randomness settings | Not sent; the provider's behaviour for the model applies | Starting point |
  | Limit on output tokens of one answer | 1,000 | Starting point |
  | Instructions and layout of the request | The texts of FR-005 | Starting point |
  | Sentence for "cannot answer" | `I don't know.` | Starting point |
  | Time limit for one question | 60 seconds | Starting point |
  | Limit on model calls for one question | 4 | Starting point |
  | Wait before a further attempt of a model call | 2 seconds | Starting point |
  | Concurrency | 1: one question at a time | Starting point |
  | Seeds | None: the pipeline draws nothing at random | Follows from FR-001 |
  | Limit for connecting to the vector store | 10 seconds | Starting point; closes issue #10, item 1 |
  | Prices | Those the provider publishes for the two models on the day of the plan | Checked in the plan, with source and day |

  "Starting point" means: chosen as a starting point, no run (Principle X). No value of this table is a finding.
- **FR-003**: Retrieval MUST embed the text of the question, as published, with the embedding model recorded in the build record of the index, and MUST return the k passages of the index that are most similar to it, most similar first. The comparison is exact: every passage of the index takes part, and no approximate search is used. Passages of equal similarity are ordered by article id and then by their position in the article. A run whose config names another embedding model than the index's build record MUST be refused.
- **FR-004**: The *retrieved list* of a question is the article ids of the passages that retrieval returned, one per passage, in order. Nothing reorders or cuts the passages between retrieval and generation, so the *generation list* is the same list. Both MUST be recorded for every question, and both sets of retrieval numbers are reported (constitution, "Metric Definitions"). Each list is recorded from what the pipeline actually used: the retrieved list from what the search returned, the generation list from the passages that were placed in the request.
- **FR-005**: The request to the generation model MUST consist of the instructions and of one message, and of nothing else.

  The instructions of `baseline-001`:

  ```text
  You answer questions from users of Wix, a website builder. Use only the help-center passages given in the message. When the answer is a procedure, give the steps in order. Do not add anything that the passages do not say. If the passages do not contain what is needed to answer the question, reply with exactly this sentence and nothing else: I don't know.
  ```

  The message is the *context*, an empty line, and the line of the question:

  ```text
  Passages:

  [1] <url of the article of the first passage>
  <text of the first passage>

  [2] <url of the article of the second passage>
  <text of the second passage>

  Question: <the question, as published>
  ```

  The context is the text from `Passages:` to the end of the last passage. The request carries the limit on output tokens and the reasoning effort of the config; it carries no temperature, no other randomness setting and no seed. The reasoning effort of `baseline-001` is [NEEDS CLARIFICATION: which reasoning effort does the baseline use? The provider's page for `gpt-6-luna`, read on 2026-11-29, lists the settings none, low, medium, high, xhigh and max, with medium as the default; the plan checks this again. A: `none`, the model answers without a reasoning step: the most primitive, the cheapest and the fastest setting, and a higher effort is a later experiment. B: `low`. C: `medium`, the provider's default on that day. Recommended: A]. The value is written into the config in any case, so that a change of the provider's default cannot change the pipeline unnoticed.
- **FR-006**: The answer is the text that the generation model returned, recorded as returned. An answer that, with the white space at its two ends removed, is exactly the sentence for "cannot answer" gives the status `no_answer`; every other answer that is not empty gives the status `answered`. The *sources* of an answered question are the articles of its generation list, each once, in the order of their first passage, each with its id and its url. The model is not asked to name the passages it used.

**How a question ends**

- **FR-007**: Every question of a run MUST end in exactly one of the five statuses of the constitution, by these causes:

  | Status | Cause in this pipeline |
  |---|---|
  | `answered` | The generation model returned a text that is not empty and is not the sentence for "cannot answer" |
  | `no_answer` | The generation model returned the sentence for "cannot answer" |
  | `error` | A model call failed in a way that is not tried again; the search of the index failed; or the generation model returned no text |
  | `timeout` | The time limit for one question passed before the question ended |
  | `call_limit` | A model call failed temporarily, and the limit on model calls for one question was reached |

  A failure that concerns the run as a whole (the provider rejects the key or does not know the model) ends the run as not carried out and is not a status of a question.
- **FR-008**: A *model call* is one request to the embedding provider or to the generation provider, whatever its outcome. A call that fails temporarily (the provider reports a rate limit, an overload or an error on its side, or the connection breaks) MUST be made again after a wait, as long as the number of calls made for the question is below the limit on model calls and the time limit has not passed. Every other failure is not tried again. A question that is answered at the first attempt needs two calls. The search of the index is not a model call.
- **FR-009**: The time limit for one question MUST cover everything between the moment the pipeline receives the question and the moment it returns: the calls, the waits between them and the search. When it passes, what is under way is abandoned, and the question ends as `timeout`. The latency of a question is the wall-clock time between the same two moments (constitution, "Latency").
- **FR-010**: The entry of a question MUST hold the ten fields of spec 2 and, in addition: for each item of the retrieved list, the position of the passage in its article and its similarity to the question; the sources of an answered question; the identifier of the generation model as the provider reported it; whether the answer was cut off at the limit on output tokens; the number of model calls made; and, for a question that failed, a short reason that contains no secret. What exists for each status:

  | Status | Retrieved list | Generation list and context | Answer |
  |---|---|---|---|
  | `answered`, `no_answer` | Recorded | Recorded | Recorded, with its hash |
  | `error`, `timeout`, `call_limit` | Recorded when the search had returned, otherwise absent | Recorded when a request to the generation model had been sent, otherwise absent | Absent |

  The token counts are those that the providers reported for the calls of the question, summed per model. The embedding model is one of the models: its tokens are counted and priced like those of the generation model.

**The run**

- **FR-011**: A run MUST be made on exactly one question set, named by its version, and MUST ask every question of the set once, in the order of the set, with the concurrency of the config.
- **FR-012**: Before a run retrieves anything it MUST establish, in this order, and stop at the first that does not hold: the request and the config are sound (every parameter of FR-002 is present, every model named has a price, the budget is within FR-018); the settings it needs are present; the dataset copy passes its check and the question set passes its check against it; the audit of the index with the run's question set, made through the gate of spec 1, has the outcome passed (Principle I). A run whose audit failed or was not carried out retrieves nothing, calls no model and writes no record; the command states the audit's outcome and its differences or its reason.
- **FR-013**: A run that asked every question MUST write one run record in the form of spec 2: the identity and the config, one entry per question in the order of the set, and the summary, which is the document that the one computation of spec 2 gives, with the audit result of FR-012. The record MUST enter the registry only as a whole and only when it passes the run check; until then the registry does not show the run. No command of this feature changes a file of a record that exists.
- **FR-014**: The identifier of a run is formed as spec 2 requires, from the start time and a name that the operator gives. The record names the commit of the code. A run that is written to the study's registry `evals/runs/` MUST be refused when the code differs from that commit.
- **FR-015**: The config in the record MUST hold everything needed to repeat the run (constitution, "Run Record Format"): the dataset and its revision, the question set with its role and its fingerprint, the index, both models by the most specific identifier the provider offers, the instructions and the layout of the request, every value of FR-002, and the prices. It names no experiment: this feature makes no experiment run.
- **FR-016**: The cost of an entry and of the run MUST be computed as the constitution and spec 2 define it: the reported token counts multiplied by the prices of the config. Every input token is priced at the model's input price; a lower price that a provider may charge for repeated input is not applied, so the recorded cost is not below what the provider charges for the reported tokens.
- **FR-017**: The command that makes a run MUST print the run identifier, the question set with its role, the number of questions, the index, the outcome of the audit, the count of each status, the number of answers that were cut off, the budget, what the run spent, the number of calls counted at their bound (FR-021), and the outcome of the run check of the record. For a held-out set it MUST also print that the set is a held-out set and that its questions are not used to choose a setting.

**The budget**

- **FR-018**: Every run MUST have a budget in US dollars. Without a request it is 1.00, the owner's limit of 2026-11-29 for one full evaluation run. The operator may ask for a lower budget. A request above 1.00 MUST be refused: the limit is raised only by a new decision of the owner, which amends this requirement. The budget is recorded with the run, apart from the parameters of the config that an experiment is compared on: it changes no answer of a run that completes.
- **FR-019**: Before every model call the run MUST compute the *bound* of the call: an upper limit of its input tokens multiplied by the model's input price, plus the limit on output tokens multiplied by the model's output price; for an embedding call the second part is zero. When what the run has spent plus the bound is above the budget, the call MUST NOT be made, and the run stops. What a run spends is therefore never above its budget, provided the bound holds; the plan states how the upper limit of the input tokens is obtained and why it holds.
- **FR-020**: A run that stopped for its budget [NEEDS CLARIFICATION: how is the stop recorded? The five statuses of the constitution describe how the pipeline ended on a question; a question that was never asked has none of them, and a run record needs one entry with a status for every question of the set. A: no run record. The run is not in the registry; the command ends with the verdict "stopped" and reports the budget, what was spent and the number of questions that had ended; what the run had produced is kept outside the registry for reading. No status is invented, and the registry holds complete runs only. B: a run record is written, and every question that was not asked gets the status `error`. No new status, but a question that was never asked is counted with real errors, which Principle VII is there to prevent. C: a sixth status for "not asked" is added. This amends the constitution ("Metric Definitions", Status) and spec 2 (FR-014, the run check, the summary, the example data). Recommended: A]. The acceptance checks AC-017 and AC-018 are written for answer A.
- **FR-021**: What a run has *spent*, for the budget, is the cost of the reported token counts of its calls, plus the bound of every call that ended without token counts. The command MUST report what was spent and the number of calls counted at their bound. The cost in the record is computed from the reported token counts only (FR-016), so what was spent is never below it.

**No wait without a limit**

- **FR-022**: Every wait on the vector store MUST have a limit: connecting, 10 seconds; a statement of the audit or of a build, 60 seconds; a search made for a question, the time that is left of that question's limit. A store that does not answer within the limit for connecting ends the audit, the audit gate, a build and a run as not carried out, with the reason. This closes item 1 of issue #10 for every command that reaches the store.

**The check of a run record: two rules it learns**

- **FR-023**: The entries of a run record MUST stand in the order of the run's question set. The run check of spec 2 MUST fail, and name the first entry that is out of order, when they do not. This settles item 4 of issue #13: the writer keeps the order, and the check enforces it.
- **FR-024**: An entry with the status `answered` or `no_answer` MUST hold the context that was passed to the generator. The run check of spec 2 MUST fail, and name the question, when such an entry has no context. This settles item 5 of issue #13: the judge of spec 4 checks groundedness against that context (Principle V). The example records of spec 2 already keep both rules.

**Stand-ins for the model providers**

- **FR-025**: A build of an index and a run MUST be able to use *stand-ins* in place of the embedding provider and of the generation provider. A stand-in returns what a directory of files written beforehand prescribes: for a text to embed, its vector and its token count; for a question, what the generation model returns, with its token counts, or how the call fails: at once and for good, temporarily on every attempt, or by not answering in time. With stand-ins a command reads no provider key and spends nothing. The models of a build or a run made with stand-ins carry names that show it. Stand-ins MUST NOT be combined with the pinned dataset or with the study's registry: a build from the pinned dataset and a run written to `evals/runs/` are refused when stand-ins are named, and a run on other data than the pinned dataset is refused for `evals/runs/`.

**The baseline**

- **FR-026**: The *baseline* is the first run of the config `baseline-001` on the golden set `golden-001` with the index `wixqa-001` that completes, passes the run check and is accepted by the owner. The owner's acceptance is recorded in `PROJECT.md` with the run identifier. This spec sets no number that a run has to reach to be accepted (Principle X).
- **FR-027**: At the baseline the config `baseline-001` is run on [NEEDS CLARIFICATION: which question sets are run at the baseline? Principle III allows a held-out run at the baseline and does not order one. A: `golden-001`, `held-out-001` and `synthetic-001`: three runs, each with its own budget of 1.00 US dollar and its own go-ahead. The baseline is the one moment before any setting is chosen on a measurement, and a later held-out run can be compared only with an earlier run on the same set. B: `golden-001` only; a held-out set is first run at a milestone that the owner names. C: `golden-001` and `held-out-001`; `synthetic-001` later. Recommended: A]. A run on a held-out set justifies no decision about the pipeline and is never compared with a run on another set (Principles III and X).
- **FR-028**: A run that calls a model provider MUST be made on GitHub Actions, started by a person, with the provider key read from the repository secret (owner's decision of 2026-11-24). Each such run needs the owner's go-ahead for that run. The record of a run of the study reaches `main` through the pull request of this spec.

**All commands**

- **FR-029**: The command that makes a run MUST end in exactly one of these outcomes, which a program can tell apart: done; stopped for the budget; refused, with the reason; not carried out, with the reason. Something that was not carried out is never reported as done.
- **FR-030**: The provider key and the connection string of the store MUST be read from the environment and MUST NOT appear in a record, in the reason of a failed question or in the output of a command.
- **FR-031**: This feature computes no answer quality. The record of a run holds no judge's number and no label; the judge of spec 4 adds its files to the run's directory later.

### Key Entities *(include if feature involves data)*

- **Pipeline config**: the document that fixes everything the pipeline does with a question; kept in the repository under a name, `baseline-001` for the baseline.
- **Passage**: a piece of one article's text in the index, with the article's id; what retrieval returns.
- **Retrieved list / generation list**: as spec 2 defines them; in this pipeline they are equal.
- **Context**: the text of the passages exactly as it was passed to the generation model.
- **Answer**: the text that the generation model returned, with its hash.
- **Sources**: the articles whose passages were passed to generation, each with its id and its url.
- **Status**: how a question ended; one of the five of the constitution.
- **Model call**: one request to a provider; counted against the limit on calls for one question.
- **Budget**: the most a run may spend, in US dollars.
- **Bound**: the most one model call can cost, computed before the call.
- **Spent**: what a run has used of its budget.
- **Stand-in**: a replacement for a model provider that returns what was prescribed beforehand.
- **Baseline**: the first full run of `baseline-001` on `golden-001` that the owner accepts.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On the example with stand-ins, the run completes, its record passes the run check, and every status, every list, both retrieval metrics in the three breakdowns, the retrieval misses and the cost equal the values determined by hand from the example's table.
- **SC-002**: Each of the five statuses occurs in the example run on the question it was prescribed for, and the counts add up to the size of the question set.
- **SC-003**: With a budget that is enough for three questions of the example, the run stops before the fourth, having spent exactly what the three cost; with a budget that is enough, what the run reports as spent is not above the budget and not below the cost of its record.
- **SC-004**: Two runs of the same example with the same stand-ins give the same result for every question; their pairwise comparison reports nothing gained and nothing lost.
- **SC-005**: A vector store that accepts a connection and never answers ends the audit and the run as not carried out in less than 30 seconds.
- **SC-006**: Each of the two defects that the run check learns, introduced on purpose in an example record, is caught: the check fails and names exactly that defect. The example records of spec 2 still pass.
- **SC-007**: No check on example data needs a provider key, and no command prints a secret.
- **SC-008**: The run of `baseline-001` on `golden-001` is in the registry: 200 entries, each with exactly one status; the record passes the run check; the cost of answering is not above 1 US dollar; the report gives both retrieval metrics on both lists in the three breakdowns, the cost and the latency.
- **SC-009**: Every run that FR-027 names is in the registry and passes the run check, and the registry counts the runs on held-out sets.

No baseline run exists, so this spec states no numeric quality target (Principle X). SC-008 states what the baseline record contains, not what its numbers are.

## Acceptance Checks *(mandatory)*

Each check is one command and the result a reader can observe. Every check fails before the feature is implemented and passes once it is implemented. The testing agent turns each check into an automated acceptance test before any implementation is written (constitution, "Development Workflow"). This section alone names commands; the sections above stay technology-agnostic.

Every command ends with one of three exit codes, as in specs 1 and 2: `0` when it passed or did its work, `1` when a check found a difference, `2` when it was stopped, refused or not carried out. The last line of the output is the verdict line. Before `refused`, `stopped` or `not carried out`, the reason is printed on a line that starts with `reason:`. The command of this feature is `run make`; its verdict lines are `run make: done`, `run make: stopped`, `run make: refused` and `run make: not carried out`. `stopped` is a verdict word that specs 1 and 2 do not have.

`--config FILE` names the pipeline config, `--set V` the question set, `--name NAME` the name in the run identifier, `--budget-usd X` a budget other than the default of 1.00, and `--stand-in DIR` a directory of stand-ins. `--stand-in` is also added to `index build` of spec 1; without it that command does what it does today. The config of the baseline is `evals/configs/baseline-001.json`. Every check starts with the directories under `data/` that it names absent or empty.

**The example data.** Everything below is written by hand for these checks and is not taken from `Wix/WixQA`. The numbers are illustrations with a known answer, not results.

The checks use the example dataset `tests/data/harness/` of spec 2 (six articles, `hx-001` to `hx-006`, each of which is one passage) and its question sets `harness` (golden, eight questions) and `harness-hxc` (held-out, two questions) in `tests/data/sets/`. `tests/data/harness-one-more-article/` is a copy of `tests/data/harness/` under the same dataset name, with one more article, `hx-007`, in the corpus.

`tests/data/stand-in/` prescribes what the two stand-ins return. The embedding stand-in is the model `stand-in-embedding`. It gives the passage of `hx-00i` the vector of six numbers with 1 at position i and 0 elsewhere, and reports 50 tokens for each passage. It gives a question the vector with 3 at the position of the first article of the column "Nearest passages" below, 2 at the second, 1 at the third and 0 elsewhere, and reports 10 tokens; so the three most similar passages of a question are those three, in that order. The generation stand-in is the model `stand-in-generation`.

| Question | Gold articles | Nearest passages | What the stand-ins do | Status | Generation tokens, input / output |
|---|---|---|---|---|---|
| `hxa-001` | `hx-001` | `hx-001`, `hx-002`, `hx-003` | Generation returns the answer prescribed for the question | `answered` | 1000 / 100 |
| `hxa-002` | `hx-002` | `hx-003`, `hx-001`, `hx-004` | Generation returns the answer prescribed for the question | `answered` | 1000 / 100 |
| `hxa-003` | `hx-001`, `hx-003` | `hx-001`, `hx-004`, `hx-003` | Generation returns the answer prescribed for the question | `answered` | 2000 / 200 |
| `hxa-004` | `hx-002`, `hx-003`, `hx-004` | `hx-002`, `hx-003`, `hx-005` | Generation returns `I don't know.` | `no_answer` | 2000 / 5 |
| `hxa-005` | `hx-005` | none: the embedding of the question fails for good, without token counts | Generation is not called | `error` | none |
| `hxb-001` | `hx-004`, `hx-005` | `hx-004`, `hx-005`, `hx-001` | Generation does not answer for 10 seconds | `timeout` | none |
| `hxb-002` | `hx-006` | `hx-003`, `hx-002`, `hx-001` | Generation fails temporarily on every attempt, without token counts | `call_limit` | none |
| `hxb-003` | `hx-001`, `hx-006` | `hx-006`, `hx-001`, `hx-002` | Generation returns the answer prescribed for the question | `answered` | 1500 / 150 |
| `hxc-001` | `hx-001` | `hx-001`, `hx-002`, `hx-003` | Generation returns the answer prescribed for the question | `answered` | 1000 / 100 |
| `hxc-002` | `hx-002` | `hx-002`, `hx-001`, `hx-006` | Generation returns the answer prescribed for the question | `answered` | 1000 / 100 |

`tests/data/configs/` holds four pipeline configs for the example. `harness.json`: the index `harness`, the two stand-in models, k = 3, a limit on output tokens of 300, a time limit for one question of 2 seconds, a limit on model calls of 4, a wait of 0.1 seconds before a further attempt, concurrency 1; `stand-in-embedding` costs 1.00 US dollar per million input tokens, and `stand-in-generation` costs 1.00 per million input tokens and 2.00 per million output tokens. `harness-budget.json`: as `harness.json`, with other prices: `stand-in-embedding` costs nothing, and `stand-in-generation` costs nothing per input token and 10.00 US dollars per million output tokens, so the bound of every generation call is 300 × 10.00 ÷ 1,000,000 = 0.003 and the bound of every embedding call is 0. `harness-no-index.json`: as `harness.json`, with the index `no-such-index`. `harness-other-embedding.json`: as `harness.json`, with the embedding model `other-embedding`.

With `harness.json`, the cost of an entry is its embedding tokens and its generation tokens at those prices: 0.00121 for `hxa-001` and for `hxa-002`, 0.00241 for `hxa-003`, 0.00202 for `hxa-004`, 0 for `hxa-005`, 0.00001 for `hxb-001` and for `hxb-002`, and 0.00181 for `hxb-003`; together 0.00868. `hxa-005` makes one model call; `hxb-002` makes four, one embedding and three attempts at generation. Five calls end without token counts: one of `hxa-005`, one of `hxb-001` and three of `hxb-002`.

With `harness-budget.json`, the first three questions cost 0.001, 0.001 and 0.002. With a budget of 0.006 the run has spent 0.004 when it reaches the generation call of `hxa-004`; 0.004 + 0.003 is above 0.006, so the run stops there. With a budget of 0.05 the run completes: the record gives a cost of 0.00555 (0.001 + 0.001 + 0.002 + 0.00005 + 0.0015), and the run has spent 0.01755, which is that cost plus the bound of the four generation calls that ended without token counts (4 × 0.003).

`tests/data/runs-invalid-003/` is a run registry with three records: a copy of `20261101T100000Z-example-a` of spec 2, which passes the check, and two records that differ from it in their identifier and in one defect each.

| Run | The one defect |
|---|---|
| `20261101T100700Z-other-order` | The entries of `hxa-001` and `hxa-002` stand in the other order |
| `20261101T100800Z-no-context` | The entry of `hxa-001`, whose status is `answered`, has no context |

**The run on the example: no key, nothing spent**

- **AC-001** (covers US1, FR-025, SC-007): `env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness --index harness --stand-in tests/data/stand-in && env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness --index harness --stand-in tests/data/stand-in` → exit code 0; the output contains `articles: 6`; the second build prints `index: harness (already complete)` and `tokens embedded: 0`
- **AC-002** (covers US1, US2, FR-001, FR-007, FR-011, FR-012, FR-013, FR-017, FR-029, SC-001, SC-002, SC-007): `env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness --index harness --stand-in tests/data/stand-in && env -u OPENAI_API_KEY python -m wixqa_rag run make --config tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name harness` → exit code 0; the output contains a line `run:` with a run identifier that ends with `-harness`, `question set: harness (golden)`, `questions: 8`, `index: harness`, `audit outcome: passed`, `status, all questions: 8 questions, answered 4, no_answer 1, error 1, timeout 1, call_limit 1`, `answers cut off: 0`, `calls counted at their bound: 5`, `budget_usd: 1.00000000`, `record check: passed` and `run make: done`; afterwards `data/runs/` holds exactly one directory, named by that run identifier, with the files `run.json`, `results.jsonl` and `summary.json`
- **AC-003** (covers US1, FR-013, FR-015, SC-001): the command of AC-002, followed by `&& env -u DATABASE_URL -u OPENAI_API_KEY python -m wixqa_rag run check --runs-dir data/runs --sets-dir tests/data/sets` → exit code 0; the output of the check contains `runs: 1`, `failed runs: 0`, `runs on golden sets: 1` and `run check: passed`
- **AC-004** (covers US1, US2, FR-003, FR-004, SC-001): the command of AC-002, followed by `&& python -m wixqa_rag run report --runs-dir data/runs --sets-dir tests/data/sets --run "$(ls data/runs)"` → exit code 0; the report contains `generation list, all questions: 7 questions, mean share_found 0.6667, all_found 4 of 7 (0.5714)`, `generation list, single-article: 3 questions, mean share_found 0.3333, all_found 1 of 3 (0.3333)`, `generation list, multi-article: 4 questions, mean share_found 0.9167, all_found 3 of 4 (0.7500)`, the same three lines with `retrieved list` in place of `generation list`, and `retrieval misses: 3`, followed by `  hxa-002`, `  hxa-004` and `  hxb-002`
- **AC-005** (covers US1, FR-010, FR-016, SC-001): the command of AC-004 → the report contains `cost_usd answering, all questions: 8 questions, total 0.00868000, per question 0.00108500`, `cost_usd answering, single-article: 4 questions, total 0.00243000, per question 0.00060750`, `cost_usd answering, multi-article: 4 questions, total 0.00625000, per question 0.00156250` and a line that starts with `latency_seconds, all questions: 8 questions, median`
- **AC-006** (covers US2, FR-007, FR-008, FR-009, FR-010, SC-002): the command of AC-004 with `--per-question` added to the report → the report contains `  hxa-004: no_answer; generation list 2 of 3, all_found 0; retrieved list 2 of 3, all_found 0`, `  hxa-005: error; generation list absent; retrieved list absent`, `  hxb-001: timeout; generation list 2 of 2, all_found 1; retrieved list 2 of 2, all_found 1` and `  hxb-002: call_limit; generation list 0 of 1, all_found 0; retrieved list 0 of 1, all_found 0`
- **AC-007** (covers US1, FR-004, FR-005, FR-006, FR-010): the command of AC-002 → in `results.jsonl` of the run, the entry of `hxa-001` has the status `answered`; both lists are `hx-001`, `hx-002`, `hx-003`; the context starts with `Passages:` and holds the urls and the full texts of the three passages in that order, numbered `[1]` to `[3]`; the answer is the text prescribed for `hxa-001`, and its hash is the SHA-256 of that text; the sources are the three articles in that order, each with its id and its url; the token counts are 10 input tokens for `stand-in-embedding` and 1000 input and 100 output tokens for `stand-in-generation`; the cost is 0.00121; the number of model calls is 2
- **AC-008** (covers US2, FR-006, FR-007, FR-008, FR-009, FR-010): the command of AC-002 → in `results.jsonl` of the run: the entry of `hxa-004` has the answer `I don't know.`, both lists and a context; the entry of `hxa-005` has both lists, the context and the answer absent, no token counts, one model call and a reason; the entry of `hxb-001` has both lists `hx-004`, `hx-005`, `hx-001`, a context, no answer and a latency of at least 2 and below 10 seconds; the entry of `hxb-002` has both lists, no answer and four model calls. The entries stand in the order of the set
- **AC-009** (covers US1, FR-001, FR-003, SC-004): the command of AC-002 with `--name harness-a`, followed by `&&` the same `run make` with `--name harness-b` and by `&& python -m wixqa_rag run compare --runs-dir data/runs --sets-dir tests/data/sets --first "$(ls data/runs | grep -- '-harness-a$')" --second "$(ls data/runs | grep -- '-harness-b$')"` → exit code 0; the comparison contains `compared: 7`, `left out: 1`, followed by `  hxa-005`, `gained: 0`, `lost: 0` and `run compare: done`
- **AC-010** (covers US1, FR-011, FR-017): `env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness --index harness --stand-in tests/data/stand-in && env -u OPENAI_API_KEY python -m wixqa_rag run make --config tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness-hxc --stand-in tests/data/stand-in --runs-dir data/runs --name hxc && python -m wixqa_rag run check --runs-dir data/runs --sets-dir tests/data/sets` → exit code 0; the output of the run contains `question set: harness-hxc (held-out)`, the line `held-out set: its questions are not used to choose a setting`, `status, all questions: 2 questions, answered 2, no_answer 0, error 0, timeout 0, call_limit 0` and `run make: done`; the check prints `runs on held-out sets: 1`

**The gate and the refusals**

- **AC-011** (covers US1, FR-012, FR-029): `mkdir -p data/runs && env -u OPENAI_API_KEY python -m wixqa_rag run make --config tests/data/configs/harness-no-index.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name no-index; test $? -eq 2 && python -m wixqa_rag run check --runs-dir data/runs --sets-dir tests/data/sets` → exit code 0; the output of the run contains a `reason:` line that names the index `no-such-index` and the audit, and `run make: not carried out`; the check prints `runs: 0`
- **AC-012** (covers US1, FR-012): `mkdir -p data/runs && env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness --index harness --stand-in tests/data/stand-in && { env -u OPENAI_API_KEY python -m wixqa_rag run make --config tests/data/configs/harness.json --data-dir tests/data/harness-one-more-article --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name one-more; test $? -eq 2; } && python -m wixqa_rag run check --runs-dir data/runs --sets-dir tests/data/sets` → exit code 0; the output of the run contains `missing from index: 1`, the id `hx-007`, `audit outcome: failed` and `run make: not carried out`; the check prints `runs: 0`
- **AC-013** (covers US1, FR-003): `env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness --index harness --stand-in tests/data/stand-in && env -u OPENAI_API_KEY python -m wixqa_rag run make --config tests/data/configs/harness-other-embedding.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name other-embedding` → exit code 2 and the line `run make: refused`, with a reason that names `other-embedding` and `stand-in-embedding`
- **AC-014** (covers US1, FR-025): `env -u OPENAI_API_KEY python -m wixqa_rag run make --config tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --name harness; test $? -eq 2 && git status --porcelain evals/runs/` → exit code 0; the output contains `run make: refused`, with the reason that a run with stand-ins is not written to `evals/runs`, and nothing after that line: no file under `evals/runs/` is added
- **AC-015** (covers US1, FR-025): `env -u OPENAI_API_KEY python -m wixqa_rag index build --index harness --stand-in tests/data/stand-in` → exit code 2 and the line `index build: refused`, with the reason that stand-ins are not used with the pinned dataset
- **AC-016** (covers US4, FR-002, FR-012, FR-028, FR-030): `env -u OPENAI_API_KEY python -m wixqa_rag run make --config evals/configs/baseline-001.json --set golden-001 --name baseline; test $? -eq 2 && git status --porcelain evals/runs/` → exit code 0; the output contains a `reason:` line that names `OPENAI_API_KEY` and `run make: not carried out`, and nothing after that line. This command cannot spend anything: it has no key

**The budget** (written for answer A of FR-020)

- **AC-017** (covers US3, FR-018, FR-019, FR-020, FR-021, SC-003): `mkdir -p data/runs-budget && env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness --index harness --stand-in tests/data/stand-in && { env -u OPENAI_API_KEY python -m wixqa_rag run make --config tests/data/configs/harness-budget.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs-budget --budget-usd 0.006 --name budget; test $? -eq 2; } && python -m wixqa_rag run check --runs-dir data/runs-budget --sets-dir tests/data/sets` → exit code 0; the output of the run contains `questions ended: 3`, `spent_usd: 0.00400000`, `budget_usd: 0.00600000`, a `reason:` line that names the budget, and `run make: stopped`; the check prints `runs: 0`
- **AC-018** (covers US3, FR-019, FR-021, SC-003): `env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness --index harness --stand-in tests/data/stand-in && env -u OPENAI_API_KEY python -m wixqa_rag run make --config tests/data/configs/harness-budget.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs-budget --budget-usd 0.05 --name enough && python -m wixqa_rag run report --runs-dir data/runs-budget --sets-dir tests/data/sets --run "$(ls data/runs-budget)"` → exit code 0; the output of the run contains `spent_usd: 0.01755000`, `budget_usd: 0.05000000`, `calls counted at their bound: 5` and `run make: done`; the report contains `cost_usd answering, all questions: 8 questions, total 0.00555000, per question 0.00069375`
- **AC-019** (covers US3, FR-018): `env -u OPENAI_API_KEY python -m wixqa_rag run make --config tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs --budget-usd 1.5 --name too-much` → exit code 2 and the line `run make: refused`, with a reason that names the budget `1.5` and the limit `1.00`

**No wait without a limit**

- **AC-020** (covers US2, FR-022, SC-005): `(python -c "import socket, time; s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind(('127.0.0.1', 54329)); s.listen(); time.sleep(40)" &) ; sleep 1; env DATABASE_URL=postgresql://postgres@127.0.0.1:54329/wixqa timeout 30 python -m wixqa_rag index audit --data-dir tests/data/example --index example` → exit code 2, not the 124 with which `timeout` ends a command that is still waiting; the output contains a `reason:` line and `audit: not carried out`. The listener accepts the connection and never answers
- **AC-021** (covers US2, FR-012, FR-022, SC-005): `(python -c "import socket, time; s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind(('127.0.0.1', 54330)); s.listen(); time.sleep(40)" &) ; sleep 1; env -u OPENAI_API_KEY DATABASE_URL=postgresql://postgres@127.0.0.1:54330/wixqa timeout 30 python -m wixqa_rag run make --config tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name no-store` → exit code 2, not 124; the output contains a `reason:` line and `run make: not carried out`

**The two rules that the run check learns**

- **AC-022** (covers US1, FR-023, SC-006): `python -m wixqa_rag run check --runs-dir tests/data/runs-invalid-003 --sets-dir tests/data/sets --run 20261101T100700Z-other-order` → exit code 1, the line `run check: failed`, and a `difference:` line that names `hxa-002` and the order of the question set
- **AC-023** (covers US1, FR-024, SC-006): `python -m wixqa_rag run check --runs-dir tests/data/runs-invalid-003 --sets-dir tests/data/sets --run 20261101T100800Z-no-context` → exit code 1, the line `run check: failed`, and a `difference:` line that names `hxa-001` and the context
- **AC-024** (covers US1, FR-023, FR-024, SC-006): `python -m wixqa_rag run check --runs-dir tests/data/runs-invalid-003 --sets-dir tests/data/sets; test $? -eq 1 && python -m wixqa_rag run check --runs-dir tests/data/runs --sets-dir tests/data/sets` → exit code 0; the first check prints `runs: 3`, `failed runs: 2` and `run check: failed`; the second prints `runs: 4`, `failed runs: 0` and `run check: passed`

**With the real providers.** These checks call the providers and spend money. They run on GitHub Actions, started by a person, and each run of them needs the owner's go-ahead (FR-028). No run has been made: the registry is empty today.

- **AC-025** (covers US1, FR-005, FR-008, FR-016; calls both providers with a budget of 0.01 US dollar): `python -m wixqa_rag index build --data-dir tests/data/example --index example && python -m wixqa_rag run make --config tests/data/configs/example-provider.json --data-dir tests/data/example --sets-dir tests/data/sets --set example --runs-dir data/runs-provider --budget-usd 0.01 --name example-provider && python -m wixqa_rag run check --runs-dir data/runs-provider --sets-dir tests/data/sets` → exit code 0; the output of the run contains `question set: example (golden)`, `questions: 3`, a line that starts with `status, all questions: 3 questions,` and contains `error 0`, `record check: passed` and `run make: done`; the check prints `runs: 1` and `failed runs: 0`. `example-provider.json` is `baseline-001` with the index `example` of spec 1 in place of `wixqa-001`. This check shows, on three questions, that both providers accept the requests of the pipeline before a full run is paid for
- **AC-026** (covers US4, FR-002, FR-026, FR-028, SC-008; spends at most 1 US dollar; made once, not repeated by a test suite): `python -m wixqa_rag run make --config evals/configs/baseline-001.json --set golden-001 --name baseline` → exit code 0; the output contains `question set: golden-001 (golden)`, `questions: 200`, `index: wixqa-001`, `audit outcome: passed`, a line that starts with `status, all questions: 200 questions,`, a line `spent_usd:` with a value that is not above `1.00000000`, `record check: passed` and `run make: done`
- **AC-027** (covers US4, FR-013, FR-014, FR-015, FR-026, FR-031, SC-008; reads the record that AC-026 left and spends nothing): `python -m wixqa_rag run check && for r in evals/runs/*-baseline; do python -m wixqa_rag run report --run "$(basename "$r")"; done` → exit code 0; the check prints `failed runs: 0` and `run check: passed`; the report contains `question set: golden-001 (golden)`, a line that starts with `status, all questions: 200 questions,`, the lines that start with `generation list, all questions:`, `retrieved list, all questions:`, `generation list, single-article:`, `generation list, multi-article:` and `latency_seconds, all questions: 200 questions,`, and a line `cost_usd answering, all questions: 200 questions, total` whose total is not above `1.00000000`; `run.json` of that run names the index `wixqa-001`, the models `gpt-6-luna` and `text-embedding-3-small`, k = 5, the question set `golden-001` with the role `golden`, and no experiment, and states that the code did not differ from its commit; the directory of the run holds the three files and no other
- **AC-028** (covers US4, FR-027, SC-009; written for answer A of FR-027; each run spends at most 1 US dollar and is made once): `python -m wixqa_rag run make --config evals/configs/baseline-001.json --set held-out-001 --name baseline-held-out` and, as a run of its own, `python -m wixqa_rag run make --config evals/configs/baseline-001.json --set synthetic-001 --name baseline-synthetic` → each ends with exit code 0; the output contains `question set: held-out-001 (held-out)` with `questions: 200`, or `question set: synthetic-001 (held-out)` with `questions: 300`, the line `held-out set: its questions are not used to choose a setting`, a line `spent_usd:` with a value that is not above `1.00000000`, and `run make: done`
- **AC-029** (covers US4, FR-027, SC-009; written for answer A of FR-027; reads the records and spends nothing): `python -m wixqa_rag run check && for r in evals/runs/*-baseline-held-out evals/runs/*-baseline-synthetic; do python -m wixqa_rag run report --run "$(basename "$r")"; done` → exit code 0; the check prints `failed runs: 0` and a line `runs on held-out sets:` with a number of at least 2; the two reports contain `question set: held-out-001 (held-out)` with `status, all questions: 200 questions,` and `question set: synthetic-001 (held-out)` with `status, all questions: 300 questions,`

## Evidence *(mandatory)*

No run exists in `evals/runs/`. Every decision of this spec about the pipeline is a starting point; none is a finding, and none rests on a measurement.

| Decision or numeric target in this spec | Justified by run | Compared with run |
|---|---|---|
| FR-002: the generation model `gpt-6-luna` (owner's decision of 2026-11-29) | chosen as a starting point, no run | none |
| FR-002, FR-003: one dense search per question, cosine similarity, exact comparison | chosen as a starting point, no run | none |
| FR-002: k = 5 | chosen as a starting point, no run | none |
| FR-002, FR-004: no reranking; every retrieved passage is passed to generation, whole | chosen as a starting point, no run | none |
| FR-005: the instructions and the layout of the request | chosen as a starting point, no run | none |
| FR-005: the reasoning effort (open until the owner answers) | chosen as a starting point, no run | none |
| FR-002: no temperature sent; a limit of 1,000 output tokens | chosen as a starting point, no run | none |
| FR-002, FR-006: the sentence `I don't know.` and the rule for `no_answer` | chosen as a starting point, no run | none |
| FR-002, FR-008: a time limit of 60 seconds, a limit of 4 model calls and a wait of 2 seconds before a further attempt, for one question; concurrency 1 | chosen as a starting point, no run | none |
| FR-002, FR-022: the limits for waiting on the vector store: 10 seconds for connecting, 60 seconds for a statement | chosen as a starting point, no run | none |
| FR-018: the budget of 1.00 US dollar for one run (owner's decision of 2026-11-29) | the owner's decision, no run | none |

The budget is a limit on spending, not a quality target. This spec states no numeric quality target: no baseline run exists (Principle X). The run recorded while this feature is implemented is named in the pull request (`Run:`, with `Compared-With: none`, because no earlier run exists).

## Assumptions

- Commands are typed in a POSIX shell at the repository root, in the project's Python environment set up as the README describes.
- AC-001 to AC-024 need no provider key and spend nothing; they can run in the checks that start by themselves. Of these, AC-014 to AC-016, AC-019 and AC-022 to AC-024 need no vector store either; AC-020 and AC-021 use a listener in place of the store; the others need the store. AC-025 to AC-029 need the provider key or read what a paid run left; AC-026 to AC-029 also need the pinned dataset and the index `wixqa-001` restored from its recorded snapshot, so nothing is embedded for the index. The plan fixes how the workflows start these checks and how a run record reaches the branch.
- "One full evaluation run" in the owner's budget decision is read as one run in the sense of the glossary: one execution on one question set. Under answer A of FR-027 the three runs at the baseline have a budget of 1.00 US dollar each, 3.00 at most together. If the owner means 1.00 for the three together, FR-018 and FR-027 are changed before approval.
- Whether a run of `baseline-001` fits into 1.00 US dollar is not known: no run exists. The plan gives an estimate from the checked prices and names it an estimate. The budget stop holds in either case.
- The plan checks, with source and day: the prices of both models; the most specific identifier that the provider offers for each; that the limit on output tokens bounds everything the provider charges as output, including tokens spent on reasoning; which reasoning settings the model accepts and whether it accepts a temperature; and an upper limit for the input tokens of a request that holds without calling the provider. If the limit on output tokens does not bound the output, FR-019 cannot hold as written, and the spec is amended before the tasks are written.
- The limit of 1,000 output tokens is chosen for answer A of FR-005. If the owner chooses a reasoning effort that spends output tokens on reasoning, the limit is set again with that answer.
- The generation model is not repeatable word for word: the request carries no seed and no temperature. Repeating a run on the same data gives the same retrieved lists as far as the embedding provider returns the same vectors; the answers can differ. SC-004 is stated for stand-ins, where everything is prescribed.
- The recorded cost prices every input token at the full input price (FR-016). If the provider charges repeated input at a lower price, the recorded cost is above the invoice; it is never below it for the reported tokens.
- The wait before a further attempt of a model call is the same before every attempt (FR-002). A wait that the provider suggests in its reply is not followed.
- The constitution leaves the keys of the config objects `prompts`, `retrieval`, `reranking`, `context` and `seeds` to this spec (spec 2, contracts/records.md). This spec fixes what the config holds (FR-002, FR-015); the contracts of this spec's plan fix the key names and the names of the additional fields of an entry (FR-010), as the plans of specs 1 and 2 did for their records. Spec 2 allows a later spec to add fields to a record.
- FR-023 and FR-024 add two differences to the run check of spec 2, and FR-025 adds an option to the build command of spec 1. Neither changes what those commands do with the records and the requests of today: every example record of spec 2 keeps both rules, and a build without the option is unchanged. The plan of this spec records the additions in the contracts of specs 1 and 2, as the plan of spec 2 did for the audit. The sentence of spec 2's data model that says the check does not compare the order is replaced there. The owner's approval of this spec covers these additions.
- The new verdict word `stopped` has to be known to the helpers that read verdict lines in the tests and in the workflows. The testing agent and the DevOps agent make that change in their own tasks.
- A run with stand-ins and a run on example data are never written to `evals/runs/`; they go to a directory under `data/`, which version control ignores. The example data of this spec under `tests/data/stand-in/`, `tests/data/configs/`, `tests/data/harness-one-more-article/` and `tests/data/runs-invalid-003/` is written for the acceptance checks and is not taken from `Wix/WixQA`. The example data of specs 1 and 2 stays as it is.
- Stand-ins exist for the checks of this repository only. They are not support for other providers (constitution, "Scope and Non-Goals").
- The constitution, under "Stack", still says that the generation model is an open decision; `PROJECT.md` records it as decided on 2026-11-29. The two files disagree on this point. The spec agent prepares the amendment that brings the constitution in line, and the owner approves it; until then this spec follows the owner's recorded decision.
- The constitution's workflow asks for an evaluation run that is "compared pairwise with the previous run". No earlier run exists, so the baseline is compared with none.
- Not part of this feature: a judge, hand labels and any answer-quality number (spec 4); an experiment run and the option that names a baseline run (spec 5); an API or a UI (spec 6); a command that prints one answer for reading; asking a single question that is not in a question set; continuing an interrupted or stopped run; a separate record of how the latency of a question divides between retrieval and generation.
- Items 2 and 3 of issue #10 and items 1 to 3 and 6 to 8 of issue #13 are not settled here.

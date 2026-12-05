# Feature Specification: End-to-end skeleton

**Feature Branch**: `003-end-to-end-skeleton`

**Created**: 2026-11-29

**Status**: Approved by the owner on 2026-11-29

**Input**: User description: "End-to-end skeleton (spec 3 of the "Spec order" table in PROJECT.md). For each question of a question set: dense retrieval from the index `wixqa-001`, the index that the audit checks, with the audit gate of spec 1 first; then generation of an answer with the generation model; the result is an answer with its sources. A run over a question set writes a run record in the form fixed by spec 2 (`run.json`, `results.jsonl`, `summary.json` under `evals/runs/<run id>/`) that passes `run check`. The first full run on the golden set `golden-001` becomes the baseline. Owner's decisions that bind this spec: the generation model of the baseline is OpenAI `gpt-6-luna`; one full evaluation run spends at most 1 US dollar, and a run that would spend more stops; the embedding model is `text-embedding-3-small` and the vector store is PostgreSQL with pgvector; commands that need the provider run on GitHub Actions, started by a person, and a paid run starts only with the owner's go-ahead. The skeleton stays primitive: one dense query per question, a fixed k, no reranker, no hybrid search, no query rewriting; improvements come only after the baseline's numbers. Close item 1 of issue #10 (no time limit on the connection to the store) and settle items 4 and 5 of issue #13 (the order of `results.jsonl`; an answered entry needs its context). No judge, no hand labels and no numeric quality target. Acceptance: the run completes and the run file is valid."

## Clarifications

### Session 2026-11-29

- Q: How is a run that stopped at its budget recorded? → A: With a sixth status. A question that was never asked because the run stopped at its budget has the status `not_asked`, and the run record is written, with that status for every such question. The constitution is amended for it (version 1.3.0), and so are the documents of spec 2; the section "Changes to the constitution and to earlier specs" lists every sentence. Owner's answer of 2026-11-29 (FR-007, FR-019, FR-020, FR-033, FR-034).
- **Confirmed by the owner with the approval of this spec on 2026-11-29**: a consequence that the answer above does not state and that this spec adds as a requirement (FR-032). A run with at least one `not_asked` question is *incomplete*. It cannot become the baseline, it cannot be the baseline of an experiment, and a comparison with it is refused. The reason: a run asks its questions in the order of the set, so the questions of an incomplete run are the first of the set and not a fair part of it; in `golden-001` they would be mostly questions of one of the two parts. Spec 2 could also be read so that the comparison simply leaves the unasked questions out, as it leaves out every question without a generation list; that reading was not taken, because it would give gained and lost counts on a one-sided part of the set under the name of the whole set.
- Q: Which question sets are run at the baseline? → A: `golden-001` only. No run on a held-out set is part of this spec; a held-out set is first run at a milestone that the owner names. Owner's answer of 2026-11-29 (FR-027).
- Q: Which reasoning effort does the generation model use at the baseline? → A: `none`: the model answers without a reasoning step. A higher effort is a later experiment. The plan checks the provider's documentation again, with source and day. Owner's answer of 2026-11-29 (FR-002, FR-005).
- The dates of the owner's decisions and answers in this spec are the owner's local dates.
- The budget of 1.00 US dollar is read as the budget of one run, which is one execution on one question set. With one run at the baseline, the other reading no longer arises.

### Session 2026-11-29, after the approval

Six clarifications made after the owner approved the spec, all on the same day. None changes a value of the pipeline. The first three, the fifth and the sixth change no acceptance check; the fourth corrects one, AC-034, and with it FR-026, SC-008 and User Story 4.

- Q: The plan found that the provider, by default, caches the input of a request and bills the part it writes to its cache at 1.25 times the input price, and that a request without a named service tier takes the tier of the project's settings, which can cost more than the standard one. Either would make the provider's charge higher than the recorded cost, against FR-016, and the bound of FR-019 too low. Does the request carry two more settings: prompt caching off, and the standard service tier? → A: Yes, both. The request names them, and the config records them. Owner's answer of 2026-11-29 (FR-002, FR-005).
- Q: The record of a run names the commit of the code (FR-014). What happens when the command does not run in a Git checkout, so that no commit can be read, for a run into another registry than `evals/runs/`? → A: The owner decided on 2026-11-29: the run is not carried out, whatever registry it is for, with the reason `the commit of the code cannot be read`, before any provider is called. A run that cannot name its code cannot be repeated, and nothing is spent on it. `index build` already ends this way (spec 1).
- A correction of wording in FR-019, with the owner's agreement of 2026-11-29: the bound of a question was said to follow "from the config and the index alone". It follows from the config, the index and the question set, with the corpus that the index was built from: the longest question and the longest article address are part of the largest request. All of these are known before the first question, and no provider is called for them, which is what the sentence was there to say.
- Q: The testing agent found that AC-034, the check that reads the record of the baseline, contradicted the spec in three places. It required that the check of the registry prints no line `incomplete runs:`, while the record of a baseline attempt that stopped at its budget stays in `evals/runs/` (FR-020, User Story 4). It required that the directory of the run holds the three files and no other, while the judge of spec 4 adds its files there later (FR-031). It found the run by the pattern `evals/runs/*-baseline`, which names no single run when there are two attempts or when a second attempt has another name. How does the check find the baseline, and what does it require? → A: The owner's answer of 2026-11-29 (answer "A"). The baseline is the run whose identifier is recorded in `PROJECT.md` after the owner accepts it, in one line of a fixed form that a command can read (FR-026). AC-034 checks that this run is complete, passes the check of its record, is a run on `golden-001` and spent no more than its budget; it no longer requires that the registry holds no incomplete run. The directory of the run holds the three files of a run record, and a further file there does not fail the check. The check of the registry as a whole still passes, and the registry still holds no run on a held-out set (SC-010). Changed with this answer: FR-026, SC-008, User Story 4 (the independent test and a fifth scenario) and AC-034. No value of the pipeline, no other requirement and no other check changes.
- Q: The code review found that a question whose embedding succeeds only at the last allowed call could still send the generation request, one call above the call limit. Which status does such a question get? → A: The owner decided on 2026-11-29: no call is ever sent beyond `max_calls` (FR-008); when the embedding has used every call, the request is not sent and the question ends as `call_limit`, with its lists and its context.
- Q: The second review found that a run with stand-ins, or from changed code, can be written to a directory inside `evals/runs/`, such as `evals/runs/sub`. Is such a directory part of the study's registry for FR-014 and FR-025? → A: The owner decided on 2026-11-29: no. The study's registry is the directory `evals/runs` itself, under any spelling of its path; a directory inside it is another registry. A record written there is not a record of the study's registry, and the check of the study's registry (`run check` without `--runs-dir`) fails on such a directory, so it cannot pass unseen; the check of the worktree in CI also refuses it.

## User Scenarios & Testing *(mandatory)*

The person who runs a command is called the *operator* in this spec: the owner, an agent, or a reader of the repository.

This feature builds the first pipeline of the study and the command that makes a run with it. Today the repository holds the dataset pin, the index `wixqa-001` with its audit, three question sets and the means of measuring a run; nothing retrieves from the index and nothing generates an answer. No run exists, the run registry `evals/runs/` is empty, and this spec contains no result number. Every number in it belongs to an example that was written by hand so that the right answer is known in advance.

The pipeline is the most primitive one that answers a question from the index, by the owner's stated preference: every improvement is a later experiment that is compared with the baseline this feature produces. A *run* is one execution of the pipeline on one question set, with its config and its results recorded (glossary of `PROJECT.md`).

**What Principle III of the constitution requires at the baseline.** It requires that every pipeline version is evaluated on the same golden set and that the baseline run of an experiment is on the golden set: the baseline is a run on `golden-001`. About held-out sets it says that a held-out set "is run only at the baseline and at milestones that the owner names". That sentence limits when a held-out set may be run; it does not order a held-out run at the baseline. It forbids choosing a setting on a held-out set and comparing runs on different question sets. So a run on `held-out-001` or on `synthetic-001` at the baseline is allowed and is the owner's choice. The owner decided on 2026-11-29 that only `golden-001` is run at the baseline (FR-027).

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

A question that the pipeline received ends in exactly one of five statuses: the pipeline answered, it stated that it cannot answer, it met an error, the time limit for one question passed, or the limit on model calls for one question was exhausted. The operator sees the count of each. The sixth status, `not_asked`, belongs to User Story 3. No step waits without a limit: neither a model call, nor a search, nor the connection to the vector store.

**Why this priority**: A timeout, an error and a wrong document call for different fixes (Principle VII). A run of 200 questions that hangs on one of them, or that counts a provider failure as a retrieval miss, gives numbers that cannot be used. This story also closes item 1 of issue #10: until now a store that does not answer made the audit wait for the operating system's limit.

**Independent Test**: The stand-ins prescribe one cause for each of the five statuses. The run on the example ends with each of the five present, each on the question that was prescribed for it. A vector store that accepts a connection and never answers ends the audit and the run as not carried out within the limit.

**Acceptance Scenarios**:

1. **Given** a question whose passages do not contain the answer, **When** the generation model replies with the agreed sentence, **Then** the question has the status `no_answer`, and its lists, its context and that sentence are recorded.
2. **Given** a question for which a model call fails in a way that is not tried again, **When** the run goes on, **Then** the question has the status `error`, the lists that did not come into being are recorded as absent, and the next question is asked.
3. **Given** a question whose answer does not arrive within the time limit for one question, **When** the limit passes, **Then** the question has the status `timeout`, its latency is about the limit, and what existed by then is recorded.
4. **Given** a question whose model call fails temporarily again and again, **When** the limit on calls for one question is reached, **Then** the question has the status `call_limit`.
5. **Given** a question that failed before its lists existed, **When** the run is reported, **Then** the question is counted under its status and is not a retrieval miss.
6. **Given** a vector store that does not answer, **When** the operator audits an index or makes a run, **Then** the command ends as not carried out within the limit for connecting and states the reason.

---

### User Story 3 - A run never spends more than its budget (Priority: P3)

A run has a budget in US dollars: 1.00 by the owner's decision of 2026-11-29. Before the pipeline receives a question, the run compares what it has spent with the most that the question can cost. A run that would spend more than its budget stops there. Its record is still written: every question that was not asked has the status `not_asked`, and the run is *incomplete*. An incomplete run is kept as a record of what happened and of what was spent, and it is never used as a measurement of the whole question set.

**Why this priority**: The owner's limit has to hold without anybody watching the run, and money that was spent has to leave a record. It is third because it needs the pipeline and the cost of a call.

**Independent Test**: With stand-ins whose prices and token counts are prescribed, make a run with a budget that is enough for three questions. The run stops before the fourth and spends no more than its budget; its record passes the run check, holds three answered questions and five with the status `not_asked`, and is named incomplete by the report, by the check and by the registry. A comparison with it is refused.

**Acceptance Scenarios**:

1. **Given** a run whose next question could take its spending over the budget, **When** the run reaches that question, **Then** the pipeline does not receive it, the run stops, and the command reports the budget, what was spent, and how many questions were asked and not asked.
2. **Given** a run that stopped at its budget, **When** the operator looks at the run registry, **Then** the registry holds the record of that run; the record passes the run check; every question from the one at which the run stopped to the end of the set has the status `not_asked`, with no list, no context, no answer, no token count and no latency, and a cost of zero.
3. **Given** an incomplete run, **When** the operator asks for its report, **Then** the report states that the run is incomplete and how many questions were asked, counts `not_asked` apart from the other statuses, and counts no such question as a retrieval miss.
4. **Given** an incomplete run, **When** the operator compares it with another run, or checks an experiment run that names it as its baseline, **Then** the comparison is refused and the check of the experiment fails, each naming the run as incomplete.
5. **Given** a request for a budget above 1.00 US dollar, or for a budget that does not cover one question, **When** the operator makes the run, **Then** the request is refused before anything is spent and nothing is recorded.
6. **Given** a budget that is enough, **When** the run ends, **Then** what the command reports as spent is not above the budget and not below the cost that the record gives.

---

### User Story 4 - The baseline (Priority: P4)

With the owner's go-ahead, the operator makes the run of the config `baseline-001` on the golden set `golden-001` with the index `wixqa-001`, on GitHub Actions. The first such run that is complete, passes the run check and is accepted by the owner is the baseline: the reference point of every later experiment. At the baseline no held-out set is run (FR-027).

**Why this priority**: It is the purpose of the first three stories and comes last because it needs all of them, real data and money.

**Independent Test**: After the run and the owner's acceptance, `PROJECT.md` names the baseline in one line, the registry passes its check, and the report of the baseline names `golden-001`, 200 questions with one status each, both retrieval metrics in the three breakdowns, the cost of answering and the latency; the record states what the run spent, which is not above 1 US dollar.

**Acceptance Scenarios**:

1. **Given** the owner's go-ahead, **When** the operator makes the run of `baseline-001` on `golden-001`, **Then** the run ends with a record of 200 entries that passes the run check, and what the run spent (FR-021) is not above 1 US dollar; when no question has the status `not_asked`, the run is complete and can be accepted as the baseline.
2. **Given** the baseline record, **When** a reader opens it, **Then** the config names the dataset revision, the question set with its fingerprint, the index, both models, the prompt, every retrieval setting, the limits, the wait before a further attempt, the concurrency and the prices, and nothing else is needed to repeat the run.
3. **Given** no go-ahead of the owner, **When** an agent reaches a command that calls a model provider, **Then** the agent stops and asks; no workflow that receives the provider key starts by itself.
4. **Given** a run that is incomplete, or a complete run that the owner does not accept as the baseline, for example because the provider failed on many questions, **When** a new run is made, **Then** the first record stays in the registry as it is, and the new run has its own identifier.
5. **Given** a run that the owner has accepted, **When** the acceptance is recorded, **Then** one line of `PROJECT.md` names that run by its identifier (FR-026), and the baseline is that run and no other, whatever name it was given and however many earlier attempts the registry holds.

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
- What happens when the budget does not cover even the first question? The run is refused before anything is retrieved, and nothing is recorded: a record in which no question was asked would show nothing.
- What happens when the run stops at its budget after the first question? The record is written with the status `not_asked` for the rest (FR-020). This is the one case in which a run that did not ask every question leaves a record.
- What happens when the run is interrupted for another reason, for example because the machine stops? The registry holds no record of it. The run is made again from the first question, under a new identifier, with a new go-ahead when it spends money. This feature continues neither an interrupted run nor a run that stopped at its budget.
- What happens when the name and the start second give a run identifier that the registry already holds? The run is refused before anything is retrieved.
- What happens when the config names another embedding model than the one the index was built with? The run is refused: a question has to be embedded by the model of the index.
- What happens when the config lacks the price of a model it names? The run is refused before any call: without the price neither the cost nor the budget can be computed.
- What happens when the local copy of the dataset is absent, or the question set does not pass its check? The run is not carried out and states the reason, as the audit of spec 2 does.
- What happens when every question of a run fails for a cause that is not about the run as a whole, for example a provider outage in the middle? The run is complete, and its record is valid: it shows the failures by status. Whether such a run is the baseline is the owner's decision (FR-026).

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
  | k: passages retrieved for one question *(Changed on 2026-11-30 by spec 007, `specs/007-exp-reranker`, FR-005: k is the number of passages passed to generation; without a reranker it is also the number retrieved.)* | 5 | Starting point |
  | Reranking | None | Owner's preference: the primitive pipeline first |
  | Passages passed to generation | All k, in the order retrieved, each whole as the index stores it | Starting point |
  | Generation model | OpenAI `gpt-6-luna` | Owner's decision of 2026-11-29 |
  | Reasoning effort of the generation model | `none`: no reasoning step | Owner's answer of 2026-11-29 |
  | Temperature and other randomness settings | Not sent; the provider's behaviour for the model applies | Starting point |
  | Prompt caching | Off: the request asks the provider not to cache its input | Owner's answer of 2026-11-29; keeps the price of an input token at the recorded one |
  | Service tier | The provider's standard tier, named in the request | Owner's answer of 2026-11-29; keeps the prices at the recorded ones |
  | Limit on output tokens of one answer | 1,000 | Starting point |
  | Instructions and layout of the request | The texts of FR-005 | Starting point |
  | Sentence for "cannot answer" | `I don't know.` | Starting point |
  | Time limit for one question | 60 seconds | Starting point |
  | Limit on model calls for one question | 4 | Starting point |
  | Wait before a further attempt of a model call | 2 seconds | Starting point |
  | Concurrency | 1: one question at a time | Starting point |
  | Seeds | None: the pipeline draws nothing at random | Follows from FR-001 |
  | Prices | Those the provider publishes for the two models on the day of the plan | Checked in the plan, with source and day |

  "Starting point" means: chosen as a starting point, no run (Principle X). No value of this table is a finding. The limits for waiting on the vector store (FR-022) are not parameters of the pipeline config and are not recorded with a run: they are the same for every command, also for the audit and the build, which have no config, and they change no answer. The one wait on the store that depends on the config is the search made for a question, which is bounded by the time limit for one question.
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

  The context is the text from `Passages:` to the end of the last passage. The request carries the limit on output tokens and the reasoning effort of the config; it carries no temperature, no other randomness setting and no seed. It also carries two settings that change neither its content nor an answer, only what the provider charges: prompt caching is switched off, and the provider's standard service tier is named (owner's answer of 2026-11-29). The reason is FR-016: the recorded cost must not be below what the provider charges. With caching left on, the provider bills the input that it writes to its cache above the input price; without a named tier, the project's settings decide the price. The reasoning effort of `baseline-001` is `none`: the model answers without a reasoning step (owner's answer of 2026-11-29); a higher effort is a later experiment. The provider's page for `gpt-6-luna`, read on 2026-11-29, lists the settings none, low, medium, high, xhigh and max, with medium as the default; the plan checks this again, with source and day. The value is written into the config, so that a change of the provider's default cannot change the pipeline unnoticed.
- **FR-006**: The answer is the text that the generation model returned, recorded as returned. An answer that, with the white space at its two ends removed, is exactly the sentence for "cannot answer" gives the status `no_answer`; every other answer that is not empty gives the status `answered`. The *sources* of an answered question are the articles of its generation list, each once, in the order of their first passage, each with its id and its url. Only a question with the status `answered` has sources: a `no_answer` entry records its lists and its context and no sources, because nothing was answered from them. The model is not asked to name the passages it used.

**How a question ends**

- **FR-007**: Every question of a run MUST have exactly one of the six statuses of the constitution in version 1.3.0, by these causes:

  | Status | Cause in this pipeline |
  |---|---|
  | `answered` | The generation model returned a text that is not empty and is not the sentence for "cannot answer" |
  | `no_answer` | The generation model returned the sentence for "cannot answer" |
  | `error` | A model call failed in a way that is not tried again; the search of the index failed; or the generation model returned no text |
  | `timeout` | The time limit for one question passed before the question ended |
  | `call_limit` | A model call failed temporarily, and the limit on model calls for one question was reached |
  | `not_asked` | The run stopped at its budget before the pipeline received the question (FR-019, FR-020) |

  A failure that concerns the run as a whole (the provider rejects the key or does not know the model) ends the run as not carried out and is not a status of a question.
- **FR-008**: A *model call* is one request to the embedding provider or to the generation provider, whatever its outcome. A call that fails temporarily (the provider reports a rate limit, an overload or an error on its side, or the connection breaks) MUST be made again after a wait, as long as the number of calls made for the question is below the limit on model calls and the time limit has not passed. Every other failure is not tried again. A question that is answered at the first attempt needs two calls. The search of the index is not a model call.
- **FR-009**: The time limit for one question MUST cover everything between the moment the pipeline receives the question and the moment it returns: the calls, the waits between them and the search. When it passes, what is under way is abandoned, and the question ends as `timeout`. The latency of a question is the wall-clock time between the same two moments (constitution, "Latency").
- **FR-010**: The entry of a question that the pipeline received MUST hold the ten fields of spec 2 and, in addition: for each item of the retrieved list, the position of the passage in its article and its similarity to the question; the sources of an answered question; the identifier of the generation model as the provider reported it; whether the answer was cut off at the limit on output tokens; the number of model calls made; and, for a question with the status `error`, `timeout` or `call_limit`, a short reason that contains no secret. What exists for each status:

  | Status | Retrieved list | Generation list and context | Answer |
  |---|---|---|---|
  | `answered`, `no_answer` | Recorded | Recorded | Recorded, with its hash |
  | `error`, `timeout`, `call_limit` | Recorded when the search had returned, otherwise absent | Recorded when a request to the generation model had been sent, otherwise absent | Absent |
  | `not_asked` | Absent | Absent | Absent |

  The additional fields follow the same rule. The details of the retrieved items exist exactly when the retrieved list does. The sources exist for `answered` only. The identifier that the provider reported and the statement whether the answer was cut off exist when the generation model returned a reply, which is the case for `answered` and `no_answer`, and are absent otherwise. The reason exists for `error`, `timeout` and `call_limit` only. The number of model calls is recorded for every entry. The entry of a `not_asked` question has 0 model calls and every other additional field absent.

  The token counts are those that the providers reported for the calls of the question, summed per model. The embedding model is one of the models: its tokens are counted and priced like those of the generation model.

**The run**

- **FR-011**: A run MUST be made on exactly one question set, named by its version, and MUST ask the questions of the set once each, in the order of the set, with the concurrency of the config. It asks every question unless it stops at its budget (FR-019).
- **FR-012**: Before a run retrieves anything or calls a model it MUST establish the following, in this order, and end at the first step that does not hold, with the verdict of that step. In every such case nothing is retrieved, no model is called and no record is written.

  | Step | What has to hold | Verdict when it does not |
  |---|---|---|
  | 1 | The request is sound: the name has the form that a run identifier needs, and the budget is a number above 0 | Not carried out |
  | 2 | The request keeps the limits of this spec: the budget is not above 1.00 (FR-018); stand-ins are not named together with the study's registry `evals/runs/`, and other data than the pinned dataset is not named together with it (FR-025) | Refused |
  | 3 | The config can be read | Not carried out |
  | 4 | The config is sound: every parameter of FR-002 is present, and every model it names has a price | Refused |
  | 5 | The settings are present: the connection string of the store, and the provider key unless stand-ins are named. Every missing setting is named | Not carried out |
  | 6 | For a run written to `evals/runs/`: the code does not differ from its commit (FR-014) | Refused |
  | 7 | The registry holds no run with the identifier of this run | Refused |
  | 8 | The dataset copy passes its check, and the question set exists and passes its check against it | Not carried out |
  | 9 | The audit of the index with the run's question set, made through the gate of spec 1, has the outcome passed (Principle I). The command states the audit's outcome and its differences or its reason | Not carried out |
  | 10 | The embedding model of the config is the one in the build record of the index (FR-003) | Refused |
  | 11 | The budget covers the bound of one question (FR-018, FR-019). The bound needs the config and the index, so this step comes after the audit | Refused |

  Steps 1 to 7 need neither the dataset nor the store. "Refused" means that the request conflicts with what exists or with a condition this spec sets; "not carried out" means that something outside the request stopped the command, as in specs 1 and 2. A request that does not have the required form (step 1) also ends as not carried out, as a request with an identifier of the wrong form does in spec 2. A failure that concerns the run as a whole and shows only at the first model call (FR-007) also ends the run as not carried out, without a record.
- **FR-013**: A run that asked every question, and a run that stopped at its budget (FR-020), MUST write one run record in the form of spec 2: the identity and the config, one entry per question in the order of the set, and the summary, which is the document that the one computation of spec 2 gives, with the audit result of FR-012. The record MUST enter the registry only as a whole and only when it passes the run check; until then the registry does not show the run. No command of this feature changes a file of a record that exists.
- **FR-014**: The identifier of a run is formed as spec 2 requires, from the start time and a name that the operator gives. The record names the commit of the code, and a run MUST NOT be carried out when that commit cannot be read, whatever registry it is for. A run that is written to the study's registry `evals/runs/` MUST be refused when the code differs from that commit, and every run MUST be refused when the registry already holds its identifier (FR-012, steps 6 and 7).
- **FR-015**: The config in the record MUST hold everything needed to repeat the run (constitution, "Run Record Format"): the dataset and its revision, the question set with its role and its fingerprint, the index, both models by the most specific identifier the provider offers, the instructions and the layout of the request, every value of FR-002, and the prices. It names no experiment: this feature makes no experiment run.
- **FR-016**: The cost of an entry and of the run MUST be computed as the constitution and spec 2 define it: the reported token counts multiplied by the prices of the config. Every input token is priced at the model's input price; a lower price that a provider may charge for repeated input is not applied, so the recorded cost is not below what the provider charges for the reported tokens.
- **FR-017**: The command that makes a run MUST print the run identifier, the question set with its role, the number of questions, the index, the outcome of the audit, the count of each status, the number of questions asked and not asked, the number of answers that were cut off, the budget, what the run spent, the number of calls counted at their bound (FR-021), and the outcome of the run check of the record. For a held-out set it MUST also print that the set is a held-out set and that its questions are not used to choose a setting.

**The budget**

- **FR-018**: Every run MUST have a budget in US dollars. Without a request it is 1.00, the owner's limit of 2026-11-29 for one full evaluation run. The operator may ask for a lower budget. A request above 1.00 MUST be refused: the limit is raised only by a new decision of the owner, which amends this requirement. A budget that does not cover the bound of one question (FR-019) MUST be refused as well; the order of the two refusals is that of FR-012. The budget is recorded with the identity of the run, apart from the parameters of the config that an experiment is compared on: it changes no answer.
- **FR-019**: The *bound of a model call* is an upper limit of its input tokens multiplied by the model's input price, plus the limit on output tokens multiplied by the model's output price; for an embedding call the second part is zero. The *bound of a question* is the most that the model calls of one question can cost together: the largest sum of the bounds of the calls that the limit on model calls allows, which is one embedding call and generation calls for the rest whenever a generation call has the higher bound. It follows from the config, the index and the question set, with the corpus that the index was built from; all of them are known before the first question, and no provider is called for it. It is the same for every question of a run. Before the pipeline receives a question, the run MUST compare: when what the run has spent plus the bound of a question is above the budget, the pipeline does not receive the question, and the run stops. What a run spends is therefore never above its budget, provided the bounds hold; the plan states how the upper limit of the input tokens is obtained and why it holds.
- **FR-020**: A run that stopped at its budget MUST still write its run record (owner's answer of 2026-11-29). The question at which the run stopped and every question after it in the order of the set have the status `not_asked`: the lists, the context, the answer, its hash and the latency are recorded as absent, there are no token counts, and the cost is zero. `not_asked` is given for this cause and for no other: a question that the pipeline received has one of the other five statuses, whatever happened to it, and a run that ends before it has asked every question, for any other reason than its budget, writes no record. The record of such a run enters the registry as every record does (FR-013), and the command ends with the verdict "stopped".
- **FR-021**: What a run has *spent*, for the budget, is the cost of the reported token counts of its calls, plus the bound of every call that ended without token counts. The command MUST report what was spent and the number of calls counted at their bound, and the run record MUST state both next to the budget. The cost in the record is computed from the reported token counts only (FR-016), so what was spent is never below it. The owner's limit is a limit on what was spent in this sense. That the provider charges no more than what was spent holds provided the bounds of FR-019 hold; the plan has to show that they do, and names the source of each fact it uses.

**No wait without a limit**

- **FR-022**: Every wait on the vector store MUST have a limit: connecting, 10 seconds; a statement of the audit or of a build, 60 seconds; a search made for a question, the time that is left of that question's limit. Connecting is finished when the store has answered that the session is open: the 10 seconds cover reaching the store and its first reply, so a store that accepts a connection and then stays silent is bounded by this limit as well. A store that does not answer within the limit for connecting ends the audit, the audit gate, a build and a run as not carried out, with the reason. These limits are fixed for every command and are not part of a pipeline config (FR-002). This closes item 1 of issue #10 for every command that reaches the store.

**The check of a run record: two rules it learns**

- **FR-023**: The entries of a run record MUST stand in the order of the run's question set. The run check of spec 2 MUST fail, and name the first entry that is out of order, when they do not. This settles item 4 of issue #13: the writer keeps the order, and the check enforces it.
- **FR-024**: An entry with the status `answered` or `no_answer` MUST hold the context that was passed to the generator. The run check of spec 2 MUST fail, and name the question, when such an entry has no context. This settles item 5 of issue #13: the judge of spec 4 checks groundedness against that context (Principle V). The example records of spec 2 already keep both rules.

**Stand-ins for the model providers**

- **FR-025**: A build of an index and a run MUST be able to use *stand-ins* in place of the embedding provider and of the generation provider. A stand-in returns what a directory of files written beforehand prescribes: for a text to embed, its vector and its token count; for a question, what the generation model returns, with its token counts, or how the call fails: at once and for good, temporarily on every attempt, or by not answering in time. With stand-ins a command reads no provider key and spends nothing. The models of a build or a run made with stand-ins carry names that show it. Stand-ins MUST NOT be combined with the pinned dataset or with the study's registry: a build from the pinned dataset and a run written to `evals/runs/` are refused when stand-ins are named, and a run on other data than the pinned dataset is refused for `evals/runs/`.

**The baseline**

- **FR-026**: The *baseline* is the first run of the config `baseline-001` on the golden set `golden-001` with the index `wixqa-001` that is complete (FR-032), passes the run check and is accepted by the owner. The owner's acceptance is recorded in `PROJECT.md` with the run identifier, in one line of the list under "Decided" that has exactly this form, with the day of the acceptance as the owner's local date: `` - Baseline run: `<run id>`, accepted by the owner on <YYYY-MM-DD>. `` The baseline is the run that this line names, whatever name the run was given: a command finds it by this line and not by the name of a directory. `PROJECT.md` holds at most one line that starts with `- Baseline run: `, and none before the owner has accepted a run. The line is added in the pull request of this spec, as a change of `PROJECT.md` that the owner approves, and no command of this feature writes it. This spec sets no number that a run has to reach to be accepted (Principle X). *(Changed on 2026-12-04, issue #37, by the owner's decision of 2026-12-04, to be approved with its pull request: the line and its form stay as written, and the baseline is still the run that this line names; but a command finds it in `evals/baseline.json`, and no longer by this line, and `python -m wixqa_rag baseline check` confirms in `checks` that the file and this line name the same run and day. It was: "a command finds it by this line and not by the name of a directory".)*
- **FR-027**: At the baseline the config `baseline-001` is run on `golden-001` and on no other question set (owner's answer of 2026-11-29). No run on a held-out set is part of this feature; `held-out-001` and `synthetic-001` are first run at a milestone that the owner names. The command of this feature can make a run on any question set (FR-011), and the checks show that on example data only. A run on a held-out set justifies no decision about the pipeline and is never compared with a run on another set (Principles III and X).
- **FR-028**: A run that calls a model provider MUST be made on GitHub Actions, started by a person, with the provider key read from the repository secret (owner's decision of 2026-11-24). Each such run needs the owner's go-ahead for that run. The record of a run of the study reaches `main` through the pull request of this spec.

**All commands**

- **FR-029**: The command that makes a run MUST end in exactly one of four outcomes: done, when the record of a complete run was written; stopped, with the reason, when the run stopped at its budget and the record of an incomplete run was written; refused, with the reason; not carried out, with the reason. A program MUST be able to tell by the exit code alone whether a record was written and whether the run is complete: done, stopped, and the two outcomes without a record each have an exit code of their own. Refused and not carried out share one exit code, as in specs 1 and 2, and are told apart by the verdict line; after either of them no record exists. A run that stopped is never reported as done. If the record that the run wrote does not pass the run check (FR-013), the command ends as not carried out and prints the differences that the check names; the record does not enter the registry.
- **FR-030**: The provider key and the connection string of the store MUST be read from the environment and MUST NOT appear in a record, in the reason of a failed question or in the output of a command.
- **FR-031**: This feature computes no answer quality. The record of a run holds no judge's number and no label; the judge of spec 4 adds its files to the run's directory later.

**The incomplete run**

- **FR-032**: A run with at least one question of the status `not_asked` is *incomplete*; every other run is *complete*. An incomplete run MUST NOT become the baseline (FR-026). The run check of spec 2 MUST fail for an experiment run whose baseline is incomplete, and MUST name that run as incomplete. A comparison of two runs MUST be refused when one of them is incomplete, with a reason that names the run. This requirement is the consequence named under "Clarifications"; the owner confirms it with this spec.
- **FR-033**: The run check of spec 2 MUST accept `not_asked` as the sixth status and MUST fail, and name the question, when: an entry with the status `not_asked` holds a list, a context, an answer, a hash, a token count, a latency, or a cost other than zero; an entry with another status has no latency; or an entry with another status stands after an entry with the status `not_asked`. The record of an incomplete run that keeps these rules passes the check: being incomplete is not a defect of a record.
- **FR-034**: For an incomplete run, the numbers of spec 2 MUST be computed as follows. `not_asked` is counted as a status of its own in every breakdown, and the counts still add up to the size of the question set. A question that was not asked has no list, so it is left out of the retrieval metrics and is never a retrieval miss. The cost per question is the total divided by the number of questions asked, and the median and the 95th percentile of the latency are taken over the questions asked. The report of an incomplete run, the check of its record and the check of the registry MUST state that the run is incomplete and how many of its questions were asked; the check of the registry MUST report the number of incomplete runs it holds. For a complete run every number, every line of output and every file is as spec 2 defines it today.

### Key Entities *(include if feature involves data)*

- **Pipeline config**: the document that fixes everything the pipeline does with a question; kept in the repository under a name, `baseline-001` for the baseline.
- **Passage**: a piece of one article's text in the index, with the article's id; what retrieval returns.
- **Retrieved list / generation list**: as spec 2 defines them; in this pipeline they are equal.
- **Context**: the text of the passages exactly as it was passed to the generation model.
- **Answer**: the text that the generation model returned, with its hash.
- **Sources**: the articles whose passages were passed to generation, each with its id and its url.
- **Status**: how a question ended; one of the six of the constitution in version 1.3.0.
- **Bound of a question**: the most that the model calls of one question can cost together.
- **Incomplete run**: a run with at least one question that was not asked; recorded, never compared and never a baseline.
- **Model call**: one request to a provider; counted against the limit on calls for one question.
- **Budget**: the most a run may spend, in US dollars.
- **Bound of a model call**: the most one model call can cost.
- **Spent**: what a run has used of its budget.
- **Stand-in**: a replacement for a model provider that returns what was prescribed beforehand.
- **Baseline**: the first complete run of `baseline-001` on `golden-001` that the owner accepts.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On the example with stand-ins, the run completes, its record passes the run check, and every status, every list, both retrieval metrics in the three breakdowns, the retrieval misses and the cost equal the values determined by hand from the example's table.
- **SC-002**: Each of the five statuses of a question that was asked occurs in the example run on the question it was prescribed for, and the counts add up to the size of the question set.
- **SC-003**: With a budget that is enough for three questions of the example, the run stops before the fourth, having spent exactly what the three cost; its record passes the run check and holds three answered questions and five with the status `not_asked`. With a budget that is enough, what the run reports as spent is not above the budget and not below the cost of its record.
- **SC-004**: Two runs of the same example with the same stand-ins give the same result for every question; their pairwise comparison reports nothing gained and nothing lost.
- **SC-005**: A vector store that accepts a connection and never answers ends the audit and the run as not carried out in less than 30 seconds: the limit for connecting of 10 seconds covers the store's first reply (FR-022).
- **SC-006**: Each of the five defects that the run check learns, introduced on purpose in an example record, is caught: the check fails and names exactly that defect. The example records of spec 2 still pass, and no number of an acceptance check of spec 2 changes.
- **SC-007**: No check on example data needs a provider key, and no command prints a secret.
- **SC-008**: The baseline, which is the run of `baseline-001` on `golden-001` that `PROJECT.md` names (FR-026), is in the registry: 200 entries, each with exactly one status and none with `not_asked`; the record passes the run check; what the run spent, as its record states it (FR-021), is not above 1 US dollar, and the cost of answering is not above what was spent; the report gives both retrieval metrics on both lists in the three breakdowns, the cost and the latency.
- **SC-009**: An incomplete run is recognisable everywhere: its report, the check of its record and the check of the registry state it; a comparison with it is refused; an experiment run that names it as its baseline fails its check.
- **SC-010**: At the acceptance of this feature the registry of the study holds no run on a held-out set.

No baseline run exists, so this spec states no numeric quality target (Principle X). SC-008 states what the baseline record contains, not what its numbers are. Its limit of 1 US dollar is a limit on what the run spent in the sense of FR-021; it is a limit on the provider's charge provided the bounds of FR-019 hold, which the plan has to show.

## Acceptance Checks *(mandatory)*

Each check is one command and the result a reader can observe. Every check fails before the feature is implemented and passes once it is implemented. The testing agent turns each check into an automated acceptance test before any implementation is written (constitution, "Development Workflow"). This section alone names commands; the sections above stay technology-agnostic.

Every command ends with an exit code as in specs 1 and 2: `0` when it passed or did its work, `1` when a check found a difference, `2` when it was refused or not carried out. `run make` has one more: `3` when the run stopped at its budget. The last line of the output is the verdict line. Before `refused`, `stopped` or `not carried out`, the reason is printed on a line that starts with `reason:`. The command of this feature is `run make`; its verdict lines are `run make: done` (exit code 0), `run make: stopped` (3), `run make: refused` (2) and `run make: not carried out` (2). The verdict word `stopped` and the exit code 3 are new: specs 1 and 2 have neither. A run that stopped has an exit code of its own for two reasons. It is not 0, so that a workflow that reads only the exit code never takes an incomplete run for a complete one. It is not 2, because after 2 nothing was recorded, while after 3 the registry holds the record of an incomplete run that has to reach the branch like any other record. Refused and not carried out both end with 2 and are told apart by the verdict line, as in specs 1 and 2; neither leaves a record.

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

`tests/data/configs/` holds four pipeline configs for the example, and a fifth, `example-provider.json`, for the check with the real providers (AC-032). `harness.json`: the index `harness`, the two stand-in models, k = 3, a limit on output tokens of 300, a time limit for one question of 2 seconds, a limit on model calls of 4, a wait of 0.1 seconds before a further attempt, concurrency 1; `stand-in-embedding` costs 1.00 US dollar per million input tokens, and `stand-in-generation` costs 1.00 per million input tokens and 2.00 per million output tokens. `harness-budget.json`: as `harness.json`, with other prices: `stand-in-embedding` costs nothing, and `stand-in-generation` costs nothing per input token and 10.00 US dollars per million output tokens, so the bound of every generation call is 300 × 10.00 ÷ 1,000,000 = 0.003, the bound of every embedding call is 0, and the bound of a question, with a limit of 4 model calls, is 3 × 0.003 = 0.009. `harness-no-index.json`: as `harness.json`, with the index `no-such-index`. `harness-other-embedding.json`: as `harness.json`, with the embedding model `other-embedding`.

With `harness.json`, the cost of an entry is its embedding tokens and its generation tokens at those prices: 0.00121 for `hxa-001` and for `hxa-002`, 0.00241 for `hxa-003`, 0.00202 for `hxa-004`, 0 for `hxa-005`, 0.00001 for `hxb-001` and for `hxb-002`, and 0.00181 for `hxb-003`; together 0.00868. `hxa-005` makes one model call; `hxb-002` makes four, one embedding and three attempts at generation. Five calls end without token counts: one of `hxa-005`, one of `hxb-001` and three of `hxb-002`.

With `harness-budget.json`, the first three questions cost 0.001, 0.001 and 0.002. With a budget of 0.012 the run asks them: before each, what was spent plus 0.009 is 0.009, 0.010 and 0.011. Before `hxa-004` it is 0.004 + 0.009 = 0.013, which is above 0.012, so the run stops there: three questions are asked, and `hxa-004`, `hxa-005`, `hxb-001`, `hxb-002` and `hxb-003` have the status `not_asked`. Of the three asked, `hxa-001` and `hxa-002` are single-article questions and `hxa-003` is a multi-article question; the generation list of `hxa-002` lacks its gold article. The cost of the record is 0.004, and 0.004 ÷ 3 = 0.00133333 per question asked. With a budget of 0.05 the run is complete: the record gives a cost of 0.00555 (0.001 + 0.001 + 0.002 + 0.00005 + 0.0015), and the run has spent 0.01755, which is that cost plus the bound of the four generation calls that ended without token counts (4 × 0.003). The most it has spent before a question is 0.01605, and 0.01605 + 0.009 is below 0.05.

`tests/data/runs-invalid-003/` is a run registry with seven records. Two pass the check: a copy of `20261101T100000Z-example-a` of spec 2, and `20261105T100000Z-example-e`, an incomplete run on the question set `harness`: its entries of `hxa-001`, `hxa-002` and `hxa-003` are those of `example-a`, its other five entries have the status `not_asked`, and its summary is the one that follows from them. The other five records have one defect each. The first two differ from `example-a` in their identifier and in the defect, the last three from `example-e`.

| Run | The one defect |
|---|---|
| `20261101T100700Z-other-order` | The entries of `hxa-001` and `hxa-002` stand in the other order |
| `20261101T100800Z-no-context` | The entry of `hxa-001`, whose status is `answered`, has no context |
| `20261105T100100Z-asked-after-not-asked` | The entry of `hxb-003` is that of `example-a`, with the status `answered`, after four entries with the status `not_asked` |
| `20261105T100200Z-not-asked-with-latency` | The entry of `hxa-004`, whose status is `not_asked`, has a latency of 4.0 seconds |
| `20261105T100300Z-incomplete-baseline` | It names `20261105T100000Z-example-e` as its baseline and differs from it in the one config parameter it names: an experiment run whose baseline is incomplete |

**The run on the example: no key, nothing spent**

- **AC-001** (covers US1, FR-025, SC-007): `env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness --index harness --stand-in tests/data/stand-in && env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness --index harness --stand-in tests/data/stand-in` → exit code 0; the output contains `articles: 6`; the second build prints `index: harness (already complete)` and `tokens embedded: 0`
- **AC-002** (covers US1, US2, FR-001, FR-007, FR-011, FR-012, FR-013, FR-017, FR-029, SC-001, SC-002, SC-007): `env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness --index harness --stand-in tests/data/stand-in && env -u OPENAI_API_KEY python -m wixqa_rag run make --config tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name harness` → exit code 0; the output contains a line `run:` with a run identifier that ends with `-harness`, `question set: harness (golden)`, `questions: 8`, `index: harness`, `audit outcome: passed`, `status, all questions: 8 questions, answered 4, no_answer 1, error 1, timeout 1, call_limit 1`, `answers cut off: 0`, `calls counted at their bound: 5`, `budget_usd: 1.00000000`, `record check: passed` and `run make: done`; afterwards `data/runs/` holds exactly one directory, named by that run identifier, with the files `run.json`, `results.jsonl` and `summary.json`, and `run.json` states the budget, what the run spent and the number of calls counted at their bound
- **AC-003** (covers US1, FR-013, FR-015, SC-001): the command of AC-002, followed by `&& env -u DATABASE_URL -u OPENAI_API_KEY python -m wixqa_rag run check --runs-dir data/runs --sets-dir tests/data/sets` → exit code 0; the output of the check contains `runs: 1`, `failed runs: 0`, `runs on golden sets: 1` and `run check: passed`
- **AC-004** (covers US1, US2, FR-003, FR-004, SC-001): the command of AC-002, followed by `&& python -m wixqa_rag run report --runs-dir data/runs --sets-dir tests/data/sets --run "$(ls data/runs)"` → exit code 0; the report contains `generation list, all questions: 7 questions, mean share_found 0.6667, all_found 4 of 7 (0.5714)`, `generation list, single-article: 3 questions, mean share_found 0.3333, all_found 1 of 3 (0.3333)`, `generation list, multi-article: 4 questions, mean share_found 0.9167, all_found 3 of 4 (0.7500)`, the same three lines with `retrieved list` in place of `generation list`, and `retrieval misses: 3`, followed by `  hxa-002`, `  hxa-004` and `  hxb-002`
- **AC-005** (covers US1, FR-010, FR-016, SC-001): the command of AC-004 → the report contains `cost_usd answering, all questions: 8 questions, total 0.00868000, per question 0.00108500`, `cost_usd answering, single-article: 4 questions, total 0.00243000, per question 0.00060750`, `cost_usd answering, multi-article: 4 questions, total 0.00625000, per question 0.00156250` and a line that starts with `latency_seconds, all questions: 8 questions, median`
- **AC-006** (covers US2, FR-007, FR-008, FR-009, FR-010, SC-002): the command of AC-004 with `--per-question` added to the report → the report contains `  hxa-004: no_answer; generation list 2 of 3, all_found 0; retrieved list 2 of 3, all_found 0`, `  hxa-005: error; generation list absent; retrieved list absent`, `  hxb-001: timeout; generation list 2 of 2, all_found 1; retrieved list 2 of 2, all_found 1` and `  hxb-002: call_limit; generation list 0 of 1, all_found 0; retrieved list 0 of 1, all_found 0`
- **AC-007** (covers US1, FR-004, FR-005, FR-006, FR-010): the command of AC-002 → in `results.jsonl` of the run, the entry of `hxa-001` has the status `answered`; both lists are `hx-001`, `hx-002`, `hx-003`; the context starts with `Passages:` and holds the urls and the full texts of the three passages in that order, numbered `[1]` to `[3]`; the answer is the text prescribed for `hxa-001`, and its hash is the SHA-256 of that text; the sources are the three articles in that order, each with its id and its url; the token counts are 10 input tokens for `stand-in-embedding` and 1000 input and 100 output tokens for `stand-in-generation`; the cost is 0.00121; the number of model calls is 2
- **AC-008** (covers US2, FR-006, FR-007, FR-008, FR-009, FR-010): the command of AC-002 → in `results.jsonl` of the run: the entry of `hxa-004` has the answer `I don't know.`, both lists and a context, and no sources; the entry of `hxa-005` has both lists, the context and the answer absent, no token counts, one model call and a reason; the entry of `hxb-001` has both lists `hx-004`, `hx-005`, `hx-001`, a context, no answer and a latency of at least 2 and below 10 seconds; the entry of `hxb-002` has both lists, no answer and four model calls. The entries stand in the order of the set
- **AC-009** (covers US1, FR-001, FR-003, SC-004): the command of AC-002 with `--name harness-a`, followed by `&&` the same `run make` with `--name harness-b` and by `&& python -m wixqa_rag run compare --runs-dir data/runs --sets-dir tests/data/sets --first "$(ls data/runs | grep -- '-harness-a$')" --second "$(ls data/runs | grep -- '-harness-b$')"` → exit code 0; the comparison contains `compared: 7`, `left out: 1`, followed by `  hxa-005`, `gained: 0`, `lost: 0` and `run compare: done`
- **AC-010** (covers US1, FR-011, FR-017): `env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness --index harness --stand-in tests/data/stand-in && env -u OPENAI_API_KEY python -m wixqa_rag run make --config tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness-hxc --stand-in tests/data/stand-in --runs-dir data/runs --name hxc && python -m wixqa_rag run check --runs-dir data/runs --sets-dir tests/data/sets` → exit code 0; the output of the run contains `question set: harness-hxc (held-out)`, the line `held-out set: its questions are not used to choose a setting`, `status, all questions: 2 questions, answered 2, no_answer 0, error 0, timeout 0, call_limit 0` and `run make: done`; the check prints `runs on held-out sets: 1`

**The gate and the refusals**

- **AC-011** (covers US1, FR-012, FR-029): `mkdir -p data/runs && env -u OPENAI_API_KEY python -m wixqa_rag run make --config tests/data/configs/harness-no-index.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name no-index; test $? -eq 2 && python -m wixqa_rag run check --runs-dir data/runs --sets-dir tests/data/sets` → exit code 0; the output of the run contains a `reason:` line that names the index `no-such-index` and the audit, and `run make: not carried out`; the check prints `runs: 0`
- **AC-012** (covers US1, FR-012): `mkdir -p data/runs && env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness --index harness --stand-in tests/data/stand-in && { env -u OPENAI_API_KEY python -m wixqa_rag run make --config tests/data/configs/harness.json --data-dir tests/data/harness-one-more-article --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name one-more; test $? -eq 2; } && python -m wixqa_rag run check --runs-dir data/runs --sets-dir tests/data/sets` → exit code 0; the output of the run contains `missing from index: 1`, the id `hx-007`, `audit outcome: failed` and `run make: not carried out`; the check prints `runs: 0`
- **AC-013** (covers US1, FR-003): `env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness --index harness --stand-in tests/data/stand-in && env -u OPENAI_API_KEY python -m wixqa_rag run make --config tests/data/configs/harness-other-embedding.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name other-embedding` → exit code 2 and the line `run make: refused`, with a reason that names `other-embedding` and `stand-in-embedding`
- **AC-014** (covers US1, FR-025): `env -u OPENAI_API_KEY python -m wixqa_rag run make --config tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --name harness; test $? -eq 2 && git status --porcelain evals/runs/` → exit code 0; the output contains `run make: refused`, with the reason that a run with stand-ins is not written to `evals/runs`, and nothing after that line: no file under `evals/runs/` is added. The command names no `--runs-dir`, so the registry is `evals/runs/`; the refusal is that of step 2 of FR-012, which comes before the settings, the dataset and the store are looked at, so the verdict is `refused` whatever their state
- **AC-015** (covers US1, FR-025): `env -u OPENAI_API_KEY python -m wixqa_rag index build --index harness --stand-in tests/data/stand-in` → exit code 2 and the line `index build: refused`, with the reason that stand-ins are not used with the pinned dataset
- **AC-016** (covers US4, FR-002, FR-012, FR-028, FR-030): `env -u OPENAI_API_KEY python -m wixqa_rag run make --config evals/configs/baseline-001.json --set golden-001 --name baseline; test $? -eq 2 && git status --porcelain evals/runs/` → exit code 0; the output contains a `reason:` line that names `OPENAI_API_KEY` and `run make: not carried out`, and nothing after that line. The request and the config `baseline-001` pass steps 1 to 4 of FR-012, and the command ends at step 5, the settings, because the key is missing: a missing setting is not carried out and not refused, and it is found before the code, the registry, the dataset and the store are looked at. When the connection string of the store is missing too, it is named as well. This command cannot spend anything: it has no key

**The budget and the incomplete run**

- **AC-017** (covers US3, FR-007, FR-018, FR-019, FR-020, FR-021, FR-029, FR-034, SC-003, SC-009): `env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness --index harness --stand-in tests/data/stand-in && { env -u OPENAI_API_KEY python -m wixqa_rag run make --config tests/data/configs/harness-budget.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs-budget --budget-usd 0.012 --name budget; test $? -eq 3; } && python -m wixqa_rag run check --runs-dir data/runs-budget --sets-dir tests/data/sets` → exit code 0; the output of the run contains `questions asked: 3`, `questions not asked: 5`, `status, all questions: 8 questions, answered 3, no_answer 0, error 0, timeout 0, call_limit 0, not_asked 5`, `spent_usd: 0.00400000`, `budget_usd: 0.01200000`, `record check: passed`, a `reason:` line that names the budget, and `run make: stopped`, and the run ends with exit code 3; the check prints `runs: 1`, `failed runs: 0`, `incomplete runs: 1` and `run check: passed`; in `results.jsonl` of the run the entries of `hxa-004`, `hxa-005`, `hxb-001`, `hxb-002` and `hxb-003` have the status `not_asked`, both lists, the context, the answer, its hash and the latency absent, no token counts, 0 model calls and a cost of 0
- **AC-018** (covers US3, FR-019, FR-021, SC-003): `env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness --index harness --stand-in tests/data/stand-in && env -u OPENAI_API_KEY python -m wixqa_rag run make --config tests/data/configs/harness-budget.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs-budget --budget-usd 0.05 --name enough && python -m wixqa_rag run report --runs-dir data/runs-budget --sets-dir tests/data/sets --run "$(ls data/runs-budget)"` → exit code 0; the output of the run contains `questions asked: 8`, `questions not asked: 0`, `spent_usd: 0.01755000`, `budget_usd: 0.05000000`, `calls counted at their bound: 5` and `run make: done`; the report contains `cost_usd answering, all questions: 8 questions, total 0.00555000, per question 0.00069375` and no line that starts with `incomplete run:`
- **AC-019** (covers US3, FR-018): `env -u OPENAI_API_KEY python -m wixqa_rag run make --config tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs --budget-usd 1.5 --name too-much` → exit code 2 and the line `run make: refused`, with a reason that names the budget `1.5` and the limit `1.00`
- **AC-020** (covers US3, FR-018, FR-019): `mkdir -p data/runs-budget && env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness --index harness --stand-in tests/data/stand-in && { env -u OPENAI_API_KEY python -m wixqa_rag run make --config tests/data/configs/harness-budget.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs-budget --budget-usd 0.005 --name too-little; test $? -eq 2; } && python -m wixqa_rag run check --runs-dir data/runs-budget --sets-dir tests/data/sets` → exit code 0; the output of the run contains `run make: refused`, with a reason that names the budget `0.005` and the bound of a question, `0.009`; the check prints `runs: 0`
- **AC-021** (covers US3, FR-034, SC-009): the commands of AC-017 up to and including `test $? -eq 3; }`, followed by `&& python -m wixqa_rag run report --runs-dir data/runs-budget --sets-dir tests/data/sets --run "$(ls data/runs-budget)"` → exit code 0; the report contains `incomplete run: 3 of 8 questions asked`, `status, all questions: 8 questions, answered 3, no_answer 0, error 0, timeout 0, call_limit 0, not_asked 5`, `status, single-article: 4 questions, answered 2, no_answer 0, error 0, timeout 0, call_limit 0, not_asked 2`, `status, multi-article: 4 questions, answered 1, no_answer 0, error 0, timeout 0, call_limit 0, not_asked 3`, `generation list, all questions: 3 questions, mean share_found 0.6667, all_found 2 of 3 (0.6667)`, `retrieval misses: 1`, followed by `  hxa-002`, `cost_usd answering, all questions: 3 questions asked, total 0.00400000, per question 0.00133333`, a line that starts with `latency_seconds, all questions: 3 questions asked, median`, and `run report: done`

**No wait without a limit**

- **AC-022** (covers US2, FR-022, SC-005): `(python -c "import socket, time; s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind(('127.0.0.1', 54329)); s.listen(); time.sleep(40)" &) ; sleep 1; env DATABASE_URL=postgresql://postgres@127.0.0.1:54329/wixqa timeout 30 python -m wixqa_rag index audit --data-dir tests/data/example --index example` → exit code 2, not the 124 with which `timeout` ends a command that is still waiting; the output contains a `reason:` line and `audit: not carried out`. The listener accepts the connection and never answers
- **AC-023** (covers US2, FR-012, FR-022, SC-005): `(python -c "import socket, time; s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind(('127.0.0.1', 54330)); s.listen(); time.sleep(40)" &) ; sleep 1; env -u OPENAI_API_KEY DATABASE_URL=postgresql://postgres@127.0.0.1:54330/wixqa timeout 30 python -m wixqa_rag run make --config tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name no-store` → exit code 2, not 124; the output contains a `reason:` line and `run make: not carried out`

**The rules that the run check learns**

- **AC-024** (covers US1, FR-023, SC-006): `python -m wixqa_rag run check --runs-dir tests/data/runs-invalid-003 --sets-dir tests/data/sets --run 20261101T100700Z-other-order` → exit code 1, the line `run check: failed`, and a `difference:` line that names `hxa-002` and the order of the question set
- **AC-025** (covers US1, FR-024, SC-006): `python -m wixqa_rag run check --runs-dir tests/data/runs-invalid-003 --sets-dir tests/data/sets --run 20261101T100800Z-no-context` → exit code 1, the line `run check: failed`, and a `difference:` line that names `hxa-001` and the context
- **AC-026** (covers US1, US3, FR-023, FR-024, FR-033, FR-034, SC-006): `python -m wixqa_rag run check --runs-dir tests/data/runs-invalid-003 --sets-dir tests/data/sets; test $? -eq 1 && python -m wixqa_rag run check --runs-dir tests/data/runs --sets-dir tests/data/sets` → exit code 0; the first check prints `runs: 7`, `failed runs: 5`, `incomplete runs: 4` and `run check: failed`; the second prints `runs: 4`, `failed runs: 0` and `run check: passed`, and no line that starts with `incomplete runs:`
- **AC-027** (covers US3, FR-033, FR-034, SC-009): `env -u DATABASE_URL -u OPENAI_API_KEY python -m wixqa_rag run check --runs-dir tests/data/runs-invalid-003 --sets-dir tests/data/sets --run 20261105T100000Z-example-e` → exit code 0; the output contains `question set: harness (golden)`, `questions: 8`, `incomplete run: 3 of 8 questions asked` and `run check: passed`
- **AC-028** (covers US3, FR-033, SC-006): `python -m wixqa_rag run check --runs-dir tests/data/runs-invalid-003 --sets-dir tests/data/sets --run 20261105T100100Z-asked-after-not-asked` → exit code 1, the line `run check: failed`, and a `difference:` line that names `hxb-003` as a question with another status after a question that was not asked
- **AC-029** (covers US3, FR-033, SC-006): `python -m wixqa_rag run check --runs-dir tests/data/runs-invalid-003 --sets-dir tests/data/sets --run 20261105T100200Z-not-asked-with-latency` → exit code 1, the line `run check: failed`, and a `difference:` line that names `hxa-004` and the latency
- **AC-030** (covers US3, FR-032, SC-006, SC-009): `python -m wixqa_rag run check --runs-dir tests/data/runs-invalid-003 --sets-dir tests/data/sets --run 20261105T100300Z-incomplete-baseline` → exit code 1, the line `run check: failed`, and a `difference:` line that names the baseline `20261105T100000Z-example-e` as an incomplete run
- **AC-031** (covers US3, FR-032, SC-009): `python -m wixqa_rag run compare --runs-dir tests/data/runs-invalid-003 --sets-dir tests/data/sets --first 20261101T100000Z-example-a --second 20261105T100000Z-example-e` → exit code 2 and the line `run compare: refused`, with a reason that names `20261105T100000Z-example-e` as an incomplete run

**With the real providers.** These checks call the providers and spend money. They run on GitHub Actions, started by a person, and each run of them needs the owner's go-ahead (FR-028). No run has been made: the registry is empty today.

- **AC-032** (covers US1, FR-005, FR-008, FR-016; calls both providers with a budget of 0.01 US dollar): `python -m wixqa_rag index build --data-dir tests/data/example --index example && python -m wixqa_rag run make --config tests/data/configs/example-provider.json --data-dir tests/data/example --sets-dir tests/data/sets --set example --runs-dir data/runs-provider --budget-usd 0.01 --name example-provider && python -m wixqa_rag run check --runs-dir data/runs-provider --sets-dir tests/data/sets` → exit code 0; the output of the run contains `question set: example (golden)`, `questions: 3`, a line that starts with `status, all questions: 3 questions,` and contains `error 0`, `record check: passed` and `run make: done`; the check prints `runs: 1` and `failed runs: 0`. `example-provider.json` is `baseline-001` with the index `example` of spec 1 in place of `wixqa-001`. This check shows, on three questions, that both providers accept the requests of the pipeline before a full run is paid for
- **AC-033** (covers US4, FR-002, FR-005, FR-026, FR-027, FR-028, SC-008; spends at most 1 US dollar; made once, not repeated by a test suite): `python -m wixqa_rag run make --config evals/configs/baseline-001.json --set golden-001 --name baseline` → exit code 0; the output contains `question set: golden-001 (golden)`, `questions: 200`, `index: wixqa-001`, `audit outcome: passed`, a line that starts with `status, all questions: 200 questions,`, a line `spent_usd:` with a value that is not above `1.00000000`, `record check: passed` and `run make: done`. A run that ends with `run make: stopped` and exit code 3 leaves a valid record of an incomplete run and does not pass this check. The limit of 1 US dollar is checked on `spent_usd`, what the run spent in the sense of FR-021
- **AC-034** (covers US4, FR-013, FR-014, FR-015, FR-018, FR-021, FR-026, FR-027, FR-031, FR-032, SC-008, SC-010; reads the record of the run that `PROJECT.md` names as the baseline and spends nothing; corrected on 2026-11-29, see "Clarifications"): `` r=$(jq -r '.baselines[] | select(.accepted == "2026-11-30") | .run' evals/baseline.json) && test -n "$r" && python -m wixqa_rag run check && python -m wixqa_rag run check --run "$r" && python -m wixqa_rag run report --run "$r" `` → exit code 0. `evals/baseline.json` names one baseline accepted on 2026-11-30, and `r` is its run identifier; `PROJECT.md` names the same run in its line `- Former baseline run: ` (since spec 010; before it, `- Baseline run: `), in the list under "Decided" and of the form of spec 010's data-model.md, as `python -m wixqa_rag baseline check` confirms. The check of the registry prints `failed runs: 0`, `runs on held-out sets: 0` and `run check: passed`; a line that starts with `incomplete runs:` may be among its lines and does not fail this check, because the record of an attempt that stopped at its budget stays in the registry (FR-020). The check of the run prints `run: ` with the identifier `r`, `question set: golden-001 (golden)`, `questions: 200` and `run check: passed`, and no line that starts with `incomplete run:`. The report prints `run: ` with the identifier `r`; it contains no line that starts with `incomplete run:`, and it contains `question set: golden-001 (golden)`, a line that starts with `status, all questions: 200 questions,`, the lines that start with `generation list, all questions:`, `retrieved list, all questions:`, `generation list, single-article:`, `generation list, multi-article:` and `latency_seconds, all questions: 200 questions,`, and a line that starts with `cost_usd answering, all questions: 200 questions, total`. `run.json` of that run states a budget of 1.00 and what the run spent, which is not above the budget and not below the total of that cost line; it names the pipeline config `baseline-001`, the index `wixqa-001`, the models `gpt-6-luna` and `text-embedding-3-small`, the reasoning effort `none`, k = 5, the question set `golden-001` with the role `golden`, and no experiment, and states that the code did not differ from its commit. The directory of the run holds `run.json`, `results.jsonl` and `summary.json`; a further file in it, such as a file that the judge of spec 4 adds later, does not fail this check. Each of the three files holds the fields that contracts/records.md, "Run record", gives it and no other, so the record holds no judge's number and no label (FR-031). When `evals/baseline.json` names no baseline accepted on 2026-11-30, `r` is empty, the command ends with exit code 1 at `test -n "$r"`, prints nothing and calls no command of the package, and this check is red (until 2026-12-04, issue #37: before the owner had accepted a run, `PROJECT.md` held no line that starts with `- Baseline run: `, with the same outcome). The line `runs on held-out sets: 0` is what SC-010 requires at the acceptance of this feature; the spec of the milestone at which a held-out set is first run (FR-027) amends this part of the check *(Changed on 2026-12-03 by spec 010, `specs/010-baseline-k10-judged`, FR-009: the check reads the line `- Former baseline run:` instead of `- Baseline run:`, which names the new baseline since the replacement of 2026-12-03.)* *(Changed on 2026-12-04, issue #37, by the owner's decision of 2026-12-04: the check finds the baseline accepted on 2026-11-30 in `evals/baseline.json` instead of the line `- Former baseline run:` of `PROJECT.md`; `python -m wixqa_rag baseline check` confirms that the two agree. It was: `` r=$(sed -n 's/^- Former baseline run: `\([^`]*\)`, accepted by the owner on 2026-11-30, replaced on [0-9]\{4\}-[0-9]\{2\}-[0-9]\{2\}\.$/\1/p' PROJECT.md) ``.)*

## Evidence *(mandatory)*

No run exists in `evals/runs/`. Every decision of this spec about the pipeline is a starting point; none is a finding, and none rests on a measurement.

| Decision or numeric target in this spec | Justified by run | Compared with run |
|---|---|---|
| FR-002: the generation model `gpt-6-luna` (owner's decision of 2026-11-29) | chosen as a starting point, no run | none |
| FR-002, FR-003: one dense search per question, cosine similarity, exact comparison | chosen as a starting point, no run | none |
| FR-002: k = 5 | chosen as a starting point, no run | none |
| FR-002, FR-004: no reranking; every retrieved passage is passed to generation, whole | chosen as a starting point, no run | none |
| FR-005: the instructions and the layout of the request | chosen as a starting point, no run | none |
| FR-005: the reasoning effort `none` (owner's answer of 2026-11-29) | chosen as a starting point, no run | none |
| FR-002: no temperature sent; a limit of 1,000 output tokens | chosen as a starting point, no run | none |
| FR-002, FR-006: the sentence `I don't know.` and the rule for `no_answer` | chosen as a starting point, no run | none |
| FR-002, FR-008: a time limit of 60 seconds, a limit of 4 model calls and a wait of 2 seconds before a further attempt, for one question; concurrency 1 | chosen as a starting point, no run | none |
| FR-022: the limits for waiting on the vector store: 10 seconds for connecting, 60 seconds for a statement | chosen as a starting point, no run | none |
| FR-018: the budget of 1.00 US dollar for one run (owner's decision of 2026-11-29) | the owner's decision, no run | none |

The budget is a limit on spending, not a quality target. This spec states no numeric quality target: no baseline run exists (Principle X). The run recorded while this feature is implemented is named in the pull request (`Run:`, with `Compared-With: none`, because no earlier run exists).

## Changes to the constitution and to earlier specs

The owner's answer on the status `not_asked` reaches documents that are already approved. The owner approved everything below together with this spec on 2026-11-29, and with it constitution 1.3.0. Nothing under `specs/001-corpus-and-audit/` or `specs/002-evaluation-harness/` was edited before that; the plan of this spec makes the edits listed here, as the plan of spec 2 did for its additions to spec 1.

**Constitution, amendment to version 1.3.0** (MINOR: a principle and the run record format are expanded). The amended text is in `.specify/memory/constitution.md` on this branch; the owner approved it with this spec on 2026-11-29.

| Place | Version 1.2.0 | Version 1.3.0 |
|---|---|---|
| Principle III | Four rules for held-out sets | A fifth rule: an incomplete run is not compared with another run and is not the baseline |
| Principle VI | An experiment differs from its baseline in one parameter | Added: the baseline run of an experiment is a complete run |
| Principle VII | Five statuses | Six: "not asked" is added, given when the run stopped at its budget before the pipeline received the question. A run with such a question is incomplete. A question that was not asked is no retrieval miss and no failure of the pipeline. The rationale gains one sentence |
| Principle IX | Cost and latency belong to the result | Added: every run has a budget, set by the owner and recorded in `PROJECT.md`; a run that would spend more stops, its unasked questions have the status `not_asked`, and its record is still written |
| "Stack", decided | No generation model listed | Added: the generation model of the baseline is OpenAI `gpt-6-luna` |
| "Stack" | "The generation model and the judge model are open decisions" | "The judge model is an open decision" |
| "Metric Definitions", Status | A table of five rows | A sixth row, `not_asked`; such a question has no list, no context, no answer, no token count and no latency, and a cost of zero; the definition of an incomplete run; a report of a complete run may leave the count of `not_asked` out, which then is zero |
| "Metric Definitions", Pairwise comparison | A question without a generation list is left out | Added: an incomplete run is not compared |
| "Metric Definitions", Cost | "each as a run total and per question" | Per question means the total divided by the number of questions asked, which in a complete run is every question |
| "Metric Definitions", Latency | Median and 95th percentile "over all questions of the run's question set" | Over the questions that were asked, which in a complete run are all questions |
| "Run Record Format", Identity | Run id, start time, commit | Added: the budget of the run |
| "Run Record Format", Results | One entry per question with ten kinds of content | Added: the entry of a question that was not asked holds the identifier, the status and a cost of zero, and records everything else as absent |
| Version line | 1.2.0, last amended 2026-11-27 | 1.3.0, last amended 2026-11-29 |

Comparability (constitution, "Governance"): no run is recorded, so no recorded number is affected. For a complete run every definition gives the same number under 1.2.0 and under 1.3.0.

`PROJECT.md` changes with the amendment, in the same pull request, in these places and in no other: the two lines that name the constitution's version; measurement invariant 7, where the question that was not asked is named next to the other four kinds; and the glossary, which gains the entry "Incomplete run" and whose entry "Baseline" is brought in line with spec 3 FR-026 (the first complete run that passes its check and that the owner accepts). The two lines under "Decided" on the generation model of the baseline and on the budget of a run are not part of the amendment: they were recorded before it, from the owner's decisions of 2026-11-29, and the amendment brings the constitution in line with them.

**Spec 2, `spec.md`**

| Place | Today | With this spec |
|---|---|---|
| Spec 2, User Story 2, scenario 1 | "the count of each of the five statuses" | The count of each of the six statuses; `not_asked` is printed only for an incomplete run |
| Spec 2, User Story 3, scenario 2; spec 2 FR-022 | "a status is not one of the five" | Not one of the six |
| Spec 2 FR-014 | "exactly one of the five statuses of the constitution: `answered`, `no_answer`, `error`, `timeout`, `call_limit`" | Exactly one of the six; `not_asked` is added |
| Spec 2 FR-016 | Cost "per question"; latency "over the questions" | For an incomplete run: per question asked, and over the questions asked (spec 3 FR-034) |
| Spec 2 FR-020 | "A question with the status `answered` or `no_answer` has both lists and an answer" | Added: it also has its context (spec 3 FR-024); a question with the status `not_asked` has none of the lists, no context, no answer and no latency |
| Spec 2 FR-022 | The list of defects of a record | Added: the entries are not in the order of the set (spec 3 FR-023); an answered or `no_answer` entry has no context (spec 3 FR-024); the three defects of spec 3 FR-033 |
| Spec 2 FR-023 | The defects of an experiment run | Added: the baseline is an incomplete run (spec 3 FR-032) |
| Spec 2 FR-024, spec 2 FR-034 | The registry check reports the runs, the failed runs, and the runs on golden and on held-out sets | Added: the number of incomplete runs, printed when it is not zero |
| Spec 2 FR-025 | A report or a comparison is made only from records that pass the check | Added: a comparison with an incomplete run is refused (spec 3 FR-032) |
| Spec 2, Key Entities, Status | "one of five" | One of six |

**Spec 2, `data-model.md`**

| Place | Today | With this spec |
|---|---|---|
| Results, `status` | Five values | Six values |
| Results, `latency_seconds` | "number, 0 or more" | A number of 0 or more, or `null`; `null` exactly when the status is `not_asked` |
| Results, rules across fields | Rules 1 to 4 | Rule 1 gains the context. Rule 5: an entry with the status `not_asked` has `null` for both lists, the context, the answer, its hash and the latency, an empty `tokens` and a `cost_usd` of 0. Rule 6: after an entry with the status `not_asked`, every entry has that status |
| Summary, `status` of a breakdown | "The count of each of the five statuses" | The five keys as today; for an incomplete run a sixth key, `not_asked`, stands last in each of the three breakdowns. A status object without that key is that of a complete run |
| Summary, `cost_usd.per_question` | "total ÷ `questions`" | The total divided by the number of questions of the breakdown that were asked |
| Summary, `latency_seconds`; "The numbers, defined" | Median and 95th percentile of *n* latencies | Over the questions of the breakdown that were asked |
| Check of a run record, difference 6 | "A status is not one of the five" | Not one of the six |
| Check of a run record, the table | Differences 1 to 16 | Added: 17, the entries are not in the order of the set; 18, an entry with the status `answered` or `no_answer` has no context; 19, rule 5 or rule 6 of the results does not hold, or an entry with another status than `not_asked` has no latency; 20, experiment only: the baseline is an incomplete run |
| "Order of the entries" | "The check does not compare the order of the lines of `results.jsonl` with the order of the set." | The check compares the order and reports the first entry that is out of order |
| Check of the registry | Reports four numbers | Added: the number of incomplete runs, when it is not zero |
| Pairwise comparison | "A comparison is *refused* when a record does not pass its check or when the two runs are on different question sets" | Added: or when one of the two runs is incomplete |

**Spec 2, `contracts/records.md`**

| Place | Today | With this spec |
|---|---|---|
| `results.jsonl`, `status` | Five values | Six values; an example entry with the status `not_asked` is added |
| `results.jsonl`, `latency_seconds` | number | number or `null` |
| `summary.json`, `breakdowns.*.status` | "with the five keys in the order `answered`, `no_answer`, `error`, `timeout`, `call_limit`" | The same five keys in that order; for an incomplete run `not_asked` follows as a sixth |
| `run.json` | Identity: `run_id`, `started_at`, `commit`, `uncommitted_changes` | Added by this spec's plan: the budget of the run, what the run spent and the number of calls counted at their bound, outside `config` |

**Spec 2, `contracts/cli.md`**

| Place | Today | With this spec |
|---|---|---|
| `run report`, output | Three `status,` lines with five counts; cost and latency lines with `<n> questions` | For an incomplete run only: a line `incomplete run: <m> of <n> questions asked`; each `status,` line ends with `, not_asked <k>`; the cost and latency lines state `<m> questions asked` |
| `run check`, one run | The lines `run:`, `question set:`, `questions:` | For an incomplete run only: the line `incomplete run: <m> of <n> questions asked` |
| `run check`, the difference of a status | "`difference: <question> has the status <status>, which is not one of the five`" | "which is not one of the six" |
| `run check`, the registry | `runs:`, `failed runs:`, `runs on golden sets:`, `runs on held-out sets:` | When the registry holds an incomplete run: the line `incomplete runs: <n>` |
| `run compare`, refusals | Three rows | A fourth: one of the runs is incomplete, with a reason that names the run |
| Verdict lines; exit codes | Five commands; the exit codes 0, 1 and 2 | `run make` is added by this spec, with the verdict word `stopped` and the exit code 3 for it; no other command gets a new exit code |

**Spec 2, `contracts/harness.md`**

| Place | Today | With this spec |
|---|---|---|
| `metrics.STATUSES` | A tuple of five | A tuple of six, `not_asked` last |
| `metrics.summarize`, `metrics.median`, `metrics.percentile_95` | Over all entries | The latency and the cost per question over the entries that were asked; the key `not_asked` in a status object only for an incomplete run |
| `metrics.compare`, `runs.compare` | Leaves out a question without a generation list | The command refuses an incomplete run before it compares |

**Spec 1.** `index build` gains the option that names a directory of stand-ins (spec 3 FR-025); without the option the command is unchanged. Every command that reaches the store gains the limits of spec 3 FR-022.

**The example data of spec 2 stays as it is, and no number of its acceptance checks changes.** This was verified on the repository as it is today: none of the 79 entries of the 13 example records under `tests/data/runs/` and `tests/data/runs-invalid/` has the status `not_asked` or a latency of `null`; in every one of them the entries stand in the order of the set, and every entry with the status `answered` or `no_answer` has a context; the status object of every breakdown of every example summary has exactly the five keys. Every one of these runs is therefore complete, and for a complete run this spec changes no number, no line of output and no file (spec 3 FR-034): the number of questions asked equals the number of questions, and every line and key that is new is written for an incomplete run only. The example records that the new rules need are in a directory of their own, `tests/data/runs-invalid-003/`, so the counts that spec 2 states for its two registries (`runs: 4`; `runs: 9`, `failed runs: 7`) stay. One fixed wording of spec 2 changes: the difference line of an unknown status ends with "not one of the six"; the text of spec 2 AC-023 asks for the question and the status in that line and not for this wording, but its test and five unit tests of spec 2 assert the wording and a list of five statuses. Those six tests are changed to "six" and to six statuses, and to nothing else.

## Assumptions

- Commands are typed in a POSIX shell at the repository root, in the project's Python environment set up as the README describes.
- AC-001 to AC-031 need no provider key and spend nothing; they can run in the checks that start by themselves. Of these, AC-014 to AC-016, AC-019 and AC-024 to AC-031 need no vector store either; AC-022 and AC-023 use a listener in place of the store; the others need the store. AC-032 and AC-033 call the providers, and AC-034 reads what the paid run left; AC-033 and AC-034 also need the pinned dataset and the index `wixqa-001` restored from its recorded snapshot, so nothing is embedded for the index. The plan fixes how the workflows start these checks and how a run record reaches the branch, also the record of a run that stopped at its budget.
- "One full evaluation run" in the owner's budget decision is read as one run in the sense of the glossary: one execution on one question set. At the baseline that is the one run on `golden-001`.
- Whether a run of `baseline-001` fits into 1.00 US dollar is not known: no run exists. The plan gives an estimate from the checked prices and names it an estimate. If the run stops at its budget, its record shows how far it came, it is not the baseline, and the owner decides what follows.
- The plan checks, with source and day: the prices of both models; the most specific identifier that the provider offers for each; that the limit on output tokens bounds everything the provider charges as output, including tokens spent on reasoning; which reasoning settings the model accepts and whether it accepts a temperature; and an upper limit for the input tokens of a request that holds without calling the provider. If the limit on output tokens does not bound the output, FR-019 cannot hold as written, and the spec is amended before the tasks are written.
- The limit of 1,000 output tokens is chosen for the reasoning effort `none`. An experiment with a higher effort, which spends output tokens on reasoning, sets its own limit.
- The generation model is not repeatable word for word: the request carries no seed and no temperature. Repeating a run on the same data gives the same retrieved lists as far as the embedding provider returns the same vectors; the answers can differ. SC-004 is stated for stand-ins, where everything is prescribed.
- The recorded cost prices every input token at the full input price (FR-016). If the provider charges repeated input at a lower price, the recorded cost is above the invoice; it is never below it for the reported tokens.
- The wait before a further attempt of a model call is the same before every attempt (FR-002). A wait that the provider suggests in its reply is not followed.
- The constitution leaves the keys of the config objects `prompts`, `retrieval`, `reranking`, `context` and `seeds` to this spec (spec 2, contracts/records.md). This spec fixes what the config holds (FR-002, FR-015); the contracts of this spec's plan fix the key names and the names of the additional fields of an entry (FR-010), as the plans of specs 1 and 2 did for their records. Spec 2 allows a later spec to add fields to a record.
- This spec is written against the constitution in version 1.3.0, which is on this branch and which the owner approved together with this spec on 2026-11-29. Under version 1.2.0, FR-007, FR-020 and FR-032 to FR-034 could not hold. What changes in the constitution and in the documents of specs 1 and 2 is listed under "Changes to the constitution and to earlier specs".
- The verdict word `stopped` and the exit code 3 belong to a run that stopped at its budget: they tell such a run from a complete one (`done`, 0) and from one that left nothing (`refused` or `not carried out`, 2). Both have to be known to the helpers that read verdict lines in the tests and in the workflows. The testing agent and the DevOps agent make that change in their own tasks.
- A run with stand-ins and a run on example data are never written to `evals/runs/`; they go to a directory under `data/`, which version control ignores. The example data of this spec under `tests/data/stand-in/`, `tests/data/configs/`, `tests/data/harness-one-more-article/` and `tests/data/runs-invalid-003/` is written for the acceptance checks and is not taken from `Wix/WixQA`. The example data of specs 1 and 2 stays as it is.
- Stand-ins exist for the checks of this repository only. They are not support for other providers (constitution, "Scope and Non-Goals").
- The constitution in version 1.2.0 says under "Stack" that the generation model is an open decision, while `PROJECT.md` records it as decided on 2026-11-29. The amendment to version 1.3.0 removes the disagreement.
- The constitution's workflow asks for an evaluation run that is "compared pairwise with the previous run". No earlier run exists, so the baseline is compared with none.
- Not part of this feature: a judge, hand labels and any answer-quality number (spec 4); an experiment run and the option that names a baseline run (spec 5); a run of the study on a held-out set, which waits for a milestone that the owner names; an API or a UI (spec 6); a command that prints one answer for reading; asking a single question that is not in a question set; continuing an interrupted or stopped run; a separate record of how the latency of a question divides between retrieval and generation.
- Items 2 and 3 of issue #10 and items 1 to 3 and 6 to 8 of issue #13 are not settled here.

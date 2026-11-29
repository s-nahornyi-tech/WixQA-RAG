# Research: End-to-end skeleton

**Feature**: `003-end-to-end-skeleton` | **Date**: 2026-11-29 | **Plan**: [plan.md](plan.md)

Each section records one choice of the plan: what was decided, why, and what else was considered. Facts were checked on 2026-11-29 and are listed with their sources under "Facts checked". What could not be checked from the planning workspace is listed under "Not checked", each with the run that confirms it.

No run exists. Every value of the pipeline is a starting point (constitution, Principle X); nothing here is a finding. A number that is not read from a source or from a record of the repository is named an estimate or an assumption where it stands.

## 1. The generation model, its endpoint and its identifier

**Decision**: The pipeline calls OpenAI's Responses endpoint (`POST /v1/responses`) through the `openai` library that `uv.lock` pins (3.59.0), with the model `gpt-6-luna`. The config names `gpt-6-luna`; every entry records the model name that the provider's reply reports.

**Rationale**:

- The provider's page for the model lists `gpt-6-luna` as its one identifier, the "default snapshot", and no dated snapshot. It is therefore the most specific identifier the provider offers on the day of the plan (constitution, "Stack").
- The model is served by Responses and by Chat Completions. The settings that this plan needs to keep the cost bounded, the caching mode of section 4 above all, are documented for Responses only.
- A reply states the model that produced it. Recording that name per entry (spec, FR-010) shows it if the provider later puts a dated snapshot behind the same name.

**Alternatives considered**:

- Chat Completions: served, but without the documented caching options.
- The Batch endpoint: a batch is answered later and as a whole, so it gives no latency of a question, which Principle IX requires.

## 2. Reasoning effort `none` and the limit on output tokens

**Decision**: The request carries `reasoning: {"effort": "none"}` and `max_output_tokens: 1000`. It carries no temperature, no `top_p` and no seed.

**Rationale**:

- The model page lists the efforts none, low, medium (default), high, xhigh and max for `gpt-6-luna`. The owner chose `none` on 2026-11-29. The value is sent in every request, so a change of the provider's default cannot change the pipeline.
- **FR-019 holds.** The library's reference text for `max_output_tokens` reads: "An upper bound for the number of tokens that can be generated for a response, including visible output tokens and reasoning tokens." The provider's guide on reasoning says the same, and that reasoning tokens are billed as output tokens. So the limit bounds everything that is charged as output, also if the model reasons against the request. No stop is needed.
- When the limit is reached, the reply has the status `incomplete` with the reason `max_output_tokens`. Such a reply with text is an answer that was cut off; without text it is an `error` (spec, edge cases).
- The provider's documents that were read do not say whether `gpt-6-luna` accepts a temperature. The spec sends none, so the question does not arise.

**Alternatives considered**: leaving the effort out and taking the provider's default: the default is `medium`, which is not the owner's answer, and a default can change.

## 3. Prices

**Decision**: The config `baseline-001` records these prices, in US dollars per million tokens.

| Model | Input | Output | Source |
|---|---|---|---|
| `gpt-6-luna` | 0.10 | 0.50 | The provider's page for the model, read on 2026-11-29 |
| `text-embedding-3-small` | 0.02 | 0.00 | The provider's page for the model, read on 2026-11-29; the build record of `wixqa-001` used the same price on 2026-11-26 |

**Rationale**: These are the prices of standard processing. The request names the service tier `default` (section 4), which the library's reference text defines as "standard pricing and performance for the selected model".

**What could not be confirmed.** The provider's pricing page (`developers.openai.com/api/docs/pricing`) shows its tables in tabs. In the text form that the planning workspace can read, `gpt-6-luna` appears in one table only, at 0.05 for input and 0.25 for output, and the tab of that table is not named in the text; the table labelled "Standard" in the text does not list the model. Half of the model page's price fits a discounted tier, and the model page states the prices above without a tier. The plan uses the higher pair. If the standard price were the lower one, the recorded cost would be twice the provider's charge, which errs on the safe side for the budget. The embedding model does not appear on the pricing page in the text form at all. Both points are listed under "Not checked": before the baseline a person opens the pricing page, reads the Standard tab, and the config is corrected in a commit of its own if it differs.

**Alternatives considered**: taking the lower pair from the pricing page: it would make the bound of FR-019 too low if the model page is right.

## 4. Two settings of the request that keep the price of a token fixed

**Decision**: Every request to the generation model also carries `prompt_cache_options: {"mode": "explicit"}`, with no cache breakpoint anywhere in the request, and `service_tier: "default"`. Both are recorded in the config. An entry records what the reply reports: the service tier, the cached tokens and the cache-write tokens. The command counts the replies in which one of the two token counts is not zero or the tier is not `default`, prints the count, and records it.

**Rationale**: FR-016 prices every input token at the model's input price and says that the recorded cost is not below what the provider charges; FR-019 builds the bound on the same price. Two facts of the provider's documents would break both without these settings.

- **Cache writes cost more than input.** Prompt caching is on by default. For this model family a request of 1,024 tokens or more writes its prefix to the cache, and the written tokens are billed at 1.25 times the input price; the model page lists a cache-write price of 0.125 against an input price of 0.10. A request of this pipeline holds five passages and often passes 1,024 tokens. With the default, the provider would charge more than the recorded cost. The caching guide gives the remedy: "When no explicit breakpoints are placed, the request does not use prompt caching or create cache writes." The library's reference text says the same of the mode `explicit`. With it, every input token is billed at the input price: no write at 1.25 times, and no read at a lower price.
- **The tier can double the price.** Without `service_tier`, a request takes the tier of the project's settings (`auto`). The pricing page shows tiers at twice the standard price and above. `default` asks for standard processing whatever the project's setting is.

These two settings change no word of the request's content and no answer. The owner confirmed both on 2026-11-29, and FR-002 and FR-005 of the spec name them.

**Alternatives considered**:

- Leaving caching on and pricing cache-write tokens at their own price: the cost definition of the constitution and of spec 2 has one input price per model, so this needs an amendment of both; and it makes the cost of a question depend on which question was asked before it.
- Leaving the tier out: correct only as long as nobody changes the project's setting.

## 5. Which failures are temporary

**Decision**: The pipeline makes every attempt itself: the library's own retries are switched off (`max_retries=0`), so that every request is one model call that FR-008 counts. A failed call falls into one of three classes.

| Class | What the library raises or the reply states | What follows |
|---|---|---|
| Temporary | `RateLimitError` (HTTP 429) whose error code is not about billing; `InternalServerError` (HTTP 500 and above, with 503 `server_is_overloaded`); HTTP 408 and 409; `APIConnectionError` that is not a timeout | Another attempt after the wait of the config, while the calls of the question are below the limit and its time is not over; otherwise `call_limit` or `timeout` |
| About the run | `AuthenticationError` (401), `PermissionDeniedError` (403), `NotFoundError` (404, the model is not known), and a 429 whose code is `insufficient_quota`, `credit_balance_exhausted`, `organization_spend_limit_exceeded`, `project_spend_limit_exceeded` or `organization_usage_limit_exceeded` | The run ends as not carried out, with no record (FR-007) |
| For good | `BadRequestError` (400), `UnprocessableEntityError` (422), a reply the library cannot read, a reply with the status `incomplete` for `content_filter`, a reply without text | The question ends as `error` |

A call that does not return within the time left of its question is abandoned, and the question ends as `timeout` (section 9).

**Rationale**: FR-008 names as temporary "a rate limit, an overload or an error on its side, or the connection breaks". The provider's guide on error codes advises a retry for exactly these and says of the billing codes that "retrying billing, spend, or quota errors won't restore API access". The library's own rule retries 408, 409, 429 and 500 and above. A rejected key and an unknown model are the two failures about the run that FR-007 names; an exhausted quota is read as a third of the same kind (plan, "Points the spec leaves open", point 5).

**Alternatives considered**:

- Letting the library retry: its attempts would not be counted, the limit on model calls would mean nothing, and the wait would follow the library's schedule and not the config.
- Retrying 422, as the guide suggests: FR-008 does not list it, and a request that cannot be processed is the same request the second time.

## 6. Token counts

**Decision**: The token counts of an entry are those of the replies.

| Call | Read from the reply | Recorded as |
|---|---|---|
| Embedding of the question | `usage.prompt_tokens` | Input tokens of the embedding model; output tokens 0 |
| Generation | `usage.input_tokens`, `usage.output_tokens` | Input and output tokens of the generation model |

`usage.output_tokens_details.reasoning_tokens`, `usage.input_tokens_details.cached_tokens` and `usage.input_tokens_details.cache_write_tokens` are recorded with the entry for reading (section 4). A call that raised an error, or that was abandoned, reported no tokens: it adds nothing to the entry and counts at its bound for the budget (FR-021).

**Rationale**: These are the fields of the library's types at the pinned version. The guide on reasoning shows an example in which the reasoning tokens are part of `output_tokens`; with the effort `none` they are expected to be zero, and the three-question check shows it.

## 7. The bound of a call and of a question

**Decision**: The bounds are computed once, before the first question, from the config, the index, the corpus file and the question set, with no call to a provider.

- *Bytes* means the number of bytes of a text in UTF-8. The upper limit of the input tokens of a text is its number of bytes.
- **Embedding call.** Input limit: the bytes of the longest question of the run's question set, plus 16. Bound: that limit × the embedding model's input price ÷ 1,000,000.
- **Generation call.** Input limit: the bytes of the instructions, plus the bytes of the longest message that the layout of FR-005 can produce, plus 256. The longest message is taken as: the fixed words of the layout; k times (the bytes of the longest passage of the index + the bytes of the longest article url of the corpus + 16); and the bytes of the longest question of the set. Bound: that limit × the input price ÷ 1,000,000, plus the limit on output tokens × the output price ÷ 1,000,000.
- **Question.** The largest sum of bounds over the calls that the limit on model calls allows: with a limit of *n* calls, the larger of (one embedding bound + (*n* − 1) generation bounds) and (*n* embedding bounds).
- The command prints the three bounds before the first question and records the bound of a question with the run.
- After every reply with token counts, the command compares the cost of the reported tokens with the bound of that call. It counts the calls that cost more than their bound, prints the count and records it. The count is expected to be 0.

**Rationale**:

- FR-019 wants the bound of a question to be the same for every question of a run and to need no call. The longest passage, the longest url and the longest question are known before the first question, so one number serves the whole run. The longest question and the longest url come from the question set and the corpus file; FR-019 names them since the clarification of 2026-11-29.
- A token of a byte-level tokenizer covers at least one byte of the text, so a text has no more tokens than bytes. English help-center text has about four bytes per token, so the limit is several times the true count, and the looseness costs only the last few cents of a budget: the run stops when what is left is less than one bound of a question.
- The additions of 16 and 256 tokens stand for what a provider adds around the text of a request. They are chosen, not read from a source; that is why every reply is compared with its bound.

**The numbers for `baseline-001`.** The longest passage, url and question are not known in the planning workspace: it holds neither the dataset nor the index. The table gives the arithmetic under two assumptions for the longest passage: 2,000 bytes, which holds if the longest passage is plain ASCII at the 2,000 characters of the splitting rule, and 8,000 bytes, the most that 2,000 characters can take in UTF-8. The longest url is assumed at 150 bytes and the longest question at 1,500 bytes. The instructions are 356 bytes. The command prints the exact numbers.

| | Longest passage 2,000 bytes | Longest passage 8,000 bytes |
|---|---|---|
| Input limit of a generation call | 356 + 32 + 5 × (2,000 + 150 + 16) + 1,500 + 256 = 12,974 | 356 + 32 + 5 × (8,000 + 150 + 16) + 1,500 + 256 = 42,974 |
| Bound of a generation call | 12,974 × 0.10 ÷ 10⁶ + 1,000 × 0.50 ÷ 10⁶ = 0.0012974 + 0.0005 = 0.0017974 | 0.0042974 + 0.0005 = 0.0047974 |
| Bound of an embedding call | (1,500 + 16) × 0.02 ÷ 10⁶ = 0.00003032 | the same |
| Bound of a question, 4 calls | 0.00003032 + 3 × 0.0017974 = 0.00542252 | 0.00003032 + 3 × 0.0047974 = 0.01442252 |

The budget of 1.00 covers the bound of one question many times over (FR-012, step 11). In both columns the run stops only when less than about one and a half cents of the budget are left.

**Alternatives considered**:

- Counting tokens with a tokenizer library: a new dependency, and the tokenizer of this model would be one more fact to check.
- Asking the provider to count the input tokens before each call: it is a call to the provider, which FR-019 excludes, and it doubles the requests.
- A bound per question from its own retrieved passages: tighter, but the passages are known only after the embedding call, so the question would already be asked when the run stops.

## 8. An estimate of the cost of the baseline

This section is an estimate. No run exists, and nothing below is a measurement of the pipeline.

**Basis.** One measured number: the build record of `wixqa-001` reports 2,946,269 tokens for 11,656 passages, 252.8 tokens per passage on average, counted by the embedding provider. Everything else is an assumption, named as such.

| Per question | Typical | Cautious |
|---|---|---|
| Five passages | 5 × 253 = 1,265 tokens (the measured average) | 5 × 500 = 2,500 tokens (every passage at the 2,000 characters of the splitting rule, at four characters per token) |
| Urls and numbers of the five passages | 125 (assumption) | 125 |
| Instructions | 85 (356 bytes at about four bytes per token) | 85 |
| Question and what the provider adds | 60 (assumption) | 220 |
| Input tokens of generation | 1,535 | 2,930 |
| Output tokens | 300 (assumption) | 1,000 (the limit) |
| Generation | 1,535 × 0.10 ÷ 10⁶ + 300 × 0.50 ÷ 10⁶ = 0.0001535 + 0.00015 = 0.0003035 | 0.000293 + 0.0005 = 0.000793 |
| Embedding of the question, 40 tokens (assumption) | 0.0000008 | 0.0000008 |
| One question | about 0.0003 | about 0.0008 |
| 200 questions | **about 0.06 US dollar** | **about 0.16 US dollar** |

**Does it fit?** By the estimate, yes: the cautious figure uses about one sixth of the budget of 1.00, the typical one about one sixteenth. The retrieved passages may be longer than the average passage, which the cautious column covers; failed attempts that are tried again add calls, and the cautious figure leaves room for six times its amount.

**What the estimate does not prove.** The guaranteed worst case does not fit: 200 questions at one embedding bound and one generation bound each come to 200 × 0.0018277 = 0.37 under the first assumption of section 7 and to 200 × 0.0048277 = 0.97 under the second, and a question with three failed generation calls counts three bounds. So the plan does not promise that the run completes; it promises, with the spec, that the run stops before it spends more than 1.00. If it stops, its record shows how far it came and what it spent, it is not the baseline, and the owner decides.

The three-question check (AC-032) is the first measurement: its record gives the true tokens of three questions on the example data, before the baseline is paid for.

## 9. The time limit of a question

**Decision**: A question is worked on in a thread of its own, and the run waits for it for the time limit of the config. When the limit passes, the run records `timeout` and goes on to the next question; what the thread still returns is discarded. In addition every call gets the time left of its question as its own limit: the provider's client as its timeout, the search as the statement limit of its transaction.

**Rationale**: FR-009 wants the limit to cover the calls, the waits between them and the search, and the latency of a timed-out question to be about the limit. The timeout of the HTTP client limits the wait for the next bytes and not the whole call, so alone it does not bound a question; the wait of the run does. The call's own limit makes the abandoned work end soon, so that it does not run next to later questions for long.

**Alternatives considered**:

- Only the client's timeout: no bound on the whole question.
- A process per question that is killed at the limit: a bound that cannot be evaded, at the price of a connection to the store and a client per question; more than a run at concurrency 1 needs.
- `asyncio` with cancellation: the code of specs 1 and 2 is synchronous, and the store's driver is used synchronously.

## 10. Exact cosine search

**Decision**: One statement per question:

```sql
SELECT article_id, passage_no, text, 1 - (embedding <=> %s::vector) AS similarity
FROM idx_<index>.passages
ORDER BY embedding <=> %s::vector, article_id, passage_no
LIMIT %s
```

It runs in a transaction that first executes `SET LOCAL enable_indexscan = off` and sets `statement_timeout` to the time left of the question. No approximate index is created on the table, now or by this feature.

**Rationale**:

- pgvector's README: "By default, pgvector performs exact nearest neighbor search, which provides perfect recall", and an index is what makes a search approximate. `store.create_index` creates the table with its primary key and no vector index, so the statement compares the question with all 11,656 passages. `<=>` is the cosine distance, and the README gives the similarity as one minus that distance.
- `SET LOCAL enable_indexscan = off` is the README's way to force an exact search. It costs nothing today and keeps FR-003 true if somebody later adds an index to the table.
- The two further sort keys give the order of FR-003 for passages of equal distance.
- 11,656 vectors of 1,536 numbers are compared in one pass. No time was measured; the expectation that a pass takes well under a second is an assumption, and the three-question check and the first run show the latency.

**Alternatives considered**: an HNSW or IVFFlat index: approximate, with settings that would become parameters of the pipeline; FR-003 excludes it.

## 11. Time limits on the store

**Decision**: `store.connect` passes `connect_timeout=10` to the driver and sets `statement_timeout` to 60 seconds for the session with the connection option `-c statement_timeout=60000`. The search of a question lowers the statement limit for its transaction to the time left (section 10). A limit that passes raises `store.Unreachable` with a message that names the number of seconds, which the commands print as their reason.

**Rationale**:

- The store's driver is psycopg 3.3.9 with the libpq of its binary package. Its `connect` takes the limit from `connect_timeout` and waits for the whole exchange that opens a session, not only for the first packet (`psycopg/connection.py`, `psycopg/conninfo.py` and `psycopg/waiting.py` at that version): a store that accepts the connection and stays silent is covered, as FR-022 requires. Without the parameter the driver waits 130 seconds, which is why AC-022 and AC-023 are red today: `timeout 30` ends them first.
- The driver's lowest limit is 2 seconds; 10 is above it.
- `statement_timeout` is a setting of PostgreSQL that ends a statement on the server. A server that stops answering in the middle of a statement is not covered by it; for a question the wait of section 9 covers that case, and for the audit and the build the limit of the workflow's job does.

**Alternatives considered**: the limits as settings of the environment: FR-022 fixes them for every command, and a setting would have to be recorded with a run.

## 12. The seam to the providers, and the stand-ins

**Decision**: The pipeline talks to two objects, an *embedder of questions* and a *generator*, and to nothing of the `openai` library directly. The module `providers.py` defines what they return and raise and holds the two real ones; the module `standin.py` holds the two that read a directory. `index build --stand-in` gives `index.build` a stand-in with the attributes and the method of `embedding.Embedder`, the seam that spec 1 already has. The names are fixed in [contracts/pipeline.md](contracts/pipeline.md), the directory in [data-model.md](data-model.md).

**Rationale**:

- FR-025 asks for stand-ins that prescribe a vector, a reply, token counts and three kinds of failure. With a seam of two calls, a stand-in is two small classes, and every status, the budget stop and the repeatability can be shown without a key.
- The stand-in finds its prescription by the exact text: the text to embed, and the question at the end of the message. A text without a prescription fails for good with a reason that names the text, so a mistake in the example data shows as an `error` and not as a silent default.
- The stand-in sleeps for a prescribed delay and then replies. The pipeline has to abandon it, which is the real behaviour of a timeout.
- The seam is not support for other providers (constitution, "Scope and Non-Goals"): the real side knows one provider, and the stand-in exists for the checks of this repository.

**Alternatives considered**:

- A fake HTTP server that speaks the provider's protocol: it tests the library as well, but it needs a port, a process and the provider's wire format in the test data.
- Recorded replies of the real provider: they cannot be written by hand before the implementation, so the tests could not be written first.
- Patching the library in the tests: the acceptance checks run the command as a process and cannot patch it.

## 13. Writing the record

**Decision**: The three files are written into a new directory next to the runs directory, `<runs directory>.writing/<run id>/` (for the study `evals/runs.writing/<run id>/`), checked there with the run check of spec 2, and the directory is then renamed to `<runs directory>/<run id>`. A record that fails its check is moved to `data/rejected-runs/<run id>/`, outside version control, and the command ends as not carried out. `results.jsonl` is written in the order of the set, with the bytes that `json.dumps(entry, ensure_ascii=False)` gives; `run.json` and `summary.json` with `json.dumps(document, indent=2, ensure_ascii=False)` and a line feed at the end, as spec 2's contract has it.

**Rationale**: FR-013: the record enters the registry only as a whole and only when it passes the check. A rename between two directories of the same parent is one step for the file system. The registry check of spec 2 takes every directory of the runs directory for a run, so the working directory stands outside it, and `runs.py` needs no change for it. The check is made with `runs.examine` on the working place, with the runs directory given as `<runs directory>.writing`, so the record is examined exactly as it will stand. The entries are kept in memory until the end: 200 entries are small.

**Alternatives considered**: writing `results.jsonl` line by line into the registry while the run goes on: a run that is interrupted would leave half a record there.

## 14. The pipeline config as a file

**Decision**: One JSON file per config, `evals/configs/<name>.json` for the study and `tests/data/configs/` for the examples. It holds the fields of `config` in `run.json` that describe the pipeline, with the same names, and `name`. The run copies them into `run.json`, adds `dataset`, `question_set` and `experiment: null`, and records the name of the config next to the identity. The key names are in [contracts/records.md](contracts/records.md).

**Rationale**: FR-002 wants the config in the repository so that a paid run can be read before it starts. With the same names in the file and in the record, a reader compares them with `diff`. The name stands outside `config` so that an experiment, which will have a config of its own name, differs from the baseline in one parameter and not in two (Principle VI). `evals/configs/` is next to the question sets and the runs that it belongs with.

**Alternatives considered**: options on the command line for every parameter: a run would be described by a line in a workflow file, and the prompt does not fit an option.

## 15. How a run record reaches the branch

**Decision**: The DevOps agent adds to `acceptance.yml` two ways for a person to start a paid step, each by a label on the pull request, and one recording job.

- The label `acceptance:paid` runs the tests marked `paid`: the one test of AC-032.
- The label `run:baseline` restores `wixqa-001` from its snapshot, fetches the dataset, and types the command of AC-033 once. Exit code 0 or 3: the directory `evals/runs/<run id>/` is checked with `run check --run <run id>`, saved as an artifact, and a job `record-run`, with the right to write and no code of the repository run in it, adds it to the branch in one commit, `chore(evals): record the run <run id> (workflow run <id>)`. Exit code 3 then fails the job, so that an incomplete run is recorded and is not taken for the baseline. Exit code 2: nothing is recorded.
- Nothing is ever recorded for `main`. `check-worktree.sh` gets a switch that allows the three files of one new run.

**Rationale**: This is the pattern of the index record and of the question sets (spec 1 research, section 4; spec 2 research, section 13). A label starts the workflow as it is in the pull request; the "Run workflow" button works only for a file on the default branch, and the baseline is made before the merge. Two labels keep the two paid steps apart, so that the owner's go-ahead is given for each. A run that spent money leaves its record also when it stopped at its budget (FR-020).

**Alternatives considered**: a workflow of its own, started by the button: not possible before the file is on `main`. Committing the record by hand from the artifact: the fallback if the job cannot push.

## 16. Tests: names, markers, tiers

**Decision**: One acceptance test per check, `tests/acceptance/test_s3_ac_NNN_<words>.py`. Two new markers next to `store`, `provider` and `real_data`: `paid`, for the test that calls the generation provider (AC-032), and `baseline`, for the tests that need the recorded baseline (AC-033's reading of the output is done by the workflow step; AC-034 is the test).

| Checks | Needs | Marker | Runs in |
|---|---|---|---|
| AC-014 to AC-016, AC-019, AC-024 to AC-031 | The checkout | none | A workspace, `checks` |
| AC-001 to AC-013, AC-017, AC-018, AC-020, AC-021 | PostgreSQL | `store` | `checks`, `acceptance` |
| AC-022, AC-023 | The checkout and `timeout` of coreutils | none | A workspace, `checks` |
| AC-032 | PostgreSQL, the provider key | `store`, `provider`, `paid` | `acceptance` with the label `acceptance:paid` |
| AC-033 | PostgreSQL, the key, the dataset, the restored index | none: a step of the workflow | `acceptance` with the label `run:baseline` |
| AC-034 | The checkout with the baseline record and the line of `PROJECT.md` that names it | `baseline` | Everywhere, once the record is on the branch and `PROJECT.md` names it; left out by `-m "not baseline"` until then |

**Rationale**: The tiers of specs 1 and 2 stay. `paid` keeps the generation provider out of every run that was not asked for by its own label. `baseline` lets AC-034 be written first and red without making `checks` red for the weeks before the baseline exists; the DevOps agent removes the exclusion in a commit that follows the record and the line of `PROJECT.md` that names the run as the baseline (changed on 2026-11-29 with the correction of AC-034: the check finds the run by that line).

## Facts checked on 2026-11-29

| Fact | Source |
|---|---|
| `gpt-6-luna` is the model's only listed identifier ("default snapshot"); it is served by Responses, Chat Completions and Batch; reasoning efforts none, low, medium (default), high, xhigh, max; 128,000 output tokens at most; 0.10 per million input tokens, 0.50 output, 0.125 cache writes, 0.01 cached input | `https://developers.openai.com/api/docs/models/gpt-6-luna.md` |
| `text-embedding-3-small` is the model's only listed identifier; 0.02 per million tokens; served by the Embeddings endpoint; no deprecation notice on its page | `https://developers.openai.com/api/docs/models/text-embedding-3-small.md` |
| `max_output_tokens` is an upper bound "including visible output tokens and reasoning tokens"; reasoning tokens are billed as output tokens; at the limit the reply is `incomplete` with the reason `max_output_tokens`, possibly before any visible text | `https://developers.openai.com/api/docs/guides/reasoning.md`; `openai` 3.59.0, `types/responses/response_create_params.py` |
| Prompt caching is on by default; 1,024 tokens is the least cacheable length; writes are billed at 1.25 times the input price; with the mode `explicit` and no breakpoint the request uses no caching and creates no cache write; the options are documented for Responses | `https://developers.openai.com/api/docs/guides/prompt-caching.md`; `openai` 3.59.0, `PromptCacheOptions` |
| `service_tier`: `default` is standard pricing; unset means `auto`, the project's setting | `openai` 3.59.0, `types/responses/response_create_params.py` |
| The usage fields of a reply and of an embedding reply; the reasons of an incomplete reply (`max_output_tokens`, `content_filter`, `max_messages`, `steered`); the library retries 408, 409, 429 and 500 and above, twice by default | `openai` 3.59.0: `types/responses/response_usage.py`, `types/create_embedding_response.py`, `types/responses/response.py`, `_base_client.py`, `_constants.py` |
| A reply is stored by the provider for at least 30 days unless the request says otherwise (`store`, true when omitted) | `openai` 3.59.0, `types/responses/response_create_params.py` |
| Which errors the provider says to retry; billing and quota errors are not cured by a retry | `https://developers.openai.com/api/docs/guides/error-codes.md` |
| `gpt-6-luna` is on the deprecations page only as the replacement of other models; `gpt-5-nano` is listed for shutdown on 2026-12-11 with `gpt-6-luna` as its replacement; `text-embedding-3-small` appears only as a replacement of retired models | `https://developers.openai.com/api/docs/deprecations` |
| pgvector searches exactly by default; `<=>` is the cosine distance; `SET LOCAL enable_indexscan = off` forces an exact search | `https://github.com/pgvector/pgvector`, README |
| The table of an index has a primary key and no vector index; `store.connect` passes no time limit today | `src/wixqa_rag/store.py` at commit 4a6ba46 |
| psycopg 3.3.9 applies `connect_timeout` to the whole opening of a session; its default is 130 seconds, its lowest value 2 | `.venv`, `psycopg/connection.py`, `psycopg/conninfo.py`, `psycopg/waiting.py` |
| 2,946,269 tokens for 11,656 passages of `wixqa-001`; splitting rule `line-pack-v1` with at most 2,000 characters | `evals/indexes/wixqa-001/build.json` |
| The 13 example run records of spec 2 hold no `not_asked` entry and no `null` latency, stand in the order of their set, and have a context for every answered and `no_answer` entry | A script over `tests/data/runs/` and `tests/data/runs-invalid/` on 2026-11-29 |

## Not checked

| Point | Why not | Confirmed by |
|---|---|---|
| The standard prices of both models on the provider's pricing page | The page shows its tiers in tabs that the text form does not name; see section 3 | A person reads the Standard tab before the label `acceptance:paid` is set; the config is corrected first if it differs |
| That `gpt-6-luna` accepts `reasoning.effort` `none`, `prompt_cache_options` with the mode `explicit`, and `service_tier` `default` in one request | The workspace has no key | AC-032: three questions with `error 0` |
| That a reply then reports no cached tokens, no cache-write tokens, no reasoning tokens and the tier `default` | The same | AC-032: the count that the command prints, and the three entries |
| That no call costs more than its bound: a token is at least one byte, and 16 and 256 tokens cover what the provider adds | Chosen, not read from a source (section 7) | Every run: the command prints and records the number of calls above their bound; AC-032 first |
| The longest passage, url and question, and with them the exact bounds for `baseline-001` | The workspace holds neither the dataset nor the index | The command prints the bounds before the first question |
| The cost of the baseline | No run exists; section 8 is an estimate | The baseline run |
| The latency of a search over 11,656 passages and of a question | Nothing was measured | AC-032 for the example index; the baseline for `wixqa-001` |
| Whether the model accepts a temperature | The documents that were read do not say | Not needed: none is sent |
| That the recording job can push a run record to the branch | It needs GitHub | The run started by the label `run:baseline` |

## Constitution

Checked against version 1.3.0; the table is in [plan.md](plan.md), "Constitution Check". The research raised one point for the owner: the two request settings of section 4, without which FR-016 and FR-019 would not hold against the provider's default behaviour. The owner confirmed them on 2026-11-29.

# Contract: the pipeline and the providers as Python modules

**Feature**: `003-end-to-end-skeleton` | **Date**: 2026-11-29 | **Plan**: [../plan.md](../plan.md)

The Python names of the pipeline, of the seam to the two providers, of the stand-ins and of the command `run make`, for two readers: the testing agent, who writes unit and integration tests before the code exists, and the coding agent. The harness that the pipeline calls when it writes a record is fixed in spec 2's [contracts/harness.md](../../002-evaluation-harness/contracts/harness.md).

Only the names in this file are a contract. Everything else in the modules, and every name that starts with an underscore, may change without notice.

## Which module does what

| Module | Concern | Imports of the project |
|---|---|---|
| `providers.py` | What a provider returns and raises; the two real providers | `settings` |
| `standin.py` | The stand-ins and their directory | `providers` |
| `pipelineconfig.py` | Reading and checking a pipeline config | none |
| `bounds.py` | The bounds of a call and of a question; pure functions | none |
| `pipeline.py` | One question: retrieve, compose, generate, classify | `providers`, `store` |
| `making.py` | The command `run make`: the steps before a run, the loop with the budget, the record | `audit`, `bounds`, `cli`, `dataset`, `index`, `metrics`, `pipeline`, `pipelineconfig`, `providers`, `questionsets`, `runs`, `settings`, `standin`, `store` |
| `store.py` | Changed: time limits, the search, the longest passage | `settings` |
| `metrics.py`, `runs.py` | Changed for the sixth status, the incomplete run, and the two new rules of the check | As before: neither imports `store`, `embedding`, `audit`, or a module of this table |

## `wixqa_rag.providers`

```python
from wixqa_rag import providers

reply = embedder.embed("How do I connect a domain?", time_left=58.0)     # EmbeddingReply
reply = generator.generate(instructions, message, time_left=57.2)        # GenerationReply
```

| Name | Kind | Meaning |
|---|---|---|
| `EmbeddingReply` | value | `vector` (a list of numbers), `input_tokens`, `model` (the name in the reply) |
| `GenerationReply` | value | `text`, `input_tokens`, `output_tokens`, `model`, `cut_off` (truth value), `service_tier`, `cached_tokens`, `cache_write_tokens`, `reasoning_tokens` |
| `TemporaryFailure` | exception | The call failed in a way that FR-008 tries again. `reason` is one line without a secret |
| `FailureForGood` | exception | The call failed in a way that is not tried again; the question ends as `error`. `reason` as above |
| `RunFailure` | exception | The failure concerns the run as a whole (FR-007). `reason` as above |
| `QuestionEmbedder` | protocol | `model` (text) and `embed(text, time_left)`, which returns an `EmbeddingReply` or raises one of the three |
| `Generator` | protocol | `model` (text) and `generate(instructions, message, time_left)`, which returns a `GenerationReply` or raises one of the three |
| `OpenAIQuestionEmbedder(model)` | class | The real embedder of questions: one request to the Embeddings endpoint per call, no retry of the library |
| `OpenAIGenerator(model, reasoning_effort, max_output_tokens, service_tier)` | class | The real generator: one request to the Responses endpoint per call, with the settings of research.md, sections 2 and 4, and no retry of the library |
| `classify(error)` | function | The class of a library error or of an incomplete reply, by the table of research.md, section 5: returns the exception to raise |

Rules:

1. One call of `embed` or `generate` is one request to the provider: one model call of FR-008. Neither waits and tries again.
2. Neither returns after `time_left` seconds without having raised: the client's timeout is `time_left`. A call that ran out of time raises `TemporaryFailure`; the caller sees that the time of the question is over.
3. The client is made at the first call, and only then is `OPENAI_API_KEY` read, as in `embedding.Embedder`.
4. A reply without text raises `FailureForGood`. A reply that was cut off and has text is returned with `cut_off` set.
5. `reason` never holds the text of a library's error as it stands; it names the kind of failure and the HTTP status, for example `the provider reported a rate limit (HTTP 429)`.
6. Each of the three exceptions is made with its reason as its one argument, as in `TemporaryFailure("the provider reported a rate limit (HTTP 429)")`. None of the three is a subclass of another.
7. `classify` returns a `TemporaryFailure` for the library's `APITimeoutError`, and a `FailureForGood` for an error that the table of research.md, section 5, does not list.
8. Neither of the two OpenAI classes takes a client: each makes its own by calling `openai.OpenAI`. `max_retries=0` and the timeout may be given to the constructor, to `with_options(...)` or to the request; the timeout in force for a request is the `time_left` of that call, so it differs from call to call.
9. `OpenAIGenerator.generate` applies rule 4 to the reply it received. A reply with the status `incomplete` for `content_filter` raises `FailureForGood`, also when it has text.
10. The embedding request carries the model and, as `input`, the text or a list that holds only the text. The generation request carries, as `input`, the message as a text or as one message of the role `user`; it has no key besides `model`, `instructions`, `input`, `reasoning`, `max_output_tokens`, `prompt_cache_options`, `service_tier` and `timeout`.

## `wixqa_rag.standin`

| Name | Kind | Meaning |
|---|---|---|
| `StandInError` | exception | The directory cannot be read, or a file does not have the form of data-model.md, "Stand-in directory". The message names the file |
| `read(directory)` | function | Reads both files and returns a `StandIns`; raises `StandInError` |
| `StandIns` | value | `question_embedder` (a `QuestionEmbedder`), `generator(service_tier)` (returns a `Generator`), and `index_embedder` (an object with the attributes `provider`, `model`, `dimensions`, `price_usd_per_million_tokens` and the method `embed(texts)` of `embedding.Embedder`, for `index.build`) |

The stand-ins follow the rules of `providers`: one call is one model call; a prescribed delay is waited, at most `time_left`, and then the call raises `TemporaryFailure` as a real call that ran out of time does; a text without a prescription raises `FailureForGood`. `index_embedder.embed` raises `RuntimeError` for a text without a prescription or with a prescribed failure, which ends `index build` as not carried out.

`read` takes the directory and nothing else. The stand-ins have no clock of their own: a prescribed delay passes in real time, and `time.sleep` is one way to wait it. `index_embedder.provider` is a text that is not empty and is not `openai`. `index_embedder.embed(texts)` returns a value with `vectors` (one for each text, in the order of the texts), `tokens` (the sum of the prescribed counts) and `model`. A file in which a text or a question occurs twice, or in which a vector does not have `dimensions` numbers, raises `StandInError`.

## `wixqa_rag.pipelineconfig`

| Name | Kind | Meaning |
|---|---|---|
| `ConfigError` | exception | The file cannot be read as one JSON object (step 3 of the steps before a run) |
| `NotSound` | exception | The config breaks a rule of data-model.md, "Pipeline config" (step 4). `reason` names the field |
| `PipelineConfig` | value | `name`, `document` (the fields of the file without `name`, in the order of the contract: what goes into `config` of `run.json`), and the values as attributes: `index`, `embedding_model`, `generation_model`, `instructions`, `no_answer`, `top_k`, `reasoning_effort`, `max_output_tokens`, `service_tier`, `timeout_seconds`, `max_calls`, `retry_wait_seconds`, `prices` |
| `read(file)` | function | Returns a `PipelineConfig`; raises `ConfigError` or `NotSound` |

`NotSound.reason` is the whole reason line of step 4, without `reason: `: it starts with `the config <FILE>`, where `<FILE>` is the file as it was given to `read`, and it names a field by its dotted path, as in `the config <FILE> lacks limits.max_calls`.

## `wixqa_rag.bounds`

Pure functions on numbers and texts; exact arithmetic with `fractions.Fraction`, as `metrics`.

| Name | Kind | Meaning |
|---|---|---|
| `LAYOUT_BYTES`, `PER_PASSAGE_BYTES`, `EMBEDDING_ALLOWANCE`, `GENERATION_ALLOWANCE` | whole numbers | 32, 16, 16 and 256 (data-model.md, "The bounds") |
| `embedding_input_limit(longest_question_bytes)` | function | A whole number |
| `generation_input_limit(instructions_bytes, top_k, longest_passage_bytes, longest_url_bytes, longest_question_bytes)` | function | A whole number |
| `call_bound(input_limit, output_limit, price)` | function | A `Fraction`: `price` is one object of `config.prices`; `output_limit` is 0 for an embedding call |
| `question_bound(embedding_bound, generation_bound, max_calls)` | function | A `Fraction`: the larger of the two sums of data-model.md |

## `wixqa_rag.pipeline`

```python
from wixqa_rag import pipeline

context = pipeline.compose_context(passages)                 # the text of FR-005
message = pipeline.compose_message(context, question)        # context + "\n\nQuestion: " + question
outcome = pipeline.answer(question_id, question, settings_of_the_run)
```

| Name | Kind | Meaning |
|---|---|---|
| `LAYOUT` | text | `"passages-question-v1"` |
| `Passage` | value | `article_id`, `passage_no`, `text`, `similarity`, `url` |
| `compose_context(passages)` | function | The context of data-model.md, "The layout" |
| `compose_message(context, question)` | function | The message |
| `status_of(text, no_answer)` | function | `"no_answer"` when the text without the white space at its two ends is `no_answer`, otherwise `"answered"`. The text is not empty |
| `sources_of(passages)` | function | The sources of FR-006: a list of dictionaries with `article_id` and `url` |
| `Call` | value | One model call that was made: `model`, `input_tokens` and `output_tokens` (both `None` when the call ended without token counts) |
| `Outcome` | value | `entry` (the document of the line of `results.jsonl`, without `cost_usd`, which the caller computes with `metrics.entry_cost`) and `calls` (the `Call` values of the question, in order) |
| `Settings` | value | What one question needs: the config, the embedder, the generator, a function that searches (`search(vector, top_k, time_left)` returns `Passage` values), a function that waits (`sleep(seconds)`), and a clock |
| `answer(question_id, question, settings)` | function | Works on one question to its end, by the table "How a question ends" of data-model.md, and returns an `Outcome`. It raises `providers.RunFailure` and nothing else. It does not enforce the time limit of the whole question from outside: it gives every call the time left and returns a `timeout` entry when no time is left |
| `timed_out_entry(question_id, partial)` | function | The `timeout` entry for a question whose thread did not return in time, from what the thread had reached (research.md, section 9) |

Rules:

1. `pipeline` reads no file and prints nothing. The search, the wait and the clock come in through `Settings`, so a unit test runs `answer` without a store, without waiting and with a clock of its own.
2. `entry["generation_list"]` is built from the passages that were placed in the message, and `entry["retrieved_list"]` from what `search` returned (FR-004).
3. The answer is recorded as returned; only `status_of` looks at it without its outer white space.
4. `Settings` is made with the keywords `config`, `embedder`, `generator`, `search`, `sleep` and `clock`. `config` is a `PipelineConfig`; `clock` is a function without arguments that returns seconds.
5. The entry of an `Outcome` has the sixteen fields of an entry other than `cost_usd`, and no other. The order of the keys is fixed for the line of `results.jsonl` only (contracts/records.md).
6. A `Call` for an embedding that reported its tokens has `output_tokens` 0.
7. `sleep` is called once before each further attempt, with `retry_wait_seconds` of the config, and not after the last call of a question.
8. A search that uses up the time of the question ends the question as `timeout`, whatever the search raised; `retrieved_list` and `retrieved` are then `null`.

## `wixqa_rag.making`

| Name | Kind | Meaning |
|---|---|---|
| `NAME` | text | `"run make"` |
| `DEFAULT_BUDGET_USD`, `LARGEST_BUDGET_USD` | numbers | 1.00 and 1.00 (FR-018) |
| `Budget` | class | The state of data-model.md, "The budget of a run": `spent`, `calls_at_bound`, `calls_above_bound`; `covers_a_question()`; `count(call, bound)` |
| `command(config_file, question_set, name, budget_usd=None, stand_in=None, data_dir=None, sets_dir=None, runs_dir=None)` | function | The command: prints the lines and the verdict and returns the exit code 0, 2 or 3 |

`command` receives `budget_usd` as the text that was typed, or `None` without the option: a budget that is no number is step 1 and not a wrong argument. A file or a directory is a `pathlib.Path`, or `None` without the option.

`making` reaches the store through `store.connect`, `store.state_of`, `store.article_ids`, `store.search`, `store.longest_passage_bytes` and the gate `audit.require_passed_audit` only; it executes no statement on a connection itself. It calls these, `runs.examine` and `standin.read` as attributes of their modules (`runs.examine(...)`), so that a test can put a double in their place.

## `wixqa_rag.store`: additions and changes

| Name | Kind | Meaning |
|---|---|---|
| `CONNECT_SECONDS`, `STATEMENT_SECONDS` | whole numbers | 10 and 60 (FR-022) |
| `connect()` | function | Changed: connects with the two limits. `Unreachable` gets the message `the vector store did not answer within <n> seconds` when a limit passed, and keeps `the vector store cannot be reached` otherwise |
| `search(connection, index, vector, top_k, time_left)` | function | The statement of research.md, section 10, in a transaction of its own with the statement limit `time_left`. Returns a list of tuples `(article_id, passage_no, text, similarity)`. Raises `Unreachable` when the limit passed |
| `longest_passage_bytes(connection, index)` | function | The largest number of UTF-8 bytes of a passage text of the index; 0 for an index without passages |

Every SQL statement of the project stays in this file.

## `wixqa_rag.cli`: additions

`EXIT_CODES` gains `"stopped": 3`. The command `make` joins the group `run`; `index build` gains `--stand-in`. Both are carried out through `carry_out`.

## `wixqa_rag.metrics` and `wixqa_rag.runs`: changes

Fixed in spec 2's [contracts/harness.md](../../002-evaluation-harness/contracts/harness.md), which is edited for this feature: `STATUSES` with `not_asked`, the numbers of an incomplete run, the differences 17 to 20, the refusal of `runs.compare`, and `RunExamination.asked` and `.incomplete`.

## How `making.command` records a run

A sketch of the order, to show that nothing is missing.

1. The start time is taken; `runs.run_id(started_at, name)`.
2. Steps 1 to 8 of data-model.md; `pipelineconfig.read`, `standin.read` when asked for, `questionsets.read`.
3. `result = audit.require_passed_audit(index, data_dir, question_set=version, sets_dir=sets_dir)`; `AuditNotPassed` ends the command by step 9.
4. Steps 10 and 11; the bounds from `bounds`, with `store.longest_passage_bytes`, the corpus file and the questions of the set.
5. For each question of `question_set.questions`, in order: `Budget.covers_a_question()`; if not, this and every later question get a `not_asked` entry. Otherwise `pipeline.answer` in a thread, awaited for the time limit; `metrics.entry_cost` gives `cost_usd`; `Budget.count` for every call.
6. `run.json` from the identity, the budget's state and the config; `results.jsonl` from the entries; `runs.summary_document(run_document, question_set, entries, result.to_document())` for `summary.json`.
7. The three files go to `<runs directory>.writing/<run id>/`; `runs.examine` there; the directory is renamed into the runs directory, or moved to `data/rejected-runs/`.
8. The result lines; the verdict `done`, or `stopped` when an entry is `not_asked`.

## Rules

1. `metrics` and `runs` import none of the modules of this file. `providers`, `standin`, `pipelineconfig`, `bounds` and `pipeline` do not import `runs`, `metrics`, `audit` or `making`. So the check of a record cannot reach a provider, and the pipeline cannot reach the registry.
2. The `openai` library is imported in `providers.py` and `embedding.py` only, inside the function that makes the client.
3. `making.command` is the only function of this feature that writes a file, and it writes new files only.
4. No function of this file prints, except `making.command`.

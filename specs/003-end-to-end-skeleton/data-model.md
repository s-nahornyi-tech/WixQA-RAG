# Data model: End-to-end skeleton

**Feature**: `003-end-to-end-skeleton` | **Date**: 2026-11-29 | **Plan**: [plan.md](plan.md)

What this feature reads and writes, the rules that hold for it, and the example data in full. The names of fields and files are in [contracts/records.md](contracts/records.md); the lines that the command prints are in [contracts/cli.md](contracts/cli.md).

No run exists. Every number in this file belongs to example data written by hand, or is a value of the config that the spec fixes; none is a result.

## Overview

| Entity | Where | Written by | Read by |
|---|---|---|---|
| Pipeline config | `evals/configs/<name>.json`; `tests/data/configs/` for examples | An agent, in a pull request | `run make` |
| Stand-in directory | `tests/data/stand-in/` | The testing agent | `run make --stand-in`, `index build --stand-in` |
| Run record | `<runs directory>/<run id>/`, three files of spec 2 with additions | `run make`, once | `run check`, `run report`, `run compare`; spec 4 |
| Rejected record | `data/rejected-runs/<run id>/`, outside version control | `run make`, when its record fails the check | A person |
| Record of the baseline | One line of `PROJECT.md`, under "Decided" | The spec agent, once, after the owner's acceptance, with the owner's approval | AC-034; a reader |
| Index, build record, audit result, question set | As in specs 1 and 2 | Specs 1 and 2 | `run make` |

## Pipeline config

One JSON document that fixes everything the pipeline does with a question (FR-002). It is the `config` of `run.json` without the three fields that the run adds (`dataset`, `question_set`, `experiment`), and with a `name`.

| Field | Type | Rule | `baseline-001` |
|---|---|---|---|
| `name` | string | The name of the file without `.json`; lower-case letters, digits and single hyphens | `baseline-001` |
| `index` | string | An index identifier of spec 1 | `wixqa-001` |
| `models.embedding` | string | Equal to `embedding.model_requested` of the build record of the index (FR-003) | `text-embedding-3-small` |
| `models.generation` | string | The identifier sent to the provider | `gpt-6-luna` |
| `prompts.instructions` | string | The instructions of the request, not empty | The text of FR-005 |
| `prompts.layout` | string | `passages-question-v1`: the layout of FR-005, defined below | `passages-question-v1` |
| `prompts.no_answer` | string | The sentence for "cannot answer" | `I don't know.` |
| `retrieval.similarity` | string | `cosine` | `cosine` |
| `retrieval.search` | string | `exact` | `exact` |
| `retrieval.top_k` | integer | At least 1 *(Changed on 2026-11-30 by spec 007, `specs/007-exp-reranker`, FR-005: k is the number of passages passed to generation, and also the number of candidates the search returns when no reranker is used; with a reranking recipe the search returns the recipe's N candidates.)* | 5 |
| `reranking.enabled` | boolean | `false`: this feature has no reranker *(Changed on 2026-11-30 by spec 007, `specs/007-exp-reranker`, FR-005: the field is `false`, no reranker, or the name of a reranking recipe; see `specs/007-exp-reranker/data-model.md`, "The setting `reranking.enabled`".)* | `false` |
| `context.passages` | string | `all-retrieved`: every retrieved passage, in order *(Changed on 2026-11-30 by spec 007, `specs/007-exp-reranker`, FR-005: "every retrieved passage" is every passage of the list that retrieval hands on: the retrieved list without a reranker, the first k of the reranked order with one. The value is unchanged.)* | `all-retrieved` |
| `context.passage_text` | string | `whole`: the text as the index stores it | `whole` |
| `generation.reasoning_effort` | string | Sent as it stands | `none` |
| `generation.max_output_tokens` | integer | At least 1 | 1000 |
| `generation.temperature` | `null` | `null`: none is sent | `null` |
| `generation.prompt_cache` | string | `off`: the mode `explicit` with no breakpoint (research.md, section 4) | `off` |
| `generation.service_tier` | string | `default` | `default` |
| `limits.timeout_seconds` | number | Above 0: the time limit for one question | 60 |
| `limits.max_calls` | integer | At least 2: the limit on model calls for one question | 4 |
| `limits.retry_wait_seconds` | number | 0 or more: the wait before a further attempt | 2 |
| `seeds` | object | Empty | `{}` |
| `concurrency` | integer | 1: this feature asks one question at a time | 1 |
| `prices[]` | list of objects | As in spec 2: `model`, `usd_per_million_input_tokens`, `usd_per_million_output_tokens`; one for each of the two models, none twice | research.md, section 3 |

Rules:

1. Every field of the table is required. A config that lacks one, or has one of another type or outside its rule, is not sound (FR-012, step 4), and the reason names the field.
2. A further field is not sound either: the config is what a paid run does, and a field that the command does not know would be recorded as if it mattered.
   *(Added on 2026-11-30 by spec 006, `specs/006-exp-hybrid-search`: `retrieval.method` is an optional fourth key of `retrieval`. Absent, the method is the dense search of this feature and nothing of the record changes; its one written value is `hybrid-rrf-v1`; `"dense"`, `null` and every other value are not sound, and the reason names `retrieval.method` (spec 006, FR-001; data-model.md, "The setting `retrieval.method`").)*
3. `generation` is a fourteenth field of `config`, next to the thirteen of spec 2; `limits.retry_wait_seconds` is a third key of `limits`. Spec 2 allows a later spec to add fields, and its check ignores them.
4. The limits for waiting on the store are not in the config (FR-002, FR-022).
5. With stand-ins the config still names the models: the embedding model has to be the one that the stand-in index was built with (step 10 of "The steps before a run"), and the token counts and prices go by the names of the config.
6. A `name` that is not the name of its file is not sound, and the reason names `name`. A price that is not a number or is below 0, and a model that has two prices, are not sound, and the reason names `prices`.

**The layout `passages-question-v1`.** For the passages *p₁ … pₙ* in the order retrieved and the question *q*:

- the *context* is the line `Passages:`, an empty line, and for each passage the line `[i] <url>` followed by the text of the passage, with an empty line between two passages. It ends with the last character of the last passage, without a line feed. `<url>` is the `url` of the article of the passage in the corpus file;
- the *message* is the context, a line feed, an empty line, and `Question: ` followed by the question as published. In bytes: `context + "\n\nQuestion: " + q`.

With no passage (an index without passages) the context is `Passages:` alone.

## The bounds

Defined in research.md, section 7. In short, with *B(x)* the number of UTF-8 bytes of *x*:

| Number | Definition |
|---|---|
| Input limit of an embedding call | *B*(the longest question of the run's question set) + 16 |
| Bound of an embedding call | That limit × the embedding model's input price ÷ 1,000,000 |
| Input limit of a generation call | *B*(instructions) + 32 + `top_k` × (*B*(the longest passage of the index) + *B*(the longest article url of the corpus) + 16) + *B*(the longest question of the set) + 256 |
| Bound of a generation call | That limit × the generation model's input price ÷ 1,000,000 + `max_output_tokens` × its output price ÷ 1,000,000 |
| Bound of a question | The larger of: one embedding bound + (`max_calls` − 1) generation bounds; `max_calls` embedding bounds |

All of them are computed exactly, as fractions, and turned into floating-point numbers once, as spec 2 does with its numbers. The 32 covers the fixed words of the layout.

## The budget of a run

State that the run keeps: `spent`, an exact number that starts at 0; `calls_at_bound` and `calls_above_bound`, counters that start at 0.

1. Before the pipeline receives a question: when `spent` + the bound of a question is above the budget, the run stops. This question and every later one of the set get the status `not_asked` (FR-019, FR-020).
2. After a model call that returned token counts: `spent` grows by the cost of those tokens at the prices of the config. When that cost is above the bound of the call, `calls_above_bound` grows by 1.
3. After a model call that ended without token counts, by an error or by being abandoned: `spent` grows by the bound of the call, and `calls_at_bound` grows by 1 (FR-021).

A call that is abandoned at the time limit is counted when the limit passes, by rule 3, also if its reply arrives later.

## How a question ends

The steps of one question and the status of each way out (FR-006 to FR-009). *Calls* is the number of model calls made for the question. No call is sent when calls = `max_calls`: a question never makes more than `max_calls` model calls.

| Step | Way out | Status | What the entry holds besides the status |
|---|---|---|---|
| Embed the question | The call fails for good | `error` | Nothing: both lists absent |
| | The call fails temporarily, and calls = `max_calls` | `call_limit` | Nothing |
| | The call fails temporarily, and calls < `max_calls` | Wait, then this step again | |
| | The failure is about the run | The run ends as not carried out | No record |
| Search the index | The search fails | `error` | Nothing |
| Compose the context, send the request | Calls = `max_calls` already, so no call is left for the request (the embedding used every call) | `call_limit` | Both lists, the retrieved items, the context; no request is sent *(owner's decision of 2026-11-29)* |
| Compose the context, send the request | The call fails for good, or the reply has no text | `error` | Both lists, the retrieved items, the context |
| | The call fails temporarily, and calls = `max_calls` | `call_limit` | The same |
| | The call fails temporarily, and calls < `max_calls` | Wait, then the request again | |
| | The failure is about the run | The run ends as not carried out | No record |
| Read the reply | The text, with white space removed at both ends, is the sentence for "cannot answer" | `no_answer` | Lists, items, context, the answer as returned and its hash |
| | Any other text that is not empty | `answered` | The same, and the sources |
| Anywhere | The time limit of the question passes | `timeout` | What existed by then: the retrieved list once the search had returned, the generation list and the context once the first request had been sent |

The generation list and the context come into being at the moment the first request to the generation model is sent, from the passages placed in that request, or, when no call is left for that request, at the moment the request would have been sent, from the passages it would have held: the context is then the text that request would have carried; the retrieved list at the moment the search returns (FR-004). In this pipeline they hold the same article ids.

## Run record

The three files of spec 2, with what this feature fixes or adds. The check of spec 2 ignores the additions; the fields that it requires are unchanged.

### `run.json`

| Field | Type | Rule |
|---|---|---|
| The five fields of spec 2 | | `run_id`, `started_at`, `commit`, `uncommitted_changes`, `config` |
| `pipeline_config` | string | The `name` of the pipeline config |
| `budget_usd` | number | The budget of the run (FR-018) |
| `spent_usd` | number | What the run spent (FR-021); not above `budget_usd` provided the bounds hold; not below the total cost of the summary |
| `calls_at_bound` | integer | Model calls that ended without token counts |
| `calls_above_bound` | integer | Model calls whose reported cost is above their bound; expected 0 |
| `bound_of_a_question_usd` | number | The bound of a question of this run |
| `replies_off_price` | integer | Replies of the generation model that report a service tier other than the config's, or cached tokens, or cache-write tokens; expected 0 |
| `stand_ins` | boolean | `true` when the run was made with stand-ins |

`config` holds the fourteen fields: `dataset` and `question_set` as spec 2 defines them, the fields of the pipeline config without `name`, and `experiment: null`.

### An entry of `results.jsonl`

The ten fields of spec 2 and seven more (FR-010).

| Field | Type | Meaning |
|---|---|---|
| `retrieved` | list of objects, or `null` | For each item of `retrieved_list`, in the same order: `article_id`, `passage_no` (the position of the passage in its article, from 0, as the index stores it) and `similarity` (one minus the cosine distance) |
| `sources` | list of objects, or `null` | For `answered`: the articles of `generation_list`, each once, in the order of their first passage, as `article_id` and `url` |
| `model_reported` | string or `null` | The model name in the reply of the generation model |
| `answer_cut_off` | boolean or `null` | `true` when the reply was incomplete because the limit on output tokens was reached |
| `model_calls` | integer | Model calls made for the question |
| `reason` | string or `null` | For `error`, `timeout` and `call_limit`: what happened, in one line, without a secret |
| `generation_usage` | object or `null` | What the reply of the generation model reported besides the two token counts: `service_tier`, `cached_tokens`, `cache_write_tokens`, `reasoning_tokens` |

What an entry holds, by status. "When reached" means: when the step that produces it was reached (see "How a question ends").

| Field | `answered` | `no_answer` | `error`, `timeout`, `call_limit` | `not_asked` |
|---|---|---|---|---|
| `retrieved_list`, `retrieved` | Lists | Lists | Lists when the search had returned, else `null` | `null` |
| `generation_list`, `context` | Set | Set | Set when a request had been sent, else `null` | `null` |
| `answer`, `answer_sha256` | Set | Set | `null` | `null` |
| `sources` | List | `null` | `null` | `null` |
| `model_reported`, `answer_cut_off`, `generation_usage` | Set | Set | `null` | `null` |
| `reason` | `null` | `null` | Set | `null` |
| `tokens` | One object per model that reported tokens | The same | The same; empty when none did | Empty |
| `cost_usd` | From `tokens` | From `tokens` | From `tokens` | 0 |
| `latency_seconds` | Number | Number | Number | `null` |
| `model_calls` | 2 or more | 2 or more | 1 or more | 0 |

`tokens` holds one object for the embedding model, with `output_tokens` 0, and one for the generation model, each only when at least one call to that model reported tokens; the counts of several calls to one model are added.

### `summary.json`

The document that `runs.summary_document` of spec 2 returns, with the audit result of the gate (FR-013). For an incomplete run it follows the changed rules of spec 2's data model: `not_asked` as a sixth key of every status object, the cost per question and the latency over the questions asked.

## The record of the baseline in `PROJECT.md`

Added on 2026-11-29 with the fourth clarification of the spec made after the approval (FR-026, AC-034). The baseline is the run that this line names; nothing else marks a run as the baseline: not its name, not its place in the registry.

| Point | Rule |
|---|---|
| File and place | `PROJECT.md`, an item of the list under the heading `### Decided`, so between that heading and `### Open` |
| Form | `` - Baseline run: `<run id>`, accepted by the owner on <YYYY-MM-DD>. `` The line starts at the first column with `- Baseline run: `; the run identifier stands between the only two backticks of the line; the day is the owner's local date of the acceptance, in the form `2026-12-01`; the line ends with the full stop. Nothing else stands on the line |
| How often | At most once. No other line of `PROJECT.md` starts with `- Baseline run: ` |
| Before a baseline exists | No such line: nothing stands in its place, no placeholder and no empty identifier. This is the state of 2026-11-29 |
| The run it names | A directory `evals/runs/<run id>/` whose record is of a complete run of the pipeline config `baseline-001` on `golden-001` with the index `wixqa-001` and passes `run check --run <run id>` (FR-026, FR-032) |
| Who writes it | The spec agent prepares the change of `PROJECT.md` after the owner's acceptance; the owner approves it in the pull request of spec 3 (tasks.md, T110). No command of the package reads or writes `PROJECT.md` |
| How a command reads it | `` sed -n 's/^- Baseline run: `\([^`]*\)`, accepted by the owner on [0-9]\{4\}-[0-9]\{2\}-[0-9]\{2\}\.$/\1/p' PROJECT.md ``: it prints the run identifier, and nothing when the line is absent or has another form |

*Changed on 2026-12-04, issue #37:* commands no longer read the line; they read the current baseline from `evals/baseline.json` with `` jq -r '.baselines[] | select(.replaced == null) | .run' evals/baseline.json ``, and `python -m wixqa_rag baseline check` confirms that the file and the line agree. The row above is how a command read it until then.

If the owner later accepts another run in place of this one, that is a new decision of the owner, and the line is replaced, not repeated. A record of an earlier attempt stays in the registry and is not named anywhere in `PROJECT.md`.

## The steps before a run

FR-012 fixes the order and the verdict of each step. The reason that the command prints, and what each step needs:

| Step | Holds when | Verdict otherwise | Reason line |
|---|---|---|---|
| 1 | `--name` has the form of the name in a run identifier, and `--budget-usd` is a number above 0 | Not carried out | `<NAME> is not a name of a run`; `<X> is not a budget` |
| 2 | The budget is not above 1.00; `--stand-in` or `--data-dir` is not given together with the registry `evals/runs` | Refused | `the budget <X> is above the limit 1.00`; `a run with stand-ins is not written to evals/runs`; `a run on other data than the pinned dataset is not written to evals/runs` |
| 3 | The config file exists and is one JSON object | Not carried out | `the config <FILE> cannot be read` |
| 4 | The config is sound (rules 1 and 2 of "Pipeline config") | Refused | `the config <FILE> lacks <field>`; `… has a <field> that is not <rule>`; `… has no price for the model <model>`; `… has the field <field>, which is not a field of a pipeline config` |
| 5 | `DATABASE_URL` is set, and `OPENAI_API_KEY` unless `--stand-in` is given | Not carried out | One line per missing setting: `the environment variable <NAME> is not set` |
| 6 | For every registry: the commit of the code can be read. For `evals/runs`: the working tree does not differ from that commit | Refused | `the code differs from its commit <hash>`; not carried out with `the commit of the code cannot be read` when there is no checkout, for every registry (owner's decision of 2026-11-29) |
| 7 | The registry holds no directory named by the run identifier | Refused | `run <run id> exists in <runs directory>` |
| 8 | The data directory passes the dataset check; the question set exists and passes the check of `set check` | Not carried out | `the dataset check failed for <DIR>`; `question set <V> does not exist in <sets directory>`; `the check of question set <V> failed` |
| 9 | `require_passed_audit(index, question_set=V)` returns | Not carried out | `the audit of the index <index> failed` after the lines of the audit; `the audit of the index <index> was not carried out: <the audit's reason>` |
| 10 | `models.embedding` is the `model_requested` of the build record | Refused | `the config names the embedding model <a>, the index <index> was built with <b>` |
| 11 | The budget is not below the bound of a question | Refused | `the budget <X> does not cover one question, whose bound is <Y>` |

The start time, and with it the run identifier, is taken once, before step 1. The store is first reached in step 9; the stand-in directory is read between steps 4 and 5, and one that cannot be read ends the command as not carried out. Step 2 is decided on the runs directory as it was given: `evals/runs` is the registry of the study when `--runs-dir` is absent or names that directory: any path that, read from the root of the repository with symbolic links followed, leads to the same directory, such as `$PWD/evals/runs` or `evals/../evals/runs` *(a finding of the code review, 2026-11-29)*. Steps 2 and 6 use the same rule. A directory inside `evals/runs`, such as `evals/runs/sub`, is not the registry of the study but another registry (owner's decision of 2026-11-29).

In the reasons of steps 1 and 2, `<X>` is the budget as it was typed. In the reasons of step 4, `<field>` is the dotted path of the field, as the table of "Pipeline config" writes it. When `--stand-in` and `--data-dir` are both given together with `evals/runs`, step 2 prints one reason line, the one of the stand-ins. In step 9, `<the audit's reason>` is the reason as `index audit` words it (spec 1's contracts/cli.md): `index <ID> does not exist` for an index that the store does not hold, `the vector store did not answer within 10 seconds` for a store that stays silent.

## Stand-in directory

Two JSON files, written by hand (FR-025).

`embedding.json`:

| Field | Type | Meaning |
|---|---|---|
| `model` | string | The name of the stand-in embedding model; the name in a build record and in a config |
| `dimensions` | integer | The size of every vector |
| `price_usd_per_million_tokens` | number | The price that `index build --stand-in` writes into the build record |
| `texts[]` | list of objects | One per text that can be embedded |
| `texts[].text` | string | The exact text: a passage as `splitting.split` gives it, or a question as published |
| `texts[].vector` | list of numbers | Its vector, of `dimensions` numbers; absent when `fails` is set |
| `texts[].tokens` | integer | The token count that the stand-in reports |
| `texts[].fails` | string | Optional: `for good` or `temporarily`. The call then fails in that way and reports no tokens |

`generation.json`:

| Field | Type | Meaning |
|---|---|---|
| `model` | string | The name of the stand-in generation model |
| `questions[]` | list of objects | One per question that can be asked |
| `questions[].question` | string | The exact question: the text after the last `Question: ` of the message |
| `questions[].text` | string | The reply's text; absent when `fails` is set |
| `questions[].input_tokens`, `questions[].output_tokens` | integer | The token counts that the stand-in reports |
| `questions[].cut_off` | boolean | Optional: the reply is reported as cut off at the limit on output tokens |
| `questions[].delay_seconds` | number | Optional: the stand-in waits this long before it replies or fails |
| `questions[].fails` | string | Optional: `for good` or `temporarily`, on every attempt, without token counts |

Rules: a text or a question that the file does not list fails for good, with the reason `the stand-in prescribes nothing for <the first 60 characters>`. No text and no question occurs twice. The stand-in generator reports the service tier of the config and no cached, cache-write or reasoning tokens. The stand-ins never read `OPENAI_API_KEY` and never open a network connection. A build with the stand-in writes `model` of `embedding.json` into its build record as both `model_requested` and `model_reported`.

## Example data

Written by hand for the acceptance checks, and not taken from `Wix/WixQA`. Every number here is an illustration with a known answer, not a result. The spec's section "Acceptance Checks" states the same data in words; this section fixes what the spec leaves to the plan.

### `tests/data/stand-in/`

`embedding.json`: the model `stand-in-embedding`, 6 dimensions, a price of 1.0. Sixteen texts.

| Text | Vector | Tokens |
|---|---|---|
| The passage of `hx-001` to `hx-006`: `splitting.split` of the article's `contents`, which gives one passage each | 1 at position *i* for `hx-00i`, 0 elsewhere: `[1,0,0,0,0,0]` for `hx-001` | 50 |
| The question of `hxa-001` | `[3,2,1,0,0,0]` | 10 |
| `hxa-002` | `[2,0,3,1,0,0]` | 10 |
| `hxa-003` | `[3,0,1,2,0,0]` | 10 |
| `hxa-004` | `[0,3,2,0,1,0]` | 10 |
| `hxa-005` | none: `fails` is `for good` | none |
| `hxb-001` | `[1,0,0,3,2,0]` | 10 |
| `hxb-002` | `[1,2,3,0,0,0]` | 10 |
| `hxb-003` | `[2,1,0,0,0,3]` | 10 |
| `hxc-001` | `[3,2,1,0,0,0]` | 10 |
| `hxc-002` | `[2,3,0,0,0,1]` | 10 |

The vector of a question has 3 at the position of its nearest article, 2 at the second and 1 at the third, as the spec's table "Nearest passages" lists them. Its cosine similarities to the three passages are 3, 2 and 1 divided by √14, so no two of the three are equal; the other three passages have the similarity 0 and are beyond k = 3.

`generation.json`: the model `stand-in-generation`.

| Question of | `text` | Input / output tokens | Other |
|---|---|---|---|
| `hxa-001` | `Open Settings > Domains, select Connect a domain, enter the domain name, and enter the two name servers that are shown at the company where you bought the domain.` | 1000 / 100 | |
| `hxa-002` | `Check the DNS records of your domain under Settings > Domains > DNS records.` | 1000 / 100 | |
| `hxa-003` | `Check that the name servers at the company where you bought the domain are the two shown under Settings > Domains, then look at the DNS records.` | 2000 / 200 | |
| `hxa-004` | `I don't know.` | 2000 / 5 | |
| `hxa-005` | not listed: the embedding fails first | | |
| `hxb-001` | `Turn Secure connection off, wait 5 minutes, and turn it on again.` | 500 / 50 | `delay_seconds` 10 |
| `hxb-002` | none | | `fails` is `temporarily` |
| `hxb-003` | `A connected domain stays connected after the plan ends.` | 1500 / 150 | |
| `hxc-001` | `They are shown under Settings > Domains after you select Connect a domain.` | 1000 / 100 | |
| `hxc-002` | `The Basic plan includes 3 mailboxes for each domain.` | 1000 / 100 | |

The reply prescribed for `hxb-001` never reaches a record: the time limit of 2 seconds passes first. The texts are what the stand-in returns, not judged for being right; the answer of `hxa-002` is on purpose one that its passages suggest and its gold article does not.

### `tests/data/configs/`

| File | Content |
|---|---|
| `harness.json` | `name` `harness`; `index` `harness`; the models `stand-in-embedding` and `stand-in-generation`; the instructions, the layout and the sentence of `baseline-001`; `top_k` 3; `max_output_tokens` 300; `timeout_seconds` 2; `max_calls` 4; `retry_wait_seconds` 0.1; `concurrency` 1; prices: `stand-in-embedding` 1.0 input and 0.0 output, `stand-in-generation` 1.0 input and 2.0 output; every other field as in `baseline-001` |
| `harness-budget.json` | As `harness.json`, with `name` `harness-budget` and the prices: `stand-in-embedding` 0.0 and 0.0, `stand-in-generation` 0.0 input and 10.0 output |
| `harness-no-index.json` | As `harness.json`, with `name` `harness-no-index` and `index` `no-such-index` |
| `harness-other-embedding.json` | As `harness.json`, with `name` `harness-other-embedding`, `models.embedding` `other-embedding`, and the price of `other-embedding` in place of that of `stand-in-embedding` |
| `example-provider.json` | `baseline-001` with `name` `example-provider` and `index` `example`: the real models, for AC-032 |

With `harness-budget.json` the input prices are 0, so the bound of a generation call is 300 × 10.0 ÷ 1,000,000 = 0.003 whatever the input limit is, the bound of an embedding call is 0, and the bound of a question is 0 + 3 × 0.003 = 0.009.

`harness-other-embedding.json` is sound as a config, so it passes step 4. The index `harness` was built with `stand-in-embedding`, so step 10 refuses the run with a reason that names both models (AC-013).

### `tests/data/harness-one-more-article/`

A copy of `tests/data/harness/` with one more row in the corpus file: the article `hx-007`, with a url and a text of its own, and a manifest with the new row count, size and fingerprint of the corpus part and the same dataset name. The question parts are the same files, so the question set `harness` passes its check against this directory.

### `tests/data/runs-invalid-003/`

Seven run records for the question set `harness`. None has the fields that this feature adds to `run.json`; the check does not require them.

| Run | Built from | Passes | The one difference |
|---|---|---|---|
| `20261101T100000Z-example-a` | A copy of the record of spec 2 | Yes | |
| `20261101T100700Z-other-order` | `example-a`; the lines of `hxa-002` and `hxa-001` in this order | No | 17: `hxa-002 stands before hxa-001; the question set has them in the other order` |
| `20261101T100800Z-no-context` | `example-a`; `context` of `hxa-001` is `null` | No | 18 |
| `20261105T100000Z-example-e` | `example-a`; the entries of `hxa-004` to `hxb-003` are `not_asked` entries; `started_at` `2026-11-05T10:00:00Z`; the summary below | Yes; incomplete, 3 of 8 asked | |
| `20261105T100100Z-asked-after-not-asked` | `example-e`; the entry of `hxb-003` is that of `example-a`; the summary is the one that the computation gives from these entries | No | 19: `hxb-003 has the status answered after hxa-004, which was not asked` |
| `20261105T100200Z-not-asked-with-latency` | `example-e`; `latency_seconds` of `hxa-004` is 4.0; the summary of `example-e` | No | 19: `hxa-004 has the status not_asked and a latency_seconds` |
| `20261105T100300Z-incomplete-baseline` | `example-e`; `config.reranking.enabled` is `true`, and `config.experiment` names `20261105T100000Z-example-e`, the parameter `reranking.enabled`, the baseline value `false` and the value `true` | No | 20 |

Each record has its own `run_id` and `started_at`, and `summary.json` names the same run.

The numbers of `example-e`. Its three asked entries are those of `example-a`: `hxa-001` (gold `hx-001`; retrieved `hx-001`, `hx-002`, `hx-003`; generation `hx-001`, `hx-002`; 1.0 s; cost 0.0012), `hxa-002` (gold `hx-002`; retrieved `hx-003`, `hx-002`, `hx-001`; generation `hx-003`, `hx-001`; 2.0 s; 0.0012) and `hxa-003` (gold `hx-001`, `hx-003`; retrieved `hx-001`, `hx-004`, `hx-001`; generation `hx-001`, `hx-004`; 3.0 s; 0.0024).

| | All questions | Single-article | Multi-article |
|---|---|---|---|
| Questions | 8 | 4 | 4 |
| Status: `answered` / `not_asked`; the other four are 0 | 3 / 5 | 2 / 2 | 1 / 3 |
| Generation list: questions, mean `share_found`, `all_found`, share | 3, 0.5, 1, 0.3333… | 2, 0.5, 1, 0.5 | 1, 0.5, 0, 0.0 |
| Retrieved list: the same four | 3, 0.8333…, 2, 0.6666… | 2, 1.0, 2, 1.0 | 1, 0.5, 0, 0.0 |
| Cost: total, per question asked | 0.0048, 0.0016 | 0.0024, 0.0012 | 0.0024, 0.0024 |
| Latency: median, 95th percentile | 2.0, 3.0 | 1.5, 2.0 | 3.0, 3.0 |

Retrieval misses: `hxa-002` and `hxa-003`. Questions without gold articles: 0. In `summary.json` every status object of `example-e` has six keys, with `not_asked` last.

### What the run on the example gives

The spec's "Acceptance Checks" lists the lines. The values behind them, for the testing agent:

| Question | Status | Both lists | Model calls | Tokens: embedding; generation | Cost with `harness.json` |
|---|---|---|---|---|---|
| `hxa-001` | `answered` | `hx-001`, `hx-002`, `hx-003` | 2 | 10 / 0; 1000 / 100 | 0.00121 |
| `hxa-002` | `answered` | `hx-003`, `hx-001`, `hx-004` | 2 | 10 / 0; 1000 / 100 | 0.00121 |
| `hxa-003` | `answered` | `hx-001`, `hx-004`, `hx-003` | 2 | 10 / 0; 2000 / 200 | 0.00241 |
| `hxa-004` | `no_answer` | `hx-002`, `hx-003`, `hx-005` | 2 | 10 / 0; 2000 / 5 | 0.00202 |
| `hxa-005` | `error` | absent | 1 | none | 0 |
| `hxb-001` | `timeout` | `hx-004`, `hx-005`, `hx-001` | 2 | 10 / 0; none | 0.00001 |
| `hxb-002` | `call_limit` | `hx-003`, `hx-002`, `hx-001` | 4 | 10 / 0; none | 0.00001 |
| `hxb-003` | `answered` | `hx-006`, `hx-001`, `hx-002` | 2 | 10 / 0; 1500 / 150 | 0.00181 |

With `harness.json` and the set `harness`, the longest question has 112 bytes, the longest passage 344, the longest url 40, and the instructions 356. The bound of an embedding call is (112 + 16) × 1.0 ÷ 1,000,000 = 0.000128. The input limit of a generation call is 356 + 32 + 3 × (344 + 40 + 16) + 112 + 256 = 1,956, and its bound is 1,956 × 1.0 ÷ 1,000,000 + 300 × 2.0 ÷ 1,000,000 = 0.002556. The bound of a question is 0.000128 + 3 × 0.002556 = 0.007796.

The total is 0.00868. Five calls end without token counts: the embedding call of `hxa-005`, the generation call of `hxb-001`, and the three generation calls of `hxb-002`. They count at their bounds, so the run spends 0.00868 + 0.000128 + 4 × 0.002556 = 0.019032.

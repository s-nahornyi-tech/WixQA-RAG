# Contract: the records and files

**Feature**: `009-judge-and-calibration` | **Date**: 2026-11-30 | **Plan**: [../plan.md](../plan.md)

Every file below is UTF-8 with LF line ends. A JSON document is written in spec 2's canonical form (`json.dumps(document, indent=2, ensure_ascii=False)` and one final LF) with its keys in the order given here; a JSON Lines file has one compact object per line (`json.dumps(entry, ensure_ascii=False)`), its keys in the order given. Numbers of money are written as Python writes the float of the exact amount rounded to 8 places, as spec 3's records do. The meaning of each field is in [../data-model.md](../data-model.md).

## `evals/judges/judge-001.json`

Key order: `name`, `model`, `layout`, `rubric` (`correct`, `grounded`), `reply_format`, `request` (`reasoning_effort`, `max_output_tokens`, `temperature`, `prompt_cache`, `service_tier`), `limits` (`timeout_seconds`, `max_calls`, `retry_wait_seconds`), `concurrency`, `prices` (each `model`, `usd_per_million_input_tokens`, `usd_per_million_output_tokens`).

Values: `judge-001`; `gpt-6.1-terra`; `judge-v1`; the two texts below; `verdict-reason-v1`; `none`, `400`, `null`, `off`, `default`; `60`, `3`, `2`; `1`; one price, `gpt-6.1-terra`, `1.0`, `5.0`. Chosen as a starting point, no run (research.md, sections 1 to 8).

`rubric.correct` (1,600 bytes; the line breaks are LF; no LF at the end):

```text
You check one answer of a support assistant for Wix, a website builder, against a reference answer written by a Wix expert. The message gives the user's question, the reference answer and the answer to check.

Accept the answer only when both of these hold:
1. Nothing in the answer contradicts the reference answer: no wrong place in the product, setting, limit, price, condition or availability, and no order of steps that would not work.
2. The answer contains every essential part of the reference answer: for a procedure, every step without which the user could not complete the task, in an order that works; for a fact, the fact.

These are not required: the same wording, the same number of steps, optional tips, links, and parts of the reference answer that concern another situation than the question's. A statement that the reference answer does not contain is not a reason to reject unless it contradicts the reference answer. An answer that is right in part and misses an essential part is rejected; so is an answer that stops before its essential steps.

When the reference answer gives several ways for different situations, accept an answer that gives the way that fits the situation the question describes. When the question does not say, accept an answer that gives one of the ways and states which situation it is for, and reject one that presents it as the only way when another way of the reference answer applies.

Give a reason of a few sentences that names what decided the verdict; for a reject, name the missing or contradicting part. Then give the verdict: accept or reject.
```

`rubric.grounded` (1,002 bytes):

```text
You check one answer of a support assistant for Wix, a website builder, against the context that the assistant was given: passages of the Wix help center. The message gives the user's question, the context and the answer to check.

Accept the answer only when every statement in it that says what the user should do or what is true of the product is supported by the context: it is said there, or it follows from what is said there without outside knowledge. Joining what two passages say and rewording are allowed. Greetings, transitions and an offer of further help are not statements in this sense.

Reject the answer when even one such statement is not supported by the context or contradicts it, also when the statement is true. Judge only whether the context supports the answer, not whether the answer is complete.

Give a reason of a few sentences that names what decided the verdict; for a reject, name the statements that the context does not support. Then give the verdict: accept or reject.
```

Neither text holds the words `calibration`, `gold` or `known`, in any case (SC-006; a unit test of T026 checks it).

## The request to the provider

`client.responses.create(model=<model>, instructions=<rubric of the criterion>, input=<message of judge-v1>, reasoning={"effort": <reasoning_effort>}, max_output_tokens=<max_output_tokens>, prompt_cache_options={"mode": "explicit"}, service_tier=<service_tier>, text={"format": {"type": "json_schema", "name": "verdict", "schema": <the schema of research.md, section 4>, "strict": True}}, timeout=<time left of the request>)`, with the client of spec 3 (`max_retries=0`). No other argument.

## `evals/calibration/<name>.json`

Key order: `name`, `rule`, `question_set` (`version`, `role`, `fingerprint`), `dataset` (`name`, `revision`), `draw` (`method`, `seed`, `questions`, `parts`: each `part`, `questions`), `context_layout`, `skipped` (each `question_id`, `part`, `reason`), `counts` (`items`, `correct`: `known_good`, `known_bad`, `kinds`: `gold`, `step_removed`, `fact_changed`, `other_answer`; `grounded`: `known_good`, `known_bad`, `kinds`: `gold_with_articles`, `statement_added`, `other_context`), `items`.

An item: `id`, `question_id`, `part`, `articles`, `criterion`, `known_label`, `kind`, `change`, `answer_sha256`, `context_sha256`. `change` by kind, keys in this order: `gold` `null`; `step_removed` `step`, `number`, `removed`; `fact_changed` `occurrence`, `number`, `replacement`; `other_answer` `question_id`; `gold_with_articles` `article_ids`; `statement_added` `question_id`, `sentence`, `text`, `place`; `other_context` `question_id`, `article_ids`.

The example record is `tests/data/calibration-sets/harness-s7.json` (data-model.md, "The example calibration set").

## `evals/calibration/threshold.json`

Key order: `tpr`, `tnr`, `decided_on`, `after_judging`. Written once, after the owner's decision (FR-024; task T070). The example files `tests/data/calibration/threshold-050.json` and `threshold-080.json` have the same form.

## A judging: `<runs dir>/<run id>/judgings/<judging id>/`

**`judging.json`**: `judging_id`, `run_id`, `started_at` (`YYYY-MM-DDTHH:MM:SSZ`), `commit`, `uncommitted_changes`, `stand_ins` (`true` or `false`), `calibration_set` (`name`, `fingerprint`), `question_set` (`version`, `role`, `fingerprint`), `dataset` (`name`, `revision`), `judge_config_file`, `judge_config` (the document as read), `budget_usd`, `spent_usd`, `bound_of_the_judging_usd`, `calls_at_bound`, `calls_above_bound`, `replies_off_price`.

**`items.jsonl`**, one line per item: `item_id`, `status`, `answer_sha256`, `context_sha256`, `verdict` (`accept`, `reject` or `null`), `reason`, `reply`, `model_reported`, `calls`, `tokens` (a list of `model`, `input_tokens`, `output_tokens`, one per call that reported them), `cost_usd`, `latency_seconds`, `usage` (`service_tier`, `cached_tokens`, `cache_write_tokens`, `reasoning_tokens` of the last reply, or `null`).

An item entry of status `not_judged` has the hashes of the calibration set, `verdict`, `reason`, `reply` and `model_reported` `null`, `calls` 0, `tokens` `[]`, `cost_usd` `0.0`, `latency_seconds` and `usage` `null`.

**`questions.jsonl`**, one line per question of the run's set: `question_id`, `status`, `question`, `gold_answer`, `answer_sha256`, `context_sha256`, `verdicts` (`null`, or `correct` and `grounded`, each `null` or `verdict`, `reason`, `reply`, `model_reported`, `calls`, `latency_seconds`, `usage`), `tokens`, `cost_usd`, `latency_seconds`. For `not_answered` and `not_judged`: `question` and `gold_answer` `null`, `answer_sha256` and `context_sha256` as the run entry gives them (`null` when it has none), `verdicts` `null`, `tokens` `[]`, `cost_usd` `0.0`, `latency_seconds` `null`.

**`summary.json`**: `items` (`total`, `judged`, `error`, `timeout`, `call_limit`, `not_judged`), `questions` (`total`, `judged`, `not_answered`, `error`, `timeout`, `call_limit`, `not_judged`), `complete`, `cost` (`answers_total_usd`, `answers_per_question_usd`, `calibration_total_usd`, `calibration_per_item_usd`).

What each number is derived from (data-model.md, J15): `items.total` and `questions.total` and the count of each status are counts of the entries of `items.jsonl` and `questions.jsonl` as they stand; `complete` is read from the entries and the run (an `answered` run entry without an entry of its question makes it `false`); `answers_per_question_usd` divides `answers_total_usd` by the questions that the run asked (the entries of its `results.jsonl` whose status is not `not_asked`; constitution, "Cost"), not by the entries of `questions.jsonl`; `calibration_per_item_usd` divides `calibration_total_usd` by the items of the calibration set. The two divisors therefore come from the run and the calibration set, the counts from the entries. Example: `20261201T100100Z-missing-entry` of `tests/data/judgings-invalid/` has `questions.total` 7 and `judged` 3 (its entry of `hxb-003` is missing), `complete` `false`, `answers_total_usd` 0.00432 and `answers_per_question_usd` 0.00054 (0.00432 ÷ 8, the questions its run asked).

## The stand-in judge: `<stand-in dir>/judge.json`

```json
{
  "model": "stand-in-judge",
  "replies": [
    {
      "criterion": "correct",
      "answer_sha256": "…",
      "reference_sha256": "…",
      "reply": "{\"reason\": \"…\", \"verdict\": \"accept\"}",
      "input_tokens": 300,
      "output_tokens": 40
    }
  ]
}
```

An entry may instead of `reply` hold `fails`: `"for good"` or `"temporarily"`, as spec 3's stand-in generator, or `"for the whole judging"`, which raises `providers.RunFailure` with the reason `the stand-in prescribes a failure of the whole judging`, so that `judge make` ends as for a rejected key (contracts/cli.md). A request without a prescription fails for good. The stand-in writes each request it receives as one line `{"criterion": …, "instructions": …, "message": …}` to `data/stand-in-requests/<judging id>.jsonl`, a request that fails included. The values of the example: data-model.md, "The stand-in judge".

**What a stand-in reply reports.** `model` of `judge.json` as the model of the reply (`model_reported`, and `model` of each `tokens` entry); the token counts of the prescription; and as usage the service tier of the judge config's `request.service_tier` (`default`, the one value a config may hold) and `cached_tokens`, `cache_write_tokens` and `reasoning_tokens` 0, so that no stand-in reply is off price. An entry with a `reply` may also hold `usage`, an object with any of the keys `service_tier`, `cached_tokens`, `cache_write_tokens` and `reasoning_tokens`, which replace those values for that reply; it is how a test makes a reply off price (`replies_off_price`) without the provider. The example's `judge.json` holds no `usage`. The latency of a stand-in request is measured, as for any request, and is not prescribed.

## `specs/009-judge-and-calibration/runs.json`

The request file of spec 004 with the two kinds of contracts/workflow.md:

```json
{
  "runs": [
    {
      "kind": "calibration",
      "name": "calibration-001",
      "question_set": "golden-001",
      "size": 100,
      "seed": 20261130
    },
    {
      "kind": "judging",
      "name": "judge-001",
      "judge_config": "judge-001"
    }
  ]
}
```

*Changed on 2026-12-06, issue #38:* the judging entry of this file also names the run it judged, `"run": "20261129T223523Z-baseline"`; see contracts/workflow.md, "Changed on 2026-12-06: the judging names its run".

## Python names

The modules of the package and what the others use of them. The names are fixed so that the tests can name them. The signatures of the table "Signatures fixed by the tests" below are fixed too, because the unit tests call those functions directly; every other signature is the coding agent's.

| Module | Names | What it does |
|---|---|---|
| `wixqa_rag.calibration` | `RULE = "known-labels-v2"`, `choice_key`, `steps`, `numbers`, `sentences`, `places`, `applicable_kinds`, `correct_kinds`, `grounded_kinds`, `make_items`, `build`, `read`, `check` | The rule, the record, the build and the check. Reads files only; imports neither the store nor a provider |
| `wixqa_rag.judgeconfig` | `LAYOUT = "judge-v1"`, `REPLY_FORMAT = "verdict-reason-v1"`, `SCHEMA_TEXT`, `read`, `message`, `input_limit`, `request_bound`, `read_reply` | The judge config, the layout, the reply format and the bounds |
| `wixqa_rag.providers` | `Judge` (protocol), `JudgeReply`, `OpenAIJudge` | One request per call, with the classes of failure of spec 3 |
| `wixqa_rag.standin` | `JUDGE_FILE = "judge.json"`, the stand-in judge | As spec 3's stand-ins |
| `wixqa_rag.judging` | `make`, `check`, `read`, `JUDGINGS = "judgings"` | The steps, the budget, the record and its check |
| `wixqa_rag.judgereport` | `rates`, `figures`, `ratio`, `withheld`, `report`, `NOTE` | The report; `NOTE` is the line of FR-012 without `calibration note: ` |
| `wixqa_rag.settings` | `CALIBRATION_DIR`, `JUDGES_DIR`, `THRESHOLD_FILE`, `REJECTED_JUDGINGS_DIR`, `STAND_IN_REQUESTS_DIR` | The places of research.md, section 10 |

### Signatures fixed by the tests

Recorded on 2026-11-30 from the readings of the committed unit tests (`tests/unit/test_calibration_rules.py`, `test_judgeconfig.py`, `test_providers_judge.py`), and, for the last two rows, for the unit tests of T042 that cover what the example data cannot reach (research.md, section 13). A function not listed here is called by no test, only reached through a command.

| Name | Signature | Returns, or raises |
|---|---|---|
| `calibration.choice_key` | `choice_key(seed: int, question_id: str, purpose: str, candidate: object) -> str` | The 64 lower-case hexadecimal characters of the SHA-256 of `known-labels-v2:<seed>:<question_id>:<purpose>:<candidate>` (`<RULE>:…`; `known-labels-v1` until 2026-12-01, data-model.md, "Why version 2"), the candidate written with `str` (a position is its decimal number) |
| `calibration.sentences` | `sentences(text: str) -> list[str]` | The sentences of the text (data-model.md, "Sentences"), in their order, each without its list marker and without white space at its ends |
| `judgeconfig.read` | `read(path) -> config` | The config as read, in the form that `request_bound` takes (a mapping or an object; the coding agent's choice). A config that cannot be read or breaks a rule of data-model.md, "Judge config", raises an exception whose text names the field (`judge make` puts it into the reason of step 6, with the file) |
| `judgeconfig.message` | `message(criterion: str, question: str, reference: str, answer: str) -> str` | The message of the layout `judge-v1` for the criterion `"correct"` or `"grounded"`; `reference` is the gold answer for `"correct"` and the context for `"grounded"` |
| `judgeconfig.input_limit` | `input_limit(instructions: str, message: str) -> int` | The UTF-8 bytes of the instruction text + those of the message + 175 + 256 |
| `judgeconfig.request_bound` | `request_bound(input_limit: int, config) -> fractions.Fraction` | `input_limit` × input price ÷ 10⁶ + `max_output_tokens` × output price ÷ 10⁶, exact; `config` as `read` returns it |
| `judgeconfig.read_reply` | `read_reply(text: str) -> (verdict, reason)` | The pair `(verdict, reason)`, or an object with the attributes `verdict` and `reason`; either is accepted. A text that cannot be read as a verdict (research.md, section 4) raises an exception (not `AssertionError`) |
| `providers.OpenAIJudge` | `OpenAIJudge(model: str, reasoning_effort: str, max_output_tokens: int, service_tier: str)`; attribute `.model`; method `.judge(instructions: str, message: str, time_left: float) -> JudgeReply` | One call of contracts/records.md, "The request to the provider", with `timeout=time_left`. A reply that is not `completed` or has no text raises `FailureForGood`; a library error raises the class of `providers.classify`; the client is made, and `OPENAI_API_KEY` read, at the first call (`settings.MissingSetting` when it is not set) |
| `providers.Judge` | A protocol with `.model` and `.judge(instructions, message, time_left) -> JudgeReply` | `OpenAIJudge` and the stand-in judge both keep it |
| `providers.JudgeReply` | Fields `text`, `input_tokens`, `output_tokens`, `model`, `service_tier`, `cached_tokens`, `cache_write_tokens`, `reasoning_tokens` | `text` is the reply as returned; `model` the model the reply names; the last four the usage of the reply |
| `judgereport.ratio` | `ratio(numerator: int, denominator: int) -> str` | The value of the fraction with four places after the point, rounded half to even from the exact fraction (`ratio(3, 4)` is `0.7500`, `ratio(1, 32)` is `0.0312`, `ratio(5, 32)` is `0.1562`), or `undefined` when the denominator is 0 |
| `judgereport.withheld` | `withheld(complete: bool, threshold: tuple[Fraction, Fraction] \| None, tpr: Fraction \| None, tnr: Fraction \| None) -> str \| None` | `None` when the figure of the criterion is printed; otherwise the words that follow `withheld: ` in its line, by the first condition of data-model.md, "Withholding", that fails. `threshold` is the pair (TPR, TNR) or `None` when none is set; `tpr` and `tnr` are the rates over all items, `None` when undefined |

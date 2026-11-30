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

An entry may instead of `reply` hold `fails`: `"for good"` or `"temporarily"`, as spec 3's stand-in generator. A request without a prescription fails for good. The stand-in writes each request it receives as one line `{"criterion": …, "instructions": …, "message": …}` to `data/stand-in-requests/<judging id>.jsonl`. The values of the example: data-model.md, "The stand-in judge".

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

## Python names

The modules of the package and what the others use of them; signatures are the coding agent's, the names are fixed so that the tests can name them.

| Module | Names | What it does |
|---|---|---|
| `wixqa_rag.calibration` | `RULE = "known-labels-v1"`, `choice_key`, `steps`, `numbers`, `sentences`, `places`, `applicable_kinds`, `correct_kinds`, `grounded_kinds`, `make_items`, `build`, `read`, `check` | The rule, the record, the build and the check. Reads files only; imports neither the store nor a provider |
| `wixqa_rag.judgeconfig` | `LAYOUT = "judge-v1"`, `REPLY_FORMAT = "verdict-reason-v1"`, `SCHEMA_TEXT`, `read`, `message`, `input_limit`, `request_bound`, `read_reply` | The judge config, the layout, the reply format and the bounds |
| `wixqa_rag.providers` | `Judge` (protocol), `JudgeReply`, `OpenAIJudge` | One request per call, with the classes of failure of spec 3 |
| `wixqa_rag.standin` | `JUDGE_FILE = "judge.json"`, the stand-in judge | As spec 3's stand-ins |
| `wixqa_rag.judging` | `make`, `check`, `read`, `JUDGINGS = "judgings"` | The steps, the budget, the record and its check |
| `wixqa_rag.judgereport` | `rates`, `figures`, `withheld`, `report`, `NOTE` | The report; `NOTE` is the line of FR-012 without `calibration note: ` |
| `wixqa_rag.settings` | `CALIBRATION_DIR`, `JUDGES_DIR`, `THRESHOLD_FILE`, `REJECTED_JUDGINGS_DIR`, `STAND_IN_REQUESTS_DIR` | The places of research.md, section 10 |

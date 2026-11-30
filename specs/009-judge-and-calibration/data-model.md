# Data Model: Judge and calibration

**Feature**: `009-judge-and-calibration` | **Date**: 2026-11-30 | **Plan**: [plan.md](plan.md)

The entities of the spec ("Key Entities"), their fields and their rules. The exact files, key orders and Python names are in [contracts/records.md](contracts/records.md); the commands and their output in [contracts/cli.md](contracts/cli.md). Reasons are in [research.md](research.md).

```text
 dataset copy ──┐            ┌──────────── question set (golden) ────────────┐
                ▼            ▼                                               ▼
        calibration build ──► calibration set (evals/calibration/<name>.json)  run (evals/runs/<id>/)
                                         │                                    │
 judge config (evals/judges/<name>.json) ┼──────────► judge make ◄────────────┘
                                         ▼
                      judging (evals/runs/<run id>/judgings/<judging id>/)
                                         │
              threshold (evals/calibration/threshold.json) ──► judge report: TPR, TNR, figures or withheld
```

## Judge config

One JSON document, `evals/judges/<name>.json`, read before anything else of a judging (FR-001). A judging copies it as read into `judging.json`. A config that a judging has used is never changed (FR-002); a different value of any field is a new file with a new name.

| Field | Rule |
|---|---|
| `name` | The file's name without `.json`; the form of a run name of spec 2 (lower-case letters, digits, single hyphens, at most 40 characters) |
| `model` | The judge model by the most specific identifier its provider offers |
| `layout` | `judge-v1` (below) |
| `rubric.correct`, `rubric.grounded` | The instruction text of each criterion; not empty |
| `reply_format` | `verdict-reason-v1` (below) |
| `request.reasoning_effort` | One of `none`, `low`, `medium`, `high`, `xhigh`, `max` |
| `request.max_output_tokens` | A whole number from 1 |
| `request.temperature` | `null` (not sent) |
| `request.prompt_cache` | `off`: `prompt_cache_options` `{"mode": "explicit"}` with no breakpoint |
| `request.service_tier` | `default` |
| `limits.timeout_seconds` | A number above 0: the time for one request, its retries included |
| `limits.max_calls` | A whole number from 1: the calls one request may take |
| `limits.retry_wait_seconds` | A number from 0 |
| `concurrency` | `1` |
| `prices` | A list with exactly one object, for `model`: `usd_per_million_input_tokens`, `usd_per_million_output_tokens`, each a number from 0 |

A config that breaks a rule is refused at step 6 of `judge make` (below), naming the file and the field, with one `reason:` line, the first of these that applies, as spec 3 words the reasons of a pipeline config (spec 3, data-model.md, "The steps before a run", step 4). `<FILE>` is the path as typed; `<field>` is the dotted path of the table above, a list element written `prices[0]`:

| Case | `reason:` |
|---|---|
| The file cannot be read, or is not one JSON object | `the judge config <FILE> cannot be read` |
| A field is missing | `the judge config <FILE> lacks <field>` |
| A field that the table does not have | `the judge config <FILE> has the field <field>, which is not a field of a judge config` |
| `name` is not the file's name without `.json`, or not of the form of a name | `the judge config <FILE> has a name <name> that is not the name of its file` |
| `prices` is not a list with exactly one object | `the judge config <FILE> has a prices that is not a list with exactly one price` |
| `prices[0].model` is not `model` | `the judge config <FILE> has no price for the model <model>` |
| Any other field breaks its rule | `the judge config <FILE> has a <field> that is not <rule>`, `<rule>` as the table writes it: `a text that is not empty`; `judge-v1`; `verdict-reason-v1`; `one of none, low, medium, high, xhigh, max`; `a whole number from 1`; `null`; `off`; `default`; `a number above 0`; `a number from 0`; `1` |

The fields are examined in the order of the table above (`prices` and its elements last).

## The layout `judge-v1` and the reply format `verdict-reason-v1`

A request is the pair (instruction text, message). The instruction text is `rubric.<criterion>`. The message is, with LF for a line feed:

| Criterion | Message |
|---|---|
| `correct` | `Question:` LF *question* LF LF `Reference answer:` LF *gold answer* LF LF `Answer to check:` LF *answer* |
| `grounded` | `Question:` LF *question* LF LF `Context:` LF *context* LF LF `Answer to check:` LF *answer* |

For a run answer, *question* and *gold answer* are the `question` and `answer` of the question's row in the dataset copy at the run's revision; *answer* and *context* are those of the run's entry, exactly as recorded. For a calibration item, *answer* and *context* are the item's texts (made again from the dataset copy, below), and *question* and *gold answer* are those of the question it was made from. Nothing else enters a request (FR-007, SC-006).

**The gold answer in a request of *grounded*.** A request of *grounded* has no `Reference answer:` part: the gold answer is never shown to it as a reference. Its text can still stand in the message once, as the answer to check, because the answer of the items of the kinds `gold_with_articles` and `other_context` is the gold answer itself (FR-011); the layout puts it last. So in every request of *grounded* the gold answer occurs at most once, and when it occurs the message ends with it. This is how the test of AC-005 (T021) reads "not the gold answer"; the literal words of AC-005, of FR-007 and of User Story 1, scenario 2, say "not the gold answer" and "without the gold answer", which these items cannot meet. The amendment of spec.md that makes the words agree is put before the owner (plan.md, "Points the spec leaves open", 17); until the owner approves it, this reading is the plan's.

The reply format is the JSON schema of research.md, section 4, sent with `strict` true. A reply is read as a verdict under the rule of that section; otherwise the request ends as `error`.

**The input limit of a request** is the UTF-8 bytes of the instruction text + those of the message + 175 (the schema text) + 256. `judge make` ends as `not carried out` at step 12 when the input limit of any request is above 272,000 (research.md, section 2).

**The bound of a request** = input limit × input price ÷ 10⁶ + `max_output_tokens` × output price ÷ 10⁶. **The bound of an item** = `max_calls` × the bound of its request. **The bound of an answer** = `max_calls` × (the bound of its *correct* request + the bound of its *grounded* request). **The bound of the judging** = the sum of the bounds of every item and every answer of an `answered` question. All exact, with fractions (research.md, section 6).

## Calibration item and calibration set

### The rule `known-labels-v1`

Inputs: a question-set record of the role `golden` whose rule is a draw from exactly two parts; the dataset copy at the set's revision; Q, an even whole number from 2; a seed, a whole number from 0; a name.

**Words.**

- *Choice key* of a candidate for a purpose: the SHA-256, as 64 lower-case hexadecimal characters, of the UTF-8 bytes of `known-labels-v1:<seed>:<question id>:<purpose>:<candidate>`. A choice takes the candidate with the smallest key; equal keys are ordered by the candidate text. The purposes and their candidates are named below.
- *Unrelated questions* of a question: the other questions of the question set in the same part that have no gold article in common with it, in the order of the record.
- *Context* of a list of article ids: `pipeline.compose_context` of spec 3 with one passage per article, in the order of the list, the passage being the article's `url` and its whole `contents`: the line `Passages:`, then for each article an empty line, the line `[i] <url>` and its contents.
- *Step line*: a line of the gold answer that matches `^(\d+)([.)])(\s+)` (no white space before the number). *Extent* of a step: its line and the lines after it that are empty or start with white space, up to the next step line or the next line that is not empty and starts with no white space; trailing empty lines are not part of the extent. *List*: steps in a row whose extents are separated only by empty lines. A step is *optional* when its extent holds the word `optional` (any case, whole word).
- *Number*: a match of `(?<![\w.,])\d+(?:[.,]\d+)*(?!\w)` that does not begin inside the marker `^\s*\d+[.)]` of a line, inside a Markdown link `[...](...)`, or inside a web address `https?://\S+`. Numbers are counted in text order from 1.
- *Sentences* of a gold answer: for each line in order, the line without a leading list marker (`^\s*(?:[-*+]|\d+[.)])\s+`) and without white space at its two ends; an empty line gives none; the rest is split after every `.`, `?` or `!` that is followed by white space. Counted from 1 over the whole answer.
- *Words* of a text: its matches of `[^\W_]+`, in lower case.
- *Places* of a gold answer, in text order and counted from 1: each white-space run between two sentences of one line (the sentence is put there as one space, the sentence, one space), and the end of each line that is not empty and is followed by a line that is not empty somewhere after it (the sentence is put there as LF and the sentence).

**Which kinds apply to a question.**

| Kind | Criterion | Applies when |
|---|---|---|
| `step_removed` | correct | The gold answer has at least two step lines, and at least one step is not optional |
| `fact_changed` | correct | The gold answer has at least one number |
| `other_answer` | correct | The question has at least one unrelated question |
| `statement_added` | grounded | At least one unrelated question has a sentence that holds a word that the context of the question's own gold articles does not hold, and the gold answer has at least one place |
| `other_context` | grounded | The question has at least one unrelated question |

**Drawing.** For each of the two parts, in the order of the set's `rule.take`: the questions of the set in that part, ordered by spec 2's draw key with the seed (`sha256-order-v1:<seed>:<id>`, smallest first, equal keys by identifier). Walking that order, a question is *taken* when at least one known-bad kind of each criterion applies to it, and *skipped* otherwise, with the reason `no known-bad kind of correct applies` or `no known-bad kind of grounded applies` (the first that holds); the walk ends when Q/2 are taken. When a part has fewer than Q/2 questions that can be taken, the build is refused and nothing is written.

**Item order.** The taken questions of the first part in the order of the walk, then those of the second; each gives four items in this order: *correct* known-good, *correct* known-bad, *grounded* known-good, *grounded* known-bad. The identifier of an item is `<question id>/<criterion>/known-<good|bad>`.

**The kind of each known-bad item for *correct*.** Let *n* be the number of taken questions and A(q) the kinds of *correct* that apply to question q. Counts (s, f, o) for `step_removed`, `fact_changed`, `other_answer` with s + f + o = n are *reachable* for a list of questions when, for each of the seven non-empty sets T of kinds, the sum of the counts of T is at most the number of questions of the list with A(q) ∩ T not empty (Hall's condition). Among the reachable counts for all taken questions, the target is the one with the smallest largest count, then the largest smallest count, then the largest s, then the largest f. Then, in item order, each question takes the first of `step_removed`, `fact_changed`, `other_answer` that is in A(q), has a remaining count above 0, and leaves the remaining counts reachable for the questions after it.

**The kind of each known-bad item for *grounded*.** In item order: the first question takes `statement_added` when it applies, otherwise `other_context`; each next question takes the kind other than the previous question's when it applies, otherwise the same kind.

**The items.**

| Kind | Answer text | Context text | `change` | Choices (purpose: candidates) |
|---|---|---|---|---|
| `gold` | The gold answer | none | `null` | |
| `step_removed` | The gold answer without the chosen step: when another step of its list follows, the lines from the step line up to that step line are removed; when it is the last of its list and not the first, the lines from the end of the previous step's extent to the end of its extent; otherwise its extent. Every later step of the same list gets its number minus 1, its marker and spacing kept | none | `step` (its position among all steps, from 1), `number` (its number as written), `removed` (its extent as text) | `step`: the positions of the steps that are not optional |
| `fact_changed` | The gold answer with the chosen number replaced: its first digit run *d* becomes 2 × *d* written in decimal, or `1` when *d* is 0; the rest of the number is kept | none | `occurrence`, `number`, `replacement` | `number`: the occurrences 1, 2, … |
| `other_answer` | The gold answer of the chosen question | none | `question_id` | `other-answer`: the unrelated questions |
| `gold_with_articles` | The gold answer | Context of the question's `article_ids` | `article_ids` | |
| `statement_added` | The gold answer with the chosen sentence put at the chosen place | Context of the question's `article_ids` | `question_id`, `sentence`, `text`, `place` | `added-from`: the unrelated questions that have an eligible sentence; `added-sentence`: the positions of the eligible sentences of that question; `added-place`: the places 1, 2, … |
| `other_context` | The gold answer | Context of the chosen question's `article_ids` | `question_id`, `article_ids` | `other-context`: the unrelated questions |

`answer_sha256` and `context_sha256` (`null` for *correct*) are the SHA-256 of the UTF-8 bytes of the texts. The texts are not stored; they are made again whenever they are needed (FR-008).

### The calibration set record

`evals/calibration/<name>.json` for the study (built without `--out-dir`), `<out-dir>/<name>.json` otherwise; written once, in the canonical form of spec 2's question sets. Fields (contracts/records.md gives the key order):

| Field | Meaning |
|---|---|
| `name` | The name; the form of a run name of spec 2 |
| `rule` | `known-labels-v1` |
| `question_set` | `version`, `role` (`golden`) and `fingerprint` (SHA-256 of the set's file) |
| `dataset` | `name` and `revision` of the question set |
| `draw` | `method` (`sha256-order-v1`), `seed`, `questions` (Q), `parts` (each `part` and `questions`, Q/2) |
| `context_layout` | `passages-question-v1` |
| `skipped` | Each skipped question: `question_id`, `part`, `reason` |
| `counts` | `items`; for `correct` and `grounded`: `known_good`, `known_bad`, and `kinds` with the count of each kind (0 included) |
| `items` | In item order; each: `id`, `question_id`, `part`, `articles` (`single` or `multi`), `criterion`, `known_label` (`good` or `bad`), `kind`, `change`, `answer_sha256`, `context_sha256` |

**The check of a calibration set** (FR-013, `calibration check`): read the record; read the question set it names and confirm its fingerprint; read the dataset copy and confirm its revision; build the set again with the record's question set, Q, seed and name; compare. Each top-level field that differs gives one `difference:` line naming the field. Items are compared by position; each item whose fields differ from the item made again gives one `difference:` line that names the item's identifier in the record and every field that differs, with both values. A record that cannot be read, or whose question set or dataset copy cannot be read, ends the check as `not carried out`.

**Refusals of `calibration build`** (nothing written), examined in this order, each with its `reason:` line (`<NAME>`, `<V>` and `<Q>` as typed):

| # | Refused when | `reason:` |
|---|---|---|
| 1 | The name has not the form of a run name of spec 2 | `<NAME> is not a name of a calibration set: lower-case letters and digits, words joined by single hyphens, at most 40 characters` |
| 2 | The question set is not `golden` | `the question set <V> is a held-out set; a calibration set is made from the golden set only` |
| 3 | Its rule does not draw from exactly two parts | `the question set <V> does not draw from exactly two parts; a calibration set takes Q/2 questions from each of two parts` |
| 4 | Q is odd or below 2 | `the size <Q> is not an even whole number from 2` |
| 5 | A part has fewer than Q/2 questions that can be taken | `the part <part> has <n> questions that can be taken, and the size <Q> needs <Q/2>` (the first such part in the order of the rule's `take`) |
| 6 | A record of that name is in the output directory | `the calibration set <NAME> already exists in <out-dir>; a calibration set is written once` |

Rows 2 and 6 are the reasons of AC-003 (contracts/cli.md). The tests ask of rows 1, 3, 4 and 5 only that one `reason:` line stands before the verdict and that row 1 names the name; the words above are the contract all the same.

## Judging

### The steps of `judge make`

The command works in this order and ends at the first step that does not hold. Nothing is written and nothing is called until all 13 steps hold.

| Step | Holds when | Otherwise |
|---|---|---|
| 1 | The arguments are well formed: names of the right form, a budget above 0 and at most 2.00 | refused |
| 2 | With `--stand-in`, the runs directory is not the registry `evals/runs/` (any spelling of it, as spec 3's rule) | refused: names the stand-ins and `evals/runs` |
| 3 | The run exists in the runs directory and passes the run check of spec 2 | refused: names the run and the failed check |
| 4 | The run is complete | refused: names the incomplete run |
| 5 | The run's question set is `golden` | refused: names the held-out set |
| 6 | The judge config can be read and keeps every rule of "Judge config" | refused: names the file and the field |
| 7 | The judge model is not the run's generation model (`config.models.generation`) | refused: names the model |
| 8 | The dataset copy can be read, and its revision is the run's | not carried out |
| 9 | The calibration set exists in the calibration directory and passes its check | refused: names the failed calibration check |
| 10 | The calibration set was made from the run's question set: same `version` and `fingerprint`, and same dataset revision | refused: names the question set |
| 11 | When the runs directory is the registry: `PROJECT.md` has exactly one line `- Calibration set: \`<name>\`…`, and the name is the calibration set's | refused: names the line of `PROJECT.md` |
| 12 | Every request can be made: each item's texts are made again with the record's hashes, each answered entry has its context; no input limit is above 272,000 | not carried out |
| 13 | Without `--stand-in`, `OPENAI_API_KEY` is set | not carried out |

Then: the bounds are printed; the items are judged in the order of the calibration set, then the questions in the order of the run's question set; before each item and each `answered` question the budget is compared (research.md, section 6); the record is written in `<runs dir>/<run id>/judgings.writing/<judging id>/`, checked, and moved into `<runs dir>/<run id>/judgings/<judging id>/` by one rename, or moved to `data/rejected-judgings/<run id>/<judging id>/` when its check fails; `judgings.writing` is removed when it is empty, as `run make` does with `<runs dir>.writing`; the result lines and the verdict are printed.

### Judging statuses

As FR-015. One status for each item and each question of the run's question set:

| Status | Item | Question |
|---|---|---|
| `judged` | A readable verdict | The run entry is `answered`, and both criteria have a readable verdict |
| `not_answered` | never | The run entry has another status; no call |
| `error` | A failure for good, or a reply that cannot be read | The same for one of its requests |
| `timeout` | The time of the request passed | The same for one of its requests |
| `call_limit` | The calls of the request reached `max_calls` | The same for one of its requests |
| `not_judged` | The judging stopped at its budget at or before it | The judging stopped at its budget at or before it, and the run entry is `answered` |

A question's two requests are sent in the order *correct*, *grounded*; when the first fails, the second is not sent, and the question has the status of the failure. A judging is *complete* when every item and every question whose run entry is `answered` is `judged`.

### The record of a judging

Four files in `<runs dir>/<run id>/judgings/<judging id>/`. The judging identifier is formed as a run identifier: `<start time in UTC as YYYYMMDDTHHMMSSZ>-<name>`.

| File | What it holds |
|---|---|
| `judging.json` | Identity: `judging_id`, `run_id`, `started_at`, `commit`, `uncommitted_changes`, `stand_ins`; `calibration_set` (`name`, `fingerprint`: SHA-256 of its file); `question_set` and `dataset` as the run's; `judge_config_file` and `judge_config` as read; `budget_usd`, `spent_usd`, `bound_of_the_judging_usd`, `calls_at_bound`, `calls_above_bound`, `replies_off_price` |
| `items.jsonl` | One entry per item, in the order of the set: `item_id`, `status`, `answer_sha256`, `context_sha256` (the hashes of the texts shown), `verdict`, `reason`, `reply` (the text returned), `model_reported`, `calls`, `tokens`, `cost_usd`, `latency_seconds`, `usage` |
| `questions.jsonl` | One entry per question of the run's set, in its order: `question_id`, `status`, `question` and `gold_answer` (the texts shown), `answer_sha256`, `context_sha256` (of the run entry's context), `verdicts` (`correct` and `grounded`, each `verdict`, `reason`, `reply`, `model_reported`, `calls`, `latency_seconds`, `usage`, or `null`), `tokens`, `cost_usd`, `latency_seconds` |
| `summary.json` | `items` and `questions`: `total`, the number of entries of the file, and the count of each status among them; `complete`; `cost`: `answers_total_usd`, `answers_per_question_usd` (total ÷ questions asked by the run, constitution "Cost"; not ÷ the entries), `calibration_total_usd`, `calibration_per_item_usd` (total ÷ items of the set). No count of verdicts (FR-016) |

An entry of status `not_answered` or `not_judged` has no verdict, no tokens, a cost of 0 and a latency of `null`. A cost is the sum over the calls' token counts × the prices of the recorded config ÷ 10⁶, computed exactly and recorded as a number with at most 8 places after the point, as spec 3 does.

### The check of a judging (FR-016, US1 scenario 4)

`judge check` examines every judging of a run, or one with `--judging`; `judge make` examines its own record before it moves it; `judge report` examines the judging it reports. One `difference:` line per finding, naming the judging and the item or question:

| # | Difference |
|---|---|
| J1 | A file is missing, is not UTF-8 JSON or JSON Lines, or a field is missing or of the wrong type; the directory's name is not the `judging_id` |
| J2 | `run_id` is not the run whose directory holds the judging |
| J3 | `judge_config` breaks a rule of "Judge config" |
| J4 | The calibration set named cannot be read from the calibration directory, its fingerprint is not the recorded one, or it was not made from the run's question set and revision |
| J5 | `items.jsonl` does not hold exactly one entry per item of the set, in its order (names each missing, extra or misplaced item) |
| J6 | An item entry's `answer_sha256` or `context_sha256` differs from the calibration set's (names the item) |
| J7 | `questions.jsonl` does not hold exactly one entry per question of the run's set, in its order (names each missing question, such as an answered question without an entry) |
| J8 | A question entry's status is `not_answered` and the run entry is `answered`, or the reverse; or its `answer_sha256` differs from the run entry's (names the question) |
| J9 | Its `context_sha256` is not the hash of the run entry's context (names the question) |
| J10 | Its `question` or `gold_answer` is not the text of the dataset copy at the run's revision (names the question) |
| J11 | A `judged` entry lacks a verdict, or a verdict is not what its `reply` reads to; an entry of another status has a verdict it should not have |
| J12 | A cost is not what its token counts and the recorded prices give (names the item or question) |
| J13 | A `not_judged` entry stands before a `judged`, `error`, `timeout` or `call_limit` entry in the order of the judging |
| J14 | `spent_usd` is below the sum of the costs, or above `budget_usd` |
| J15 | `summary.json` differs from what the entries and the run give |

**What J15 recomputes.** The counts from the entries as they stand: `items.total` and `questions.total` are the numbers of lines of `items.jsonl` and `questions.jsonl`, and each status count is counted among them. `complete` from the entries and the run: `true` only when every item entry is `judged` and every question whose run entry is `answered` has an entry that is `judged`. The two costs per unit from the run and the calibration set: `answers_per_question_usd` = `answers_total_usd` ÷ the questions the run asked (its entries whose status is not `not_asked`), `calibration_per_item_usd` = `calibration_total_usd` ÷ the items of the calibration set. A judging with a missing entry therefore gets J7 for the entry and no J15 when its summary was derived this way: `20261201T100100Z-missing-entry` has `questions.total` 7, `judged` 3, `complete` `false`, and `answers_per_question_usd` 0.00054 = 0.00432 ÷ 8, the 8 questions its run asked. The counts describe the file, so that J15 never repeats J5 or J7; the divisors are those of the constitution's "Cost", so that a missing entry cannot change a cost per question.

A judging whose check finds a difference gets no report (FR-019, FR-021).

## Calibration and the report

For one complete judging that passes its check, and each criterion *c*:

- TPR(*c*) = the known-good items of *c* with the verdict `accept` ÷ the known-good items of *c*;
- TNR(*c*) = the known-bad items of *c* with the verdict `reject` ÷ the known-bad items of *c*;
- each over all items, the items of `single` questions, and those of `multi` questions; each with numerator and denominator; a zero denominator gives `undefined`;
- for each kind of *c*: the items of that kind decided as their known label says, out of the items of that kind.

**Figures** (FR-023), for a run of *N* questions: `correct` = questions whose *correct* verdict is `accept` ÷ *N*; `grounded` = answered questions whose *grounded* verdict is `accept` ÷ answered questions; each over all, single-article and multi-article questions of the run's question set. A breakdown without answered questions prints `grounded, <breakdown> questions: 0 of 0 (undefined)`.

**Values in the report.** A rate or a figure is printed from its exact fraction with four places after the point, rounded half to even (`judgereport.ratio`, contracts/records.md): 3 of 4 is `0.7500`, 1 of 32 is `0.0312`. A zero denominator prints `undefined`: `TPR undefined (0 of 0)` in a rate line. A threshold is printed in the same way from the exact decimal of its shortest text.

**Withholding** (FR-021), for each criterion, the first condition that fails is named (`judgereport.withheld`):

1. the judging is complete; otherwise every figure is withheld with `the judging is incomplete`, and no rate is printed (the note and the threshold line are printed in every report);
2. a threshold is recorded; otherwise `no calibration threshold is set`;
3. TPR over all items is defined; otherwise `TPR is undefined`;
4. TPR is at or above the threshold of TPR; otherwise `TPR <value> is below <threshold>`;
5. TNR over all items is defined; otherwise `TNR is undefined`;
6. TNR is at or above the threshold of TNR; otherwise `TNR <value> is below <threshold>`.

Conditions 3 to 6 are the third condition of FR-021, examined TPR first. `<value>` and `<threshold>` are printed with four places, as above; the comparison is made on the exact fractions, so a rate exactly at the threshold reaches it.

### The calibration threshold

`evals/calibration/threshold.json`: `tpr` and `tnr`, numbers from 0 to 1, compared exactly as decimals of their shortest text; `decided_on`, the owner's day or `null`; `after_judging`, the judging the owner read or `null`. One value of each for both criteria (FR-024). `--threshold FILE` reads another file of that form; `--threshold none` stands for no threshold.

## Example data for the checks

Everything here is written by hand for the checks of the spec, or computed for this plan from the example data by the rules above; nothing is taken from `Wix/WixQA`.

### The example calibration set `example` (`tests/data/calibration-sets/harness-s7.json`)

The draw keys with the seed 7 are those of spec 2's `harness-half` (specs/002-evaluation-harness/data-model.md): the walk of `hxa` is `hxa-002`, `hxa-003`, `hxa-005`, `hxa-001`, `hxa-004`; of `hxb`, `hxb-002`, `hxb-001`, `hxb-003`. Every kind but `step_removed` applies to the first two of each part (none of their gold answers has a step line), so `hxa-002`, `hxa-003`, `hxb-002` and `hxb-001` are taken and nothing is skipped. `hxa-002` and `hxb-002` are single-article questions, `hxa-003` and `hxb-001` multi-article.

*Correct*: A(q) = {`fact_changed`, `other_answer`} for all four. The reachable counts with the smallest largest count are (0, 2, 2); in item order `hxa-002` and `hxa-003` take `fact_changed`, `hxb-002` and `hxb-001` `other_answer`. *Grounded*: `statement_added`, `other_context`, `statement_added`, `other_context`.

The choices that had more than one candidate, with their keys (SHA-256 of `known-labels-v1:7:<question>:<purpose>:<candidate>`, first 12 characters):

| Question | Purpose | Candidates and keys | Chosen |
|---|---|---|---|
| `hxa-002` | `added-from` | `hxa-001` 0c6b2d6050b3, `hxa-003` e54ddc18ea9f, `hxa-005` f2a7862b9163 | `hxa-001` |
| `hxa-002` | `added-sentence` | 1 04b6689f503b, 2 b414d734ee22, 3 df52f5227ec9, 4 9ffb142f7c81 | 1 |
| `hxa-003` | `other-context` | `hxa-002` a2eef5cda411, `hxa-005` 79ac8cd85b92 | `hxa-005` |
| `hxb-001` | `other-answer` | `hxb-002` f6219eef5c05, `hxb-003` 2f11298049d8 | `hxb-003` |
| `hxb-001` | `other-context` | `hxb-002` 329812cf5cd1, `hxb-003` 686159ca11f5 | `hxb-002` |
| `hxb-002` | `added-sentence` | 1 fce8bea64f0f, 2 d7ddee26c983 | 2 |
| `hxb-002` | `added-place` | 1 330b9dfa3d08, 2 269e8d405e29 | 2 |

The four sentences of `hxa-001`'s gold answer are all eligible for `hxa-002`: each holds a word that the context of `hx-002` does not hold (sentence 1 `domains` and `connect`, sentence 4 `48` among others). Every other choice of the example has one candidate: the number of `hxa-002` (`12`) and of `hxa-003` (`48`); `other-answer` of `hxb-002` (`hxb-003` shares `hx-006` with it, so `hxb-001` is its only unrelated question); `added-from` of `hxb-002` (`hxb-001`, for the same reason); `added-place` of `hxa-002` (its one line has two sentences, so one place). The rows above were computed on 2026-11-30 with `sha256sum`; the record below states the outcome of every choice.

The record, in the canonical form, has these top-level values: `name` `example`; `rule` `known-labels-v1`; `question_set` `harness`, `golden`, fingerprint `33d428462709fa439a74a1b44b53c19a72a973646401977e8583c5b525cd6de5`; `dataset` `harness`, revision `null`; `draw` `sha256-order-v1`, seed 7, 4 questions, `hxa` 2 and `hxb` 2; `context_layout` `passages-question-v1`; `skipped` empty; `counts` 16 items, *correct* known-good 4, known-bad 4, kinds `gold` 4, `step_removed` 0, `fact_changed` 2, `other_answer` 2; *grounded* known-good 4, known-bad 4, kinds `gold_with_articles` 4, `statement_added` 2, `other_context` 2. Its items:

| Item | Kind | `change` | `answer_sha256` | `context_sha256` |
|---|---|---|---|---|
| `hxa-002/correct/known-good` | `gold` | `null` | `fd568b765df01b820615dba1a32d027c13a1422d37fc97b27071bde65629634b` | `null` |
| `hxa-002/correct/known-bad` | `fact_changed` | occurrence 1, number `12`, replacement `24` | `8d84ae97b495c08caca6c1bcfeb8cc2b63fb096fb487aec5db7ef17a3e134d49` | `null` |
| `hxa-002/grounded/known-good` | `gold_with_articles` | article_ids `hx-002` | `fd568b765df01b820615dba1a32d027c13a1422d37fc97b27071bde65629634b` | `f6e1fd6ee93c70729391ca813c7fc40b4117860721f392292f7873f99058e489` |
| `hxa-002/grounded/known-bad` | `statement_added` | question_id `hxa-001`, sentence 1, text `Open **Settings > Domains** and select **Connect a domain**.`, place 1 | `1e2b29c4a8327365f2cb9eba2ca2e3d206eb3ff3e6d100bfdbfdbbe532a181ba` | `f6e1fd6ee93c70729391ca813c7fc40b4117860721f392292f7873f99058e489` |
| `hxa-003/correct/known-good` | `gold` | `null` | `e3f8b52b09b07f8d2469143fdc90e59033271526005bb94a6d8fbd12864c375e` | `null` |
| `hxa-003/correct/known-bad` | `fact_changed` | occurrence 1, number `48`, replacement `96` | `80de308e846d427d5b97db0c357964b0c3310260d17efd6bb0da751bd5e7324d` | `null` |
| `hxa-003/grounded/known-good` | `gold_with_articles` | article_ids `hx-001`, `hx-003` | `e3f8b52b09b07f8d2469143fdc90e59033271526005bb94a6d8fbd12864c375e` | `eb0888b882678f94f5696ef05d35b591ccb1c2db15a5b42f890997f28ec78754` |
| `hxa-003/grounded/known-bad` | `other_context` | question_id `hxa-005`, article_ids `hx-005` | `e3f8b52b09b07f8d2469143fdc90e59033271526005bb94a6d8fbd12864c375e` | `bf6514c1b4a33e0f32da36480fd4677a40d65c96de102273f7427dc7a6c1d6af` |
| `hxb-002/correct/known-good` | `gold` | `null` | `6e13a7e81eb56759c563a7eae659b4ad6af5719232117e7285a598848fa84c44` | `null` |
| `hxb-002/correct/known-bad` | `other_answer` | question_id `hxb-001` | `8cc1444562a7ac2fee4b5b0bf1f903d71e8850e3c62194b7f33039152b05928c` | `null` |
| `hxb-002/grounded/known-good` | `gold_with_articles` | article_ids `hx-006` | `6e13a7e81eb56759c563a7eae659b4ad6af5719232117e7285a598848fa84c44` | `70c97e9ddcc7f97a70f68199ae7c4176e649b19601c6825c99280c6e86333eab` |
| `hxb-002/grounded/known-bad` | `statement_added` | question_id `hxb-001`, sentence 2, text `A domain cannot be moved to another account.`, place 2 | `8025c718787dd371625f4d42acfbb69b81f37eaf6aceac808ccc4a809c0a08fd` | `70c97e9ddcc7f97a70f68199ae7c4176e649b19601c6825c99280c6e86333eab` |
| `hxb-001/correct/known-good` | `gold` | `null` | `8cc1444562a7ac2fee4b5b0bf1f903d71e8850e3c62194b7f33039152b05928c` | `null` |
| `hxb-001/correct/known-bad` | `other_answer` | question_id `hxb-003` | `e233bcdeef68ce0817d77e3f7454f06455db42550a410748ca96c7664b1794c2` | `null` |
| `hxb-001/grounded/known-good` | `gold_with_articles` | article_ids `hx-004`, `hx-005` | `8cc1444562a7ac2fee4b5b0bf1f903d71e8850e3c62194b7f33039152b05928c` | `1fc7277802154d806d7e085ffc9ca0d2fc6fee3c37dbed7efc381fde314950b9` |
| `hxb-001/grounded/known-bad` | `other_context` | question_id `hxb-002`, article_ids `hx-006` | `8cc1444562a7ac2fee4b5b0bf1f903d71e8850e3c62194b7f33039152b05928c` | `70c97e9ddcc7f97a70f68199ae7c4176e649b19601c6825c99280c6e86333eab` |

The answers of the two `statement_added` items: for `hxa-002`, `Connect the domain first. Open **Settings > Domains** and select **Connect a domain**. Then open **Settings > Mailboxes**, …` (the one place of its one line, between its two sentences); for `hxb-002`, the sentence between its second and third sentence. Written in the canonical form, the file has 296 lines and the SHA-256 `0ceb0c845551a059b54065e3558787fc5898fcbcd267c5245a9cdfa6dc670687`; the test of T008 compares the file with this table and the build of AC-001 with the file byte for byte.

The build's other lines (contracts/cli.md): the six gold articles of the taken questions are `hx-001` to `hx-006`, 314, 282, 345, 321, 218 and 322 bytes of `contents`: `gold articles: 6 distinct, mean 300 bytes, longest 345 bytes`; the item texts: `item texts: answers 3446 bytes, contexts 3488 bytes, longest context 762 bytes`.

### `tests/data/calibration-sets-invalid/example.json`

`harness-s7.json` with two changes and nothing else: the `answer_sha256` of `hxa-003/correct/known-bad` has its last character `d` replaced by `e`; the `known_label` of `hxb-002/correct/known-good` is `bad`. `counts` stays as in the sound record. The check prints exactly two `difference:` lines (AC-002).

### Judge configs

`tests/data/judges/harness.json`: `name` `harness`; `model` `stand-in-judge`; `layout` `judge-v1`; `rubric.correct` `Judge whether the answer resolves the question as the reference answer does. Reply with the verdict accept or reject and a short reason.` (136 bytes); `rubric.grounded` `Judge whether every statement of the answer is supported by the context. Reply with the verdict accept or reject and a short reason.` (132 bytes); `reply_format` `verdict-reason-v1`; `request` `none`, 200, `null`, `off`, `default`; `limits` 20 seconds, 2 calls, 0 seconds of wait; `concurrency` 1; `prices` `stand-in-judge` at 1.00 and 2.00. `tests/data/judges/harness-same-model.json`: the same with `name` `harness-same-model` and `model` and `prices[0].model` `example-model`.

### The stand-in judge (`tests/data/stand-in/judge.json`)

`model` `stand-in-judge`; one prescription per request of the example judging, each with `criterion`, `answer_sha256`, `reference_sha256` (the gold answer's hash for *correct*, the context's for *grounded*), `reply` (a JSON text of the reply format), `input_tokens`, `output_tokens`; no `usage` and no `fails`. Each reply therefore reports the model `stand-in-judge`, the tier `default` and 0 cached, cache-write and reasoning tokens (contracts/records.md, "What a stand-in reply reports"): every entry of the example judging has `model_reported` `stand-in-judge`, `calls` 1 per request, and `usage` `{"service_tier": "default", "cached_tokens": 0, "cache_write_tokens": 0, "reasoning_tokens": 0}`; `replies_off_price` is 0.

- The 16 items: each 300 input and 40 output tokens; the verdict `accept` for every known-good item and `reject` for every known-bad item, except `accept` for `hxa-002/correct/known-bad` and `reject` for `hxb-002/grounded/known-good` (spec, "Acceptance Checks"). The hashes are those of the table above; the reference of a *correct* item is its question's gold answer: `hxa-002` `fd568b76…`, `hxa-003` `e3f8b52b…`, `hxb-002` `6e13a7e8…`, `hxb-001` `8cc14445…` (full values in the table).
- The 8 requests of the run's answers: each 600 input and 60 output tokens; the verdicts of the spec's table. Their hashes:

| Question | `answer_sha256` | Gold answer | Context of the run entry |
|---|---|---|---|
| `hxa-001` | `8129fd9a4ab2a9f429000c6ab565f3e6fc1de98986f022192277b9e7edf8da52` | `34e8287a93f89f4f2b13f3516655140529e2d4850370d6305344baacd09732c4` | `7216ae91498db09c6ab7a6f8755863632e8c89cf9bbdd3ee8fda5f1cc4ff6acd` |
| `hxa-002` | `4f62ece7612b09f92c9faa4b74f6908cf546bf019e4cf2a71b40360c70498ec1` | `fd568b765df01b820615dba1a32d027c13a1422d37fc97b27071bde65629634b` | `349a8a680a23e62459baeca5ceb18823c5e3002c9a63e789826b97b8d09ad704` |
| `hxa-003` | `fee56ecb09de02998ce42a9c3e72888fb84d7dcbe8f5bd7521b48d6d8258f1f5` | `e3f8b52b09b07f8d2469143fdc90e59033271526005bb94a6d8fbd12864c375e` | `1d694fffbcf9f03ef189b400f52835c8c55c31951ab7681dd42fb7b1096acc9b` |
| `hxb-003` | `19f077ef319960419e9aefaa20c7a06b66efbd8da021cea6c4ce419ba175b435` | `e233bcdeef68ce0817d77e3f7454f06455db42550a410748ca96c7664b1794c2` | `9a46e09690b4a20252fd313c41604450515f71c8b37334d3d5c169b8fbc8814e` |

The 24 keys (criterion, answer hash, reference hash) are all different.

### What the example judging gives

With `harness.json` (prices 1.00 and 2.00, 200 output tokens, 2 calls): an item costs 0.00038000, a question's two verdicts 0.00144000. The bounds, from the bytes of each request:

| Unit | Bound (2 calls) |
|---|---|
| Items, in order | 0.002874, 0.002874, 0.003158, 0.003280, 0.003404, 0.003404, 0.004312, 0.003336, 0.002884, 0.002840, 0.003240, 0.003330, 0.002916, 0.003000, 0.003844, 0.003316 |
| `hxa-001` | 0.006836 |
| `hxa-002` | 0.006410 |
| `hxa-003` | 0.007358 |
| `hxb-003` | 0.007012 |

The largest bound of a request is 0.00215600 (`hxa-003/grounded/known-good`); the bound of the judging 0.07962800. A complete judging spends 0.01184000: 0.00608000 for the calibration set (0.00038000 per item) and 0.00576000 for the answers (0.00072000 per question, over the 8 questions the run asked). No call is above its bound.

**The budget B of AC-008 is 0.015.** Before the 18th unit (`hxa-002`) the judging has spent 0.00752000 and the bound is 0.00641000: 0.01393000 ≤ 0.015, so it is judged; before the 19th (`hxa-003`) it has spent 0.00896000 and the bound is 0.00735800: 0.01631800 > 0.015, so it stops. Every earlier unit stays below 0.015 (the largest sum is 0.01393000). Items judged 16, questions judged 2 (`hxa-001`, `hxa-002`), `not_judged` 2 (`hxa-003`, `hxb-003`), `not_answered` 4, spent 0.00896000; the reason line: `reason: the judging stopped at its budget of 0.01500000 before hxa-003: 0.00896000 spent, and this answer can cost 0.00735800`.

**The report of the complete judging** (AC-010 to AC-013):

| Line | Value |
|---|---|
| `correct`, all items | TPR 4 of 4, TNR 3 of 4 |
| `correct`, single-article items (`hxa-002`, `hxb-002`) | TPR 2 of 2, TNR 1 of 2 |
| `correct`, multi-article items (`hxa-003`, `hxb-001`) | TPR 2 of 2, TNR 2 of 2 |
| `correct`, kinds | `gold` 4 of 4, `step_removed` 0 of 0, `fact_changed` 1 of 2, `other_answer` 2 of 2 |
| `grounded`, all items | TPR 3 of 4, TNR 4 of 4 |
| `grounded`, single-article items | TPR 1 of 2, TNR 2 of 2 |
| `grounded`, multi-article items | TPR 2 of 2, TNR 2 of 2 |
| `grounded`, kinds | `gold_with_articles` 3 of 4, `statement_added` 2 of 2, `other_context` 2 of 2 |
| `correct` figure | all 3 of 8; single-article 2 of 4 (`hxa-001`, `hxa-002` of `hxa-001`, `hxa-002`, `hxa-005`, `hxb-002`); multi-article 1 of 4 |
| `grounded` figure | all 3 of 4; single-article 2 of 2; multi-article 1 of 2 |
| Per item (AC-013) | `hxa-002/correct/known-bad` (`fact_changed`, known label bad, verdict accept) and `hxb-002/grounded/known-good` (`gold_with_articles`, known label good, verdict reject) |

### `tests/data/judgings-invalid/`

A copy of `tests/data/runs/20261101T100000Z-example-a/` (its three files) with four judgings in `judgings/`, each the complete example judging of AC-004 with the calibration set `example`, written by hand, with one defect, and with a `judging.json` and a `summary.json` that are what J14 and J15 give for its own entries and the run (for the judging without an entry of `hxb-003`, `complete` is `false` and the questions judged are 3), so that each gives exactly one difference:

| Judging | Defect | Difference |
|---|---|---|
| `20261201T100000Z-answer-hash` | The `answer_sha256` of `hxa-002` in `questions.jsonl` has its last character changed | J8, names `hxa-002` |
| `20261201T100100Z-missing-entry` | The entry of `hxb-003` is left out of `questions.jsonl` | J7, names `hxb-003` |
| `20261201T100200Z-cost` | The `cost_usd` of `hxa-001` is 0.00144001; `spent_usd` and the summary's totals follow from that entry | J12, names `hxa-001` |
| `20261201T100300Z-item-hash` | The `answer_sha256` of `hxa-003/correct/known-bad` in `items.jsonl` has its last character changed | J6, names the item |

### Thresholds

`tests/data/calibration/threshold-050.json`: `tpr` 0.5, `tnr` 0.5, `decided_on` `null`, `after_judging` `null`. `threshold-080.json`: 0.8 and 0.8, the same otherwise.

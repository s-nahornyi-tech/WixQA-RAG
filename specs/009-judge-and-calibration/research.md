# Research: Judge and calibration

**Feature**: `009-judge-and-calibration` | **Date**: 2026-11-30 | **Plan**: [plan.md](plan.md)

Each section records one choice of the plan: what was decided, why, and what else was considered. Facts about the provider were checked on 2026-11-30 and are listed with their sources under "Facts checked". What could not be checked from the planning workspace is listed under "Not checked", each with the run that confirms it.

No judging and no calibration set exists. Every setting of the judge is a starting point (constitution, Principle X): it is recorded as "chosen as a starting point, no run". A number that is not read from a source or from a record of the repository is named an estimate where it stands.

## 1. The judge model, its endpoint and its identifier

**Decision**: The judge calls OpenAI's Responses endpoint (`POST /v1/responses`) through the `openai` library that `uv.lock` pins (3.59.0), with the model `gpt-6.1-terra`, as the generator of spec 3 does. The judge config `judge-001` names `gpt-6.1-terra`; every entry of a judging records the model name that the reply reports.

**Rationale**:

- The provider's page for the model lists `gpt-6.1-terra` as its one identifier; its section on snapshots shows no dated snapshot (read on 2026-11-30). It is therefore the most specific identifier the provider offers on the day of the plan (constitution, "Stack").
- The model is served by Responses, Chat Completions and Batch. The settings of section 3 (the caching mode above all) and structured outputs are documented for Responses, and spec 3's code already calls Responses: one seam, one way of reading a reply.
- The deprecations page lists `gpt-6.1-terra` only as the replacement of `gpt-5-mini` (shut down on 2026-12-11) and gives it no shutdown date (read on 2026-11-30). A judging made with it can be repeated as long as the model is served.
- It is not the generation model of any recorded run (`gpt-6-luna`), so FR-003 holds for every run of the registry.

**Alternatives considered**: Batch: half the price, but answered later and as a whole, so a judging would have no latency per request, and its spend could not be stopped between two requests at the budget (FR-017). Chat Completions: served, without the documented caching option.

## 2. Prices

**Decision**: `judge-001` records 1.00 US dollar per million input tokens and 5.00 per million output tokens for `gpt-6.1-terra`.

**Rationale**: The model page states these as the prices of the Standard tier (read on 2026-11-30); the spec's FR-018 read the same on the same day. The request names the service tier `default` (section 3), the tier of standard pricing.

**What could not be confirmed.** As for spec 3, the pricing page shows its tables in tabs, and in the text form that the planning workspace can read, `gpt-6.1-terra` appears in one table only, at 0.50 for input and 2.50 for output, which the page's footnote places under Flex; the table read as "Standard" does not list it. Half of the model page's price fits Flex, which the model page names as "50% lower". The plan uses the model page's pair. If the standard price were the lower one, the recorded cost would be twice what the provider charges, which errs on the safe side for the budget. A person reads the Standard tab before the paid judging (task list, "Not checked" item 1).

**Long prompts.** The model page states that prompts above 272,000 input tokens are billed at twice the input price and 1.5 times the output price for the whole request. A judging therefore refuses, before any call, a request whose input limit (section 6) is above 272,000; the bound of a request would not hold for it. The longest request of the baseline judging is estimated below 20,000 tokens (section 7).

## 3. The settings of a request

**Decision**: Every request carries:

| Setting | Value | Reason |
|---|---|---|
| `reasoning.effort` | `none` | The model page lists none, low, medium (the default), high, xhigh and max. Reasoning tokens are billed as output tokens at 5.00 per million (spec 3, research.md, section 2, from the provider's guide on reasoning), and the budget of 2.00 leaves about 0.5 for them at the estimate of section 7. The value is sent in every request, so a change of the provider's default cannot change the judge. Chosen as a starting point, no run |
| `max_output_tokens` | 400 | The reply is a JSON object with a reason of a few sentences (FR-004), estimated at 60 to 180 tokens. The limit bounds everything charged as output (spec 3, research.md, section 2). A reply cut off at the limit cannot be read as a verdict and ends as `error` (FR-015). Chosen as a starting point, no run |
| `temperature` | not sent | As spec 3: the provider's documents read do not say whether the model accepts it with reasoning; nothing is sent, so the question does not arise |
| `prompt_cache_options` | `{"mode": "explicit"}`, no breakpoint | The provider's caching guide (read on 2026-11-30): "When no explicit breakpoints are placed, the request does not use prompt caching or create cache writes", and for GPT-5.6 and later cache writes "cost 1.25× the standard, uncached input-token rate". The model page lists cache writes at 1.25 per million against 1.00 for input. Without this a long request would be charged above the recorded cost |
| `service_tier` | `default` | Standard pricing whatever the project's setting is (spec 3, research.md, section 4) |
| `text.format` | `{"type": "json_schema", "name": "verdict", "schema": <section 4>, "strict": true}` | Structured outputs are supported by the model (model page) and requested on Responses through `text.format` with the type `json_schema` (the provider's guide on structured outputs, read on 2026-11-30). The reply can then be read without parsing free text |

The judge config records each value; the judging copies the config into its record (FR-001).

**Alternatives considered**: `reasoning.effort` `low`: likely better verdicts on long procedures, but an unknown number of reasoning tokens per request at the output price; with 734 requests, 200 reasoning tokens each would add about 0.73 US dollar and pass the budget at the upper estimate of section 7. A later judge config can try it, under a new name and with a budget the owner sets (FR-002). Caching on: the rubric is below the 1,024 tokens from which the provider caches, so little would be read from the cache, and every long request would pay for a write.

## 4. The reply and how it is read

**Decision**: The reply format `verdict-reason-v1` is this JSON schema, sent as its compact text (the bytes below, 175 bytes):

```json
{"type":"object","properties":{"reason":{"type":"string"},"verdict":{"type":"string","enum":["accept","reject"]}},"required":["reason","verdict"],"additionalProperties":false}
```

A reply is read as a verdict when the reply has the status `completed`, its text is one JSON object with exactly the keys `reason` and `verdict`, `reason` is a text that is not empty after its white space is removed, and `verdict` is `accept` or `reject`. Anything else, a reply cut off at the output limit included, ends the request as `error` with the reason "the reply of the judge cannot be read as a verdict"; the reply is recorded as returned (FR-016).

**Rationale**: `reason` stands before `verdict` in the schema so that the model writes its reason before it decides; with no reasoning tokens (section 3) that is the only room it has to weigh the answer. Strict mode makes the provider hold the reply to the schema; the reading rule still checks it, because a stand-in or a changed provider can return anything.

**Alternatives considered**: free text with a last line "verdict: accept": needs a parser of free text and fails more often. A score on a scale: not part of this feature (FR-028).

## 5. The rubric and the request layout `judge-v1`

**Decision**: The rubric of `judge-001` is the text of contracts/records.md, "`evals/judges/judge-001.json`", one instruction text per criterion; it restates FR-005, FR-006 and the edge cases of the spec in the words a model is given. The message of a request has the layout `judge-v1`:

- *correct*: `Question:` + LF + the question + LF LF + `Reference answer:` + LF + the gold answer + LF LF + `Answer to check:` + LF + the answer;
- *grounded*: `Question:` + LF + the question + LF LF + `Context:` + LF + the context + LF LF + `Answer to check:` + LF + the answer.

The instruction text of the criterion is sent as `instructions`, the message as `input`. Nothing else is sent.

**Rationale**:

- FR-007: the verdict on *correct* is made without the context, the verdict on *grounded* without the gold answer; each criterion is one request, so neither request can hold what the other must not.
- FR-007 and SC-006: the layout has the same words for a calibration item and a run answer. Nothing in it names an item, a kind, a known label or the calibration set: the rubric says "reference answer", never the word used for it in the spec, and no text of the rubric contains "calibration", "gold" or "known" (checked by a unit test of T026).
- The edge cases of the spec are in the rubric because the judge decides them: an answer cut off before its essential steps, several ways for different situations, statements beyond the gold answer, a correct statement outside the context.
- Two requests per answer and one per item agree with the estimate of the spec (Assumptions: "about 2,750 input and 350 output tokens for its two verdicts").

**Alternatives considered**: one request with both verdicts: cheaper by one copy of the question and the answer, but the judge would see the gold answer while deciding *grounded*, which FR-007 forbids.

## 6. The bound of a request, of an item and of an answer; the budget

**Decision**: Spec 3's way (FR-019 and FR-021 of spec 3), applied to the requests of a judging, whose texts are all known before the first call:

- The *input limit* of a request is the number of UTF-8 bytes of its instruction text, plus those of its message, plus those of the schema text of section 4 (175), plus 256. A text has no more tokens than bytes (spec 3, research.md, section 7); 256 stands for what the provider adds around a request, as `GENERATION_ALLOWANCE` of spec 3.
- The *bound of a request*: the input limit × the input price ÷ 1,000,000, plus `max_output_tokens` × the output price ÷ 1,000,000.
- The *bound of an item* is `limits.max_calls` × the bound of its request; the *bound of an answer* is `limits.max_calls` × (the bound of its *correct* request + the bound of its *grounded* request). Each request may take up to `max_calls` calls (section 8).
- Before each item and each answered question, in the order of FR-015, the judging compares what it has spent plus the bound of that item or answer with its budget. When the sum is above the budget, it stops: the item or question and everything after it that would call are `not_judged`; a question whose run entry is not `answered` keeps `not_answered`.
- *Spent* is the cost of the reported token counts plus the bound of every call that ended without token counts (spec 3, FR-021). Every call that reports tokens is compared with the bound of its request; the count of calls above it is printed and recorded and is expected to be 0.
- Every bound is computed exactly, with fractions, as `bounds.py` does; a price is read as the decimal number of its shortest text.
- The *bound of the judging* is the sum of the bounds of all items and all answered questions. It is printed before the first call. It is not a limit: the budget is.

**Rationale**: A bound per request, from its own bytes, is the tightest bound that holds without a call. One bound for all requests, from the longest text, as spec 3 has one bound for every question, would be set by the longest gold article of `calibration-001`; an article of 15 passages (the largest count seen in the recorded runs) has about 30,000 bytes, so every answer would be bounded at about 0.2 US dollar and the judging could stop with a quarter of its budget unused. Spec 3's single bound served a run whose questions are alike; the requests of a judging are not.

**Alternatives considered**: no bound, and a stop after the budget is passed: the budget could be passed by one request, which FR-017 forbids.

## 7. What a judging costs: estimate and bound

**Decision**: Before the paid judging, the bound of the judging and the length of the gold articles of `calibration-001` are computed by the free build of `calibration-001` on GitHub Actions (its lines `gold articles:` and `item texts:`, contracts/cli.md) and by `judge make`'s line `bound of the judging:`; the spec agent puts them before the owner with this section's estimate (task T066). This section gives what can be computed in the planning workspace.

**The mean length of the gold articles.** The corpus cannot be read here: the dataset host refused the connection from the planning workspace on 2026-11-30 (HTTP 403 at the proxy), as for spec 007. From the records in the repository:

- `golden-001` has 245 gold article references and 195 distinct gold articles (counted in `evals/golden/golden-001.json`).
- 193 of the 195 appear with at least one passage in the six recorded runs or the depth check; their highest passage number seen gives at least 2.55 passages per gold article on average, against 1.87 for the corpus (11,656 passages of 6,221 articles in the build record of `wixqa-001`).
- The text of 1,729 passages is in the contexts of the six runs. Summed per article, the passages seen give at least 2,910 bytes per gold article on average over 168 articles (a lower bound: not every passage was seen).
- At about 4.9 bytes per token, measured on the 167 answered questions of the baseline run (the bytes of instructions and context against the input tokens reported; the question's bytes estimated at 300), that is at least 590 tokens per gold article; at 253 tokens per passage, the corpus mean (2,946,269 tokens embedded for 11,656 passages), 2.55 passages are about 645 tokens.

So the gold articles are longer than the corpus mean of 470 tokens that the spec's estimate used, by about 25 to 60 percent. The exact mean comes from the corpus in the free build (task T064).

**The estimate**, with the rubric of contracts/records.md (1,600 bytes for *correct*, 1,002 for *grounded*), 4.9 bytes per token, a question of 250 bytes and a gold answer of 590 bytes on average (estimates; the dataset paper gives medians of 172 and 50 tokens for the two parts), the answers and contexts of the baseline run as recorded, and 650 to 750 tokens per gold article:

| Part of the judging | Requests | Input tokens per request (estimate) | Cost at 110 output tokens per verdict | Cost at 175 |
|---|---|---|---|---|
| 167 answers of the baseline run, two verdicts each | 334 | about 690 (*correct*) and 1,690 (*grounded*) | 0.57 | 0.68 |
| 200 items for *correct* | 200 | about 660 | 0.24 | 0.31 |
| 200 items for *grounded* | 200 | about 1,240 to 1,360 | 0.36 to 0.38 | 0.42 to 0.45 |
| Whole judging | 734 | | about 1.17 to 1.19 | about 1.41 to 1.44 |

The spec's estimate was 1.52 with 175 output tokens and a longer rubric guess; this one is a little lower because the rubric is shorter than its guess, and the longer gold articles add about 0.03. Both are estimates, not measurements. A run with ten passages, such as an experiment with k = 10, would add about 0.2 for its answers.

**The bound** of the same judging is far above 2.00, by construction: every byte is counted as a token (about 4.9 times the tokens), every reply at 400 output tokens, and every request at 3 calls. Computed here from the recorded baseline run and the same estimates: about 2.65 US dollars for the 334 requests of the answers and about 2.8 for the 400 items, one call each, so about 5.4; with `max_calls` 3, about 16. The spec (Assumptions) asks that a bound of the whole judging above 2.00 is reported to the owner before any paid judging: it is (plan, "The owner's part", item 2). What protects the budget is the stop of section 6: the judging never spends more than 2.00. What the bound cannot rule out is a stop before the end, which leaves an incomplete judging that is recorded and never reported (FR-015); at the estimate, the judging ends with 0.55 to 0.8 left, and the largest bound of one answer of the baseline judging is about 0.05 (3 calls of its two requests, the largest context of the baseline run being 9,670 bytes).

**AC-014** judges the example with `judge-001`: 16 items and 8 requests of short texts, estimated at about 0.03 US dollar. Its largest unit is an answer bounded at about 0.025 (3 calls of two requests of about 2,500 bytes each), so the stop at 0.10 does not come before the end unless the replies cost about three times the estimate.

**The bound of one request.** With `judge-001`: 0.002 US dollar for the 400 output tokens, plus 0.000001 per byte of instruction text, message and schema, plus 0.000256. A *correct* request of the baseline judging is bounded at about 0.0055, a *grounded* one at 0.006 to 0.0145; a *grounded* item with a gold article of 30,000 bytes at about 0.034, and with 3 calls at about 0.10.

## 8. Calls, retries and time

**Decision**: `judge-001` sets `limits.timeout_seconds` 60, `limits.max_calls` 3 and `limits.retry_wait_seconds` 2, per request; `concurrency` 1. A request is sent; a temporary failure (the classes of spec 3, research.md, section 5, unchanged) is tried again after the wait while the calls of the request are fewer than `max_calls` and its time is not over; otherwise the request ends as `call_limit` or `timeout`. A failure for good ends it as `error`. A failure about the whole judging (rejected key, unknown model, exhausted quota) ends the command as `not carried out`, with no record, as for `run make`. When a request of a question fails, the question ends with that status and its other request is not sent; a verdict already returned is recorded.

**Rationale**: The classes and the per-call accounting are those the pipeline already has (`providers.classify`), so a provider failure means the same in a run and in a judging. Three calls allow two retries of a rate limit; with requests one after another, rate limits are unlikely at 734 requests.

**Alternatives considered**: concurrency above 1: shorter, but latencies under different concurrency are not compared (constitution, "Latency"), and a stop at the budget is exact only one request at a time.

## 9. The calibration set: the rule `known-labels-v2`

**Decision**: The rule of FR-008 to FR-011 is named `known-labels-v2` and fixed in data-model.md, "The rule `known-labels-v2`". It replaces `known-labels-v1`, the rule of this plan of 2026-11-30, with which no calibration set was built: the code review of commit `d3c8c21` found two defects in v1, and the owner decided on 2026-12-01 to fix the rule before the set is built (data-model.md, "Why version 2"). The name changes so that a record says which rule made it. Its parts:

- **Drawing.** For each of the two parts that the question set's rule draws from, in the order of its `take`, the questions of the set in that part are ordered by spec 2's draw key with the calibration seed (`sha256-order-v1`, smallest key first, ties by identifier); questions are taken in that order, a question for which a criterion has no known-bad kind is skipped with its reason, until Q/2 are taken. A set whose rule does not draw from exactly two parts is refused. Unchanged from v1.
- **Choices with the seed.** Every choice (a step, a number, another question, a sentence, a place) takes the candidate whose key, the SHA-256 of `known-labels-v2:<seed>:<question id>:<purpose>:<candidate>`, is the smallest. Like spec 2's draw, it uses no random generator, gives the same result on every machine, and can be repeated with `sha256sum`. The key starts with the rule's name, so v2 makes other choices than v1 would on the same data; on the example, five items of sixteen differ (data-model.md, "The example calibration set").
- **Steps** are the lines of the gold answer that start, at the first character of the line, with a number followed by `.` or `)` and white space. A step is marked optional when its text holds the word "optional" in any case. **Changed in v2:** a step can be removed only when it is not optional, its list has at least two steps, and every list of the gold answer is numbered 1, 2, 3, … in order or numbers every step 1 (Markdown's way of letting the reader's program count). After the removal, a list numbered in order has its later steps numbered minus 1, and a list numbered 1, 1, 1 keeps its numbers. v1 numbered every later step minus 1 whatever the list was, so in a list written "1. 1. 1." every step after the removed one became "0.", a mark that shows the edit to the judge; and a list that continues the numbering of an earlier one ("3. 4." after "1. 2.") would show a gap after a step of the earlier list was removed.
- **Numbers** are runs of digits, with `.` or `,` between digit runs, not touching a letter, digit or underscore, outside the marker of a numbered line, a Markdown link and a web address. The replacement doubles the first digit run (0 becomes 1) and keeps the rest of the text: 12 becomes 24, 2.5 becomes 4.5, 1,024 becomes 2,024. **Changed in v2:** a web address is one with `http://`, `https://` or `www.`, or a bare host with a path such as `support.wix.com/en/article/123`; v1 knew only the first form, so the `42` of `www.wix.com/upgrade/42` could be changed, which FR-010 excludes ("not part of a link"). **Added to v2 on 2026-12-01** (second code review, of `48f17ee`): a list marker that begins a sentence inside a line, as the `2` of `Open **Settings**. 2. Click **Save**.`, is the number of a step too, so it is neither doubled nor taken as a missing number of a sentence; it starts no step that can be removed, and a gold answer that has one has no removable step, so that no removal leaves a gap among the numbers of its steps (plan.md, "Points the spec leaves open", 24). **Left as it is:** *Sentences* cuts `Open **Settings**. 2. Click **Save**.` into `Open **Settings**.`, `2.` and `Click **Save**.`, so `statement_added` may put the added sentence between `2.` and `Click **Save**.`, where it reads as the text of step 2. The known label bad stays right, since the added sentence is still a statement that the context does not support; only the look of the item differs, and the rule does not change for it.
- **The kind of a known-bad item for *correct*** is chosen so that the three counts are as even as the gold answers allow: among all counts that some assignment can reach, the one with the smallest largest count, then the largest smallest count, then the most `step_removed`, then the most `fact_changed`; then the questions in item order take, in the order `step_removed`, `fact_changed`, `other_answer`, the first kind that applies and keeps the remaining counts reachable. Whether counts are reachable is decided exactly by Hall's condition on the three kinds (for every set of kinds, its count is at most the number of questions to which a kind of the set applies). Unchanged.
- **The kinds for *grounded*** take turns in item order: `statement_added` first, then the kind other than the previous item's when it applies, otherwise the same kind. Unchanged.
- **Sentences** of a gold answer are the pieces of its lines, without a leading list marker, split after `.`, `?` or `!` followed by white space. A *word* of a text is a run of letters or digits, compared in lower case. Its *places* are the boundaries between two sentences of a line and the ends of lines that are followed by further text. **Changed in v2: which sentence may be added.** A sentence is eligible for `statement_added` when it is not a sentence of courtesy (a question back to the user, or a greeting, a thanks or an offer of further help, recognised by a fixed list of opening words and phrases) and it states a fact that the context does not hold: a number that occurs nowhere in the context, or a *name* that does not, a name being a word in Markdown bold or a word that begins with a capital letter and is not the first of its sentence. v1 took any sentence with one word that the context lacks, so "Let me know if you need help." could be added to a gold answer, labelled bad, and then counted against a judge that rightly accepts it, since FR-006 and the rubric say that such a sentence is not a statement. A sentence such as "Enter the domain name and copy the two name servers." was eligible under v1 when the context lacked the word "enter"; it may still be supported by the context in other words, so v2 does not take it.
- **Contexts** of items are the gold articles' full `contents`, each with its url, in the layout `passages-question-v1` of spec 3 (`pipeline.compose_context`, one passage per article): the layout in which a run's context reaches the generator (FR-011). The first line of `contents` is the article's title (spec 005, "Clarifications"). Unchanged.

**Rationale**:

- A rule that a reader can repeat by hand is what makes a known label trustworthy (FR-008: "No model makes, chooses or changes an item"). Every test of v2 (a list of phrases, a regular expression, a capital letter, a comparison of words) is of that kind.
- A known-bad item is only as good as its error. v2 takes for `statement_added` only a sentence that carries a number or a name the context lacks, and for `step_removed` only a removal that leaves the numbering as a reader would expect it, so that the judge is measured on the error put in, not on a trace of the edit or on a sentence that is not a statement.
- The even-counts rule is exact, not a greedy guess, so FR-010's "as even in number as the gold answers allow" holds as written; with three kinds there are only seven sets of kinds to check.
- Doubling a number keeps it plausible in its sentence (a limit, a price, a duration) and always changes it.
- On the example, the rule gives the record of data-model.md, "The example calibration set `example`", computed for this plan on 2026-12-01.

**Alternatives considered** (on 2026-11-30 for v1): a random generator with a seed: its output can change with the library version. Adding or subtracting 1 from a number: a smaller change, closer to a real slip, but more often one a reader would call harmless (the spec's edge case on numbers the user does not rely on). Choosing the kind of each question at random: the counts could be far from even on 100 questions.

**Alternatives considered for v2** (2026-12-01):

- *A step as a third mark of a fact* (a sentence from a numbered line counts as a statement): set aside. A step whose words are all in the context in other forms may be supported by it, and a step with a name or a number the context lacks is taken anyway.
- *Only the courtesy list, keeping "any missing word"*: set aside. It removes the greetings but keeps sentences whose only missing word is a filler, which the context may well support.
- *A model that decides whether a sentence is a statement*: excluded by FR-008.
- *For the steps: skipping every list whose numbering is not 1, 2, 3, …* (the first of the two ways the owner's instruction named): set aside for lists numbered 1, 1, 1, which Markdown writers use and which need no renumbering; these stay removable. *Renumbering every list from 1*: set aside, because it rewrites numbers that the gold answer wrote on purpose (a list that continues another).
- *Excluding numbers inside every token with a dot and a slash*: wider than needed; the host-and-path form is what a link without a scheme looks like.

**What v2 costs.** Fewer sentences are eligible, so `statement_added` may apply to fewer questions of `golden-001`; the turns rule then gives `other_context` more often, which makes the known-bad items of *grounded* easier on the whole. Fewer gold answers may have a removable step, so `step_removed` may be rarer. Both counts are printed by the free build (`grounded kinds:` and `correct kinds:`) and recorded in the set; they are put before the owner with the bound of the judging (T066). How often WixQA's gold answers write names in bold or with capitals could not be read here (section "Not checked", 7).

## 10. Where the files are

**Decision**:

| What | Where |
|---|---|
| A judge config | `evals/judges/<name>.json`; `judge-001` is the first |
| A calibration set | `evals/calibration/<name>.json` (constitution 2.0.0, "Run Record Format"); `--out-dir` and `--calibration-dir` for example data |
| The calibration threshold | `evals/calibration/threshold.json`, written once the owner has decided (FR-024) |
| A judging | `<runs dir>/<run id>/judgings/<judging id>/`, four files: `judging.json`, `items.jsonl`, `questions.jsonl`, `summary.json` |
| A judging that did not pass its check | `data/rejected-judgings/<run id>/<judging id>/`, outside version control |
| The requests that a stand-in judge received | `data/stand-in-requests/<judging id>.jsonl`, outside version control |

`evals/labels/` is removed with its `.gitkeep`: the constitution 2.0.0 no longer names it (C9), no spec writes to it, and an empty folder described as "the owner's hand labels" would state what the study does not do. A later spec on hand labels creates the folder it needs (spec, "Changes to the constitution and to PROJECT.md", last sentence).

**Rationale**: A judging is an addition to a run, so it lives with the run, under a folder of its own that spec 2's run check does not read (`runs.check` reads the three files of a run only, checked in `src/wixqa_rag/runs.py`), so FR-026 holds without a change to the run check. Several judgings of one run are side by side (spec, "Words of this spec").

## 11. Stand-ins

**Decision**: `--stand-in DIR` reads `DIR/judge.json` (contracts/records.md). The stand-in judge finds its prescription by the criterion and two hashes: that of the answer text, and that of the reference text (the gold answer for *correct*, the context for *grounded*). It returns the prescribed reply text and token counts, or a prescribed failure; for a request it has no prescription for, it fails for good. It records every request it receives, the instruction text and the message as they would be sent, in `data/stand-in-requests/<judging id>.jsonl`. Stand-ins and the registry `evals/runs/` are never combined (FR-027): `judge make --stand-in` with the registry refuses, as `run make` does (spec 3, AC-014's rule on other spellings of the path).

**Rationale**: Finding the reply by hashes needs nothing in the request that would mark an item, so the request the stand-in records is the request the provider would receive (AC-005). The three texts differ between every pair of requests of the example: two items share the gold answer as answer text, but never the reference text with it.

**What a stand-in reply reports, and two prescriptions added on 2026-11-30.** A stand-in reply reports the model of `judge.json`, the tier of the config (`default`) and no cached, cache-write or reasoning tokens, as spec 3's stand-in generator reports its usage (spec 3, data-model.md, "Stand-in directory"); the tests of the example judging read it so (`tests/unit/_judge_helpers.py`, `USAGE`). Two optional prescriptions let the unit tests reach, through the command, what the example data cannot (section 13): a `usage` object on an entry with a `reply`, which makes that reply off price, and `fails: "for the whole judging"`, which raises `providers.RunFailure` as a rejected key would (contracts/records.md, "The stand-in judge"). The example's `judge.json` uses neither, so no file of the example data changes.

**Alternatives considered** for the two prescriptions: a Python double of `Judge` given to `judging.make`, as spec 3's tests of `pipeline.answer` give doubles: it would fix the signature of `make`, which the tests otherwise reach through the command only, and it would test less of the command (the result lines, the verdict, what is written). Leaving both untested until the provider is called (AC-014): the provider is not expected to report another tier or to reject the key there, so they would stay untested.

## 12. The workflow

**Decision**: The free build of `calibration-001` and the paid judging start by labels of the form of spec 004, `run:<name>`, read from `specs/009-judge-and-calibration/runs.json` by `.github/scripts/read-run-request.sh`, which gains two kinds, `calibration` and `judging` (contracts/workflow.md). AC-014 is a test marked `paid` and runs with the existing label `acceptance:paid`.

**Rationale**: One mechanism for every step that a person starts on GitHub; the request is in the repository and reviewed before the label is set; the label of an entry that does not exist fails before anything is installed. The judging needs the dataset copy (questions, gold answers, articles) and no store, so its job restores no index.

**Alternatives considered**: a `workflow_dispatch` input: available only once the file is on `main`, and the judging has to run from this branch.

**Added on 2026-12-01, after the code review of commit `d3c8c21`.** (1) The workflow reads whether a judging is complete from its record, not from the exit code alone: `judge make` ends with `done` and exit code 0 also for a judging with failed requests, as FR-027 gives it the verdicts of specs 1 to 3 and no other; a new exit code was weighed and set aside, because it would change the approved spec while the record already says it (contracts/workflow.md, "What the workflow reads"). (2) The key is confirmed after the request is read and only for the kinds that call a provider, so the free build starts without it; the annotations of the free build are no longer titled "paid run" (contracts/workflow.md, "The free build needs no key").

## 13. Tests

**Decision**: One acceptance test per check, `tests/acceptance/test_s9_ac_NNN_<words>.py`, except AC-015 and AC-016, which are steps of a workflow job made once; their results are read by tests of the record (T048, T049). A new marker `judging` for the tests that read the recorded `calibration-001`, the judging of the baseline run or the threshold; `checks.yml` and the scopes `example` and `full` leave it out until those exist (T004, T071). The tests of AC-015 to AC-018 are also marked `real_data`, because the checks they make read the pinned dataset copy (plan, "Points the spec leaves open", 3). AC-014 is marked `paid`.

**Rationale**: As specs 004 to 008 did with `experiment`: a test that needs a recorded result exists from the start, is red until the result exists, and does not keep `checks` red meanwhile.

**What the example data cannot reach, and how each is covered** (from the testing agent's report of 2026-11-30 on the committed tests). The example calibration set and the stand-in judge give a complete judging with well-formed rates; five rules of the plan never occur in it:

| Rule | Why the example cannot reach it | Covered by |
|---|---|---|
| A rate or a figure with a zero denominator, printed `undefined (0 of 0)`, and the withholding `TPR is undefined` / `TNR is undefined` | Every breakdown of the example has known-good and known-bad items and answered questions | Unit tests of T042 that call `judgereport.ratio(0, 0)` and `judgereport.withheld` with an undefined rate (signatures in contracts/records.md, "Signatures fixed by the tests"); the code review checks that the report uses the two for every rate, figure and withholding line |
| Rounding half to even | Every rate of the example has at most four places | Unit tests of T042: `ratio(1, 32)` is `0.0312` and `ratio(5, 32)` is `0.1562` (half up would give `0.0313` and `0.1563`) |
| Replies off price | The stand-in reports the tier `default` and no cached tokens | Unit tests of T029 through `judge make`, with a stand-in entry that holds `usage` (section 11): a reply with the tier `flex`, one with `cached_tokens` above 0 and one with `cache_write_tokens` above 0 each count 1 in `replies off price` and in `replies_off_price`; one with `reasoning_tokens` above 0 counts 0. The reading of the provider's usage into `JudgeReply` is covered by T027 |
| `data/rejected-judgings/` | A sound implementation writes no record that fails its own check, and no input of `judge make` makes it do so | The code review: that `judge make` checks its record before the move, and on a failed check moves it to `data/rejected-judgings/<run id>/<judging id>/` with the lines of contracts/cli.md. Every judging made by the tests runs the check itself (`record check: passed`); the move to `data/rejected-judgings/` is not tested |
| A failure about the whole judging | The stand-in only fails a request | Unit tests of T029 through `judge make`, with an entry `fails: "for the whole judging"` (section 11): exit code 2, the last three lines `spent_usd:`, `reason: the stand-in prescribes a failure of the whole judging` and `judge make: not carried out`, no judging under the run, no `judgings.writing`. The classes of the provider's errors are covered by T027 |

## Facts checked

| Fact | Source | Read on |
|---|---|---|
| `gpt-6.1-terra` is the model's identifier; no dated snapshot | developers.openai.com/api/docs/models/gpt-6.1-terra | 2026-11-30 |
| Context window 1,050,000 tokens, output up to 128,000; no separate input limit; prompts above 272K input tokens cost 2 times input and 1.5 times output | same page | 2026-11-30 |
| Reasoning efforts none, low, medium (default), high, xhigh, max | same page | 2026-11-30 |
| Standard prices: input 1.00, cached input 0.05, cache writes 1.25 (30 minutes) or 2.50 (12 hours), output 5.00 per million tokens; Batch and Flex 50 % lower | same page | 2026-11-30 |
| Endpoints Responses, Chat Completions, Batch; structured outputs supported | same page | 2026-11-30 |
| Pricing page, text form: `gpt-6.1-terra` in one table only, at 0.50 / 2.50, under the Flex footnote | developers.openai.com/api/docs/pricing | 2026-11-30 |
| No deprecation of `gpt-6.1-terra`; it is the replacement of `gpt-5-mini` | developers.openai.com/api/docs/deprecations | 2026-11-30 |
| `prompt_cache_options.mode` `explicit` without breakpoints creates no cache write; cache writes 1.25 times input for GPT-5.6 and later; minimum cacheable prompt 1,024 tokens | developers.openai.com/api/docs/guides/prompt-caching | 2026-11-30 |
| Structured outputs on Responses through `text.format` with the type `json_schema` | developers.openai.com/api/docs/guides/structured-outputs | 2026-11-30 |
| `openai` 3.59.0 is the locked version | `uv.lock` | 2026-11-30 |
| The run check reads only `run.json`, `results.jsonl` and `summary.json` of a run directory | `src/wixqa_rag/runs.py`, `check` | 2026-11-30 |
| The example run `20261105T100000Z-example-e` of `tests/data/runs-invalid-003/` passes the run check and is incomplete (3 of 8 asked) | `python -m wixqa_rag run check` in the planning workspace | 2026-11-30 |

## Not checked

| What | Why not | What confirms it |
|---|---|---|
| 1. The Standard tab of the pricing page lists `gpt-6.1-terra` at 1.00 / 5.00 | The tab is not readable in the text form | A person reads it before the paid judging (T066); a different price is corrected in `judge-001.json` before any judging uses it (FR-002) |
| 2. The provider accepts `reasoning.effort` `none`, `prompt_cache_options` and `text.format` together for this model | No call can be made from the planning workspace | AC-014, with a budget of 0.10 (T063) |
| 3. Replies report no cached and no cache-write tokens and the tier `default` | As 2 | AC-014: `replies off price: 0` |
| 4. The mean length of the gold articles of `calibration-001` and its longest context | The dataset host is not reachable here | The free build (T064), lines `gold articles:` and `item texts:` |
| 5. The cost of the baseline judging | Only estimated | The paid judging (T067), `spent_usd` |
| 6. That 400 output tokens are enough for every reply | Not measured | AC-014 and the judging: the count of `error` |
| 7. How often the sentences of WixQA's gold answers hold a number or a name (bold or capital) that their context lacks, and how many gold answers have a removable step under `known-labels-v2` | The dataset host refused the connection from the planning workspace on 2026-12-01 (HTTP 403 at the proxy), as on 2026-11-30 | The free build of `calibration-001` (T064): its lines `correct kinds:` and `grounded kinds:` and its skipped questions, put before the owner in T066 |

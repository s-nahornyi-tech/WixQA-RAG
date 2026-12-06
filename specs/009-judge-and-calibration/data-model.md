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

**The gold answer in a request of *grounded*.** A request of *grounded* has no `Reference answer:` part: the gold answer is never shown to it as a reference. Its text can still stand in the message once, as the answer to check, because the answer of the items of the kinds `gold_with_articles` and `other_context` is the gold answer itself (FR-011); the layout puts it last. So in every request of *grounded* the gold answer occurs at most once, and when it occurs the message ends with it. This is how the test of AC-005 (T021) reads it. The words of AC-005, of FR-007 and of User Story 1, scenario 2, said "not the gold answer" and "without the gold answer", which these items cannot meet; amendment A of spec.md, approved by the owner on 2026-12-01, makes them say "the gold answer as a reference" and allows it once, as the answer to check (plan.md, "Points the spec leaves open", 17).

The reply format is the JSON schema of research.md, section 4, sent with `strict` true. A reply is read as a verdict under the rule of that section; otherwise the request ends as `error`.

**The input limit of a request** is the UTF-8 bytes of the instruction text + those of the message + 175 (the schema text) + 256. `judge make` ends as `not carried out` at step 12 when the input limit of any request is above 272,000 (research.md, section 2).

**The bound of a request** = input limit × input price ÷ 10⁶ + `max_output_tokens` × output price ÷ 10⁶. **The bound of an item** = `max_calls` × the bound of its request. **The bound of an answer** = `max_calls` × (the bound of its *correct* request + the bound of its *grounded* request). **The bound of the judging** = the sum of the bounds of every item and every answer of an `answered` question. All exact, with fractions (research.md, section 6).

## Calibration item and calibration set

### The rule `known-labels-v2`

**Why version 2.** The rule of the plan of 2026-11-30 was named `known-labels-v1`. The code review of commit `d3c8c21` found two defects in it: a sentence qualified for `statement_added` when it held any word missing from the context, so a greeting or an offer of help ("Let me know if you need help.") could be added and labelled bad, although FR-006 and the rubric say that such a sentence is not a statement; and `step_removed` numbered every later step of the list "minus 1", so in a list written "1. 1. 1." the steps after the removed one became "0. …", and a number inside a web address without `http` (`www.…/42`) could be chosen by `fact_changed`, which FR-010 excludes. On 2026-12-01 the owner decided to fix the rule before any calibration set is built. No calibration set was built with `known-labels-v1`; the fixed rule is `known-labels-v2`, and the record of every calibration set names it. What changes from v1: the choice key's text (it starts with the rule's name), *Web address*, the steps that can be removed and their renumbering, and the sentences that `statement_added` may add; everything else is as in v1. The words of FR-010 and FR-011 that v2 narrows are amendments C and D of spec.md, approved by the owner on 2026-12-01 (plan.md, "Points the spec leaves open", 19).

**Marker inside a line (added to v2 on 2026-12-01).** The second code review, of commit `48f17ee`, found that *Number* excluded the number of a step only at the start of a line, so in `Open **Settings**. 2. Click **Save**.` the `2` could be doubled by `fact_changed` or count as a missing number for `statement_added`, although FR-010 excludes "the number of a step". *Number* now also excludes a *marker inside a line* (below). A *Step line* is unchanged, and a gold answer that has a marker inside a line has no removable step: a removal could leave a mark in its numbering (`1. Open the menu.` LF `2. Click it. 3. Save it.` would become `1. Click it. 3. Save it.`), which FR-010 forbids ("The removal leaves no mark in the numbering") (plan.md, "Points the spec leaves open", 24). The rule keeps its name: no calibration set has been built with v2 but the example of the checks, and the example gives the same record byte for byte under the amended rule (recomputed on 2026-12-01; "The example calibration set `example`" below).

Inputs: a question-set record of the role `golden` whose rule is a draw from exactly two parts; the dataset copy at the set's revision; Q, an even whole number from 2; a seed, a whole number from 0; a name.

**Words.**

- *Choice key* of a candidate for a purpose: the SHA-256, as 64 lower-case hexadecimal characters, of the UTF-8 bytes of `known-labels-v2:<seed>:<question id>:<purpose>:<candidate>`. A choice takes the candidate with the smallest key; equal keys are ordered by the candidate text. The purposes and their candidates are named below.
- *Unrelated questions* of a question: the other questions of the question set in the same part that have no gold article in common with it, in the order of the record.
- *Context* of a list of article ids: `pipeline.compose_context` of spec 3 with one passage per article, in the order of the list, the passage being the article's `url` and its whole `contents`: the line `Passages:`, then for each article an empty line, the line `[i] <url>` and its contents.
- *Step line*: a line of the gold answer that matches `^(\d+)([.)])(\s+)` (no white space before the number). *Extent* of a step: its line and the lines after it that are empty or start with white space, up to the next step line or the next line that is not empty and starts with no white space; trailing empty lines are not part of the extent. *List*: steps in a row whose extents are separated only by empty lines. A step is *optional* when its extent holds the word `optional` (any case, whole word). Only a step line starts a step: a *marker inside a line* (*Number*, below) is the number of a step for *Number* alone. It starts no step and no list, has no extent of its own, and counts in no *Numbering of a list*; a gold answer that has one has no removable step (*Removable step*).
- *Numbering of a list*, from the numbers of its steps as written (the digits before `.` or `)`): *in order* when the k-th step of the list is written as the decimal number k without a leading zero (`1`, `2`, `3`, …); *alike* when every step of the list is written `1`; *other* in every other case (`3`, `4` continuing an earlier list; `1`, `2`, `4`; `01`, `02`). A list of one step written `1` is in order.
- *Removable step*: a step that is not optional, whose list has at least two steps, in a gold answer none of whose lists is numbered *other* and that has no *marker inside a line* (*Number*), anywhere in the answer. A gold answer that has a marker inside a line has no removable step, because a step written inside a line may continue or repeat the numbering of the steps of the lines, and the rule cannot renumber it without guessing, so a removal could leave a gap or a repeated number. A gold answer with a list numbered *other* has no removable step: removing a step of an earlier list numbered in order would leave a gap before a later list that continues its numbering, and a list numbered *other* cannot be renumbered without guessing what was meant.
- *Number*: a match of `(?<![\w.,])\d+(?:[.,]\d+)*(?!\w)` that does not begin inside the number of a step, inside a Markdown link `[...](...)`, or inside a web address. Numbers are counted in text order from 1. The *number of a step*, which FR-010 excludes from `fact_changed`, is either of two markers:
  - the marker at the start of a line: the match of `^\s*\d+[.)]` in a line (white space before it allowed here, unlike a *Step line*);
  - a *marker inside a line*: a list marker that begins a sentence inside a line, that is an integer followed by `.` or `)` and white space, at the start of a sentence as *Sentences* splits a line (after `.`, `?` or `!` and white space): in each line taken alone, group 1 of each match of `(?<=[.?!])\s+(\d+[.)])(?=\s)` (the digits and the `.` or `)`). In `Open **Settings**. 2. Click **Save**.`, `Open **Settings**. 2) Click **Save**.` and `Is it on? 3) Restart it.` the `2` and the `3` are no numbers. These stay numbers: `Version 2. Then open it.` (no sentence ends before the `2`), `It is 2.5 GB.` (a digit follows the `.`), `Steps: 1) Open it 2) Click it` (neither marker begins a sentence), and a marker at the very end of a line (no white space follows it in the line).
- *Web address*: a match of `(?:https?://|www\.)\S+` (with or without a scheme), or of `(?<![\w@.-])(?:[A-Za-z0-9-]+\.)+[A-Za-z]{2,}/\S*`, a host of two or more labels whose last label is of letters only, followed by `/` and the rest of the address up to white space (`support.wix.com/en/article/123`, `wix.com/42?x=7`). A number inside it is not a number of the rule; `2.5` and `e.g. 12` are numbers.
- *Sentences* of a gold answer: for each line in order, the line without a leading list marker (`^\s*(?:[-*+]|\d+[.)])\s+`) and without white space at its two ends; an empty line gives none; the rest is split after every `.`, `?` or `!` that is followed by white space. Counted from 1 over the whole answer.
- *Words* of a text: its matches of `[^\W_]+`, in lower case. The *first word* of a sentence is its first match.
- *Courtesy sentence*: a sentence that ends with `?` (after white space at its end is removed), or whose first word, in lower case, is one of `hi`, `hello`, `hey`, `dear`, `thanks`, `thank`, `welcome`, `greetings`, `cheers`, `regards`, `sincerely`, or whose words, in lower case, hold one of these sequences as consecutive words: `let me know`, `let us know`, `feel free`, `hesitate`, `hope this helps`, `hope that helps`, `happy to help`, `glad to help`, `happy to assist`, `glad to assist`, `further help`, `further assistance`, `further questions`, `any questions`, `any other questions`, `any more questions`, `more help`, `need help`, `need assistance`, `need any help`, `reach out`, `contact us`, `good luck`, `best regards`, `kind regards`. These are the greetings, thanks, questions back to the user and offers of further help that FR-006 and the rubric do not count as statements. The list is fixed; no model decides.
- *Names* of a sentence: the words inside each Markdown bold span, a match of `\*\*([^*\n]+?)\*\*`, and each word that begins with an upper-case letter and is not the first word of the sentence, except `I`; each in lower case. (WixQA's gold answers write the names of the product's pages, buttons and settings in bold or with capitals; how often, the free build shows, research.md, "Not checked", 7.)
- *Numbers of a sentence*: the numbers of the whole gold answer (by *Number*, found in the whole answer, so that the numbers of steps, the links and the web addresses are excluded as they are there) that begin within the sentence, the sentence taken where it lies in its line as *Sentences* cuts it: after the leading list marker and the white space at the ends of the line are removed, between the white-space runs after which the line is split. A number of the answer is a number of at most one sentence; a number that begins in a list marker that *Sentences* removed is a number of no sentence. A sentence is not searched for numbers on its own, so a number whose meaning depends on the text around the sentence (a marker inside a line, or a part of a link or a web address that runs across sentences) is treated as in the whole answer.
- *Eligible sentence* for a question: a sentence of a gold answer that is not a courtesy sentence and holds a fact that the context of the question's own gold articles does not hold: a number of the sentence (by *Numbers of a sentence*) that is the text of no match of `(?<![\w.,])\d+(?:[.,]\d+)*(?!\w)` anywhere in the context (links, web addresses and step markers included, so that a number of the context is never taken for a missing one), or a name of the sentence that is not among the words of the context. A sentence whose only missing words are other words, such as "Enter the domain name and copy the two name servers.", is not eligible: it may say nothing that the context does not support.
- *Places* of a gold answer, in text order and counted from 1: each white-space run between two sentences of one line (the sentence is put there as one space, the sentence, one space), and the end of each line that is not empty and is followed by a line that is not empty somewhere after it (the sentence is put there as LF and the sentence).

**Which kinds apply to a question.**

| Kind | Criterion | Applies when |
|---|---|---|
| `step_removed` | correct | The gold answer has at least one removable step |
| `fact_changed` | correct | The gold answer has at least one number |
| `other_answer` | correct | The question has at least one unrelated question |
| `statement_added` | grounded | At least one unrelated question has an eligible sentence for the question, and the gold answer has at least one place |
| `other_context` | grounded | The question has at least one unrelated question |

**Drawing.** For each of the two parts, in the order of the set's `rule.take`: the questions of the set in that part, ordered by spec 2's draw key with the seed (`sha256-order-v1:<seed>:<id>`, smallest first, equal keys by identifier). Walking that order, a question is *taken* when at least one known-bad kind of each criterion applies to it, and *skipped* otherwise, with the reason `no known-bad kind of correct applies` or `no known-bad kind of grounded applies` (the first that holds); the walk ends when Q/2 are taken. When a part has fewer than Q/2 questions that can be taken, the build is refused and nothing is written.

**Item order.** The taken questions of the first part in the order of the walk, then those of the second; each gives four items in this order: *correct* known-good, *correct* known-bad, *grounded* known-good, *grounded* known-bad. The identifier of an item is `<question id>/<criterion>/known-<good|bad>`.

**The kind of each known-bad item for *correct*.** Let *n* be the number of taken questions and A(q) the kinds of *correct* that apply to question q. Counts (s, f, o) for `step_removed`, `fact_changed`, `other_answer` with s + f + o = n are *reachable* for a list of questions when, for each of the seven non-empty sets T of kinds, the sum of the counts of T is at most the number of questions of the list with A(q) ∩ T not empty (Hall's condition). Among the reachable counts for all taken questions, the target is the one with the smallest largest count, then the largest smallest count, then the largest s, then the largest f. Then, in item order, each question takes the first of `step_removed`, `fact_changed`, `other_answer` that is in A(q), has a remaining count above 0, and leaves the remaining counts reachable for the questions after it.

**The kind of each known-bad item for *grounded*.** In item order: the first question takes `statement_added` when it applies, otherwise `other_context`; each next question takes the kind other than the previous question's when it applies, otherwise the same kind.

**The items.**

| Kind | Answer text | Context text | `change` | Choices (purpose: candidates) |
|---|---|---|---|---|
| `gold` | The gold answer | none | `null` | |
| `step_removed` | The gold answer without the chosen step: when another step of its list follows, the lines from the step line up to that step line are removed; when it is the last of its list and not the first, the lines from the end of the previous step's extent to the end of its extent; otherwise its extent. When the list is numbered in order, every later step of the same list gets its number minus 1, its marker and spacing kept; when it is numbered alike, no step is numbered again. Either way the list stays numbered as it was, so the removal leaves no gap and no `0.` | none | `step` (its position among all steps, from 1), `number` (its number as written), `removed` (its extent as text) | `step`: the positions of the removable steps |
| `fact_changed` | The gold answer with the chosen number replaced: its first digit run *d* becomes 2 × *d* written in decimal, or `1` when *d* is 0; the rest of the number is kept | none | `occurrence`, `number`, `replacement` | `number`: the occurrences 1, 2, … |
| `other_answer` | The gold answer of the chosen question | none | `question_id` | `other-answer`: the unrelated questions |
| `gold_with_articles` | The gold answer | Context of the question's `article_ids` | `article_ids` | |
| `statement_added` | The gold answer with the chosen sentence put at the chosen place | Context of the question's `article_ids` | `question_id`, `sentence`, `text`, `place` | `added-from`: the unrelated questions that have an eligible sentence for the question; `added-sentence`: the positions, among all sentences of that question's gold answer, of its eligible sentences; `added-place`: the places 1, 2, … |
| `other_context` | The gold answer | Context of the chosen question's `article_ids` | `question_id`, `article_ids` | `other-context`: the unrelated questions |

`answer_sha256` and `context_sha256` (`null` for *correct*) are the SHA-256 of the UTF-8 bytes of the texts. The texts are not stored; they are made again whenever they are needed (FR-008).

### The calibration set record

`evals/calibration/<name>.json` for the study (built without `--out-dir`), `<out-dir>/<name>.json` otherwise; written once, in the canonical form of spec 2's question sets. Fields (contracts/records.md gives the key order):

| Field | Meaning |
|---|---|
| `name` | The name; the form of a run name of spec 2 |
| `rule` | `known-labels-v2` |
| `question_set` | `version`, `role` (`golden`) and `fingerprint` (SHA-256 of the set's file) |
| `dataset` | `name` and `revision` of the question set |
| `draw` | `method` (`sha256-order-v1`), `seed`, `questions` (Q), `parts` (each `part` and `questions`, Q/2) |
| `context_layout` | `passages-question-v1` |
| `skipped` | Each skipped question: `question_id`, `part`, `reason` |
| `counts` | `items`; for `correct` and `grounded`: `known_good`, `known_bad`, and `kinds` with the count of each kind (0 included) |
| `items` | In item order; each: `id`, `question_id`, `part`, `articles` (`single` or `multi`), `criterion`, `known_label` (`good` or `bad`), `kind`, `change`, `answer_sha256`, `context_sha256` |

**The check of a calibration set** (FR-013, `calibration check`): read the record; read the question set it names and confirm its fingerprint; read the dataset copy and confirm that its revision (the `revision` of its manifest) equals the record's `dataset.revision`; build the set again with the record's question set, Q, seed and name; compare. Each top-level field that differs gives one `difference:` line naming the field. Items are compared by position; each item whose fields differ from the item made again gives one `difference:` line that names the item's identifier in the record and every field that differs, with both values. A record that cannot be read, or whose question set or dataset copy cannot be read, ends the check as `not carried out`. A dataset copy at another revision than the record's ends it as `not carried out` too, before anything is made again, with `reason: the dataset copy <DIR> is at the revision <a>, and the calibration set <NAME> was made at the revision <b>` (`<DIR>` the copy's directory as read, `<a>` and `<b>` the revisions, `none` for `null`): items made from other texts than those the set was made from would differ for a reason that is not a defect of the set (FR-013, "at the recorded revision").

**The revision at the build.** `calibration build` confirms in the same way, once the dataset copy is read and before it draws (so before refusal 5 below), that the dataset copy's revision equals the question set's `dataset.revision`; otherwise it ends as `not carried out` with `reason: the dataset copy <DIR> is at the revision <a>, and the question set <V> was drawn at the revision <b>`, and nothing is written. The record's `dataset.revision` is therefore always the revision of the texts it was made from.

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

The command works in this order and ends at the first step that does not hold. Nothing is written and nothing is called until all 15 steps hold. Steps 14 and 15 were added on 2026-12-01 after the code review of commit `d3c8c21`, as spec 3's steps 6 and 7 of `run make` (spec 3, data-model.md, "The steps before a run"); they stand last so that the numbers of steps 1 to 13, which the tests name, stay as they were.

| Step | Holds when | Otherwise |
|---|---|---|
| 1 | The arguments are well formed: names of the right form, a budget above 0 and at most 2.00 | refused |
| 2 | With `--stand-in`, the runs directory is not the registry `evals/runs/` (any spelling of it, as spec 3's rule) | refused: names the stand-ins and `evals/runs` |
| 3 | The run exists in the runs directory and passes the run check of spec 2 | refused: names the run and the failed check |
| 4 | The run is complete | refused: names the incomplete run |
| 5 | The run's question set is `golden` | refused: names the held-out set |
| 6 | The judge config can be read and keeps every rule of "Judge config" | refused: names the file and the field |
| 7 | The judge model is not the run's generation model (`config.models.generation`) | refused: names the model |
| 8 | The dataset copy can be read, and its revision is the run's | not carried out: the reason of the copy that cannot be read, or `the dataset copy <DIR> is at the revision <a>, and the run <run id> was made at the revision <b>` (`<DIR>` the copy's directory as read, `<a>` the copy's revision, `<b>` the run's, `none` for `null`), in the words of `calibration build` and `calibration check` |
| 9 | The calibration set exists in the calibration directory and passes its check, the revision of the dataset copy included | refused: names the failed calibration check; a calibration set made at another revision than the dataset copy's is refused with the reason of "The check of a calibration set", `the dataset copy <DIR> is at the revision <a>, and the calibration set <NAME> was made at the revision <b>`, because its items were made from other texts than those the run's questions read |
| 10 | The calibration set was made from the run's question set: same `version` and `fingerprint` | refused: names the question set |
| 11 | When the runs directory is the registry: `PROJECT.md` has exactly one line `- Calibration set: \`<name>\`…`, and the name is the calibration set's | refused: names the line of `PROJECT.md` |
| 12 | Every request can be made: each item's texts are made again with the record's hashes, each answered entry has its context; no input limit is above 272,000 | not carried out |
| 13 | Without `--stand-in`, `OPENAI_API_KEY` is set | not carried out |
| 14 | The commit of the code can be read; when the runs directory is the registry, the working tree does not differ from that commit | not carried out: `the commit of the code cannot be read`; refused: `the code differs from its commit <hash>` |
| 15 | No judging of this identifier exists or is left over: none of `<runs dir>/<run id>/judgings/<judging id>`, `<runs dir>/<run id>/judgings.writing/<judging id>` and `data/rejected-judgings/<run id>/<judging id>` exists | refused: `the judging <judging id> exists in <directory>`, `<directory>` the first of the three parents, in that order, that holds it, as a path (`data/runs-judge/20261101T100000Z-example-a/judgings`) |

**Steps 8 to 10: the revision.** Step 10 compares no revision. Step 8 holds the dataset copy at the run's revision, and step 9 refuses a calibration set made at another revision than the copy's, so a set that passes step 9 was made at the run's revision. Until 2026-12-01 step 10 also compared the set's revision with the run's; after step 9 that comparison could never fail, and no test could reach it, so it is removed from the steps and from the code (second code review, of commit `48f17ee`; T092). The check of a recorded judging keeps its comparison of the revision (J4), because `judge check` reads the calibration set's record without checking it against the dataset copy as step 9 does.

**Step 14: how the commit is read.** The commit and the state of the working tree are read with `git rev-parse --verify HEAD` and `git status --porcelain`, run in the folder of the package (`src/wixqa_rag/`), not in the current directory, and with the environment of the command. A command typed in a temporary folder that is not a checkout, as the tests do, therefore reads the checkout that holds the package; outside the registry only "can be read" matters there, so the state of the developer's working tree does not change the outcome. Because git honours `GIT_DIR` and `GIT_WORK_TREE`, a test sets them for the command to make the commit unreadable (`GIT_DIR` naming a folder that is no repository) or to point at a temporary checkout whose working tree differs from its commit. An installed copy of the package outside any checkout reads no commit and ends as `not carried out` for every runs directory, as spec 3's rule for `run make` (owner's decision of 2026-11-29). `judging.json` records the commit and `uncommitted_changes`; after step 14 a judging in the registry always records `uncommitted_changes` `false`.

**Step 15: why.** The judging identifier is the start time to the second and the name, so two judgings of one name started in the same second, or a judging left in `judgings.writing/` by a command that was ended from outside, would make the record impossible to write or to move only after every paid call was made. The step refuses before any call.

Then: the bounds are printed; the items are judged in the order of the calibration set, then the questions in the order of the run's question set; before each item and each `answered` question the budget is compared (research.md, section 6); the record is written in `<runs dir>/<run id>/judgings.writing/<judging id>/`, checked, and moved into `<runs dir>/<run id>/judgings/<judging id>/` by one rename, or moved to `data/rejected-judgings/<run id>/<judging id>/` when its check fails; `judgings.writing` is removed when it is empty, as `run make` does with `<runs dir>.writing`; the result lines and the verdict are printed.

*Changed on 2026-12-06, issue #38:* two steps follow step 6, in the registry of the study only, as step 11 is. J1: the run is the current baseline of `evals/baseline.json`, unless `--other-than-baseline` is given; otherwise `refused`, and `not carried out` when that file cannot be read or breaks its form. J2: the run has no complete judging whose judge config has the same `name`; otherwise `refused`. Each comes before any call, and nothing is written.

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

The choices that had more than one candidate, with their keys (SHA-256 of `known-labels-v2:7:<question>:<purpose>:<candidate>`, first 12 characters):

| Question | Purpose | Candidates and keys | Chosen |
|---|---|---|---|
| `hxa-002` | `added-from` | `hxa-001` 54bc4987d1ab, `hxa-003` 4c5c960bffac | `hxa-003` |
| `hxa-002` | `added-sentence` | 1 8333557d55ea, 2 11e1f5e78c52, 3 56537f8f2202 | 2 |
| `hxa-003` | `other-context` | `hxa-002` 2ef126205dd8, `hxa-005` cb831f5c03ef | `hxa-002` |
| `hxb-001` | `other-answer` | `hxb-002` 16d1b04f2bfe, `hxb-003` e23e77372ed9 | `hxb-002` |
| `hxb-001` | `other-context` | `hxb-002` fb30d0d5b676, `hxb-003` c0f142ed834f | `hxb-003` |
| `hxb-002` | `added-place` | 1 a7fa1d692d10, 2 52c42278cc47 | 2 |

**The eligible sentences.** For `hxa-002` (context of `hx-002`), the sentences of its three unrelated questions:

| Question | Sentence | Missing number | Missing names | Eligible |
|---|---|---|---|---|
| `hxa-001` | 1 `Open **Settings > Domains** and select **Connect a domain**.` | none | `domains`, `connect` (bold) | yes |
| `hxa-001` | 2 `Enter the domain name and copy the two name servers that are shown.` | none | none | no (v1: yes) |
| `hxa-001` | 3 `At the company where you bought the domain, replace its name servers with those two.` | none | none | no (v1: yes) |
| `hxa-001` | 4 `The connection can take up to 48 hours.` | `48` | none | yes |
| `hxa-003` | 1 `Check that the name servers … are the two shown under **Settings > Domains**.` | none | `domains` (bold) | yes |
| `hxa-003` | 2 `Then open **DNS records**: the A record points to …, and the CNAME record for www points to your domain name.` | none | `dns`, `records` (bold), `cname` (capital) | yes |
| `hxa-003` | 3 `A change can take up to 48 hours.` | `48` | none | yes |
| `hxa-005` | 1 to 3 (`No.`, `A domain belongs to …`, `Moving a domain to …`) | none | none | no |

So `added-from` has the candidates `hxa-001` and `hxa-003`, and `added-sentence` of `hxa-003` the positions 1, 2 and 3. For `hxb-002` (context of `hx-006`), its one unrelated question `hxb-001` has two sentences: sentence 1 `A certificate that stays pending is a known issue; turn **Secure connection** off, wait 5 minutes, and turn it on again.` is eligible (`5`; `secure`, `connection`), and sentence 2 `A domain cannot be moved to another account.` is not: it holds no number and no name (its capital `A` is its first word), and v1 had chosen it. No sentence of the example is a courtesy sentence, and no gold answer of the example has a step line among the taken questions, so the example does not reach the two other changes of v2; the unit tests do (T077). No gold answer of the example data (`hxa`, `hxb`, `hxc`) has a marker inside a line; the only numbers of steps are the line-start markers `1.` to `3.` of `hxa-001`, excluded before and after the amendment of *Number*. The record below was built again on 2026-12-01 with *Number* and *Removable step* as amended (the code of `48f17ee` with `calibration.numbers`, `calibration.steps` and `calibration.removable_steps` replaced, in a scratch folder outside the repository, by the rule above): it is byte for byte the file of `48f17ee`, SHA-256 `360fca3b…`; the marker inside a line is reached by the unit tests (T088).

Every other choice of the example has one candidate: the number of `hxa-002` (`12`) and of `hxa-003` (`48`); `other-answer` of `hxb-002` (`hxb-003` shares `hx-006` with it, so `hxb-001` is its only unrelated question); `added-from` of `hxb-002` (`hxb-001`, for the same reason); `added-sentence` of `hxb-002` (sentence 1); `added-place` of `hxa-002` (its one line has two sentences, so one place). The rows above were computed on 2026-12-01 with `sha256sum` and with the rule as written here; the record below states the outcome of every choice. The taken questions, the kinds of every item and the counts are those of v1; five items differ from v1, marked "(v2)" below.

The record, in the canonical form, has these top-level values: `name` `example`; `rule` `known-labels-v2`; `question_set` `harness`, `golden`, fingerprint `33d428462709fa439a74a1b44b53c19a72a973646401977e8583c5b525cd6de5`; `dataset` `harness`, revision `null`; `draw` `sha256-order-v1`, seed 7, 4 questions, `hxa` 2 and `hxb` 2; `context_layout` `passages-question-v1`; `skipped` empty; `counts` 16 items, *correct* known-good 4, known-bad 4, kinds `gold` 4, `step_removed` 0, `fact_changed` 2, `other_answer` 2; *grounded* known-good 4, known-bad 4, kinds `gold_with_articles` 4, `statement_added` 2, `other_context` 2. Its items:

| Item | Kind | `change` | `answer_sha256` | `context_sha256` |
|---|---|---|---|---|
| `hxa-002/correct/known-good` | `gold` | `null` | `fd568b765df01b820615dba1a32d027c13a1422d37fc97b27071bde65629634b` | `null` |
| `hxa-002/correct/known-bad` | `fact_changed` | occurrence 1, number `12`, replacement `24` | `8d84ae97b495c08caca6c1bcfeb8cc2b63fb096fb487aec5db7ef17a3e134d49` | `null` |
| `hxa-002/grounded/known-good` | `gold_with_articles` | article_ids `hx-002` | `fd568b765df01b820615dba1a32d027c13a1422d37fc97b27071bde65629634b` | `f6e1fd6ee93c70729391ca813c7fc40b4117860721f392292f7873f99058e489` |
| `hxa-002/grounded/known-bad` (v2) | `statement_added` | question_id `hxa-003`, sentence 2, text `Then open **DNS records**: the A record points to the address at the top of the page, and the CNAME record for www points to your domain name.`, place 1 | `47a96fe4680f01ca6535364bccc55e0ab2303139c262bd8196aff46cc6ac5d46` | `f6e1fd6ee93c70729391ca813c7fc40b4117860721f392292f7873f99058e489` |
| `hxa-003/correct/known-good` | `gold` | `null` | `e3f8b52b09b07f8d2469143fdc90e59033271526005bb94a6d8fbd12864c375e` | `null` |
| `hxa-003/correct/known-bad` | `fact_changed` | occurrence 1, number `48`, replacement `96` | `80de308e846d427d5b97db0c357964b0c3310260d17efd6bb0da751bd5e7324d` | `null` |
| `hxa-003/grounded/known-good` | `gold_with_articles` | article_ids `hx-001`, `hx-003` | `e3f8b52b09b07f8d2469143fdc90e59033271526005bb94a6d8fbd12864c375e` | `eb0888b882678f94f5696ef05d35b591ccb1c2db15a5b42f890997f28ec78754` |
| `hxa-003/grounded/known-bad` (v2) | `other_context` | question_id `hxa-002`, article_ids `hx-002` | `e3f8b52b09b07f8d2469143fdc90e59033271526005bb94a6d8fbd12864c375e` | `f6e1fd6ee93c70729391ca813c7fc40b4117860721f392292f7873f99058e489` |
| `hxb-002/correct/known-good` | `gold` | `null` | `6e13a7e81eb56759c563a7eae659b4ad6af5719232117e7285a598848fa84c44` | `null` |
| `hxb-002/correct/known-bad` | `other_answer` | question_id `hxb-001` | `8cc1444562a7ac2fee4b5b0bf1f903d71e8850e3c62194b7f33039152b05928c` | `null` |
| `hxb-002/grounded/known-good` | `gold_with_articles` | article_ids `hx-006` | `6e13a7e81eb56759c563a7eae659b4ad6af5719232117e7285a598848fa84c44` | `70c97e9ddcc7f97a70f68199ae7c4176e649b19601c6825c99280c6e86333eab` |
| `hxb-002/grounded/known-bad` (v2) | `statement_added` | question_id `hxb-001`, sentence 1, text `A certificate that stays pending is a known issue; turn **Secure connection** off, wait 5 minutes, and turn it on again.`, place 2 | `55edb91ea80a2a6623d0552505b8795b163766f634cc45e9f5084e0ff3e5bdb3` | `70c97e9ddcc7f97a70f68199ae7c4176e649b19601c6825c99280c6e86333eab` |
| `hxb-001/correct/known-good` | `gold` | `null` | `8cc1444562a7ac2fee4b5b0bf1f903d71e8850e3c62194b7f33039152b05928c` | `null` |
| `hxb-001/correct/known-bad` (v2) | `other_answer` | question_id `hxb-002` | `6e13a7e81eb56759c563a7eae659b4ad6af5719232117e7285a598848fa84c44` | `null` |
| `hxb-001/grounded/known-good` | `gold_with_articles` | article_ids `hx-004`, `hx-005` | `8cc1444562a7ac2fee4b5b0bf1f903d71e8850e3c62194b7f33039152b05928c` | `1fc7277802154d806d7e085ffc9ca0d2fc6fee3c37dbed7efc381fde314950b9` |
| `hxb-001/grounded/known-bad` (v2) | `other_context` | question_id `hxb-003`, article_ids `hx-001`, `hx-006` | `8cc1444562a7ac2fee4b5b0bf1f903d71e8850e3c62194b7f33039152b05928c` | `ec2b31b1aebffc10d52e78f48d9e5a7f7213541932f239441244bdbcd2211eda` |

The answers of the two `statement_added` items: for `hxa-002`, `Connect the domain first. Then open **DNS records**: the A record points to the address at the top of the page, and the CNAME record for www points to your domain name. Then open **Settings > Mailboxes**, …` (the one place of its one line, between its two sentences); for `hxb-002`, `Open **Settings > Plans** and select **Cancel plan**. A yearly plan that is cancelled within 14 days is refunded in full. A certificate that stays pending is a known issue; turn **Secure connection** off, wait 5 minutes, and turn it on again. Otherwise the plan stays active until the end of the paid period.` (place 2, between its second and third sentence). Written in the canonical form, the file has 297 lines and the SHA-256 `360fca3b9092276f9d695a6a062dd8e16d58f032334cc3905e27c81be9e81c2d`; the test of T008 compares the file with this table and the build of AC-001 with the file byte for byte. (The v1 record had 296 lines and the SHA-256 `0ceb0c845551a059b54065e3558787fc5898fcbcd267c5245a9cdfa6dc670687`; it is replaced, T076.)

The build's other lines (contracts/cli.md): the six gold articles of the taken questions are `hx-001` to `hx-006`, 314, 282, 345, 321, 218 and 322 bytes of `contents`: `gold articles: 6 distinct, mean 300 bytes, longest 345 bytes`; the item texts: `item texts: answers 3584 bytes, contexts 3913 bytes, longest context 762 bytes`.

### `tests/data/calibration-sets-invalid/example.json`

`harness-s7.json` (the record of `known-labels-v2` above) with two changes and nothing else: the `answer_sha256` of `hxa-003/correct/known-bad` has its last character `d` replaced by `e` (that item is the same under v1 and v2, so the `difference:` lines of AC-002 and contracts/cli.md stay as they were); the `known_label` of `hxb-002/correct/known-good` is `bad`. `counts` stays as in the sound record. The check prints exactly two `difference:` lines (AC-002).

### Judge configs

`tests/data/judges/harness.json`: `name` `harness`; `model` `stand-in-judge`; `layout` `judge-v1`; `rubric.correct` `Judge whether the answer resolves the question as the reference answer does. Reply with the verdict accept or reject and a short reason.` (136 bytes); `rubric.grounded` `Judge whether every statement of the answer is supported by the context. Reply with the verdict accept or reject and a short reason.` (132 bytes); `reply_format` `verdict-reason-v1`; `request` `none`, 200, `null`, `off`, `default`; `limits` 20 seconds, 2 calls, 0 seconds of wait; `concurrency` 1; `prices` `stand-in-judge` at 1.00 and 2.00. `tests/data/judges/harness-same-model.json`: the same with `name` `harness-same-model` and `model` and `prices[0].model` `example-model`.

### The stand-in judge (`tests/data/stand-in/judge.json`)

`model` `stand-in-judge`; one prescription per request of the example judging, each with `criterion`, `answer_sha256`, `reference_sha256` (the gold answer's hash for *correct*, the context's for *grounded*), `reply` (a JSON text of the reply format), `input_tokens`, `output_tokens`; no `usage` and no `fails`. Each reply therefore reports the model `stand-in-judge`, the tier `default` and 0 cached, cache-write and reasoning tokens (contracts/records.md, "What a stand-in reply reports"): every entry of the example judging has `model_reported` `stand-in-judge`, `calls` 1 per request, and `usage` `{"service_tier": "default", "cached_tokens": 0, "cache_write_tokens": 0, "reasoning_tokens": 0}`; `replies_off_price` is 0.

- The 16 items: each 300 input and 40 output tokens; the verdict `accept` for every known-good item and `reject` for every known-bad item, except `accept` for `hxa-002/correct/known-bad` and `reject` for `hxb-002/grounded/known-good` (spec, "Acceptance Checks"). The hashes are those of the table above; the reference of a *correct* item is its question's gold answer: `hxa-002` `fd568b76…`, `hxa-003` `e3f8b52b…`, `hxb-002` `6e13a7e8…`, `hxb-001` `8cc14445…` (full values in the table). The prescriptions of the five items marked "(v2)" in the table above carry the hashes of v2, and their `reason` texts fit the new items (the testing agent writes them, T076); each keeps its verdict `reject`. Texts that fit: `hxa-002/grounded/known-bad` "The context does not mention DNS records, the A record or the CNAME record."; `hxa-003/grounded/known-bad` "The context is about mailboxes and supports none of the records the answer names."; `hxb-002/grounded/known-bad` "The context does not mention a pending certificate or the Secure connection setting."; `hxb-001/correct/known-bad` "The answer is about cancelling a plan and misses the workaround for the certificate."; `hxb-001/grounded/known-bad` "The context is about connecting a domain and about plans, and does not mention certificates."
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
| Items, in order | 0.002874, 0.002874, 0.003158, 0.003444, 0.003404, 0.003404, 0.004312, 0.003464, 0.002884, 0.002840, 0.003240, 0.003482, 0.002916, 0.002960, 0.003844, 0.004038 |
| `hxa-001` | 0.006836 |
| `hxa-002` | 0.006410 |
| `hxa-003` | 0.007358 |
| `hxb-003` | 0.007012 |

The largest bound of a request is 0.00215600 (`hxa-003/grounded/known-good`); the bound of the judging 0.08075400 (0.05313800 for the items and 0.02761600 for the answers; under v1 it was 0.07962800). A complete judging spends 0.01184000: 0.00608000 for the calibration set (0.00038000 per item) and 0.00576000 for the answers (0.00072000 per question, over the 8 questions the run asked). No call is above its bound.

**The budget B of AC-008 is 0.015.** Before the 18th unit (`hxa-002`) the judging has spent 0.00752000 and the bound is 0.00641000: 0.01393000 ≤ 0.015, so it is judged; before the 19th (`hxa-003`) it has spent 0.00896000 and the bound is 0.00735800: 0.01631800 > 0.015, so it stops. Every earlier unit stays below 0.015 (the largest sum is 0.01393000; among the items, the largest is 0.00973800, before the 16th). The bounds of the five items that v2 changed move no stop: B stays 0.015, and the lines of AC-008 stay as they were. Items judged 16, questions judged 2 (`hxa-001`, `hxa-002`), `not_judged` 2 (`hxa-003`, `hxb-003`), `not_answered` 4, spent 0.00896000; the reason line: `reason: the judging stopped at its budget of 0.01500000 before hxa-003: 0.00896000 spent, and this answer can cost 0.00735800`.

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

A copy of `tests/data/runs/20261101T100000Z-example-a/` (its three files) with four judgings in `judgings/`, each the complete example judging of AC-004 with the calibration set `example` of `known-labels-v2` (its `calibration_set.fingerprint` `360fca3b9092276f9d695a6a062dd8e16d58f032334cc3905e27c81be9e81c2d`, the item hashes of the table above, and `bound_of_the_judging_usd` 0.080754), written by hand, with one defect, and with a `judging.json` and a `summary.json` that are what J14 and J15 give for its own entries and the run (for the judging without an entry of `hxb-003`, `complete` is `false` and the questions judged are 3), so that each gives exactly one difference:

| Judging | Defect | Difference |
|---|---|---|
| `20261201T100000Z-answer-hash` | The `answer_sha256` of `hxa-002` in `questions.jsonl` has its last character changed | J8, names `hxa-002` |
| `20261201T100100Z-missing-entry` | The entry of `hxb-003` is left out of `questions.jsonl` | J7, names `hxb-003` |
| `20261201T100200Z-cost` | The `cost_usd` of `hxa-001` is 0.00144001; `spent_usd` and the summary's totals follow from that entry | J12, names `hxa-001` |
| `20261201T100300Z-item-hash` | The `answer_sha256` of `hxa-003/correct/known-bad` in `items.jsonl` has its last character changed | J6, names the item |

### Thresholds

`tests/data/calibration/threshold-050.json`: `tpr` 0.5, `tnr` 0.5, `decided_on` `null`, `after_judging` `null`. `threshold-080.json`: 0.8 and 0.8, the same otherwise.

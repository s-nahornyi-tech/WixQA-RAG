# Contract: the commands

**Feature**: `009-judge-and-calibration` | **Date**: 2026-11-30 | **Plan**: [../plan.md](../plan.md)

Two new groups of `python -m wixqa_rag`: `calibration` with `build` and `check`, and `judge` with `make`, `check` and `report`. The general rules of specs 1 to 3 hold unchanged: commands are typed at the repository root; result lines are `name: value`; a `difference:` line comes before `failed`; a `reason:` line comes before `refused`, `stopped` and `not carried out`; the verdict line is the last line of standard output; progress goes to standard error; an unknown option, a missing required option or a missing value is a wrong argument (spec 1, rule 7). Exit codes: `0` done or passed, `1` failed, `2` refused or not carried out, `3` `judge make: stopped`. No command prints the value of a setting.

Shared options, as in spec 2: `--data-dir DIR` (default: the pinned copy `data/wixqa/<revision>`), `--sets-dir DIR` (default `evals/golden`), `--runs-dir DIR` (default the registry `evals/runs`). New: `--calibration-dir DIR` (default `evals/calibration`).

## `calibration build`

```sh
python -m wixqa_rag calibration build --question-set V --size Q --seed S --name NAME [--out-dir DIR] [--data-dir DIR] [--sets-dir DIR]
```

Builds the calibration set `NAME` from the question set `V` by the rule `known-labels-v2` (data-model.md) and writes `<out-dir>/<NAME>.json`, `--out-dir` defaulting to `evals/calibration`. Calls no model and spends nothing. Refusals and their `reason:` lines: data-model.md, "Refusals of `calibration build`"; nothing is written. A dataset copy at another revision than the question set's ends the build as `not carried out` (exit code 2), with `reason: the dataset copy <DIR> is at the revision <a>, and the question set <V> was drawn at the revision <b>`, and nothing is written (data-model.md, "The revision at the build").

Output of AC-001:

```text
calibration set: example
question set: harness (golden)
dataset revision: none
seed: 7
questions drawn: 4
hxa: 2
hxb: 2
skipped: 0
items: 16
correct: known-good 4, known-bad 4
correct kinds: gold 4, step_removed 0, fact_changed 2, other_answer 2
grounded: known-good 4, known-bad 4
grounded kinds: gold_with_articles 4, statement_added 2, other_context 2
gold articles: 6 distinct, mean 300 bytes, longest 345 bytes
item texts: answers 3584 bytes, contexts 3913 bytes, longest context 762 bytes
record: data/calibration/example.json
calibration build: done
```

- `dataset revision:` prints the revision, or `none` for the example data.
- One line per part, `<part>: <n>`, in the order of the rule's `take`.
- `skipped: <n>`, then, for each skipped question, a line `  <question id>: <reason>` indented by two spaces.
- `gold articles:` counts the distinct gold articles of the taken questions and gives the mean of the UTF-8 bytes of their `contents`, rounded to a whole byte (halves up), and the longest. `item texts:` sums the bytes of the answer texts of all items and of the context texts of the *grounded* items, and gives the longest context. These two lines give the numbers of research.md, section 7, from the corpus.

Refused, AC-003:

```text
reason: the question set harness-hxc is a held-out set; a calibration set is made from the golden set only
calibration build: refused
```

```text
reason: the calibration set example already exists in data/calibration; a calibration set is written once
calibration build: refused
```

## `calibration check`

```sh
python -m wixqa_rag calibration check --name NAME [--calibration-dir DIR] [--data-dir DIR] [--sets-dir DIR]
```

Makes every item of `<calibration-dir>/<NAME>.json` again and compares (data-model.md, "The check of a calibration set").

```text
calibration set: example
question set: harness (golden)
items: 16
calibration check: passed
```

The second check of AC-002:

```text
calibration set: example
question set: harness (golden)
items: 16
difference: hxa-003/correct/known-bad: answer_sha256 is 80de308e846d427d5b97db0c357964b0c3310260d17efd6bb0da751bd5e7324e in the record and 80de308e846d427d5b97db0c357964b0c3310260d17efd6bb0da751bd5e7324d when the item is made again
difference: hxb-002/correct/known-good: known_label is bad in the record and good when the item is made again (kind gold)
calibration check: failed
```

A record or a question set or a dataset copy that cannot be read: `reason:` and `calibration check: not carried out`, exit code 2. The same for a dataset copy at another revision than the record's `dataset.revision`, before any item is made again: `reason: the dataset copy <DIR> is at the revision <a>, and the calibration set <NAME> was made at the revision <b>` (`none` for a revision `null`).

## `judge make`

```sh
python -m wixqa_rag judge make --run ID --calibration-set NAME --judge-config FILE --name NAME [--budget-usd X] [--stand-in DIR] [--calibration-dir DIR] [--data-dir DIR] [--sets-dir DIR] [--runs-dir DIR]
```

*Changed on 2026-12-06, issue #38:* the command also takes `[--other-than-baseline]`, the owner's explicit choice to judge, in the registry of the study, a run that is not the current baseline of `evals/baseline.json`; outside that registry it changes nothing. See "Steps J1 and J2" below.

| Option | Meaning |
|---|---|
| `--run ID` | The run to judge; required |
| `--calibration-set NAME` | The calibration set; required |
| `--judge-config FILE` | The judge config; required |
| `--name NAME` | The name in the judging identifier; the form of a run name; required |
| `--budget-usd X` | The budget in US dollars, above 0 and at most 2.00; without it 2.00 |
| `--stand-in DIR` | Read `DIR/judge.json` and use the stand-in judge in place of the provider |

The command works through the steps of data-model.md, "The steps of `judge make`". Progress on standard error: one line per item and per question of the run's question set, `<n> of <N>: <item id or question id> <judging status>`, in the order of judging (the items in the order of the set, then the questions in the order of the run's question set), each written when the status of its unit is known. *N* is the number of items plus the number of questions of the run's set, 24 in the example (16 + 8); *n* counts from 1 over both. Every unit gets its line: a question that is `not_answered` too, and after a stop at the budget each unit that is `not_judged`, so that the last line is `<N> of <N>: …`. Output of AC-004 on standard error: `1 of 24: hxa-002/correct/known-good judged` to `16 of 24: hxb-001/grounded/known-bad judged`, then `17 of 24: hxa-001 judged` to `24 of 24: hxb-003 judged`, with `not_answered` for `hxa-004`, `hxa-005`, `hxb-001` and `hxb-002`.

Output of AC-004 (the judging identifier is the start time and the name):

```text
judging: 20261201T093000Z-harness
run: 20261101T100000Z-example-a
question set: harness (golden)
calibration set: example
judge config: harness
judge model: stand-in-judge
stand-ins: tests/data/stand-in
items: 16
questions: 8
answered questions: 4
largest bound of a request: 0.00215600
bound of the judging: 0.08075400
items judged: 16
items error: 0
items timeout: 0
items call_limit: 0
items not_judged: 0
questions judged: 4
not_answered: 4
questions error: 0
questions timeout: 0
questions call_limit: 0
not_judged: 0
judging complete: yes
calls counted at their bound: 0
calls above their bound: 0
replies off price: 0
cost of judging the answers: 0.00576000 total, 0.00072000 per question
cost of judging the calibration set: 0.00608000 total, 0.00038000 per item
budget_usd: 2.00000000
spent_usd: 0.01184000
record: data/runs-judge/20261101T100000Z-example-a/judgings/20261201T093000Z-harness
record check: passed
judge make: done
```

- `stand-ins:` only with `--stand-in`.
- No line names a verdict or a count of verdicts: they belong to the report (FR-016, FR-021).
- `replies off price` counts the replies that report another service tier than the config's, or cached or cache-write tokens.

Output of AC-008 (`--budget-usd 0.015`, data-model.md, "The budget B of AC-008"):

```text
...
items judged: 16
...
questions judged: 2
not_answered: 4
questions error: 0
questions timeout: 0
questions call_limit: 0
not_judged: 2
judging complete: no
...
budget_usd: 0.01500000
spent_usd: 0.00896000
record: data/runs-judge/20261101T100000Z-example-a/judgings/20261201T093000Z-budget
record check: passed
reason: the judging stopped at its budget of 0.01500000 before hxa-003: 0.00896000 spent, and this answer can cost 0.00735800
judge make: stopped
```

The `judge report` of AC-008, "a `judge report` of that judging", is the report command of AC-010 with `--judging` naming the judging that AC-008 made, typed after AC-008 on the same `data/`:

```sh
python -m wixqa_rag judge report --run 20261101T100000Z-example-a --judging <the judging of AC-008, ending in -budget> --calibration-dir data/calibration --runs-dir data/runs-judge --sets-dir tests/data/sets --data-dir tests/data/harness --threshold none
```

Its output is given under "`judge report`", "An incomplete judging (AC-008)".

**The copies and builds of AC-009.** Every case starts with the build of AC-001 (`data/calibration/example.json`). Case 1 copies the incomplete run with `cp -r tests/data/runs-invalid-003 data/runs-invalid-003` and types `judge make` with `--runs-dir data/runs-invalid-003`. Cases 2 to 5 copy the example runs with `cp -r tests/data/runs data/runs-judge`, as AC-004, and type `--runs-dir data/runs-judge`. Case 4 types `--calibration-dir tests/data/calibration-sets-invalid`. Case 5 builds the calibration set `example` a second time, from `harness-one-more`, into `data/calibration-other` (the command of AC-001 with `--question-set harness-one-more --out-dir data/calibration-other`), and types `--calibration-dir data/calibration-other`. Case 6 types no `--runs-dir`. Every case types `--name harness`, `--stand-in tests/data/stand-in` and the judge config `tests/data/judges/harness.json` unless the case names another.

The reasons of the refusals of AC-009 (each followed by `judge make: refused`, exit code 2, nothing written):

| Case | `reason:` |
|---|---|
| Incomplete run | `the run 20261105T100000Z-example-e is incomplete: 3 of 8 questions asked; only a complete run is judged` |
| Held-out set | `the run 20261103T100000Z-example-c is on the held-out set harness-hxc; no held-out set is judged in this feature` |
| Same model | `the judge model example-model is the generation model of the run 20261101T100000Z-example-a` |
| Calibration check failed | `the calibration set example in tests/data/calibration-sets-invalid did not pass its check (calibration check: 2 differences)` |
| Another question set | `the calibration set example was made from the question set harness-one-more, and the run is on harness` |
| Stand-ins with the registry | `stand-ins are not used with the registry evals/runs` |
| `PROJECT.md` | `PROJECT.md names the calibration set <name> in its line "- Calibration set:", not <name>` or `PROJECT.md has no line "- Calibration set:"` |
| Budget | `the budget of a judging is at most 2.00 US dollars (PROJECT.md)` |

The reason of a judge config that breaks a rule (step 6) is one of the lines of data-model.md, "Judge config", always naming the file and the field.

Steps 14 and 15 (data-model.md, "The steps of `judge make`"), before any call and with nothing written:

| Case | `reason:` | Verdict |
|---|---|---|
| The commit of the code cannot be read | `the commit of the code cannot be read` | `judge make: not carried out`, exit code 2 |
| The runs directory is the registry and the working tree differs from its commit | `the code differs from its commit <hash>` | `judge make: refused`, exit code 2 |
| A judging of the same identifier exists, or is left in `judgings.writing/` or in `data/rejected-judgings/` | `the judging <judging id> exists in <directory>`, for example `the judging 20261201T093000Z-harness exists in data/runs-judge/20261101T100000Z-example-a/judgings` | `judge make: refused`, exit code 2 |

Steps J1 and J2 (*added on 2026-12-06, issue #38*), after step 6, in the registry of the study only, before any call and with nothing written:

| Case | `reason:` | Verdict |
|---|---|---|
| J1: the run is not the current baseline, and `--other-than-baseline` is not given | `the run <run id> is not the current baseline <run id> of evals/baseline.json; a judging of another run needs --other-than-baseline` | `judge make: refused`, exit code 2 |
| J1: `evals/baseline.json` cannot be read or breaks its form | `evals/baseline.json: <what is wrong>` | `judge make: not carried out`, exit code 2 |
| J2: the run has a complete judging (`summary.json` with `"complete": true`) whose `judging.json` names a judge config of the same `name`, with or without `--other-than-baseline` | `the run <run id> already has a complete judging <judging id> with the judge config <name>` | `judge make: refused`, exit code 2 |

The revision of the dataset copy, at steps 8 and 9 (data-model.md, "Steps 8 to 10: the revision"), before any call and with nothing written; `<DIR>` is the copy's directory as read, a revision `null` is written `none`:

| Case | `reason:` | Verdict |
|---|---|---|
| The dataset copy is at another revision than the run (step 8) | `the dataset copy <DIR> is at the revision <a>, and the run <run id> was made at the revision <b>` | `judge make: not carried out`, exit code 2 |
| The calibration set was made at another revision than the dataset copy (step 9) | `the dataset copy <DIR> is at the revision <a>, and the calibration set <NAME> was made at the revision <b>` | `judge make: refused`, exit code 2 |

`judge check` and `judge report` read the dataset copy as step 8 does and end as `not carried out` with the same reason as step 8 when it is at another revision than the run.

**What exit code 0 says.** `judge make: done`, exit code 0, says that the judging was made and its record passed its check and entered the run's directory; it does not say that the judging is complete. A judging in which an item or an answered question ended as `error`, `timeout` or `call_limit`, without a stop at the budget, also ends with `done` and exit code 0, and its line `judging complete: no` says that it is incomplete (FR-015, FR-027: the verdicts and exit codes are those of specs 1 to 3, and `stopped`, exit code 3, is kept for the stop at the budget). Whoever reads the outcome, a person or the workflow, reads `judging complete:` as well as the exit code (contracts/workflow.md, "What the workflow reads").

A failure about the whole judging (rejected key, unknown model, exhausted quota): the output ends with the three lines `spent_usd:`, `reason:` with the `reason` of the failure as it stands (`the provider …`; with the stand-in's `fails: "for the whole judging"`, `the stand-in prescribes a failure of the whole judging`), and `judge make: not carried out`, exit code 2, no record; `judgings.writing` is removed; the requests the stand-in received stay in `data/stand-in-requests/`. A record that fails its check: `record check: failed`, its `difference:` lines, `reason: the record did not pass the judging check; it is kept in data/rejected-judgings/<run id>/<judging id>`, `judge make: not carried out`.

## `judge check`

```sh
python -m wixqa_rag judge check --run ID [--judging ID] [--calibration-dir DIR] [--data-dir DIR] [--sets-dir DIR] [--runs-dir DIR]
```

Examines every judging of the run, or the one named (data-model.md, "The check of a judging").

```text
run: 20261101T100000Z-example-a
judgings: 1
judging 20261201T093000Z-harness: complete
judge check: passed
```

AC-007, one line per defective judging:

```text
run: 20261101T100000Z-example-a
judgings: 4
difference: 20261201T100000Z-answer-hash: hxa-002: answer_sha256 differs from the run's entry
difference: 20261201T100100Z-missing-entry: hxb-003: the question is answered in the run and has no entry
difference: 20261201T100200Z-cost: hxa-001: cost_usd is 0.00144001, and its tokens and prices give 0.00144000
difference: 20261201T100300Z-item-hash: hxa-003/correct/known-bad: answer_sha256 differs from the calibration set's
judge check: failed
```

A run with no judging: `judgings: 0`, `judge check: passed`.

## `judge report`

```sh
python -m wixqa_rag judge report --run ID --judging ID [--threshold FILE|none] [--per-item] [--calibration-dir DIR] [--data-dir DIR] [--sets-dir DIR] [--runs-dir DIR]
```

Checks the judging first; a judging that fails its check is refused (`reason: the judging did not pass its check`, `judge report: refused`). Without `--threshold`, reads `evals/calibration/threshold.json`, and prints `calibration threshold: none` when it does not exist. `--threshold none` stands for no threshold, whatever the repository holds.

Output of AC-010:

```text
run: 20261101T100000Z-example-a
judging: 20261201T093000Z-harness
calibration set: example
judge config: harness
judge model: stand-in-judge
items: 16, judged 16, error 0, timeout 0, call_limit 0, not_judged 0
questions: 8, judged 4, not_answered 4, error 0, timeout 0, call_limit 0, not_judged 0
judging complete: yes
cost of judging the answers: 0.00576000 total, 0.00072000 per question
cost of judging the calibration set: 0.00608000 total, 0.00038000 per item
correct, all items: TPR 1.0000 (4 of 4), TNR 0.7500 (3 of 4)
correct, single-article items: TPR 1.0000 (2 of 2), TNR 0.5000 (1 of 2)
correct, multi-article items: TPR 1.0000 (2 of 2), TNR 1.0000 (2 of 2)
correct, kind gold: 4 of 4 decided as known
correct, kind step_removed: 0 of 0 decided as known
correct, kind fact_changed: 1 of 2 decided as known
correct, kind other_answer: 2 of 2 decided as known
grounded, all items: TPR 0.7500 (3 of 4), TNR 1.0000 (4 of 4)
grounded, single-article items: TPR 0.5000 (1 of 2), TNR 1.0000 (2 of 2)
grounded, multi-article items: TPR 1.0000 (2 of 2), TNR 1.0000 (2 of 2)
grounded, kind gold_with_articles: 3 of 4 decided as known
grounded, kind statement_added: 2 of 2 decided as known
grounded, kind other_context: 2 of 2 decided as known
calibration note: the errors in the calibration set are made on purpose and are easier to find than the errors of real answers, so TPR and TNR are likely higher than on real answers
calibration threshold: none
correct: withheld: no calibration threshold is set
grounded: withheld: no calibration threshold is set
judge report: done
```

- A rate with a zero denominator: `TPR undefined (0 of 0)`; a figure with a zero denominator: `0 of 0 (undefined)`; a criterion whose TPR or TNR over all items is undefined: `<criterion>: withheld: TPR is undefined` or `TNR is undefined` (data-model.md, "Withholding").
- A rate, a figure and a threshold are printed with four places after the point, rounded half to even from the exact fraction (`judgereport.ratio`; 1 of 32 is `0.0312`).

With `--threshold tests/data/calibration/threshold-050.json` (AC-011), the lines from `calibration threshold:` on:

```text
calibration threshold: TPR 0.5000, TNR 0.5000
correct, all questions: 3 of 8 (0.3750)
correct, single-article questions: 2 of 4 (0.5000)
correct, multi-article questions: 1 of 4 (0.2500)
grounded, all questions: 3 of 4 (0.7500)
grounded, single-article questions: 2 of 2 (1.0000)
grounded, multi-article questions: 1 of 2 (0.5000)
judge report: done
```

*(Changed on 2026-12-03 by spec 010, `specs/010-baseline-k10-judged`, FR-016 and amendment C: after `correct, multi-article questions: 1 of 4 (0.2500)` the report prints the line `correct, no_answer of the run: 1 of 8 questions`, the count of `no_answer` of the run next to the figure of *correct*; it is printed only when the three lines of *correct* are. The list above is kept as it was written.)*

The calibration note stands before `calibration threshold:` in every report. With `threshold-080.json` (AC-012):

```text
calibration threshold: TPR 0.8000, TNR 0.8000
correct: withheld: TNR 0.7500 is below 0.8000
grounded: withheld: TPR 0.7500 is below 0.8000
judge report: done
```

An incomplete judging (AC-008): the lines up to `judging complete: no` and the cost lines, then no rate, and the note and the threshold line as in every report (FR-025; User Story 3, "Every report carries the note"):

```text
calibration note: the errors in the calibration set are made on purpose and are easier to find than the errors of real answers, so TPR and TNR are likely higher than on real answers
calibration threshold: none
correct: withheld: the judging is incomplete
grounded: withheld: the judging is incomplete
judge report: done
```

`--per-item` (AC-013) adds, after the lines of the kinds of the second criterion and before the note, one line per item whose verdict differs from its known label, in the order of the set:

```text
item differs: hxa-002/correct/known-bad, kind fact_changed, question hxa-002, known label bad, verdict accept, reason: <the reason of the reply>
item differs: hxb-002/grounded/known-good, kind gold_with_articles, question hxb-002, known label good, verdict reject, reason: <the reason of the reply>
```

`run report` of spec 2 is unchanged and prints no number of a judging (FR-026).

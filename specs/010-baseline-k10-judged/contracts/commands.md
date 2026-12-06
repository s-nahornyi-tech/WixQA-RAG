# Contract: the commands of this feature

No new command. The feature types the commands of specs 002, 003 and 009 as they are, with one addition to `judge report`. Exit codes and verdict lines are those of specs 1 to 3 and 9.

## Commands typed, and where

| Check | Command | Where | Spends |
|---|---|---|---|
| AC-002 | `python -m wixqa_rag run make --config evals/configs/baseline-002.json --set golden-001 --name baseline-k10` | job "make a run", label `run:baseline-k10`, once | at most 1.00 US dollar |
| AC-003 | `run check`, `run check --run "$N"`, `run report --run "$N"` | workspace, `checks` (after T035) | nothing |
| AC-004 | `run compare --first 20261130T004700Z-exp-k10 --second "$N"` | workspace, `checks` (after T035) | nothing |
| AC-009 | `judge make --run "$N" --calibration-set "$C" --judge-config evals/judges/judge-001.json --name judge-001`, then `judge check --run "$N"` | job "make a run", label `run:judge-001`, once | at most 2.00 US dollars |
| AC-010 | `judge report --run "$N" --judging "$(ls evals/runs/"$N"/judgings)"` | workspace with the pinned dataset copy, `acceptance:full` (after T035) | nothing |
| AC-011 | `judge check --run 20261129T223523Z-baseline` | the same | nothing |

`N` and `C` are read from `PROJECT.md` as the spec's "Acceptance Checks" write. Before the owner's acceptance, `N` names the former baseline, so AC-003, AC-004, AC-009 and AC-010 can only pass after T029.

## The addition to `judge report` (FR-016)

After the three figure lines of *correct*:

```
correct, all questions: <a> of <d> (<share>)
correct, single-article questions: <a> of <d> (<share>)
correct, multi-article questions: <a> of <d> (<share>)
correct, no_answer of the run: <n> of <d> questions
```

- `<n>` is the number of entries of the run's `results.jsonl` whose `status` is `no_answer`; `<d>` is the number of questions of the run's question set, the denominator of `correct, all questions`.
- The line is printed exactly when the three lines of *correct* are printed. When *correct* is withheld (`correct: withheld: …`), it is not printed.
- Every other line of the output, and its order, is as before. `judge make` and `judge check` do not change. *(Changed on 2026-12-06, issue #38: `judge make` has a new option, `--other-than-baseline`, and two new steps J1 and J2 in the registry of the study; see specs/009-judge-and-calibration/contracts/cli.md, "`judge make`". Typed again today, the command of AC-009 ends `judge make: refused` at J2, because the run it names already has a complete judging with `judge-001`.)*
- This amends spec 009's contracts/cli.md, "`judge report`", the lines from `calibration threshold:` on with `threshold-050.json` (AC-011): after `correct, multi-article questions: 1 of 4 (0.2500)` comes `correct, no_answer of the run: 1 of 8 questions`. Approved by the owner on 2026-12-03 as amendment C of spec.md; that file of spec 009 carries a note of the change, the old text kept, and its test `tests/acceptance/test_s9_ac_011_judge_report_threshold_050.py::test_ac_011_the_lines_from_the_threshold_on_are_those_of_the_contract` gains the line (tasks.md, T019a).

Example with the example data of spec 009: the run `20261101T100000Z-example-a` of `tests/data/runs/` has eight entries, of which 4 `answered`, 1 `no_answer`, 1 `error`, 1 `timeout` and 1 `call_limit` (read on 2026-12-02). Its line is `correct, no_answer of the run: 1 of 8 questions`: the entries with `error`, `timeout` or `call_limit` are not counted, although they too have no answer to judge.

## Reading whether the lists are the same (FR-018)

A read of two records that writes nothing (quickstart.md, step 6). It prints the number of questions whose generation lists differ between `20261130T004700Z-exp-k10` and the new run, then their identifiers, one per line. It is not a command of the package.

## Signatures fixed by the tests

Recorded on 2026-12-03 from the docstrings of the committed tests (commit `9de7b84`). Neither the spec nor data-model.md fixed these readings; the texts of T029 and T034 are written so that they hold.

| Where | Read by | What is fixed |
|---|---|---|
| `evals/README.md`, section `## Baselines` | `tests/acceptance/test_s10_ac_004_compare_with_exp_k10.py` (T007), `tests/acceptance/test_s10_ac_012_texts_equal_reports.py` (T014) | The section is every line after the heading `## Baselines` and before the next heading of level 2 or higher. Markdown emphasis and backticks are dropped and white space is made single before reading. Every number is written as the report prints it (`answered 178`, `141 of 200`, `0.7525`, `0.06530682`, `1.0000 (100 of 100)`, `120 of 200 (0.6000)`; the numbers here show the form only), in a table or a sentence, and is not found as part of a longer number. A count of `run compare` stands as its word (`compared`, `left out`, `gained`, `lost`, any letter case) followed, after at most three characters that are not digits, by the count; each identifier stands as `run compare` prints it. The count of questions whose generation lists differ (quickstart.md, step 6) stands on a line that holds the word `differ` (`differ`, `differs`, `different`), and each such question's identifier stands in the section. For a withheld criterion, the words after `withheld: ` stand as the report prints them |
| The calibration note in the texts | T014 | The words of the note (spec 009, FR-012, without `calibration note: `) stand in every subsection of level 3 of `## Baselines` that holds TPR, TNR or a figure, or in the section itself when it has no subsection; and on every line of `PROJECT.md` that names the new run or its judging together with `TPR` or `TNR` |
| `PROJECT.md`, P4 | T014 | The line "Cost of the former baseline run" and, in the list under `### Decided`, the cost of the new run and the cost of its judging, as the reports print them |
| `PROJECT.md`, the two lines of the replacement | `tests/acceptance/test_s10_ac_005_baseline_lines.py` (T008) | Both stand under `### Decided`, before `### Open`. The line `- Former baseline run:` comes directly after the line `- Baseline run:` (the next line, no line between), and its day `replaced on` equals the day `accepted by the owner on` of the line `- Baseline run:` |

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
- Every other line of the output, and its order, is as before. `judge make` and `judge check` do not change.

Example with the example data of spec 009: the run `20261101T100000Z-example-a` of `tests/data/runs/` has eight entries, of which 4 `answered`, 1 `no_answer`, 1 `error`, 1 `timeout` and 1 `call_limit` (read on 2026-12-02). Its line is `correct, no_answer of the run: 1 of 8 questions`: the entries with `error`, `timeout` or `call_limit` are not counted, although they too have no answer to judge.

## Reading whether the lists are the same (FR-018)

A read of two records that writes nothing (quickstart.md, step 6). It prints the number of questions whose generation lists differ between `20261130T004700Z-exp-k10` and the new run, then their identifiers, one per line. It is not a command of the package.

# Contract: command line

**Feature**: `003-end-to-end-skeleton` | **Date**: 2026-11-29 | **Plan**: [../plan.md](../plan.md)

The command `run make`, the option `--stand-in` of `index build`, and what this feature adds to the output of `run report`, `run check` and `run compare`. The acceptance checks of the spec are written against this contract. The numbers in the example outputs are those of the example data in [../data-model.md](../data-model.md); they are illustrations, not results.

## General rules

The general rules of spec 1's [contracts/cli.md](../../001-corpus-and-audit/contracts/cli.md) and of spec 2's [contracts/cli.md](../../002-evaluation-harness/contracts/cli.md) hold without change: where a command is typed, result lines of the form `name: value` on standard output, progress on standard error, the verdict line last, a `reason:` line before `refused`, `stopped` and `not carried out`, and the rule for wrong arguments.

**Exit codes.**

| Code | Meaning | Commands |
|---|---|---|
| 0 | The command did its work, or the check passed | All |
| 1 | A check ran to the end and found a difference | The checks and the audit |
| 2 | The command was refused or not carried out; nothing was recorded | All |
| 3 | The run stopped at its budget; the record of an incomplete run was written | `run make` only |

A program that reads only the exit code of `run make` knows: 0, a record of a complete run exists; 3, a record of an incomplete run exists; 2, no record exists (FR-029).

**Settings.**

| Variable | Read by `run make` |
|---|---|
| `DATABASE_URL` | Always |
| `OPENAI_API_KEY` | Unless `--stand-in` is given |

No value of a setting is printed or recorded (FR-030).

**Verdict lines.**

| Command | Exit code 0 | Exit code 3 | Exit code 2 |
|---|---|---|---|
| `run make` | `run make: done` | `run make: stopped` | `run make: refused` or `run make: not carried out` |

The verdict lines and the names of the result lines in this file are fixed. The wording after `reason:` is fixed as far as [../data-model.md](../data-model.md), "The steps before a run", states it; a line always names the file, the field, the setting, the index, the model, the run or the budget concerned.

**Numbers in the output.** A cost, a budget and a bound: eight digits after the decimal point. Counts: whole numbers. In the reason lines of steps 1 and 2 the budget stands as it was typed, and the limit as `1.00`: `reason: the budget 1.5 is above the limit 1.00`.

## `run make`

```sh
python -m wixqa_rag run make --config FILE --set V --name NAME [--budget-usd X] [--stand-in DIR] [--data-dir DIR] [--sets-dir DIR] [--runs-dir DIR]
```

Makes one run of the pipeline on the question set `V` and writes its record (FR-001 to FR-021, FR-025 to FR-031).

| Option | Meaning |
|---|---|
| `--config FILE` | The pipeline config; required |
| `--set V` | The version of the question set; required |
| `--name NAME` | The name in the run identifier: lower-case letters, digits and single hyphens, at most 40 characters; required |
| `--budget-usd X` | The budget in US dollars; without it 1.00 |
| `--stand-in DIR` | A stand-in directory in place of both providers |
| `--data-dir DIR`, `--sets-dir DIR`, `--runs-dir DIR` | As in spec 2 |

An unknown option, a missing required option and a value that is missing are wrong arguments in the sense of spec 1's rule 7. A name of the wrong form and a budget that is not a number above 0 are step 1.

**Added on 2026-11-30 by spec 004** (`specs/004-exp-more-passages`, FR-002 to FR-006): the option `--baseline ID`, which makes the run an experiment run on the run `ID`, with a step 10a between steps 10 and 11 and two result lines after `audit outcome:`. Without the option nothing in this contract changes. The option is fixed in spec 004's [contracts/cli.md](../../004-exp-more-passages/contracts/cli.md).

The command works in the order of the eleven steps of [../data-model.md](../data-model.md), "The steps before a run", and ends at the first that does not hold. Then:

12. The bounds are computed and printed.
13. The questions are asked in the order of the set. Before each, the budget is compared (data-model.md, "The budget of a run").
14. The record is written next to the runs directory, checked, and moved into it.
15. The result lines and the verdict are printed.

Progress goes to standard error: one line per question, `<n> of <N>: <question> <status>`, where `<question>` is the identifier of the question, as in `4 of 8: hxa-004 no_answer`.

Output of a complete run, the command of AC-002. The bounds and what was spent follow from the bytes of the example texts ([../data-model.md](../data-model.md), "What the run on the example gives"):

```text
run: 20261201T093000Z-harness
config: harness
stand-ins: tests/data/stand-in
question set: harness (golden)
questions: 8
index: harness
audit outcome: passed
bound of an embedding call: 0.00012800
bound of a generation call: 0.00255600
bound of a question: 0.00779600
status, all questions: 8 questions, answered 4, no_answer 1, error 1, timeout 1, call_limit 1
questions asked: 8
questions not asked: 0
answers cut off: 0
calls counted at their bound: 5
calls above their bound: 0
replies off price: 0
budget_usd: 1.00000000
spent_usd: 0.01903200
record: data/runs/20261201T093000Z-harness
record check: passed
run make: done
```

- For a held-out set, the line `held-out set: its questions are not used to choose a setting` follows `question set:` (FR-017).
- With `--stand-in`, the line `stand-ins: <DIR>` follows `config:`, as above; without it the output has no such line.
- `replies off price` is the number of replies of the generation model that report another service tier than the config's, or cached tokens, or cache-write tokens (research.md, section 4).

Output of a run that stopped at its budget, the command of AC-017. The `status,` line has its sixth count, as in the report of an incomplete run:

```text
run: 20261201T093000Z-budget
config: harness-budget
stand-ins: tests/data/stand-in
question set: harness (golden)
questions: 8
index: harness
audit outcome: passed
bound of an embedding call: 0.00000000
bound of a generation call: 0.00300000
bound of a question: 0.00900000
status, all questions: 8 questions, answered 3, no_answer 0, error 0, timeout 0, call_limit 0, not_asked 5
questions asked: 3
questions not asked: 5
answers cut off: 0
calls counted at their bound: 0
calls above their bound: 0
replies off price: 0
budget_usd: 0.01200000
spent_usd: 0.00400000
record: data/runs-budget/20261201T093000Z-budget
record check: passed
reason: the run stopped at its budget of 0.01200000 before hxa-004: 0.00400000 spent, and one question can cost 0.00900000
run make: stopped
```

When the audit of step 9 failed, its three lists are printed before the reason, each as `index audit` prints it: the line with the count, then every id or pair on a line of its own, indented by two spaces. `audit outcome: failed` follows, in place of the audit's own verdict line. Between `index:` and the reason no other line is printed: the other lines of `index audit` (`dataset:`, `revision:`, `articles in corpus:`, `articles in index:`, `questions without article ids:`, `audit result:`) are left out.

```text
run: 20261201T093000Z-one-more
config: harness
stand-ins: tests/data/stand-in
question set: harness (golden)
questions: 8
index: harness
missing from index: 1
  hx-007
not in corpus: 0
unknown question references: 0
audit outcome: failed
reason: the audit of the index harness failed
run make: not carried out
```

| Situation | Lines before the verdict | Verdict | Exit code |
|---|---|---|---|
| Every question was asked, and the record passed its check | as above | `run make: done` | 0 |
| The run stopped at its budget, and the record passed its check | as above, with the `reason:` line | `run make: stopped` | 3 |
| A step that refuses (2, 4, 6, 7, 10, 11) does not hold | the lines printed so far, then the `reason:` line of the step | `run make: refused` | 2 |
| Another step (1, 3, 5, 8, 9) does not hold | the lines printed so far, then the `reason:` line or lines | `run make: not carried out` | 2 |
| The stand-in directory cannot be read | `reason: the stand-in directory <DIR> cannot be read: …` | `run make: not carried out` | 2 |
| A failure about the run: the provider rejects the key, does not know the model, or reports an exhausted quota | `spent_usd: …`, then `reason: the provider …` | `run make: not carried out` | 2 |
| The record does not pass the run check | `record check: failed`, every `difference:` line of the check, `reason: the record did not pass the run check; it is kept in data/rejected-runs/<run id>` | `run make: not carried out` | 2 |
| Any other error | `reason: …` | `run make: not carried out` | 2 |

For a failure about the run, the `reason:` line carries the `reason` of the failure as it stands, and the output ends with the three lines `spent_usd:`, `reason:` and the verdict.

The lines `run:` and `config:` are printed once steps 1 to 4 hold; `question set:` and `questions:` once step 8 holds; `index:` with step 9. A request that ends at step 1 to 3 prints its reason and the verdict only.

After exit code 2 the runs directory holds what it held before. After exit codes 0 and 3 it holds one more directory, named by the run identifier, with three files.

## `index build`: the option `--stand-in`

Fixed in spec 1's [contracts/cli.md](../../001-corpus-and-audit/contracts/cli.md), which is edited for this feature. In short: `index build --index ID --data-dir DIR --stand-in STAND_IN_DIR` embeds with the stand-in, reads no provider key and spends nothing; without `--data-dir` it is refused with `reason: stand-ins are not used with the pinned dataset`. A stand-in directory that cannot be read ends the build as not carried out, with one `reason:` line that names the directory.

Output of the first build of AC-001:

```text
index: harness
dataset: harness
revision: none
embedding model: stand-in-embedding
splitting rule: line-pack-v1 (max_chars=2000)
articles: 6
passages: 6
articles without passages: 0
tokens embedded: 300
cost_usd: 0.00030000
build record: data/indexes/harness/build.json
index build: done
```

## `run report`, `run check`, `run compare`: what an incomplete run adds

Fixed in spec 2's [contracts/cli.md](../../002-evaluation-harness/contracts/cli.md), which is edited for this feature. For a complete run nothing changes. For an incomplete run:

| Command | Addition |
|---|---|
| `run report` | The line `incomplete run: <m> of <n> questions asked` after `questions:`; `, not_asked <k>` at the end of each `status,` line; `<m> questions asked` in place of `<n> questions` in the cost and latency lines |
| `run check --run` | The line `incomplete run: <m> of <n> questions asked` after `questions:` |
| `run check` of the registry | The line `incomplete runs: <n>` after `runs on held-out sets:`, when the registry holds one |
| `run compare` | `reason: <ID> is an incomplete run: <m> of <n> questions asked` and `run compare: refused`, exit code 2 |

The report of the run of AC-021, in the lines that the check reads:

```text
incomplete run: 3 of 8 questions asked
status, all questions: 8 questions, answered 3, no_answer 0, error 0, timeout 0, call_limit 0, not_asked 5
status, single-article: 4 questions, answered 2, no_answer 0, error 0, timeout 0, call_limit 0, not_asked 2
status, multi-article: 4 questions, answered 1, no_answer 0, error 0, timeout 0, call_limit 0, not_asked 3
generation list, all questions: 3 questions, mean share_found 0.6667, all_found 2 of 3 (0.6667)
retrieval misses: 1
  hxa-002
cost_usd answering, all questions: 3 questions asked, total 0.00400000, per question 0.00133333
```

## The checks of the spec and this contract

| Checks | Command | What this contract fixes for them |
|---|---|---|
| AC-001, AC-015 | `index build --stand-in` | The output above; the refusal without `--data-dir` |
| AC-002, AC-010 | `run make` | The result lines of a complete run; the line of a held-out set |
| AC-003 to AC-009 | `run make`, then `run check`, `run report`, `run compare` | The record that the run leaves; the reports are those of spec 2 |
| AC-011 to AC-014, AC-016, AC-019, AC-020 | `run make` | The steps 9, 9, 10, 2, 5, 2 and 11, with their reasons and verdicts |
| AC-017, AC-018, AC-021 | `run make` with a budget | The output of a stopped run, exit code 3, and the report of an incomplete run |
| AC-022, AC-023 | `index audit`, `run make` | The reason `the vector store did not answer within 10 seconds`; `run make` prints it inside the reason of step 9: `the audit of the index harness was not carried out: the vector store did not answer within 10 seconds` |
| AC-024 to AC-031 | `run check`, `run compare` | The differences 17 to 20 and the refusal, in spec 2's contract |
| AC-032 to AC-034 | `run make`, `run check`, `run report` | The same lines, with the real providers and data. AC-034 reads the run identifier from the record of the baseline in `PROJECT.md` ([records.md](records.md), "Record of the baseline") and passes it to `run check --run` and `run report --run` |

# Contract: command line

**Feature**: `004-exp-more-passages` | **Date**: 2026-11-30 | **Plan**: [../plan.md](../plan.md)

What this feature adds to `run make` of spec 3's [contracts/cli.md](../../003-end-to-end-skeleton/contracts/cli.md). Every other rule of that contract holds unchanged: the exit codes 0, 2 and 3, the verdict lines, the order of the steps, the result lines of a run that names no baseline. No other command changes.

## `run make --baseline ID`

```sh
python -m wixqa_rag run make --config FILE --set V --name NAME [--baseline ID] [--budget-usd X] [--stand-in DIR] [--data-dir DIR] [--sets-dir DIR] [--runs-dir DIR]
```

| Option | Meaning |
|---|---|
| `--baseline ID` | The identifier of the baseline run, a run of the runs directory of this run (`--runs-dir`, or `evals/runs`). With it the run is an experiment run |

Without `--baseline` the command is exactly that of spec 3 (FR-006). With it, step 10a of [../data-model.md](../data-model.md) runs after step 10; a reason of step 10a ends the command with `run make: refused` and exit code 2, after every reason line of the step.

Output of the experiment run of AC-001, the lines up to the bounds (the identifiers are illustrations):

```text
run: 20261201T093005Z-k4
config: harness-k4
stand-ins: tests/data/stand-in
question set: harness (golden)
questions: 8
index: harness
audit outcome: passed
baseline: 20261201T093000Z-base
changed parameter: retrieval.top_k, 3 -> 4
bound of an embedding call: …
```

The rest is as for a run without a baseline: the bounds, which at k = 4 allow for one more passage, then the status lines, the budget, the record and the verdict.

A refusal, the command of AC-003:

```text
run: 20261201T093010Z-two
config: harness-k4-two-changes
stand-ins: tests/data/stand-in
question set: harness (golden)
questions: 8
index: harness
audit outcome: passed
reason: the config differs from the baseline 20261201T093000Z-base in 2 parameters: generation.max_output_tokens, retrieval.top_k; an experiment run differs in exactly one
run make: refused
```

The reason lines of step 10a are fixed in [../data-model.md](../data-model.md). The values after `changed parameter:` are written as JSON with `json.dumps`: `5`, `true`, `"wixqa-002"`.

## Commands for reading the result

No new command. The result of the two runs is read with:

```sh
python -m wixqa_rag run check --run ID
python -m wixqa_rag run compare --first 20261129T223523Z-baseline --second ID
python -m wixqa_rag run report --run ID [--per-question]
```

as spec 2's [contracts/cli.md](../../002-evaluation-harness/contracts/cli.md) fixes them.

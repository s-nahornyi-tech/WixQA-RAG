# Contract: command line

**Feature**: `008-exp-combination` | **Date**: 2026-11-30 | **Plan**: [../plan.md](../plan.md)

What this feature changes in `run make` and `run check` of spec 2's [contracts/cli.md](../../002-evaluation-harness/contracts/cli.md), spec 3's [contracts/cli.md](../../003-end-to-end-skeleton/contracts/cli.md), spec 004's [contracts/cli.md](../../004-exp-more-passages/contracts/cli.md), spec 006's [contracts/cli.md](../../006-exp-hybrid-search/contracts/cli.md) and spec 007's [contracts/cli.md](../../007-exp-reranker/contracts/cli.md). No option and no command is added. Every other rule of those contracts holds unchanged: the exit codes, the verdict lines, the order of the steps, and every line of a run that names no baseline or whose config differs from the baseline's in exactly one parameter.

## `run make --baseline ID` with two or more changed parameters

```sh
python -m wixqa_rag run make --config FILE --set V --name NAME [--baseline ID] [--models-dir DIR] [--budget-usd X] [--stand-in DIR] [--data-dir DIR] [--sets-dir DIR] [--runs-dir DIR]
```

| Option | Meaning |
|---|---|
| `--baseline ID` | The identifier of the baseline run, a run of the runs directory of this run (`--runs-dir`, or `evals/runs`). With it the run is an experiment run when its config differs from the baseline's in one parameter, and a combination run when it differs in two or more, each with exactly one measuring run in that runs directory ([../data-model.md](../data-model.md), "Step 10a, row g"). The help text says so |

Output of the combination run of AC-001, the lines up to the bounds (the identifiers are illustrations):

```text
run: 20261201T093030Z-comb
config: harness-combination
stand-ins: tests/data/stand-in
question set: harness (golden)
questions: 8
index: harness-titled
audit outcome: passed
keyword side: hybrid-rrf-v1, 6 passages, configuration english
baseline: 20261201T093000Z-base
combination: 4 parameters
changed parameter: index, "harness" -> "harness-titled", measured by 20261201T093010Z-titled
changed parameter: reranking.enabled, false -> "stand-in-rerank-n6", measured by 20261201T093020Z-rerank
changed parameter: retrieval.method, null -> "hybrid-rrf-v1", measured by 20261201T093015Z-hybrid
changed parameter: retrieval.top_k, 3 -> 4, measured by 20261201T093005Z-k4
reranking: stand-in-rerank-n6, 6 candidates, first 4 to generation
bound of an embedding call: …
```

The rest is as for any run: the bounds, the status lines, the budget, the record, `record check: passed` and the verdict. The values are written as JSON with `json.dumps`, as spec 004 writes them; a parameter absent from the baseline's config is written `null`.

### The refusals of AC-005

The run `early`, before any experiment run exists (one reason line, spec 004's, word for word):

```text
reason: the config differs from the baseline 20261201T093000Z-base in 4 parameters: index, reranking.enabled, retrieval.method, retrieval.top_k; an experiment run differs in exactly one
run make: refused
```

The run `unmeasured`, after the four experiment runs:

```text
reason: the config differs from the baseline 20261201T093000Z-base in 5 parameters: generation.max_output_tokens, index, reranking.enabled, retrieval.method, retrieval.top_k; an experiment run differs in exactly one
reason: no experiment run on the baseline 20261201T093000Z-base measured generation.max_output_tokens with these values: 300 -> 200
run make: refused
```

The run `twice`, after a second run of `harness-k4.json`:

```text
reason: the config differs from the baseline 20261201T093000Z-base in 4 parameters: index, reranking.enabled, retrieval.method, retrieval.top_k; an experiment run differs in exactly one
reason: more than one experiment run on the baseline 20261201T093000Z-base measured retrieval.top_k with these values: 3 -> 4; the runs are 20261201T093005Z-k4, 20261201T093040Z-k4b
run make: refused
```

A refused run prints no line `status,`, `baseline:`, `combination:` or `changed parameter:`, and writes nothing.

The two lines of a changed parameter that does not have exactly one measuring run:

| The parameter has | Line |
|---|---|
| No measuring run | `no experiment run on the baseline <ID> measured <path> with these values: <baseline value as JSON> -> <value as JSON>` |
| Two or more | `more than one experiment run on the baseline <ID> measured <path> with these values: <baseline value as JSON> -> <value as JSON>; the runs are <run id>, <run id>, …`, the identifiers sorted |

The order of the reason lines of one refusal (research.md, section 13, points 2 and 3):

1. The lines of rows a to f of spec 004's step 10a that do not hold, in the order of its table, each as spec 004 words it.
2. Row g's line of spec 004, word for word, when the config differs from the baseline's in two or more parameters and row g does not hold.
3. When at least one changed parameter has a measuring run, the line of the table above for each changed parameter that does not have exactly one, in the order of the dotted paths; a parameter without one and a parameter with two or more each stand in their place in that order.

Row g, and with it the lookup of the measuring runs, is examined whenever spec 004 examines it ("as e": the baseline exists and its config can be read), so the lines of points 2 and 3 are printed also when rows a to f give lines; when the baseline's config cannot be read, neither is examined, as in spec 004. When rows a to f give lines and every changed parameter has exactly one measuring run, row g holds and gives no line: the refusal has the lines of point 1 only. In f and g, the parameters are counted as spec 004 counts them (without the leaves under `question_set` when e does not hold). For example, a config that changes `generation.max_output_tokens` and `retrieval.top_k` of the baseline's and names a held-out set, with no measuring run of the first and one of the second, prints the line of row d, the line of row e, row g's line, then the line of `generation.max_output_tokens`, then `run make: refused`.

## A config with the method and a reranking recipe

Such a config is sound (FR-008): no line `reason: retrieval.method and reranking.enabled together are not defined by any spec yet` is printed by any command. A run of it prints `keyword side:` (spec 006) and `reranking:` (spec 007) as each spec fixes them; `reranking: <recipe>, <N> candidates, first <k> to generation`. Output of the run `cut` of AC-004, which names no baseline (no line `baseline:`, `combination:` or `changed parameter:`):

```text
index: harness
audit outcome: passed
keyword side: hybrid-rrf-v1, 6 passages, configuration english
reranking: stand-in-rerank-n2, 2 candidates, first 2 to generation
```

## `run check`

### One run

`run check --run ID` of a combination run prints, after `question set:` and `questions:`, where it prints `baseline:` for an experiment run:

```text
baseline: <the baseline's run id>
combination: <n> parameters
```

`<n>` is the number of items of `config.combination.changes` when it is a list; when it is not, the line `combination:` is left out and difference 22 names the form. Every other line, and the output for every run that is not a combination run, is as before.

### The lines of difference 22

Each is printed as `difference: <text>` by `run check --run`, and as `difference: <run id>: <text>` by the check of the registry, as every difference is.

| Case | Text |
|---|---|
| The entry is not an object | `run.json: config.combination is not an object with baseline and changes` |
| A field of the entry is missing | `run.json lacks the field config.combination.<field>`, for `baseline` and for `changes`, one line each |
| `changes` is not a list | `run.json: config.combination.changes is not a list` |
| An item is not an object | `run.json: config.combination.changes[<i>] is not an object with parameter, baseline_value, value and experiment_run` |
| A field of an item is missing | `run.json lacks the field config.combination.changes[<i>].<field>`, one line for each of `parameter`, `baseline_value`, `value` and `experiment_run` that the item lacks; an item that is an object is never reported with the line of the row above |
| A further field | `run.json: config.combination has the field <field>, which is not a field of a combination`; the same with `changes[<i>]` |
| A text is not a text | `run.json: config.combination.<path> is not a text`, `<path>` being `baseline`, `changes[<i>].parameter` or `changes[<i>].experiment_run` |
| Fewer than two | `the combination names <n> parameters; a combination run changes at least two`, with `parameter` in place of `parameters` when `<n>` is 1: `the combination names 1 parameter; a combination run changes at least two` |
| Order or repetition | `the combination names its parameters out of the order of their dotted paths`; `the combination names <path> more than once` |
| An experiment entry | `a combination run has an experiment entry` |
| Not golden | `the run is a combination run on the <role> set <V>; a combination run is made on a golden set` |
| The baseline | `the baseline <ID> is the run itself`; `the baseline <ID> does not exist in <runs directory>`; `the baseline <ID> does not pass its own check`; `the baseline <ID> is an incomplete run: <m> of <n> questions asked`; `the baseline <ID> is on the question set <W>, the run is on <V>`; `the baseline <ID> is on another record of the question set <V>` (the lines of differences 13, 14 and 20) |
| A parameter not named | `the config differs from the baseline <ID> in <path>, a parameter that the combination does not name` |
| A named parameter that does not differ | `the config does not differ from the baseline <ID> in <path>` |
| A value | `the combination records the baseline_value <v> for <path>, the config of the baseline <ID> has <w>`; `the combination records the value <v> for <path>, the config has <w>` |
| The measuring run | `the experiment run <run> of <path> does not exist in <runs directory>`; `the experiment run <run> of <path> does not pass its check`; `the experiment run <run> of <path> is an incomplete run: <m> of <n> questions asked`; `<run> is not an experiment run that measured <path> from <v> to <w> on the baseline <ID>` |

`<i>` is the place of the item in `changes`, counted from 0. Values are written as JSON, as in the lines of difference 16. The two edited copies of AC-006 give, among others, `<base> is not an experiment run that measured retrieval.top_k from 3 to 4 on the baseline <base>` and `the config differs from the baseline <base> in index, a parameter that the combination does not name`.

## The paid run, AC-009

Typed once by the workflow job of the label `run:exp-combination` (contracts of spec 004 and spec 007, `workflow.md`, unchanged):

```sh
python -m wixqa_rag run make --config evals/configs/exp-combination.json --set golden-001 --name exp-combination --baseline 20261129T223523Z-baseline
```

The lines that AC-009 reads, in this order, among the others:

```text
question set: golden-001 (golden)
questions: 200
index: wixqa-002
audit outcome: passed
keyword side: hybrid-rrf-v1, 11656 passages, configuration english
baseline: 20261129T223523Z-baseline
combination: 4 parameters
changed parameter: index, "wixqa-001" -> "wixqa-002", measured by 20261130T085525Z-exp-title
changed parameter: reranking.enabled, false -> "ce-minilm-l6-n50", measured by 20261130T080441Z-exp-rerank-n50
changed parameter: retrieval.method, null -> "hybrid-rrf-v1", measured by 20261130T093313Z-exp-hybrid
changed parameter: retrieval.top_k, 5 -> 10, measured by 20261130T004700Z-exp-k10
reranking: ce-minilm-l6-n50, 50 candidates, first 10 to generation
bound of a question: 0.00889776
status, all questions: 200 questions, …
spent_usd: <not above 1.00000000>
record check: passed
run make: done
```

## Commands for reading the result

No new command. The result is read with:

```sh
python -m wixqa_rag run check
python -m wixqa_rag run check --run ID
python -m wixqa_rag run compare --first 20261129T223523Z-baseline --second ID
python -m wixqa_rag run compare --first 20261130T004700Z-exp-k10 --second ID
python -m wixqa_rag run report --run ID [--per-question]
python -m wixqa_rag run report --run 20261129T223523Z-baseline [--per-question]
```

as spec 2 fixes them. `run report` prints no line of the combination entry.

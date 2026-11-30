# Contract: command line

**Feature**: `007-exp-reranker` | **Date**: 2026-11-30 | **Plan**: [../plan.md](../plan.md)

What this feature adds to the commands of spec 3's [contracts/cli.md](../../003-end-to-end-skeleton/contracts/cli.md) and of spec 004's `contracts/cli.md`. Every other rule of those contracts holds unchanged: the exit codes 0, 1, 2 and 3, the verdict lines, the order of the steps, and every line of a run whose config names no reranker.

## `run make`

```sh
python -m wixqa_rag run make --config FILE --set V --name NAME [--baseline ID] [--models-dir DIR] [--budget-usd X] [--stand-in DIR] [--data-dir DIR] [--sets-dir DIR] [--runs-dir DIR]
```

| Option | Meaning |
|---|---|
| `--models-dir DIR` | Where the files of a recipe are, one directory per recipe: `DIR/<recipe>/<path>`. Default `data/models`. Not read for a stand-in recipe or a config without a recipe |

Steps 4b and 10b of [../data-model.md](../data-model.md) are added. When the config names a recipe, the line `reranking:` is printed when step 10b holds, after `audit outcome:` and, for an experiment run, after `changed parameter:`, before the bounds. This is how the spec's "follows the line `index:`" is read: it comes after that line, not right after it. The recipes are read from `evals/rerankers/` under the current directory, as the registry `evals/runs/` is.

Output of the experiment run of AC-001, the lines up to the bounds (the identifiers are illustrations):

```text
run: 20261201T093005Z-rerank
config: harness-rerank
stand-ins: tests/data/stand-in
question set: harness (golden)
questions: 8
index: harness
audit outcome: passed
baseline: 20261201T093000Z-base
changed parameter: reranking.enabled, false -> "stand-in-rerank-n6"
reranking: stand-in-rerank-n6, 6 candidates, first 3 to generation
bound of an embedding call: …
```

The rest is as for a run without a reranker. The bounds are those of the same config without a recipe: the reranker adds no call.

A refusal at step 4b, the first command of AC-004:

```text
run: 20261201T093010Z-unknown
config: harness-rerank-unknown
stand-ins: tests/data/stand-in
reason: the config tests/data/configs/harness-rerank-unknown.json has a reranking.enabled that names no reranking recipe: no-such-recipe
run make: refused
```

## `rerank fetch`

```sh
python -m wixqa_rag rerank fetch --recipe NAME [--models-dir DIR] [--rerankers-dir DIR]
```

Fetches every file of the recipe `evals/rerankers/NAME.json` (or `--rerankers-dir`) from `https://huggingface.co/<repository>/resolve/<revision>/<path>` into `DIR/NAME/<path>`, each first into a temporary file of the same directory, and keeps it only when its bytes and its SHA-256 are those of the record. Needs no key and calls no provider. A file that is already there and matches is not fetched again.

```text
recipe: ce-minilm-l6-n50
revision: 233902d25c440f23af6f7d6e94d2946bac0bee0a
file: onnx/model.onnx, 91011230 bytes, sha256 <hex>
file: tokenizer.json, 711396 bytes, sha256 <hex>
model files: matched
rerank fetch: done
```

| Outcome | Exit code | Lines |
|---|---|---|
| Every file fetched or present, and matched | 0 | As above |
| A fetched file does not match | 1 | `difference: <path>: <bytes> bytes, sha256 <hex>; recorded <bytes> bytes, sha256 <hex>`, then `model files: not matched`, `rerank fetch: failed`; the file is not kept |
| The recipe is unknown, not sound, or a stand-in | 2 | `reason: …`, `rerank fetch: refused`. A record without a digest for a file, or with a value that is not a digest, is not sound by rule 6 of data-model.md, "The recipe record", so it is refused here as a recipe that is not sound, with the reason `the reranking recipe <name> is not sound: …`, before anything is fetched |
| The host cannot be reached, or a fetch fails | 2 | `reason: the file <path> could not be fetched: <what>`, `rerank fetch: not carried out` |

## `rerank check`

```sh
python -m wixqa_rag rerank check --config FILE --set V [--models-dir DIR] [--stand-in DIR] [--data-dir DIR] [--sets-dir DIR]
```

The free check of FR-019 (research.md, section 8). In order: the config is sound with steps 4 and 4b; the reranker is ready by step 10b; the dataset and the question set pass their checks; `DATABASE_URL` is set and the index can be read. Then the longest question of the set and the N passages of the index with the most bytes are read, and the N pairs are scored one by one, twice. No provider is called; `OPENAI_API_KEY` is not read.

The line `model files: matched` is printed for a recipe with files only; a stand-in recipe has none, and the line is absent. A config whose `reranking.enabled` is `false` is refused at step 4b with `reason: the config <FILE> names no reranking recipe: reranking.enabled is false` and `rerank check: refused`, exit code 2.

```text
config: exp-rerank-n50
recipe: ce-minilm-l6-n50
model files: matched
question set: golden-001 (golden)
index: wixqa-001
pairs: 50
longest question: <bytes> bytes
passages: <bytes of the shortest of the 50> to <bytes of the longest> bytes
round 1: <seconds> seconds
round 2: <seconds> seconds
scores equal: yes
rerank check: done
```

| Outcome | Exit code | Lines |
|---|---|---|
| Both rounds gave the same scores | 0 | As above; when a round took more than half of `limits.timeout_seconds`, the line `above half the time limit: yes` follows the second round |
| The scores of the two rounds differ | 1 | `scores equal: no`, then `difference: <n> of <N> scores differ, the largest by <value>`, `rerank check: failed` |
| Steps 4, 4b refuse | 2 | Their reasons, `rerank check: refused` |
| Step 10b, the dataset, the set or the store fails | 2 | Their reasons, `rerank check: not carried out` |

With `--stand-in` the command works on the stand-in reranker and the example index; it is used by unit tests only.

## Commands for reading the result

No new command. The result is read with `run check --run ID`, `run compare --first 20261129T223523Z-baseline --second ID` and `run report --run ID [--per-question]` as spec 2 fixes them; the report gives the numbers of the retrieved list and of the generation list in the three breakdowns, as it does today.

# Contract: command line

**Feature**: `005-exp-title-in-passage` | **Date**: 2026-11-30 | **Plan**: [../plan.md](../plan.md)

What this feature adds to `index build` of spec 1's [contracts/cli.md](../../001-corpus-and-audit/contracts/cli.md). Every other rule of that contract holds unchanged: the steps, the exit codes, the verdict lines, the table of situations. `run make` is used with the option `--baseline` of spec 004 ([contracts/cli.md](../../004-exp-more-passages/contracts/cli.md) on its branch) and is not changed. No other command changes.

## `index build --splitting RULE`

```sh
python -m wixqa_rag index build --index ID [--data-dir DIR] [--stand-in STAND_IN_DIR] [--splitting RULE]
```

| Option | Meaning |
|---|---|
| `--splitting RULE` | The splitting rule of the index: `line-pack-v1` (the default) or `title-line-pack-v1`. The parameter `max_chars` is 2000 for both |

Without `--splitting` the command is exactly that of spec 1: the same steps, lines, records and refusals.

The rule is a setting of spec 1's "same corpus and settings": an index that exists with the other rule is refused with `reason: index <ID> exists with other settings` and `index build: refused`; an index that exists with the same rule is reported as already complete, as today.

A rule that is not one of the two is a wrong argument (spec 1, rule 7): standard output gets a `reason:` line that names the value given and the two rules, then `index build: not carried out`, exit code 2. Nothing else is examined, nothing is embedded and no file is written.

Output of AC-001's second build (the stand-in of the example):

```text
index: titled-b
dataset: titled
revision: none
embedding model: stand-in-embedding
splitting rule: title-line-pack-v1 (max_chars=2000)
articles: 2
passages: 3
articles without passages: 0
tokens embedded: 155
cost_usd: 0.00015500
build record: data/indexes/titled-b/build.json
index build: done
```

The tokens and the cost follow from the stand-in table of [../data-model.md](../data-model.md): each index has three passages, so `titled-b` embeds 50 + 55 + 50 = 155 tokens (passage 0 of `tt-001`, the titled passage 1 of `tt-001`, passage 0 of `tt-002`) at 1.0 per million, 0.00015500; the first build, `titled-a`, embeds 50 + 50 + 50 = 150, 0.00015000.

Output of AC-006 in the run that builds `wixqa-002` (numbers after `tokens embedded:` and `cost_usd:` unknown until then):

```text
index: wixqa-002
dataset: Wix/WixQA
revision: d662dc42479c14e202eccd832f8c4b66a035c4cc
embedding model: text-embedding-3-small
splitting rule: title-line-pack-v1 (max_chars=2000)
articles: 6221
passages: 11656
articles without passages: 0
tokens embedded: …
cost_usd: …
build record: evals/indexes/wixqa-002/build.json
index build: done
```

In a later run of the scope `full` the index is restored and the command prints the lines of an index that is already complete, `index: wixqa-002 (already complete)` first.

## Python names

| Name | Kind | Contract |
|---|---|---|
| `splitting.split_with_title(contents, max_chars=MAX_CHARS)` | function | The passages of `title-line-pack-v1`, in order (data-model.md) |
| `splitting.RULES` | dict | Rule name → function of `(contents, max_chars)`; exactly `line-pack-v1` and `title-line-pack-v1` |
| `index.build(index, data_dir, embedder, rule="line-pack-v1")` | function | As today, with the rule; the record's `splitting` is `{"rule": rule, "max_chars": MAX_CHARS}` |
| `index.build_with_stand_ins(index, data_dir, stand_in, rule="line-pack-v1")` | function | The same for the stand-in build |

## Commands for reading the result

No new command. The result is read with `run check`, `run compare --first 20261129T223523Z-baseline --second ID` and `run report --run ID [--per-question]`. The distinct articles of each generation list (experiment.md, section 4) are counted from `results.jsonl` with the command of [../quickstart.md](../quickstart.md), part B, step 6.

# Data Model: Experiment 2, the article title at the start of each passage

**Feature**: `005-exp-title-in-passage` | **Date**: 2026-11-30 | **Plan**: [plan.md](plan.md)

Only what this feature adds. The passage, the index, the build record, the audit result and the snapshot record are those of spec 1 ([data-model.md](../001-corpus-and-audit/data-model.md), [contracts/records.md](../001-corpus-and-audit/contracts/records.md)); the run record, the pipeline config and the steps before a run are those of specs 2 and 3; the experiment block, step 10a and `runs.json` are those of spec 004 ([data-model.md](../004-exp-more-passages/data-model.md) on its branch).

## Title of an article

| Property | Rule |
|---|---|
| Source | The `contents` of the article; the corpus has no title field |
| Value | The first line of passage 0 under `line-pack-v1` with the same `max_chars`: the first non-empty line of `contents` after `\r\n` and `\r` become `\n` and the line is stripped; when that line is longer than `max_chars`, its first piece (spec 1, research.md, section 12, step 3) |
| Never | Empty: passage 0 exists only when the article has a non-empty line, and its first line is not empty |
| Not stored | It is part of the text of each passage; no field of the index or of a record holds it apart |

## The splitting rule `title-line-pack-v1`

Parameter: `max_chars`, an integer of at least 1; the index `wixqa-002` uses 2000.

For an article with the passages *p₀ … pₙ* of `line-pack-v1` (`max_chars` the same) and the title *t*:

| `passage_no` | Text under `title-line-pack-v1` |
|---|---|
| 0 | *p₀*, unchanged |
| *i* ≥ 1 | *t* + `"\n"` + *pᵢ* |

Consequences, each pinned by a unit test (FR-003):

1. The number of passages and their numbers are those of `line-pack-v1`; an article without a passage has none.
2. Every passage starts with *t*: passage 0 because *t* is its first line, the others because *t* is put before them.
3. A later passage is at most `max_chars` + 1 + (length of *t*) characters, and *t* is at most `max_chars` characters, so at most 2 × `max_chars` + 1.
4. The text is not otherwise looked at: a later passage that already starts with the line *t* gets it again.
5. `line-pack-v1` gives exactly what it gave before this feature.

## The build record of an index with this rule

The `build.json` of spec 1 with `"splitting": {"rule": "title-line-pack-v1", "max_chars": 2000}`. No field is added. `index build` without `--splitting` writes `"rule": "line-pack-v1"` as before.

**What the records of `wixqa-001` and `wixqa-002` must share** (spec, FR-007; checked once by AC-008):

| Field | Equal | Why |
|---|---|---|
| `dataset` (name, revision, `corpus_sha256`) | yes | The same corpus |
| `embedding` (provider, `model_requested`, `model_reported`, `dimensions`) | yes | The same model and vectors |
| `price_usd_per_million_tokens` | yes | The same price |
| `splitting.max_chars` | yes | The same cuts |
| `articles`, `articles_without_passages`, `passages` | yes | Consequence 1 of the rule |
| `splitting.rule` | no: `line-pack-v1`, `title-line-pack-v1` | The one change |
| `index`, `tokens_embedded`, `cost_usd`, `started_at`, `commit`, `uncommitted_changes` | may differ | They describe the build, not its settings |

## The index `wixqa-002`

| Property | Value |
|---|---|
| Identifier | `wixqa-002`; schema `idx_wixqa_002` |
| Built from | The pinned dataset, revision `d662dc42479c14e202eccd832f8c4b66a035c4cc`, the corpus file of `wixqa-001` (SHA-256 `46b852c6…c1e1fe`) |
| Rule | `title-line-pack-v1`, `max_chars` 2000 |
| Expected | 6,221 articles, 11,656 passages, no article without passages (consequence 1 and the record of `wixqa-001`) |
| Records | `evals/indexes/wixqa-002/build.json`, `audit.json`, `snapshot.json`, in version control |
| Dump | `wixqa-002.dump`, an asset of the release `index-wixqa-002` |
| Life | absent → complete, by one build (spec 1); never changed or removed by this feature |

## The experiment config

`evals/configs/exp-title.json`: the bytes of `evals/configs/baseline-001.json` with `"name": "exp-title"` and `"index": "wixqa-002"`, in the same key order and layout, so that `diff` of the two files shows exactly two lines.

## The experiment block of the run

`config.experiment` of the run's `run.json`, in spec 004's form:

```json
{"baseline": "20261129T223523Z-baseline", "parameter": "index", "baseline_value": "wixqa-001", "value": "wixqa-002"}
```

The result line: `changed parameter: index, "wixqa-001" -> "wixqa-002"` (values as JSON, so the strings carry quotation marks).

## The request file `runs.json`

`specs/005-exp-title-in-passage/runs.json`, in spec 004's form: one entry, `{"name": "exp-title", "config": "exp-title", "baseline": true}`. No repeat run.

## The lines of `experiment.md` that the checks read

| Line | Form | Written |
|---|---|---|
| The experiment run | ``- Experiment run: `<run id>` `` | When the record of `exp-title` is on the branch |
| The repeat run | ``- Repeat run (spec 004): `<run id>` `` | Copied from the line `- Repeat run:` of spec 004's `experiment.md` |

Until then each reads `not made yet`. Each stands once.

## The form of section 7 of `experiment.md`

Fixed so that the document and the check AC-010 read it alike. Section 7 holds, in this order:

| Part | Tables | Rule |
|---|---|---|
| 1. The index | One table of the two build records side by side, and the outcome of the audit of `wixqa-002` | No row named `Compared`, `Left out`, `Gained` or `Lost` |
| 2. The result | The comparison table of `run compare --first 20261129T223523Z-baseline --second <experiment run>`; a table `Number / Baseline / Experiment` | The comparison table has the rows `Compared`, `Left out`, `Gained`, `Lost` and the columns all, single-article, multi-article questions, as the experiment template's; a cell of `Gained` or `Lost` gives the count and, when it is not 0, the identifiers after a colon. The side-by-side table has the rows of the template, with numbers as `run report` prints them |
| 3. The measured difference | The comparison table of section 7.1 of spec 004's `experiment.md`, and its table `Number / Baseline / Repeat` | Copied cell for cell: the counts and the identifiers of the comparison, and the rows of the status counts, the cost of answering and the latency of the repeat run, as spec 004's document gives them. The line `- Repeat run (spec 004):` of section 6 names the run |

Section 7 holds exactly two comparison tables: that of part 2 first, that of part 3 second. "The measured difference of the repeat run" (spec, FR-019, AC-010) means the cells of part 3, and only those.

## Example data

Written by hand by the testing agent; not taken from `Wix/WixQA`.

### `tests/data/titled/`

A data directory of spec 1: `manifest.json` (name `titled`, revision `null`, `fetched_at` `null`, the row counts, sizes and SHA-256 of its two files), the corpus part `tt` (`tt.jsonl`) and the question part `ttq` (`ttq.jsonl`).

| Article | `url` | `article_type` | `contents` |
|---|---|---|---|
| `tt-001` | `https://help.example.com/articles/tt-001` | `article` | Five lines: `Move a site to another account`; three lines that start `Step 1.`, `Step 2.` and `Step 3.`; one line that starts `Step 4. Confirm the transfer`. The lengths are chosen so that the first four lines, joined by line feeds, have at most 2,000 characters and the five lines more than 2,000, so `line-pack-v1` gives exactly two passages and the second is the line of step 4 |
| `tt-002` | `https://help.example.com/articles/tt-002` | `article` | Two short lines, the first `Delete a site`; one passage |

| Question | `question` | `article_ids` |
|---|---|---|
| `ttq-001` | A question about confirming the transfer of a site | `["tt-001"]` |
| `ttq-002` | A question about deleting a site | `["tt-002"]` |

### `tests/data/sets/titled.json`

The question set `titled`, role `golden`: both questions of `ttq`, recorded as spec 2 records `harness`.

### Stand-in entries (`tests/data/stand-in/`)

Added to `embedding.json`, six numbers each, every other entry unchanged:

| Text | Vector | Tokens |
|---|---|---|
| Passage 0 of `tt-001` (both rules) | `[1, 0, 0, 0, 0, 0]` | 50 |
| Passage 1 of `tt-001` under `line-pack-v1` | `[0, 0, 1, 0, 0, 0]` | 50 |
| Passage 1 of `tt-001` under `title-line-pack-v1` | `[0.8, 0.6, 0, 0, 0, 0]` | 55 |
| Passage 0 of `tt-002` (both rules) | `[0, 1, 0, 0, 0, 0]` | 50 |
| The question of `ttq-001` | `[0.6, 0.8, 0, 0, 0, 0]` | 20 |
| The question of `ttq-002` | `[0, 1, 0, 0, 0, 0]` | 20 |

Added to `generation.json`: one reply for each of the two questions, neither of them the sentence for "cannot answer", with the token counts of the existing entries.

So the similarities at k = 1:

| Question | `titled-a` (`line-pack-v1`) | `titled-b` (`title-line-pack-v1`) | `all_found` a → b |
|---|---|---|---|
| `ttq-001` | `tt-002` 0.8 > `tt-001`/0 0.6 > `tt-001`/1 0 → `tt-002` | `tt-001`/1 0.96 > `tt-002` 0.8 > `tt-001`/0 0.6 → `tt-001` | 0 → 1: gained |
| `ttq-002` | `tt-002` 1.0 → `tt-002` | `tt-002` 1.0 > `tt-001`/1 0.6 → `tt-002` | 1 → 1 |

Compared 2, left out 0, gained 1 (`ttq-001`), lost 0 (spec, SC-002).

### Configs (`tests/data/configs/`)

| File | Content |
|---|---|
| `titled-a.json` | `harness.json` with `name` `titled-a`, `index` `titled-a`, `retrieval.top_k` 1 |
| `titled-b.json` | `titled-a.json` with `name` `titled-b`, `index` `titled-b` |

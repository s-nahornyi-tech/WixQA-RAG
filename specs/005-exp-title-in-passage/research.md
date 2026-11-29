# Research: Experiment 2, the article title at the start of each passage

**Feature**: `005-exp-title-in-passage` | **Date**: 2026-11-30 | **Plan**: [plan.md](plan.md)

Each section gives a decision, its reasons and the alternatives considered. Facts about the provider and the repository are listed at the end with their source and the day of the check. Numbers about the baseline are read from `evals/runs/20261129T223523Z-baseline/`, numbers about `wixqa-001` from `evals/indexes/wixqa-001/`; every estimate is called one. The numbers about the whole corpus are not known yet: section 3 says how they are obtained, at no cost, before the paid build, and section 10 is where they are written.

## 1. The rule `title-line-pack-v1` and where it lives

**Decision**: A second function in `src/wixqa_rag/splitting.py`, `split_with_title(contents, max_chars)`, which calls `split(contents, max_chars)` of `line-pack-v1` and returns its passages with the first unchanged and the title, `"\n"` and the passage for every later one. The title is the first line or piece that `line-pack-v1` packs into passage 0, which is the first line of passage 0: `passages[0].split("\n", 1)[0]`. A table `RULES` maps each rule name to its function: `{"line-pack-v1": split, "title-line-pack-v1": split_with_title}`. `RULE` and `MAX_CHARS` stay, as the default rule and its parameter.

**Rationale**:

- Built on `split`, the new rule cuts at exactly the places of `line-pack-v1` by construction, so `wixqa-002` has the passages of `wixqa-001` with the same keys `(article_id, passage_no)` (spec, FR-001, FR-007).
- The first line of passage 0 is the first unit of `_lines_and_pieces`, because a unit never contains a line feed and passage 0 starts with the first unit; so the title is the first non-empty stripped line, or its first piece when that line is longer than `max_chars`, as FR-001 says, with no second reading of the text.
- Spec 1 (research.md, section 12) gives a rule a new name whenever its output could change; a flag on `line-pack-v1` would give one name two outputs.

**Alternatives considered**: packing the title into `max_chars` (each later passage at most 2,000 characters with its title): the cuts would move and the number of passages would change, so two things would change at once. The words of the url as the title: set aside by the owner's answer of 2026-11-30 (spec, "Clarifications"). Repeating the title in passage 0 too: passage 0 would hold it twice and 6,221 more texts would change.

## 2. The option `--splitting RULE` of `index build`

**Decision**: `index build` and its stand-in form take `--splitting RULE`, with the choices of `splitting.RULES` and the default `line-pack-v1`. The rule is passed to `index.build` and `index.build_with_stand_ins` as the keyword `rule`; the record's `splitting` is `{"rule": rule, "max_chars": splitting.MAX_CHARS}`; the line `splitting rule:` prints the rule that was used. A name that is not a choice is a wrong argument of spec 1's [contracts/cli.md](../001-corpus-and-audit/contracts/cli.md), rule 7: a `reason:` line that names it, `index build: not carried out`, exit code 2, before the data directory, the store or a provider is touched.

**Rationale**: A wrong argument is the case that spec 1 already defines, so no new kind of refusal is needed, and nothing can be embedded before it. The comparison of settings of spec 1 (research.md, section 15) already compares the whole `splitting` object, so a build of an existing identifier with the other rule is refused as "exists with other settings" with no new code (spec, AC-002).

**Alternatives considered**: the rule in the index identifier (`wixqa-002` implies the rule): an identifier would carry a meaning that no record states. A config file for builds: more than one value does not need it.

## 3. Getting the facts about the whole corpus before money is spent (FR-008, FR-009, FR-010)

The dataset is fetched only on GitHub Actions (owner's decision of 2026-11-24); the agents' workspaces cannot reach the dataset host (`huggingface.co` refused by the proxy on 2026-11-29 UTC). So the plan cannot count the corpus in a workspace.

**Decision**: A test marked `real_data` and not `provider`, `tests/acceptance/test_s5_corpus_titles.py`, written by the testing agent. It reads the corpus of the data directory that the test of spec 1's AC-001 fetched in the scope `full`, calls no provider and spends nothing. It computes the rule by itself from `splitting.split`, which exists today, so that it can run before the code of this feature exists and serves as an independent check of it later:

| Number | Definition |
|---|---|
| Articles; passages under `line-pack-v1`; later passages | Rows of the corpus; passages of `split`; passages with `passage_no` ≥ 1 |
| Longest title | In characters and in UTF-8 bytes, with its article id |
| Longest passage under `title-line-pack-v1` | In characters and in UTF-8 bytes, with its article id and number |
| *S* | The sum, over the later passages, of the UTF-8 bytes of the title plus 1 |
| Titles equal to the url | First lines whose *slug* equals the last path segment of the article's url |
| Titles close to the url | First lines whose words share at least half with that segment |
| The other articles | Each with its id, its first line and the segment |

The *slug* of a text: lower case; `'` and `’` removed; every run of characters other than `a` to `z` and `0` to `9` replaced by one `-`; `-` removed at both ends. The *words* of a text are the parts of its slug between hyphens, as a set; "share at least half" is |*A* ∩ *B*| ÷ |*A* ∪ *B*| ≥ 0.5. On the 509 articles seen in the baseline's lists these definitions give 412 equal and 496 close (counted on 2026-11-29 UTC from `results.jsonl`).

The test **asserts** one thing: the longest passage under `title-line-pack-v1` has at most 8,192 UTF-8 bytes. It **prints** every number of the table inside `with capsys.disabled():`, the pytest means of writing past the capture, so the lines reach the log of the job, which the agents can read (the artifact of a run cannot be downloaded in their workspaces; spec 004, tasks.md, "Rules learned from spec 3").

**When it runs.** In the first run of `acceptance`, scope `full`, after the tests of this feature are on the branch and before the code of the rule exists (tasks.md, T016). In that run the test of AC-006 fails at the unknown option `--splitting`, a wrong argument, so no passage of the pinned corpus is embedded; the run is red by design. The corpus check itself calls no provider; the tests marked `provider` of specs 1 to 3 make the calls on the example data that they make in every run of the scope, as in spec 004's runs of the scope `full`. The spec agent copies the printed numbers into section 10 of this file, with the workflow run as source, and the list of the other articles goes to the owner before the paid build (FR-009). The paid build is a later run of the same scope, after the review (plan.md, "How the work is delivered").

**Why bytes are enough for FR-008.** The provider counts at most 8,192 tokens per input ("Facts checked"), and every token of a byte-level tokenizer covers at least one byte, so a text of at most 8,192 UTF-8 bytes is at most 8,192 tokens. This is the argument of spec 1, research.md, section 12, without its step from characters to bytes. No tokenizer is needed.

**If the assertion fails**, the paid build is not started: the owner is told the longest passage and its article, and the spec is amended before anything else (the rule as approved could exceed the provider's limit).

**Alternatives considered**: reading the numbers from the paid build itself: they would come after the money is spent, which FR-008 to FR-010 exclude. A step of its own in the workflow: a change of `.github/` for a count that a test can make. A tokenizer package to count tokens exactly: a new dependency and a vocabulary file for a bound that bytes already give. A file with the numbers: the workflow fails a run that leaves a file other than the records it knows ("No file added or changed by the tests").

## 4. The build of `wixqa-002` on GitHub Actions

**Decision**: The test of AC-006, `tests/acceptance/test_s5_ac_006_index_build_real.py`, marked `real_data`, `store` and `provider` like spec 1's AC-004, types `python -m wixqa_rag index build --index wixqa-002 --splitting title-line-pack-v1`. It runs in the scope `full`, which restores every recorded snapshot first. The first run after the review finds `wixqa-002` absent and builds it; that is the paid step. The workflow then does what it did for `wixqa-001`, with no change: it finds the one new `evals/indexes/<index>/build.json`, audits the index against every question of the question parts, dumps it, creates the release `index-wixqa-002` with the dump, writes `snapshot.json`, and adds the three files in one commit.

**Rationale**: This is the only way the repository builds and keeps an index of the pinned dataset, and every guarantee of it (the clean checkout, the record only for a branch other than `main`, the dump and its SHA-256, the release tag `index-<index>`, the audit right after the build) already holds. The build of `wixqa-001` took less than 3 minutes from its start to the snapshot (07:11:51 to 07:14:36 on 2026-11-26, from its two records), far below the job's limit of 60 minutes.

**Later runs of the scope `full`.** The index is then restored from its snapshot and found complete; the command prints `index: wixqa-002 (already complete)` and embeds nothing (spec 1, research.md, section 15). The lines `splitting rule:`, `articles without passages:` and `cost_usd:` are then not printed, so the test checks them in `evals/indexes/wixqa-002/build.json` instead. This is how the plan reads "made once, not repeated by a test suite" in AC-006: embedded once, and checked again at no cost (plan.md, "Points the spec leaves open", 1).

**Alternatives considered**: a label `build:<index>` for a one-time build: a change of the workflow for one build, with a second place to keep its guarantees. Building in the job of the experiment run: the run job does not record an index, and the run would use an index that no review saw.

## 5. The experiment run on GitHub Actions

**Decision**: The workflow of spec 004, unchanged: the file `specs/005-exp-title-in-passage/runs.json` lists one run, `{"name": "exp-title", "config": "exp-title", "baseline": true}`, and the label `run:exp-title` makes it with `--baseline` and the run that `PROJECT.md` names. The job restores every index that has a snapshot record in the checkout, so `wixqa-002` is in the store once its records are on the branch (FR-012, FR-013).

**Rationale**: Spec 004 built the general job for exactly this (its research.md, section 5). The job's restore step already reads every `evals/indexes/<index>/snapshot.json` ("Facts checked"), so "the index that the config names" is restored with no change.

**Alternatives considered**: restoring only the index that the config names: faster by one dump of about 84 MB, but a change of the workflow for no requirement.

## 6. The bound of a question and the largest request

**Decision**: No change in `bounds.py`; the bound already uses the longest passage of the index from the store (`store.longest_passage_bytes`).

With *L* the bytes of the longest title, the longest passage of `wixqa-002` has at most *L* + 1 bytes more than that of `wixqa-001`. From spec 004's research.md, section 3 (the same formula, in 10⁻⁸ US dollar, three generation bounds of five passages each at 0.10 per million):

| | `wixqa-001` (recorded) | `wixqa-002` (at most) |
|---|---|---|
| Input limit of a generation request, tokens counted as bytes | 12,581 | 12,581 + 5 × (*L* + 1) |
| Bound of a question, US dollars | 0.00527526 | 0.00527526 + 0.0000015 × (*L* + 1) |

For *L* = 120, the longest of the 509 titles seen: 13,186 and 0.00545676. The value for the corpus's own *L* is written in section 10 after the run of section 3, and the command prints the exact bound before the first question (AC-007). The provider lists 922,000 input tokens at most for `gpt-6-luna`; 13,186 is far below it, and so is any *L* up to 2,000.

## 7. The estimate of the cost

This section is an estimate, not a measurement.

**The build.** `wixqa-001` embedded 2,946,269 tokens for 0.05892538 US dollar. `wixqa-002` embeds the same texts plus a title and a line feed before each of its 5,435 later passages (11,656 passages less 6,221 opening ones; `articles_without_passages` is empty). With *T* tokens per title and line feed, 8 to 20, about 13 from the 49 characters of the average title seen:

| | *T* = 8 | *T* = 13 | *T* = 20 |
|---|---|---|---|
| Added tokens, 5,435 × *T* | 43,480 | 70,655 | 108,700 |
| Tokens of the build | 2,989,749 | 3,016,924 | 3,054,969 |
| Cost at 0.02 per million | 0.05979498 | 0.06033848 | 0.06109938 |

After the run of section 3, *S* (the added bytes) gives a tighter figure: the added tokens are at most about *S*, and English text runs at about four bytes a token, so about *S* ÷ 4. Section 10 states both.

**The run.** As experiment.md, section 2: 0.03713342 (364 later passages in the lists, *T* = 8), 0.03731542 (364, *T* = 13), 0.03884222 (1,000, *T* = 20); about 0.037 to 0.039. Both paid steps: about 0.097 to 0.100 US dollar.

## 8. Tests and markers

**Decision**:

| Checks | Needs | Marker | Runs in |
|---|---|---|---|
| AC-001 to AC-003 | PostgreSQL, stand-ins | `store` | `checks`, `acceptance`, a workspace with a PostgreSQL |
| AC-004 | The checkout | none | Everywhere |
| AC-005 | Everything of the selection | none (the selection itself; no test of its own, as spec 004's AC-007) | `acceptance`, scope `example`; a workspace |
| AC-006 | The dataset, the key, the store | `real_data`, `store`, `provider` | `acceptance`, scope `full` |
| AC-007 | The key, the dataset, the snapshots | none: the command of the workflow step | `acceptance`, label `run:exp-title` |
| AC-008 to AC-010 | The records of `wixqa-002`, of the run, and `experiment.md` | `experiment` | Everywhere, once they are on the branch |
| The corpus check of section 3 | The dataset | `real_data` | `acceptance`, scope `full` |
| The pinned output of `title-line-pack-v1` (FR-003) | Nothing | none | Everywhere |

The marker `experiment` is spec 004's. By the time this feature starts, spec 004 has removed its exclusion from the selections (spec 004, T037). This feature adds `and not experiment` again in its first task and removes it in its last, as spec 004 did. While the exclusion stands, spec 004's three tests marked `experiment` are left out of `checks` too; they are run by hand once at the start (tasks.md, T003) and are back in every selection at the end.

**Rationale**: The pattern of spec 004, with its marker, and no marker per feature (spec 004, research.md, section 6).

**Alternatives considered**: a second marker for "the records of this branch are pending": a marker that every experiment would add to and remove from its own tests. Skipping a test when the records are absent: a skipped test is not a red test.

## 9. Example data

**Decision**: As the spec's table; data-model.md, "Example data", gives the texts and the vectors. The long article `tt-001` is built of whole lines of fixed text so that `line-pack-v1` cuts it into exactly two passages; its second passage starts with the line `Step 4. Confirm the transfer`. The stand-in vectors are six numbers, as in the existing table.

**Rationale**: Every example of the harness has one passage, so it cannot show a title before a later passage; a new data directory leaves the harness, and every check that uses it, unchanged.

## 10. The facts of the whole corpus (written after the run of section 3)

Not counted yet. The test of section 3 has not run. This section receives, with the identifier of the workflow run and its day: the numbers of the table of section 3; *L* and the bound and the largest request of section 6 for it; the estimate of section 7 from *S*; the list of the articles whose first line is neither equal nor close to their url, also reported to the owner (FR-009).

## Facts checked on 2026-11-29 (UTC; 2026-11-30 the owner's local date)

| Fact | Source |
|---|---|
| Embeddings: "The input must not exceed the max input tokens for the model (8192 tokens for all embedding models)"; at most 2,048 inputs and 300,000 tokens summed in one request | `https://developers.openai.com/api/reference/resources/embeddings/methods/create` |
| `text-embedding-3-small`: 0.02 US dollar per million tokens; no deprecation notice | `https://developers.openai.com/api/docs/models/text-embedding-3-small.md` |
| `gpt-6-luna`: maximum input tokens 922,000; 0.10 input and 0.50 output per million; no deprecation notice | `https://developers.openai.com/api/docs/models/gpt-6-luna.md` |
| `index build` has no option for the rule; the record takes `splitting.RULE` and `splitting.MAX_CHARS`; an existing index with another `splitting` object is refused as "exists with other settings" | `src/wixqa_rag/index.py` (lines 162, 192, 292); `src/wixqa_rag/cli.py` (lines 315 to 336) |
| The bound of a question reads the longest passage of the index from the store | `src/wixqa_rag/making.py`, line 368; `src/wixqa_rag/bounds.py` |
| The scope `full` and the job of a run restore every index with a `snapshot.json` in the checkout; the release tag of a snapshot must be `index-<index>`; a new index is audited, dumped and recorded by the scope `full`, one per run, only for a branch other than `main` | `.github/workflows/acceptance.yml` (lines 14 to 19, 195 to 200, 375 to 460, 704, 951); `.github/scripts/snapshot.sh` (`restore-recorded`, line 118) |
| The job of the scope `full` has a limit of 60 minutes; the build of `wixqa-001` took under 3 minutes to its snapshot | `.github/workflows/acceptance.yml`, line 104; `evals/indexes/wixqa-001/build.json` (`started_at` 07:11:51) and `snapshot.json` (`created_at` 07:14:36) |
| The general job of a run (`run:<name>`, `runs.json`), the option `--baseline` and the marker `experiment` | `specs/004-exp-more-passages/contracts/workflow.md` and `contracts/cli.md` on the branch `origin/004-exp-more-passages`, commit `cd0a6f8`; not merged yet |
| The dataset host cannot be reached from the agents' workspaces | `curl` to `huggingface.co` refused by the proxy with HTTP 403 |
| Titles: 509 opening passages seen in the baseline's lists, their first lines 16 to 120 characters, 49 on average; 412 equal to the url, 496 close | `evals/runs/20261129T223523Z-baseline/results.jsonl`, counted with the definitions of section 3 |

## Not confirmed here, and the run that confirms it

| Point | Confirmed by |
|---|---|
| The longest title and passage of the corpus; that every passage fits 8,192 tokens | The corpus check of section 3, first run of the scope `full` |
| That the first line is the title in the other 5,712 articles | The same run |
| The tokens and the cost of the build of `wixqa-002` | Its build record (AC-006) |
| The exact bound of a question with `wixqa-002` | The line `bound of a question:` of AC-007 |
| The cost and the latency of the run | The record of the experiment run |
| How much the vectors of the opening passages differ when embedded again | Not measured by any run of this feature |
| That spec 004 merges with the option, the workflow and the marker as planned | The merge of spec 004; tasks.md, T001 |

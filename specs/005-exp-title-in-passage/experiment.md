# Experiment: The article title at the start of each passage

**Spec**: [`specs/005-exp-title-in-passage/spec.md`](spec.md)

**Created**: 2026-11-30

**Status**: Decided by the owner on 2026-11-30

Experiment 2 of the owner's plan of 2026-11-30 (`PROJECT.md`, "Decided"; row 5a of "Spec order"). Sections 1 to 6 are approved with the spec, before the run, and are not changed after it except by an amendment that the owner approves. Sections 7 and 8 are written after the run.

## 1. Hypothesis

The splitting rule of `wixqa-001`, `line-pack-v1`, adds nothing to a passage, so only the first passage of an article starts with the article's title, the first line of its `contents`. 5,435 of the 11,656 passages of `wixqa-001` have no title (11,656 passages less one opening passage for each of the 6,221 articles, none of which is without a passage). Such a passage is embedded without the name of the topic it belongs to: in the baseline's lists, a passage of the article on recurring payment plans of Pricing Plans starts "Select the checkbox(es) next the Benefits you want to include", with no word of its subject before it. Of the 1,000 passages in the generation lists of the baseline run, 364 are passages of this kind, and 161 of the 200 questions have at least one of them in their list (counted from `evals/runs/20261129T223523Z-baseline/results.jsonl`).

Putting the title before every later passage gives its vector the topic of its article, so a question about that topic finds it more often. So more questions are expected to have every gold article in their generation list, among single-article and multi-article questions alike.

The change can also lose gold articles. With the same title, the passages of one article become more alike, so a question's five passages can come from fewer articles; and a titled later passage of one article can push out the opening passage of another. A multi-article question is the most exposed to the first, so the rule of section 5 requires that lost is not greater than gained among the multi-article questions.

The generator already sees the url of each passage's article on the line before it, and the last part of the url mostly spells the title, so the effect on the answers is expected to be small; answers are not judged in this experiment anyway (section 4).

The hypothesis is wrong if gained is not greater than lost: then the passages that the baseline missed were missed for another reason than the missing title.

## 2. The one change

| Parameter (dotted path in `config` of `run.json`) | Value in the baseline run | Value in this experiment | Origin of the new value |
|---|---|---|---|
| `index` | `"wixqa-001"`, built with the splitting rule `line-pack-v1`, `max_chars` 2000 | `"wixqa-002"`, built with the splitting rule `title-line-pack-v1`, `max_chars` 2000 | Chosen as a starting point, no run |

The pipeline config of the experiment is `evals/configs/exp-title.json`. It differs from `evals/configs/baseline-001.json` in this parameter and in its name, and in nothing else. The run check confirms it (constitution, Principle VI).

**What the change of index consists of.** An index is fixed by its build record. The build records of `wixqa-001` and `wixqa-002` are equal in the dataset and its corpus file, the embedding model and vector size, the price, `max_chars`, the number of articles and of passages and the articles without passages, and differ in `splitting.rule` (spec, FR-007). Their other fields (identifier, tokens embedded, cost, start time, commit) describe the build and not its settings. So the change of `index` is the change of the passage rule. The passages of `wixqa-002` are those of `wixqa-001`, cut at the same places, with the title and a line feed before every passage after the first; the generator receives that text, the text that was embedded (spec, FR-002).

What else changes, without being a parameter of its own:

- **A new index, embedded again.** The whole corpus is embedded once more, the opening passages too, whose text has not changed. *T* below is the number of tokens that one title with its line feed adds; the titles seen in the baseline's lists are 49 characters on average (16 to 120), and *T* is taken as 8 to 20, about 13. Neither is measured over the whole corpus; the plan counts the titles of the pinned corpus (spec, FR-009, FR-010).
  - Build of `wixqa-001`: 2,946,269 tokens at 0.02 US dollar per million: 0.05892538 (its build record).
  - Added tokens: 5,435 × *T*: 43,480 (*T* = 8), 70,655 (*T* = 13), 108,700 (*T* = 20).
  - Build of `wixqa-002`, an estimate: 2,989,749 to 3,054,969 tokens, 0.05979498 to 0.06109938 US dollar, about 0.0603 at *T* = 13.
- **The longest passage.** A passage after the first can now be longer than 2,000 characters, by the length of the title and one line feed. Spec 1's arithmetic shows that a passage of at most 2,048 characters fits the provider's limit of one input; for a longer one, the plan checks it (spec, FR-008).
- **The bound of a question.** The baseline run records 0.00527526 US dollar. The bound allows for five of the longest passages in each of at most three generation requests, at 0.10 US dollar per million input tokens and one token per byte (spec 3, research.md, section 7). The longest passage grows by at most *L* + 1 bytes, *L* the bytes of the longest title of the corpus, so the bound grows by at most 3 × 5 × (*L* + 1) × 0.10 ÷ 1,000,000 = 0.0000015 × (*L* + 1). For *L* = 120, the longest title seen, that is 0.00018150, a bound of at most 0.00545676. The command prints the exact number before the first question; the plan states it from the *L* it counts.
- **The largest request.** By the same arithmetic the upper limit of the input of one generation request grows from at most 12,581 (spec 004, experiment document, section 2) by 5 × (*L* + 1): at most 13,186 for *L* = 120. The baseline's largest generation request had 2,285 input tokens.
- **The estimate of the cost of the run** (an estimate, not a measurement). The baseline run spent 0.03684222 US dollar: 286,543 input and 16,232 output tokens of `gpt-6-luna` and 3,596 tokens of `text-embedding-3-small`. Embedding of the questions and output are taken as unchanged. Only a passage after the first gets longer, by *T* tokens.
  - Low: as many such passages in the lists as in the baseline, 364, with *T* = 8: 2,912 tokens, 0.00029120; total 0.03713342.
  - Middle: 364 with *T* = 13: 4,732 tokens, 0.00047320; total 0.03731542.
  - High: all 1,000 passages of the lists are such passages, with *T* = 20: 20,000 tokens, 0.00200000; total 0.03884222.
  - So about 0.037 to 0.039 US dollar for the 200 questions, within the budget of 1.00.
- **Both paid steps together:** about 0.0598 + 0.0371 = 0.0969 to 0.0611 + 0.0388 = 0.0999, about 0.097 to 0.100 US dollar.

Nothing else changes: k stays 5, the limit on output tokens 1,000, the time limit 60 seconds, the limit on model calls 4, the concurrency 1, and the instructions and the layout those of `baseline-001`.

## 3. Baseline

The baseline run is the run that `PROJECT.md` names in its line `- Baseline run:`.

| | |
|---|---|
| Baseline run | `20261129T223523Z-baseline` |
| Its pipeline config | `baseline-001` |
| Question set | `golden-001` (golden), fingerprint `c5c7e3997778cd85cfb824c4605e771354a9c929ec061e5c06a3b62ebb71a2fa` |
| Index | `wixqa-001` |

The numbers of the baseline that section 5 refers to, copied from `evals/runs/20261129T223523Z-baseline/summary.json`. Nothing reorders the list, so the retrieved list has the same numbers.

| Number | All questions | Single-article | Multi-article |
|---|---|---|---|
| Questions | 200 | 159 | 41 |
| `all_found` on the generation list | 118 of 200 (0.5900) | 105 of 159 (0.6604) | 13 of 41 (0.3171) |
| Mean `share_found` on the generation list | 0.6317 | 0.6604 | 0.5203 |
| Status counts | answered 167, no_answer 33, error 0, timeout 0, call_limit 0 | answered 138, no_answer 21 | answered 29, no_answer 12 |
| Cost of answering, total and per question (US dollars) | 0.03684222; 0.00018421 | 0.02900122; 0.00018240 | 0.00784100; 0.00019124 |
| Latency, median and 95th percentile (seconds) | 1.445; 2.047 | 1.421; 2.100 | 1.486; 1.990 |

## 4. What is measured

- **The outcome the decision rests on:** the pairwise comparison of the baseline run (first) with the experiment run (second) on `all_found` of the generation list: gained and lost, each with the identifiers of its questions, and the questions left out. Gained and lost are also counted among the single-article and the multi-article questions, from those identifiers.
- **Reported next to it, not decided on:** mean `share_found` and `all_found` on both lists in the three breakdowns; the status counts, among them `no_answer`; the number of answers cut off; the cost of answering, total and per question, and what each run spent; the latency, median and 95th percentile (both runs have concurrency 1, so their latencies are compared); the number of distinct articles in each generation list, as a count of lists with 5, 4, 3, 2 and 1 distinct articles, counted from `results.jsonl` of each run; and the cost of the build of `wixqa-002` from its build record, next to that of `wixqa-001`.
- **The difference between two runs of one config:** this experiment makes no repeat run. It reads the repeat run of spec 004 (`baseline-repeat`, the config `baseline-001` run once more on `golden-001`) and its measured difference from the baseline run, as spec 004's experiment document records it. That difference covers the question vectors and the answers, with the same index; it does not cover the opening passages, which are embedded again for `wixqa-002` and whose vectors may differ a little from those of `wixqa-001`. No run measures that.
- **Not measured:** answer quality. No judge exists before spec 4. A fall in `no_answer` would mean that the model answered more often, not that it answered correctly. Both records keep every context and every answer, so the judge of spec 4 can score them later.

## 5. Decision rule

The rule is applied only to a run that is complete, passes its check, and differs from the baseline run in `index` alone. Any other run is not compared, and no decision is taken on it.

The change is **adopted** when both hold:

1. over all questions, gained is greater than lost, so that the share of questions with `all_found` = 1 on the generation list rises, and the sign test below gives *p* < 0.05;
2. among the multi-article questions, lost is not greater than gained.

Otherwise it is **not adopted**. The rule is the default of the experiment template, the owner's decision of 2026-11-30 for the experiments of row 5a; the level 0.05 is chosen as a starting point, no run.

**The sign test.** The exact two-sided sign test on the questions whose outcome changed, which is McNemar's exact test:

- *n* = gained + lost. A question with the same outcome in both runs, 0 and 0 or 1 and 1, is a tie and is not counted; a question left out of the comparison is not counted either.
- Under the hypothesis that the change makes no difference, each of the *n* questions is as likely to be gained as lost, so the number lost follows the binomial distribution with *n* trials and probability 1/2.
- *p* = min(1, 2 × Σ C(*n*, *i*) ÷ 2^*n*), the sum over *i* = 0 to min(gained, lost). It is two-sided: a change of the same size in the other direction counts as just as extreme.
- The test is passed when *p* < 0.05, strictly.

So, for a number of lost questions, the smallest number gained that passes:

| Lost | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Gained, at least | 6 | 8 | 10 | 12 | 13 | 15 | 17 | 18 | 20 | 21 | 23 |
| *p* at that number | 0.0313 | 0.0391 | 0.0386 | 0.0352 | 0.0490 | 0.0414 | 0.0347 | 0.0433 | 0.0357 | 0.0428 | 0.0351 |

For more lost questions, *p* is computed by the formula. The decision records gained, lost, *n* and *p* over all questions, and gained and lost among the multi-article questions. The test is applied over all questions only, not separately to the multi-article questions.

**Chance.** The golden set is one draw of questions, and a small difference between gained and lost can come from which questions happen to be in it: 3 gained and 0 lost give *p* = 0.25. The test bounds that risk only for this draw. The measured difference of the repeat run of spec 004 is read next to the verdict; it does not change the rule.

**Cost and latency** are reported next to the result and are not part of the rule. The run is estimated at about the cost of the baseline run, 1.01 to 1.05 times it; the build of `wixqa-002` is a cost paid once, about 0.060 US dollar. A change that the rule adopts at a higher cost is named as such in the decision.

**What an adoption means.** Each experiment of row 5a is compared with the baseline run, and an adopted change does not become the starting point of the next experiment (`PROJECT.md`, "Decided", 2026-11-30): `baseline-001` keeps `wixqa-001`. An adoption here records that the title before each passage finds more gold articles than `line-pack-v1` at the measured cost. The run that combines the four experiments has a spec of its own.

The decision is the owner's. The rule gives a verdict; the owner records the decision in section 8.

## 6. Runs

| Run | Identifier | Config | Status |
|---|---|---|---|
| Baseline | `20261129T223523Z-baseline` | `baseline-001` | Recorded; accepted by the owner on 2026-11-30 |
| Experiment | `20261130T085525Z-exp-title` | `exp-title` | Recorded, complete (200 of 200 questions asked), passes its check as an experiment run on `20261129T223523Z-baseline` (`index`, `"wixqa-001"` -> `"wixqa-002"`); GitHub Actions workflow run 46385713461 on commit 47543c8, recorded in commit 4f60a7e; spent 0.03856132 of its budget of 1.00 |
| Repeat of the baseline (spec 004) | `20261130T003933Z-baseline-repeat` | `baseline-001` | Recorded by spec 004 (GitHub Actions workflow run 46330154427, commit 303000a); spent 0.03710172 of its budget of 1.00 |

The index `wixqa-002`: built by GitHub Actions workflow run 46383326327 (`acceptance`, label `acceptance:full`) on commit 22933ef, started 2026-11-30 08:42:52 UTC; 6,221 articles, 11,656 passages, 3,005,643 tokens embedded, 0.06011286 US dollar; audit passed; recorded in commit 67665ba; its dump `wixqa-002.dump` (84,217,400 bytes) is the asset of the release `index-wixqa-002`.

- Experiment run: `20261130T085525Z-exp-title`
- Compared with: `20261129T223523Z-baseline`
- Repeat run (spec 004): `20261130T003933Z-baseline-repeat`

Every attempt, also a build or a run that failed or stopped at its budget, is listed here with its identifier and its outcome. The build and the run were each made in one attempt; neither failed or stopped at its budget. Before them, the workflow run 46375961090 (label `acceptance:full`, commit 99a357c, the same tests and no code) ended at its failing example tests, so its real-data step, the corpus check and the build command did not run: nothing was embedded and nothing was spent. Then the workflow run 46377672270 (label `acceptance:full`, commit 612e8c2, a head with the tests of this feature and none of its code) typed the build command, which was refused by its argument parser (`index build: not carried out`, exit code 2) as planned: nothing was embedded and nothing was spent (research.md, section 10).

## 7. Result

Every number below is copied from the output of these commands, typed with `uv run` on the branch with the records (head 4f60a7e): `python -m wixqa_rag run check` (`runs: 4`, `failed runs: 0`, `runs on held-out sets: 0`, `run check: passed`), `run check --run 20261130T085525Z-exp-title` (`baseline: 20261129T223523Z-baseline`, `run check: passed`), `run compare --first 20261129T223523Z-baseline --second 20261130T085525Z-exp-title`, `run report --run <id>` and `run report --run <id> --per-question` for both runs, and the count of distinct articles of quickstart.md, part B, step 6, for both runs; and from the build records `evals/indexes/wixqa-001/build.json` and `evals/indexes/wixqa-002/build.json` and the audit record `evals/indexes/wixqa-002/audit.json`. Gained and lost among the single-article and the multi-article questions are counted from the identifiers that `run compare` printed and the number of gold articles that `--per-question` shows for each question. Numbers are written as `run report` prints them. Part 3 is copied from section 7.1 of spec 004's experiment document.

The section holds, in this order: 1. the index; 2. the result of the title before each passage; 3. the measured difference between two runs of one config.

### 7.1 The index

The two build records side by side:

| Field of `build.json` | `wixqa-001` | `wixqa-002` |
|---|---|---|
| `splitting` | `line-pack-v1`, `max_chars` 2000 | `title-line-pack-v1`, `max_chars` 2000 |
| `articles`; `articles_without_passages` | 6221; none | 6221; none |
| `passages` | 11656 | 11656 |
| `embedding` | `openai`, `text-embedding-3-small` requested and reported, 1536 dimensions | `openai`, `text-embedding-3-small` requested and reported, 1536 dimensions |
| `price_usd_per_million_tokens` | 0.02 | 0.02 |
| `tokens_embedded` | 2946269 | 3005643 |
| `cost_usd` | 0.05892538 | 0.06011286 |
| `started_at`; `commit` | 2026-11-26T07:11:51Z; a967e57 | 2026-11-30T08:42:52Z; 22933ef |
| `uncommitted_changes` | false | false |

The dataset (`Wix/WixQA`, revision `d662dc42479c14e202eccd832f8c4b66a035c4cc`) and its corpus file are the same in both records; the AC-008 command, typed on the pulled head, compared them and exited with 0 (tasks.md, T036). The build of `wixqa-002` embedded 59,374 tokens more than that of `wixqa-001` (arithmetic), at 0.00118748 US dollar more; research.md, section 10.4, estimated about 3,012,322 tokens and 0.06024644 US dollar.

**The audit of `wixqa-002`** (`audit.json`, audited 2026-11-30T08:45:45Z): outcome `passed`; 6,221 articles in the corpus and 6,221 in the index; none missing from the index, none not in the corpus, no unknown reference; 6,621 questions of the three question parts, none without article ids.

### 7.2 The result of the title before each passage

**Comparison** (`python -m wixqa_rag run compare --first 20261129T223523Z-baseline --second 20261130T085525Z-exp-title`):

| | All questions | Single-article | Multi-article |
|---|---|---|---|
| Compared | 200 | 159 | 41 |
| Left out | 0 | 0 | 0 |
| Gained | 6: `wixqa_expertwritten-132`, `wixqa_expertwritten-135`, `wixqa_expertwritten-163`, `wixqa_simulated-022`, `wixqa_simulated-078`, `wixqa_simulated-095` | 6: `wixqa_expertwritten-132`, `wixqa_expertwritten-135`, `wixqa_expertwritten-163`, `wixqa_simulated-022`, `wixqa_simulated-078`, `wixqa_simulated-095` | 0 |
| Lost | 9: `wixqa_expertwritten-066`, `wixqa_expertwritten-090`, `wixqa_expertwritten-100`, `wixqa_expertwritten-156`, `wixqa_simulated-040`, `wixqa_simulated-104`, `wixqa_simulated-153`, `wixqa_simulated-161`, `wixqa_simulated-199` | 3: `wixqa_expertwritten-066`, `wixqa_simulated-104`, `wixqa_simulated-153` | 6: `wixqa_expertwritten-090`, `wixqa_expertwritten-100`, `wixqa_expertwritten-156`, `wixqa_simulated-040`, `wixqa_simulated-161`, `wixqa_simulated-199` |

Each of the six lost multi-article questions has two gold articles; the baseline run found both, the experiment run one.

**Both runs side by side** (from `run report`):

| Number | Baseline | Experiment |
|---|---|---|
| `all_found` on the generation list, all / single / multi | 118 of 200 (0.5900) / 105 of 159 / 13 of 41 | 115 of 200 (0.5750) / 108 of 159 / 7 of 41 |
| Mean `share_found` on the generation list, all / single / multi | 0.6317 / 0.6604 / 0.5203 | 0.6400 / 0.6792 / 0.4878 |
| Status counts, all questions | answered 167, no_answer 33, error 0, timeout 0, call_limit 0 | answered 168, no_answer 32, error 0, timeout 0, call_limit 0 |
| Answers cut off | 0 | 0 |
| Cost of answering, total and per question (US dollars) | 0.03684222; 0.00018421 | 0.03856132; 0.00019281 |
| What the run spent, of its budget (US dollars) | 0.03684222 of 1.00 | 0.03856132 of 1.00 |
| Latency, median and 95th percentile (seconds) | 1.445; 2.047 | 1.643; 2.710 |

The retrieved list has the same numbers as the generation list in both runs, since nothing reorders or cuts the passages. Among the single-article questions the status counts are answered 138, no_answer 21 in the baseline run and answered 135, no_answer 24 in the experiment run; among the multi-article questions answered 29, no_answer 12 and answered 33, no_answer 8. From `--per-question`, 27 of the 200 questions have another status in the experiment run, 13 from `answered` to `no_answer` and 14 the other way. The bound of a question that the experiment run records is 0.00533676 US dollar, within the upper limit of 0.00548826 of research.md, section 10.3. The cost of answering is 1.05 times that of the baseline run (0.03856132 ÷ 0.03684222 = 1.0467), within the estimate of section 2 (0.037 to 0.039 US dollar).

**Distinct articles in each generation list** (quickstart.md, part B, step 6; number of lists):

| Distinct articles in the list | 5 | 4 | 3 | 2 | 1 |
|---|---|---|---|---|---|
| Baseline run | 123 | 57 | 17 | 3 | 0 |
| Experiment run | 70 | 73 | 39 | 18 | 0 |

**The sign test.** *n* = gained + lost = 6 + 9 = 15. *p* = min(1, 2 × (C(15, 0) + C(15, 1) + … + C(15, 6)) ÷ 2^15) = 2 × 9,949 ÷ 32,768 = 19,898 ÷ 32,768 ≈ 0.6072, not below 0.05.

**Verdict of the rule of section 5:** not adopted by the rule. Neither condition holds: over all questions gained (6) is not greater than lost (9), and the sign test gives *p* ≈ 0.6072, not below 0.05; among the multi-article questions lost (6) is greater than gained (0). The decision is the owner's (section 8).

**Read next to the verdict.** The repeat run of spec 004 (7.3) changed no list, so on that evidence the 15 changed outcomes come from the change of index, not from a difference between two runs of one config; that evidence does not cover the opening passages, which were embedded again for `wixqa-002` (section 4). By section 1 the hypothesis is wrong for this draw: gained is not greater than lost. The risk that section 1 named is what the lists show: with the title in every passage, a list holds fewer distinct articles (70 lists with five instead of 123, 18 with two instead of 3), and every loss among the multi-article questions is a question that kept one of its two gold articles and lost the other. Among the single-article questions 6 were gained and 3 lost; the rule does not test that group on its own. Mean `share_found` over all questions rose from 0.6317 to 0.6400 while `all_found` fell from 118 to 115; neither is decided on beyond the rule. The change of statuses (27 questions) and of the median latency (0.198 seconds higher) are of the size that the repeat run shows between two runs of one config (20 questions, 0.235 seconds), and no judge has scored any answer.

### 7.3 The measured difference between two runs of one config

Copied cell for cell from section 7.1 of `specs/004-exp-more-passages/experiment.md`. The repeat run `20261130T003933Z-baseline-repeat` is the config `baseline-001`, unchanged, on `golden-001`, compared with the baseline run `20261129T223523Z-baseline`, the baseline first; it was made with `wixqa-001`.

**Comparison** (`python -m wixqa_rag run compare --first 20261129T223523Z-baseline --second 20261130T003933Z-baseline-repeat`, as spec 004's document records it):

| | All questions | Single-article | Multi-article |
|---|---|---|---|
| Compared | 200 | 159 | 41 |
| Left out | 0 | 0 | 0 |
| Gained | 0 | 0 | 0 |
| Lost | 0 | 0 | 0 |

**Both runs side by side** (from `run report`, as spec 004's document records it):

| Number | Baseline | Repeat |
|---|---|---|
| `all_found` on the generation list, all / single / multi | 118 of 200 (0.5900) / 105 of 159 / 13 of 41 | 118 of 200 (0.5900) / 105 of 159 / 13 of 41 |
| Mean `share_found` on the generation list, all / single / multi | 0.6317 / 0.6604 / 0.5203 | 0.6317 / 0.6604 / 0.5203 |
| Status counts, all questions | answered 167, no_answer 33, error 0, timeout 0, call_limit 0 | answered 169, no_answer 31, error 0, timeout 0, call_limit 0 |
| Answers cut off | 0 | 0 |
| Cost of answering, total and per question (US dollars) | 0.03684222; 0.00018421 | 0.03710172; 0.00018551 |
| What the run spent, of its budget (US dollars) | 0.03684222 of 1.00 | 0.03710172 of 1.00 |
| Latency, median and 95th percentile (seconds) | 1.445; 2.047 | 1.680; 2.469 |

As spec 004's document records it: on the lists, no difference; on the statuses, 20 of the 200 questions (9 from `answered` to `no_answer`, 11 the other way); on the cost, 0.00025950 US dollar more for the repeat run; on the latency, a median 0.235 seconds higher. The rule of section 5 is not changed by it.

## 8. Decision

The decision names the experiment run, the baseline run and the repeat run of spec 004.

**Not adopted**, by the owner on 2026-11-30, as the rule of section 5 gives. The splitting rule `title-line-pack-v1` (`index`, `"wixqa-001"` -> `"wixqa-002"`) is not adopted on the evidence of the experiment run `20261130T085525Z-exp-title` (GitHub Actions workflow run 46385713461), compared with the baseline run `20261129T223523Z-baseline` (gained 6, lost 9, sign test *n* = 15, *p* ≈ 0.6072; among the multi-article questions gained 0, lost 6), read next to the repeat run `20261130T003933Z-baseline-repeat` of spec 004 (gained 0, lost 0). The build of `wixqa-002` cost 0.06011286 US dollar, paid once; the cost of answering was 0.03856132 US dollar for the 200 questions, against 0.03684222 in the baseline run, and the median latency 1.643 seconds, against 1.445. Answer quality was not measured, nor the difference between the vectors of the opening passages of `wixqa-001` and `wixqa-002`. The baseline stays `20261129T223523Z-baseline`, and `baseline-001` keeps `wixqa-001`. The index `wixqa-002` stays recorded, with its dump in the release `index-wixqa-002`; this decision does not remove it.

**An observation for later work**, not part of the decision and not a measured cause. The generation lists of the experiment run hold fewer distinct articles than those of the baseline run: 70 lists of 5 distinct articles against 123, and 18 lists of 2 against 3 (section 7.2). Six of the nine losses are questions with two gold articles, and no question with two or three gold articles was gained: the six lost multi-article questions all have two gold articles (37 of the 41 multi-article questions of `golden-001` have two, 4 have three), and in each the experiment run kept one of the two and lost the other. Counted from `results.jsonl` of both runs, the list of three of these six holds fewer distinct articles in the experiment run (5 to 3, 4 to 2, 5 to 3), two hold as many, and one holds more (4 to 5); so fewer distinct articles goes with some of the losses and not with all of them. Whether the shared title makes the passages of one article crowd out those of another was not measured by this experiment: no other rule, k or position of the title was run, and the similarity of the passages was not examined against the gold articles. A later experiment, with a spec of its own, can start from this observation.

## Amendments

None.

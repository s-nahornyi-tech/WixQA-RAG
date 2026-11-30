# Experiment: The combination run, the four retrieval changes together

**Spec**: [`specs/008-exp-combination/spec.md`](spec.md)

**Created**: 2026-11-30

**Status**: Decided by the owner on 2026-11-30

Run 5 of the owner's plan of 2026-11-30 (`PROJECT.md`, "Decided"; row 5a of "Spec order"), asked for by the owner on 2026-11-30: one run that brings the four changes of experiments 1 to 4 together and is compared with the baseline run. Under the constitution (Principle VI) it is a *combination run*, not an experiment run: its config differs from the baseline in four parameters, each measured alone by a complete experiment run against the same baseline run on `golden-001`. Sections 1 to 6 are approved with the spec, before the run, and are not changed after it except by an amendment that the owner approves. Sections 7 and 8 are written after the run.

This document follows the experiment template with two differences that a combination run needs, approved by the owner on 2026-11-30 for this document only (spec, "Clarifications", Q3, and FR-028): section 2 lists four changes in place of one, and section 6 names the run in a line `- Combination run:`.

## 1. Hypothesis

Each of the four changes was measured alone against the baseline run on `golden-001`, on `all_found` of the generation list (from `run compare` with the baseline run first, and the decisions recorded in section 8 of each experiment document):

| Change | Experiment run | Gained | Lost | Decided |
|---|---|---|---|---|
| k = 10 passages to generation | `20261130T004700Z-exp-k10` | 23 | 0 | Adopted |
| The title at the start of each passage (index `wixqa-002`) | `20261130T085525Z-exp-title` | 6 | 9 | Not adopted |
| Hybrid retrieval `hybrid-rrf-v1`, 50 candidates per list | `20261130T093313Z-exp-hybrid` | 12 | 24 | Not adopted |
| Reranker `ce-minilm-l6-n50` over 50 dense candidates | `20261130T080441Z-exp-rerank-n50` | 18 | 26 | Not adopted |

Three of the four lost more questions than they gained when used alone with five passages. The reason to run them together is that they may help one another. With ten places in place of five, a passage that the reranker or the fusion moves down by a few places can still reach generation, so the losses that came from a small move out of the first five may not happen. And the reranker showed that the candidates hold far more than the first five: in experiment 4, every gold article was among the 50 dense candidates for 186 of the 200 questions, against 118 in the first five. With ten places the reranker has twice the room to bring them forward.

The hypothesis: the four changes together give more questions with every gold article in the generation list than the baseline run, over all questions and among the multi-article questions.

What would refute it: gained is not greater than lost against the baseline run. Then the four together do worse than, or no better than, the baseline.

What the result cannot show, whatever it is (constitution, Principle VI): which of the four changes caused a gained or a lost question, or whether any one of them helps. Each of those questions was answered by its own experiment run. Since k = 10 alone gained 23 questions and lost none, the four together can pass the rule against the baseline even if the other three take away part of what k = 10 gave. Section 4 therefore reports, next to the verdict and not decided on, how the run stands against the k = 10 run (spec, FR-024; owner's answer to Q2).

**A diagnostic, not a run**, counted for this document from `places.jsonl` of the depth check `20261130T090238Z-depth` of spec 006, made on `wixqa-001` (not on `wixqa-002`). For each question it records the place of each gold article in the dense list and in the fused list of `hybrid-rrf-v1` with 50 candidates per list. A question counts when every gold article stands at or above the place:

| Every gold article within the first … places | of the fused list | of the dense list |
|---|---|---|
| 5 | 106 of 200 | 118 of 200 |
| 10 | 125 of 200 | 141 of 200 |
| 50 | 179 of 200 | 186 of 200 |
| the whole fused list (50 to 100 places) | 189 of 200 | — |

So on `wixqa-001` the first 50 of the fused list hold every gold article for 7 questions fewer than the first 50 of the dense list, and the whole fused list for 3 more. The number for the dense list at 10 places, 141, equals what the k = 10 run found (118 + 23). These counts describe the lists before any reranker; they are not a forecast of this run, which uses another index and a reranker, and no decision rests on them.

## 2. The four changes

| Parameter (dotted path in `config` of `run.json`) | Value in the baseline run | Value in this run | Measured alone by | Origin of the new value |
|---|---|---|---|---|
| `index` | `"wixqa-001"`, splitting rule `line-pack-v1` | `"wixqa-002"`, splitting rule `title-line-pack-v1` | `20261130T085525Z-exp-title` | Spec 005: chosen as a starting point, no run |
| `reranking.enabled` | `false` | `"ce-minilm-l6-n50"` | `20261130T080441Z-exp-rerank-n50` | Spec 007: the owner's answer of 2026-11-30; N = 50 chosen as a starting point, no run |
| `retrieval.method` | absent, `null` | `"hybrid-rrf-v1"` | `20261130T093313Z-exp-hybrid` | Spec 006: the recipe, chosen as a starting point, no run; N = 50 per list chosen by the owner on 2026-11-30 from the depth check |
| `retrieval.top_k` | 5 | 10 | `20261130T004700Z-exp-k10` | Spec 004: chosen as a starting point, no run |

The pipeline config of the run is `evals/configs/exp-combination.json`. It differs from `evals/configs/baseline-001.json` in these four parameters and in its name, and in nothing else, and each value is that of its experiment config. The command finds the four experiment runs in the registry as the measuring runs of the four parameters, prints them before the first question and records them; the run check confirms them (constitution, Principle VI; spec, FR-003 to FR-007).

### How the four work together in one pipeline

Before this spec no merged spec defines how the hybrid method and a reranker work together: spec 006 sends the first k of the fused list to generation, spec 007 reranks the dense list, and since the merge of spec 006 a config that names both is refused (spec, "Clarifications"). For one question, the combined pipeline does this (spec, FR-009, FR-010):

1. **The index** is `wixqa-002`: the passages of `wixqa-001`, cut at the same places, with the article's title and a line feed before every passage after the first. Its vectors are those recorded by spec 005; nothing is embedded for the index.
2. **The question** is embedded once.
3. **Hybrid retrieval**, recipe `hybrid-rrf-v1`, steps 1 to 4: the dense list of the 50 passages most similar to the question, the keyword list of up to 50 passages that share word stems with the question, and their fusion by Reciprocal Rank Fusion with the constant 60, in the recipe's order. The keyword side is derived from the passage texts of `wixqa-002`, so the words of the titles take part in keyword search too. The fused list holds between 50 and 100 passages.
4. **The candidates**: the first 50 passages of the fused list. N = 50 is the number of candidates of recipe `ce-minilm-l6-n50`. The passages of the fused list after the 50th are neither scored nor passed on. These 50 are the retrieved list (constitution, Principle II).
5. **Reranking**, recipe `ce-minilm-l6-n50`: each of the 50 candidates is scored once with the question, from the passage text as `wixqa-002` stores it (with its title line), the pair cut at 512 tokens; the candidates are ordered by score, equal scores by the earlier place in the fused list.
6. **Generation**: the first k = 10 of that order are passed to generation in one request, each passage whole, in the layout of `baseline-001`. These 10 are the generation list.

**Why the reranker gets the first 50 of the fused list** (owner's answer to Q1 of 2026-11-30: option A). Each recipe is a named, fixed set of values, and each was measured alone with those values. Recipe `ce-minilm-l6-n50` scores 50 candidates; `hybrid-rrf-v1` makes lists of 50. Reading the reranker's "50 candidates from the search" as "the first 50 of the list that the method of the config makes" keeps both recipes as they were measured: for the dense method it is exactly what spec 007 did, and without a reranker the hybrid method does exactly what spec 006 did. The options that the owner chose from:

| Option | What the reranker gets | Effect on the rules | Every gold article among the candidates, on `wixqa-001` (diagnostic) |
|---|---|---|---|
| **A (chosen)** | The first 50 of the fused list | Both recipes keep their measured values; the run is a combination run under Principle VI | 179 of 200 |
| B | The whole fused list, 50 to 100 passages | A reranker with another number of candidates is a new recipe that was never measured alone; the run would be neither an experiment run nor a combination run, and no decision could cite it, until that recipe had its own experiment run against the baseline | 189 of 200 |
| C | The 50 dense candidates, as in spec 007 | The fused order would be thrown away before reranking, so the hybrid method would change nothing: the run would not hold the change it names | 186 of 200 |

The diagnostic column is counted from the depth check of spec 006 on `wixqa-001` and is not a run. A costs the reranker the gold articles of about 7 questions that the dense 50 hold (on `wixqa-001`); B would have gained about 3, at the price of a further experiment first.

**How it is recorded** (spec, FR-011, FR-012). The record keeps what specs 006 and 007 already keep, and nothing is added to an entry: for each question whose searches returned, the dense list and the keyword list before fusion; the 50 candidates as the retrieved list, each with its places in the two lists, its fused score and its reranker score; and the 10 passages of the generation list with their scores and their places among the candidates. The whole fused list, its length, the candidates and the reranked order can be restored from the record. The run check verifies the reranked order, as for every run with a reranker; the acceptance checks of the spec recompute the fused list from the record and verify that the candidates are its first 50 (spec, FR-013).

### Everything else that the four changes touch, without being parameters of their own

- **The retrieved list grows from 5 to 50 passages, the generation list from 5 to 10.** Both are recorded and both are measured.
- **The keyword side** is derived by the run itself from `wixqa-002` as restored from its dump, checked to hold exactly its 11,656 passages (the build record of `wixqa-002`), and not kept after the run, as in spec 006.
- **The reranker's files** are fetched and checked against the digests recorded by spec 007 before the first question; no key is needed for them.
- **The bound of a question.** It grows with k and with the longest passage. The bound allows for k of the longest passages in each of at most three generation requests, at 0.10 US dollar per million input tokens and one token per byte (spec 3, research.md, section 7), so it is linear in k times the bytes of the longest passage. From the recorded bounds: the title run records 0.00533676 against the baseline's 0.00527526 at k = 5, a growth of 0.00006150 = 3 × 5 × 41 × 0.10 ÷ 1,000,000, so the longest passage of `wixqa-002` is 41 bytes longer than that of `wixqa-001`. At k = 10 the same 41 bytes add 3 × 10 × 41 × 0.10 ÷ 1,000,000 = 0.00012300 to the bound of the k = 10 run, 0.00877476, which gives **0.00889776 US dollar**. The reranker and the keyword side call no provider and add nothing to it. The command prints the bound before the first question; AC-009 of the spec checks this value. The budget of 1.00 covers one question more than 100 times.
- **The largest request.** By the same arithmetic (spec 004, research.md, section 3, with the instructions of 356 bytes), the two recorded bounds at k = 5 and k = 10 give 257 bytes for the longest question of `golden-001` and 2,333 bytes for the longest passage of `wixqa-001` together with the longest url and 16. Counted as one token per byte, the upper limit of the input of one generation request is then 24,231 tokens at k = 10 on `wixqa-001`, and 24,231 + 10 × 41 = 24,641 tokens on `wixqa-002`. That is far within the 922,000 input tokens that the provider documents for `gpt-6-luna` (spec 004, research.md, "Facts checked on 2026-11-29", from the provider's model page; the plan checks it again). The largest generation request of the k = 10 run had 3,967 input tokens (counted from its `results.jsonl`).
- **The estimate of the cost of the run** (an estimate, not a measurement; the record gives the true numbers). From the token counts summed over the entries of the five records, at 0.10 and 0.50 US dollar per million input and output tokens of `gpt-6-luna` and 0.02 per million tokens of `text-embedding-3-small`:

  | Run | Input tokens of `gpt-6-luna` | Output tokens | Embedding tokens | Cost of answering (US dollars) |
  |---|---|---|---|---|
  | Baseline | 286,543 | 16,232 | 3,596 | 0.03684222 |
  | k = 10 | 558,894 | 18,691 | 3,596 | 0.06530682 |
  | Title | 302,489 | 16,481 | 3,596 | 0.03856132 |
  | Hybrid | 286,355 | 15,982 | 3,596 | 0.03669842 |
  | Reranker | 330,062 | 15,522 | 3,596 | 0.04083912 |

  Ten passages roughly double the input of generation (558,894 against 286,543 tokens). The title made the input 1.0557 times that of the baseline, the reranker 1.1519 times (it chose longer passages), the hybrid method 0.9993 times. The embedding of the questions stays 3,596 tokens, 0.00007192; the reranker and the keyword side cost nothing; the output is taken as that of the k = 10 run, 18,691 tokens, 0.0093455.
  - Low: the input of the k = 10 run, 558,894 tokens: about 0.0653 US dollar in all.
  - Middle: that input times the three factors, about 679,000 tokens: about 0.0773.
  - High: every request as long as twice the largest request of the baseline (2 × 2,285 tokens) plus 10 × 41 for the titles, 4,980 tokens, for 200 questions: 996,000 tokens, about 0.109.
  - So about 0.065 to 0.11 US dollar for the 200 questions, within the budget of 1.00. The run cannot spend more than 1.00: it stops at its budget. The index is not built again, so no index cost is paid; the reranker and the keyword side run on the runner and call no provider.
- **The latency** (an estimate). The median latency rose, against the baseline's 1.445 seconds, by 0.145 seconds with k = 10 (1.590), 0.198 with the title (1.643), 0.384 with the hybrid method (1.829) and 1.506 with the reranker (2.951). Added together, the median would be about 3.7 seconds, and the run about 12 to 15 minutes for the 200 questions, besides restoring the index and fetching the reranker's files. The timing check of spec 007 measured 2.0 to 2.5 seconds for scoring the 50 longest passages, far within the limit of 60 seconds.
- **The record grows.** The file `results.jsonl` of the baseline run takes 1,888,188 bytes; that of the k = 10 run 3,618,446 (its contexts 2,577,313); that of the hybrid run 4,685,502; that of the reranker run 4,367,568. This run keeps the two lists of the hybrid run, the 50 scored candidates of the reranker run and the contexts of ten passages, so its `results.jsonl` is expected at about 8 to 10 MB. This is an estimate.

Nothing else changes: the limit on output tokens stays 1,000, the time limit 60 seconds, the limit on model calls 4, the concurrency 1, and the instructions and the layout those of `baseline-001`.

## 3. Baseline

The baseline run is the run that `PROJECT.md` names in its line `- Baseline run:`.

| | |
|---|---|
| Baseline run | `20261129T223523Z-baseline` |
| Its pipeline config | `baseline-001` |
| Question set | `golden-001` (golden), fingerprint `c5c7e3997778cd85cfb824c4605e771354a9c929ec061e5c06a3b62ebb71a2fa` |
| Index | `wixqa-001` |

The numbers of the baseline that section 5 refers to, copied from `evals/runs/20261129T223523Z-baseline/summary.json`. The baseline has no reranker, so its retrieved list is its generation list and has the same numbers.

| Number | All questions | Single-article | Multi-article |
|---|---|---|---|
| Questions | 200 | 159 | 41 |
| `all_found` on the generation list | 118 of 200 (0.5900) | 105 of 159 (0.6604) | 13 of 41 (0.3171) |
| Mean `share_found` on the generation list | 0.6317 | 0.6604 | 0.5203 |
| `all_found` and mean `share_found` on the retrieved list | the same as on the generation list | the same | the same |
| Status counts | answered 167, no_answer 33, error 0, timeout 0, call_limit 0 | answered 138, no_answer 21 | answered 29, no_answer 12 |
| Cost of answering, total and per question (US dollars) | 0.03684222; 0.00018421 | 0.02900122; 0.00018240 | 0.00784100; 0.00019124 |
| Latency, median and 95th percentile (seconds) | 1.445; 2.047 | 1.421; 2.100 | 1.486; 1.990 |

The run spent 0.03684222 of its budget of 1.00, with no call counted at its bound and no answer cut off.

## 4. What is measured

- **The outcome the decision rests on:** the pairwise comparison of the baseline run (first) with the combination run (second) on `all_found` of the generation list (constitution, "Pairwise comparison"): gained and lost, each with the identifiers of its questions, and the questions left out. Gained and lost are also counted separately among the single-article and the multi-article questions, from those identifiers.
- **Reported next to it, not decided on:** mean `share_found` and `all_found` on both lists in the three breakdowns; for this run the retrieved list holds the 50 candidates, and its `all_found` is the most that the reranker could bring into the ten; the status counts, among them `no_answer` and `timeout`; the number of answers cut off; the cost of answering, total and per question, and what each run spent; the latency, median and 95th percentile. Both runs have concurrency 1, so their latencies are compared.
- **Reported next to the verdict, for information only** (owner's answer to Q2 of 2026-11-30): the pairwise comparison of the k = 10 experiment run `20261130T004700Z-exp-k10` (first) with the combination run (second), gained and lost with their questions. The two runs differ in three parameters, so this comparison is neither an experiment nor a combination and justifies no decision (constitution, Principle VI); it shows how the four changes together stand against the one change already adopted.
- **Read next to the verdict:** the measured difference between two runs of one config, from the repeat run `20261130T003933Z-baseline-repeat` of spec 004: no list changed, and 20 of the 200 questions changed status.
- **Not measured:** answer quality, until the judge of spec 4 is calibrated; the record keeps every context and answer, so the judge can score them later. Not measured either: which of the four changes caused any gained or lost question, and whether a part of the four, such as k = 10 with the reranker only, does better. Such a part would be another combination run, with a spec of its own.

## 5. Decision rule

The rule is applied only to a run that is complete, passes its check as a combination run on the baseline run, and differs from the baseline run in exactly the four parameters of section 2, each with the experiment run named there. Any other run is not compared, and no decision is taken on it.

The four changes taken together are **adopted** when both hold:

1. over all questions, gained is greater than lost, so that the share of questions with `all_found` = 1 on the generation list rises, and the sign test below gives *p* < 0.05;
2. among the multi-article questions, lost is not greater than gained.

Otherwise they are **not adopted**. The level 0.05 is the owner's decision of 2026-11-30 for the experiments of row 5a, chosen as a starting point, no run. This is the default rule of the experiment template, unchanged.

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

**Chance.** The golden set is one draw of questions, and a small difference between gained and lost can come from which questions happen to be in it: 3 gained and 0 lost give *p* = 0.25. The test bounds that risk only for this draw. How much two runs of the same config differ was measured once, by the repeat run `20261130T003933Z-baseline-repeat` (spec 004, experiment document, section 7.1): its lists were equal to those of the baseline run for all 200 questions, and 20 of the 200 questions had another status. The test does not cover that difference.

**Cost and latency** are reported next to the result and are not part of the rule. The cost is expected at about twice that of the baseline (section 2) and the median latency at about two and a half times. A set of changes that the rule adopts at a higher cost or a longer latency is named as such in the decision.

**What an adoption means.** An adoption records that the four changes, used together, find more questions with every gold article in the generation list than the baseline, at the measured cost and latency. It is a decision about the four together and about none of them alone (constitution, Principle VI): the decisions of specs 004 to 007 stand as recorded, three of the four changes stay not adopted on their own, and the baseline run stays `20261129T223523Z-baseline`. Because k = 10 alone gained 23 and lost 0, an adoption does not show that the other three add anything to it; the comparison with the k = 10 run (section 4) is read next to it for that reason. Which pipeline later work starts from (row 4, row 5b, row 6) is not decided by this document.

The decision is the owner's. The rule gives a verdict; the owner records the decision in section 8.

## 6. Runs

| Run | Identifier | Config | Status |
|---|---|---|---|
| Baseline | `20261129T223523Z-baseline` | `baseline-001` | Recorded; accepted by the owner on 2026-11-30 |
| Experiment, k = 10 | `20261130T004700Z-exp-k10` | `exp-k10` | Recorded, complete, passes its check as an experiment run on the baseline run (`retrieval.top_k`, 5 -> 10) |
| Experiment, title | `20261130T085525Z-exp-title` | `exp-title` | Recorded, complete, passes its check as an experiment run on the baseline run (`index`, `"wixqa-001"` -> `"wixqa-002"`) |
| Experiment, hybrid | `20261130T093313Z-exp-hybrid` | `exp-hybrid` | Recorded, complete, passes its check as an experiment run on the baseline run (`retrieval.method`, `null` -> `"hybrid-rrf-v1"`) |
| Experiment, reranker | `20261130T080441Z-exp-rerank-n50` | `exp-rerank-n50` | Recorded, complete, passes its check as an experiment run on the baseline run (`reranking.enabled`, `false` -> `"ce-minilm-l6-n50"`) |
| Repeat of the baseline | `20261130T003933Z-baseline-repeat` | `baseline-001` | Recorded; the measured difference between two runs of one config; not an experiment run |
| Combination | `20261130T162118Z-exp-combination` | `exp-combination` | Recorded, complete (200 of 200 questions asked), passes its check as a combination run on `20261129T223523Z-baseline` (`combination: 4 parameters`); GitHub Actions workflow run 46460788168 on commit 5f0828c, recorded in commit fa8f7b7; spent 0.07516042 of its budget of 1.00 |

The statuses of the recorded runs are those of the registry on `main` at commit `4103189`, whose check passes (6 runs, 0 failed). On the branch with the record (head fa8f7b7) the check of the registry passes with the combination run among them (7 runs, 0 failed).

- Combination run: `20261130T162118Z-exp-combination`
- Compared with: `20261129T223523Z-baseline`

Every attempt, also one that failed or stopped at its budget, is listed here with its identifier and its outcome. The run was made in one attempt; no attempt failed or stopped at its budget. It was started by the label `run:exp-combination` on commit 5f0828c, after `checks` (workflow run 46457275193) and `acceptance:full` (workflow run 46458974643) had ended green on that commit. The job log of the run printed `model files: matched`, `audit outcome: passed`, `keyword side: hybrid-rrf-v1, 11656 passages, configuration english`, `combination: 4 parameters`, the four lines `changed parameter: index, "wixqa-001" -> "wixqa-002", measured by 20261130T085525Z-exp-title`, `changed parameter: reranking.enabled, false -> "ce-minilm-l6-n50", measured by 20261130T080441Z-exp-rerank-n50`, `changed parameter: retrieval.method, null -> "hybrid-rrf-v1", measured by 20261130T093313Z-exp-hybrid` and `changed parameter: retrieval.top_k, 5 -> 10, measured by 20261130T004700Z-exp-k10`, then `reranking: ce-minilm-l6-n50, 50 candidates, first 10 to generation`, `bound of a question: 0.00889776`, `spent_usd: 0.07516042`, `record check: passed` and `run make: done`, and the step ended with exit code 0. The recording job added exactly the three files of `evals/runs/20261130T162118Z-exp-combination/` in one commit. `run.json` names the pipeline config `exp-combination`, the commit 5f0828c, `uncommitted_changes` `false`, `config.experiment` `null` and `config.combination` with the baseline run and the four changes and measuring runs of section 2; it records no call at the bound of a question and none above it.

## 7. Result

Every number below is copied from the output of these commands, typed on the branch with the record (head fa8f7b7): `python -m wixqa_rag run check` (`runs: 7`, `failed runs: 0`, `runs on held-out sets: 0`, `run check: passed`), `run check --run 20261130T162118Z-exp-combination` (`question set: golden-001 (golden)`, `questions: 200`, `baseline: 20261129T223523Z-baseline`, `combination: 4 parameters`, `run check: passed`, no line `incomplete run:`), `run compare --first 20261129T223523Z-baseline --second 20261130T162118Z-exp-combination`, `run compare --first 20261130T004700Z-exp-k10 --second 20261130T162118Z-exp-combination`, and `run report --run <id>` and `run report --run <id> --per-question` for the baseline run, the combination run and the k = 10 run. Numbers are written as `run report` prints them.

`run compare` compares the generation lists only. What it does not print was counted from the records, exactly, by reading the `--per-question` output and `results.jsonl` of the runs: a question has `all_found` = 1 on a list when every gold article of the question is among the article ids of that list. The count of gold articles of each question is the same in all three runs, and the gained and lost on the generation list counted this way are the identifiers that `run compare` printed. Counted this way: gained and lost among the single-article and the multi-article questions, the comparison on the retrieved lists, the questions whose status differs, the answers cut off, the places among the candidates of the passages sent to generation, and the tokens.

The section holds, in this order: 1. the measured difference between two runs of one config; 2. the result of the combination run against the baseline run; 3. the comparison with the k = 10 run, for information only.

### 7.1 The measured difference between two runs of one config

From spec 004, section 7.1: the repeat run `20261130T003933Z-baseline-repeat` is the config `baseline-001`, unchanged, on `golden-001`. `run compare --first 20261129T223523Z-baseline --second 20261130T003933Z-baseline-repeat`, typed again on this branch, prints `compared: 200`, `left out: 0`, `gained: 0`, `lost: 0` and `run compare: done`. Spec 004 records that the generation list, the retrieved list and the context of each question are equal in both runs, that 20 of the 200 questions changed status (9 from `answered` to `no_answer`, 11 the other way), that the cost of answering was 0.00025950 US dollar higher and the median latency 0.235 seconds higher. The rule of section 5 is not changed by it.

### 7.2 The combination run against the baseline run

**Comparison on the generation list**, the outcome the rule rests on (`python -m wixqa_rag run compare --first 20261129T223523Z-baseline --second 20261130T162118Z-exp-combination`):

| | All questions | Single-article | Multi-article |
|---|---|---|---|
| Compared | 200 | 159 | 41 |
| Left out | 0 | 0 | 0 |
| Gained | 30: `wixqa_expertwritten-012`, `wixqa_expertwritten-028`, `wixqa_expertwritten-037`, `wixqa_expertwritten-038`, `wixqa_expertwritten-077`, `wixqa_expertwritten-117`, `wixqa_expertwritten-131`, `wixqa_expertwritten-132`, `wixqa_expertwritten-135`, `wixqa_expertwritten-163`, `wixqa_expertwritten-176`, `wixqa_expertwritten-183`, `wixqa_simulated-019`, `wixqa_simulated-028`, `wixqa_simulated-037`, `wixqa_simulated-045`, `wixqa_simulated-070`, `wixqa_simulated-075`, `wixqa_simulated-078`, `wixqa_simulated-086`, `wixqa_simulated-093`, `wixqa_simulated-095`, `wixqa_simulated-141`, `wixqa_simulated-145`, `wixqa_simulated-154`, `wixqa_simulated-163`, `wixqa_simulated-171`, `wixqa_simulated-174`, `wixqa_simulated-180`, `wixqa_simulated-184` | 25 | 5: `wixqa_expertwritten-012`, `wixqa_expertwritten-028`, `wixqa_simulated-019`, `wixqa_simulated-045`, `wixqa_simulated-154` |
| Lost | 11: `wixqa_expertwritten-013`, `wixqa_expertwritten-026`, `wixqa_expertwritten-059`, `wixqa_expertwritten-078`, `wixqa_expertwritten-136`, `wixqa_expertwritten-191`, `wixqa_simulated-040`, `wixqa_simulated-053`, `wixqa_simulated-081`, `wixqa_simulated-104`, `wixqa_simulated-143` | 8 | 3: `wixqa_expertwritten-013`, `wixqa_expertwritten-059`, `wixqa_simulated-040` |

**Comparison on the retrieved list** (counted from the records; not decided on). The baseline's retrieved list is its five passages, the combination run's the 50 candidates, the first 50 of the fused list:

| | All questions | Single-article | Multi-article |
|---|---|---|---|
| Compared | 200 | 159 | 41 |
| Gained | 63 | 44 | 19 |
| Lost | 0 | 0 | 0 |

So 63 of the 82 questions that the baseline missed have every gold article among the 50 candidates (44 single-article, 19 multi-article), and 19 do not. Every one of the 11 lost questions still has every gold article among its 50 candidates: the reranker placed one below the tenth place. Over all 200 questions, 44 have every gold article among the 50 candidates but not among the ten passages sent to generation.

**Both runs side by side** (from `run report`; the column of the k = 10 run is information only and is not part of the rule):

| Number | Baseline | Combination | k = 10 run `20261130T004700Z-exp-k10`, information only |
|---|---|---|---|
| `all_found` on the generation list, all / single / multi | 118 of 200 (0.5900) / 105 of 159 (0.6604) / 13 of 41 (0.3171) | 137 of 200 (0.6850) / 122 of 159 (0.7673) / 15 of 41 (0.3659) | 141 of 200 (0.7050) / 125 of 159 (0.7862) / 16 of 41 (0.3902) |
| Mean `share_found` on the generation list, all / single / multi | 0.6317 / 0.6604 / 0.5203 | 0.7433 / 0.7673 / 0.6504 | 0.7525 / 0.7862 / 0.6220 |
| `all_found` on the retrieved list, all / single / multi | 118 of 200 (0.5900) / 105 of 159 (0.6604) / 13 of 41 (0.3171) | 181 of 200 (0.9050) / 149 of 159 (0.9371) / 32 of 41 (0.7805) | 141 of 200 (0.7050) / 125 of 159 (0.7862) / 16 of 41 (0.3902) |
| Mean `share_found` on the retrieved list, all / single / multi | 0.6317 / 0.6604 / 0.5203 | 0.9233 / 0.9371 / 0.8699 | 0.7525 / 0.7862 / 0.6220 |
| Status counts, all questions | answered 167, no_answer 33, error 0, timeout 0, call_limit 0 | answered 173, no_answer 27, error 0, timeout 0, call_limit 0 | answered 178, no_answer 22, error 0, timeout 0, call_limit 0 |
| Answers cut off | 0 | 0 | 0 |
| Cost of answering, total and per question (US dollars) | 0.03684222; 0.00018421 | 0.07516042; 0.00037580 | 0.06530682; 0.00032653 |
| What the run spent, of its budget (US dollars) | 0.03684222 of 1.00 | 0.07516042 of 1.00 | 0.06530682 of 1.00 |
| Latency, median and 95th percentile (seconds) | 1.445; 2.047 | 4.066; 9.509 | 1.590; 2.262 |

Among the single-article questions the status counts are answered 138, no_answer 21 in the baseline run and answered 138, no_answer 21 in the combination run; among the multi-article questions answered 29, no_answer 12 and answered 35, no_answer 6. The cost of answering is 0.02900122 (single-article) and 0.00784100 (multi-article) US dollar in the baseline run, 0.05908322 and 0.01607720 in the combination run. The latency, median and 95th percentile, is 1.421 and 2.100 seconds (single-article) and 1.486 and 1.990 (multi-article) in the baseline run, 3.940 and 10.356, and 4.269 and 8.180 in the combination run. No question ended as `error`, `timeout`, `call_limit` or `not_asked` in any of the three runs.

**What the reranker did with the candidates** (counted from `reranked` in the record). Of the 2,000 passages sent to generation (10 for each of 200 questions), 1,066 were among the first ten of the fused list, 445 at places 11 to 20 and 489 at places 21 to 50. Every fused list held between 68 and 100 passages, so the passages after the 50th of each were neither scored nor passed on (section 2, step 4). The count of gold articles found on the generation list rose for 39 questions (25 single-article, 14 multi-article) and fell for 13 (8 single-article, 5 multi-article) against the baseline run.

**Cost, tokens and latency.** The cost of answering is 2.04 times that of the baseline run (0.07516042 ÷ 0.03684222), 0.03831820 US dollar more, within the estimate of 0.065 to 0.11 of section 2 and below its middle of about 0.0773. The embedding tokens are the same, 3,596; the input tokens of `gpt-6-luna` rose from 286,543 to 662,740 (against about 679,000 in the middle estimate) and its output tokens from 16,232 to 17,629; the contexts hold 3,068,158 bytes against 1,273,524. The largest generation request had 4,366 input tokens, far below the upper limit of 24,641 of section 2. The bound of a question that the run records is 0.00889776 US dollar, as section 2 computed; no call was counted at its bound. The median latency is 4.066 seconds, 2.81 times that of the baseline run and above the estimate of about 3.7 seconds of section 2; the 95th percentile is 9.509 seconds, 4.65 times that of the baseline run; no question timed out. `results.jsonl` takes 9,805,104 bytes, within the estimate of 8 to 10 MB.

**Questions whose status differs** (from `--per-question` of both runs): 28 of the 200, 11 from `answered` to `no_answer` and 17 from `no_answer` to `answered`. Of the 30 gained questions, 24 are `answered` in the combination run and 6 `no_answer`; of the 11 lost, 8 `answered` and 3 `no_answer`.

**The sign test.** *n* = gained + lost = 30 + 11 = 41. *p* = min(1, 2 × Σ C(41, *i*) ÷ 2^41, *i* = 0 to 11) = 2 × 4,754,293,704 ÷ 2,199,023,255,552 = 594,286,713 ÷ 137,438,953,472 ≈ 0.0043, below 0.05.

**Verdict of the rule of section 5:** met, so the rule gives "adopted", because both conditions hold: over all questions gained (30) is greater than lost (11), and the sign test gives *p* ≈ 0.0043, below 0.05; among the multi-article questions lost (3) is not greater than gained (5). The verdict is about the four changes taken together and about none of them alone (constitution, Principle VI): it attributes no gained or lost question to any one change, and the decisions of specs 004 to 007 stand as recorded. The set reaches this at about twice the cost of answering of the baseline run and at 2.81 times its median latency (section 5, "Cost and latency"). The decision is the owner's (section 8).

**Read next to the verdict.** Between two runs of one config no list changed (7.1), so on this evidence the 30 gained and the 11 lost questions come from the four changes together, not from a difference between two runs. The hypothesis of section 1 held over all questions and among the multi-article questions. Section 1 also said that the rule can be met even if the other three changes take away part of what k = 10 gave; 7.3 shows how the set stands against the k = 10 run. The rise of `answered` from 167 to 173 is not decided on: between two runs of one config 20 statuses already changed (7.1), and no judge has scored any answer.

### 7.3 The comparison with the k = 10 run, information only

The k = 10 experiment run `20261130T004700Z-exp-k10` and the combination run differ in three parameters, so this comparison is neither an experiment nor a combination: it is information only and decides nothing, and it changes no decision of spec 004 or of any other experiment (constitution, Principle VI; spec, FR-024). The comparison is (`python -m wixqa_rag run compare --first 20261130T004700Z-exp-k10 --second 20261130T162118Z-exp-combination`):

| | All questions | Single-article | Multi-article |
|---|---|---|---|
| Compared | 200 | 159 | 41 |
| Left out | 0 | 0 | 0 |
| Gained | 14: `wixqa_expertwritten-012`, `wixqa_expertwritten-028`, `wixqa_expertwritten-038`, `wixqa_expertwritten-077`, `wixqa_expertwritten-117`, `wixqa_expertwritten-131`, `wixqa_expertwritten-176`, `wixqa_expertwritten-183`, `wixqa_simulated-019`, `wixqa_simulated-037`, `wixqa_simulated-070`, `wixqa_simulated-075`, `wixqa_simulated-154`, `wixqa_simulated-163` | 10 | 4: `wixqa_expertwritten-012`, `wixqa_expertwritten-028`, `wixqa_simulated-019`, `wixqa_simulated-154` |
| Lost | 18: `wixqa_expertwritten-013`, `wixqa_expertwritten-026`, `wixqa_expertwritten-044`, `wixqa_expertwritten-059`, `wixqa_expertwritten-072`, `wixqa_expertwritten-078`, `wixqa_expertwritten-136`, `wixqa_expertwritten-169`, `wixqa_expertwritten-191`, `wixqa_simulated-022`, `wixqa_simulated-040`, `wixqa_simulated-053`, `wixqa_simulated-081`, `wixqa_simulated-104`, `wixqa_simulated-112`, `wixqa_simulated-113`, `wixqa_simulated-143`, `wixqa_simulated-156` | 13 | 5: `wixqa_expertwritten-013`, `wixqa_expertwritten-059`, `wixqa_expertwritten-072`, `wixqa_expertwritten-169`, `wixqa_simulated-040` |

On the retrieved list (counted from the records), where the k = 10 run's list is its ten passages and the combination run's the 50 candidates: gained 40 (24 single-article, 16 multi-article), lost 0.

How the two comparisons fit (counted from `--per-question` of the three runs): of the 23 questions that the k = 10 run gained against the baseline run, the combination run also gained 16 and did not gain 7; it gained 14 further questions that the k = 10 run did not; and the 11 questions that it lost against the baseline run were all kept by the k = 10 run, which lost none. So against the k = 10 run it gained 14 and lost 7 + 11 = 18. The sign test, computed the same way only to show the size: *n* = 14 + 18 = 32, *p* = 2 × 1,281,220,733 ÷ 4,294,967,296 = 1,281,220,733 ÷ 2,147,483,648 ≈ 0.5966. So, on these 200 questions, the difference between the combination run and the k = 10 run (137 against 141 with every gold article in the generation list) cannot be told from chance, in either direction. The combination run cost 1.15 times as much as the k = 10 run (0.07516042 against 0.06530682 US dollar) and its median latency is 2.56 times as long (4.066 against 1.590 seconds). With 200 questions, 41 of them multi-article, a difference of a few questions between two runs cannot be told from chance by this test; a check on more questions would need a spec of its own.

## 8. Decision

**Not adopted**, by the owner on 2026-11-30, although the rule of section 5 is met. The decision is about the four changes taken together (`index` `"wixqa-001"` -> `"wixqa-002"`, `reranking.enabled` `false` -> `"ce-minilm-l6-n50"`, `retrieval.method` `null` -> `"hybrid-rrf-v1"`, `retrieval.top_k` 5 -> 10) and about none of them alone (constitution, Principle VI).

The rule's verdict: the combination run `20261130T162118Z-exp-combination` (GitHub Actions workflow run 46460788168), compared with the baseline run `20261129T223523Z-baseline`, gained 30 and lost 11 (sign test *n* = 41, *p* ≈ 0.0043; among the multi-article questions gained 5, lost 3), so both conditions of the rule hold. It is read next to the repeat run `20261130T003933Z-baseline-repeat` of spec 004 (gained 0, lost 0).

The owner's reason for not adopting the set: the comparison with the k = 10 experiment run `20261130T004700Z-exp-k10`, read next to the verdict as section 5 foresees, shows that the three other changes add nothing that can be told from chance (137 against 141 questions with every gold article in the generation list; gained 14, lost 18, *p* ≈ 0.5966), while the set is about 2.5 times slower (median latency 4.066 against 1.590 seconds) and about 15% dearer (cost of answering 0.07516042 against 0.06530682 US dollar for the 200 questions). That comparison justifies no decision about any one change, and none is taken from it: it is the reason the owner gives for the decision about the set as a whole. The owner was told before deciding that with 200 questions, 41 of them multi-article, small differences cannot be told apart, and that a check on more questions would be a spec of its own.

What stands: the decisions of the four experiments as recorded, each on its own experiment run against the same baseline run: k = 10 adopted (`20261130T004700Z-exp-k10`), the title (`20261130T085525Z-exp-title`), the hybrid method (`20261130T093313Z-exp-hybrid`) and the reranker (`20261130T080441Z-exp-rerank-n50`) not adopted. The baseline stays `20261129T223523Z-baseline`. Answer quality was not measured; the record keeps every context and answer for the judge of spec 4.

Justified by run `20261130T162118Z-exp-combination`, compared with run `20261129T223523Z-baseline` (constitution, Principle X).

## Amendments

None.

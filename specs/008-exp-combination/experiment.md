# Experiment: The combination run, the four retrieval changes together

**Spec**: [`specs/008-exp-combination/spec.md`](spec.md)

**Created**: 2026-11-30

**Status**: Planned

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
| Combination | not made yet | `exp-combination` | Not made |

The statuses of the recorded runs are those of the registry on `main` at commit `4103189`, whose check passes (6 runs, 0 failed).

- Combination run: not made yet
- Compared with: `20261129T223523Z-baseline`

Every attempt, also one that failed or stopped at its budget, is listed here with its identifier and its outcome.

## 7. Result

Not made yet. Written after the run, as the experiment template says, with: the comparison with the baseline run over all, single-article and multi-article questions; both runs side by side on both lists; the sign test; the verdict of section 5, stated to be about the four changes taken together; the comparison with the k = 10 run, for information only; and the measured difference between two runs of one config. Every number is copied from the records or from the output of a command named next to it.

## 8. Decision

Not decided yet. The decision will name the combination run, the baseline run, the four experiment runs and the repeat run of spec 004.

## Amendments

None.

# Experiment: More passages (k = 10)

**Spec**: [`specs/004-exp-more-passages/spec.md`](spec.md)

**Created**: 2026-11-30

**Status**: Planned

Experiment 1 of the owner's plan of 2026-11-30 (`PROJECT.md`, "Decided"; row 5a of "Spec order"). Sections 1 to 6 are approved with the spec, before the run, and are not changed after it except by an amendment that the owner approves. Sections 7 and 8 are written after the run.

## 1. Hypothesis

At k = 5 the generation list of a baseline question holds 4.5 distinct articles on average: of the 200 questions of `golden-001`, 123 have five distinct articles in it, 57 four, 17 three and 3 two (counted from `evals/runs/20261129T223523Z-baseline/results.jsonl`). 82 of the 200 questions miss at least one gold article, and among the 41 multi-article questions 28 do. Passing ten passages instead of five gives the generator more articles, so more questions have every gold article in their generation list. The effect is expected to be largest among the multi-article questions, which need two articles or more.

Because the search is exact and the order of equal similarities is fixed, the ten passages of a question start with the five of the baseline, in the same order, as long as the question's vector is the same in both runs. So a question is not expected to lose a gold article; a loss would point to a question vector that differs between the two runs. The cost is expected to rise by about three quarters (section 2).

The hypothesis is wrong if gained is not greater than lost: then the missing gold articles lie beyond the tenth passage, or nowhere near the question in the embedding space, and more passages do not reach them.

## 2. The one change

| Parameter (dotted path in `config` of `run.json`) | Value in the baseline run | Value in this experiment | Origin of the new value |
|---|---|---|---|
| `retrieval.top_k` | `5` | `10` | Chosen as a starting point, no run: twice the baseline's value |

The pipeline config of the experiment is `evals/configs/exp-k10.json`. It differs from `evals/configs/baseline-001.json` in this parameter and in its name, and in nothing else. The run check confirms it (constitution, Principle VI). All ten passages are passed to generation, each whole, in the order retrieved, as at k = 5; nothing reorders or cuts them, so the retrieved list and the generation list are again the same list.

What else changes with k, without being a parameter of its own:

- **The bound of a question.** The baseline run records 0.00527526 US dollar. The bound allows for k of the longest passages in each generation request, at most three generation requests per question (limit of 4 calls, one of them the embedding), at 0.10 US dollar per million input tokens and one token per byte (spec 3, research.md, section 7). Five more passages add 3 × 5 × *P* × 0.10 ÷ 1,000,000, where *P* is the bytes of the longest passage of `wixqa-001` plus those of the longest article url plus 16. The recorded bound gives 150 × *P* + 32 × *Q* = 358,174, with *Q* the bytes of the longest question of `golden-001`; for any *Q* of at least 32 bytes, *P* is at most 2,381. So the bound of a question at k = 10 is at most 0.00527526 + 0.0000015 × 2,381 = 0.00884676 US dollar. The command prints the exact number before the first question. The budget of 1.00 covers it more than 100 times.
- **The largest request.** By the same arithmetic the upper limit of the input of one generation request, counted as one token per byte, grows from at most 12,581 to at most 24,486. The true count is lower: the baseline's largest generation request had 2,285 input tokens. The plan checks that 24,486 tokens fit within the input limit that the provider documents for `gpt-6-luna`; the repository does not record that limit today.
- **The size of the record.** `results.jsonl` of the baseline run is 1,888,188 bytes, most of it the contexts. With contexts about twice as long, the record of the experiment run is expected at about 3.5 MB. This is an estimate.
- **The estimate of the cost** (an estimate, not a measurement; the record of the run gives the true numbers). The baseline run reports, summed over its 200 entries, 286,543 input and 16,232 output tokens of `gpt-6-luna` and 3,596 tokens of `text-embedding-3-small`: 0.0286543 + 0.0081160 + 0.0000719 = 0.0368422 US dollar, the cost it records.
  - Embedding: the same questions, so the same 3,596 tokens: 0.0000719.
  - Output: assumed unchanged, 16,232 tokens: 0.0081160. If every answer reached the limit of 1,000 tokens, output would cost 200 × 1,000 × 0.50 ÷ 1,000,000 = 0.1000.
  - Input, high: every input token doubles, 2 × 286,543 = 573,086 tokens: 0.0573086.
  - Input, low: only the passages double. The rest of a request (the instructions, 356 bytes, about 85 tokens; the question, about 18 tokens, the average of the embedding counts; the fixed words of the layout) is taken as about 110 tokens, 22,000 for 200 requests. 22,000 + 2 × (286,543 − 22,000) = 551,086 tokens: 0.0551086.
  - Total: 0.0632965 to 0.0654965, about 0.063 to 0.065 US dollar for the 200 questions, about 0.00032 per question, about 1.7 to 1.8 times the baseline. Both figures assume that the passages ranked 6 to 10 are as long on average as those ranked 1 to 5.
  - The repeat run of section 4 is the config of the baseline on the same questions, so its cost is estimated at the baseline's, about 0.037. Both paid runs together: about 0.100 to 0.102 US dollar, each run within its own budget of 1.00.

Nothing else changes: the limit on output tokens stays 1,000, the time limit 60 seconds, the limit on model calls 4, the concurrency 1, and the instructions and the layout those of `baseline-001`.

## 3. Baseline

The baseline run is the run that `PROJECT.md` names in its line `- Baseline run:`.

| | |
|---|---|
| Baseline run | `20261129T223523Z-baseline` |
| Its pipeline config | `baseline-001` |
| Question set | `golden-001` (golden), fingerprint `c5c7e3997778cd85cfb824c4605e771354a9c929ec061e5c06a3b62ebb71a2fa` |
| Index | `wixqa-001` |

The numbers of the baseline that section 5 refers to, copied from `evals/runs/20261129T223523Z-baseline/summary.json`. At k = 5 nothing reorders the list, so the retrieved list has the same numbers.

| Number | All questions | Single-article | Multi-article |
|---|---|---|---|
| Questions | 200 | 159 | 41 |
| `all_found` on the generation list | 118 of 200 (0.5900) | 105 of 159 (0.6604) | 13 of 41 (0.3171) |
| Mean `share_found` on the generation list | 0.6317 | 0.6604 | 0.5203 |
| Status counts | answered 167, no_answer 33, error 0, timeout 0, call_limit 0 | answered 138, no_answer 21 | answered 29, no_answer 12 |
| Cost of answering, total and per question (US dollars) | 0.03684222; 0.00018421 | 0.02900122; 0.00018240 | 0.00784100; 0.00019124 |
| Latency, median and 95th percentile (seconds) | 1.445; 2.047 | 1.421; 2.100 | 1.486; 1.990 |

The run spent 0.03684222 of its budget of 1.00, with no call counted at its bound and no answer cut off.

## 4. What is measured

- **The outcome the decision rests on:** the pairwise comparison of the baseline run (first) with the experiment run (second) on `all_found` of the generation list: gained and lost, each with the identifiers of its questions, and the questions left out. Gained and lost are also counted among the single-article and the multi-article questions, from those identifiers.
- **Reported next to it, not decided on:** mean `share_found` and `all_found` on both lists in the three breakdowns; the status counts, among them `no_answer`; the number of answers cut off; the cost of answering, total and per question, and what each run spent; the latency, median and 95th percentile. Both runs have concurrency 1, so their latencies are compared.
- **The difference between two runs of one config** (owner's answer of 2026-11-30): before the decision, the config `baseline-001` is run once more on `golden-001`, named `baseline-repeat`, and compared with the baseline run in the same way. Nothing differs between the two configs, so whatever differs between the two runs is the difference that the providers produce on their own: a question vector that is not exactly the same, an answer that is worded otherwise, a different latency. With exact search and the same question vectors, gained and lost are expected to be 0. The repeat run is not an experiment run and not a baseline. Its result is recorded in section 7 and read next to the verdict; it does not change the rule of section 5.
- **Not measured:** answer quality. No judge exists before spec 4, so whether the answers at k = 10 are better or worse than at k = 5 is not known from this experiment. A fall in `no_answer` would mean that the model answered more often, not that it answered correctly. Both records keep every context and every answer, so the judge of spec 4 can score them later.

## 5. Decision rule

The rule is applied only to a run that is complete, passes its check, and differs from the baseline run in `retrieval.top_k` alone. Any other run is not compared, and no decision is taken on it.

The change is **adopted** when both hold:

1. over all questions, gained is greater than lost, so that the share of questions with `all_found` = 1 on the generation list rises, and the sign test below gives *p* < 0.05;
2. among the multi-article questions, lost is not greater than gained.

Otherwise it is **not adopted**. Owner's decision of 2026-11-30 (answer "B"); the level 0.05 is chosen as a starting point, no run.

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

**Chance.** The golden set is one draw of questions, and a small difference between gained and lost can come from which questions happen to be in it: 3 gained and 0 lost give *p* = 0.25. The test bounds that risk only for this draw. No run has measured how much the lists of two runs of the same config differ, and the test does not cover that.

**Cost and latency** are reported next to the result and are not part of the rule. The estimate of section 2 is about 1.7 to 1.8 times the cost of the baseline. A change that the rule adopts at a higher cost is named as such in the decision.

**What an adoption means.** Each experiment of row 5a is compared with the baseline run, and an adopted change does not become the starting point of the next experiment (`PROJECT.md`, "Decided", 2026-11-30). An adoption here records that k = 10 finds more gold articles than k = 5 at the measured cost. The run that combines the four experiments has a spec of its own, which says how it uses the decisions of the four.

The decision is the owner's. The rule gives a verdict; the owner records the decision in section 8.

## 6. Runs

| Run | Identifier | Config | Status |
|---|---|---|---|
| Baseline | `20261129T223523Z-baseline` | `baseline-001` | Recorded; accepted by the owner on 2026-11-30 |
| Experiment | not made yet | `exp-k10` | Not made |
| Repeat of the baseline | not made yet | `baseline-001` | Not made |

- Experiment run: not made yet
- Compared with: `20261129T223523Z-baseline`
- Repeat run: not made yet

Every attempt, also one that failed or stopped at its budget, is listed here with its identifier and its outcome.

## 7. Result

Not measured yet: neither run has been made.

When they are, this section holds, in this order:

1. **The measured difference between two runs of one config**: the comparison of the baseline run with the repeat run (compared, left out, gained and lost with their questions), the questions whose status differs, and the status counts, among them `no_answer`, the cost and the latency of both runs. It is recorded before the decision.
2. **The result of k = 10**: the tables of the comparison and of both runs side by side, and the verdict of the rule of section 5.

## 8. Decision

The decision names the experiment run, the baseline run and the repeat run.

Not decided yet.

## Amendments

None.

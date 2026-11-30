# Experiment: More passages (k = 10)

**Spec**: [`specs/004-exp-more-passages/spec.md`](spec.md)

**Created**: 2026-11-30

**Status**: Decided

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
| Repeat of the baseline | `20261130T003933Z-baseline-repeat` | `baseline-001` | Recorded, complete (200 of 200 questions asked), passes its check; GitHub Actions workflow run 46330154427, recorded in commit 303000a; spent 0.03710172 of its budget of 1.00 |
| Experiment | `20261130T004700Z-exp-k10` | `exp-k10` | Recorded, complete (200 of 200 questions asked), passes its check as an experiment run on `20261129T223523Z-baseline` (`retrieval.top_k`, 5 -> 10); GitHub Actions workflow run 46330899788, recorded in commit 83b36fd; spent 0.06530682 of its budget of 1.00 |

- Experiment run: `20261130T004700Z-exp-k10`
- Compared with: `20261129T223523Z-baseline`
- Repeat run: `20261130T003933Z-baseline-repeat`

Every attempt, also one that failed or stopped at its budget, is listed here with its identifier and its outcome. Each run was made in one attempt; no attempt failed or stopped at its budget.

## 7. Result

Every number below is copied from the output of these commands, typed on the branch with the three records (head 83b36fd): `python -m wixqa_rag run check` (`runs: 3`, `failed runs: 0`, `run check: passed`), `run check --run` for each new run (both `run check: passed`), `run compare --first 20261129T223523Z-baseline --second <run>` for each new run, and `run report --run <id>` and `run report --run <id> --per-question` for the three runs. Gained and lost among the single-article and the multi-article questions are counted from the identifiers that `run compare` printed and the number of gold articles that `--per-question` shows for each question. Numbers are written as `run report` prints them.

The section holds, in this order: 1. the measured difference between two runs of one config; 2. the result of k = 10.

### 7.1 The measured difference between two runs of one config

The repeat run `20261130T003933Z-baseline-repeat` is the config `baseline-001`, unchanged, on `golden-001`; it names no baseline (`config.experiment` is `null`). It is compared with the baseline run `20261129T223523Z-baseline`, the baseline first.

**Comparison** (`python -m wixqa_rag run compare --first 20261129T223523Z-baseline --second 20261130T003933Z-baseline-repeat`):

| | All questions | Single-article | Multi-article |
|---|---|---|---|
| Compared | 200 | 159 | 41 |
| Left out | 0 | 0 | 0 |
| Gained | 0 | 0 | 0 |
| Lost | 0 | 0 | 0 |

**The lists.** No question changed its outcome on `all_found`, and `run report --per-question` gives the same count of gold articles found, of the same number, on the generation list and on the retrieved list for each of the 200 questions in both runs. Read from the two `results.jsonl` files, not from a command: the generation list, the retrieved list and the context of each of the 200 questions are equal in both runs, passage for passage; the recorded similarities differ in 59 of the 200 questions, by at most 0.0004, which changed no list.

**The questions whose status differs** (from `run report --per-question` of both runs): 20 of the 200.

- `answered` in the baseline run, `no_answer` in the repeat run (9): `wixqa_expertwritten-079`, `wixqa_expertwritten-132`, `wixqa_expertwritten-150`, `wixqa_expertwritten-198`, `wixqa_simulated-033`, `wixqa_simulated-105`, `wixqa_simulated-149`, `wixqa_simulated-164`, `wixqa_simulated-167`.
- `no_answer` in the baseline run, `answered` in the repeat run (11): `wixqa_expertwritten-059`, `wixqa_expertwritten-176`, `wixqa_simulated-028`, `wixqa_simulated-062`, `wixqa_simulated-064`, `wixqa_simulated-070`, `wixqa_simulated-074`, `wixqa_simulated-089`, `wixqa_simulated-115`, `wixqa_simulated-174`, `wixqa_simulated-183`.

So with the same lists and the same contexts, the status `no_answer` fell on a different set of questions: 20 questions changed status, 9 one way and 11 the other, and the count of `no_answer` went from 33 to 31.

**Both runs side by side** (from `run report`):

| Number | Baseline | Repeat |
|---|---|---|
| `all_found` on the generation list, all / single / multi | 118 of 200 (0.5900) / 105 of 159 / 13 of 41 | 118 of 200 (0.5900) / 105 of 159 / 13 of 41 |
| Mean `share_found` on the generation list, all / single / multi | 0.6317 / 0.6604 / 0.5203 | 0.6317 / 0.6604 / 0.5203 |
| Status counts, all questions | answered 167, no_answer 33, error 0, timeout 0, call_limit 0 | answered 169, no_answer 31, error 0, timeout 0, call_limit 0 |
| Answers cut off | 0 | 0 |
| Cost of answering, total and per question (US dollars) | 0.03684222; 0.00018421 | 0.03710172; 0.00018551 |
| What the run spent, of its budget (US dollars) | 0.03684222 of 1.00 | 0.03710172 of 1.00 |
| Latency, median and 95th percentile (seconds) | 1.445; 2.047 | 1.680; 2.469 |

Among the single-article questions the status counts are the same in both runs (answered 138, no_answer 21); among the multi-article questions they are answered 29, no_answer 12 in the baseline run and answered 31, no_answer 10 in the repeat run.

This is the measured difference between two runs of one config: on the lists, none; on the statuses, 20 of the 200 questions; on the cost, 0.00025950 US dollar more for the repeat run; on the latency, a median 0.235 seconds higher. The rule of section 5 is not changed by it.

### 7.2 The result of k = 10

**Comparison** (`python -m wixqa_rag run compare --first 20261129T223523Z-baseline --second 20261130T004700Z-exp-k10`):

| | All questions | Single-article | Multi-article |
|---|---|---|---|
| Compared | 200 | 159 | 41 |
| Left out | 0 | 0 | 0 |
| Gained | 23: `wixqa_expertwritten-037`, `wixqa_expertwritten-044`, `wixqa_expertwritten-072`, `wixqa_expertwritten-132`, `wixqa_expertwritten-135`, `wixqa_expertwritten-163`, `wixqa_expertwritten-169`, `wixqa_simulated-022`, `wixqa_simulated-028`, `wixqa_simulated-045`, `wixqa_simulated-078`, `wixqa_simulated-086`, `wixqa_simulated-093`, `wixqa_simulated-095`, `wixqa_simulated-112`, `wixqa_simulated-113`, `wixqa_simulated-141`, `wixqa_simulated-145`, `wixqa_simulated-156`, `wixqa_simulated-171`, `wixqa_simulated-174`, `wixqa_simulated-180`, `wixqa_simulated-184` | 20 | 3: `wixqa_expertwritten-072`, `wixqa_expertwritten-169`, `wixqa_simulated-045` |
| Lost | 0 | 0 | 0 |

**Both runs side by side** (from `run report`):

| Number | Baseline | Experiment |
|---|---|---|
| `all_found` on the generation list, all / single / multi | 118 of 200 (0.5900) / 105 of 159 / 13 of 41 | 141 of 200 (0.7050) / 125 of 159 / 16 of 41 |
| Mean `share_found` on the generation list, all / single / multi | 0.6317 / 0.6604 / 0.5203 | 0.7525 / 0.7862 / 0.6220 |
| Status counts, all questions | answered 167, no_answer 33, error 0, timeout 0, call_limit 0 | answered 178, no_answer 22, error 0, timeout 0, call_limit 0 |
| Answers cut off | 0 | 0 |
| Cost of answering, total and per question (US dollars) | 0.03684222; 0.00018421 | 0.06530682; 0.00032653 |
| What the run spent, of its budget (US dollars) | 0.03684222 of 1.00 | 0.06530682 of 1.00 |
| Latency, median and 95th percentile (seconds) | 1.445; 2.047 | 1.590; 2.262 |

The retrieved list has the same numbers as the generation list in both runs, since nothing reorders or cuts the passages. Among the single-article questions the status counts are answered 138, no_answer 21 in the baseline run and answered 143, no_answer 16 at k = 10; among the multi-article questions answered 29, no_answer 12 and answered 35, no_answer 6. The bound of a question that the experiment run records is 0.00877476 US dollar, within the upper limit of 0.00884676 in section 2. The cost of answering is 1.77 times that of the baseline run (0.06530682 ÷ 0.03684222), within the estimate of section 2 (0.063 to 0.065 US dollar).

**The sign test.** *n* = gained + lost = 23 + 0 = 23. *p* = min(1, 2 × C(23, 0) ÷ 2^23) = 2 ÷ 8,388,608 ≈ 0.00000024, below 0.05.

**Verdict of the rule of section 5:** adopted by the rule, because both conditions hold: over all questions gained (23) is greater than lost (0) and the sign test gives *p* ≈ 0.00000024 < 0.05; among the multi-article questions lost (0) is not greater than gained (3). The change is adopted at a higher cost: the cost of answering rose from 0.03684222 to 0.06530682 US dollar for the 200 questions. The decision is the owner's (section 8).

**Read next to the verdict.** The repeat run (7.1) changed no list, so on this evidence the 23 gained questions come from the five more passages, not from a difference between two runs of one config. The fall of `no_answer` from 33 to 22 is not decided on: between two runs of one config 20 statuses already changed (7.1), and no judge has scored any answer. As section 1 expected, no question was lost.

## 8. Decision

The decision names the experiment run, the baseline run and the repeat run.

**Adopted**, by the owner on 2026-11-30 (the owner's words: "Принимаем 10 фрагментов вместо 5", "we adopt 10 passages instead of 5"). k = 10 is adopted on the evidence of the experiment run `20261130T004700Z-exp-k10`, compared with the baseline run `20261129T223523Z-baseline` (gained 23, lost 0, sign test p = 2/2^23), read next to the repeat run `20261130T003933Z-baseline-repeat` (gained 0, lost 0). The cost of answering rises from 0.03684222 to 0.06530682 US dollar for the 200 questions. Answer quality was not measured. By Principle VI and the owner's decision of 2026-11-30, the adopted change does not become the starting point of the other experiments; it enters the combination run.

## Amendments

None.

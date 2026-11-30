# Experiment: Hybrid retrieval (`hybrid-rrf-v1`)

**Spec**: [`specs/006-exp-hybrid-search/spec.md`](spec.md)

**Created**: 2026-11-30

**Status**: Decided by the owner on 2026-11-30

Experiment 3 of the owner's plan of 2026-11-30 (`PROJECT.md`, "Decided"; row 5a of "Spec order"). Sections 1 to 6 are approved with the spec, before the run, and are not changed after it except by an amendment that the owner approves. Sections 7 and 8 are written after the run.

## 1. Hypothesis

Dense search compares meanings. It can miss a passage that shares the exact words of the question, such as the name of a product, a setting or a button ("Wix Payments", "SSL certificate", "Add mailbox"), when other passages are close in meaning. Keyword search finds such passages by their words. Fusing the two ranked lists puts a passage that both searches rank high at the top, and lets a passage that keyword search ranks high enter the first five even when dense search ranks it lower.

In the baseline, 82 of the 200 questions of `golden-001` miss at least one gold article in their generation list, 54 of the 159 single-article questions and 28 of the 41 multi-article questions (from `evals/runs/20261129T223523Z-baseline/summary.json`). The hybrid recipe is expected to raise the number of questions with every gold article in the generation list: gained greater than lost over all questions. The effect is expected among single-article and multi-article questions alike; a multi-article question may need two articles whose words differ, and fusion can bring one of them in.

Unlike in experiment 1, a question can lose a gold article here by design: the number of passages stays five, so a passage that enters the five pushes one out, and that one can be a gold passage that dense search ranked fourth or fifth. Lost is therefore expected to be above 0; the hypothesis is that gained exceeds it.

The hypothesis is wrong if gained is not greater than lost: then the gold passages that dense search misses do not share enough words with their questions, or the passages that keyword search brings in are not gold ones. It is also wrong in part if, among the multi-article questions, lost is greater than gained.

## 2. The one change

| Parameter (dotted path in `config` of `run.json`) | Value in the baseline run | Value in this experiment | Origin of the new value |
|---|---|---|---|
| `retrieval.method` | absent, recorded as `null`: dense search, the only method before this feature | `hybrid-rrf-v1` | Chosen as a starting point, no run: the recipe below; its constant 60 is the value of Cormack, Clarke and Büttcher (SIGIR 2009); its number of candidates per list is chosen by the owner from the depth check, which is not a run |

The pipeline config of the experiment is `evals/configs/exp-hybrid.json`. It differs from `evals/configs/baseline-001.json` in this parameter and in its name, and in nothing else. The run check confirms it (constitution, Principle VI).

**Why one parameter.** Spec 2 counts every leaf of the config as a parameter. Hybrid retrieval has several values of its own: the text-search configuration, how many candidates each list holds, the fusion constant, the order of equal scores. Written as leaves, they would be several parameters, and the run would not be an experiment run. They are therefore fixed inside one named recipe, as the splitting rule `line-pack-v1` fixes its own values under one name. The name stands for every value below; changing any of them, or the meaning of any step, gives a method with another name, which is a new experiment with its own spec and its own run against the baseline.

**The recipe `hybrid-rrf-v1`** (spec, FR-002):

1. **Dense list:** dense search of spec 3 over every passage of the index, the *N* most similar passages, most similar first; equal similarities by article id, then passage number. *N* = 50, chosen by the owner on 2026-11-30 from the depth check `20261130T090238Z-depth`. The owner chose it from the result of the depth check (section 4), before the experiment run, and it is written here with the day of the choice and the identifier of that result (spec, FR-027). Once written, it is part of `hybrid-rrf-v1` and never changes under that name.
2. **Keyword list:** passage texts as the index stores them and the question as published, reduced to word stems by the built-in text-search configuration `english` (which removes English stop words); a passage is found when it holds at least one stem of the question; found passages ranked by the built-in frequency ranking, default weights, rank divided by one plus the logarithm of the passage's length; the *N* highest; equal ranks by article id, then passage number. A question without a stem has an empty keyword list.
3. **Fusion:** each passage in either list scores Σ 1 ÷ (60 + its place), over the lists it is in, the first place being 1; exact fractions.
4. **Order:** highest score first; equal scores by the better place in the dense list (a passage in the dense list before one that is not), then by the better place in the keyword list.
5. **To generation:** the first k = 5 passages of the fused list are the retrieved list and the generation list, passed whole and in that order, with the instructions and the layout of `baseline-001`.

What else the change touches, without being a parameter of its own:

- **The keyword side.** It is derived by the run itself, after the audit and before the first question, from the passage texts of `wixqa-001` as restored from its snapshot, checked to hold exactly the passages of the index, and not kept after the run. The index `wixqa-001` keeps its passages, vectors, tables, build record, audit result and snapshot as they are; nothing is embedded. The record of the run states, outside the config, the method, the index, the configuration `english`, the number of passages of the keyword side (11,656, as in the build record), the number of those without a stem, and the version of the database.
- **The depth check** (spec, User Story 2, FR-021 to FR-028). Before the experiment run, a check of retrieval alone on `golden-001` records, for every gold article, its place in the dense list and in the keyword list (down to 200 places) and its place in the fused list if each list held 20, 50 or 100 candidates. It calls no generation model. It embeds the 200 questions once, about 3,596 tokens, about 0.00007 US dollar (an estimate from the baseline's counts). Its result is written under `evals/diagnostics/`; it is not a run record and is not compared.
- **The record.** Each entry keeps the dense list and the keyword list before fusion, and, for each passage passed to generation, its places in both lists and its fused score. No metric is computed on the two lists before fusion. Each entry gains about 2 × *N* short items; with *N* = 50, `results.jsonl` would grow from 1,888,188 bytes by about 2 MB, with *N* = 100 by about 4 MB. This is an estimate.
- **The bound of a question and the largest request** stay those of the baseline: the number of passages stays 5 and the longest passage of the index is the same. The bound of a question is 0.00527526 US dollar, as recorded for the baseline; the command prints it before the first question. The keyword side calls no provider.
- **The latency** of a question now includes the keyword search and the fusion. It is reported, not decided on.
- **The estimate of the cost** (an estimate, not a measurement; the record of the run gives the true numbers). The baseline run reports, summed over its 200 entries, 286,543 input and 16,232 output tokens of `gpt-6-luna` and 3,596 tokens of `text-embedding-3-small`: 0.0286543 + 0.0081160 + 0.0000719 = 0.0368422 US dollar.
  - Embedding: the same questions, the same 3,596 tokens: 0.0000719. The keyword side: nothing.
  - Output: assumed unchanged: 0.0081160.
  - Input, if the passages chosen are on average as long as those of the baseline: unchanged, 0.0286543. Total about 0.037 US dollar, as the baseline.
  - Input, high: every passage as long as the longest of the index, about 2,000 characters with its url, against an average of about 1,270 characters in the baseline's contexts (6,343 characters for five passages). Each request then holds about 2,285 input tokens, the largest of the baseline: 200 × 2,285 = 457,000 tokens, 0.0457. Total about 0.054 US dollar.
  - So about 0.037 to 0.054 US dollar for the 200 questions, well within the budget of 1.00.

Nothing else changes: k stays 5, the limit on output tokens 1,000, the time limit 60 seconds, the limit on model calls 4, the concurrency 1, and the instructions and the layout those of `baseline-001`.

## 3. Baseline

The baseline run is the run that `PROJECT.md` names in its line `- Baseline run:`.

| | |
|---|---|
| Baseline run | `20261129T223523Z-baseline` |
| Its pipeline config | `baseline-001` |
| Question set | `golden-001` (golden), fingerprint `c5c7e3997778cd85cfb824c4605e771354a9c929ec061e5c06a3b62ebb71a2fa` |
| Index | `wixqa-001` |

The numbers of the baseline that section 5 refers to, copied from `evals/runs/20261129T223523Z-baseline/summary.json`. Nothing reorders the list in the baseline, so the retrieved list has the same numbers.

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

- **The outcome the decision rests on:** the pairwise comparison of the baseline run (first) with the experiment run (second) on `all_found` of the generation list (constitution, "Pairwise comparison"): gained and lost, each with the identifiers of its questions, and the questions left out. Gained and lost are also counted separately among the single-article and the multi-article questions, from those identifiers.
- **Reported next to it, not decided on:** mean `share_found` and `all_found` on both lists in the three breakdowns (the two lists are the same list here, as in the baseline); the status counts, among them `no_answer`; the number of answers cut off; the cost of answering, total and per question, and what each run spent; the latency, median and 95th percentile. Both runs have concurrency 1, so their latencies are compared.
- **Before the run, not decided on:** the depth check. Its numbers show where the gold articles stand in each list and how many would reach the fused first five for 20, 50 and 100 candidates. Only the number of candidates is chosen from it. Its numbers are diagnostics of lists that no run passed to generation; they are not results of this experiment and are not reported as retrieval metrics (constitution, Principle II).
- **Read next to the verdict:** the measured difference between two runs of one config, from spec 004's repeat run (`specs/004-exp-more-passages/experiment.md`, section 7). The keyword side gives the same lists for the same texts every time; the difference that the repeat run measures comes from the dense side and from the answers, and it applies here in the same way. No repeat run is made for this experiment.
- **Kept, not measured:** the dense list and the keyword list before fusion of every question. No retrieval metric is computed on them, and no part of them is reported as a list of the pipeline (constitution, Principle II): they are kept so that the fusion can be recomputed and examined.
- **Not measured:** answer quality. No judge exists before spec 4. A fall in `no_answer` would mean that the model answered more often, not that it answered correctly. Both records keep every context and every answer, so the judge of spec 4 can score them later.

## 5. Decision rule

The rule is applied only to a run that is complete, passes its check, and differs from the baseline run in `retrieval.method` alone. Any other run is not compared, and no decision is taken on it.

The change is **adopted** when both hold:

1. over all questions, gained is greater than lost, so that the share of questions with `all_found` = 1 on the generation list rises, and the sign test below gives *p* < 0.05;
2. among the multi-article questions, lost is not greater than gained.

Otherwise it is **not adopted**. The level 0.05 is the owner's decision of 2026-11-30 for the experiments of row 5a, chosen as a starting point, no run; this experiment uses the template's default rule unchanged.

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

**Chance.** The golden set is one draw of questions, and a small difference between gained and lost can come from which questions happen to be in it: 3 gained and 0 lost give *p* = 0.25. The test bounds that risk only for this draw. The difference between two runs of one config is measured by spec 004's repeat run and is read next to the verdict; the test does not cover it.

**The choice of *N* on the same questions.** The number of candidates is chosen from the depth check on `golden-001`, the questions on which this rule then decides. The choice is one value from three, on retrieval alone, before any answer is generated, but it may still favour the experiment on these questions. The verdict says so (spec, FR-028). No held-out set is used for the choice (constitution, Principle III).

**Cost and latency** are reported next to the result and are not part of the rule. The estimate of section 2 is about the cost of the baseline, at most about 1.5 times it. A change that the rule adopts at a higher cost or a longer latency is named as such in the decision.

**What an adoption means.** Each experiment of row 5a is compared with the baseline run, and an adopted change does not become the starting point of the next experiment (`PROJECT.md`, "Decided", 2026-11-30). An adoption here records that `hybrid-rrf-v1`, with its fixed values, finds more gold articles in the first five passages than dense search at the measured cost. It says nothing about any other recipe: another number of candidates, another constant or another ranking is another method and needs its own run.

The decision is the owner's. The rule gives a verdict; the owner records the decision in section 8.

## 6. Runs

| Run | Identifier | Config | Status |
|---|---|---|---|
| Baseline | `20261129T223523Z-baseline` | `baseline-001` | Recorded; accepted by the owner on 2026-11-30 |
| Depth check (diagnostic, not a run) | `20261130T090238Z-depth` | none | Made on 2026-11-30 by workflow run 46386798759 on commit `bbfa23c`; exit code 0; 3,596 tokens, spent 0.00007192 US dollar; recorded in commit `98e5e50` |
| Experiment | `20261130T093313Z-exp-hybrid` | `exp-hybrid` | Recorded, complete (200 of 200 questions asked), passes its check as an experiment run on `20261129T223523Z-baseline` (`retrieval.method`, `null` -> `"hybrid-rrf-v1"`); GitHub Actions workflow run 46391508178 on commit 4408ac1, recorded in commit 487f225; spent 0.03669842 of its budget of 1.00 |
| Repeat of the baseline (spec 004) | as recorded in `specs/004-exp-more-passages/experiment.md` | `baseline-001` | Made by spec 004 |

- Depth check: `20261130T090238Z-depth`

The summary of the depth check, from `evals/diagnostics/20261130T090238Z-depth/summary.json`. These are diagnostics of lists that no run passed to generation, not results of this experiment and not retrieval metrics (section 4; constitution, Principle II). Each cell is the number of questions with every gold article in the fused first five, if each list held that many candidates; the last column is the same count for the first five of the dense list, which is the baseline's `all_found` on the generation list (section 3). No question was left out.

| Questions | 20 candidates | 50 candidates | 100 candidates | Dense, first 5 |
|---|---|---|---|---|
| All (200) | 104 | 106 | 106 | 118 |
| Single-article (159) | 94 | 97 | 97 | 105 |
| Multi-article (41) | 10 | 9 | 9 | 13 |

Every gold article in the dense list or in the keyword list, at the same three depths: 169, 189 and 196 of 200 questions. Gold articles without a stem (an article none of whose passages shares a stem with its question): 0 of the 245 gold articles; 0 of 159 among the single-article questions and 0 of 86 among the multi-article questions.

The owner chose *N* = 50 on 2026-11-30 (section 2): 50 and 100 give the same counts, the best of the three, and 50 keeps the lists shorter. At each of the three values the fused first five hold every gold article for fewer questions than the dense first five, in each breakdown; so the experiment run is expected to lose more questions than it gains, and the run decides it.

The choice of *N* was made on `golden-001`, the questions on which the rule of section 5 then decides: one value from three, on retrieval alone and before any answer was generated, which may favour the experiment on these questions (spec, FR-028).

- Experiment run: `20261130T093313Z-exp-hybrid`
- Compared with: `20261129T223523Z-baseline`

Every attempt, also one that failed or stopped at its budget, is listed here with its identifier and its outcome. The run was made in one attempt; no attempt failed or stopped at its budget. The job log of the run printed `audit outcome: passed`, `keyword side: hybrid-rrf-v1, 11656 passages, configuration english`, `baseline: 20261129T223523Z-baseline`, `changed parameter: retrieval.method, null -> "hybrid-rrf-v1"`, `bound of an embedding call: 0.00000546`, `bound of a generation call: 0.00175660`, `bound of a question: 0.00527526`, `questions asked: 200`, `answers cut off: 0`, `calls counted at their bound: 0`, `spent_usd: 0.03669842`, `record check: passed` and `run make: done`, and the command ended with exit code 0. The record of the run states `candidates_per_list` 50, `passages_without_stems` 0 and `uncommitted_changes` `false`. Before the run, the label `acceptance:example` was green on the same commit 4408ac1 (workflow run 46390603306), as was `checks` (workflow run 46388887572).

## 7. Result

Every number below is copied from the output of these commands, typed on the branch with the record (head 487f225): `uv run python -m wixqa_rag run check` (`runs: 4`, `failed runs: 0`, `runs on golden sets: 4`, `runs on held-out sets: 0`, `run check: passed`), `uv run python -m wixqa_rag run check --run 20261130T093313Z-exp-hybrid` (`question set: golden-001 (golden)`, `questions: 200`, `baseline: 20261129T223523Z-baseline`, `run check: passed`), `uv run python -m wixqa_rag run compare --first 20261129T223523Z-baseline --second 20261130T093313Z-exp-hybrid`, and `uv run python -m wixqa_rag run report --run <id>` and `uv run python -m wixqa_rag run report --run <id> --per-question` for both runs. Numbers are written as `run report` prints them.

`run compare` compares the generation lists only. What it does not print was counted from the two records, exactly, by reading `results.jsonl` of both runs and the gold articles of each question in `evals/golden/golden-001.json`: a question has `all_found` = 1 on a list when every gold article of the question is among the article ids of that list. For each of the 200 questions of both runs, the status, the count of gold articles found and `all_found` on the generation list counted this way are equal to those that `--per-question` printed, and the gained and lost on the generation list are the identifiers that `run compare` printed. Counted this way also: gained and lost among the single-article and the multi-article questions, the questions whose status differs, the places in the two lists of the passages sent to generation, the tokens, and the depth check's forecast question by question.

The section holds, in this order: 1. the measured difference between two runs of one config; 2. the result of the hybrid recipe.

### 7.1 The measured difference between two runs of one config

From spec 004, section 7.1: the repeat run `20261130T003933Z-baseline-repeat` is the config `baseline-001`, unchanged, on `golden-001`. Spec 004 records `compared: 200`, `left out: 0`, `gained: 0`, `lost: 0` for `run compare --first 20261129T223523Z-baseline --second 20261130T003933Z-baseline-repeat`; that the generation list, the retrieved list and the context of each question are equal in both runs; that 20 of the 200 questions changed status (9 from `answered` to `no_answer`, 11 the other way); that the cost of answering was 0.00025950 US dollar higher and the median latency 0.235 seconds higher. The rule of section 5 is not changed by it.

### 7.2 The result of the hybrid recipe

**Comparison** (`python -m wixqa_rag run compare --first 20261129T223523Z-baseline --second 20261130T093313Z-exp-hybrid`), the outcome the rule rests on:

| | All questions | Single-article | Multi-article |
|---|---|---|---|
| Compared | 200 | 159 | 41 |
| Left out | 0 | 0 | 0 |
| Gained | 12: `wixqa_expertwritten-012`, `wixqa_expertwritten-037`, `wixqa_expertwritten-077`, `wixqa_expertwritten-132`, `wixqa_expertwritten-135`, `wixqa_simulated-070`, `wixqa_simulated-093`, `wixqa_simulated-113`, `wixqa_simulated-154`, `wixqa_simulated-171`, `wixqa_simulated-174`, `wixqa_simulated-184` | 10 | 2: `wixqa_expertwritten-012`, `wixqa_simulated-154` |
| Lost | 24: `wixqa_expertwritten-005`, `wixqa_expertwritten-026`, `wixqa_expertwritten-039`, `wixqa_expertwritten-059`, `wixqa_expertwritten-080`, `wixqa_expertwritten-090`, `wixqa_expertwritten-122`, `wixqa_expertwritten-138`, `wixqa_expertwritten-143`, `wixqa_expertwritten-156`, `wixqa_expertwritten-159`, `wixqa_expertwritten-189`, `wixqa_expertwritten-193`, `wixqa_expertwritten-199`, `wixqa_simulated-021`, `wixqa_simulated-031`, `wixqa_simulated-040`, `wixqa_simulated-044`, `wixqa_simulated-053`, `wixqa_simulated-076`, `wixqa_simulated-081`, `wixqa_simulated-139`, `wixqa_simulated-143`, `wixqa_simulated-199` | 18 | 6: `wixqa_expertwritten-059`, `wixqa_expertwritten-090`, `wixqa_expertwritten-156`, `wixqa_expertwritten-159`, `wixqa_simulated-040`, `wixqa_simulated-199` |

**Both runs side by side** (from `run report`). In both runs the retrieved list is the generation list, and `run report` prints the same numbers for both lists:

| Number | Baseline | Experiment |
|---|---|---|
| `all_found` on the generation list, all / single / multi | 118 of 200 (0.5900) / 105 of 159 (0.6604) / 13 of 41 (0.3171) | 106 of 200 (0.5300) / 97 of 159 (0.6101) / 9 of 41 (0.2195) |
| Mean `share_found` on the generation list, all / single / multi | 0.6317 / 0.6604 / 0.5203 | 0.5850 / 0.6101 / 0.4878 |
| Status counts, all questions | answered 167, no_answer 33, error 0, timeout 0, call_limit 0 | answered 167, no_answer 33, error 0, timeout 0, call_limit 0 |
| Answers cut off | 0 | 0 |
| Cost of answering, total and per question (US dollars) | 0.03684222; 0.00018421 | 0.03669842; 0.00018349 |
| What the run spent, of its budget (US dollars) | 0.03684222 of 1.00 | 0.03669842 of 1.00 |
| Latency, median and 95th percentile (seconds) | 1.445; 2.047 | 1.829; 2.656 |

Among the single-article questions the status counts are answered 138, no_answer 21 in the baseline run and answered 132, no_answer 27 in the experiment run; among the multi-article questions answered 29, no_answer 12 and answered 35, no_answer 6. The cost of answering is 0.02900122 (single-article) and 0.00784100 (multi-article) US dollar in the baseline run, 0.02896192 and 0.00773650 in the experiment run. The latency, median and 95th percentile, is 1.421 and 2.100 seconds (single-article) and 1.486 and 1.990 (multi-article) in the baseline run, 1.836 and 2.656, and 1.771 and 2.723 in the experiment run.

**What the fusion sent to generation** (counted from `retrieved` in the record of the experiment run). Of the 1,000 passages sent to generation (5 for each of 200 questions), 495 were at places 1 to 5 of the dense list, 498 at places 6 to 50, and 7 only in the keyword list. For no question is the list of five passages, in order, that of the baseline run; for 9 questions it holds the same five passages in another order. The count of gold articles found on the generation list rose for 17 questions (10 single-article, 7 multi-article) and fell for 27 (18 single-article, 9 multi-article).

**The depth check's forecast against the result.** The depth check `20261130T090238Z-depth` (section 6) gave, for 50 candidates, 106 of 200 questions with every gold article in the fused first five: 97 single-article and 9 multi-article. The run gives 106 of 200, 97 and 9. Question by question, the 106 questions that the depth check placed in the fused first five for 50 candidates are the 106 questions with `all_found` = 1 in the run. So the run measured what section 6 expected from the depth check: fewer questions with every gold article in the five than the dense first five, in each breakdown.

**Cost, tokens and latency.** The cost of answering is 0.996 times that of the baseline run (0.03669842 ÷ 0.03684222), 0.00014380 US dollar less, within the estimate of about 0.037 to 0.054 US dollar of section 2. The embedding tokens are the same, 3,596; the input tokens of `gpt-6-luna` fell from 286,543 to 286,355 and its output tokens from 16,232 to 15,982; the contexts hold 1,272,821 bytes against 1,273,524. The bound of a question is 0.00527526 US dollar, as in the baseline; no call was counted at its bound. The median latency is 0.384 seconds higher (1.829 against 1.445), the 95th percentile 0.609 seconds higher; no question timed out. The latency is reported, not decided on (section 2).

**Questions whose status differs** (from `--per-question` of both runs): 36 of the 200, 18 from `answered` to `no_answer` and 18 from `no_answer` to `answered`, so the counts of `answered` and `no_answer` are the same in both runs. Of the 12 gained questions, 11 are `answered` in the experiment run and 1 `no_answer`; of the 24 lost, 22 `answered` and 2 `no_answer`.

**The sign test.** *n* = gained + lost = 12 + 24 = 36. *p* = min(1, 2 × Σ C(36, *i*) ÷ 2^36, *i* = 0 to 12) = 2 × 2,241,812,648 ÷ 68,719,476,736 = 280,226,581 ÷ 4,294,967,296 ≈ 0.0652, not below 0.05. The test is not needed for the verdict, since gained is not greater than lost; it is recorded as section 5 asks. The direction of the change is against the hypothesis: the experiment lost twice as many questions as it gained.

**Verdict of the rule of section 5:** not adopted by the rule, because neither condition holds: over all questions gained (12) is not greater than lost (24), and the sign test gives *p* ≈ 0.0652, not below 0.05; among the multi-article questions lost (6) is greater than gained (2). The decision is the owner's (section 8).

**Read next to the verdict.** The number of candidates, *N* = 50, was chosen by the owner on `golden-001`, the questions on which this rule decides, from the depth check, before any answer was generated (spec, FR-028); the choice could only have favoured the experiment on these questions, and the verdict is against it. Between two runs of one config no list changed (7.1), so on this evidence the 12 gained and the 24 lost questions come from the order that the fusion gives, not from a difference between two runs. Of the two readings section 1 gave for a wrong hypothesis, this experiment does not separate them: it records that the passages that the fusion brought into the five, mostly from places 6 to 50 of the dense list, held every gold article for fewer questions than the five they replaced. The same counts of `answered` and `no_answer` are not decided on: between two runs of one config 20 statuses already changed (7.1), and no judge has scored any answer.

## 8. Decision

The decision names the experiment run, the baseline run and spec 004's repeat run.

**Not adopted**, by the owner on 2026-11-30, as the rule of section 5 gives. The recipe `hybrid-rrf-v1` with *N* = 50 (`retrieval.method`, `null` -> `"hybrid-rrf-v1"`) is not adopted on the evidence of the experiment run `20261130T093313Z-exp-hybrid` (GitHub Actions workflow run 46391508178), compared with the baseline run `20261129T223523Z-baseline` (gained 12, lost 24, sign test *n* = 36, *p* ≈ 0.0652; among the multi-article questions gained 2, lost 6), read next to the repeat run `20261130T003933Z-baseline-repeat` of spec 004 (gained 0, lost 0). *N* = 50 was chosen by the owner on `golden-001` from the depth check `20261130T090238Z-depth`, before the run (FR-028). The cost of answering was 0.03669842 US dollar for the 200 questions, against 0.03684222 in the baseline run, and the median latency 1.829 seconds, against 1.445. Answer quality was not measured. The baseline stays `20261129T223523Z-baseline`.

**An observation for later work**, not part of the decision: the depth check `20261130T090238Z-depth`, which calls no generation model and spent 0.00007192 US dollar, forecast the result of the run question by question. For 50 candidates it placed every gold article in the fused first five for 106 of the 200 questions (97 single-article, 9 multi-article), and these are exactly the 106 questions with `all_found` = 1 in the experiment run (section 7.2). So, for a change of retrieval alone, a depth check on the recorded lists showed the outcome on `all_found` before the paid run was made. Why the fused lists hold fewer gold articles in the first five than the dense lists is not measured by this experiment: no other constant, ranking or *N* was run. A later experiment, with a recipe of its own, can start from this observation.

## Amendments

- Amendment of 2026-11-30 (spec, FR-027), approved by the owner on 2026-11-30: section 2, the recipe, step 1, records *N* = 50, chosen by the owner on 2026-11-30 from the depth check `20261130T090238Z-depth`, in place of "not chosen yet"; section 6 names the depth check and its summary. The reason and the note of FR-028 are in section 6. Nothing else of sections 1 to 5 changes.

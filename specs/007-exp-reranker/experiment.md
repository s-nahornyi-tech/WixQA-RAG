# Experiment: A reranker over a wider set of candidates (N = 50, k = 5)

**Spec**: [`specs/007-exp-reranker/spec.md`](spec.md)

**Created**: 2026-11-30

**Status**: Decided by the owner on 2026-11-30

Experiment 4 of the owner's plan of 2026-11-30 (`PROJECT.md`, "Decided"; row 5a of "Spec order"). Sections 1 to 6 are approved with the spec, before the run, and are not changed after it except by an amendment that the owner approves. Sections 7 and 8 are written after the run.

## 1. Hypothesis

In the baseline, the dense search orders the passages by the similarity of two vectors made separately, one of the question and one of the passage, and the first five go to generation. 82 of the 200 questions of `golden-001` miss at least one gold article in those five, and among the 41 multi-article questions 28 do (`evals/runs/20261129T223523Z-baseline/summary.json`). A reranker reads the question and a passage together and scores how well the passage answers the question. When it reorders the first 50 candidates of the search and the first five of its order go to generation, gold articles that the search placed between the 6th and the 50th place can come into the five. So more questions are expected to have every gold article in their generation list, most of all the multi-article questions, which need two articles or more in only five places.

Unlike experiment 1 (spec 004), this change can also lose: k stays 5, and a gold article that the search placed among the first five can be pushed out by the reranker. Every gain and every loss comes from the order the reranker gives. The retrieved list of 50 candidates is measured as well (constitution, Principle II): its `all_found` is the most that any reranker with N = 50 could reach on the generation list, so the result shows both how much the 50 candidates hold and how much of it the reranker brings into the five.

The hypothesis is wrong if gained is not greater than lost: then the reranker orders the candidates of this knowledge base no better than the dense search does, or the gold articles that are missing are not among the 50 candidates at all, which the retrieved list shows.

## 2. The one change

| Parameter (dotted path in `config` of `run.json`) | Value in the baseline run | Value in this experiment | Origin of the new value |
|---|---|---|---|
| `reranking.enabled` | `false` | `"ce-minilm-l6-n50"` | The reranker: the owner's answer of 2026-11-30 (spec, Clarifications), chosen as a starting point, no run. N = 50: chosen as a starting point, no run |

The pipeline config of the experiment is `evals/configs/exp-rerank-n50.json`. It differs from `evals/configs/baseline-001.json` in this parameter and in its name, and in nothing else: k stays 5. The run check confirms it (constitution, Principle VI).

Why this leaf and no other: the record of the baseline run already holds `reranking.enabled` with the value `false`, and it cannot be edited. Spec 2 counts every leaf that only one of two configs has as a difference (spec 2, research.md, section 9). So a new leaf, such as `retrieval.rerank`, beside `reranking.enabled: false` would either be a second changed parameter or leave the record saying "no reranker" for a run that has one. The value of the one leaf is therefore the name of a recipe, and this document fixes what each name stands for. A different model, revision, N or shortening is a new name and a new experiment.

The record of the experiment run therefore shows `config.experiment` with `parameter` `reranking.enabled`, `baseline_value` `false` and `value` `"ce-minilm-l6-n50"`. Spec 2 writes `baseline_value` as `null` only for a parameter that the baseline does not have (spec 2, contracts/records.md); here the baseline has it.

### The recipe `ce-minilm-l6-n50`

Chosen by the owner on 2026-11-30 (spec, FR-003):

| Part | Value |
|---|---|
| Reranker | `cross-encoder/ms-marco-MiniLM-L6-v2` of Hugging Face, revision `233902d25c440f23af6f7d6e94d2946bac0bee0a`; 22.7 million parameters; Apache 2.0; English, trained on MS MARCO |
| Where it runs | On the CPU of the GitHub runner that makes the run (4 CPUs, 16 GB of memory for this public repository); no provider, no key |
| Files | The weights and tokenizer files of that revision that the chosen runtime reads. The revision holds the weights twice: `onnx/model.onnx`, 91,011,230 bytes, and `model.safetensors`, 90,870,598 bytes, as the Hugging Face API reports them. The plan names the files and records the SHA-256 digest of each from a download before any run |
| Runtime | Chosen by the plan (spec, FR-014), and pinned in the lock file. The two candidates, with the size of their wheel for Python 3.14 on Linux x86-64: `onnxruntime` 1.32.0, 27,780,528 bytes, which reads `onnx/model.onnx`; `torch` 2.15.0, 539,172,352 bytes as the default wheel on PyPI, which reads `model.safetensors` |
| N | 50 candidates from the search of the baseline |
| Input | The question, then the passage text as the index stores it, without url or title; the pair cut at 512 tokens of the model's tokenizer by shortening the passage only |
| Score | The single number the model gives for the pair, higher meaning more relevant |
| Equal scores | The earlier candidate of the retrieved list first |
| To generation | The first k = 5 of the reranked order, each passage whole, in the layout of the baseline |

**Cost and time** (estimates, not measurements):

- Cost: the reranker costs nothing per run. The embedding and generation calls are those of the baseline, so the run is expected to cost about what the baseline cost, 0.03684222 US dollar, and the bound of a question stays 0.00527526.
- Time: a pair has about 280 tokens: 18 for the question on average (3,596 embedding tokens for 200 questions in the baseline run), 253 for the passage (2,946,269 tokens for 11,656 passages, `evals/indexes/wixqa-001/build.json`) and a few special ones. The work of the model on one pair is about 2 × its 10.6 million parameters outside the embedding table × 280, about 6 GFLOP, so about 0.3 TFLOP for the 50 pairs of one question. At an assumed 50 to 150 GFLOP per second on the 4 CPUs of the runner, that is about 2 to 6 seconds per question and 7 to 20 more minutes for the run, within the limit of 60 seconds per question. The check of FR-019 measures it on the runner at no cost before the paid run.
- Download: about 91 MB of weights per run, plus the runtime.

**The other options were considered and set aside** (sources below): a larger local model (`BAAI/bge-reranker-base`, 278 million parameters, about 16 to 48 seconds per question by the same estimate, close to the 60-second limit; `BAAI/bge-reranker-v2-m3`, 568 million, about 57 to 170 seconds, above it); B, `gpt-6-luna` as a reranker, about 0.30 to 0.33 US dollar per run, a ranking that may differ between runs, and one call of the 4 taken from generation; C, a hosted service (Cohere `rerank-v5.0-fast`), about 0.05 to 0.50 US dollar per run depending on a price unit that could not be confirmed, a new provider and key, and amendments of specs 2 and 3. A1 was chosen because it is free, pinned to a revision and fits the 60-second limit with a wide margin; a stronger reranker can be a later experiment of row 5b, with its own recipe.

### Everything else that the change touches, without being a parameter of its own

- **The retrieved list grows from 5 to 50 candidates; the generation list stays at 5.** Both are recorded and both are measured. With the same question vector, the first five candidates are the five passages of the baseline, in the same order, because the search is exact and equal similarities are ordered by article id and position.
- **The record grows.** Each entry holds 50 candidates with their similarities and scores instead of 5, about 230 bytes per candidate, since an article id has 64 characters. The contexts, which are most of `results.jsonl` (1,888,188 bytes in the baseline), stay as long, since five passages still go to generation. The record of the experiment run is expected at about 4 MB. This is an estimate.
- **The search returns 50 passages instead of 5.** It still compares the question with all 11,656 passages; only more rows are returned.
- **The time of a question** grows by the time of the reranker, within the limit of 60 seconds (FR-010).
- **The files of the reranker** are fetched and checked before the first question; the time this takes is not part of any question's latency.
- **The bound of a question** stays 0.00527526 US dollar, and the limit of 4 model calls keeps its meaning, because the reranker calls no provider.

Nothing else changes: k stays 5, the limit on output tokens 1,000, the time limit 60 seconds, the limit on model calls 4, the concurrency 1, and the instructions and the layout those of `baseline-001`.

### Sources, checked on 2026-11-30

| Fact | Source |
|---|---|
| Revisions, parameter counts and licences of the three local models; the file sizes of `onnx/model.onnx` and `model.safetensors` at the pinned revision (`https://huggingface.co/api/models/cross-encoder/ms-marco-MiniLM-L6-v2/revision/233902d25c440f23af6f7d6e94d2946bac0bee0a?blobs=true`) | Hugging Face model API: `https://huggingface.co/api/models/cross-encoder/ms-marco-MiniLM-L6-v2`, `.../BAAI/bge-reranker-base`, `.../BAAI/bge-reranker-v2-m3` |
| The MiniLM model offers ONNX files besides the PyTorch weights; its card reports speed only on a GPU | `https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2` |
| The usage example of `bge-reranker-v2-m3` cuts pairs at 512 tokens | `https://huggingface.co/BAAI/bge-reranker-v2-m3` |
| The runner of a public repository has 4 CPUs and 16 GB of memory (a private one 2 CPUs and 8 GB); this repository is public | `https://docs.github.com/en/actions/reference/runners/github-hosted-runners`; the repository settings, read through the GitHub API |
| Wheels for Python 3.14 on Linux x86-64: `onnxruntime` 1.32.0, 27,780,528 bytes; `torch` 2.15.0, 539,172,352 bytes | `https://pypi.org/pypi/onnxruntime/json`, `https://pypi.org/pypi/torch/json` |
| `gpt-6-luna`: 1,050,000 tokens of context, 0.10 and 0.50 US dollar per million input and output tokens, one snapshot `gpt-6-luna`, structured outputs supported | `https://developers.openai.com/api/docs/models/gpt-6-luna` |
| Cohere rerank models `rerank-v5.0-fast`, `rerank-v5.0-pro` (32k context), `rerank-v4.0-*` "previous generation" | `https://docs.cohere.com/docs/models` |
| Cohere: "a single search unit is defined as one query with up to 100 documents"; documents over 500 tokens are split, and each chunk counts as a document | `https://cohere.com/pricing`, FAQ |
| Cohere moved Rerank 5 to billing per token on 2026-10-23: Fast 0.02, Pro 0.05 US dollar per million tokens; before, Rerank 4 Fast 2.00 and Pro 2.50 per 1,000 searches | A third-party page, `https://www.usagepricing.com/blueprint/activity/cohere-2026-10-23-rerank-5-per-token-pricing`; not confirmed by Cohere's own price list |

**Not checked**, with what will confirm it:

- The time of the model on the runner: the check of FR-019, at no cost, before the paid run.
- The SHA-256 digests of the model files: the plan takes them from a download; the Hugging Face API reports digests, which the plan compares with its own.
- The size of a CPU-only build of `torch`, which is smaller than the default wheel: the plan, if it considers that runtime.
- Cohere's current price and its unit, for the note on option C: Cohere's own price list could not be read.
- Whether the scores of the model differ between two runners of different processors: not measured by this feature.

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

- **The outcome the decision rests on:** the pairwise comparison of the baseline run (first) with the experiment run (second) on `all_found` of the generation list: gained and lost, each with the identifiers of its questions, and the questions left out. Gained and lost are also counted among the single-article and the multi-article questions, from those identifiers.
- **Reported next to it, not decided on:** mean `share_found` and `all_found` on both lists in the three breakdowns; for the experiment run the retrieved list holds 50 candidates, and its `all_found` is the most that a reranker with N = 50 could reach on the generation list; the status counts, among them `no_answer` and `timeout`; the number of answers cut off; the cost of answering, total and per question, and what each run spent; the latency, median and 95th percentile. Both runs have concurrency 1, so their latencies are compared.
- **Read next to the verdict:** the measured difference between two runs of one config, from the repeat run of spec 004, when it is recorded. The scores of the reranker are fixed by its files and its runtime, so that difference comes from the question vectors and the answers alone.
- **Not measured:** answer quality. No judge exists before spec 4, so whether the answers with the reranker are better or worse is not known from this experiment. Both records keep every context and every answer, so the judge of spec 4 can score them later. Not measured either: how the reranker would do with another N, another k, or another model; each is another recipe and another experiment.

## 5. Decision rule

The rule is applied only to a run that is complete, passes its check, and differs from the baseline run in `reranking.enabled` alone. Any other run is not compared, and no decision is taken on it.

The change is **adopted** when both hold:

1. over all questions, gained is greater than lost, so that the share of questions with `all_found` = 1 on the generation list rises, and the sign test below gives *p* < 0.05;
2. among the multi-article questions, lost is not greater than gained.

Otherwise it is **not adopted**. The level 0.05 is the owner's decision of 2026-11-30 for the experiments of row 5a, chosen as a starting point, no run.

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

**Chance.** The golden set is one draw of questions, and a small difference between gained and lost can come from which questions happen to be in it: 3 gained and 0 lost give *p* = 0.25. The test bounds that risk only for this draw. How much the lists of two runs of the same config differ is measured by the repeat run of spec 004, not by this test.

**Cost and latency** are reported next to the result and are not part of the rule. The cost is expected to stay about that of the baseline, and the latency to grow by the reranker's time. A change that the rule adopts at a higher cost or a longer latency is named as such in the decision.

**What an adoption means.** Each experiment of row 5a is compared with the baseline run, and an adopted change does not become the starting point of the next experiment (`PROJECT.md`, "Decided", 2026-11-30). An adoption here records that this recipe finds more gold articles in five passages than the dense search alone, at the measured cost and latency. The run that combines the four experiments has a spec of its own.

The decision is the owner's. The rule gives a verdict; the owner records the decision in section 8.

## 6. Runs

| Run | Identifier | Config | Status |
|---|---|---|---|
| Baseline | `20261129T223523Z-baseline` | `baseline-001` | Recorded; accepted by the owner on 2026-11-30 |
| Experiment | `20261130T080441Z-exp-rerank-n50` | `exp-rerank-n50` | Recorded, complete (200 of 200 questions asked), passes its check as an experiment run on `20261129T223523Z-baseline` (`reranking.enabled`, `false` -> `"ce-minilm-l6-n50"`); GitHub Actions workflow run 46378554147 on commit fc7236c, recorded in commit d2336d7; spent 0.04083912 of its budget of 1.00 |

- Experiment run: `20261130T080441Z-exp-rerank-n50`
- Compared with: `20261129T223523Z-baseline`

Every attempt, also one that failed or stopped at its budget, is listed here with its identifier and its outcome. The run was made in one attempt; no attempt failed or stopped at its budget. The job log of the run printed `reranking: ce-minilm-l6-n50, 50 candidates, first 5 to generation`, `changed parameter: reranking.enabled, false -> "ce-minilm-l6-n50"`, `bound of a question: 0.00527526`, `audit outcome: passed`, `spent_usd: 0.04083912`, `record check: passed` and `run make: done`.

**The timing check of FR-019** (not a run; no provider called, nothing spent). Each was started by the label `rerank:check` and scored the 50 longest passages of `wixqa-001` against the longest question of `golden-001` twice on the runner, after `rerank fetch` had printed `model files: matched`:

| Workflow run | Commit | Pairs | Longest question | Passages | Round 1 | Round 2 | Scores equal | Tests marked `reranker` |
|---|---|---|---|---|---|---|---|---|
| 46372635520 | 7141bb6 | 50 | 257 bytes | 2018 to 2145 bytes | 2.342 seconds | 2.455 seconds | yes | 5 passed, 0 failed |
| 46376762288 | fc7236c, the commit of the run, after the change to the download | 50 | 257 bytes | 2018 to 2145 bytes | 2.144 seconds | 2.043 seconds | yes | 5 passed, 0 failed |

Both ended with `rerank check: done`. No round took more than 30 seconds, half the time limit, so no line `above half the time limit: yes` was printed. The labels `acceptance:example` (workflow run 46376934414) and `acceptance:full` (workflow run 46377677710) were green on fc7236c as well.

## 7. Result

Every number below is copied from the output of these commands, typed on the branch with the record (head d2336d7): `python -m wixqa_rag run check` (`runs: 4`, `failed runs: 0`, `runs on held-out sets: 0`, `run check: passed`), `run check --run 20261130T080441Z-exp-rerank-n50` (`question set: golden-001 (golden)`, `questions: 200`, `baseline: 20261129T223523Z-baseline`, `run check: passed`), `run compare --first 20261129T223523Z-baseline --second 20261130T080441Z-exp-rerank-n50`, and `run report --run <id>` and `run report --run <id> --per-question` for both runs. Numbers are written as `run report` prints them.

`run compare` compares the generation lists only. What it does not print was counted from the two records, exactly, by reading `results.jsonl` of both runs and the gold articles of each question in `evals/golden/golden-001.json`: a question has `all_found` = 1 on a list when every gold article of the question is among the article ids of that list. For each of the 200 questions of both runs, the status, the count of gold articles, the count found and `all_found` on both lists counted this way are equal to those that `--per-question` printed, and the gained and lost on the generation list are the identifiers that `run compare` printed. Counted this way: gained and lost among the single-article and the multi-article questions, the comparison on the retrieved lists, the questions whose status differs, the answers cut off, the retrieved positions of the passages sent to generation, and the tokens.

The section holds, in this order: 1. the measured difference between two runs of one config; 2. the result of the reranker.

### 7.1 The measured difference between two runs of one config

From spec 004, section 7.1: the repeat run `20261130T003933Z-baseline-repeat` is the config `baseline-001`, unchanged, on `golden-001`. `run compare --first 20261129T223523Z-baseline --second 20261130T003933Z-baseline-repeat`, typed again on this branch, prints `compared: 200`, `left out: 0`, `gained: 0`, `lost: 0` and `run compare: done`. Spec 004 records that the generation list, the retrieved list and the context of each question are equal in both runs, that 20 of the 200 questions changed status (9 from `answered` to `no_answer`, 11 the other way), that the cost of answering was 0.00025950 US dollar higher and the median latency 0.235 seconds higher. The rule of section 5 is not changed by it.

### 7.2 The result of the reranker

**Comparison on the generation list**, the outcome the rule rests on (`python -m wixqa_rag run compare --first 20261129T223523Z-baseline --second 20261130T080441Z-exp-rerank-n50`):

| | All questions | Single-article | Multi-article |
|---|---|---|---|
| Compared | 200 | 159 | 41 |
| Left out | 0 | 0 | 0 |
| Gained | 18: `wixqa_expertwritten-028`, `wixqa_expertwritten-037`, `wixqa_expertwritten-038`, `wixqa_expertwritten-077`, `wixqa_expertwritten-117`, `wixqa_expertwritten-135`, `wixqa_expertwritten-163`, `wixqa_expertwritten-176`, `wixqa_simulated-028`, `wixqa_simulated-045`, `wixqa_simulated-086`, `wixqa_simulated-093`, `wixqa_simulated-095`, `wixqa_simulated-141`, `wixqa_simulated-154`, `wixqa_simulated-171`, `wixqa_simulated-174`, `wixqa_simulated-184` | 15 | 3: `wixqa_expertwritten-028`, `wixqa_simulated-045`, `wixqa_simulated-154` |
| Lost | 26: `wixqa_expertwritten-013`, `wixqa_expertwritten-026`, `wixqa_expertwritten-030`, `wixqa_expertwritten-034`, `wixqa_expertwritten-040`, `wixqa_expertwritten-059`, `wixqa_expertwritten-078`, `wixqa_expertwritten-080`, `wixqa_expertwritten-090`, `wixqa_expertwritten-116`, `wixqa_expertwritten-136`, `wixqa_expertwritten-143`, `wixqa_expertwritten-147`, `wixqa_expertwritten-191`, `wixqa_expertwritten-193`, `wixqa_simulated-021`, `wixqa_simulated-033`, `wixqa_simulated-040`, `wixqa_simulated-053`, `wixqa_simulated-076`, `wixqa_simulated-081`, `wixqa_simulated-102`, `wixqa_simulated-104`, `wixqa_simulated-139`, `wixqa_simulated-143`, `wixqa_simulated-182` | 21 | 5: `wixqa_expertwritten-013`, `wixqa_expertwritten-040`, `wixqa_expertwritten-059`, `wixqa_expertwritten-090`, `wixqa_simulated-040` |

**Comparison on the retrieved list** (counted from the records; not decided on). The baseline's retrieved list is its five passages, the experiment's the 50 candidates:

| | All questions | Single-article | Multi-article |
|---|---|---|---|
| Compared | 200 | 159 | 41 |
| Gained | 68 | 48 | 20 |
| Lost | 0 | 0 | 0 |

The first five candidates of the experiment run are the five passages of the baseline run, article and passage number in the same order, for all 200 questions, as section 2 expected. So 68 of the 82 questions that the baseline missed have every gold article among the 50 candidates (48 single-article, 20 multi-article), and 14 do not. Every one of the 26 lost questions still has every gold article among its 50 candidates: the reranker placed one below the fifth place.

**Both runs side by side** (from `run report`):

| Number | Baseline | Experiment |
|---|---|---|
| `all_found` on the generation list, all / single / multi | 118 of 200 (0.5900) / 105 of 159 (0.6604) / 13 of 41 (0.3171) | 110 of 200 (0.5500) / 99 of 159 (0.6226) / 11 of 41 (0.2683) |
| Mean `share_found` on the generation list, all / single / multi | 0.6317 / 0.6604 / 0.5203 | 0.6033 / 0.6226 / 0.5285 |
| `all_found` on the retrieved list, all / single / multi | 118 of 200 (0.5900) / 105 of 159 (0.6604) / 13 of 41 (0.3171) | 186 of 200 (0.9300) / 153 of 159 (0.9623) / 33 of 41 (0.8049) |
| Mean `share_found` on the retrieved list, all / single / multi | 0.6317 / 0.6604 / 0.5203 | 0.9483 / 0.9623 / 0.8943 |
| Status counts, all questions | answered 167, no_answer 33, error 0, timeout 0, call_limit 0 | answered 162, no_answer 38, error 0, timeout 0, call_limit 0 |
| Answers cut off | 0 | 0 |
| Cost of answering, total and per question (US dollars) | 0.03684222; 0.00018421 | 0.04083912; 0.00020420 |
| What the run spent, of its budget (US dollars) | 0.03684222 of 1.00 | 0.04083912 of 1.00 |
| Latency, median and 95th percentile (seconds) | 1.445; 2.047 | 2.951; 3.957 |

Among the single-article questions the status counts are answered 138, no_answer 21 in the baseline run and answered 130, no_answer 29 with the reranker; among the multi-article questions answered 29, no_answer 12 and answered 32, no_answer 9. The cost of answering is 0.02900122 (single-article) and 0.00784100 (multi-article) US dollar in the baseline run, 0.03206702 and 0.00877210 with the reranker. The latency, median and 95th percentile, is 1.421 and 2.100 seconds (single-article) and 1.486 and 1.990 (multi-article) in the baseline run, 2.924 and 4.131, and 3.108 and 3.553 with the reranker.

**What the reranker did with the candidates** (counted from `reranked` in the records). Of the 1,000 passages sent to generation (5 for each of 200 questions), 440 were among the first five of the search, 182 at places 6 to 10, 170 at places 11 to 20 and 208 at places 21 to 50. The count of gold articles found on the generation list rose for 24 questions (15 single-article, 9 multi-article) and fell for 30 (21 single-article, 9 multi-article). Among the multi-article questions, mean `share_found` rose from 0.5203 to 0.5285 while `all_found` fell from 13 to 11.

**Cost, tokens and latency.** The cost of answering is 1.11 times that of the baseline run (0.04083912 ÷ 0.03684222), 0.00399690 US dollar more, against the expectation of about the same cost in section 2. The embedding tokens are the same, 3,596; the input tokens of `gpt-6-luna` rose from 286,543 to 330,062 and its output tokens fell from 16,232 to 15,522: the passages the reranker chose are longer, the contexts holding 1,480,405 bytes against 1,273,524. The bound of a question that the run records is 0.00527526 US dollar, as in the baseline; no call was counted at its bound. The median latency is 1.506 seconds higher, below the 2 to 6 seconds per question that section 2 estimated for the reranker and below the 2.0 to 2.5 seconds that the timing check measured for the 50 longest passages (section 6); no question timed out.

**Questions whose status differs** (from `--per-question` of both runs): 37 of the 200, 21 from `answered` to `no_answer` and 16 from `no_answer` to `answered`. Of the 18 gained questions, 15 are `answered` in the experiment run and 3 `no_answer`; of the 26 lost, 18 `answered` and 8 `no_answer`.

**The sign test.** *n* = gained + lost = 18 + 26 = 44. *p* = min(1, 2 × Σ C(44, *i*) ÷ 2^44, *i* = 0 to 18) = 2 × 2,561,556,310,142 ÷ 17,592,186,044,416 = 1,280,778,155,071 ÷ 4,398,046,511,104 ≈ 0.2912, not below 0.05. The test is not needed for the verdict, since gained is not greater than lost; it is recorded as section 5 asks.

**Verdict of the rule of section 5:** not adopted by the rule, because neither condition holds: over all questions gained (18) is not greater than lost (26), and the sign test gives *p* ≈ 0.2912, not below 0.05; among the multi-article questions lost (5) is greater than gained (3). The decision is the owner's (section 8).

**Read next to the verdict.** Between two runs of one config no list changed (7.1), so on this evidence the 18 gained and the 26 lost questions come from the order the reranker gives, not from a difference between two runs. Of the two readings section 1 gave for a wrong hypothesis, the retrieved list rules out the second for most questions: 68 of the 82 baseline misses have every gold article among the 50 candidates, and the reranker brought 18 of them into the five, while it pushed a gold article out of the five for 26 questions the baseline had. The rise of `no_answer` from 33 to 38 is not decided on: between two runs of one config 20 statuses already changed (7.1), and no judge has scored any answer.

## 8. Decision

The decision names the experiment run and the baseline run.

**Not adopted**, by the owner on 2026-11-30, as the rule of section 5 gives. The recipe `ce-minilm-l6-n50` (`reranking.enabled`, `false` -> `"ce-minilm-l6-n50"`) is not adopted on the evidence of the experiment run `20261130T080441Z-exp-rerank-n50` (GitHub Actions workflow run 46378554147), compared with the baseline run `20261129T223523Z-baseline` (gained 18, lost 26, sign test *n* = 44, *p* ≈ 0.2912; among the multi-article questions gained 3, lost 5), read next to the repeat run `20261130T003933Z-baseline-repeat` of spec 004 (gained 0, lost 0). The cost of answering was 0.04083912 US dollar for the 200 questions, against 0.03684222 in the baseline run, and the median latency 2.951 seconds, against 1.445. Answer quality was not measured. The baseline stays `20261129T223523Z-baseline`.

**An observation for later work**, not part of the decision: on the retrieved list of 50 candidates, every gold article is present for 186 of the 200 questions (153 of 159 single-article, 33 of 41 multi-article), against 118 among the first five; 68 of the 82 questions that the baseline missed have every gold article among the 50 candidates (section 7.2). So the 50 candidates hold most of the gold articles that the first five miss, and this recipe brought fewer of them into the five (18 questions gained) than it pushed out (26 lost). Why it did so is not measured by this experiment: no other model, N or input was run, and the scores of the reranker were not examined against the gold articles. A later experiment, with a recipe of its own, can start from this observation.

## Amendments

None.

# Experiment: A reranker over a wider set of candidates (N = 50, k = 5)

**Spec**: [`specs/007-exp-reranker/spec.md`](spec.md)

**Created**: 2026-11-30

**Status**: Planned

Experiment 4 of the owner's plan of 2026-11-30 (`PROJECT.md`, "Decided"; row 5a of "Spec order"). Sections 1 to 6 are approved with the spec, before the run, and are not changed after it except by an amendment that the owner approves. Sections 7 and 8 are written after the run.

## 1. Hypothesis

In the baseline, the dense search orders the passages by the similarity of two vectors made separately, one of the question and one of the passage, and the first five go to generation. 82 of the 200 questions of `golden-001` miss at least one gold article in those five, and among the 41 multi-article questions 28 do (`evals/runs/20261129T223523Z-baseline/summary.json`). A reranker reads the question and a passage together and scores how well the passage answers the question. When it reorders the first 50 candidates of the search and the first five of its order go to generation, gold articles that the search placed between the 6th and the 50th place can come into the five. So more questions are expected to have every gold article in their generation list, most of all the multi-article questions, which need two articles or more in only five places.

Unlike experiment 1 (spec 004), this change can also lose: k stays 5, and a gold article that the search placed among the first five can be pushed out by the reranker. Every gain and every loss comes from the order the reranker gives. The retrieved list of 50 candidates is measured as well (constitution, Principle II): its `all_found` is the most that any reranker with N = 50 could reach on the generation list, so the result shows both how much the 50 candidates hold and how much of it the reranker brings into the five.

The hypothesis is wrong if gained is not greater than lost: then the reranker orders the candidates of this knowledge base no better than the dense search does, or the gold articles that are missing are not among the 50 candidates at all, which the retrieved list shows.

## 2. The one change

| Parameter (dotted path in `config` of `run.json`) | Value in the baseline run | Value in this experiment | Origin of the new value |
|---|---|---|---|
| `reranking.enabled` | `false` | the name of the recipe that the owner chooses below; recommended `"ce-minilm-l6-n50"` | The reranker: the owner's choice, chosen as a starting point, no run. N = 50: chosen as a starting point, no run |

The pipeline config of the experiment is `evals/configs/exp-rerank-n50.json`. It differs from `evals/configs/baseline-001.json` in this parameter and in its name, and in nothing else: k stays 5. The run check confirms it (constitution, Principle VI).

Why this leaf and no other: the record of the baseline run already holds `reranking.enabled` with the value `false`, and it cannot be edited. Spec 2 counts every leaf that only one of two configs has as a difference (spec 2, research.md, section 9). So a new leaf, such as `retrieval.rerank`, beside `reranking.enabled: false` would either be a second changed parameter or leave the record saying "no reranker" for a run that has one. The value of the one leaf is therefore the name of a recipe, and this document fixes what each name stands for. A different model, revision, N or shortening is a new name and a new experiment.

### The options for the reranker

The decision is the owner's (spec, FR-003). Each option is written as the recipe it would be. Common to all: N = 50 candidates from the search of the baseline; the first five of the reranked order go to generation, each passage whole, in the layout of the baseline; equal scores keep the order of the search; the reranker sees the question and the passage text as the index stores it.

**Figures used below.** From the repository: the index `wixqa-001` holds 11,656 passages, 2,946,269 tokens in all, so 252.8 tokens per passage on average as the embedding provider counts them (`evals/indexes/wixqa-001/build.json`); the questions of `golden-001` have about 18 tokens on average (3,596 embedding tokens for 200 questions, baseline run); a passage with its url and the fixed words of the layout is at most 2,381 bytes (spec 004, experiment.md, section 2). The baseline run spent 0.03684222 US dollar, and its median latency is 1.445 seconds. Every time and cost below is an **estimate, not a measurement**, unless a source is named.

| | **A1. Local cross-encoder, small** (recommended) | **A2. Local cross-encoder, base** | **A3. Local cross-encoder, large** | **B. `gpt-6-luna` as reranker** | **C. Hosted rerank service (Cohere)** |
|---|---|---|---|---|---|
| Recipe name | `ce-minilm-l6-n50` | `ce-bge-base-n50` | `ce-bge-m3-n50` | `luna-list-n50` | `cohere-v5-fast-n50` |
| Reranker | `cross-encoder/ms-marco-MiniLM-L6-v2`, revision `233902d25c440f23af6f7d6e94d2946bac0bee0a`; 22.7 million parameters; Apache 2.0; English, trained on MS MARCO | `BAAI/bge-reranker-base`, revision `2cfc18c9415c912f9d8155881c133215df768a70`; 278 million; MIT | `BAAI/bge-reranker-v2-m3`, revision `953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e`; 568 million; Apache 2.0; multilingual | `gpt-6-luna`, the model of `models.generation`; one call per question that receives the 50 candidates and returns their order (listwise); 50 calls per question (pointwise) would exceed the limit of 4 calls | `rerank-v5.0-fast` of Cohere; one call per question with the 50 candidates |
| Shortening | The pair cut at 512 tokens of the model's tokenizer, the passage shortened, the question kept | The same, 512 | The same, 512 | None: whole passages; the request holds at most about 120,000 tokens, within the 1,050,000 of the model | None: the service splits a document longer than its limit itself |
| Compute, or cost per run (200 questions × 50 candidates = 10,000 pairs) | No cost for reranking: the run costs about what the baseline cost, about 0.037 US dollar. About 0.3 TFLOP of compute per question | No cost; the run about 0.037. About 2.4 TFLOP per question | No cost; the run about 0.037. About 8.5 TFLOP per question | About 13,300 input tokens per call, 2.7 million for the run: about 0.27 US dollar, plus up to 0.02 for the reply, plus the baseline's 0.037: about 0.30 to 0.33 per run, 8 to 9 times the baseline | About 2.7 million tokens to rerank. If billed per token: about 0.054 (Fast) or 0.135 (Pro) US dollar. If billed per search: 200 searches, about 0.40 to 0.50. Plus the baseline's 0.037 |
| Latency added per question | About 2 to 6 seconds on the 4 CPUs of the runner; 7 to 20 minutes more for the run | About 16 to 48 seconds; 55 to 160 minutes more; close to the limit of 60 seconds at the slow end | About 57 to 170 seconds: above the limit of 60 seconds, so most questions would end as `timeout`. Not usable with N = 50 and the limit unchanged | One request of about 13,300 tokens: a few seconds; not measured | One call over the network: well under the limit; not measured |
| Bound of a question; call limit | Unchanged, 0.00527526 US dollar; not a model call (spec, FR-011) | The same | The same | A model call (FR-012). One reranking call has a bound of about 0.0125 (120,000 tokens at 0.10 per million, plus the reply); the bound of a question becomes about 0.0375 (three such calls after the embedding). Only two attempts at generation are left within the 4 calls | A model call to a new provider (FR-012); its bound depends on the unit of its price |
| Reproducibility | Strong: the files at a pinned revision with their digests; the same scores for the same input on the same runtime; a copy can be kept as a release asset, as the index dump is | Strong, as A1 | Strong, as A1 | Weak: `gpt-6-luna` is the only snapshot that the provider lists, so it is a name, not a frozen version; no temperature is sent; the order of 50 candidates may differ between two runs of the same config, and the repeat run of spec 004 does not measure that for a ranking | Medium: a named model version, but served by the provider, who may change or retire it; `rerank-v4.0-*` is already "previous generation" |
| What it adds to the project | A new dependency (a runtime for the model and its tokenizer) and a model download on the runner, about 91 MB; no key, no new provider; runs on the GitHub runner | The same, a download of about 1.1 GB | The same, about 2.3 GB | Nothing new: the key, the provider and the price list of the baseline. A reranking prompt and the reading of its reply | A new provider, a new key, a repository secret that the owner adds, and a new dependency or client. An amendment of spec 2: the price of the reranker adds an entry to the price list of the config, which spec 2 counts as a second changed parameter, and a price per search does not fit a price list per million tokens. An amendment of spec 3: its definition of a model call names two providers only |

**How the times were estimated.** The work of a cross-encoder on one pair is about 2 × its parameters outside the embedding table × the tokens of the pair, and a pair here has about 280 tokens (18 for the question, 253 for the passage, a few special ones). That gives the TFLOP figures of the table. The rate of the 4 CPUs of the runner is taken as 50 to 150 GFLOP per second for these models, which is an assumption, not a measurement. The check of FR-019 measures the time on the runner at no cost before the paid run.

**Recommendation: A1, `ce-minilm-l6-n50`.**

- It is the only local option that fits the time limit of 60 seconds with a wide margin at N = 50; A2 may fit and may not, and A3 does not.
- It costs nothing per run beyond the baseline, adds no key and no provider, and changes neither the bound of a question nor the call limit, so the run differs from the baseline in the reranker alone.
- It is fixed by a revision and digests, so the run can be repeated, which B cannot promise.
- C needs an amendment of spec 2 before its run could even count as an experiment run.
- Its cost: a new dependency and a download of about 91 MB on each run, and 7 to 20 more minutes per run. Its weakness: it is a small English model trained on web search questions, not on support articles; whether that is enough for WixQA is what the run measures. If it is not adopted, A2 is the next experiment of row 5b, with its own name.

### Everything else that the change touches, without being a parameter of its own

- **The retrieved list grows from 5 to 50 candidates; the generation list stays at 5.** Both are recorded and both are measured. With the same question vector, the first five candidates are the five passages of the baseline, in the same order, because the search is exact and equal similarities are ordered by article id and position.
- **The record grows.** Each entry holds 50 candidates with their similarities and scores instead of 5, about 230 bytes per candidate, since an article id has 64 characters. The contexts, which are most of `results.jsonl` (1,888,188 bytes in the baseline), stay as long, since five passages still go to generation. The record of the experiment run is expected at about 4 MB. This is an estimate.
- **The search returns 50 passages instead of 5.** It still compares the question with all 11,656 passages; only more rows are returned.
- **The time of a question** grows by the time of the reranker, within the limit of 60 seconds (FR-010).
- **For option A**: the files of the reranker are fetched and checked before the first question; the time this takes is not part of any question's latency.
- **For option B**: the bound of a question grows to about 0.0375 US dollar; the budget of 1.00 still covers the run, whose estimate is about 0.33.

Nothing else changes: k stays 5, the limit on output tokens 1,000, the time limit 60 seconds, the limit on model calls 4, the concurrency 1, and the instructions and the layout those of `baseline-001`.

### Sources, checked on 2026-11-30

| Fact | Source |
|---|---|
| Revisions, parameter counts and licences of the three local models | Hugging Face model API: `https://huggingface.co/api/models/cross-encoder/ms-marco-MiniLM-L6-v2`, `.../BAAI/bge-reranker-base`, `.../BAAI/bge-reranker-v2-m3` |
| The MiniLM model offers ONNX files besides the PyTorch weights; its card reports speed only on a GPU | `https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2` |
| The usage example of `bge-reranker-v2-m3` cuts pairs at 512 tokens | `https://huggingface.co/BAAI/bge-reranker-v2-m3` |
| The runner of a public repository has 4 CPUs and 16 GB of memory (a private one 2 CPUs and 8 GB); this repository is public | `https://docs.github.com/en/actions/reference/runners/github-hosted-runners`; the repository settings, read through the GitHub API |
| Wheels for Python 3.14 on Linux x86-64: `onnxruntime` 1.32.0, 27,780,528 bytes; `torch` 2.15.0, 539,172,352 bytes | `https://pypi.org/pypi/onnxruntime/json`, `https://pypi.org/pypi/torch/json` |
| `gpt-6-luna`: 1,050,000 tokens of context, 0.10 and 0.50 US dollar per million input and output tokens, one snapshot `gpt-6-luna`, structured outputs supported | `https://developers.openai.com/api/docs/models/gpt-6-luna` |
| Cohere rerank models `rerank-v5.0-fast`, `rerank-v5.0-pro` (32k context), `rerank-v4.0-*` "previous generation" | `https://docs.cohere.com/docs/models` |
| Cohere: "a single search unit is defined as one query with up to 100 documents"; documents over 500 tokens are split, and each chunk counts as a document | `https://cohere.com/pricing`, FAQ |
| Cohere moved Rerank 5 to billing per token on 2026-10-23: Fast 0.02, Pro 0.05 US dollar per million tokens; before, Rerank 4 Fast 2.00 and Pro 2.50 per 1,000 searches | A third-party page, `https://www.usagepricing.com/blueprint/activity/cohere-2026-10-23-rerank-5-per-token-pricing`; not confirmed by Cohere's own price list |

**Not checked**, with what will confirm it:

- The time of each local model on the runner: the check of FR-019 for the chosen model, at no cost.
- Cohere's current price and its unit: Cohere's own price list could not be read; the plan checks it again if the owner chooses C.
- The time of a reranking request of `gpt-6-luna` and how often its order differs between two runs: only a run would show it.
- Whether the scores of a local model differ between two runners of different processors: not measured by this feature.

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
- **Read next to the verdict:** the measured difference between two runs of one config, from the repeat run of spec 004, when it is recorded. For a local reranker the scores are fixed, so that difference comes from the question vectors and the answers alone.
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

**Cost and latency** are reported next to the result and are not part of the rule. With the recommended option the cost stays about that of the baseline and the latency grows by the reranker's time; with option B the cost is about 8 to 9 times the baseline's. A change that the rule adopts at a higher cost or a longer latency is named as such in the decision.

**What an adoption means.** Each experiment of row 5a is compared with the baseline run, and an adopted change does not become the starting point of the next experiment (`PROJECT.md`, "Decided", 2026-11-30). An adoption here records that this recipe finds more gold articles in five passages than the dense search alone, at the measured cost and latency. The run that combines the four experiments has a spec of its own.

The decision is the owner's. The rule gives a verdict; the owner records the decision in section 8.

## 6. Runs

| Run | Identifier | Config | Status |
|---|---|---|---|
| Baseline | `20261129T223523Z-baseline` | `baseline-001` | Recorded; accepted by the owner on 2026-11-30 |
| Experiment | not made yet | `exp-rerank-n50` | Not made |

- Experiment run: not made yet
- Compared with: `20261129T223523Z-baseline`

Every attempt, also one that failed or stopped at its budget, is listed here with its identifier and its outcome. The check of FR-019 (option A only) is not a run; its outcome, the two times and whether the scores were equal, is listed here once it is made, with the workflow run that made it.

## 7. Result

Not measured yet: the run has not been made.

When it is, this section holds the tables of the comparison and of both runs side by side, with the numbers of both lists, and the verdict of the rule of section 5.

## 8. Decision

The decision names the experiment run and the baseline run.

Not decided yet.

## Amendments

None.

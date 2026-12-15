# Experiment: The fused order of the search and an int8 reranker, after the article selection (E)

**Spec**: [`specs/015-exp-fused-rerank/spec.md`](spec.md)

**Created**: 2026-12-15

**Status**: Planned. No run of this document is made yet.

Experiment E of 2026-12-15, built on experiment C (`specs/014-exp-article-selection`, run `exp-select-k20`). Sections 1 to 6 are written before the runs and are not changed after them except by an amendment that the owner approves. Sections 7 and 8 are written after the runs.

**What kind of run this is.** Against the baseline run, the run `exp-fused-k20` differs in two parameters, `retrieval.selection` and `reranking.enabled`: under the constitution (Principle VI) it is a *combination run*, and a combination of changes. It is compared with the baseline run, and the verdict of section 5 is about the two changes together, not about either alone. Against C's run `exp-select-k20`, it differs in one parameter, `reranking.enabled`: that comparison isolates the one change of this spec and is reported next to the verdict. Each of the two parameters is measured alone against the baseline run by its own experiment run: `retrieval.selection` by C's run, `reranking.enabled` by the run `exp-rrf-int8-k20` of this spec. `run make` refuses the combination run until both are recorded, complete and pass their checks.

## 1. Hypothesis

The reranker of spec 007 alone, scoring 50 dense candidates and passing its own order, lost more questions than it gained at k = 5 (`20261130T080441Z-exp-rerank-n50`: 18 gained, 26 lost). Its order is good at the top and poor further down; the search order is the opposite. Fusing the two ranks keeps candidates that both place high and lowers those that only one of them likes. The article selection of C then removes the `feature_request` articles (2,049 of the 6,221 articles of the corpus, and only 2 of the 245 gold articles of `golden-001`) and repeated passages of one article, so the 20 places hold more distinct, relevant articles.

The hypothesis: the selection with the fused order passes more multi-article questions with every gold article in the generation list than the baseline run, without losing single-article questions, within the latency of the rule.

**Prediction from recorded data, no run.** Counted from the 50 dense candidates and the fp32 reranker scores recorded for each question in `20261130T080441Z-exp-rerank-n50` (same index `wixqa-001`, same question set), taking the first 20 articles of each order (scripts `/tmp/fa/at.py`, `/tmp/mam/sim.py` of the agents' workspace, not in the repository). `all_found` of the generation list, multi-article (41) / single-article (159):

| Order of the 50 candidates, first 20 passed | Multi-article | Single-article |
|---|---|---|
| The search (what the baseline passes) | 0.634 (26 of 41) | 0.830 (132 of 159) |
| The search, then the selection (C) | 0.683 (28 of 41) | 0.893 (142 of 159) |
| The reranker order (spec 007's rule) | 0.610 (25 of 41) | 0.874 (139 of 159) |
| The fused order, no selection (`exp-rrf-int8-k20`) | 0.634 (26 of 41) | 0.862 (137 of 159) |
| **The fused order, then the selection (E)** | **0.732 (30 of 41)** | **0.918 (146 of 159)** |

The same count with the scores of the int8 model, computed on the agent's container for all 10,000 recorded pairs (local measurement, not a WixQA-RAG run): the fused order with the selection gives 0.707 (29 of 41) / 0.925 (147 of 159); the fused order alone 0.634 / 0.862. The int8 scores differ from the fp32 ones by 0.22 in median (at most 1.43); the top-scored candidate is the same for 181 of 200 questions.

What would refute it: the run `exp-fused-k20` does not raise multi-article `all_found` by at least 0.01 over the baseline run, or lowers single-article `all_found` by more than 0.01.

What the result cannot show (Principle VI): against the baseline, which of the two changes caused a gained or a lost question. The comparison with C's run shows what the reranker adds on top of the selection.

## 2. The changes

| Parameter (dotted path in `config` of `run.json`) | Baseline run | C's run `exp-select-k20` | This run `exp-fused-k20` | Measured alone by |
|---|---|---|---|---|
| `retrieval.selection` | absent | `"articles-v1"` | `"articles-v1"` | C's run, against the baseline run |
| `reranking.enabled` | `false` | `false` | `"ce-minilm-l6-int8-rrf-n50"` | `exp-rrf-int8-k20`, against the baseline run |

The configs are `evals/configs/exp-fused-k20.json` (C's `exp-select-k20` with its name and `reranking.enabled`) and `evals/configs/exp-rrf-int8-k20.json` (`baseline-003` with its name and `reranking.enabled`).

### The recipe `ce-minilm-l6-int8-rrf-n50`

`ce-minilm-l6-n50` of spec 007 with two differences:

- **The model file** `onnx/model_qint8_avx512_vnni.onnx` of `cross-encoder/ms-marco-MiniLM-L6-v2` at revision `233902d25c440f23af6f7d6e94d2946bac0bee0a` (the revision of spec 007): 23,200,716 bytes, SHA-256 `3573b6b9593cb2f75987a31815d409ca3dd8808629118fd20451bb1a5d90cec7`, in place of `onnx/model.onnx` (91,011,230 bytes). The tokenizer is the same file. Downloaded on 2026-12-15 from `huggingface.co` at that revision; its bytes and SHA-256 agree with `size` and `lfs.sha256` of `https://huggingface.co/api/models/cross-encoder/ms-marco-MiniLM-L6-v2/revision/233902d25c440f23af6f7d6e94d2946bac0bee0a?blobs=true`, which names the same revision. The same bytes are stored under `model_qint8_arm64.onnx` and `model_qint8_avx512.onnx`; `model_quint8_avx2.onnx` is another file (SHA-256 `c80a8b34256ea453093d612e3ac48d3d965a0c0a48c7906709af8b8e28461bf9`).
- **`to_generation`** `rrf-c60-first-top_k`: the fused order of spec.md, Clarification 3. With `retrieval.selection`, the selection is made on the full fused order.

**Scoring time per pair, local measurement on the agent's container, not a WixQA-RAG run.** onnxruntime 1.32.0, the runtime settings of the recipe (CPUExecutionProvider, 4 intra-op threads, sequential, all graph optimizations, one pair per pass), an Intel Xeon at 2.10 GHz with 4 CPUs and AVX-512 VNNI; the pairs are the recorded candidates of the first questions of `20261130T080441Z-exp-rerank-n50` (295 tokens per pair on average), the passages rebuilt from the corpus with `line-pack-v1`. The fp32 scores equal the recorded ones exactly, which shows that the pairs are those of the run.

| Measurement | fp32 `model.onnx` | `model_quint8_avx2.onnx` | `model_qint8_avx512_vnni.onnx` |
|---|---|---|---|
| 1,000 pairs (20 questions), idle machine: median ms per pair | 37.8 | 41.5 | 24.2 |
| 2,000 pairs (40 questions), idle machine: median ms per pair | 36.7 | 37.7 | not timed |
| 2,000 pairs (40 questions), machine under other load: median ms per pair | 50.7 | 61.2 | 32.5 |

The signed int8 file took about 0.64 of the fp32 time in both runs that timed it; the unsigned one was not faster than fp32 on this CPU. The GitHub runner's CPU may differ; the label `rerank:check` times only the recipe `ce-minilm-l6-n50` (plan.md).

### Everything else that the change touches

- The retrieved list grows from 20 to 50 candidates, each with its reranker score; the generation list stays at 20.
- **Latency.** The reranker scores 50 pairs per question one by one. With fp32 it added 1.506 seconds to the median latency in spec 007's run on the GitHub runner. At about 0.64 of that time, int8 would add about 1.0 second to the baseline's 1.858, about 2.8 seconds in median: above the 2.5 seconds of the rule. An estimate from one run and a local measurement, no run.
- Cost: the reranker calls no provider; the context holds 20 passages, as in the baseline.

## 3. Baseline

| | |
|---|---|
| Baseline run | `20261215T142345Z-baseline-k20` |
| Its pipeline config | `baseline-003` |
| Question set | `golden-001` (golden), fingerprint `c5c7e3997778cd85cfb824c4605e771354a9c929ec061e5c06a3b62ebb71a2fa` |
| Index | `wixqa-001` |

Copied from `evals/runs/20261215T142345Z-baseline-k20/summary.json`:

| Number | All questions | Single-article | Multi-article |
|---|---|---|---|
| Questions | 200 | 159 | 41 |
| `all_found` on the generation list | 158 of 200 (0.7900) | 132 of 159 (0.8302) | 26 of 41 (0.6341) |
| Mean `share_found` on the generation list | 0.8158 | 0.8302 | 0.7602 |
| Status counts | answered 183, no_answer 17, error 0, timeout 0, call_limit 0 | answered 149, no_answer 10 | answered 34, no_answer 7 |
| Cost of answering, total (US dollars) | 0.12085782 | 0.09544222 | 0.02541560 |
| Latency, median and 95th percentile (seconds) | 1.858; 4.180 | 1.845; 4.180 | 1.985; 6.001 |

## 4. What is measured

- **The verdict rests on** the run `exp-fused-k20` against the baseline run: `share_all_found` of the generation list among the multi-article and the single-article questions, the median latency over all questions, from `run report`; and `run compare --first 20261215T142345Z-baseline-k20 --second <exp-fused-k20>`, gained and lost with their questions.
- **Reported next to it, not decided on:**
  - `run compare --first <exp-select-k20> --second <exp-fused-k20>`: the one change of this spec on top of the selection;
  - `run compare --first 20261215T142345Z-baseline-k20 --second <exp-rrf-int8-k20>`: the recipe alone against the baseline;
  - mean `share_found`, `all_found` of the retrieved list (50 candidates), status counts, cost, latency median and p95, for each run.
- **Not measured:** answer quality (no judging is asked for these runs); the speed of the int8 model on the runner apart from the latency of the run.

## 5. Decision rule

ARGO's acceptance rule, chosen as a starting point, no run. The rule is applied only to a complete run that passes its check. The change is **adopted** when all hold, against the baseline run `20261215T142345Z-baseline-k20`:

1. multi-article `share_all_found` of the generation list rises by at least 0.01;
2. single-article `share_all_found` of the generation list falls by at most 0.01;
3. the median latency over all questions is at most 2.5 seconds.

Otherwise it is **not adopted**. The cost is reported next to the verdict and is not part of the rule. The comparisons with C's run and with `exp-rrf-int8-k20` are reported and decide nothing.

The decision is the owner's; the rule gives a verdict.

## 6. Runs

| Run | Identifier | Config | Status |
|---|---|---|---|
| Baseline | `20261215T142345Z-baseline-k20` | `baseline-003` | Recorded; accepted by the owner on 2026-12-15 |
| C (selection alone) | not made yet | `exp-select-k20` | Spec 014 |
| The recipe alone | not made yet | `exp-rrf-int8-k20` | Label `run:exp-rrf-int8-k20` |
| E (combination) | not made yet | `exp-fused-k20` | Label `run:exp-fused-k20`, after both runs above are recorded on this branch |

Every attempt, also one that failed or stopped at its budget, is listed here with its outcome.

## 7. Result

All runs are compared with `20261215T142345Z-baseline-k20` and pass 20 passages to generation. Share of questions with every gold article in the list passed to generation:

| | Baseline k20 | exp-select-k20 (C) | exp-rrf-int8-k20 | exp-fused-k20 (E) |
|---|---|---|---|---|
| multi-article (41) | 0.634 | 0.683 | 0.634 | 0.707 |
| single-article (159) | 0.830 | 0.893 | 0.862 | 0.925 |
| all (200) | 0.790 | 0.850 | 0.815 | 0.880 |
| median latency | 1.86 s | 2.39 s | 3.29 s | 2.28 s |
| p95 latency | 4.18 s | 10.09 s | 9.87 s | 4.99 s |
| cost | $0.1209 | $0.1275 | $0.1265 | $0.1325 |
| "I don't know" answers | 17 | 25 | 27 | 24 |

Runs: `20261215T171658Z-exp-rrf-int8-k20` (workflow run 49600139688) and `20261215T174007Z-exp-fused-k20` (workflow run 49605093798). `exp-fused-k20` equals the prediction from recorded data with int8 scores (0.707 / 0.925). `exp-select-k20` and `exp-rrf-int8-k20` were made at the same time, which likely raised their latency; `exp-fused-k20` ran alone. Against C, the fused reranker adds +0.024 multi-article and +0.032 single-article. Fourteen questions answered by the baseline got "I don't know" in `exp-fused-k20` and seven went the other way. Answer quality is not judged.

## 8. Decision

- `exp-fused-k20`: adopted by the owner on 2026-12-15 as the best result. The rule of section 5 holds: multi-article +0.073, single-article +0.095, median latency 2.28 s.
- `exp-rrf-int8-k20`: not adopted on its own: no multi-article gain, median latency 3.29 s.

The baseline is not replaced by this decision.

## Amendments

None.

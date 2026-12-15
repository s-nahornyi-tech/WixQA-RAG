# Experiment: The decomposition of the question into search queries (H)

**Spec**: [`specs/017-exp-query-decomposition/spec.md`](spec.md)

**Created**: 2026-12-15

**Status**: Planned. No run of this document is made yet.

Experiment H of 2026-12-15, built on the new baseline `baseline-004` (experiment E, `specs/016-baseline-fused`). Sections 1 to 6 are written before the run and are not changed after it except by an amendment that the owner approves. Sections 7 and 8 are written after the run.

**What kind of run this is.** The run `exp-decompose-k20` differs from the baseline config `baseline-004` in one parameter, `retrieval.queries`: an experiment run (Principle VI), compared with the baseline run.

## 1. Hypothesis

A multi-article question often names one thing and needs a second article that it does not name: how to connect a domain, and the mailbox that needs it; how to cancel a plan, and what happens to the domain. One embedding of the whole question lands near the article it names; the second article sits lower or outside the 50 candidates, and neither the reranker nor the selection can bring back a candidate that the search did not return. Rewriting the question into one short query per needed article, searching each and merging the lists brings the second article into the candidates, where E's reranker and selection then place it.

The hypothesis: the decomposition passes more multi-article questions with every gold article in the generation list than the baseline run, without losing single-article questions (whose one query is the question itself, unchanged), within the latency of the rule.

**Prediction, estimate, no run.** Multi-article `share_all_found` of the generation list +0.05 to +0.10 over the baseline (from E's 0.707, 29 of 41: about 2 to 4 more questions of 41); single-article about unchanged (a simple question keeps itself as its one query; a needless split can lose its gold article). Cost about +0.01 to +0.02 US dollar per run: a decomposition call of about 200 to 300 input tokens (485 bytes of instructions and the question) and 20 to 60 output tokens at the prices of `gpt-6-luna` is about 0.00005 US dollar, about 0.01 for 200 questions, and the embedding of the queries adds well under 0.001. Latency +0.6 to +1.2 seconds in median: one more call to `gpt-6-luna` with reasoning effort `none` and a short output, and up to two more exact searches of 50 candidates. From E's median of 2.28 seconds that is about 2.9 to 3.5 seconds: near the limit of the rule. No count from recorded data is possible: no recorded run holds the candidates of a decomposed question.

What would refute it: the run `exp-decompose-k20` does not raise multi-article `share_all_found` by at least 0.01 over the baseline run, or lowers single-article `share_all_found` by more than 0.01.

What the result cannot show: whether a gain comes from the split into several queries or from the rewording of a question into one query; `queries` of each entry (`decomposed`, the number of queries) lets the gained and lost questions be read by that.

## 2. The change

| Parameter (dotted path in `config` of `run.json`) | Baseline (`baseline-004`) | This run `exp-decompose-k20` |
|---|---|---|
| `retrieval.queries` | absent | `"decompose-luna-v1"` |

The config is `evals/configs/exp-decompose-k20.json`: `baseline-004` with its name and the setting. The recipe is in plan.md, "The recipe `decompose-luna-v1`": one call to `gpt-6-luna` (reasoning effort `none`) with fixed instructions, 1 to 3 queries in strict JSON, one embedding call for them, each searched for 50 candidates, the lists merged by RRF (c = 60) over their dense ranks with one item per passage, the first 50; then E unchanged: the fused int8 reranker on the original question, the selection `articles-v1`, 20 passages to generation. A failed or unreadable decomposition falls back to the question itself, which is then searched as by E, and is recorded.

### Everything else that the change touches

- **Calls.** Three model calls per question when nothing fails, of `limits.max_calls` = 4, unchanged: one further attempt of the embedding or the generation remains, not two. The decomposition is never tried again.
- **Latency.** The decomposition is part of the latency of the question (estimate in section 1).
- **Cost.** The tokens of the decomposition are in `tokens` and `cost_usd` of each entry, and in `queries` of the entry and of `run.json`.
- **Bounds.** The bound of an embedding call covers 1,000 bytes of queries; calls to the generation model count at the larger of the generation and decomposition bounds; the bound of a question is that of `baseline-004` (plan.md).

## 3. Baseline

| | |
|---|---|
| Baseline run | the run of `baseline-004` by the label `run:baseline-fused` (spec 016), the baseline from 2026-12-16; `"baseline": true` in `runs.json` resolves it at run time |
| Its pipeline config | `baseline-004` |
| Question set | `golden-001` (golden) |
| Index | `wixqa-001` |

Until that run is recorded, E's run `20261215T174007Z-exp-fused-k20` (config `exp-fused-k20`, the same values as `baseline-004`) gives the numbers this document refers to: multi-article `share_all_found` of the generation list 0.707 (29 of 41), single-article 0.925 (147 of 159), median latency 2.28 seconds, cost 0.1325 US dollar, 24 "I don't know" answers. Section 7 uses the baseline run itself.

## 4. What is measured

- **The verdict rests on** the run `exp-decompose-k20` against the baseline run: `share_all_found` of the generation list among the multi-article and the single-article questions, the median latency over all questions, from `run report`; and `run compare --first <baseline> --second <exp-decompose-k20>`, gained and lost with their questions.
- **Reported next to it, not decided on:** cost; latency median and p95; status counts (with `call_limit` and `timeout`, which the extra call could raise); `all_found` of the retrieved list; from `run.json` `queries`: questions decomposed, fallbacks, tokens and cost of the decomposition; the number of queries among the gained and the lost questions.
- **Not measured:** answer quality (no judging is asked for this run).

## 5. Decision rule

ARGO's acceptance rule, chosen as a starting point, no run, with the latency limit of the owner's decision of 2026-12-15. The rule is applied only to a complete run that passes its check. The change is **adopted** when all hold, against the baseline run:

1. multi-article `share_all_found` of the generation list rises by at least 0.01;
2. single-article `share_all_found` of the generation list falls by at most 0.01;
3. the median latency over all questions is at most 3.5 seconds (raised from 2.5 seconds for these experiments by the owner on 2026-12-15).

Otherwise it is **not adopted**. The cost is reported next to the verdict and is not part of the rule.

The decision is the owner's; the rule gives a verdict.

## 6. Runs

| Run | Identifier | Config | Status |
|---|---|---|---|
| Baseline | the run of `run:baseline-fused` | `baseline-004` | In progress (spec 016) |
| H | not made yet | `exp-decompose-k20` | Label `run:exp-decompose-k20`, after the baseline is replaced, with the owner's go-ahead |

Every attempt, also one that failed or stopped at its budget, is listed here with its outcome.

## 7. Result

Not made yet.

## 8. Decision

Not made yet.

## Amendments

None.

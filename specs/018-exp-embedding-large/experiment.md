# Experiment: The large embedding model at its full size (J)

**Spec**: [`specs/018-exp-embedding-large/spec.md`](spec.md)

**Created**: 2026-12-15

**Status**: Planned. No index and no run of this document is made yet. The owner decided on 2026-12-16 how the run is counted: option A, the embedding model as one parameter (section 2, "What the code counts").

Experiment J of 2026-12-15. Sections 1 to 6 are written before the run and are not changed after it except by an amendment that the owner approves. Sections 7 and 8 are written after the run.

## 1. Hypothesis

Every recorded run embeds the passages and the questions with `text-embedding-3-small` at 1536 numbers. The baseline config `baseline-004` takes 50 dense candidates, fuses their order with a reranker's and keeps one passage per article; what the reranker can bring up is bounded by what the dense search puts among the 50. In E's run (`20261215T174007Z-exp-fused-k20`) the 50 candidates hold every gold article for 33 of the 41 multi-article questions, and the 20 passages passed to generation for 29 of them. `text-embedding-3-large` at its full 3072 numbers is OpenAI's stronger embedding model; a better dense order should put more gold articles among the 50 candidates and higher in them.

The hypothesis: with the passages and the questions embedded by `text-embedding-3-large`, the pipeline of `baseline-004` passes more multi-article questions with every gold article in the generation list than the baseline run, without losing single-article questions, within the latency of the rule.

**Prediction, estimate, no run.** Multi-article `share_all_found` of the generation list +0.02 to +0.06 over the baseline run (1 to 2 more of 41 questions: from 0.707 to about 0.73 to 0.77 on E's numbers). No recorded data predicts it: no run and no replay has used the large model on this corpus, so this is a guess from the gap between the 50 candidates and the 20 passages above, not a measurement. Single-article: no prediction beyond the bound of the rule; 147 of 159 already have their gold article in E's generation list.

What would refute it: the run does not raise multi-article `share_all_found` by at least 0.01 over the baseline run, or lowers single-article `share_all_found` by more than 0.01.

## 2. The change

| Parameter (dotted path in `config` of `run.json`) | Baseline config `baseline-004` | This run `exp-large-k20` |
|---|---|---|
| `models.embedding` | `"text-embedding-3-small"` | `"text-embedding-3-large"` |
| `index` | `"wixqa-001"` | `"wixqa-003"` |
| `prices[0]` | `text-embedding-3-small`, 0.02 / 0.0 | `text-embedding-3-large`, 0.13 / 0.0 |

The config is `evals/configs/exp-large-k20.json`. `wixqa-003` is `wixqa-001` with the large model: the same pinned corpus, the rule `line-pack-v1` with `max_chars` 2000, 11,656 passages; only `embedding`, the price and the cost of the build record differ (spec.md, AC-005).

### Why this is one change: the embedding model

- **The index follows the model.** An index is the corpus split by a rule and embedded by a model. With the corpus and the rule fixed, `wixqa-003` is the only index that `text-embedding-3-large` gives, and `wixqa-001` the only one that `text-embedding-3-small` gives. Changing `index` here is not a choice of its own.
- **The question model must be the index model.** A question vector is compared with passage vectors by cosine; vectors of two models live in two unrelated spaces (and here have different sizes, 1536 and 3072). `run make` refuses a config whose `models.embedding` is not the `model_requested` of its index's build record (spec 3, step 10), so neither half can be run alone.
- **The price is a fact about the model, not a setting.** `prices` changes nothing that is retrieved or answered; it makes the cost of the run computable. The entry of `text-embedding-3-small` is replaced, not kept, because the run makes no call to that model.

So under Principle VI, "an experiment differs from baseline by one parameter", the one parameter is the embedding model, and the three leaves move together as its consequence.

### What the code counts

Checked on 2026-12-15 with `runs.against_baseline` on the recorded config of E's run `20261215T174007Z-exp-fused-k20` (the config `baseline-004` except its name): it counts three parameters and refuses:

```text
the config differs from the baseline 20261215T174007Z-exp-fused-k20 in 3 parameters: index, models.embedding, prices; an experiment run differs in exactly one
```

The rule of spec 004 (step 10a) and spec 008 (row g) counts each leaf of the config: one leaf is an experiment run, two or more are a combination run, which is made only when each leaf was measured alone against the same baseline. Here no leaf can be measured alone, so the run is refused whatever is recorded first. The refusal comes after the audit and before any question is asked, so a label would spend nothing; it would still not make the run. This spec does not change the rule and does not go around it: how this run is counted is the owner's decision (plan.md, "The owner's decision").

**The owner's decision of 2026-12-16: option A.** The rule counts a change of the embedding model as one parameter, `models.embedding`, when the config differs from its baseline's in exactly `index`, `models.embedding` and `prices`, the build records of the two indexes name the two models and the same corpus and splitting, and the prices differ only by the entry of the embedding model (plan.md, "The owner's decision", "Decided"). Checked on 2026-12-16 with `runs.against_baseline` on the config `exp-large-k20` against the baseline `20261215T223438Z-baseline-fused`, in unit tests, no run: with a record of `wixqa-003` made from `wixqa-001`'s as AC-005 states it, the step gives the experiment block `models.embedding`, `"text-embedding-3-small"` -> `"text-embedding-3-large"`, with `baseline_index` `wixqa-001` and `index` `wixqa-003`; while `wixqa-003` has no build record, it refuses with row g's line and `the index wixqa-003 has no build record in evals/indexes`.

### Everything else that the change touches

- **Latency.** The exact search compares the question with all 11,656 passage vectors, now of 3072 numbers: about 125 against 71 milliseconds per search over random vectors of the two sizes, local measurement on the agent's container, not a WixQA-RAG run. About +0.05 seconds on E's median of 2.28 seconds, under the 3.5 seconds of the rule. The embedding call of the question may also take longer; not measured.
- **Cost.** The index: about 0.38 US dollar once (2,946,269 tokens × 0.13 ÷ 1,000,000, estimate from `wixqa-001`'s record, no build), against 0.0589 for `wixqa-001`. The run: about E's 0.133 US dollar; the question embeddings cost 6.5 times more per token and are about 1 % of a run. Estimates, no run.
- **Storage.** About 140 MB of vectors (11,656 × 3072 × 4 bytes) in the store and in the snapshot, against about 70 MB for `wixqa-001`.

## 3. Baseline

| | |
|---|---|
| Baseline run | the current baseline of `evals/baseline.json` when the run is made: the run of `baseline-004` (`run:baseline-fused`, spec 016), which becomes the baseline on 2026-12-16 |
| Its pipeline config | `baseline-004` |
| Question set | `golden-001` (golden), fingerprint `c5c7e3997778cd85cfb824c4605e771354a9c929ec061e5c06a3b62ebb71a2fa` |
| Index | `wixqa-001` |

Until that run is recorded, the numbers of the same config are those of E's run `20261215T174007Z-exp-fused-k20`, from `run report`: multi-article `all_found` of the generation list 29 of 41 (0.7073), single-article 147 of 159 (0.9245), all 176 of 200 (0.8800); retrieved list (50 candidates) multi 33 of 41 (0.8049), single 153 of 159 (0.9623); answered 176, no_answer 24; cost of answering 0.13247682 US dollar; latency median 2.281 s, p95 4.988 s. Section 7 uses the baseline run's own numbers.

## 4. What is measured

- **The verdict rests on** the run `exp-large-k20` against the baseline run: `share_all_found` of the generation list among the multi-article and the single-article questions and the median latency over all questions, from `run report`; and `run compare --first <baseline> --second <exp-large-k20>`, gained and lost with their questions.
- **Reported next to it, not decided on:** `all_found` of the retrieved list (the 50 candidates), mean `share_found`, status counts, cost, latency median and p95; the cost of the build of `wixqa-003` from its record.
- **Not measured:** answer quality (no judging is asked for this run); a shortened size of the large model (owner's decision of 2026-12-15: the full 3072).

## 5. Decision rule

ARGO's acceptance rule, chosen as a starting point, no run, with the latency bound of the owner's decision of 2026-12-15 for these experiments. The rule is applied only to a complete run that passes its check. The change is **adopted** when all hold, against the baseline run:

1. multi-article `share_all_found` of the generation list rises by at least 0.01;
2. single-article `share_all_found` of the generation list falls by at most 0.01;
3. the median latency over all questions is at most 3.5 seconds.

Otherwise it is **not adopted**. The cost of the run and of the index is reported next to the verdict and is not part of the rule.

The decision is the owner's; the rule gives a verdict.

## 6. Runs

| Run | Identifier | Config | Status |
|---|---|---|---|
| Baseline | the run of `baseline-004` (spec 016) | `baseline-004` | Not recorded yet; becomes the baseline on 2026-12-16 |
| The index `wixqa-003` | workflow run not made yet | `index build --index wixqa-003 --embedding-model text-embedding-3-large` | Label `acceptance:full`, after the owner's go-ahead |
| J | not made yet | `exp-large-k20` | Label `run:exp-large-k20`, after the index is recorded and the go-ahead; the owner's decision of section 2 is made (option A, 2026-12-16) |

Every attempt, also one that failed or stopped at its budget, is listed here with its outcome.

## 7. Result

Not made yet.

## 8. Decision

Not made yet.

## Amendments

None.

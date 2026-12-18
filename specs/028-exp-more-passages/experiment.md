# Experiment: More passages in the context (k = 30 and k = 40)

**Spec**: [`specs/028-exp-more-passages/spec.md`](spec.md)

**Created**: 2026-12-18

**Status**: Runs requested.

## 1. Hypothesis

The baseline passes the first 20 passages of the reranked order of 50 candidates to generation. For 19 of 200 questions every gold article is among the 50 candidates but not among the first 20. With more of the reranked order in the context, the generator sees those articles and answers more of these questions correctly; the added passages are lower in the order and may distract it.

**Prediction, estimate, no run.** *correct* over all questions rises by 2 to 8 of 200 against 98 at k = 30, and by no more at k = 40; `no_answer` falls. What would refute it: *correct* does not rise by at least 2 of 200 at either k.

Free replay (from the recorded scores of the 50 candidates of the baseline run, which reproduce its generation lists for 200 of 200 questions): questions with every gold article in the first k: k = 20: 172 (multi-article 28 of 41), k = 30: 183 (30), k = 40: 188 (34), k = 50: 191 (36).

## 2. The change

| Parameter | Baseline config `baseline-006` | `exp-passages-k30` | `exp-passages-k40` |
|---|---|---|---|
| `retrieval.top_k` | 20 | 30 | 40 |

## 3. Baseline

| | |
|---|---|
| Baseline run | `20261217T055646Z-baseline-noselect` (`baseline-006`), the current baseline of `evals/baseline.json`, accepted 2026-12-18 |
| Judging on *correct* used for the comparison | `20261217T053234Z-judge-002-noselect` of `20261217T052126Z-exp-noselect-large`, the same config: 98 of 200, `no_answer` 11; TPR 100 of 100, TNR 95 of 100. The baseline run itself is not judged (spec 026, clarification 6). |
| Question set | `golden-001` |

## 4. What is measured

- **The verdict rests on** *correct* of each run's judging with `judge-002` against the judging above: accepted answers over all, single-article and multi-article questions; gained and lost with their questions and an exact two-sided sign test.
- **Reported next to it:** `no_answer`, `all_found` of the generation list, cost, latency median and p95, from `run report` and `run compare`.
- Calibration note: the errors in the calibration set are made on purpose and are easier to find than the errors of real answers, so TPR and TNR are likely higher than on real answers.

## 5. Decision rule

Chosen as a starting point, no run; the rule of spec 023. It applies only to a complete run and a complete judging whose TPR and TNR of *correct* reach 0.90. A value of k is **adopted** when, against the judging of 98:

1. *correct* over all questions rises by at least 0.01 (2 of 200);
2. *correct* over single-article questions falls by at most 0.01;
3. the median latency over all questions is at most 3.5 seconds.

When both values pass, the one with the higher *correct* over all questions is proposed; on a tie, the smaller k. The comparison is made between two different runs of answers, so part of a difference of a few questions is the variation of generation between runs. The decision is the owner's; the rule gives a verdict.

## 6. Runs

| Run | Identifier | Config | Status |
|---|---|---|---|
| Baseline | `20261217T055646Z-baseline-noselect` | `baseline-006` | Complete; accepted 2026-12-18 |
| k = 30 | — | `exp-passages-k30` | Requested by the label `run:exp-passages-k30` |
| k = 40 | — | `exp-passages-k40` | Requested by the label `run:exp-passages-k40` |

## 7. Result

Pending the runs and their judgings.

# Experiment: The baseline without the selection of one passage per article

**Spec**: [`specs/023-exp-no-selection/spec.md`](spec.md)

**Created**: 2026-12-17

**Status**: Planned. Sections 1 to 6 are written before the run; sections 7 and 8 after it.

## 1. Hypothesis

The selection `articles-v1` (spec 014) passes to generation only the first passage of each article. When the answer needs a later passage of a gold article (a condition, a limit, a later step), the generator does not see it: it leaves the condition out, which *correct* rejects, or answers "I don't know.". Without the selection, the first 20 passages of the reranked order reach generation, including several passages of one article.

**Prediction, estimate, no run.** *correct* over all questions rises by 3 to 10 of 200 against J's 75; `all_found` of the generation list falls, by an amount that no record predicts. What would refute it: *correct* over all questions does not rise by at least 2 of 200 (0.01).

## 2. The change

| Parameter | Baseline config `baseline-005` | This run `exp-noselect-large` |
|---|---|---|
| `retrieval.selection` | `"articles-v1"` | absent |

## 3. Baseline

| | |
|---|---|
| Baseline run | `20261216T125736Z-baseline-large` (J), the current baseline of `evals/baseline.json` |
| Its judging on *correct* | `20261216T231234Z-judge-002-large`: 75 of 200 (single-article 67 of 159, multi-article 8 of 41), `no_answer` 20; TPR 100 of 100, TNR 95 of 100 |
| Question set | `golden-001` |

## 4. What is measured

- **The verdict rests on** *correct* of the run's judging with `judge-002` against J's judging: accepted answers over all, single-article and multi-article questions; gained and lost with their questions.
- **Reported next to it:** `no_answer`, `all_found` of the generation and retrieved lists, cost, latency median and p95, from `run report` and `run compare`.
- Calibration note: the errors in the calibration set are made on purpose and are easier to find than the errors of real answers, so TPR and TNR are likely higher than on real answers.

## 5. Decision rule

Chosen as a starting point, no run. The rule applies only to a complete run and a complete judging whose TPR and TNR of *correct* reach 0.90. The change is **adopted** when, against J:

1. *correct* over all questions rises by at least 0.01 (2 of 200);
2. *correct* over single-article questions falls by at most 0.01;
3. the median latency over all questions is at most 3.5 seconds.

Otherwise it is **not adopted**. The judge is not repeated, so the run-to-run variation of its verdicts is not measured; the gained and lost counts are reported with an exact sign test. The decision is the owner's; the rule gives a verdict.

## 6. Runs

| Run | Identifier | Config | Status |
|---|---|---|---|
| Baseline | `20261216T125736Z-baseline-large` | `baseline-005` | Complete; judged with `judge-002` (spec 022) |
| The experiment | not made yet | `exp-noselect-large` | |
| Its judging | not made yet | `judge-002` | |

## 7. Result

Not made yet.

## 8. Decision

Not made yet.

## Amendments

None.

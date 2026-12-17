# Experiment: Whole articles of the selected passages in the context

**Spec**: [`specs/024-exp-whole-articles/spec.md`](spec.md)

**Created**: 2026-12-17

**Status**: Run and judged; waiting for the owner's decision.

## 1. Hypothesis

J passes one passage per article; a condition in a later passage of a found article never reaches generation. Passing each selected article whole (at most 6 passages) raises *correct*, keeping the generation list of J.

**Prediction, estimate, no run.** *correct* over all questions rises by 3 to 10 of 200 against J's 75. What would refute it: *correct* over all questions does not rise by at least 2 of 200.

## 2. The change

| Parameter | `baseline-005` | `exp-whole-articles` |
|---|---|---|
| `context.passages` | `"all-retrieved"` | `"articles-whole-v1"` |

## 3. Baseline

J, `20261216T125736Z-baseline-large`, judged with `judge-002` as `20261216T231234Z-judge-002-large`: 75 of 200 (single-article 67 of 159, multi-article 8 of 41), `no_answer` 20; TPR 100 of 100, TNR 95 of 100.

## 4. What is measured

*correct* against J in the three breakdowns, gained and lost with an exact sign test; next to it `no_answer`, the generation list, cost and latency.

## 5. Decision rule

As in the spec, chosen as a starting point, no run: adopted when *correct* over all questions rises by at least 0.01, single-article *correct* falls by at most 0.01, and the median latency is at most 3.5 seconds.

## 6. Runs

| Run | Identifier | Config | Status |
|---|---|---|---|
| Baseline | `20261216T125736Z-baseline-large` | `baseline-005` | Complete; judged with `judge-002` |
| The experiment | `20261217T055912Z-exp-whole-articles` | `exp-whole-articles` | Complete, passes its check; spent 0.33440038 US dollar |
| Its judging | `20261217T060944Z-judge-002-whole` | `judge-002` | Complete, passes its check; spent 0.342224 US dollar |

## 7. Result

Computed from the records of the two judgings, `evals/golden/golden-001.json` and each run's `results.jsonl` and `summary.json`. Calibration on the 200 items of *correct*: TPR 1.0000 (100 of 100), TNR 0.9500 (95 of 100), as J's judging; both reach the threshold of 0.90. Note: the errors in the calibration set are made on purpose and are easier to find than the errors of real answers, so TPR and TNR are likely higher than on real answers.

| | J | Whole articles | Change |
|---|---|---|---|
| *correct*, all (200) | 75 (0.375) | 97 (0.485) | +22 (+0.110) |
| *correct*, single-article (159) | 67 (0.421) | 87 (0.547) | +20 (+0.126) |
| *correct*, multi-article (41) | 8 (0.195) | 10 (0.244) | +2 (+0.049) |
| `no_answer` | 20 | 17 | -3 |
| `all_found` of the generation list, all | 180 | 180 | 0 |
| Median latency, all | 2.68 s | 2.53 s | -0.15 s |
| Cost of the run | 0.13535478 USD | 0.33440038 USD | +0.199 |

Gained on *correct* 33, lost 11 (exact sign test p = 0.001). For context, against the adopted run without the selection (`20261217T052126Z-exp-noselect-large`, 98 of 200): 21 questions accepted only here, 22 only there (p = 1.0), at 2.5 times its cost.

Verdict of the rule: **adopted** against J (condition 1: +0.110; condition 2: single-article +0.126; condition 3: 2.53 s).

## 8. Decision

Waiting for the owner.

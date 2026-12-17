# Experiment: An instruction that asks for every condition and for partial answers

**Spec**: [`specs/025-exp-prompt-conditions/spec.md`](spec.md)

**Created**: 2026-12-17

**Status**: Run and judged; waiting for the owner's decision.

## 1. Hypothesis

The answers of J are rejected on *correct* mostly for leaving out an essential condition, and J refuses some questions whose articles reached generation. An instruction that asks for every stated condition, and for a partial answer instead of a refusal, raises *correct*.

**Prediction, estimate, no run.** *correct* over all questions rises by 3 to 10 of 200 against J's 75; `no_answer` falls below J's 20. What would refute it: *correct* over all questions does not rise by at least 2 of 200.

## 2. The change

| Parameter | `baseline-005` | `exp-prompt-conditions` |
|---|---|---|
| `prompts.instructions` | the instruction of J | the text in `evals/configs/exp-prompt-conditions.json` |

## 3. Baseline

J, `20261216T125736Z-baseline-large`, judged with `judge-002` as `20261216T231234Z-judge-002-large`: 75 of 200 (single-article 67 of 159, multi-article 8 of 41), `no_answer` 20; TPR 100 of 100, TNR 95 of 100.

## 4. What is measured

*correct* against J (all, single-article, multi-article), gained and lost with an exact sign test; reported next to it: `no_answer`, length of the answers, cost, latency. Calibration note: the errors in the calibration set are made on purpose and are easier to find than the errors of real answers, so TPR and TNR are likely higher than on real answers.

## 5. Decision rule

As in the spec, chosen as a starting point, no run: adopted when *correct* over all questions rises by at least 0.01, single-article *correct* falls by at most 0.01, and the median latency is at most 3.5 seconds.

## 6. Runs

| Run | Identifier | Config | Status |
|---|---|---|---|
| Baseline | `20261216T125736Z-baseline-large` | `baseline-005` | Complete; judged with `judge-002` |
| The experiment | `20261217T054555Z-exp-prompt-conditions` | `exp-prompt-conditions` | Complete, passes its check; spent 0.14361018 US dollar |
| Its judging | `20261217T055637Z-judge-002-prompt` | `judge-002` | Complete, passes its check; spent 0.371629 US dollar |

## 7. Result

Computed from the records of the two judgings, `evals/golden/golden-001.json` and each run's `results.jsonl`. Calibration on the 200 items of *correct*: TPR 1.0000 (100 of 100), TNR 0.9500 (95 of 100), the same as J's judging; both reach the threshold of 0.90. Note: the errors in the calibration set are made on purpose and are easier to find than the errors of real answers, so TPR and TNR are likely higher than on real answers.

| | J | New instruction | Change |
|---|---|---|---|
| *correct*, all (200) | 75 (0.375) | 76 (0.380) | +1 |
| *correct*, single-article (159) | 67 (0.421) | 71 (0.447) | +4 |
| *correct*, multi-article (41) | 8 (0.195) | 5 (0.122) | -3 |
| `no_answer` | 20 | 0 | -20 |
| Mean length of an answer, characters | 449 | 758 | +309 |
| Median latency, all | 2.68 s | 2.68 s | 0.00 s |
| Cost of the run | 0.13535478 USD | 0.14361018 USD | |

Gained on *correct* 12, lost 11 (exact sign test p = 1.0). The generation lists are those of J (180 of 200 with every gold article). The new instruction removed every refusal, but the answers it gave in their place were mostly rejected, and longer answers did not gain overall.

Verdict of the rule: **not adopted** (condition 1 fails: +0.005 over all questions; conditions 2 and 3 hold).

## 8. Decision

Waiting for the owner.

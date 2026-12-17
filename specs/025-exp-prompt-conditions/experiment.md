# Experiment: An instruction that asks for every condition and for partial answers

**Spec**: [`specs/025-exp-prompt-conditions/spec.md`](spec.md)

**Created**: 2026-12-17

**Status**: Planned. Sections 1 to 6 are written before the run; sections 7 and 8 after it.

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
| The experiment | not made yet | `exp-prompt-conditions` | |
| Its judging | not made yet | `judge-002` | |

## 7. Result

Not made yet.

## 8. Decision

Not made yet.

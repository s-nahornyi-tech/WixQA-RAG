# Experiment: Neighbor passages of the generation list in the context

**Spec**: [`specs/027-exp-neighbor-passages/spec.md`](spec.md)

**Created**: 2026-12-18

**Status**: Run, judged and decided: not adopted by the owner on 2026-12-19.

## 1. Hypothesis

The answers that *correct* rejects mostly leave out a condition (a period, a plan, a requirement) that the found article states next to the passage that was found. Passing, around each passage of the generation list, the passage before it and the passage after it in its article raises *correct*, keeping the generation list of `baseline-006`.

**Prediction, estimate, no run.** *correct* over all questions rises by 2 to 8 of 200 against the reference's 98. What would refute it: *correct* over all questions does not rise by at least 2 of 200.

## 2. The change

| Parameter | `baseline-006` | `exp-neighbor-passages` |
|---|---|---|
| `context.passages` | `"all-retrieved"` | `"neighbors-1-v1"` |

## 3. Reference

The run of the adopted experiment without the selection, `20261217T052126Z-exp-noselect-large` (config `exp-noselect-large`, equal to `baseline-006` but for its name), judged with `judge-002` as `20261217T053234Z-judge-002-noselect`: 98 of 200 (single-article 88 of 159, multi-article 10 of 41), `no_answer` 11. The baseline of `evals/baseline.json`, `20261217T055646Z-baseline-noselect`, is a run of `baseline-006` that is not judged; `run make` compared the run with it for the one changed parameter.

## 4. What is measured

*correct* against the reference in the three breakdowns, gained and lost with an exact sign test; next to it `no_answer`, the generation list, the size of the context, cost and latency.

## 5. Decision rule

As in the spec, chosen as a starting point, no run: adopted when *correct* over all questions rises by at least 0.01 (2 of 200), single-article *correct* falls by at most 0.01, `no_answer` rises by at most 2, and the median latency is at most 3.5 seconds.

## 6. Runs

| Run | Identifier | Config | Status |
|---|---|---|---|
| Reference | `20261217T052126Z-exp-noselect-large` | `exp-noselect-large` | Complete; judged with `judge-002` |
| The experiment | `20261218T060332Z-exp-neighbor-passages` | `exp-neighbor-passages` | Complete, passes its check; spent 0.20321668 US dollar |
| Its judging | `20261218T061545Z-judge-002-neighbors` | `judge-002` | Complete, passes its check; spent 0.345415 US dollar |

## 7. Result

Computed from the records of the two judgings, `evals/golden/golden-001.json` and each run's `results.jsonl` and `summary.json`. Calibration on the 200 items of *correct*: TPR 1.0000 (100 of 100), TNR 0.9500 (95 of 100); both reach the threshold of 0.90. Note: the errors in the calibration set are made on purpose and are easier to find than the errors of real answers, so TPR and TNR are likely higher than on real answers.

| | Reference | Neighbors ±1 | Change |
|---|---|---|---|
| *correct*, all (200) | 98 (0.490) | 97 (0.485) | -1 (-0.005) |
| *correct*, single-article (159) | 88 (0.553) | 86 (0.541) | -2 (-0.013) |
| *correct*, multi-article (41) | 10 (0.244) | 11 (0.268) | +1 (+0.024) |
| `no_answer` | 11 | 14 | +3 |
| `all_found` of the generation list, all | 172 | 172 | 0 |
| Mean input tokens of the generation call | 6,087 | 9,615 | +58 % |
| Median latency, all | 2.73 s | 2.89 s | +0.16 s |
| Cost of the run | 0.13232198 USD | 0.20321668 USD | +0.071 (+54 %) |

Gained on *correct* 17, lost 18 (exact sign test p = 1.0). `no_answer`: 6 questions in both runs, 8 new, 5 no longer.

Verdict of the rule: **not adopted** (condition 1: -0.005, below +0.01; condition 2: single-article -0.013, below -0.01; condition 3: `no_answer` +3, above +2; condition 4: 2.89 s holds).

## 8. Decision

Not adopted by the owner on 2026-12-19 (in chat, the answer "Не принято" to the question whether to record the decision as not adopted), as the rule says. `baseline-006` stays the baseline config; the run is kept in the registry as a measurement, with the decision in `evals/results-manifest.json`.

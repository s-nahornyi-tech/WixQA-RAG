# Experiment: The baseline without the selection of one passage per article

**Spec**: [`specs/023-exp-no-selection/spec.md`](spec.md)

**Created**: 2026-12-17

**Status**: Run, judged and decided: adopted by the owner on 2026-12-17.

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
| The experiment | `20261217T052126Z-exp-noselect-large` | `exp-noselect-large` | Complete, passes its check (workflow run 49982831356); spent 0.13232198 US dollar |
| Its judging | `20261217T053234Z-judge-002-noselect` | `judge-002` | Complete, passes its check (workflow run 49984410557); spent 0.34657 US dollar |

## 7. Result

Computed from the records of the two judgings (`questions.jsonl`, `items.jsonl`), `evals/golden/golden-001.json` and each run's `results.jsonl` and `summary.json`.

Calibration on the 200 items of *correct*: the new judging TPR 1.0000 (100 of 100), TNR 0.9500 (95 of 100); J's judging the same. Both reach the threshold of 0.90. Note: the errors in the calibration set are made on purpose and are easier to find than the errors of real answers, so TPR and TNR are likely higher than on real answers.

| | J | Without the selection | Change |
|---|---|---|---|
| *correct*, all (200) | 75 (0.375) | 98 (0.490) | +23 (+0.115) |
| *correct*, single-article (159) | 67 (0.421) | 88 (0.553) | +21 (+0.132) |
| *correct*, multi-article (41) | 8 (0.195) | 10 (0.244) | +2 (+0.049) |
| `no_answer` | 20 | 11 | -9 |
| `all_found` of the generation list, all | 180 | 172 | -8 |
| `all_found` of the generation list, multi-article | 29 | 28 | -1 |
| Median latency, all | 2.68 s | 2.73 s | +0.05 s |
| 95th percentile latency | 4.38 s | 3.55 s | |
| Cost of the run | 0.13535478 USD | 0.13232198 USD | |

Gained on *correct* 31, lost 8; an exact two-sided sign test on the 39 questions whose outcome differs gives p = 0.0003. Single-article: gained 27, lost 6; multi-article: gained 4, lost 2. The judge is not repeated, so the run-to-run variation of its verdicts is not measured.

Gained: wixqa_expertwritten-002, -030, -033, -045, -050, -051, -066, -087, -089, -097, -123, -132, -175, -177, -188, -191, -200; wixqa_simulated-039, -048, -055, -058, -064, -084, -112, -126, -143, -144, -149, -153, -195, -196. Lost: wixqa_expertwritten-187, -193, -194; wixqa_simulated-036, -115, -156, -176, -180.

Verdict of the rule: **adopted** (condition 1: +0.115 over all questions; condition 2: single-article rises by 0.132; condition 3: median latency 2.73 s).

## 8. Decision

**Adopted**, by the owner on 2026-12-17 (in chat, in Russian: "Принимаю"), as the rule says. The baseline stays `20261216T125736Z-baseline-large` until a run of a config without the selection is accepted as the baseline.

## Amendments

None.

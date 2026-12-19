# Experiment: More passages in the context (k = 30 and k = 40)

**Spec**: [`specs/028-exp-more-passages/spec.md`](spec.md)

**Created**: 2026-12-18

**Status**: Run, judged and decided: not adopted by the owner on 2026-12-18, for both values.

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
| Judged run of the baseline's config | `20261217T052126Z-exp-noselect-large` | `exp-noselect-large` | Judged `20261217T053234Z-judge-002-noselect` (spec 023) |
| k = 30 | `20261218T060835Z-exp-passages-k30` | `exp-passages-k30` | Complete, passes its check (workflow run 50237448653); spent 0.19020018 US dollar |
| Its judging | `20261218T062955Z-judge-002-k30` | `judge-002` | Complete, passes its check (workflow run 50240377782); spent 0.341202 US dollar |
| k = 40, first attempt | `20261218T061932Z-exp-passages-k40` | `exp-passages-k40` | Complete and checked on the runner (workflow run 50237461516), spent 0.24642918 US dollar, **not recorded**: the branch moved while it ran (the record of k = 30 was pushed first), so the workflow refused to push. Its artifact `run-exp-passages-k40` holds the files; it takes no part in the result |
| k = 40 | `20261218T064925Z-exp-passages-k40` | `exp-passages-k40` | Complete, passes its check (workflow run 50242964784); spent 0.24690148 US dollar |
| Its judging | `20261218T070034Z-judge-002-k40` | `judge-002` | Complete, passes its check (workflow run 50244449733); spent 0.345696 US dollar |

Spent in all by this experiment: 1.37 US dollar (three runs and two judgings).

## 7. Result

Computed from the records of the three judgings (`questions.jsonl`), `evals/golden/golden-001.json` and each run's `results.jsonl` and `summary.json`.

Calibration on the 200 items of *correct*: both new judgings TPR 1.0000 (100 of 100), TNR 0.9500 (95 of 100), as the comparison judging. All reach the threshold of 0.90. Note: the errors in the calibration set are made on purpose and are easier to find than the errors of real answers, so TPR and TNR are likely higher than on real answers.

| | k = 20 (98) | k = 30 | k = 40 |
|---|---|---|---|
| *correct*, all questions | 98 of 200 | 97 | 92 |
| *correct*, single-article | 88 of 159 | 86 | 80 |
| *correct*, multi-article | 10 of 41 | 11 | 12 |
| gained / lost against k = 20 | — | 15 / 16 (sign test p = 1.0) | 10 / 16 (p = 0.33) |
| `no_answer` | 11 | 17 | 12 |
| every gold article in the generation list | 172 | 183 | 188 |
| cost of answering per run, US dollar | 0.132 | 0.190 | 0.247 |
| latency median / p95, seconds | 2.73 / 3.55 | 2.57 / 4.35 | 2.51 / 5.77 |

The k = 20 column is the run `20261217T052126Z-exp-noselect-large`, the judged run of the same config as the baseline.

**By the rule of section 5:** k = 30 does not raise *correct* by 2 (−1): not adopted. k = 40 lowers *correct* by 6 and single-article *correct* by 8 of 159 (more than 0.01): not adopted.

**The questions that more passages were meant to help.** At k = 30 the gold articles reach generation for 11 more questions; 3 of them were gained (`wixqa_expertwritten-070`, `wixqa_simulated-115`, `wixqa_simulated-156`) and 1 lost (`wixqa_simulated-144`). At k = 40 for 16 more; 4 gained (the three above and `wixqa_simulated-110`) and 2 lost (`wixqa_simulated-144`, `wixqa_expertwritten-102`). The other gained and lost questions already had their gold articles at k = 20: most of the flips are the variation of generation between runs (two runs of the same config in spec 026 gave the same answer text for only 10 of 200 questions), and at k = 40 the losses lean to single-article questions, where the extra passages add only noise.

**Reading.** Coverage of the gold articles is no longer what limits *correct* at k = 20: the few questions it recovers are offset by losses elsewhere. Multi-article questions rise slightly (10, 11, 12), too few to carry a decision. The 28 questions without every gold article in the first 20 are not answered by putting more of the same ranked list in front of the generator.

## 8. Decision

The owner decided on 2026-12-18 (in chat, in Russian, the option "Не принимать ни 30, ни 40" of the question "Принять ли 30 или 40 пассажей вместо 20?"): neither k = 30 nor k = 40 is adopted, as the rule says. The baseline keeps k = 20. The results manifest records both runs as *not adopted*.

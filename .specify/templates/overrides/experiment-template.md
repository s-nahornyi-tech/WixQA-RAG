# Experiment: [EXPERIMENT NAME]

**Spec**: [`specs/[###-short-name]/spec.md`](spec.md)

**Created**: [DATE]

**Status**: [Planned | Run recorded | Decided by the owner on DATE]

<!--
  The experiment document of PROJECT.md, "Process", addition 4. Every experiment feature (rows
  5a and 5b of "Spec order") has one, next to its spec, as `experiment.md` in the spec's
  directory. Read this template with `.specify/scripts/bash/resolve-template.sh
  experiment-template`.

  The spec says what has to be built and how it is checked; this document says what the
  experiment tests and how its result is decided.

  - Sections 1 to 6 are written with the spec and approved by the owner with it, before the
    run. After the run they are not changed: a change is an amendment that the owner approves,
    with its day, and it is listed under "Amendments" at the end. The decision rule is fixed
    before anybody has seen the result.
  - Sections 7 and 8 are written after the run. Every number in them is copied from the
    records of the two runs or from the output of a command named next to it.
  - An experiment run differs from its baseline run in exactly one config parameter
    (constitution, Principle VI). A run that changes two or more parameters is not an
    experiment run under the constitution in force, and this form does not describe it.
  - No sentence of this document states an estimate as a measurement. A value that no run
    supports is written "chosen as a starting point, no run" (constitution, Principle X).
  - Answer quality is reported only for a run whose judge is calibrated (Principle V). Until
    the judge exists (spec 4), section 4 says that answer quality is not measured.
-->

## 1. Hypothesis

<!--
  What changes, what the change is expected to do to which number, and why. Then what result
  would show that the hypothesis is wrong. Name the questions it is about: all, single-article
  or multi-article questions.
-->

[The change, the number it is expected to move, in which direction, and the reason.]

[The result that would refute the hypothesis.]

## 2. The one change

| Parameter (dotted path in `config` of `run.json`) | Value in the baseline run | Value in this experiment | Origin of the new value |
|---|---|---|---|
| `[e.g. retrieval.top_k]` | `[baseline value]` | `[new value]` | [e.g. "chosen as a starting point, no run"] |

The pipeline config of the experiment is `evals/configs/[config name].json`. It differs from the config of the baseline run in this parameter and in its name, and in nothing else. The run check confirms it (constitution, Principle VI).

[Everything else that the change touches without being a parameter of its own, such as the bound of a question, the size of a request or a new index. One line each.]

## 3. Baseline

The baseline run is the run that `PROJECT.md` names in its line `- Baseline run:`. Commands and checks find it in `evals/baseline.json`, with `` jq -r '.baselines[] | select(.replaced == null) | .run' evals/baseline.json ``; `python -m wixqa_rag baseline check` confirms that the file and the line agree.

| | |
|---|---|
| Baseline run | `[run id]` |
| Its pipeline config | `[config name]` |
| Question set | `golden-001` (golden), fingerprint `[fingerprint from run.json]` |
| Index | `[index]` |

The numbers of the baseline that section 5 refers to, copied from `evals/runs/[run id]/summary.json`:

| Number | All questions | Single-article | Multi-article |
|---|---|---|---|
| Questions | [n] | [n] | [n] |
| `all_found` on the generation list | [count of n (share)] | [ ] | [ ] |
| Mean `share_found` on the generation list | [ ] | [ ] | [ ] |
| Status counts | [answered, no_answer, error, timeout, call_limit] | [ ] | [ ] |
| Cost of answering, total and per question (US dollars) | [ ] | [ ] | [ ] |
| Latency, median and 95th percentile (seconds) | [ ] | [ ] | [ ] |

## 4. What is measured

- **The outcome the decision rests on:** the pairwise comparison of the baseline run (first) with the experiment run (second) on `all_found` of the generation list (constitution, "Pairwise comparison"): gained and lost, each with the identifiers of its questions, and the questions left out. Gained and lost are also counted separately among the single-article and the multi-article questions, from those identifiers.
- **Reported next to it, not decided on:** mean `share_found` and `all_found` on both lists in the three breakdowns; the status counts; the number of answers cut off; the cost of answering, total and per question; the latency, median and 95th percentile. Latencies are compared only when both runs have the same concurrency setting.
- **Not measured:** [answer quality, until the judge of spec 4 is calibrated; anything else this experiment does not measure].

## 5. Decision rule

<!--
  Fixed before the run. Numbers in the rule are relative to the baseline (Principle X): they
  refer to the counts of section 3 or to the comparison of section 4, never to an absolute
  target. Each number that no run supports is marked "chosen as a starting point, no run".
-->

The rule is applied only to a run that is complete, passes its check, and differs from the baseline run in the one parameter of section 2. Any other run is not compared, and no decision is taken on it.

The change is **adopted** when both hold:

1. over all questions, gained is greater than lost, so that the share of questions with `all_found` = 1 on the generation list rises, and the sign test below gives *p* < 0.05;
2. among the multi-article questions, lost is not greater than gained.

Otherwise it is **not adopted**. The level 0.05 is the owner's decision of 2026-11-30 for the experiments of row 5a, chosen as a starting point, no run; a spec that sets another rule says why.

**The sign test.** The exact two-sided sign test on the questions whose outcome changed, which is McNemar's exact test:

- *n* = gained + lost. A question with the same outcome in both runs, 0 and 0 or 1 and 1, is a tie and is not counted; a question left out of the comparison is not counted either.
- Under the hypothesis that the change makes no difference, each of the *n* questions is as likely to be gained as lost, so the number lost follows the binomial distribution with *n* trials and probability 1/2.
- *p* = min(1, 2 × Σ C(*n*, *i*) ÷ 2^*n*), the sum over *i* = 0 to min(gained, lost). It is two-sided: a change of the same size in the other direction counts as just as extreme.
- The test is passed when *p* < 0.05, strictly.

So, for a number of lost questions, the smallest number gained that passes:

| Lost | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Gained, at least | 6 | 8 | 10 | 12 | 13 | 15 | 17 | 18 | 20 | 21 | 23 |
| *p* at that number | 0.0313 | 0.0391 | 0.0386 | 0.0352 | 0.0490 | 0.0414 | 0.0347 | 0.0433 | 0.0357 | 0.0428 | 0.0351 |

For more lost questions, *p* is computed by the formula. The decision records gained, lost, *n* and *p* over all questions, and gained and lost among the multi-article questions. The test is applied over all questions only, not separately to the multi-article questions.

**Chance.** The golden set is one draw of questions, and a small difference between gained and lost can come from which questions happen to be in it: 3 gained and 0 lost give *p* = 0.25. The test bounds that risk only for this draw. How much two runs of the same config differ was measured once, by the repeat run `20261130T003933Z-baseline-repeat` of `baseline-001` (specs/004-exp-more-passages/experiment.md, section 7): its lists were equal to those of the baseline run for all 200 questions, gained 0 and lost 0, and 20 of the 200 questions had another status. The test does not cover that difference.

**Cost and latency.** [What the rule says about them, e.g. "They are reported next to the result and are not part of the rule. A change that is adopted by the rule at a higher cost is named as such in the decision."]

The decision is the owner's. The rule gives a verdict; the owner records the decision in section 8.

## 6. Runs

| Run | Identifier | Config | Status |
|---|---|---|---|
| Baseline | `[run id]` | `[config name]` | Recorded |
| Experiment | [not made yet] | `[config name]` | [Not made / Recorded / Incomplete, not compared] |

- Experiment run: `[run id, written once the run is recorded]`
- Compared with: `[baseline run id]`

[Every attempt, also one that failed or stopped at its budget, is listed with its identifier and its outcome.]

## 7. Result

<!--
  Written after the run. Copy each number from the record or from the command named. Report
  gained and lost together, with their identifiers; never their difference alone.
-->

**Comparison** (`python -m wixqa_rag run compare --first [baseline run id] --second [experiment run id]`):

| | All questions | Single-article | Multi-article |
|---|---|---|---|
| Compared | [ ] | [ ] | [ ] |
| Left out | [ ] | [ ] | [ ] |
| Gained | [n: ids] | [ ] | [ ] |
| Lost | [n: ids] | [ ] | [ ] |

**Both runs side by side** (from the two `summary.json` files):

| Number | Baseline | Experiment |
|---|---|---|
| `all_found` on the generation list, all / single / multi | [ ] | [ ] |
| Mean `share_found` on the generation list, all / single / multi | [ ] | [ ] |
| Status counts | [ ] | [ ] |
| Answers cut off | [ ] | [ ] |
| Cost of answering, total and per question (US dollars) | [ ] | [ ] |
| What the run spent, of its budget (US dollars) | [ ] | [ ] |
| Latency, median and 95th percentile (seconds) | [ ] | [ ] |

**Verdict of the rule of section 5:** [adopted / not adopted], because [which conditions held].

[Anything the result shows that the hypothesis did not expect.]

## 8. Decision

[Decided by the owner on DATE: adopted / not adopted. One sentence of reason.]

Justified by run `[experiment run id]`, compared with run `[baseline run id]` (constitution, Principle X).

## Amendments

[None. Or: DATE, the section changed, the reason, the owner's approval.]

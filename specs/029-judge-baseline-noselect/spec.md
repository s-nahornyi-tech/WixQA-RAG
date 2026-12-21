# Feature Specification: The baseline run judged on correct, to measure the spread of a repeat

**Feature Branch**: `029-judge-baseline-noselect`

**Created**: 2026-12-21

**Status**: Approved by the owner on 2026-12-21 (in chat, in Russian: "Ок", in answer to the request for two go-aheads: the approval of this spec and the paid label `run:judge-002-baseline-noselect`), with the go-ahead for the judging.

**Input**: The owner's request of 2026-12-21 (in chat, in Russian): judge the current baseline run on *correct* to measure how much *correct* moves between two runs of the same config. The baseline `20261217T055646Z-baseline-noselect` (config `baseline-006`) is not judged. The run `20261217T052126Z-exp-noselect-large` has the same config but for its name, and it was judged as `20261217T053234Z-judge-002-noselect`: 98 of 200. The two runs pass the same context to generation for 200 of 200 questions, byte for byte, and give the same answer for only 10 of 200 (computed from both `results.jsonl`, no run). The experiments of specs 024 to 028 moved 10 to 33 questions in each direction against their references, with net changes of -6 to +22. What a repeat alone moves is not known, so a net change of a few questions cannot be told apart from a repeat.

## Clarifications

1. **No code change and no new run.** `judge make` already judges a recorded run with `judge-002` (spec 022). The run is the current baseline of `evals/baseline.json`, so the entry needs no `other_than_baseline`.
2. **Report, not decision.** Nothing is adopted. The baseline, its config and every recorded file stay as they are.
3. **Budget.** At most 1.00 US dollar. The judging `20261217T053234Z-judge-002-noselect` of the same config spent 0.34657 (0.168444 on the answers, 0.178126 on the calibration set), so about 0.35 is expected. Estimate, no run.

## Requirements

- **FR-001**: `specs/029-judge-baseline-noselect/runs.json` MUST hold one entry of the kind `judging`, named `judge-002-baseline-noselect`, with the judge config `judge-002`, the run `20261217T055646Z-baseline-noselect` and `budget_usd` 1.00.
- **FR-002**: The judging MUST be made once, by its label `run:judge-002-baseline-noselect`, after the owner's go-ahead for that label.
- **FR-003**: The result section of this spec MUST give, from the records: *correct* of both judgings in the three breakdowns; the questions accepted in one judging only, in each direction, with an exact sign test; the questions with the same outcome in both; `no_answer` of both runs; TPR and TNR of *correct* with the calibration note.
- **FR-004**: The result MUST say how many questions the two judgings move in each direction, so that later experiments can be read against it. It sets no rule of decision; a rule that uses it needs the owner's decision.
- **FR-005**: No recorded run, judging, the golden set, the calibration set, `evals/baseline.json` and the dataset MUST change in this branch. The judging adds the four files of `evals/runs/20261217T055646Z-baseline-noselect/judgings/<judging id>/` and nothing else under `evals/`.

## Acceptance Checks

- **AC-001**: `LABEL=run:judge-002-baseline-noselect BRANCH=029-judge-baseline-noselect bash .github/scripts/read-run-request.sh` → exit code 0, kind `judging`, judge config `evals/judges/judge-002.json`.
- **AC-002** (paid, at most 1.00 US dollar, once, by the label): `judge make` → `judging complete: yes`, `judge check: passed`.
- **AC-003**: `test -z "$(git diff --name-status origin/main HEAD -- evals dataset.json | grep -v '^A')"` → exit code 0, and every added file lies under `evals/runs/20261217T055646Z-baseline-noselect/judgings/`.

## Evidence

- Same context, different answers: `evals/runs/20261217T052126Z-exp-noselect-large/results.jsonl` and `evals/runs/20261217T055646Z-baseline-noselect/results.jsonl`, fields `context` and `answer`.
- Reference judging: `evals/runs/20261217T052126Z-exp-noselect-large/judgings/20261217T053234Z-judge-002-noselect/`.

## Assumptions

- The cost is an estimate from the judging of the same config; no judging of this run exists yet.

## Result

Judging `20261221T201625Z-judge-002-baseline-noselect` of `20261217T055646Z-baseline-noselect`, made once by its label (workflow run 50889547678): complete, 0.34675 US dollar (0.168679 on the answers, 0.178071 on the calibration set). Calibration on the 200 items of *correct*: TPR 1.0000 (100 of 100), TNR 0.9500 (95 of 100); both reach the threshold of 0.90. Note: the errors in the calibration set are made on purpose and are easier to find than the errors of real answers, so TPR and TNR are likely higher than on real answers.

Compared with `20261217T053234Z-judge-002-noselect` of `20261217T052126Z-exp-noselect-large`, the run of the same config with the same 200 contexts:

| breakdown | exp-noselect-large | baseline-noselect | accepted only in exp-noselect-large | accepted only in baseline-noselect | exact sign test |
|---|---|---|---|---|---|
| all (200) | 98 (0.490) | 89 (0.445) | 17 | 8 | p = 0.108 |
| single-article (159) | 88 (0.553) | 78 (0.491) | 16 | 6 | p = 0.052 |
| multi-article (41) | 10 (0.244) | 11 (0.268) | 1 | 2 | p = 1.0 |

The outcome (accept, reject or `no_answer`) is the same for 171 of 200 questions. `no_answer`: 11 in each run. Of the 172 questions with every gold article in the generation list, 75 are accepted in both judgings and 98 in at least one.

Reading (FR-004, no rule of decision): a plain repeat of the same config, with the same contexts, moved 25 questions (17 one way, 8 the other) and *correct* over all questions by 9 of 200 (0.045). The experiments of specs 024 to 028 moved 10 to 33 questions in each direction, which is the same order. The rules of those experiments, which ask for a rise of at least 0.01, can be met or missed by a repeat alone.

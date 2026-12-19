# Feature Specification: An instruction that asks for every condition and for partial answers

**Feature Branch**: `025-exp-prompt-conditions`

**Created**: 2026-12-17

**Status**: Approved by the owner on 2026-12-17 (in chat, in Russian: "Да"), with the go-ahead for the run and its judging. The branch starts from `022-judge-correct-j-vs-k20`, whose `judge-002` the judging uses.

**Input**: The owner's request of 2026-12-17 (technique 2 of the list given in chat): improve the answers through the instruction of the generator. The judgings of spec 022 show that the answers of the baseline J (`20261216T125736Z-baseline-large`) are rejected on *correct* mostly for leaving out an essential condition (a period, a plan, a requirement of a document), and that J answers "I don't know." for 9 questions whose gold articles all reached generation. The instruction of `baseline-005` says "Do not add anything that the passages do not say" and asks for "I don't know." whenever the passages do not hold what is needed, which favours short answers and refusals.

## Clarifications

### Choices of this spec (each chosen as a starting point, no run)

1. **One parameter, `prompts.instructions`.** The config `exp-prompt-conditions` is `baseline-005` with another instruction text and its name; nothing else changes. `prompts.no_answer` stays "I don't know.".
2. **The new text** (in `evals/configs/exp-prompt-conditions.json`) adds two things to the old one: list every condition, limit, requirement, plan, price and time period that the passages state; answer the part of a question that the passages cover and say which part they do not; and refuse only when the passages hold nothing that answers the question. Both are one change of one parameter; if the run gains, a later experiment may separate them.
3. **The instruction does not name the reference answers, the judge or the golden set.** It is written from the judge's reasons in general terms, not from any question of `golden-001`.
4. **Answer quality decides.** The run is judged with `judge-002` on *correct*; retrieval does not change, because only generation reads the instruction.
5. **Budgets.** The run: 1.00 US dollar (expected about 0.14, as J's 0.135; longer answers cost more output tokens; estimate, no run). The judging: 1.00 US dollar (expected about 0.35; estimate, no run).

## Requirements

- **FR-001**: `evals/configs/exp-prompt-conditions.json` MUST equal `evals/configs/baseline-005.json` but for its name and `prompts.instructions`.
- **FR-002**: One run `exp-prompt-conditions` on `golden-001` against the current baseline, made on GitHub Actions by the label `run:exp-prompt-conditions`, after the owner's go-ahead.
- **FR-003**: After the run is recorded, a judging entry `judge-002-prompt` (judge config `judge-002`, the run's identifier, `"other_than_baseline": true`, `budget_usd` 1.00) is added to `runs.json` and made by its label, after the owner's go-ahead.
- **FR-004**: `experiment.md` gives, from the records: *correct* of the run and of J (`20261216T231234Z-judge-002-large`) in the three breakdowns, gained and lost with an exact sign test, the counts of `no_answer`, TPR and TNR of *correct* with the calibration note, the length of the answers, the cost and the latency.
- **FR-005**: No recorded run or judging, the golden set, the calibration set, `evals/baseline.json` and the dataset change.

## Acceptance Checks

- **AC-001**: `python -c "import json,sys; a=json.load(open('evals/configs/baseline-005.json')); b=json.load(open('evals/configs/exp-prompt-conditions.json')); [d.pop('name') for d in (a,b)]; [d['prompts'].pop('instructions') for d in (a,b)]; sys.exit(0 if a==b else 1)"` → exit code 0
- **AC-002**: `LABEL=run:exp-prompt-conditions BRANCH=025-exp-prompt-conditions bash .github/scripts/read-run-request.sh` → exit code 0 and `config=evals/configs/exp-prompt-conditions.json`
- **AC-003** (paid, at most 1.00 US dollar, once): the run of the label → complete, passes `run check`, one changed parameter `prompts.instructions` against the baseline
- **AC-004** (paid, at most 1.00 US dollar, once): the judging `judge-002-prompt` → `judging complete: yes`, `judge check: passed`
- **AC-005**: `test -z "$(git diff --name-status main HEAD -- evals/runs evals/golden evals/calibration evals/baseline.json dataset.json | grep -v '^A')"` → exit code 0

## Decision rule (experiment.md, section 5)

Against J, on a complete run and a complete judging whose TPR and TNR of *correct* reach 0.90: adopted when *correct* over all questions rises by at least 0.01 (2 of 200), *correct* over single-article questions falls by at most 0.01, and the median latency stays at most 3.5 seconds. Chosen as a starting point, no run. The decision is the owner's.

## Evidence

The records of the run and of its judging under `evals/runs/<run id>/`; the result in `experiment.md`.

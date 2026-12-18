# Feature Specification: A new baseline without the article selection

**Feature Branch**: `026-baseline-noselect`

**Created**: 2026-12-17

**Status**: Run made; the run accepted as the baseline by the owner on 2026-12-18 (in chat, in Russian: "Твои рекомендации", in answer to the proposal to base the next experiments on this run instead of J). Approved by the owner on 2026-12-17 (in chat, in Russian: "Принимаю", in answer to the proposal to adopt the experiment of spec 023 and make a new baseline run of about 0.13 US dollar). The decision that this spec applies is recorded in section 8 of `specs/023-exp-no-selection/experiment.md`: the owner adopted `exp-noselect-large` on 2026-12-17 on the run `20261217T052126Z-exp-noselect-large` and its judging `20261217T053234Z-judge-002-noselect`, compared with `20261216T125736Z-baseline-large`.

**Input**: Make the adopted experiment of spec 023 the next baseline, as spec 020 did for J: a new baseline run on `golden-001` with the config of the experiment under a new name; the owner accepts it as the baseline; the next experiments are compared with it.

## Clarifications

1. **The adoption is the one already recorded** in spec 023, section 8, and in the results manifest (role `change`, decision `adopted`). This spec records no new one.
2. **A new run, not the run of the experiment.** The experiment's run names an experiment on J, and a baseline names no experiment (Principle VI). The new run costs about 0.13 US dollar (estimate from the experiment's run, 0.13232198; no run yet).
3. **A new config `baseline-006`, a run named `baseline-noselect`.** `baseline-006` is `exp-noselect-large` with its name, and nothing else changed.
4. **The day of the acceptance is 2026-12-18.** `evals/baseline.json` admits no two baselines accepted on the same day, and `20261216T125736Z-baseline-large` was accepted on 2026-12-17; the owner chose the next day for the same case in specs 016 and 020.
5. **`PROJECT.md` keeps its two lines** (`- Baseline run:`, `- Former baseline run:`), as in specs 010, 013, 016 and 020.
6. **The new baseline is not judged in this spec.** A judging with `judge-002` (about 0.35 US dollar, estimate) waits for the owner's go-ahead; until then the experiments of specs 024 and 025 stay compared with J and its judging. **No amendment of the constitution.**
7. **This branch starts from `023-exp-no-selection`** (pull request #64), which starts from `022-judge-correct-j-vs-k20` (pull request #63). It is merged after them.

## Requirements

- **FR-001**: `evals/configs/baseline-006.json` equals `evals/configs/exp-noselect-large.json` but for `name`.
- **FR-002**: `specs/026-baseline-noselect/runs.json` asks for one run `baseline-noselect` of `baseline-006`, with no baseline.
- **FR-003**: The run is made once by the label `run:baseline-noselect`, at most 1.00 US dollar, with the owner's go-ahead (given 2026-12-17).
- **FR-004**: After the owner's acceptance, `evals/baseline.json` marks `20261216T125736Z-baseline-large` replaced on 2026-12-18 and adds the new run accepted on 2026-12-18; the manifest, `PROJECT.md`, `README.md` and `evals/README.md` follow, as in spec 020. Recorded runs are not changed.

## Acceptance Checks

- **AC-001**: `python -c "import json,sys; a=json.load(open('evals/configs/exp-noselect-large.json')); b=json.load(open('evals/configs/baseline-006.json')); a.pop('name'); b.pop('name'); sys.exit(0 if a==b else 1)"` → exit code 0
- **AC-002**: `LABEL=run:baseline-noselect BRANCH=026-baseline-noselect bash .github/scripts/read-run-request.sh` → exit code 0 and `config=evals/configs/baseline-006.json`
- **AC-003** (after the run): the record of `baseline-noselect` has 200 entries, passes its check, names no experiment and no combination, and spent at most 1.00 US dollar.
- **AC-004** (after the acceptance): `python -m wixqa_rag baseline check` passes; the last baseline of `evals/baseline.json` is the new run, accepted 2026-12-18; the one before is `20261216T125736Z-baseline-large`, replaced 2026-12-18.

## Assumptions

- The cost of about 0.13 US dollar and the latency of about 2.7 s median are taken from the run of the experiment; estimates, no run yet.

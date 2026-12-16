# Feature Specification: A new baseline with the large embedding model

**Feature Branch**: `020-baseline-large`

**Created**: 2026-12-16

**Status**: Approved by the owner on 2026-12-16 (make the adopted experiment J the next baseline and make the baseline run), with the choices under "Clarifications". The run `20261216T125736Z-baseline-large` (workflow run 49801814099) was made on 2026-12-16 and the owner accepted it as the baseline, dated 2026-12-17. The decision that this spec applies is recorded in section 8 of `specs/018-exp-embedding-large/experiment.md`: the owner adopted `exp-large-k20` on 2026-12-16 on the run `20261216T093041Z-exp-large-k20`, compared with `20261215T223438Z-baseline-fused`.

**Input**: The owner's request of 2026-12-16: make the adopted experiment J (`specs/018-exp-embedding-large`, pull request #60) the next baseline. A new baseline run is made on `golden-001` with the config of the run of J under a new name; the owner accepts it as the baseline; the next experiments are compared with it.

## Clarifications

1. **The adoption is the one already recorded** in spec 018, section 8, and in the results manifest (role `change`, decision `adopted`). This spec records no new one.
2. **A new run, not the run of J.** The run of J names an experiment on `20261215T223438Z-baseline-fused`, and a baseline names no experiment (Principle VI). A new run costs about 0.14 US dollar (estimate from the run of J, 0.13541488; no run yet) and shows whether the config gives the same lists a second time.
3. **A new config `baseline-005`, a run named `baseline-large`.** `baseline-005` is `exp-large-k20` with its name, and nothing else changed. It differs from `baseline-004` in its name and in the one parameter `models.embedding` as spec 018 counts it: the index `wixqa-003` and the price entry of `text-embedding-3-large` go with the model.
4. **The day of the acceptance is 2026-12-17.** `evals/baseline.json` admits no two baselines accepted on the same day, and `20261215T223438Z-baseline-fused` was accepted on 2026-12-16; the owner chose the next day for the same case in spec 016.
5. **`PROJECT.md` keeps its two lines** (`- Baseline run:`, `- Former baseline run:`), as in specs 010, 013 and 016.
6. **The new baseline is not judged** in this spec. **No amendment of the constitution**: Principle VI, "Replacing the baseline", already allows a fourth replacement.
7. **This branch starts from `018-exp-embedding-large`**, because the config needs the index records of `wixqa-003` and the counting of spec 018. It is merged after pull request #60.

## Requirements

- **FR-001**: The run of J stands in the manifest as an adopted change citing spec 018.
- **FR-002**: `evals/configs/baseline-005.json` equals `evals/configs/exp-large-k20.json` but for `name`.
- **FR-003**: `specs/020-baseline-large/runs.json` asks for one run `baseline-large` of `baseline-005`, with no baseline.
- **FR-004**: The run is made once by the label `run:baseline-large`, at most 1.00 US dollar, with the owner's go-ahead (given 2026-12-16).
- **FR-005**: After the owner's acceptance, `evals/baseline.json` marks `20261215T223438Z-baseline-fused` replaced on 2026-12-17 and adds the new run accepted on 2026-12-17; the manifest, `PROJECT.md`, `README.md` and `evals/README.md` follow, as in spec 016. Recorded runs are not changed.
- **FR-006**: The checks of spec 016 that find "the current baseline" keep finding `20261215T223438Z-baseline-fused` by its place in `evals/baseline.json`.

## Acceptance Checks

- **AC-001**: the manifest entry of `20261216T093041Z-exp-large-k20` has the role `change`, the decision `adopted`, the spec `specs/018-exp-embedding-large/experiment.md`.
- **AC-002**: `baseline-005` equals `exp-large-k20` but for its name.
- **AC-003**: `runs.json` holds exactly the request of FR-003.
- **AC-004** (after the run): the record of `baseline-large` has 200 entries, passes its check, names no experiment and no combination, and spent at most 1.00 US dollar.
- **AC-005** (after the acceptance): `baseline check` passes; the fifth baseline of `evals/baseline.json` is the new run, accepted 2026-12-17; the fourth is `20261215T223438Z-baseline-fused`, replaced 2026-12-17.

## Assumptions

- The cost of about 0.14 US dollar and the latency of about 2.3 s median are taken from the run of J; estimates, no run yet.

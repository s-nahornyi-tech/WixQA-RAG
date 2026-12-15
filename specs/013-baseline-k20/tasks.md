# Tasks: A new baseline with twenty passages

**Input**: [spec.md](spec.md), [plan.md](plan.md). Tests come first and are shown failing. A task marked 💲 spends money and needs the owner's go-ahead for it.

## Phase 1: Tests (testing role)

- [x] T001 [US1] Acceptance tests of AC-001 and AC-002 in `tests/acceptance/test_s13_ac_001_argo_run_record.py`, `tests/acceptance/test_s13_ac_002_argo_run_adopted.py`, with `tests/acceptance/_s13_checks.py`
- [x] T002 [US2] Acceptance tests of AC-003 and AC-004 in `tests/acceptance/test_s13_ac_003_config_baseline_003.py`, `tests/acceptance/test_s13_ac_004_run_request.py`
- [x] T003 [US3] Acceptance tests of AC-006, AC-007 and AC-010 (`replacement` for AC-006 and AC-010) in `tests/acceptance/test_s13_ac_006_new_baseline_accepted.py`, `test_s13_ac_007_recorded_files_unchanged.py`, `test_s13_ac_010_results_two_former_baselines.py`
- [x] T004 [US4] Acceptance test of AC-009 (`replacement`) in `tests/acceptance/test_s13_ac_009_texts_equal_reports.py`
- [x] T005 [US1, US3] Change the tests listed in plan.md, "The checks changed under FR-009 and FR-010", and show the unit tests of Decisions 2 and 3 failing

## Phase 2: Implementation (coding role)

- [x] T006 [US1] The manifest entry of the ARGO run in `evals/results-manifest.json`; `README.md` rendered
- [x] T007 [US2] `evals/configs/baseline-003.json` and `specs/013-baseline-k20/runs.json`
- [x] T008 [US3] Decisions 2 and 3 in `scripts/render_results.py`

## Phase 3: The run and the replacement

- [x] T009 💲 [US2] The owner's go-ahead, then the label `run:baseline-k20` on the pull request (at most 1.00 US dollar); the workflow adds the record
- [x] T010 [US2] The new run as `candidate` in the manifest, compared with `20261203T154719Z-baseline-k10`; `README.md` rendered; the report to the owner (FR-011)
- [ ] T011 [US3] After the owner's acceptance: `evals/baseline.json`, the lines and P1 to P3 of `PROJECT.md`, the manifest roles, `README.md`
- [ ] T012 [US4] `evals/README.md` with the lines of AC-009; the pull request's closing lines

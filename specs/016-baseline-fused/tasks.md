# Tasks: A new baseline with the article selection and the fused reranker

**Input**: [spec.md](spec.md), [plan.md](plan.md). Tests come first and are shown failing. A task marked 💲 spends money and needs the owner's go-ahead for it.

## Phase 1: Tests (testing role)

- [x] T001 [US1] Acceptance test of AC-001 (a guard) in `tests/acceptance/test_s16_ac_001_fused_run_adopted.py`, with `tests/acceptance/_s16_checks.py`
- [x] T002 [US2] Acceptance tests of AC-002 and AC-003 in `tests/acceptance/test_s16_ac_002_config_baseline_004.py`, `tests/acceptance/test_s16_ac_003_run_request.py`
- [x] T003 [US2] Acceptance test of AC-005 (`replacement`) in `tests/acceptance/test_s16_ac_005_new_run_recorded.py`
- [x] T004 [US3] Acceptance tests of AC-006, AC-007 and AC-010 (`replacement` for AC-006 and AC-010) in `tests/acceptance/test_s16_ac_006_new_baseline_accepted.py`, `test_s16_ac_007_recorded_files_unchanged.py`, `test_s16_ac_010_results_three_former_baselines.py`
- [x] T005 [US4] Acceptance test of AC-009 (`replacement`) in `tests/acceptance/test_s16_ac_009_texts_equal_reports.py`
- [x] T006 [US3] Change the tests listed in plan.md, "The checks changed under FR-009"; the description of the marker `replacement` in `pyproject.toml`

## Phase 2: Implementation (coding role)

- [x] T007 [US2] `evals/configs/baseline-004.json` and `specs/016-baseline-fused/runs.json`

## Phase 3: The run and the replacement

- [x] T008 💲 [US2] The owner's go-ahead, then the label `run:baseline-fused` on the pull request (at most 1.00 US dollar); the workflow adds the record
- [x] T009 [US2] The new run as `candidate` in the manifest (plan.md, Decision 3), compared with `20261215T142345Z-baseline-k20`; `README.md` rendered; the report to the owner (FR-011)
- [x] T010 [US3] After the owner's acceptance: `evals/baseline.json`, the lines and P1 to P3 of `PROJECT.md`, the manifest roles, `README.md`
- [x] T011 [US4] `evals/README.md` with the lines of AC-009; the pull request's closing lines

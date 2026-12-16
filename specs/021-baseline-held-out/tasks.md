# Tasks: The baseline on the held-out sets

**Input**: [spec.md](spec.md). A task marked 💲 spends money and needs the owner's go-ahead for it.

- [x] T001 Acceptance tests of AC-001 to AC-005 in `tests/acceptance/test_s21_ac_00*.py`, with `tests/acceptance/_s21_checks.py`; they fail before T002
- [x] T002 `read-run-request.sh` reads the optional field `question_set` of a run entry; the step "Make the run" of `acceptance.yml` passes it as `--set`
- [x] T003 💲 The owner's go-ahead, (2026-12-16), then the label `run:baseline-large-held-out` (at most 1.00 US dollar)
- [x] T004 💲 The owner's go-ahead, (2026-12-16), then the label `run:baseline-large-synthetic` (at most 1.00 US dollar)
- [x] T005 The two runs in the results manifest with the role `held-out`, the table "Held-out sets" of `scripts/render_results.py` in `README.md`, and `evals/README.md` (FR-005); test of AC-006; the pull request's closing lines
- [x] T006 The checks of earlier specs that expect no run on a held-out set expect the two runs of this spec (owner's decision of 2026-12-16), `tests/acceptance/_held_out_runs.py`

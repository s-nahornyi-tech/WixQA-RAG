# Tasks: The baseline on the held-out sets

**Input**: [spec.md](spec.md). A task marked 💲 spends money and needs the owner's go-ahead for it.

- [x] T001 Acceptance tests of AC-001 to AC-005 in `tests/acceptance/test_s21_ac_00*.py`, with `tests/acceptance/_s21_checks.py`; they fail before T002
- [x] T002 `read-run-request.sh` reads the optional field `question_set` of a run entry; the step "Make the run" of `acceptance.yml` passes it as `--set`
- [ ] T003 💲 The owner's go-ahead, then the label `run:baseline-large-held-out` (at most 1.00 US dollar)
- [ ] T004 💲 The owner's go-ahead, then the label `run:baseline-large-synthetic` (at most 1.00 US dollar)
- [ ] T005 The two runs in the results manifest and `evals/README.md` as runs on held-out sets; test of AC-006; the pull request's closing lines

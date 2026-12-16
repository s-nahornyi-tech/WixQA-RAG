"""Acceptance test of check AC-007 (specs/016-baseline-fused/spec.md, "Acceptance Checks").

Since `94ddabb`, the head of `main` when spec 016 started, files under `evals/runs`,
`evals/golden`, `evals/calibration` and `dataset.json` were only added, never changed or
removed.

Covers US3, FR-008 and SC-002. A guard: it passes from the start, and fails on a state where a
recorded file is changed. Needs the history up to `94ddabb` (`checks` fetches the whole
history).
"""

from _s16_checks import AC_007, failure_text


def test_ac_007_recorded_files_were_only_added(run_command):
    result = run_command(AC_007)
    assert result.exit_code == 0, f"AC-007: exit code 0 expected; {failure_text(result)}"

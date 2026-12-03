"""Acceptance test of check AC-006 (specs/010-baseline-k10-judged/spec.md, "Acceptance Checks";
tasks.md, T009).

    test -z "$(git diff --name-status 7fde34f HEAD -- evals/runs | grep -v '^A')"

→ exit code 0: under `evals/runs/`, files were added and none was changed or removed.

Covers US2, FR-008 and SC-002. It needs the history up to commit `7fde34f` (the workflow
`checks` and the job of `acceptance` fetch the whole history, `fetch-depth: 0`).

This check guards what must not change, and it passes from the start (spec, "Acceptance
Checks", amendment B of 2026-12-03). The second test names the files when it fails. Its red run
is shown on a state where what it checks does not hold (tasks.md, T016): a clone in which one
byte of a file of `evals/runs/20261130T004700Z-exp-k10/` is changed and committed.

No marker. It writes nothing.
"""

from _s10_checks import AC_006, failure_text


def test_ac_006_under_evals_runs_files_were_only_added_since_7fde34f(run_command):
    result = run_command(AC_006)
    assert result.exit_code == 0, (
        "AC-006: under evals/runs/, no file was changed or removed since 7fde34f; "
        f"{failure_text(result)}"
    )


def test_ac_006_no_recorded_file_differs_from_7fde34f(run_command):
    """The same comparison, with the files named: every line of `git diff --name-status` under
    `evals/runs` starts with `A` (added)."""
    result = run_command("git diff --name-status 7fde34f HEAD -- evals/runs")
    assert result.exit_code == 0, failure_text(result)
    other = [line for line in result.lines if not line.startswith("A")]
    assert other == [], f"FR-008: no file of a recorded run changes; got {other}"

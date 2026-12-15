"""Acceptance test of check AC-002 (specs/013-baseline-k20/spec.md, "Acceptance Checks").

The results manifest shows the ARGO run as a change adopted by the owner, citing spec 013, and
the section `## Results` of the README is up to date.

Covers US1, FR-001 and FR-010. Spends nothing. Red before the manifest has the entry.
"""

from _s13_checks import AC_002, failure_text


def test_ac_002_the_argo_run_is_an_adopted_change_and_the_section_is_current(run_command):
    result = run_command(AC_002)
    assert result.exit_code == 0, f"AC-002: exit code 0 expected; {failure_text(result)}"
    assert "README.md Results section is up to date" in result.lines, failure_text(result)

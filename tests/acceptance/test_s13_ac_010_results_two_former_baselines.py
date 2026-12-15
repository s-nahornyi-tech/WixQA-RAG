"""Acceptance test of check AC-010 (specs/013-baseline-k20/spec.md, "Acceptance Checks").

After the owner's acceptance the section `## Results` is up to date, the manifest names the
current baseline of `evals/baseline.json` as `baseline`, and both earlier baselines as
`former-baseline`.

Covers US3, US4 and FR-010. Spends nothing. Marked `replacement`: red until the owner accepts
the new run.
"""

import pytest
from _s13_checks import AC_010, failure_text

pytestmark = pytest.mark.replacement


def test_ac_010_the_section_shows_the_new_baseline_and_two_former_baselines(run_command):
    result = run_command(AC_010)
    assert result.exit_code == 0, f"AC-010: exit code 0 expected; {failure_text(result)}"
    assert "README.md Results section is up to date" in result.lines, failure_text(result)

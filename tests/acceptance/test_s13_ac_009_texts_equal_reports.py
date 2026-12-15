"""Acceptance test of check AC-009 (specs/013-baseline-k20/spec.md, "Acceptance Checks").

The report of the new baseline run and its comparisons with the ARGO run and with
`20261203T154719Z-baseline-k10` run with exit code 0, and `evals/README.md` carries their
numbers: the lines of the status counts and of the generation list in the three breakdowns,
and the lines `gained:` and `lost:` of both comparisons, each as printed.

**Reading** (the spec fixes the numbers, not the words around them): a number "stands with the
same value in `evals/README.md`" when the line that prints it stands there verbatim, for example
in a block of the command's output.

Covers US2, US4, FR-011, FR-012 and SC-004. Spends nothing. Marked `replacement`: red until the
new run is accepted and the texts are written.
"""

import pytest
from _s13_checks import AC_009, EVALS_README, failure_text

pytestmark = pytest.mark.replacement

PREFIXES = ("status, ", "generation list, ", "gained: ", "lost: ")


def test_ac_009_the_numbers_of_the_reports_stand_in_evals_readme(run_command):
    result = run_command(AC_009)
    assert result.exit_code == 0, f"AC-009: exit code 0 expected; {failure_text(result)}"
    lines = [line for line in result.lines if line.startswith(PREFIXES)]
    assert len(lines) == 6 + 4, f"three status lines, three of the list, two comparisons; {lines}"
    text = EVALS_README.read_text(encoding="utf-8")
    missing = [line for line in lines if line not in text]
    assert missing == [], f"AC-009: lines not in evals/README.md: {missing}"

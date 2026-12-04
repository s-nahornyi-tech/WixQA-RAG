r"""Acceptance test of check AC-013 (specs/010-baseline-k10-judged/spec.md, "Acceptance Checks";
tasks.md, T015).

    grep -q 'Version\*\*: 2.2.0' .specify/memory/constitution.md
      && grep -q 'Replacing the baseline' .specify/memory/constitution.md
      && grep -q 'version 2.2.0' PROJECT.md

(one line) → exit code 0; it fails until the owner approves the amendment and it is made.

Covers SC-005 and FR-001. The amendment was made at the approval, in commit `818a0cd`, so this
check passes from the start (spec, "Acceptance Checks", amendment B of 2026-12-03). Its red run
is shown on the tree of `a9540ee`, before the amendment (tasks.md, T016).

No marker. It writes nothing.
"""

from _s10_checks import AC_013, failure_text


def test_ac_013_the_constitution_is_at_version_2_2_0_with_the_replacement(run_command):
    result = run_command(AC_013)
    assert result.exit_code == 0, (
        "AC-013: the constitution is at version 2.2.0 with the paragraph `Replacing the "
        f"baseline`, and PROJECT.md says `version 2.2.0`; {failure_text(result)}"
    )

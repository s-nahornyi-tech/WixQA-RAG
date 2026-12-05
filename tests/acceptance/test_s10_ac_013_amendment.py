r"""Acceptance test of check AC-013 (specs/010-baseline-k10-judged/spec.md, "Acceptance Checks";
tasks.md, T015 and T041a).

    grep -q 'Replacing the baseline' .specify/memory/constitution.md
      && grep -q 'the amendment to version 2.2.0, approved by the owner' PROJECT.md

(one line) → exit code 0; it fails until the owner approves the amendment and it is made.

Covers SC-005 and FR-001. The amendment was made at the approval, in commit `818a0cd`, so this
check passes from the start (spec, "Acceptance Checks", amendment B of 2026-12-03). Since
amendment G (2026-12-05) it checks what the amendment is, the paragraph `Replacing the baseline`
in the constitution and the line of `PROJECT.md` that records the amendment to version 2.2.0, and
not the current version of the constitution, which every later amendment changes. Its red run
is shown on a tree where what it checks does not hold (tasks.md, T016 and T041a).

No marker. It writes nothing.
"""

from _s10_checks import AC_013, failure_text


def test_ac_013_the_constitution_holds_the_replacement_and_project_md_records_the_amendment(
    run_command,
):
    result = run_command(AC_013)
    assert result.exit_code == 0, (
        "AC-013: the constitution holds the paragraph `Replacing the baseline`, and PROJECT.md "
        f"records `the amendment to version 2.2.0, approved by the owner`; {failure_text(result)}"
    )

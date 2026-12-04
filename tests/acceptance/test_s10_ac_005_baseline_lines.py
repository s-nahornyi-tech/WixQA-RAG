r"""Acceptance test of check AC-005 (specs/010-baseline-k10-judged/spec.md, "Acceptance Checks";
tasks.md, T008).

    N=…; F=$(sed -n 's/^- Former baseline run: `\([^`]*\)`, accepted by the owner on 2026-11-30,
      replaced on [0-9]\{4\}-[0-9]\{2\}-[0-9]\{2\}\.$/\1/p' PROJECT.md)
      && test "$F" = 20261129T223523Z-baseline && test -n "$N" && test "$N" != "$F"
      && test "$(grep -c '^- Baseline run: ' PROJECT.md)" = 1
      && test "$(grep -c '^- Former baseline run: ' PROJECT.md)" = 1

(one line) → exit code 0.

Covers US2, FR-007 and SC-002. Also read by hand (tasks.md, T008): each of the two lines stands
in the list under `### Decided`, between that heading and `### Open`, and has the form of
data-model.md, "The two lines of `PROJECT.md`":

    - Baseline run: `<new run id>`, accepted by the owner on <YYYY-MM-DD>.
    - Former baseline run: `20261129T223523Z-baseline`, accepted by the owner on 2026-11-30,
      replaced on <YYYY-MM-DD>.

(the second line is one line in PROJECT.md)
"in this order", and "The two days are the day of the owner's acceptance": the day of the first
line equals the day `replaced on` of the second. The first line is read with `BASELINE_LINE`
and `read_baseline_record` of tests/conftest.py (spec 3); the second with the expression
`FORMER_BASELINE_LINE` of data-model.md, written here until T027 adds its reader to
tests/conftest.py.

Marker `replacement`: it needs the lines of the replacement in `PROJECT.md`. Red until T029:
`PROJECT.md` has no line `- Former baseline run:`, so `F` is empty and the command ends with
exit code 1 at `test "$F" = 20261129T223523Z-baseline`.
"""

import re

import pytest
from _s10_checks import AC_005, FORMER_BASELINE, PROJECT, failure_text

pytestmark = pytest.mark.replacement

# data-model.md, "The two lines of `PROJECT.md`", the Python reader of the second line.
FORMER_BASELINE_LINE = re.compile(
    r"- Former baseline run: `(?P<run>[0-9]{8}T[0-9]{6}Z-[a-z0-9]+(?:-[a-z0-9]+)*)`,"
    r" accepted by the owner on (?P<accepted>[0-9]{4}-[0-9]{2}-[0-9]{2}),"
    r" replaced on (?P<replaced>[0-9]{4}-[0-9]{2}-[0-9]{2})\."
)


def test_ac_005_project_md_names_the_new_baseline_and_the_former_one(run_command):
    result = run_command(AC_005)
    assert result.exit_code == 0, f"AC-005: exit code 0 expected; {failure_text(result)}"


def test_ac_005_the_two_lines_stand_under_decided_in_their_order_and_form(baseline_record_of):
    record = baseline_record_of(PROJECT)
    assert len(record.lines) == 1 and record.defects == (), (
        "FR-007: one line `- Baseline run:` under `### Decided`, of the form of spec 3, "
        f"FR-026; got {list(record.lines)} with {list(record.defects)}"
    )
    assert record.run != FORMER_BASELINE, (
        f"FR-007: the line `- Baseline run:` names the new run, not {FORMER_BASELINE}"
    )

    lines = PROJECT.read_text(encoding="utf-8").split("\n")
    decided = [number for number, line in enumerate(lines) if line.rstrip() == "### Decided"]
    open_ = [number for number, line in enumerate(lines) if line.rstrip() == "### Open"]
    assert len(decided) == 1 and len(open_) == 1 and decided[0] < open_[0]
    former = [
        (number, line)
        for number, line in enumerate(lines)
        if line.startswith("- Former baseline run: ")
    ]
    assert len(former) == 1, f"FR-007: exactly one line `- Former baseline run:`; got {former}"
    number, line = former[0]
    assert decided[0] < number < open_[0], (
        "data-model.md: the line `- Former baseline run:` stands in the list under `### Decided`"
    )
    match = FORMER_BASELINE_LINE.fullmatch(line)
    assert match, f"data-model.md: the form of the line `- Former baseline run:`; got {line!r}"
    assert match.group("run") == FORMER_BASELINE
    assert match.group("accepted") == "2026-11-30"

    baseline = [n for n, text in enumerate(lines) if text.startswith("- Baseline run: ")]
    assert baseline == [number - 1], (
        "data-model.md: the line `- Former baseline run:` follows the line `- Baseline run:`"
    )
    assert match.group("replaced") == record.day, (
        "data-model.md: the two days are the day of the owner's acceptance; got "
        f"{record.day} and {match.group('replaced')}"
    )

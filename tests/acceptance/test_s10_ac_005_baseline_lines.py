r"""Acceptance test of check AC-005 (specs/010-baseline-k10-judged/spec.md, "Acceptance Checks";
tasks.md, T008), as changed on 2026-12-04 (issue #37):

    N=…; F=$(jq -r '.baselines[] | select(.accepted == "2026-11-30") | .run'
      evals/baseline.json)
      && test "$F" = 20261129T223523Z-baseline && test -n "$N" && test "$N" != "$F"
      && python -m wixqa_rag baseline check

(one line) → exit code 0.

Covers US2, FR-007 and SC-002. `evals/baseline.json` names the new baseline as current and
`20261129T223523Z-baseline`, accepted on 2026-11-30, as the baseline it replaced; `baseline
check` confirms that `PROJECT.md` agrees: exactly one line of each form of data-model.md, "The
two lines of `PROJECT.md`", in the list under `### Decided`, naming the same runs and days.

    - Baseline run: `<new run id>`, accepted by the owner on <YYYY-MM-DD>.
    - Former baseline run: `20261129T223523Z-baseline`, accepted by the owner on 2026-11-30,
      replaced on <YYYY-MM-DD>.

(the second line is one line in PROJECT.md)

Also read by hand (tasks.md, T008), with the readers of `wixqa_rag.baselines`: the two lines
stand "in this order", and "The two days are the day of the owner's acceptance": the day of the
first line equals the day `replaced on` of the second.

Until 2026-12-04 the command read `F` from the line `- Former baseline run:` with `sed` and
counted the two lines with `grep -c`; since then the checks read the baseline from
`evals/baseline.json`, and the agreement with `PROJECT.md` is the one place where the lines are
read.

Marker `replacement`: it needs the lines of the replacement in `PROJECT.md`.
"""

import pytest
from _s10_checks import AC_005, FORMER_BASELINE, PROJECT, REPOSITORY, failure_text

from wixqa_rag import baselines

pytestmark = pytest.mark.replacement


def test_ac_005_the_file_names_the_new_baseline_and_project_md_agrees(run_command):
    result = run_command(AC_005)
    assert result.exit_code == 0, f"AC-005: exit code 0 expected; {failure_text(result)}"
    assert result.stdout.rstrip().endswith("baseline check: passed"), failure_text(result)


def test_ac_005_the_two_lines_stand_in_their_order_with_the_day_of_the_replacement():
    """Changed by spec 013 (FR-009, approved by the owner on 2026-12-15): after a second
    replacement the line `- Former baseline run:` names the baseline that the current one
    replaced, and the first baseline stays in `evals/baseline.json` with its two days. It was:
    the line `- Former baseline run:` names `20261129T223523Z-baseline`, accepted on
    2026-11-30."""
    text = PROJECT.read_text(encoding="utf-8")
    current, former = baselines.baseline_line(text), baselines.former_line(text)
    assert current.run is not None and current.run != FORMER_BASELINE, (
        f"FR-007: the line `- Baseline run:` names the new run, not {FORMER_BASELINE}; got "
        f"{list(current.lines)} with {list(current.defects)}"
    )
    recorded = baselines.load(REPOSITORY / "evals" / "baseline.json")
    first = recorded.accepted_on("2026-11-30")
    assert first is not None and (first.run, first.replaced) == (FORMER_BASELINE, "2026-12-03"), (
        f"FR-007: evals/baseline.json keeps {FORMER_BASELINE}, accepted on 2026-11-30 and "
        f"replaced on 2026-12-03; got {first}"
    )
    assert (former.run, former.accepted) == (recorded.former.run, recorded.former.accepted), (
        "FR-007: the line `- Former baseline run:` names the baseline that the current one "
        f"replaced, {recorded.former}; got {list(former.lines)} with {list(former.defects)}"
    )
    lines = text.split("\n")
    assert lines.index(former.lines[0]) == lines.index(current.lines[0]) + 1, (
        "data-model.md: the line `- Former baseline run:` follows the line `- Baseline run:`"
    )
    assert former.replaced == current.accepted, (
        "data-model.md: the two days are the day of the owner's acceptance; got "
        f"{current.accepted} and {former.replaced}"
    )

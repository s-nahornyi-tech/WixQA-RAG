"""Acceptance test of check AC-009 (specs/006-exp-hybrid-search/spec.md, "Acceptance Checks").

    the commands of AC-008,
    && python -m wixqa_rag run report --run "$b" && python -m wixqa_rag run report --run "$e"

(one line)

→ exit code 0; in section 7 of `experiment.md`, the counts of compared, left out, gained and
lost over all questions and the identifiers under gained and lost are those that the
comparison printed; gained and lost among the single-article and the multi-article questions
add up to those over all questions; for each run, `all_found` and mean `share_found` of the
generation list in the three breakdowns, the status counts, the total cost of answering and
the median and 95th percentile of the latency are those of its report; section 8 names spec
004's repeat run; and section 7 says, next to the verdict, that *N* was chosen on
`golden-001` (FR-028).

Covers US4, FR-016, FR-028, FR-017, FR-018, FR-019 and SC-006.

How section 7 is read is set out in tests/acceptance/_experiment_document_006.py and
tests/acceptance/_experiment_document.py. "Spec 004's repeat run" is the run that the line
``- Repeat run: `<id>` `` of `specs/004-exp-more-passages/experiment.md` names. "Says, next to
the verdict, that *N* was chosen on `golden-001`" is read as: section 7 holds the line that
starts with `**Verdict`, and a line of section 7 from that line on names `golden-001` and
the words `chosen` and `N`; the spec does not fix the words further.

The command reads the registry of the study and writes nothing. Until the run is recorded and
sections 7 and 8 are written (tasks.md, T050 to T054), the command ends with exit code 1. The
test carries the marker `experiment` and is left out of every tier until T053.

Since 2026-12-04 (issue #37) the check reads the former baseline, the baseline accepted on
2026-11-30, from `evals/baseline.json` and no longer from the line `- Former baseline run:` of
`PROJECT.md`; `python -m wixqa_rag baseline check` confirms that the file and the line agree.
"""

import re

import pytest
from _experiment_document import assert_run_in_cells, read_compare, read_report, side_by_side
from _experiment_document_006 import (
    EXPERIMENT_DOCUMENT,
    SPEC_004_DOCUMENT,
    experiment_comparison,
    named_line,
    section,
)

pytestmark = pytest.mark.experiment

AC_008 = (
    "b=$(jq -r '.baselines[] | select(.accepted == \"2026-11-30\") | .run' evals/baseline.json)"
    " && e=$(sed -n 's/^- Experiment run: `\\([^`]*\\)`$/\\1/p'"
    " specs/006-exp-hybrid-search/experiment.md)"
    ' && test "$b" = 20261129T223523Z-baseline && test -n "$e"'
    " && printf '%s\\n'"
    " '5960d04c82bb8325008c026a7d034fd28e00246c0dc846c5b9e632585d4da9c7"
    "  evals/indexes/wixqa-001/audit.json'"
    " '35af5182978080ba70ea90cc2f1162dad5a61d75ebe488c5632a22f895093d8c"
    "  evals/indexes/wixqa-001/build.json'"
    " '8803f274affc84b486b7ff30e1c7fcdb208e7e3705c337c338d6ae3d456054f8"
    "  evals/indexes/wixqa-001/snapshot.json'"
    " | sha256sum --check"
    ' && python -m wixqa_rag run check && python -m wixqa_rag run check --run "$e"'
    ' && python -m wixqa_rag run compare --first "$b" --second "$e"'
)
COMMAND = (
    f'{AC_008} && python -m wixqa_rag run report --run "$b"'
    ' && python -m wixqa_rag run report --run "$e"'
)


def test_ac_009_sections_7_and_8_hold_the_numbers_of_the_commands(run_command, repository_root):
    """AC-009, every result that the check names."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-009: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    blocks = result.blocks()
    assert len(blocks) == 5, (
        "AC-009: two checks, a comparison and two reports, each with its verdict line; got "
        f"{blocks}"
    )
    compared = read_compare(blocks[2])
    of_baseline, of_experiment = read_report(blocks[3]), read_report(blocks[4])

    text = (repository_root / EXPERIMENT_DOCUMENT).read_text(encoding="utf-8")
    run = named_line(text, "- Experiment run: ")
    lines = section(text, 7)
    table = experiment_comparison(lines, run)
    assert table.count("compared") == compared.compared
    assert table.count("left out") == len(compared.left_out)
    assert table.count("gained") == len(compared.gained)
    assert table.count("lost") == len(compared.lost)
    assert sorted(table.questions("gained")) == sorted(compared.gained)
    assert sorted(table.questions("lost")) == sorted(compared.lost)
    for row in ("gained", "lost"):
        assert table.count(row, "single-article") + table.count(row, "multi-article") == (
            table.count(row)
        ), f"AC-009: {row} among single- and multi-article questions add up to all questions"

    rows = side_by_side(lines, "Experiment")
    assert rows, "section 7 has a table with the columns `Baseline` and `Experiment`"
    assert_run_in_cells(rows, 0, of_baseline, "the baseline run", with_lists=True)
    assert_run_in_cells(rows, 1, of_experiment, "the experiment run", with_lists=True)

    repeat = named_line(
        (repository_root / SPEC_004_DOCUMENT).read_text(encoding="utf-8"), "- Repeat run: "
    )
    assert repeat in "\n".join(section(text, 8)), (
        f"AC-009: section 8 names spec 004's repeat run `{repeat}`"
    )

    verdict = [at for at, line in enumerate(lines) if line.startswith("**Verdict")]
    assert verdict, "section 7 holds the verdict of the rule"
    after = lines[verdict[0] :]
    assert [
        line
        for line in after
        if "golden-001" in line and "chosen" in line and re.search(r"\bN\b", line)
    ], "AC-009 and FR-028: next to the verdict, section 7 says that N was chosen on golden-001"

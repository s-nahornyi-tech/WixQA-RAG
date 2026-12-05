"""Acceptance test of check AC-013 (specs/004-exp-more-passages/spec.md, "Acceptance Checks").

    b=$(jq -r '.baselines[] | select(.accepted == "2026-11-30") | .run'
      evals/baseline.json)
    && q=$(sed -n 's/^- Repeat run: `\\([^`]*\\)`$/\\1/p'
      specs/004-exp-more-passages/experiment.md)
    && test "$b" = 20261129T223523Z-baseline && test -n "$q"
    && python -m wixqa_rag run check --run "$q"
    && python -m wixqa_rag run compare --first "$b" --second "$q"
    && python -m wixqa_rag run report --run "$q"

(one line)

→ exit code 0; `experiment.md` holds exactly one line that starts with `- Repeat run: `; the
check prints `question set: golden-001 (golden)`, `questions: 200` and `run check: passed`,
and no line that starts with `baseline:` or `incomplete run:`; `run.json` of the run names the
pipeline config `baseline-001`, `config.experiment` is `null`, and every parameter of its
`config` equals that of the baseline run; in `experiment.md`, the counts of compared, left
out, gained and lost, the identifiers under gained and lost, the status counts, the total cost
of answering and the median and 95th percentile of the latency of the repeat run are those
that the comparison and the report printed, and the measured difference stands before
section 8.

Covers US4, FR-019, FR-020, FR-021, SC-006 and SC-007.

How section 7 is read is set out in tests/acceptance/_experiment_document.py: the measured
difference is the first comparison table of section 7, and the side-by-side table with the
columns `Baseline` and `Repeat`; both stand in section 7, so before section 8. "Every
parameter of its `config` equals that of the baseline run" is read as: the two `config`
objects of `run.json` are equal, `experiment` included, which is `null` in both.

The command reads the registry of the study and writes nothing. Until the repeat run is
recorded and `experiment.md` names it (tasks.md, T033 and T036), the line reads `- Repeat run:
not made yet` and the command ends with exit code 1. The test carries the marker `experiment`
and is left out of every tier until T037.

Since 2026-12-04 (issue #37) the check reads the former baseline, the baseline accepted on
2026-11-30, from `evals/baseline.json` and no longer from the line `- Former baseline run:` of
`PROJECT.md`; `python -m wixqa_rag baseline check` confirms that the file and the line agree.
"""

import json

import pytest
from _experiment_document import (
    EXPERIMENT_DOCUMENT,
    assert_run_in_cells,
    comparison_tables,
    read_compare,
    read_report,
    section_7,
    side_by_side,
)

pytestmark = pytest.mark.experiment

BASELINE = "20261129T223523Z-baseline"

COMMAND = (
    "b=$(jq -r '.baselines[] | select(.accepted == \"2026-11-30\") | .run' evals/baseline.json)"
    " && q=$(sed -n 's/^- Repeat run: `\\([^`]*\\)`$/\\1/p'"
    " specs/004-exp-more-passages/experiment.md)"
    ' && test "$b" = 20261129T223523Z-baseline && test -n "$q"'
    ' && python -m wixqa_rag run check --run "$q"'
    ' && python -m wixqa_rag run compare --first "$b" --second "$q"'
    ' && python -m wixqa_rag run report --run "$q"'
)


def repeat_run(text: str) -> str:
    lines = [line for line in text.split("\n") if line.startswith("- Repeat run: ")]
    assert len(lines) == 1, (
        f"AC-013: experiment.md holds exactly one line `- Repeat run: `; got {lines}"
    )
    line = lines[0]
    assert line.startswith("- Repeat run: `") and line.endswith("`"), line
    return line[len("- Repeat run: `") : -1]


def test_ac_013_the_repeat_run_is_recorded_compared_and_its_difference_stands_in_section_7(
    run_command, repository_root
):
    """AC-013: the repeat run is a complete run of `baseline-001` on `golden-001` with no
    experiment, its config equals the baseline run's, and its comparison and numbers stand in
    section 7 as the commands printed them."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-013: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    text = (repository_root / EXPERIMENT_DOCUMENT).read_text(encoding="utf-8")
    run = repeat_run(text)
    blocks = result.blocks()
    assert len(blocks) == 3, f"AC-013: a check, a comparison and a report; got {blocks}"
    check, comparison, report = blocks

    for line in ("question set: golden-001 (golden)", "questions: 200", "run check: passed"):
        assert line in check, f"AC-013: the check prints `{line}`; it printed {check}"
    assert check[-1] == "run check: passed"
    assert not [line for line in check if line.startswith(("baseline:", "incomplete run:"))], (
        "AC-013: the repeat run names no baseline and is complete"
    )

    def run_json(identifier: str) -> dict:
        file = repository_root / "evals/runs" / identifier / "run.json"
        return json.loads(file.read_text(encoding="utf-8"))

    document, of_baseline = run_json(run), run_json(BASELINE)
    assert document["pipeline_config"] == "baseline-001"
    assert document["config"]["experiment"] is None
    assert document["config"] == of_baseline["config"], (
        "AC-013: every parameter of the repeat run's config equals that of the baseline run"
    )

    compared = read_compare(comparison)
    numbers = read_report(report)
    lines = section_7(text)
    tables = comparison_tables(lines)
    assert len(tables) == 2, (
        "section 7 holds two comparison tables, the repeat run first and the run of k = 10 "
        f"second; it holds {len(tables)}"
    )
    table = tables[0]
    assert table.count("compared") == compared.compared
    assert table.count("left out") == len(compared.left_out)
    assert table.count("gained") == len(compared.gained)
    assert table.count("lost") == len(compared.lost)
    assert sorted(table.questions("gained")) == sorted(compared.gained)
    assert sorted(table.questions("lost")) == sorted(compared.lost)

    rows = side_by_side(lines, "Repeat")
    assert rows, "section 7 has a table with the columns `Baseline` and `Repeat`"
    assert_run_in_cells(rows, 1, numbers, "the repeat run", with_lists=False)

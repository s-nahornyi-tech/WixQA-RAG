r"""Acceptance test of check AC-012 (specs/010-baseline-k10-judged/spec.md, "Acceptance Checks";
tasks.md, T014).

AC-012: the commands of AC-003 and AC-010 → exit code 0; in `evals/README.md` and `PROJECT.md`,
the status counts, `all_found` and mean `share_found` of the generation list in the three
breakdowns, the cost of answering, the cost of judging the answers and the calibration set, TPR
and TNR of each criterion and each printed or withheld figure are those of the two reports, and
the calibration note stands wherever TPR, TNR or a figure appears.

Covers US4, FR-015, FR-017 and SC-004. It spends nothing and writes nothing.

Where (data-model.md, "The texts"; tasks.md, T014 and T034): every number stands in
`evals/README.md`, section `## Baselines`; `PROJECT.md` carries P4, the cost lines: the line
"Cost of the former baseline run" and, in the list under `### Decided`, the cost of the new run
and the cost of its judging.

**How a number is read.** As in the reading of spec 004's experiment document
(tests/acceptance/_experiment_document.py), a number of the new baseline is found written as the
report prints it, wherever it stands in the section (a side-by-side table or a sentence);
Markdown emphasis and backticks are dropped and white space is made single before reading, and
a number is not found as a part of a longer one. From the report of AC-003 (`run report`):
`answered 178`, `no_answer 22`, `error 0`, `timeout 0`, `call_limit 0` (status, all questions);
for each of the three breakdowns of the generation list, `141 of 200` (`all_found`) and `0.7525`
(mean `share_found`); `0.06530682` (the total of `cost_usd answering, all questions`). From the
report of AC-010 (`judge report`): the totals of `cost of judging the answers` and
`cost of judging the calibration set`; for each criterion its TPR and TNR as `1.0000 (100 of
100)`; for a printed criterion its three figures as `120 of 200 (0.6000)`, and for a withheld
one the words after `withheld: `, as `TPR 0.4500 is below 0.9000`. (The numbers here are of
the form only.)

**How the note is read.** The words of the calibration note (spec 009, FR-012, without
`calibration note: `) stand, with the same reading, in every part of the section `## Baselines`
that holds TPR, TNR or a figure: in each subsection of level 3 that holds one, or in the section
itself when it has no subsection; and on every line of `PROJECT.md` that names the new run or
its judging together with `TPR` or `TNR`.

These readings are not fixed by the spec or data-model.md; they are reported to the
orchestrator for contracts/commands.md.

Markers: `real_data`, because `judge report` checks the judging against the pinned dataset
copy, and `replacement`, because it needs the new baseline run, its judging and the texts that
report them. Red until T029, T032 and T034: `N` names the former baseline, so AC-003 ends at
its first `test`, and `evals/README.md` has no section `## Baselines`.
"""

import re

import pytest
from _s10_checks import (
    AC_003,
    AC_010,
    EVALS_README,
    FORMER_BASELINE,
    PROJECT,
    decided_list,
    failure_text,
    holds,
    holds_note,
    judgings_of,
    new_baseline_run,
    plain,
    section,
)

pytestmark = [pytest.mark.real_data, pytest.mark.replacement]

BREAKDOWNS = ("all questions", "single-article", "multi-article")


def run_report_values(lines: list[str]) -> list[str]:
    values: list[str] = []
    status = [line for line in lines if line.startswith("status, all questions: ")]
    assert len(status) == 1, f"run report: one status line of all questions; got {status}"
    for name in ("answered", "no_answer", "error", "timeout", "call_limit"):
        match = re.search(rf"\b{name} (\d+)", status[0])
        assert match, f"run report: `{name}` in {status[0]!r}"
        values.append(f"{name} {match.group(1)}")
    for breakdown in BREAKDOWNS:
        found = [line for line in lines if line.startswith(f"generation list, {breakdown}: ")]
        assert len(found) == 1, f"run report: the generation list, {breakdown}; got {found}"
        match = re.search(r"mean share_found (\d\.\d{4}), all_found (\d+ of \d+) \(", found[0])
        assert match, f"run report: share_found and all_found in {found[0]!r}"
        values += [match.group(2), match.group(1)]
    cost = [line for line in lines if line.startswith("cost_usd answering, all questions: ")]
    assert len(cost) == 1, f"run report: one cost line of all questions; got {cost}"
    values.append(re.search(r"total (\d+\.\d{8})", cost[0]).group(1))
    return values


def judge_report_values(lines: list[str]) -> tuple[list[str], list[str]]:
    """The costs of the judging, and the rates and figures or withholding words."""
    costs: list[str] = []
    for start in ("cost of judging the answers: ", "cost of judging the calibration set: "):
        found = [line for line in lines if line.startswith(start)]
        assert len(found) == 1, f"judge report: one line `{start}`; got {found}"
        costs.append(re.match(rf"{re.escape(start)}(\d+\.\d{{8}}) total", found[0]).group(1))
    quality: list[str] = []
    for criterion in ("correct", "grounded"):
        rates = [line for line in lines if line.startswith(f"{criterion}, all items: TPR ")]
        assert len(rates) == 1, f"judge report: one rate line of {criterion}; got {rates}"
        quality += re.findall(r"(\d\.\d{4} \(\d+ of \d+\))", rates[0])
        figures = [
            re.search(r": (\d+ of \d+ \(\d\.\d{4}\))$", line).group(1)
            for line in lines
            if re.fullmatch(rf"{criterion}, (all|single-article|multi-article) questions: .*", line)
        ]
        withheld = [
            line.split(": withheld: ", 1)[1]
            for line in lines
            if line.startswith(f"{criterion}: withheld: ")
        ]
        assert len(figures) == 3 or len(withheld) == 1, (
            f"judge report: three figures of {criterion} or one withholding line"
        )
        quality += figures + withheld
    return costs, quality


def reports(run_command):
    """The new baseline, the report of AC-003 and the report of AC-010. Called first in each
    test, so that a test fails in its own body."""
    three = run_command(AC_003)
    run = new_baseline_run()
    assert three.exit_code == 0, f"AC-012: AC-003 ends with exit code 0; {failure_text(three)}"
    assert len(judgings_of(run)) == 1, f"one judging beside {run}"
    ten = run_command(AC_010)
    assert ten.exit_code == 0, f"AC-012: AC-010 ends with exit code 0; {failure_text(ten)}"
    blocks = three.blocks()
    assert len(blocks) == 3, f"AC-003: three blocks; got {blocks}"
    return run, blocks[2], ten.lines


def baselines_section() -> str:
    return section(EVALS_README.read_text(encoding="utf-8"), "## Baselines")


def test_ac_012_the_numbers_of_the_reports_stand_in_the_section_baselines(run_command):
    run, run_lines, judge_lines = reports(run_command)
    text = baselines_section()
    assert holds(text, run), f"the section `## Baselines` names the new baseline {run}"
    assert holds(text, FORMER_BASELINE), "FR-015: the former baseline is set beside it"
    costs, quality = judge_report_values(judge_lines)
    missing = [
        value
        for value in [*run_report_values(run_lines), *costs, *quality]
        if not holds(text, value)
    ]
    assert missing == [], (
        "AC-012: each number of the reports stands in the section `## Baselines` of "
        f"evals/README.md as the report prints it; missing {missing}"
    )


def test_ac_012_the_note_stands_wherever_tpr_tnr_or_a_figure_appears_in_the_section(
    run_command,
):
    _, _, judge_lines = reports(run_command)
    text = baselines_section()
    _, quality = judge_report_values(judge_lines)
    parts = re.split(r"\n(?=### )", text)
    with_rates = [
        part
        for part in parts
        if re.search(r"\b(TPR|TNR)\b", plain(part)) or any(holds(part, v) for v in quality)
    ]
    assert with_rates, "the section `## Baselines` gives the rates of the judging"
    without = [part.split("\n", 1)[0] for part in with_rates if not holds_note(part)]
    assert without == [], (
        "AC-012: the calibration note stands wherever TPR, TNR or a figure appears; parts "
        f"without it, by their first line: {without}"
    )


def test_ac_012_project_md_carries_the_costs_of_the_new_baseline_p4(run_command):
    run, run_lines, judge_lines = reports(run_command)
    project = PROJECT.read_text(encoding="utf-8")
    decided = decided_list(project)
    assert [
        line for line in decided.split("\n") if line.startswith("- Cost of the former baseline run")
    ], (
        'data-model.md, P4: the line "Cost of the baseline run" renamed '
        '"Cost of the former baseline run"'
    )
    answering = run_report_values(run_lines)[-1]
    costs, _ = judge_report_values(judge_lines)
    missing = [value for value in [answering, *costs] if not holds(decided, value)]
    assert missing == [], (
        "AC-012, P4: the cost of answering of the new run and the costs of its judging stand "
        "in the list under `### Decided` of PROJECT.md as the reports print them; "
        f"missing {missing}"
    )
    judging = judgings_of(run)[0]
    lines = [
        line
        for line in project.split("\n")
        if (run in line or judging in line) and re.search(r"\b(TPR|TNR)\b", line)
    ]
    without = [line for line in lines if not holds_note(line)]
    assert without == [], f"AC-012: the calibration note on every such line; got {without}"

r"""Acceptance test of check AC-004 (specs/010-baseline-k10-judged/spec.md, "Acceptance Checks";
tasks.md, T007).

    N=…; python -m wixqa_rag run compare --first 20261130T004700Z-exp-k10 --second "$N"

→ exit code 0; the output prints `compared:`, `left out:`, `gained:` and `lost:` with their
identifiers, and `run compare: done`; the numbers stand in `evals/README.md`.

Covers US1 and FR-018: a report of whether the same config gives the same lists; no decision.

Where in `evals/README.md`: the section `## Baselines` (data-model.md, "The texts"; tasks.md,
T007 and T034), which holds "the comparison with `exp-k10` (AC-004) and the count of questions
whose lists differ (research.md, section 8)". The count of questions whose generation lists
differ is computed here as the read of quickstart.md, step 6, gives it: the two `results.jsonl`
list the 200 questions of `golden-001` in the same order, and a question is counted when its
`generation_list` differs.

**How the section is read.** Neither the spec nor data-model.md fixes the form of the section,
so the test reads it by the plain words of the check, leniently (the reading is reported to the
orchestrator for contracts/commands.md):

- the section is every line after the heading `## Baselines` and before the next heading of
  level 2 or higher;
- Markdown emphasis and backticks are dropped and white space is made single before reading;
- a count stands in the section when the word of its output line (`compared`, `left out`,
  `gained`, `lost`, in any letter case) is followed, after at most three characters that are
  not digits (`gained 23`, `Gained: 23`, `| Gained | 23`), by that count;
- an identifier stands in the section when it is written there as `run compare` prints it;
- the count of questions whose lists differ stands on a line of the section that holds the
  word `differ` (as in `differ`, `differs`, `different`), and each such question's identifier
  stands in the section.

Marker `replacement`: it needs the new baseline run and the texts that report it. Red until
T029 and T034: `N` names the former baseline, and `evals/README.md` has no section
`## Baselines`.
"""

import re

import pytest
from _s10_checks import (
    AC_004,
    EVALS_README,
    EXP_K10,
    RUNS,
    failure_text,
    holds,
    new_baseline_run,
    plain,
    read_lines,
    section,
)

pytestmark = pytest.mark.replacement

LABELS = ("compared", "left out", "gained", "lost")


def compared(result) -> dict[str, tuple[int, list[str]]]:
    """For each of the four output lines, its count and the identifiers printed under it
    (indented by two spaces)."""
    found: dict[str, tuple[int, list[str]]] = {}
    current = None
    for line in result.lines:
        match = re.fullmatch(r"(compared|left out|gained|lost): (\d+)", line)
        if match:
            current = match.group(1)
            found[current] = (int(match.group(2)), [])
        elif line.startswith("  ") and current in found:
            found[current][1].append(line.strip())
        else:
            current = None
    return found


def differing_questions(first: str, second: str) -> list[str]:
    """quickstart.md, step 6: the questions whose generation list differs between two runs."""
    one = read_lines(RUNS / first / "results.jsonl")
    other = read_lines(RUNS / second / "results.jsonl")
    assert [e["question_id"] for e in one] == [e["question_id"] for e in other], (
        "both files list the 200 questions of golden-001 in the same order (spec 002)"
    )
    return [
        a["question_id"]
        for a, b in zip(one, other, strict=True)
        if a["generation_list"] != b["generation_list"]
    ]


def test_ac_004_the_new_baseline_is_compared_with_exp_k10(run_command):
    result = run_command(AC_004)
    run = new_baseline_run()
    assert result.exit_code == 0, f"AC-004: exit code 0 expected; {failure_text(result)}"
    assert result.last_line == "run compare: done", failure_text(result)
    assert f"first run: {EXP_K10}" in result.lines and f"second run: {run}" in result.lines
    counts = compared(result)
    assert set(counts) == set(LABELS), f"AC-004: the four lines; got {counts}"
    for label, (count, identifiers) in counts.items():
        if label in ("gained", "lost", "left out"):
            assert len(identifiers) == count, f"`{label}: {count}` with its identifiers"


def test_ac_004_the_numbers_stand_in_the_section_baselines_of_evals_readme(run_command):
    run = new_baseline_run()
    result = run_command(AC_004)
    assert result.exit_code == 0, failure_text(result)
    counts = compared(result)
    text = section(EVALS_README.read_text(encoding="utf-8"), "## Baselines")
    flat = plain(text)

    assert holds(text, EXP_K10) and holds(text, run), (
        f"the section names {EXP_K10} and the new baseline {run}"
    )
    for label in LABELS:
        count, identifiers = counts[label]
        written = [
            int(match.group(1))
            for match in re.finditer(rf"(?i)\b{label}\b[^0-9]{{0,3}}(\d+)", flat)
        ]
        assert count in written, (
            f"AC-004: `{label}: {count}` stands in the section `## Baselines`; found {written}"
        )
        missing = [identifier for identifier in identifiers if not holds(text, identifier)]
        assert missing == [], f"AC-004: the identifiers of `{label}` in the section; {missing}"

    differ = differing_questions(EXP_K10, run)
    lines = [line for line in text.split("\n") if "differ" in line.lower()]
    assert any(holds(line, str(len(differ))) for line in lines), (
        f"FR-018: the count of questions whose generation lists differ, {len(differ)}, stands "
        f"on a line of the section that says that they differ; lines found: {lines}"
    )
    missing = [identifier for identifier in differ if not holds(text, identifier)]
    assert missing == [], f"FR-018: each question whose lists differ is named; missing {missing}"

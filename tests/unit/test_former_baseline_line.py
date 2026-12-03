"""The record of the former baseline in `PROJECT.md`, read on temporary files
(specs/010-baseline-k10-judged: FR-007, FR-009, AC-005; data-model.md, "The two lines of
`PROJECT.md`"; tasks.md, T027).

In the manner of tests/unit/test_baseline_line.py. Two readers are tried:

- the shell expression with which the 15 checks of FR-009 find the former baseline, that of
  AC-005, typed here as
  `` r=$(sed -n 's/^- Former baseline run: `\\([^`]*\\)`, accepted by the owner on 2026-11-30,
  replaced on [0-9]\\{4\\}-[0-9]\\{2\\}-[0-9]\\{2\\}\\.$/\\1/p' PROJECT.md) && test -n "$r" ``
  (one line), followed by `&& printf '%s\\n' "$r"` so that the identifier can be seen;
- `read_former_baseline_record` of tests/conftest.py, which reads by hand what the `sed` does
  not look at: at most one line, its place in the list under `### Decided`, and its form.

The form (data-model.md): `` - Former baseline run: `<run id>`, accepted by the owner on
<YYYY-MM-DD>, replaced on <YYYY-MM-DD>. ``; the line starts at the first column, the
identifier stands between the only two backticks, the line ends with the full stop and nothing
else stands on it. The `sed` of AC-005 also asks for the day of acceptance 2026-11-30, the day
on which the owner accepted `20261129T223523Z-baseline`; the reading by hand takes any day and
gives it in `accepted`, so that a test can assert it.

The identifiers and days of the examples are illustrations. Nothing here reads `PROJECT.md` of
the repository or needs the store or a provider.
"""

import subprocess

import pytest

READ = (
    "r=$(sed -n 's/^- Former baseline run: `\\([^`]*\\)`, accepted by the owner on 2026-11-30,"
    ' replaced on [0-9]\\{4\\}-[0-9]\\{2\\}-[0-9]\\{2\\}\\.$/\\1/p\' PROJECT.md) && test -n "$r"'
)

RUN = "20261129T223523Z-baseline"
LINE = (
    f"- Former baseline run: `{RUN}`, accepted by the owner on 2026-11-30, replaced on 2026-12-03."
)
NEW = "- Baseline run: `20261203T154719Z-baseline-k10`, accepted by the owner on 2026-12-03."

HEAD = "# Project\n\n## Decisions\n\n### Decided\n\n- Dataset: WixQA.\n"
TAIL = "- Vector store: PostgreSQL with the pgvector extension.\n\n### Open\n\n| # | Decision |\n"


def project(tmp_path, decided: str = "", elsewhere: str = ""):
    file = tmp_path / "PROJECT.md"
    file.write_text(HEAD + decided + TAIL + elsewhere, encoding="utf-8")
    return file


def typed(file) -> tuple[int, str]:
    done = subprocess.run(
        ["/bin/sh", "-c", READ + " && printf '%s\\n' \"$r\""],
        cwd=file.parent,
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.stderr == ""
    return done.returncode, done.stdout


def test_a_line_of_the_form_gives_the_run_identifier_and_the_two_days(
    tmp_path, former_baseline_record_of
):
    file = project(tmp_path, decided=NEW + "\n" + LINE + "\n")

    assert typed(file) == (0, RUN + "\n")
    record = former_baseline_record_of(file)
    assert (record.lines, record.defects) == ((LINE,), ())
    assert (record.run, record.accepted, record.replaced) == (RUN, "2026-11-30", "2026-12-03")


def test_the_two_lines_are_told_apart(tmp_path, former_baseline_record_of, baseline_record_of):
    """`- Baseline run: ` and `- Former baseline run: ` start differently: each reader finds
    only its own line, and `grep -c '^- Baseline run: '` counts the first only (AC-005)."""
    file = project(tmp_path, decided=NEW + "\n" + LINE + "\n")

    assert former_baseline_record_of(file).lines == (LINE,)
    assert baseline_record_of(file).lines == (NEW,)
    counted = subprocess.run(
        ["/bin/sh", "-c", "grep -c '^- Baseline run: ' PROJECT.md"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    assert counted.stdout == "1\n"


def test_without_the_line_the_expression_gives_nothing(tmp_path, former_baseline_record_of):
    """Before the replacement `PROJECT.md` holds no line `- Former baseline run:`: `r` is
    empty and `test -n "$r"` ends with exit code 1; no line is no defect of the file."""
    file = project(tmp_path, decided=NEW + "\n")

    assert typed(file) == (1, "")
    record = former_baseline_record_of(file)
    assert (record.lines, record.defects, record.run) == ((), (), None)


@pytest.mark.parametrize(
    "line",
    [
        LINE.replace("replaced on", "replaced"),
        LINE.replace(", replaced on 2026-12-03.", "."),
        LINE.replace("2026-12-03", "2026-12-3"),
        LINE.removesuffix("."),
        LINE + " More.",
        LINE.replace(f"`{RUN}`", RUN),
        LINE.replace("2026-11-30", "30 November 2026"),
    ],
    ids=[
        "no word on",
        "no day of replacement",
        "a day of one digit",
        "no full stop",
        "text after the full stop",
        "no backticks",
        "the day of acceptance in words",
    ],
)
def test_a_line_of_another_form_gives_nothing(tmp_path, former_baseline_record_of, line):
    file = project(tmp_path, decided=line + "\n")

    assert typed(file) == (1, "")
    record = former_baseline_record_of(file)
    assert record.lines == (line,)
    assert len(record.defects) == 1 and "form" in record.defects[0]
    assert record.run is None


def test_another_day_of_acceptance_is_read_by_hand_but_not_by_the_expression(
    tmp_path, former_baseline_record_of
):
    """The `sed` of AC-005 asks for 2026-11-30; the reading by hand gives the day, so that the
    test of AC-005 can assert it."""
    line = LINE.replace("2026-11-30", "2026-12-01")
    file = project(tmp_path, decided=line + "\n")

    assert typed(file) == (1, "")
    record = former_baseline_record_of(file)
    assert (record.run, record.accepted) == (RUN, "2026-12-01")


def test_an_indented_line_is_no_line(tmp_path, former_baseline_record_of):
    file = project(tmp_path, decided="  " + LINE + "\n")

    assert typed(file) == (1, "")
    assert former_baseline_record_of(file).lines == ()


def test_a_line_outside_the_list_under_decided_is_named(tmp_path, former_baseline_record_of):
    record = former_baseline_record_of(project(tmp_path, elsewhere="\n" + LINE + "\n"))

    assert record.lines == (LINE,)
    assert len(record.defects) == 1 and "### Decided" in record.defects[0]
    assert record.run is None


def test_two_lines_are_named(tmp_path, former_baseline_record_of):
    """data-model.md: "exactly one line of each form" (AC-005)."""
    file = project(tmp_path, decided=LINE + "\n" + LINE + "\n")

    record = former_baseline_record_of(file)
    assert record.lines == (LINE, LINE)
    assert any("at most one" in defect for defect in record.defects)
    assert record.run is None

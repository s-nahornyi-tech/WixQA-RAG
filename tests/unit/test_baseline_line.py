"""The record of the baseline in `PROJECT.md`, read on temporary files (spec 3: FR-026 and
AC-034, as corrected on 2026-11-29).

No real record of a baseline exists, so the reading that the test of AC-034 relies on is
tried here on files written for the test. Two readers are tried:

- the first part of the command of AC-034, typed as the spec writes it,
  `` r=$(sed -n 's/^- Baseline run: `\\([^`]*\\)`, accepted by the owner on
  [0-9]\\{4\\}-[0-9]\\{2\\}-[0-9]\\{2\\}\\.$/\\1/p' PROJECT.md) && test -n "$r" ``, followed
  here by `&& printf '%s\\n' "$r"` so that the identifier can be seen. data-model.md, "The
  record of the baseline in `PROJECT.md`": "it prints the run identifier, and nothing when
  the line is absent or has another form";
- `read_baseline_record` of tests/conftest.py, with which the test of AC-034 asserts what the
  `sed` does not look at: that "`PROJECT.md` holds exactly one line that starts with
  `- Baseline run: `; it stands in the list under "Decided" and has the form of FR-026".

The rules are those of data-model.md, "The record of the baseline in `PROJECT.md`": the place
(between `### Decided` and `### Open`), the form ("starts at the first column"; "the run
identifier stands between the only two backticks of the line"; the day "in the form
`2026-12-01`"; "the line ends with the full stop. Nothing else stands on the line"), "at most
once", and before a baseline exists "no such line ..., no placeholder and no empty
identifier".

**What the documents do not say** is not asserted for the command: what the command of
AC-034 does when two lines of the right form exist (the documents only forbid that state),
and that the `sed` also reads a line outside "Decided". For those cases the tests assert the
rule through `read_baseline_record` only.

The identifier and the day of the examples are illustrations, as in contracts/records.md: no
run exists. Nothing here reads `PROJECT.md` of the repository or needs the store or a
provider.
"""

import subprocess

import pytest

# The command of AC-034 up to and including `test -n "$r"`, as the spec writes it.
READ = (
    "r=$(sed -n 's/^- Baseline run: `\\([^`]*\\)`, accepted by the owner on"
    ' [0-9]\\{4\\}-[0-9]\\{2\\}-[0-9]\\{2\\}\\.$/\\1/p\' PROJECT.md) && test -n "$r"'
)

RUN = "20261201T093000Z-baseline"
LINE = f"- Baseline run: `{RUN}`, accepted by the owner on 2026-12-01."

HEAD = "# Project\n\n## Decisions\n\n### Decided\n\n- Dataset: WixQA.\n"
TAIL = "- Vector store: PostgreSQL with the pgvector extension.\n\n### Open\n\n| # | Decision |\n"


def project(tmp_path, decided: str = "", elsewhere: str = ""):
    """A `PROJECT.md` in a temporary folder: `decided` stands in the list under
    `### Decided`, `elsewhere` after `### Open`."""
    file = tmp_path / "PROJECT.md"
    file.write_text(HEAD + decided + TAIL + elsewhere, encoding="utf-8")
    return file


def typed(file) -> tuple[int, str]:
    """Type the first part of the command of AC-034 next to the file; the exit code, and
    what `r` held."""
    done = subprocess.run(
        ["/bin/sh", "-c", READ + " && printf '%s\\n' \"$r\""],
        cwd=file.parent,
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.stderr == ""
    return done.returncode, done.stdout


def test_a_line_of_the_form_of_fr_026_gives_the_run_identifier(tmp_path, baseline_record_of):
    """FR-026: `` - Baseline run: `<run id>`, accepted by the owner on <YYYY-MM-DD>. ``;
    AC-034: "`r` is the run identifier between its backticks"."""
    file = project(tmp_path, decided=LINE + "\n")

    assert typed(file) == (0, RUN + "\n")
    record = baseline_record_of(file)
    assert (record.lines, record.defects) == ((LINE,), ())
    assert (record.run, record.day) == (RUN, "2026-12-01")


def test_the_run_is_found_whatever_name_it_was_given(tmp_path, baseline_record_of):
    """FR-026: "The baseline is the run that this line names, whatever name the run was
    given"."""
    run = "20261203T101500Z-second-attempt"
    file = project(tmp_path, decided=LINE.replace(RUN, run) + "\n")

    assert typed(file) == (0, run + "\n")
    assert baseline_record_of(file).run == run


def test_without_the_line_the_command_ends_with_exit_code_1_and_prints_nothing(
    tmp_path, baseline_record_of
):
    """AC-034: "Before the owner has accepted a run, `PROJECT.md` holds no line that starts
    with `- Baseline run: `: `r` is empty, the command ends with exit code 1 at
    `test -n "$r"`, prints nothing". No line is the state before a baseline and no defect of
    the file."""
    file = project(tmp_path)

    assert typed(file) == (1, "")
    record = baseline_record_of(file)
    assert (record.lines, record.defects, record.run) == ((), (), None)


@pytest.mark.parametrize(
    "line",
    [
        f"- Baseline run: `{RUN}`, accepted by the owner on 1 December 2026.",
        f"- Baseline run: `{RUN}`, accepted by the owner on 2026-12-1.",
        f"- Baseline run: `{RUN}`, accepted by the owner on 01.12.2026.",
        f"- Baseline run: `{RUN}`, accepted by the owner on 2026-12-01",
        f"- Baseline run: `{RUN}`, accepted by the owner on 2026-12-01. It replaces an attempt.",
        f"- Baseline run: `{RUN}`, accepted by the owner on 2026-12-01. ",
        f"- Baseline run: {RUN}, accepted by the owner on 2026-12-01.",
        f"- Baseline run: `{RUN}` accepted by the owner on 2026-12-01.",
        f"- Baseline run: `{RUN}`, accepted on 2026-12-01.",
        f"- Baseline run: `{RUN}`, see `evals/runs`, accepted by the owner on 2026-12-01.",
    ],
    ids=[
        "the day in words",
        "a day of one digit",
        "the day in another order",
        "no full stop",
        "text after the full stop",
        "a space after the full stop",
        "no backticks",
        "no comma",
        "other words",
        "four backticks",
    ],
)
def test_a_line_of_another_form_gives_nothing(tmp_path, baseline_record_of, line):
    """data-model.md: the `sed` prints "nothing when the line is absent or has another
    form"; the form: the day "in the form `2026-12-01`", "the line ends with the full stop.
    Nothing else stands on the line", "the only two backticks of the line". The command then
    ends with exit code 1, as without a line; the reading by hand names the line as one of
    another form, so that the test of AC-034 can tell the two cases apart."""
    file = project(tmp_path, decided=line + "\n")

    assert typed(file) == (1, "")
    record = baseline_record_of(file)
    assert record.lines == (line,)
    assert len(record.defects) == 1 and "form" in record.defects[0]
    assert record.run is None


def test_a_line_that_does_not_start_at_the_first_column_is_no_line(tmp_path, baseline_record_of):
    """data-model.md: "The line starts at the first column with `- Baseline run: `". An
    indented line is not such a line: the command finds nothing, and no line "starts with"
    the words."""
    file = project(tmp_path, decided="  " + LINE + "\n")

    assert typed(file) == (1, "")
    assert baseline_record_of(file).lines == ()


def test_an_empty_identifier_names_no_run(tmp_path, baseline_record_of):
    """data-model.md, "Before a baseline exists": "no placeholder and no empty identifier".
    With an empty identifier `r` is empty, and the command ends at `test -n "$r"` (AC-034);
    the reading by hand names the line as one of another form."""
    line = "- Baseline run: ``, accepted by the owner on 2026-12-01."
    file = project(tmp_path, decided=line + "\n")

    assert typed(file)[0] == 1
    record = baseline_record_of(file)
    assert record.lines == (line,) and record.run is None
    assert len(record.defects) == 1 and "form" in record.defects[0]


def test_a_placeholder_is_not_a_run_identifier(tmp_path, baseline_record_of):
    """data-model.md: "no placeholder"; FR-026: `<run id>` is a run identifier. The reading
    by hand asks for the form of a run identifier of spec 2. What the command does with a
    placeholder is not asserted: its `sed` takes any text between the backticks, and the
    check then fails at `run check --run`."""
    line = "- Baseline run: `<run id>`, accepted by the owner on 2026-12-01."
    record = baseline_record_of(project(tmp_path, decided=line + "\n"))

    assert record.run is None
    assert len(record.defects) == 1 and "form" in record.defects[0]


def test_a_line_outside_the_list_under_decided_is_named(tmp_path, baseline_record_of):
    """AC-034: the line "stands in the list under "Decided""; data-model.md: "an item of the
    list under the heading `### Decided`, so between that heading and `### Open`". A line
    after `### Open` has the right form and the wrong place. Only the reading by hand is
    asserted: the documents do not say what the command does with such a line."""
    file = project(tmp_path, elsewhere="\n" + LINE + "\n")

    record = baseline_record_of(file)
    assert record.lines == (LINE,)
    assert len(record.defects) == 1 and "### Decided" in record.defects[0]
    assert record.run is None


def test_a_line_before_the_heading_decided_is_named(tmp_path, baseline_record_of):
    """The same rule, for a line that stands before the heading."""
    file = tmp_path / "PROJECT.md"
    file.write_text("# Project\n\n" + LINE + "\n\n" + HEAD + TAIL, encoding="utf-8")

    record = baseline_record_of(file)
    assert len(record.defects) == 1 and "### Decided" in record.defects[0]
    assert record.run is None


@pytest.mark.parametrize(
    "second",
    [
        "- Baseline run: `20261205T080000Z-baseline-2`, accepted by the owner on 2026-12-05.",
        LINE,
        "- Baseline run: none yet",
    ],
    ids=["another run", "the same line twice", "a second line of another form"],
)
def test_two_lines_are_named(tmp_path, baseline_record_of, second):
    """FR-026: "`PROJECT.md` holds at most one line that starts with `- Baseline run: `";
    data-model.md: "the line is replaced, not repeated"; AC-034: "exactly one line". Only the
    reading by hand is asserted: the documents do not say what the command of AC-034 does
    when two lines exist."""
    file = project(tmp_path, decided=LINE + "\n" + second + "\n")

    record = baseline_record_of(file)
    assert record.lines == (LINE, second)
    assert any("at most one" in defect for defect in record.defects)
    assert record.run is None


def test_the_project_file_of_the_repository_has_the_two_headings(repository_root):
    """The reading relies on `PROJECT.md` having the heading `### Decided` once, followed by
    `### Open` (data-model.md: "between that heading and `### Open`")."""
    lines = (repository_root / "PROJECT.md").read_text(encoding="utf-8").split("\n")

    assert lines.count("### Decided") == 1 and lines.count("### Open") == 1
    assert lines.index("### Decided") < lines.index("### Open")
    between = lines[lines.index("### Decided") + 1 : lines.index("### Open")]
    assert not [line for line in between if line.startswith("#")]

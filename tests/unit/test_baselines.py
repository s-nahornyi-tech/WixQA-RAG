"""The baseline file `evals/baseline.json`, its readers and its agreement with `PROJECT.md`
(issue #37: the baseline is read from a machine-readable file, not from the text of
`PROJECT.md`).

Covers `src/wixqa_rag/baselines.py`:

- the form of the file (its module docstring), read by `parse`;
- the two `jq` expressions with which the acceptance checks and the workflows find a baseline,
  typed on temporary files;
- the readers of the two human lines of `PROJECT.md`, `- Baseline run:` (spec 3, FR-026) and
  `- Former baseline run:` (spec 010, FR-007), with the rules that the earlier tests
  tests/unit/test_baseline_line.py and tests/unit/test_former_baseline_line.py asserted: the
  place under `### Decided`, at most one line, the whole form;
- `differences_with_project`, and the command `python -m wixqa_rag baseline check` on the
  repository and on temporary files.

The identifiers and days of the examples are illustrations, except in the tests that name the
repository. Nothing here needs the store, the dataset host or a provider.
"""

import json
import shutil
import subprocess

import pytest

from wixqa_rag import baselines
from wixqa_rag.baselines import BaselineFileError

FORMER = "20261129T223523Z-baseline"
CURRENT = "20261203T154719Z-baseline-k10"

CURRENT_LINE = f"- Baseline run: `{CURRENT}`, accepted by the owner on 2026-12-03."
FORMER_LINE = (
    f"- Former baseline run: `{FORMER}`, accepted by the owner on 2026-11-30, replaced on "
    "2026-12-03."
)
POINTER = "- Baseline file: `evals/baseline.json` records the two baselines above."

HEAD = "# Project\n\n## Decisions\n\n### Decided\n\n- Dataset: WixQA.\n"
TAIL = "- Vector store: PostgreSQL with the pgvector extension.\n\n### Open\n\n| # | Decision |\n"

CURRENT_JQ = "jq -r '.baselines[] | select(.replaced == null) | .run' evals/baseline.json"
ACCEPTED_JQ = (
    "jq -r '.baselines[] | select(.accepted == \"2026-11-30\") | .run' evals/baseline.json"
)


def entry(run: str, accepted: str, replaced: str | None) -> dict:
    return {"run": run, "accepted": accepted, "replaced": replaced}


TWO = {"baselines": [entry(FORMER, "2026-11-30", "2026-12-03"), entry(CURRENT, "2026-12-03", None)]}


def text_of(document: object) -> str:
    return json.dumps(document, indent=2) + "\n"


def project(decided: str = "", elsewhere: str = "") -> str:
    """The text of a `PROJECT.md`: `decided` stands in the list under `### Decided`,
    `elsewhere` after `### Open`."""
    return HEAD + decided + TAIL + elsewhere


AGREEING = project(CURRENT_LINE + "\n" + FORMER_LINE + "\n" + POINTER + "\n")


# --- The form of the file ------------------------------------------------------------------------


def test_a_file_of_two_baselines_gives_the_current_the_former_and_each_by_its_day():
    read = baselines.parse(text_of(TWO))
    assert read.current == baselines.Baseline(CURRENT, "2026-12-03", None)
    assert read.former == baselines.Baseline(FORMER, "2026-11-30", "2026-12-03")
    assert read.accepted_on("2026-11-30").run == FORMER
    assert read.accepted_on("2026-12-03").run == CURRENT
    assert read.accepted_on("2026-12-01") is None


def test_a_file_of_one_baseline_has_no_former():
    read = baselines.parse(text_of({"baselines": [entry(FORMER, "2026-11-30", None)]}))
    assert read.current.run == FORMER
    assert read.former is None


def test_three_baselines_name_the_last_two_as_current_and_former():
    third = "20261210T090000Z-baseline-model"
    document = {
        "baselines": [
            entry(FORMER, "2026-11-30", "2026-12-03"),
            entry(CURRENT, "2026-12-03", "2026-12-10"),
            entry(third, "2026-12-10", None),
        ]
    }
    read = baselines.parse(text_of(document))
    assert (read.current.run, read.former.run) == (third, CURRENT)
    assert read.accepted_on("2026-11-30").run == FORMER


@pytest.mark.parametrize(
    ("text", "words"),
    [
        ("not JSON", "not JSON"),
        (text_of([]), '"baselines"'),
        (text_of({"baselines": [], "note": "x"}), '"baselines"'),
        (text_of({"baselines": []}), "at least one entry"),
        (text_of({"baselines": [{"run": FORMER, "accepted": "2026-11-30"}]}), "exactly the keys"),
        (
            text_of({"baselines": [entry(FORMER, "2026-11-30", None) | {"note": "x"}]}),
            "exactly the keys",
        ),
        (text_of({"baselines": [entry("baseline", "2026-11-30", None)]}), "run identifier"),
        (text_of({"baselines": [entry(FORMER, "30 November 2026", None)]}), "YYYY-MM-DD"),
        (text_of({"baselines": [entry(FORMER, "2026-02-30", None)]}), "real day"),
        (
            text_of(
                {
                    "baselines": [
                        entry(FORMER, "2026-11-30", "2026-11-29"),
                        entry(CURRENT, "2026-11-29", None),
                    ]
                }
            ),
            "before it was accepted",
        ),
        (
            text_of(
                {
                    "baselines": [
                        entry(FORMER, "2026-11-30", "2026-12-03"),
                        entry(FORMER, "2026-12-03", None),
                    ]
                }
            ),
            "named twice",
        ),
        (text_of({"baselines": [entry(FORMER, "2026-11-30", "2026-12-03")]}), "current baseline"),
        (
            text_of(
                {
                    "baselines": [
                        entry(FORMER, "2026-11-30", None),
                        entry(CURRENT, "2026-12-03", None),
                    ]
                }
            ),
            "only the last entry is current",
        ),
        (
            text_of(
                {
                    "baselines": [
                        entry(FORMER, "2026-11-30", "2026-12-02"),
                        entry(CURRENT, "2026-12-03", None),
                    ]
                }
            ),
            "was replaced on 2026-12-02",
        ),
        (
            text_of(
                {
                    "baselines": [
                        entry(FORMER, "2026-12-03", "2026-12-03"),
                        entry(CURRENT, "2026-12-03", None),
                    ]
                }
            ),
            "on the same day",
        ),
    ],
    ids=[
        "not-json",
        "not-an-object",
        "another-key",
        "no-entry",
        "a-key-missing",
        "a-key-more",
        "not-a-run-identifier",
        "a-day-in-words",
        "not-a-real-day",
        "replaced-before-accepted",
        "a-run-twice",
        "no-current",
        "two-current",
        "a-gap-between-replaced-and-accepted",
        "two-accepted-on-one-day",
    ],
)
def test_a_file_that_breaks_a_rule_is_refused_with_the_rule(text, words):
    with pytest.raises(BaselineFileError) as raised:
        baselines.parse(text)
    assert words in str(raised.value)


def test_a_missing_file_is_refused(tmp_path):
    with pytest.raises(BaselineFileError, match="cannot be read"):
        baselines.load(tmp_path / "baseline.json")


# --- The jq expressions of the checks and the workflows -----------------------------------------


@pytest.fixture
def typed(tmp_path):
    """Type a command next to an `evals/baseline.json` holding `document`; the exit code and
    the standard output."""
    if shutil.which("jq") is None:
        pytest.skip("the expressions need jq")

    def type_(command: str, document: object) -> tuple[int, str]:
        (tmp_path / "evals").mkdir(exist_ok=True)
        (tmp_path / "evals" / "baseline.json").write_text(text_of(document), encoding="utf-8")
        done = subprocess.run(
            ["/bin/sh", "-c", command], cwd=tmp_path, capture_output=True, text=True, check=False
        )
        return done.returncode, done.stdout

    return type_


def test_the_expression_of_the_current_baseline_gives_the_entry_without_a_replacement(typed):
    assert typed(CURRENT_JQ, TWO) == (0, CURRENT + "\n")


def test_the_expression_of_a_day_gives_the_baseline_accepted_on_it(typed):
    assert typed(ACCEPTED_JQ, TWO) == (0, FORMER + "\n")


def test_without_a_baseline_of_that_day_the_check_ends_at_test_n(typed):
    document = {"baselines": [entry(CURRENT, "2026-12-03", None)]}
    assert typed(f'r=$({ACCEPTED_JQ}) && test -n "$r" && echo "$r"', document) == (1, "")


# --- The two human lines of PROJECT.md -----------------------------------------------------------


def test_the_two_lines_of_their_form_are_read():
    current, former = baselines.baseline_line(AGREEING), baselines.former_line(AGREEING)
    assert (current.lines, current.defects) == ((CURRENT_LINE,), ())
    assert (current.run, current.accepted) == (CURRENT, "2026-12-03")
    assert (former.lines, former.defects) == ((FORMER_LINE,), ())
    assert (former.run, former.accepted, former.replaced) == (FORMER, "2026-11-30", "2026-12-03")


@pytest.mark.parametrize(
    "line",
    [
        f"- Baseline run: `{CURRENT}`, accepted by the owner on 3 December 2026.",
        f"- Baseline run: `{CURRENT}`, accepted by the owner on 2026-12-3.",
        f"- Baseline run: `{CURRENT}`, accepted by the owner on 2026-12-03",
        f"- Baseline run: `{CURRENT}`, accepted by the owner on 2026-12-03. More.",
        f"- Baseline run: {CURRENT}, accepted by the owner on 2026-12-03.",
        f"- Baseline run: `{CURRENT}`, accepted on 2026-12-03.",
        "- Baseline run: `<run id>`, accepted by the owner on 2026-12-03.",
        "- Baseline run: ``, accepted by the owner on 2026-12-03.",
    ],
    ids=[
        "day-in-words",
        "day-of-one-digit",
        "no-full-stop",
        "text-after-the-full-stop",
        "no-backticks",
        "other-words",
        "placeholder",
        "empty-identifier",
    ],
)
def test_a_baseline_line_of_another_form_is_named(line):
    read = baselines.baseline_line(project(line + "\n"))
    assert read.lines == (line,) and read.run is None
    assert len(read.defects) == 1 and "form" in read.defects[0]


@pytest.mark.parametrize(
    "line",
    [
        FORMER_LINE.replace("replaced on", "replaced"),
        FORMER_LINE.replace(", replaced on 2026-12-03.", "."),
        FORMER_LINE.replace("2026-12-03", "2026-12-3"),
        FORMER_LINE + " More.",
    ],
    ids=["no-word-on", "no-day-of-replacement", "day-of-one-digit", "text-after-the-full-stop"],
)
def test_a_former_line_of_another_form_is_named(line):
    read = baselines.former_line(project(line + "\n"))
    assert read.lines == (line,) and read.run is None
    assert len(read.defects) == 1 and "form" in read.defects[0]


def test_an_indented_line_is_no_line():
    assert baselines.baseline_line(project("  " + CURRENT_LINE + "\n")).lines == ()


def test_a_line_outside_the_list_under_decided_is_named():
    read = baselines.baseline_line(project(elsewhere="\n" + CURRENT_LINE + "\n"))
    assert len(read.defects) == 1 and "### Decided" in read.defects[0]
    assert read.run is None


def test_a_line_before_the_heading_decided_is_named():
    read = baselines.baseline_line("# Project\n\n" + CURRENT_LINE + "\n\n" + project())
    assert len(read.defects) == 1 and "### Decided" in read.defects[0]
    assert read.run is None


def test_two_lines_are_named():
    read = baselines.baseline_line(project(CURRENT_LINE + "\n" + CURRENT_LINE + "\n"))
    assert any("at most one" in defect for defect in read.defects)
    assert read.run is None


def test_the_two_labels_are_told_apart():
    assert baselines.baseline_line(AGREEING).lines == (CURRENT_LINE,)
    assert baselines.former_line(AGREEING).lines == (FORMER_LINE,)


# --- The agreement of the file and PROJECT.md ----------------------------------------------------


def test_the_file_and_the_two_lines_agree():
    assert baselines.differences_with_project(baselines.parse(text_of(TWO)), AGREEING) == []


@pytest.mark.parametrize(
    ("text", "words"),
    [
        (project(CURRENT_LINE + "\n" + FORMER_LINE + "\n"), "does not name the file"),
        (
            project(FORMER_LINE + "\n" + POINTER + "\n"),
            "no line that starts with `- Baseline run: `",
        ),
        (
            project(CURRENT_LINE + "\n" + POINTER + "\n"),
            "no line that starts with `- Former baseline",
        ),
        (
            project(
                CURRENT_LINE.replace("2026-12-03", "2026-12-04")
                + "\n"
                + FORMER_LINE
                + "\n"
                + POINTER
                + "\n"
            ),
            "names the baseline",
        ),
        (
            project(
                CURRENT_LINE.replace(CURRENT, "20261204T100000Z-other")
                + "\n"
                + FORMER_LINE
                + "\n"
                + POINTER
                + "\n"
            ),
            "names the baseline 20261204T100000Z-other",
        ),
        (
            project(
                CURRENT_LINE
                + "\n"
                + FORMER_LINE.replace("2026-11-30", "2026-11-29")
                + "\n"
                + POINTER
                + "\n"
            ),
            "names the former baseline",
        ),
        (
            project(CURRENT_LINE.removesuffix(".") + "\n" + FORMER_LINE + "\n" + POINTER + "\n"),
            "does not have the form",
        ),
    ],
    ids=[
        "no-pointer-to-the-file",
        "no-baseline-line",
        "no-former-line",
        "another-day-of-acceptance",
        "another-current-run",
        "another-former-day",
        "a-line-of-another-form",
    ],
)
def test_a_disagreement_is_named(text, words):
    found = baselines.differences_with_project(baselines.parse(text_of(TWO)), text)
    assert found and any(words in difference for difference in found), found


def test_a_pointer_to_the_file_outside_the_list_under_decided_does_not_count():
    text = project(CURRENT_LINE + "\n" + FORMER_LINE + "\n", elsewhere="\n" + POINTER + "\n")
    found = baselines.differences_with_project(baselines.parse(text_of(TWO)), text)
    assert found == [
        "PROJECT.md does not name the file evals/baseline.json in the list under `### Decided`"
    ]


def test_a_former_line_without_a_former_baseline_in_the_file_is_named():
    one = baselines.parse(text_of({"baselines": [entry(CURRENT, "2026-12-03", None)]}))
    found = baselines.differences_with_project(one, AGREEING)
    assert any("names no former baseline" in difference for difference in found), found
    alone = project(CURRENT_LINE + "\n" + POINTER + "\n")
    assert baselines.differences_with_project(one, alone) == []


# --- The command `baseline check` ----------------------------------------------------------------


def test_baseline_check_passes_on_the_repository(run_command, repository_root):
    """The repository's `evals/baseline.json` has its form, its runs are recorded, and
    `PROJECT.md` agrees with it. Changed by spec 013 (FR-009, approved by the owner on
    2026-12-15): the lines name the current and the former baseline of the file, since spec 013
    replaces the baseline; it was: `CURRENT` and `FORMER`, the baselines of 2026-12-03 and
    2026-11-30."""
    recorded = baselines.load(repository_root / "evals" / "baseline.json")
    assert recorded.former is not None
    result = run_command("python -m wixqa_rag baseline check")
    assert result.exit_code == 0, result.stdout + result.stderr
    assert result.lines == [
        f"baseline: {recorded.current.run}",
        f"former baseline: {recorded.former.run}",
        "baseline check: passed",
    ]


def test_baseline_check_names_a_run_missing_from_the_registry(run_command, tmp_path):
    result = run_command(f"python -m wixqa_rag baseline check --runs-dir {tmp_path}")
    assert result.exit_code == 1
    assert result.last_line == "baseline check: failed"
    assert any(CURRENT in difference for difference in result.differences)
    assert any(FORMER in difference for difference in result.differences)


@pytest.fixture
def root(tmp_path, repository_root):
    """A temporary repository root with `dataset.json`, a registry that holds the two runs,
    and the files of the test."""
    shutil.copy(repository_root / "dataset.json", tmp_path / "dataset.json")
    for run in (FORMER, CURRENT):
        (tmp_path / "evals" / "runs" / run).mkdir(parents=True)
        (tmp_path / "evals" / "runs" / run / "run.json").write_text("{}\n", encoding="utf-8")
    return tmp_path


def test_baseline_check_fails_when_project_md_disagrees(run_command, root):
    (root / "evals" / "baseline.json").write_text(text_of(TWO), encoding="utf-8")
    (root / "PROJECT.md").write_text(
        project(
            CURRENT_LINE.replace(CURRENT, "20261204T100000Z-other")
            + "\n"
            + FORMER_LINE
            + "\n"
            + POINTER
            + "\n"
        ),
        encoding="utf-8",
    )
    result = run_command("python -m wixqa_rag baseline check", cwd=root)
    assert result.exit_code == 1, result.stdout
    assert result.last_line == "baseline check: failed"
    assert any("20261204T100000Z-other" in difference for difference in result.differences)


def test_baseline_check_fails_on_a_file_that_breaks_a_rule(run_command, root):
    (root / "evals" / "baseline.json").write_text("not JSON\n", encoding="utf-8")
    (root / "PROJECT.md").write_text(AGREEING, encoding="utf-8")
    result = run_command("python -m wixqa_rag baseline check", cwd=root)
    assert (result.exit_code, result.last_line) == (1, "baseline check: failed")
    assert result.differences and "not JSON" in result.differences[0]


def test_baseline_check_passes_on_agreeing_files(run_command, root):
    (root / "evals" / "baseline.json").write_text(text_of(TWO), encoding="utf-8")
    (root / "PROJECT.md").write_text(AGREEING, encoding="utf-8")
    result = run_command("python -m wixqa_rag baseline check", cwd=root)
    assert (result.exit_code, result.last_line) == (0, "baseline check: passed"), result.stdout


def test_baseline_check_is_not_carried_out_without_the_file(run_command, root):
    (root / "PROJECT.md").write_text(AGREEING, encoding="utf-8")
    result = run_command("python -m wixqa_rag baseline check", cwd=root)
    assert (result.exit_code, result.last_line) == (2, "baseline check: not carried out")
    assert result.reasons and "evals/baseline.json cannot be read" in result.reasons[0]


def test_baseline_check_is_not_carried_out_without_the_registry(run_command, tmp_path):
    result = run_command(f"python -m wixqa_rag baseline check --runs-dir {tmp_path / 'none'}")
    assert (result.exit_code, result.last_line) == (2, "baseline check: not carried out")
    assert result.reasons and "is not a directory" in result.reasons[0]


def test_the_project_file_of_the_repository_has_the_two_headings(repository_root):
    """The readers rely on `PROJECT.md` having the heading `### Decided` once."""
    lines = (repository_root / "PROJECT.md").read_text(encoding="utf-8").split("\n")
    assert lines.count("### Decided") == 1 and lines.count("### Open") == 1
    assert lines.index("### Decided") < lines.index("### Open")

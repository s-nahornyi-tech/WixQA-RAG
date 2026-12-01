"""Acceptance test of check AC-006 (specs/008-exp-combination/spec.md, "Acceptance Checks").

    the commands of AC-001,

then two copies of the directory `data/runs/` made by the test, `data/runs-edited-a/` and
`data/runs-edited-b/`, never placed in `evals/runs/`; in the first, `run.json` of the run
`comb` names the run `base` as the `experiment_run` of the change of `retrieval.top_k`; in the
second, the change of `index` is taken out of `config.combination.changes` of that
`run.json`; nothing else is edited. Then

    python -m wixqa_rag run check --runs-dir data/runs-edited-a --sets-dir tests/data/sets
      --run "$(ls data/runs-edited-a | grep -- '-comb$')"

and the same for `data/runs-edited-b`, each typed on its own

→ each exits with 1 and prints `run check: failed`; the first prints a `difference:` line that
names the identifier of the run `base` and `retrieval.top_k` and states that it is not an
experiment run that measured that parameter; the second a `difference:` line that names
`index` and states that the config differs from the baseline in a parameter that the
combination entry does not name.

Covers US1, FR-007 and SC-002.

The copies are made with `shutil.copytree` and `run.json` is written again as the record
writes it (two spaces, a final line feed); the fixture `edited_runs` removes both copies
before and after the test. The first test reads the words of the spec; the second the lines
of contracts/cli.md, "The lines of difference 22": `<base> is not an experiment run that
measured retrieval.top_k from 3 to 4 on the baseline <base>` and `the config differs from the
baseline <base> in index, a parameter that the combination does not name`.

**Red until User Story 2**, as AC-001: the commands of AC-001 end at the run `comb`, which the
guard of spec 006 refuses until T027.

The test needs the store, carries the marker `store` and runs in the tier `checks`; the
records go to `data/runs/` of the checkout, which the fixture `made_runs` removes before and
after the test.
"""

import json
import shutil

import pytest
from _combination import AC_001

pytestmark = pytest.mark.store


def check_of(directory: str) -> str:
    return (
        f"python -m wixqa_rag run check --runs-dir data/{directory} --sets-dir tests/data/sets"
        f" --run \"$(ls data/{directory} | grep -- '-comb$')\""
    )


def edit(directory, run: str, change) -> None:
    file = directory / run / "run.json"
    document = json.loads(file.read_text(encoding="utf-8"))
    change(document)
    file.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def made_and_edited(run_command, made_runs, edited_runs):
    """The commands of AC-001, then the two edited copies; returns the identifiers of `base`
    and `comb` and the results of the two checks."""
    result = run_command(AC_001)
    assert result.exit_code == 0, (
        f"AC-006: the commands of AC-001 end with exit code 0; got {result.exit_code}. "
        f"Standard output:\n{result.stdout}\nStandard error:\n{result.stderr}"
    )
    base, comb = made_runs.run_named("base"), made_runs.run_named("comb")
    first, second = edited_runs
    assert first.name == "runs-edited-a" and second.name == "runs-edited-b"
    shutil.copytree(made_runs.directory, first)
    shutil.copytree(made_runs.directory, second)

    def top_k_measured_by_base(document):
        (change,) = [
            change
            for change in document["config"]["combination"]["changes"]
            if change["parameter"] == "retrieval.top_k"
        ]
        change["experiment_run"] = base

    def without_index(document):
        changes = document["config"]["combination"]["changes"]
        document["config"]["combination"]["changes"] = [
            change for change in changes if change["parameter"] != "index"
        ]
        assert len(document["config"]["combination"]["changes"]) == len(changes) - 1

    edit(first, comb, top_k_measured_by_base)
    edit(second, comb, without_index)
    return base, run_command(check_of("runs-edited-a")), run_command(check_of("runs-edited-b"))


def test_ac_006_an_edited_combination_entry_fails_its_check(
    run_command, made_runs, edited_runs, combination_indexes_absent
):
    """AC-006, in the words of the spec."""
    base, first, second = made_and_edited(run_command, made_runs, edited_runs)

    for result, name in ((first, "runs-edited-a"), (second, "runs-edited-b")):
        assert result.exit_code == 1, (
            f"AC-006: the check of {name} exits with 1; got {result.exit_code}. Standard "
            f"output:\n{result.stdout}\nStandard error:\n{result.stderr}"
        )
        assert result.last_line == "run check: failed", result.stdout

    of_top_k = [
        text
        for text in first.differences
        if base in text
        and "retrieval.top_k" in text
        and "is not an experiment run that measured" in text
    ]
    assert of_top_k, (
        f"AC-006: the first check prints a `difference:` line that names {base} and "
        f"retrieval.top_k and states that it is not an experiment run that measured that "
        f"parameter; got {first.differences}"
    )
    of_index = [
        text
        for text in second.differences
        if "index" in text
        and "differs from the baseline" in text
        and "a parameter that the combination does not name" in text
    ]
    assert of_index, (
        "AC-006: the second check prints a `difference:` line that names index and states that "
        "the config differs from the baseline in a parameter that the combination entry does "
        f"not name; got {second.differences}"
    )
    assert first.settings_printed == () and second.settings_printed == ()


def test_ac_006_the_differences_are_the_lines_of_the_contract(
    run_command, made_runs, edited_runs, combination_indexes_absent
):
    """contracts/cli.md, "The lines of difference 22": the two lines that the edited copies
    give, word for word."""
    base, first, second = made_and_edited(run_command, made_runs, edited_runs)
    assert (
        f"{base} is not an experiment run that measured retrieval.top_k from 3 to 4 on the "
        f"baseline {base}"
    ) in first.differences, first.differences
    assert (
        f"the config differs from the baseline {base} in index, a parameter that the "
        "combination does not name"
    ) in second.differences, second.differences

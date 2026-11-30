"""Acceptance test of check AC-003 (specs/007-exp-reranker/spec.md, "Acceptance Checks").

    the commands of AC-001, then a copy of the record of the second run into
    data/runs-edited/ in which the generation list of hxa-002 is hx-003, hx-001, hx-004 and
    the context and summary are left as they are, followed by
    python -m wixqa_rag run check --runs-dir data/runs-edited --sets-dir tests/data/sets
      --run "$(ls data/runs-edited | grep -- '-rerank$')"

→ exit code 1; a `difference:` line names `hxa-002` and states that its generation list is
not the first 3 of its reranked order; `run check: failed`. The copy is made by the test with
the record of AC-001 and is never placed in `evals/runs/`.

Covers US1 and FR-009.

The test types the commands of AC-001 as one line, then copies the three files of the second
record into `data/runs-edited/`, changes the one field `generation_list` of the entry of
`hxa-002` in `results.jsonl` by hand, writing every line as `run make` writes it, and types
the check. The other two files and every other field are copied byte for byte. The copy holds
the second record only, as the check says, so its baseline is not in `data/runs-edited/` and
the check may report that as well; the test asks for the difference of the reranked order.
The wording of the line is that of data-model.md, "Difference 21": `<question id>: the
generation list is not the first <k> of its reranked order`.

The test needs the store, carries the marker `store` and runs in the tier `checks`. The
records go to `data/runs/` and `data/runs-edited/` of the checkout, both under `data/`, which
Git ignores; the fixtures remove both before and after the test, and nothing is written under
`evals/`.
"""

import json
import shutil
from pathlib import Path

import pytest

pytestmark = pytest.mark.store

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
EDITED_RUNS = REPOSITORY_ROOT / "data" / "runs-edited"

BUILD = (
    "env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness"
    " --index harness --stand-in tests/data/stand-in"
)
MAKE_BASE = (
    "env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets"
    " --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name base"
)
MAKE_RERANK = (
    "env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness-rerank.json --data-dir tests/data/harness --sets-dir"
    " tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs"
    " --name rerank --baseline \"$(ls data/runs | grep -- '-base$')\""
)
COMMANDS_OF_AC_001 = f"{BUILD} && {MAKE_BASE} && {MAKE_RERANK}"
CHECK = (
    "python -m wixqa_rag run check --runs-dir data/runs-edited --sets-dir tests/data/sets"
    " --run \"$(ls data/runs-edited | grep -- '-rerank$')\""
)
EDITED_LIST = ["hx-003", "hx-001", "hx-004"]
DIFFERENCE = "hxa-002: the generation list is not the first 3 of its reranked order"


@pytest.fixture
def edited_runs():
    """`data/runs-edited` of the checkout, absent before the test and removed after it.
    Nothing outside it is touched: never `evals/`."""
    assert REPOSITORY_ROOT / "data" in EDITED_RUNS.parents
    shutil.rmtree(EDITED_RUNS, ignore_errors=True)
    yield EDITED_RUNS
    shutil.rmtree(EDITED_RUNS, ignore_errors=True)


def copy_with_the_edited_list(made_runs, edited: Path) -> str:
    """Copy the record of the second run of AC-001 into `edited`, with the generation list of
    `hxa-002` changed to the first three of the search, and return its identifier."""
    run = made_runs.run_named("rerank")
    source, target = made_runs.directory / run, edited / run
    assert "evals" not in target.parts, "the copy is never placed under evals/"
    target.mkdir(parents=True)
    for name in ("run.json", "summary.json"):
        shutil.copyfile(source / name, target / name)
    lines = (source / "results.jsonl").read_text(encoding="utf-8").split("\n")
    changed = []
    for line in lines:
        if not line:
            changed.append(line)
            continue
        entry = json.loads(line)
        if entry["question_id"] == "hxa-002":
            assert entry["generation_list"] == ["hx-002", "hx-001", "hx-003"], (
                "AC-001 gave hxa-002 the generation list of the table"
            )
            entry["generation_list"] = EDITED_LIST
            line = json.dumps(entry, ensure_ascii=False)
        changed.append(line)
    (target / "results.jsonl").write_text("\n".join(changed), encoding="utf-8")
    return run


def test_ac_003_a_generation_list_that_is_not_the_first_k_of_the_reranked_order_fails(
    run_command, made_runs, edited_runs
):
    """AC-003: the check of the edited copy ends with exit code 1, a `difference:` line that
    names `hxa-002` and its reranked order, and `run check: failed`."""
    made = run_command(COMMANDS_OF_AC_001)
    assert made.exit_code == 0, (
        f"AC-003: the commands of AC-001 end with exit code 0; got {made.exit_code}. Standard "
        f"output:\n{made.stdout}\nStandard error:\n{made.stderr}"
    )
    run = copy_with_the_edited_list(made_runs, edited_runs)

    result = run_command(CHECK)
    assert result.exit_code == 1, (
        f"AC-003: exit code 1 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    naming = [
        text
        for text in result.differences
        if "hxa-002" in text and "first 3" in text and "reranked order" in text
    ]
    assert naming, (
        "AC-003: a `difference:` line names hxa-002 and states that its generation list is not "
        f"the first 3 of its reranked order; got {result.differences}"
    )
    assert result.last_line == "run check: failed"
    assert f"run: {run}" in result.lines


def test_ac_003_the_difference_has_the_wording_of_the_data_model(
    run_command, made_runs, edited_runs
):
    """data-model.md, "Difference 21": "Each is reported with the question: `<question id>:
    the generation list is not the first <k> of its reranked order`". No other question is
    named for its order, since only `hxa-002` was edited; the record of AC-001 itself passes
    its check, so the difference comes from the edit."""
    made = run_command(COMMANDS_OF_AC_001)
    assert made.exit_code == 0, made.stdout + made.stderr
    run = copy_with_the_edited_list(made_runs, edited_runs)

    result = run_command(CHECK)
    assert result.exit_code == 1, result.stdout + result.stderr
    assert DIFFERENCE in result.differences, (
        f"data-model.md: the line `difference: {DIFFERENCE}`; got {result.differences}"
    )
    assert not [
        text
        for text in result.differences
        if "reranked order" in text and not text.startswith("hxa-002:")
    ], f"only hxa-002 is named for its reranked order; got {result.differences}"

    unedited = run_command(
        f"python -m wixqa_rag run check --runs-dir data/runs --sets-dir tests/data/sets --run {run}"
    )
    assert unedited.exit_code == 0 and unedited.last_line == "run check: passed", (
        f"the record of AC-001 passes its check before the edit; got {unedited.lines}"
    )

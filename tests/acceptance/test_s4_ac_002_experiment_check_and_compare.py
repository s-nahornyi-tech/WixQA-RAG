"""Acceptance test of check AC-002 (specs/004-exp-more-passages/spec.md, "Acceptance Checks").

    the commands of AC-001,
    && python -m wixqa_rag run check --runs-dir data/runs --sets-dir tests/data/sets
      --run "$(ls data/runs | grep -- '-k4$')"
    && python -m wixqa_rag run compare --runs-dir data/runs --sets-dir tests/data/sets
      --first "$(ls data/runs | grep -- '-base$')" --second "$(ls data/runs | grep -- '-k4$')"

(one line)

→ exit code 0; the check prints `baseline: ` with the identifier of the first run and
`run check: passed`; the comparison prints `compared: 7`, `left out: 1` followed by
`  hxa-005`, `gained: 1` followed by `  hxa-002`, `lost: 0` and `run compare: done`.

Covers US1, FR-002, FR-014 and SC-001.

The numbers, by hand (spec.md, the table of the eight questions; computed from the stand-in
vectors in tests/unit/test_exp_k4_example_data.py): `hxa-005` has no list in either run, as
its embedding fails, and is left out; of the seven others only `hxa-002` changes its
`all_found`, from 0 at k = 3 to 1 at k = 4, as its fourth passage is its gold article
`hx-002`; no question goes from 1 to 0.

The test needs the store, carries the marker `store` and runs in the tier `checks`; the
records go to `data/runs/` of the checkout, which the fixture `made_runs` removes before and
after the test.
"""

import pytest

pytestmark = pytest.mark.store

BUILD = (
    "env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness"
    " --index harness --stand-in tests/data/stand-in"
)
MAKE_BASE = (
    "env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets"
    " --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name base"
)
MAKE_K4 = (
    "env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness-k4.json --data-dir tests/data/harness --sets-dir"
    " tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs"
    " --name k4 --baseline \"$(ls data/runs | grep -- '-base$')\""
)
CHECK = (
    "python -m wixqa_rag run check --runs-dir data/runs --sets-dir tests/data/sets"
    " --run \"$(ls data/runs | grep -- '-k4$')\""
)
COMPARE = (
    "python -m wixqa_rag run compare --runs-dir data/runs --sets-dir tests/data/sets"
    " --first \"$(ls data/runs | grep -- '-base$')\" --second \"$(ls data/runs | grep -- '-k4$')\""
)
COMMAND = f"{BUILD} && {MAKE_BASE} && {MAKE_K4} && {CHECK} && {COMPARE}"


def listed_after(lines: list[str], line: str) -> list[str]:
    """The identifiers listed under a line, each on a line of its own that starts with two
    spaces (spec 2's contracts/cli.md, "`run compare`")."""
    start = lines.index(line) + 1
    listed = []
    for found in lines[start:]:
        if not found.startswith("  "):
            break
        listed.append(found[2:])
    return listed


def test_ac_002_the_experiment_run_passes_its_check_and_its_comparison_is_known(
    run_command, made_runs
):
    """AC-002: the record of the experiment run passes its check, which names the baseline;
    the comparison of the two runs gives 7 compared, 1 left out (`hxa-005`), 1 gained
    (`hxa-002`), 0 lost."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-002: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    blocks = result.blocks()
    assert len(blocks) == 5, (
        f"AC-002: a build, two runs, a check and a comparison, each with its verdict line; "
        f"got {blocks}"
    )
    first = made_runs.run_named("base")
    check, comparison = blocks[3], blocks[4]

    assert f"baseline: {first}" in check, (
        f"AC-002: the check prints `baseline: {first}`; it printed {check}"
    )
    assert check[-1] == "run check: passed", f"AC-002: the check passes; it printed {check}"

    for line in ("compared: 7", "left out: 1", "gained: 1", "lost: 0", "run compare: done"):
        assert line in comparison, (
            f"AC-002: the comparison prints `{line}`; it printed {comparison}"
        )
    assert comparison[-1] == "run compare: done"
    assert listed_after(comparison, "left out: 1") == ["hxa-005"], (
        "AC-002: `left out: 1` is followed by `  hxa-005` and no other question"
    )
    assert listed_after(comparison, "gained: 1") == ["hxa-002"], (
        "AC-002: `gained: 1` is followed by `  hxa-002` and no other question"
    )
    assert listed_after(comparison, "lost: 0") == [], "AC-002: no question is lost"

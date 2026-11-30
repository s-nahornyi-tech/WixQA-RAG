"""Acceptance test of check AC-004 (specs/006-exp-hybrid-search/spec.md, "Acceptance Checks").

    the first two commands of AC-001,
    && { env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      tests/data/configs/harness-method-dense.json --data-dir tests/data/harness --sets-dir
      tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs
      --name written-dense; test $? -eq 2; }
    && { env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      tests/data/configs/harness-method-unknown.json --data-dir tests/data/harness --sets-dir
      tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs
      --name unknown; test $? -eq 2; }

(one line)

→ exit code 0; the first refused command prints the line `reason: retrieval.method: dense is
the method of a config without this setting; write no setting for it`, the second the line
`reason: retrieval.method: "hybrid-rrf-v2" is not a method; the one method that is written is
hybrid-rrf-v1`; each then prints `run make: refused` and no line that starts with `status,`;
`data/runs/` holds exactly one directory. Before this feature both configs are refused too,
for a field that a config does not have, with other reason lines, so the check fails then.

Covers US1, FR-001 and SC-003. The check as amended on 2026-11-30 (spec.md, "Clarifications";
the check as first written passed before the feature, as the testing agent reported).

That each refused run ends with exit code 2 is part of the command: `test $? -eq 2`. The
second test reads the two refusals against data-model.md, "The setting `retrieval.method`":
"A refusal is a config that is not sound (spec 3, step 4): `run make: refused`, exit code 2,
nothing retrieved, nothing written", with the reasons of its table. A config that is not
sound is refused at steps 3 and 4 of spec 3, before any result line, so each refusal is the
reason line followed by the verdict; this is spec 3's behaviour for every config that is not
sound, unchanged.

The two configs are refused whether or not the owner's *N* is set, so this test turns green
with the implementation of User Story 1 (tasks.md, T026), before *N*.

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
MAKE_DENSE = (
    "env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets"
    " --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name dense"
)
MAKE_WRITTEN_DENSE = (
    "env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness-method-dense.json --data-dir tests/data/harness --sets-dir"
    " tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs"
    " --name written-dense"
)
MAKE_UNKNOWN = (
    "env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness-method-unknown.json --data-dir tests/data/harness --sets-dir"
    " tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs"
    " --name unknown"
)
COMMAND = (
    f"{BUILD} && {MAKE_DENSE}"
    f" && {{ {MAKE_WRITTEN_DENSE}; test $? -eq 2; }}"
    f" && {{ {MAKE_UNKNOWN}; test $? -eq 2; }}"
)

# data-model.md, "The setting `retrieval.method`", the reasons of its table.
DENSE_REASON = (
    "retrieval.method: dense is the method of a config without this setting; "
    "write no setting for it"
)
UNKNOWN_REASON = (
    'retrieval.method: "hybrid-rrf-v2" is not a method; '
    "the one method that is written is hybrid-rrf-v1"
)


def the_refusals(result) -> tuple[list[str], list[str]]:
    blocks = result.blocks()
    assert len(blocks) == 4, (
        f"AC-004: a build, a run and two refused runs, each with its verdict line; got {blocks}."
        f" Standard error:\n{result.stderr}"
    )
    return blocks[2], blocks[3]


def test_ac_004_a_written_dense_and_an_unknown_method_are_refused(run_command, made_runs):
    """AC-004: each refusal prints its reason line, `run make: refused` and no status line;
    `data/runs/` holds the dense run alone."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-004: exit code 0 expected, got {result.exit_code}: each refused run ends with exit "
        f"code 2. Standard output:\n{result.stdout}\nStandard error:\n{result.stderr}"
    )
    for lines, reason in zip(the_refusals(result), (DENSE_REASON, UNKNOWN_REASON), strict=True):
        assert f"reason: {reason}" in lines, (
            f"AC-004: the refused command prints the line `reason: {reason}`; got {lines}"
        )
        assert lines[-1] == "run make: refused"
        assert not [line for line in lines if line.startswith("status,")], (
            f"AC-004: no line starts with `status,`; got {lines}"
        )
    assert len(made_runs.run_ids()) == 1, (
        f"AC-004: `data/runs/` holds exactly one directory; it holds {made_runs.run_ids()}"
    )
    assert made_runs.run_ids() == [made_runs.run_named("dense")]
    assert result.settings_printed == ()


def test_ac_004_the_refusals_are_those_of_the_data_model(run_command, made_runs):
    """data-model.md, "The setting `retrieval.method`": the reason line is the only line
    before the verdict; a config that is not sound is refused before anything is retrieved,
    so no line of the store, the audit or a bound comes before the reason."""
    result = run_command(COMMAND)
    assert result.exit_code == 0, result.stdout + result.stderr
    written_dense, unknown = the_refusals(result)

    assert written_dense == [f"reason: {DENSE_REASON}", "run make: refused"], written_dense
    assert unknown == [f"reason: {UNKNOWN_REASON}", "run make: refused"], unknown

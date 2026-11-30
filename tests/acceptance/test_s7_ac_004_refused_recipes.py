"""Acceptance test of check AC-004 (specs/007-exp-reranker/spec.md, "Acceptance Checks").

    the first two commands of AC-001,
    && { env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      tests/data/configs/harness-rerank-unknown.json --data-dir tests/data/harness --sets-dir
      tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs
      --name unknown; test $? -eq 2; }
    && { env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      tests/data/configs/harness-rerank-n2.json --data-dir tests/data/harness --sets-dir
      tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs
      --name n2; test $? -eq 2; }
    && { env -u OPENAI_API_KEY python -m wixqa_rag run make --config
      tests/data/configs/harness-rerank-k4.json --data-dir tests/data/harness --sets-dir
      tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs
      --name two --baseline "$(ls data/runs | grep -- '-base$')"; test $? -eq 2; }

(one line)

→ exit code 0; the first refused command prints a `reason:` line that names
`reranking.enabled` and `no-such-recipe`; the second a `reason:` line that names
`reranking.enabled` and states that its 2 candidates are fewer than k = 3; the third a
`reason:` line that names `reranking.enabled` and `retrieval.top_k`; each prints `run make:
refused` and no line that starts with `status,`; `data/runs/` holds exactly one directory.

Covers US1, FR-001, FR-002, FR-004 and SC-002.

That each refused run ends with exit code 2 is part of the command: `test $? -eq 2`. The
second test reads the output against data-model.md, "The steps before a run", step 4b, and
contracts/cli.md, "A refusal at step 4b": the first two refusals come right after the line
`stand-ins:`, before the question set is read, with the reasons in the wording of the table;
the third is the refusal of spec 4's step 10a, row g, after `audit outcome:`; none prints a
line `reranking:` or a bound.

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
MAKE_UNKNOWN = (
    "env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness-rerank-unknown.json --data-dir tests/data/harness --sets-dir"
    " tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs"
    " --name unknown"
)
MAKE_N2 = (
    "env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness-rerank-n2.json --data-dir tests/data/harness --sets-dir"
    " tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs"
    " --name n2"
)
MAKE_TWO = (
    "env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness-rerank-k4.json --data-dir tests/data/harness --sets-dir"
    " tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs"
    " --name two --baseline \"$(ls data/runs | grep -- '-base$')\""
)
COMMAND = (
    f"{BUILD} && {MAKE_BASE}"
    f" && {{ {MAKE_UNKNOWN}; test $? -eq 2; }}"
    f" && {{ {MAKE_N2}; test $? -eq 2; }}"
    f" && {{ {MAKE_TWO}; test $? -eq 2; }}"
)

# contracts/cli.md, "A refusal at step 4b", by the text before the value.
LINES_OF_A_REFUSAL_AT_4B = ["run", "config", "stand-ins", "reason", "run make"]
# Spec 4's contracts/cli.md, "A refusal, the command of AC-003": step 10a, after the audit.
LINES_OF_A_REFUSAL_AT_10A = [
    "run",
    "config",
    "stand-ins",
    "question set",
    "questions",
    "index",
    "audit outcome",
    "reason",
    "run make",
]


def the_refusals(result) -> tuple[list[str], list[str], list[str]]:
    blocks = result.blocks()
    assert len(blocks) == 5, (
        "AC-004: a build, a run and three refused runs, each with its verdict line; got "
        f"{blocks}. Standard error:\n{result.stderr}"
    )
    return blocks[2], blocks[3], blocks[4]


def reasons_of(lines: list[str]) -> list[str]:
    return [line[len("reason: ") :] for line in lines if line.startswith("reason: ")]


def test_ac_004_an_unknown_recipe_too_few_candidates_and_a_second_change_are_refused(
    run_command, made_runs
):
    """AC-004: each of the three runs is refused with its reason, prints no status line, and
    the runs directory keeps the baseline alone."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-004: exit code 0 expected, got {result.exit_code}: each refused run ends with exit "
        f"code 2. Standard output:\n{result.stdout}\nStandard error:\n{result.stderr}"
    )
    unknown, n2, two = the_refusals(result)

    assert [
        reason
        for reason in reasons_of(unknown)
        if "reranking.enabled" in reason and "no-such-recipe" in reason
    ], f"AC-004: a `reason:` line names reranking.enabled and no-such-recipe; got {unknown}"
    assert [
        reason
        for reason in reasons_of(n2)
        if "reranking.enabled" in reason
        and "2 candidates" in reason
        and "fewer than k = 3" in reason
    ], (
        "AC-004: a `reason:` line names reranking.enabled and states that its 2 candidates "
        f"are fewer than k = 3; got {n2}"
    )
    assert [
        reason
        for reason in reasons_of(two)
        if "reranking.enabled" in reason and "retrieval.top_k" in reason
    ], f"AC-004: a `reason:` line names reranking.enabled and retrieval.top_k; got {two}"

    for lines in (unknown, n2, two):
        assert lines[-1] == "run make: refused", f"AC-004: `run make: refused`; got {lines}"
        assert not [line for line in lines if line.startswith("status,")], (
            f"AC-004: no line starts with `status,`; got {lines}"
        )
    assert len(made_runs.run_ids()) == 1, (
        f"AC-004: `data/runs/` holds exactly one directory; it holds {made_runs.run_ids()}"
    )
    assert made_runs.run_ids() == [made_runs.run_named("base")]


def test_ac_004_the_refusals_are_those_of_the_contracts(run_command, made_runs):
    """data-model.md, step 4b: `the config <FILE> has a reranking.enabled that names no
    reranking recipe: <name>` and `the config <FILE> has a reranking.enabled whose recipe
    <name> has <N> candidates, fewer than k = <k>`, right after `stand-ins:`; spec 4's
    data-model.md, step 10a, row g, for the third; no line `reranking:` and no bound."""
    result = run_command(COMMAND)
    assert result.exit_code == 0, result.stdout + result.stderr
    unknown, n2, two = the_refusals(result)
    base = made_runs.run_named("base")

    assert [line.split(": ", 1)[0] for line in unknown] == LINES_OF_A_REFUSAL_AT_4B, (
        f"contracts/cli.md, the refusal at step 4b; got {unknown}"
    )
    assert unknown[1] == "config: harness-rerank-unknown"
    assert unknown[2] == "stand-ins: tests/data/stand-in"
    assert unknown[3] == (
        "reason: the config tests/data/configs/harness-rerank-unknown.json has a "
        "reranking.enabled that names no reranking recipe: no-such-recipe"
    )

    assert [line.split(": ", 1)[0] for line in n2] == LINES_OF_A_REFUSAL_AT_4B, (
        f"data-model.md, step 4b; got {n2}"
    )
    assert n2[1] == "config: harness-rerank-n2"
    assert n2[3] == (
        "reason: the config tests/data/configs/harness-rerank-n2.json has a reranking.enabled "
        "whose recipe stand-in-rerank-n2 has 2 candidates, fewer than k = 3"
    )

    assert [line.split(": ", 1)[0] for line in two] == LINES_OF_A_REFUSAL_AT_10A, (
        f"spec 4's step 10a, after the audit; got {two}"
    )
    assert two[1] == "config: harness-rerank-k4"
    assert two[7] == (
        f"reason: the config differs from the baseline {base} in 2 parameters: "
        "reranking.enabled, retrieval.top_k; an experiment run differs in exactly one"
    )
    for lines in (unknown, n2, two):
        assert not [line for line in lines if line.startswith(("reranking:", "bound of"))]

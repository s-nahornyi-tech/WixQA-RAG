"""Acceptance test of check AC-005 (specs/008-exp-combination/spec.md, "Acceptance Checks").

    BUILD && MAKE --config tests/data/configs/harness.json --name base
    && { MAKE --config tests/data/configs/harness-combination.json --name early
         --baseline ID(base); test $? -eq 2; }
    && MAKE --config tests/data/configs/harness-k4.json --name k4 --baseline ID(base)
    && MAKE --config tests/data/configs/harness-titled.json --name titled --baseline ID(base)
    && MAKE --config tests/data/configs/harness-hybrid.json --name hybrid --baseline ID(base)
    && MAKE --config tests/data/configs/harness-rerank.json --name rerank --baseline ID(base)
    && { MAKE --config tests/data/configs/harness-combination-unmeasured.json --name unmeasured
         --baseline ID(base); test $? -eq 2; }
    && MAKE --config tests/data/configs/harness-k4.json --name k4b --baseline ID(base)
    && { MAKE --config tests/data/configs/harness-combination.json --name twice
         --baseline ID(base); test $? -eq 2; }

(one line; the shorthands written out word for word in tests/acceptance/_combination.py)

→ exit code 0; the refused run `early` prints exactly one `reason:` line, `reason: the config
differs from the baseline <base> in 4 parameters: index, reranking.enabled,
retrieval.method, retrieval.top_k; an experiment run differs in exactly one`, `<base>` being
the identifier of the run `base`; the refused run `unmeasured` prints that line with `5
parameters: generation.max_output_tokens, index, reranking.enabled, retrieval.method,
retrieval.top_k`, and one further `reason:` line, which names `generation.max_output_tokens`
and states that no experiment run on the baseline measured it with these values; the refused
run `twice` prints a `reason:` line that names `retrieval.top_k` and the identifiers of the
runs `k4` and `k4b` and states that more than one experiment run measured it; each refused
run prints `run make: refused` and no line that starts with `status,` or `combination:`;
`data/runs/` holds exactly six directories: those of `base`, `k4`, `titled`, `hybrid`,
`rerank` and `k4b`.

Covers US1, FR-003, FR-004 and SC-002.

The first test reads the words of the spec; the second the words of contracts/cli.md, "The
refusals of AC-005", which fixes each line and the order of the lines: spec 004's line of
row g first, then one line per parameter without exactly one measuring run, then `run make:
refused`; a refused run prints no line `status,`, `baseline:`, `combination:` or `changed
parameter:`. A refused run prints the lines of the steps before step 10a, as every run does,
and those lines end with the verdict, so the block of a refused run is read from its first
`reason:` line.

The identifiers of the runs that were made are read from `data/runs/` after the command; a
refused run leaves none.

The test needs the store, carries the marker `store` and runs in the tier `checks`; the
records go to `data/runs/` of the checkout, which the fixture `made_runs` removes before and
after the test.
"""

import pytest
from _combination import BUILD, make

pytestmark = pytest.mark.store


def refused(config_name: str, name: str) -> str:
    return f"{{ {make(config_name, name, 'base')}; test $? -eq 2; }}"


COMMAND = " && ".join(
    [
        BUILD,
        make("harness", "base"),
        refused("harness-combination", "early"),
        make("harness-k4", "k4", "base"),
        make("harness-titled", "titled", "base"),
        make("harness-hybrid", "hybrid", "base"),
        make("harness-rerank", "rerank", "base"),
        refused("harness-combination-unmeasured", "unmeasured"),
        make("harness-k4", "k4b", "base"),
        refused("harness-combination", "twice"),
    ]
)
# The order of the commands; each prints one block that ends with its verdict line.
ORDER = (
    "build",
    "build-titled",
    "base",
    "early",
    "k4",
    "titled",
    "hybrid",
    "rerank",
    "unmeasured",
    "k4b",
    "twice",
)
MADE = ("base", "k4", "titled", "hybrid", "rerank", "k4b")
FOUR = "index, reranking.enabled, retrieval.method, retrieval.top_k"


def row_g(base: str, count: int, paths: str) -> str:
    return (
        f"the config differs from the baseline {base} in {count} parameters: {paths}; "
        "an experiment run differs in exactly one"
    )


def the_blocks(result, made_runs):
    blocks = result.blocks()
    assert len(blocks) == len(ORDER), (
        f"AC-005: two builds, six runs and three refused runs, each with its verdict line; got "
        f"{len(blocks)} blocks: {blocks}. Standard error:\n{result.stderr}"
    )
    runs = {name: made_runs.run_named(name) for name in MADE}
    return dict(zip(ORDER, blocks, strict=True)), runs


def from_the_reasons(block: list[str]) -> list[str]:
    """The lines of a refused run from its first `reason:` line on."""
    first = [at for at, line in enumerate(block) if line.startswith("reason: ")]
    assert first, f"a refused run prints a `reason:` line; got {block}"
    return block[first[0] :]


def test_ac_005_each_wrong_combination_is_refused_with_its_reasons(
    run_command, made_runs, combination_indexes_absent
):
    """AC-005, in the words of the spec."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-005: exit code 0 expected: each refused run ends with exit code 2. Got "
        f"{result.exit_code}. Standard output:\n{result.stdout}\nStandard error:\n{result.stderr}"
    )
    assert made_runs.run_ids() == sorted(made_runs.run_named(name) for name in MADE), (
        f"AC-005: `data/runs/` holds exactly the six runs {MADE}; it holds {made_runs.run_ids()}"
    )
    blocks, runs = the_blocks(result, made_runs)
    base = runs["base"]

    early = [line for line in blocks["early"] if line.startswith("reason: ")]
    assert early == [f"reason: {row_g(base, 4, FOUR)}"], (
        f"AC-005: the run `early` prints exactly one `reason:` line, spec 004's; got "
        f"{blocks['early']}"
    )

    unmeasured = [line for line in blocks["unmeasured"] if line.startswith("reason: ")]
    assert len(unmeasured) == 2, (
        f"AC-005: the run `unmeasured` prints two `reason:` lines; got {blocks['unmeasured']}"
    )
    assert unmeasured[0] == f"reason: {row_g(base, 5, 'generation.max_output_tokens, ' + FOUR)}"
    further = unmeasured[1]
    assert "generation.max_output_tokens" in further, (
        f"AC-005: the further line names generation.max_output_tokens; got {further}"
    )
    assert "no experiment run on the baseline" in further and "measured" in further, (
        f"AC-005: the further line states that no experiment run on the baseline measured it "
        f"with these values; got {further}"
    )
    assert "these values" in further

    twice = [line for line in blocks["twice"] if line.startswith("reason: ")]
    named = [
        line
        for line in twice
        if "retrieval.top_k" in line
        and runs["k4"] in line
        and runs["k4b"] in line
        and "more than one experiment run" in line
    ]
    assert len(named) == 1, (
        "AC-005: the run `twice` prints a `reason:` line that names retrieval.top_k and the "
        f"runs {runs['k4']} and {runs['k4b']} and states that more than one experiment run "
        f"measured it; got {blocks['twice']}"
    )

    for name in ("early", "unmeasured", "twice"):
        block = blocks[name]
        assert block[-1] == "run make: refused", f"AC-005: {name} is refused; got {block}"
        assert not [
            line for line in block if line.startswith("status,") or line.startswith("combination:")
        ], f"AC-005: the refused run {name} prints no line `status,` or `combination:`; {block}"
    assert result.settings_printed == ()


def test_ac_005_the_refusals_are_the_lines_of_the_contract(
    run_command, made_runs, combination_indexes_absent
):
    """contracts/cli.md, "The refusals of AC-005": the lines of each refused run from its
    first reason on, word for word, and no line `baseline:` or `changed parameter:`."""
    result = run_command(COMMAND)
    assert result.exit_code == 0, result.stdout + result.stderr
    blocks, runs = the_blocks(result, made_runs)
    base = runs["base"]

    assert from_the_reasons(blocks["early"]) == [
        f"reason: {row_g(base, 4, FOUR)}",
        "run make: refused",
    ]
    assert from_the_reasons(blocks["unmeasured"]) == [
        f"reason: {row_g(base, 5, 'generation.max_output_tokens, ' + FOUR)}",
        f"reason: no experiment run on the baseline {base} measured "
        "generation.max_output_tokens with these values: 300 -> 200",
        "run make: refused",
    ]
    k4, k4b = sorted([runs["k4"], runs["k4b"]])
    assert from_the_reasons(blocks["twice"]) == [
        f"reason: {row_g(base, 4, FOUR)}",
        f"reason: more than one experiment run on the baseline {base} measured "
        f"retrieval.top_k with these values: 3 -> 4; the runs are {k4}, {k4b}",
        "run make: refused",
    ]
    for name in ("early", "unmeasured", "twice"):
        assert not [
            line
            for line in blocks[name]
            if line.split(": ", 1)[0] in ("baseline", "combination", "changed parameter")
            or line.startswith("status,")
        ], f"contracts/cli.md: {name} prints none of these lines; got {blocks[name]}"

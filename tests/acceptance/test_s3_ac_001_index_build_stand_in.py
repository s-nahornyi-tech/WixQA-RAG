"""Acceptance test of check AC-001 (specs/003-end-to-end-skeleton/spec.md, "Acceptance
Checks").

    env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness
      --index harness --stand-in tests/data/stand-in
    && env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness
      --index harness --stand-in tests/data/stand-in

(one line)

→ exit code 0; the output contains `articles: 6`; the second build prints
`index: harness (already complete)` and `tokens embedded: 0`.

Covers US1, FR-025 and SC-007.

The embedding stand-in of `tests/data/stand-in` gives each of the six passages of
`tests/data/harness` its prescribed vector and reports 50 tokens for it (spec.md, "The example
data"). The command line itself removes the provider key from the environment: with stand-ins
a build reads no key and spends nothing. The test needs the store, carries the marker `store`
and runs in the tier `checks` on GitHub Actions; the build record goes to
`data/indexes/harness/` of the checkout, which Git ignores.

The first test types the check as it stands: it holds whether or not an earlier test of the
same run has already built `harness`, because both outputs of a build contain `articles: 6`
(spec 1's contracts/cli.md, "`index build`"). The second test makes the index absent first
and reads the lines of the first build that contracts/cli.md of this feature gives.
"""

import pytest

pytestmark = pytest.mark.store

BUILD = (
    "env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness"
    " --index harness --stand-in tests/data/stand-in"
)
COMMAND = f"{BUILD} && {BUILD}"

# contracts/cli.md, "`index build`: the option `--stand-in`": "Output of the first build of
# AC-001". Six passages of 50 tokens at 1.00 US dollar per million tokens.
FIRST_BUILD = [
    "index: harness",
    "dataset: harness",
    "revision: none",
    "embedding model: stand-in-embedding",
    "splitting rule: line-pack-v1 (max_chars=2000)",
    "articles: 6",
    "passages: 6",
    "articles without passages: 0",
    "tokens embedded: 300",
    "cost_usd: 0.00030000",
    "build record: data/indexes/harness/build.json",
    "index build: done",
]

# Spec 1's contracts/cli.md, "`index build`": "Output when the index is already complete".
SECOND_BUILD = [
    "index: harness (already complete)",
    "articles: 6",
    "passages: 6",
    "tokens embedded: 0",
    "build record: data/indexes/harness/build.json",
    "index build: done",
]


def test_ac_001_an_index_is_built_with_the_stand_in_and_a_second_build_embeds_nothing(
    run_command,
):
    """AC-001: with the stand-in in place of the embedding provider, and without a provider
    key, the index `harness` is built from the six example articles; building again reports
    the existing index and embeds nothing."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-001: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    blocks = result.blocks()
    assert len(blocks) == 2, f"AC-001: two builds, each with its verdict line; got {blocks}"
    first, second = blocks

    assert "articles: 6" in first, f"AC-001: the output contains `articles: 6`; got {first}"
    assert first[-1] == "index build: done"
    assert "index: harness (already complete)" in second, (
        f"AC-001: the second build prints `index: harness (already complete)`; got {second}"
    )
    assert "tokens embedded: 0" in second, (
        f"AC-001: the second build prints `tokens embedded: 0`; got {second}"
    )
    assert second[-1] == "index build: done"
    assert result.settings_printed == (), "SC-007: no value of a setting is printed"


def test_ac_001_the_first_build_prints_the_lines_of_the_contract(harness_index_absent, run_command):
    """contracts/cli.md, "`index build`: the option `--stand-in`": the first build names the
    stand-in's model, embeds the 300 tokens that the stand-in reports for the six passages and
    prices them at the stand-in's price; the second build prints the lines of an index that is
    already complete."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-001: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    assert result.blocks() == [FIRST_BUILD, SECOND_BUILD]

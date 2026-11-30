"""Acceptance test of check AC-002 (specs/005-exp-title-in-passage/spec.md, "Acceptance Checks").

    { env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/titled
      --index titled-x --splitting no-such-rule --stand-in tests/data/stand-in; test $? -eq 2; }
    && env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/titled
      --index titled-a --stand-in tests/data/stand-in
    && { env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/titled
      --index titled-a --splitting title-line-pack-v1 --stand-in tests/data/stand-in;
      test $? -eq 2; }

(one line)

→ exit code 0; the first command prints a `reason:` line that names `no-such-rule` and
`index build: not carried out`, and no line that starts with `tokens embedded:`, and
`data/indexes/titled-x/` does not exist; the last command prints `reason: index titled-a
exists with other settings` and `index build: refused`.

Covers US1 and FR-004.

The test reads contracts/cli.md, "`index build --splitting RULE`", for the first command too:
the `reason:` line "names the value given and the two rules", and nothing is embedded or
recorded, so the store holds no schema of `titled-x` either.

The test needs the store, carries the marker `store` and runs in the tier `checks`. The
fixture `titled_indexes_absent` removes the indexes `titled-a`, `titled-b` and `titled-x` and
their build records under `data/indexes/`, which Git ignores, before and after the test.

What fails before spec 5 is implemented: `index build` has no option `--splitting`. The first
and the last command then both end as wrong arguments with exit code 2, so the command line
ends with exit code 0, but the reason of the first names no rule and the last is not refused
for other settings.
"""

import os

import pytest

pytestmark = pytest.mark.store

COMMAND = (
    "{ env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/titled"
    " --index titled-x --splitting no-such-rule --stand-in tests/data/stand-in; test $? -eq 2; }"
    " && env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/titled"
    " --index titled-a --stand-in tests/data/stand-in"
    " && { env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/titled"
    " --index titled-a --splitting title-line-pack-v1 --stand-in tests/data/stand-in;"
    " test $? -eq 2; }"
)


def schema_exists(index: str) -> bool:
    import psycopg

    schema = "idx_" + index.replace("-", "_")
    with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=15) as connection:
        row = connection.execute(
            "SELECT 1 FROM information_schema.schemata WHERE schema_name = %s", (schema,)
        ).fetchone()
    return row is not None


def test_ac_002_an_unknown_rule_is_not_carried_out_and_the_other_rule_is_refused(
    run_command, titled_indexes_absent, repository_root
):
    """AC-002: an unknown rule stops the build before anything is embedded, with a reason that
    names it; a build of an existing index with the other rule is refused."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-002: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    blocks = result.blocks()
    assert len(blocks) == 3, f"AC-002: three builds, each with its verdict line; got {blocks}"
    unknown, built, again = blocks

    reasons = [line for line in unknown if line.startswith("reason: ")]
    assert len(reasons) == 1 and "no-such-rule" in reasons[0], (
        f"AC-002: the first command prints a `reason:` line that names `no-such-rule`; got "
        f"{unknown}"
    )
    for rule in ("line-pack-v1", "title-line-pack-v1"):
        assert rule in reasons[0], (
            f"contracts/cli.md: the reason names the value given and the two rules; `{rule}` "
            f"is missing from {reasons[0]!r}"
        )
    assert unknown[-1] == "index build: not carried out"
    assert not [line for line in unknown if line.startswith("tokens embedded:")], (
        "AC-002: nothing is embedded for an unknown rule"
    )
    assert not (repository_root / "data/indexes/titled-x").exists(), (
        "AC-002: data/indexes/titled-x/ does not exist"
    )
    assert not schema_exists("titled-x"), "FR-004: nothing is recorded in the store either"

    assert built[-1] == "index build: done", f"the build of titled-a is done; got {built}"

    assert "reason: index titled-a exists with other settings" in again, (
        f"AC-002: the last command prints the reason of spec 1's refusal; got {again}"
    )
    assert again[-1] == "index build: refused", (
        f"AC-002: the last command ends with `index build: refused`; got {again}"
    )
    assert result.settings_printed == (), "no value of a setting is printed"

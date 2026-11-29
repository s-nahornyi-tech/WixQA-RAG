"""Acceptance test of check AC-015 (specs/003-end-to-end-skeleton/spec.md, "Acceptance
Checks").

    env -u OPENAI_API_KEY python -m wixqa_rag index build --index harness
      --stand-in tests/data/stand-in

(one line)

→ exit code 2 and the line `index build: refused`, with the reason that stand-ins are not used
with the pinned dataset.

Covers US1 and FR-025.

The command names no `--data-dir`, so the build would be one from the pinned dataset, whose
record goes to `evals/indexes/`. Stand-ins are not combined with the pinned dataset (FR-025):
the build is refused "before the data directory is looked at" (spec 1's contracts/cli.md,
"`index build`", as edited by spec 3), so the verdict does not depend on a local copy of the
dataset, on the store or on a setting. contracts/cli.md of this feature fixes the reason:
`reason: stand-ins are not used with the pinned dataset`.

The test needs neither the store, the provider nor the dataset host and carries no marker.
"""

import pytest

COMMAND = (
    "env -u OPENAI_API_KEY python -m wixqa_rag index build --index harness"
    " --stand-in tests/data/stand-in"
)

EXPECTED = ["reason: stand-ins are not used with the pinned dataset", "index build: refused"]

# The connection string of the store as the command may find it: as the test run has it,
# absent, and naming a place where no store answers. The port 9 of this machine is closed.
STORE_SETTINGS = {
    "as the test run has it": {},
    "DATABASE_URL absent": {"DATABASE_URL": None},
    "DATABASE_URL names no store": {"DATABASE_URL": "postgresql://postgres@127.0.0.1:9/wixqa"},
}


def files_below(folder):
    return {
        file.relative_to(folder).as_posix(): file.read_bytes()
        for file in sorted(folder.rglob("*"))
        if file.is_file()
    }


@pytest.mark.parametrize("setting", STORE_SETTINGS)
def test_ac_015_a_build_from_the_pinned_dataset_with_stand_ins_is_refused(
    setting, run_command, repository_root
):
    """AC-015: a build that names stand-ins and no data directory is refused, with the reason
    that stand-ins are not used with the pinned dataset; the refusal comes before the data
    directory, the settings and the store are looked at, and nothing is written under
    `evals/`."""
    before = files_below(repository_root / "evals")

    result = run_command(COMMAND, env=STORE_SETTINGS[setting], timeout=60)

    assert result.exit_code == 2, (
        f"AC-015: exit code 2 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    assert "index build: refused" in result.lines, (
        f"AC-015: the output contains the line `index build: refused`; got {result.lines}"
    )
    assert result.reasons == ["stand-ins are not used with the pinned dataset"], (
        "AC-015: the reason is that stand-ins are not used with the pinned dataset; got "
        f"{result.reasons}"
    )
    assert result.lines == EXPECTED, (
        "AC-015: the refusal prints its reason and the verdict only: nothing of the data "
        f"directory or of the store was looked at; got {result.lines}"
    )
    assert files_below(repository_root / "evals") == before, (
        "AC-015: a build that is refused writes no build record"
    )
    assert result.settings_printed == (), "FR-030: no value of a setting is printed"

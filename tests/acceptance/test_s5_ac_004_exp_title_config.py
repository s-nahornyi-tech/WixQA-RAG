"""Acceptance test of check AC-004 (specs/005-exp-title-in-passage/spec.md, "Acceptance Checks").

    python -c "import json, sys; a = json.load(open('evals/configs/baseline-001.json'));
      b = json.load(open('evals/configs/exp-title.json')); assert b['name'] == 'exp-title' and
      b['index'] == 'wixqa-002' and a['index'] == 'wixqa-001'; [d.pop(k) for d in (a, b) for
      k in ('name', 'index')]; sys.exit(0 if a == b else 1)"

(one line)

→ exit code 0.

Covers US3 and FR-011: the config of the experiment is `baseline-001` with the name
`exp-title` and the index `wixqa-002`, and nothing else differs (FR-015).

The second test reads contracts/records.md, "`evals/configs/exp-title.json`", and
data-model.md, "The experiment config": the bytes of `baseline-001.json` with `"name":
"exp-title"` and `"index": "wixqa-002"`, in the same key order and layout, so that the two
files differ in exactly two lines. It compares the lines of the two files here, without
`diff`.

No marker: the test reads two files of the checkout and runs in every tier. It reads and
writes nothing else.

What fails before the config is written (tasks.md, T026): `evals/configs/exp-title.json` does
not exist, so `open` raises and the command ends with exit code 1.
"""

from pathlib import Path

COMMAND = (
    "python -c \"import json, sys; a = json.load(open('evals/configs/baseline-001.json'));"
    " b = json.load(open('evals/configs/exp-title.json')); assert b['name'] == 'exp-title' and"
    " b['index'] == 'wixqa-002' and a['index'] == 'wixqa-001'; [d.pop(k) for d in (a, b) for"
    " k in ('name', 'index')]; sys.exit(0 if a == b else 1)\""
)


def test_ac_004_the_config_of_the_experiment_is_baseline_001_with_the_index_wixqa_002(
    run_command,
):
    """AC-004: the command ends with exit code 0."""
    result = run_command(COMMAND)
    assert result.exit_code == 0, (
        f"AC-004: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )


def test_ac_004_the_two_files_differ_in_two_lines(repository_root: Path):
    """contracts/records.md, "`evals/configs/exp-title.json`": `baseline-001.json` "with two
    values changed and nothing else": the line of the name and the line of the index, each
    changed in place, and every other line the same, in the same order."""
    baseline = (repository_root / "evals/configs/baseline-001.json").read_text(encoding="utf-8")
    experiment_file = repository_root / "evals/configs/exp-title.json"
    assert experiment_file.is_file(), "FR-011: evals/configs/exp-title.json exists"
    experiment = experiment_file.read_text(encoding="utf-8")

    old, new = baseline.split("\n"), experiment.split("\n")
    assert len(old) == len(new), "the two files have the same number of lines"
    changed = [(one, other) for one, other in zip(old, new, strict=True) if one != other]
    assert changed == [
        ('  "name": "baseline-001",', '  "name": "exp-title",'),
        ('  "index": "wixqa-001",', '  "index": "wixqa-002",'),
    ], f"the lines that differ; got {changed}"

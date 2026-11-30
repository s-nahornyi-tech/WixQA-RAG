"""Acceptance test of check AC-008 (specs/004-exp-more-passages/spec.md, "Acceptance Checks").

    python -c "import json, sys; a = json.load(open('evals/configs/baseline-001.json'));
      b = json.load(open('evals/configs/exp-k10.json')); assert b['name'] == 'exp-k10' and
      b['retrieval']['top_k'] == 10 and a['retrieval']['top_k'] == 5;
      [d.pop('name') for d in (a, b)]; a['retrieval'].pop('top_k');
      b['retrieval'].pop('top_k'); sys.exit(0 if a == b else 1)"

(one line)

→ exit code 0.

Covers US2 and FR-001: the config of the experiment is `baseline-001` with the name `exp-k10`
and k = 10, and nothing else differs.

The second test reads contracts/records.md, "`evals/configs/exp-k10.json`", and data-model.md,
"The experiment config": the bytes of `baseline-001.json` with `"name": "exp-k10"` and
`"top_k": 10`, in the same key order and layout, so that the two files differ in exactly two
lines. It compares the lines of the two files here, without `diff`.

No marker: the test reads two files of the checkout and runs in every tier. It reads and
writes nothing else.
"""

from pathlib import Path

COMMAND = (
    "python -c \"import json, sys; a = json.load(open('evals/configs/baseline-001.json'));"
    " b = json.load(open('evals/configs/exp-k10.json')); assert b['name'] == 'exp-k10' and"
    " b['retrieval']['top_k'] == 10 and a['retrieval']['top_k'] == 5;"
    " [d.pop('name') for d in (a, b)]; a['retrieval'].pop('top_k');"
    " b['retrieval'].pop('top_k'); sys.exit(0 if a == b else 1)\""
)


def test_ac_008_the_config_of_the_experiment_is_baseline_001_with_k_10(run_command):
    """AC-008: the command ends with exit code 0."""
    result = run_command(COMMAND)
    assert result.exit_code == 0, (
        f"AC-008: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )


def test_ac_008_the_two_files_differ_in_two_lines(repository_root: Path):
    """contracts/records.md, "`evals/configs/exp-k10.json`": "`diff` shows two lines": the
    line of the name and the line of `top_k`, each changed in place, and every other line the
    same, in the same order."""
    baseline = (repository_root / "evals/configs/baseline-001.json").read_text(encoding="utf-8")
    experiment_file = repository_root / "evals/configs/exp-k10.json"
    assert experiment_file.is_file(), "FR-001: evals/configs/exp-k10.json exists"
    experiment = experiment_file.read_text(encoding="utf-8")

    old, new = baseline.split("\n"), experiment.split("\n")
    assert len(old) == len(new), "the two files have the same number of lines"
    changed = [(one, other) for one, other in zip(old, new, strict=True) if one != other]
    assert changed == [
        ('  "name": "baseline-001",', '  "name": "exp-k10",'),
        ('    "top_k": 5', '    "top_k": 10'),
    ], f"the lines that differ; got {changed}"

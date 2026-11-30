"""Acceptance test of check AC-006 (specs/006-exp-hybrid-search/spec.md, "Acceptance Checks").

    python -c "import json, sys; a = json.load(open('evals/configs/baseline-001.json'));
      b = json.load(open('evals/configs/exp-hybrid.json')); assert b['name'] == 'exp-hybrid'
      and b['retrieval']['method'] == 'hybrid-rrf-v1' and 'method' not in a['retrieval'];
      [d.pop('name') for d in (a, b)]; b['retrieval'].pop('method');
      sys.exit(0 if a == b else 1)"

(one line)

→ exit code 0.

Covers US3, FR-003 and FR-015: the config of the experiment is `baseline-001` with the name
`exp-hybrid` and the setting `retrieval.method` `hybrid-rrf-v1`, and nothing else differs.

The second test reads contracts/records.md, "`evals/configs/exp-hybrid.json`", and
data-model.md, "The experiment config": the bytes of `baseline-001.json` with
`"name": "exp-hybrid"` and the line `"method": "hybrid-rrf-v1"` added after `"top_k": 5`
(with the comma that JSON needs), "so that `diff` shows the name line and the `top_k` line
changed and one line added". It compares the lines of the two files here, without `diff`.

No marker: the test reads two files of the checkout and runs in every tier. It fails while
`evals/configs/exp-hybrid.json` does not exist (tasks.md, T036 and T037).
"""

from pathlib import Path

COMMAND = (
    "python -c \"import json, sys; a = json.load(open('evals/configs/baseline-001.json'));"
    " b = json.load(open('evals/configs/exp-hybrid.json')); assert b['name'] == 'exp-hybrid'"
    " and b['retrieval']['method'] == 'hybrid-rrf-v1' and 'method' not in a['retrieval'];"
    " [d.pop('name') for d in (a, b)]; b['retrieval'].pop('method');"
    ' sys.exit(0 if a == b else 1)"'
)


def test_ac_006_the_config_of_the_experiment_is_baseline_001_with_the_method(run_command):
    """AC-006: the command ends with exit code 0."""
    result = run_command(COMMAND)
    assert result.exit_code == 0, (
        f"AC-006: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )


def test_ac_006_the_two_files_differ_in_the_name_the_top_k_line_and_one_added_line(
    repository_root: Path,
):
    """contracts/records.md, "`evals/configs/exp-hybrid.json`": the name line and the `top_k`
    line changed in place, the line of the method added right after the `top_k` line, and
    every other line the same, in the same order."""
    baseline = (repository_root / "evals/configs/baseline-001.json").read_text(encoding="utf-8")
    experiment_file = repository_root / "evals/configs/exp-hybrid.json"
    assert experiment_file.is_file(), "FR-003: evals/configs/exp-hybrid.json exists"
    experiment = experiment_file.read_text(encoding="utf-8")

    old = baseline.split("\n")
    assert old.count('  "name": "baseline-001",') == 1
    assert old.count('    "top_k": 5') == 1
    expected: list[str] = []
    for line in old:
        if line == '  "name": "baseline-001",':
            expected.append('  "name": "exp-hybrid",')
        elif line == '    "top_k": 5':
            expected.extend(['    "top_k": 5,', '    "method": "hybrid-rrf-v1"'])
        else:
            expected.append(line)
    assert experiment.split("\n") == expected, (
        'data-model.md, "The experiment config": the bytes of baseline-001.json with the name '
        "and the one added line"
    )

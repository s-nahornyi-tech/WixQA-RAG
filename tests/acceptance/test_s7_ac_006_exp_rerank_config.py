"""Acceptance test of check AC-006 (specs/007-exp-reranker/spec.md, "Acceptance Checks").

    python -c "import json, sys; a = json.load(open('evals/configs/baseline-001.json'));
      b = json.load(open('evals/configs/exp-rerank-n50.json'));
      assert b['name'] == 'exp-rerank-n50' and a['reranking'] == {'enabled': False} and
      b['reranking']['enabled'] == 'ce-minilm-l6-n50' and b['retrieval']['top_k'] == 5;
      [d.pop('name') for d in (a, b)]; a['reranking'].pop('enabled');
      b['reranking'].pop('enabled'); sys.exit(0 if a == b else 1)"

(one line)

→ exit code 0.

Covers US2 and FR-004: the config of the experiment is `baseline-001` with the name
`exp-rerank-n50` and the recipe `ce-minilm-l6-n50` in `reranking.enabled`, k stays 5, and
nothing else differs.

The second test reads contracts/records.md, "`evals/configs/exp-rerank-n50.json`", and
data-model.md, "The experiment config": the bytes of `baseline-001.json` with `"name":
"exp-rerank-n50"` and `"enabled": "ce-minilm-l6-n50"`, in the same key order and layout, so
that the two files differ in exactly two lines. It compares the lines of the two files here,
without `diff`.

No marker: the test reads two files of the checkout and runs in every tier. It reads and
writes nothing else. It fails until task T037 creates the config.
"""

from pathlib import Path

COMMAND = (
    "python -c \"import json, sys; a = json.load(open('evals/configs/baseline-001.json'));"
    " b = json.load(open('evals/configs/exp-rerank-n50.json'));"
    " assert b['name'] == 'exp-rerank-n50' and a['reranking'] == {'enabled': False} and"
    " b['reranking']['enabled'] == 'ce-minilm-l6-n50' and b['retrieval']['top_k'] == 5;"
    " [d.pop('name') for d in (a, b)]; a['reranking'].pop('enabled');"
    " b['reranking'].pop('enabled'); sys.exit(0 if a == b else 1)\""
)


def test_ac_006_the_config_of_the_experiment_is_baseline_001_with_the_recipe(run_command):
    """AC-006: the command ends with exit code 0."""
    result = run_command(COMMAND)
    assert result.exit_code == 0, (
        f"AC-006: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )


def test_ac_006_the_two_files_differ_in_two_lines(repository_root: Path):
    """contracts/records.md, "`evals/configs/exp-rerank-n50.json`": "`diff` shows two lines":
    the line of the name and the line of `enabled`, each changed in place, and every other
    line the same, in the same order."""
    baseline = (repository_root / "evals/configs/baseline-001.json").read_text(encoding="utf-8")
    experiment_file = repository_root / "evals/configs/exp-rerank-n50.json"
    assert experiment_file.is_file(), "FR-004: evals/configs/exp-rerank-n50.json exists"
    experiment = experiment_file.read_text(encoding="utf-8")

    old, new = baseline.split("\n"), experiment.split("\n")
    assert len(old) == len(new), "the two files have the same number of lines"
    changed = [(one, other) for one, other in zip(old, new, strict=True) if one != other]
    assert changed == [
        ('  "name": "baseline-001",', '  "name": "exp-rerank-n50",'),
        ('    "enabled": false', '    "enabled": "ce-minilm-l6-n50"'),
    ], f"the lines that differ; got {changed}"

"""Acceptance test of check AC-001 (specs/010-baseline-k10-judged/spec.md, "Acceptance Checks";
tasks.md, T004).

    python -c "import json, sys; L = lambda n: json.load(open('evals/configs/' + n + '.json'));
      a, b = L('baseline-001'), L('baseline-002'); assert b['name'] == 'baseline-002' and
      b['retrieval']['top_k'] == 10; [d.pop('name') for d in (a, b)];
      [d['retrieval'].pop('top_k') for d in (a, b)]; sys.exit(0 if a == b else 1)"

(one line) → exit code 0.

Covers US1, FR-003 and SC-001: the config of the new baseline is `baseline-001` with the name
`baseline-002` and k = 10, and nothing else differs.

The second test reads data-model.md, "The pipeline config `baseline-002`": every other field
has "the value of `evals/configs/baseline-001.json`, in the same order and form", and
research.md, section 1: "every other byte the same (two spaces of indent, the keys in the same
order, a newline at the end)"; tasks.md, T017: "`diff` shows exactly those two lines". It
compares the lines of the two files here, without `diff`.

Red before T017: `evals/configs/baseline-002.json` does not exist, so the command ends with an
exception (exit code 1). No marker: the test reads two files of the checkout and runs in every
tier. It writes nothing.
"""

from _s10_checks import AC_001, REPOSITORY, failure_text

BASELINE_001 = REPOSITORY / "evals" / "configs" / "baseline-001.json"
BASELINE_002 = REPOSITORY / "evals" / "configs" / "baseline-002.json"


def test_ac_001_the_config_of_the_new_baseline_is_baseline_001_with_k_10(run_command):
    """AC-001: the command ends with exit code 0."""
    result = run_command(AC_001)
    assert result.exit_code == 0, f"AC-001: exit code 0 expected; {failure_text(result)}"


def test_ac_001_the_two_files_differ_in_the_line_of_the_name_and_the_line_of_k():
    """data-model.md and research.md, section 1: the bytes of `baseline-001.json` with
    `"name": "baseline-002"` and `"top_k": 10`, each changed in place; every other line the
    same, in the same order, and the file ends with a newline as `baseline-001.json` does."""
    assert BASELINE_002.is_file(), "FR-003: evals/configs/baseline-002.json exists (T017)"
    old = BASELINE_001.read_text(encoding="utf-8").split("\n")
    new = BASELINE_002.read_text(encoding="utf-8").split("\n")
    assert len(old) == len(new), "the two files have the same number of lines"
    changed = [(one, other) for one, other in zip(old, new, strict=True) if one != other]
    assert changed == [
        ('  "name": "baseline-001",', '  "name": "baseline-002",'),
        ('    "top_k": 5', '    "top_k": 10'),
    ], f"the lines that differ; got {changed}"

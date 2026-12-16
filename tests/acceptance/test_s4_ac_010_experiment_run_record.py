"""Acceptance test of check AC-010 (specs/004-exp-more-passages/spec.md, "Acceptance Checks").

    b=$(jq -r '.baselines[] | select(.accepted == "2026-11-30") | .run'
      evals/baseline.json)
    && e=$(sed -n 's/^- Experiment run: `\\([^`]*\\)`$/\\1/p'
      specs/004-exp-more-passages/experiment.md)
    && test "$b" = 20261129T223523Z-baseline && test -n "$e"
    && python -m wixqa_rag run check && python -m wixqa_rag run check --run "$e"
    && python -m wixqa_rag run compare --first "$b" --second "$e"

(one line)

→ exit code 0; `experiment.md` holds exactly one line that starts with `- Experiment run: `;
the check of the registry prints `failed runs: 0`, `runs on held-out sets: 0` and `run check:
passed`; the check of the run prints `question set: golden-001 (golden)`, `questions: 200`,
`baseline: 20261129T223523Z-baseline` and `run check: passed`, and no line that starts with
`incomplete run:`; `run.json` of the run names the pipeline config `exp-k10`, k = 10, and
`config.experiment` with the baseline `20261129T223523Z-baseline`, the parameter
`retrieval.top_k`, the baseline value 5 and the value 10, and states that the code did not
differ from its commit; the comparison prints `compared:`, `left out:`, `gained:`, `lost:` and
`run compare: done`.

Covers US2, US3, FR-009, FR-014, FR-018, SC-004 and SC-006.

The command reads the registry of the study, `evals/runs/`, and writes nothing. It passes only
once the record of the experiment run is on the branch and `experiment.md` names it
(tasks.md, T034 and T036): until then the line reads `- Experiment run: not made yet`, which
the expression does not match, so `test -n "$e"` ends the command with exit code 1. The test
carries the marker `experiment` and is left out of every tier until T037.

Since 2026-12-04 (issue #37) the check reads the former baseline, the baseline accepted on
2026-11-30, from `evals/baseline.json` and no longer from the line `- Former baseline run:` of
`PROJECT.md`; `python -m wixqa_rag baseline check` confirms that the file and the line agree.
"""

import json

import pytest
from _held_out_runs import HELD_OUT_LINE

pytestmark = pytest.mark.experiment

BASELINE = "20261129T223523Z-baseline"

COMMAND = (
    "b=$(jq -r '.baselines[] | select(.accepted == \"2026-11-30\") | .run' evals/baseline.json)"
    " && e=$(sed -n 's/^- Experiment run: `\\([^`]*\\)`$/\\1/p'"
    " specs/004-exp-more-passages/experiment.md)"
    ' && test "$b" = 20261129T223523Z-baseline && test -n "$e"'
    ' && python -m wixqa_rag run check && python -m wixqa_rag run check --run "$e"'
    ' && python -m wixqa_rag run compare --first "$b" --second "$e"'
)


def experiment_run(repository_root) -> str:
    text = (repository_root / "specs/004-exp-more-passages/experiment.md").read_text(
        encoding="utf-8"
    )
    lines = [line for line in text.split("\n") if line.startswith("- Experiment run: ")]
    assert len(lines) == 1, (
        f"AC-010: experiment.md holds exactly one line `- Experiment run: `; got {lines}"
    )
    line = lines[0]
    assert line.startswith("- Experiment run: `") and line.endswith("`"), (
        f"AC-010: the line names the run between backticks; got {line!r}"
    )
    return line[len("- Experiment run: `") : -1]


def test_ac_010_the_experiment_run_is_recorded_checked_and_compared(run_command, repository_root):
    """AC-010: the registry passes its check; the experiment run passes its check as a run on
    `golden-001` on the baseline run; its record is that of `exp-k10`; it is compared with the
    baseline run."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-010: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    run = experiment_run(repository_root)
    blocks = result.blocks()
    assert len(blocks) == 3, (
        f"AC-010: the check of the registry, the check of the run and the comparison; got {blocks}"
    )
    registry, check, comparison = blocks

    for line in ("failed runs: 0", HELD_OUT_LINE, "run check: passed"):
        assert line in registry, f"AC-010: the check of the registry prints `{line}`; {registry}"
    assert registry[-1] == "run check: passed"
    for line in (
        "question set: golden-001 (golden)",
        "questions: 200",
        f"baseline: {BASELINE}",
        "run check: passed",
    ):
        assert line in check, f"AC-010: the check of the run prints `{line}`; it printed {check}"
    assert check[-1] == "run check: passed"
    assert not [line for line in check if line.startswith("incomplete run:")], (
        "AC-010: the experiment run is complete"
    )
    for start in ("compared: ", "left out: ", "gained: ", "lost: "):
        assert [line for line in comparison if line.startswith(start)], (
            f"AC-010: the comparison prints `{start.strip()}`; it printed {comparison}"
        )
    assert comparison[-1] == "run compare: done"

    document = json.loads(
        (repository_root / "evals/runs" / run / "run.json").read_text(encoding="utf-8")
    )
    assert document["pipeline_config"] == "exp-k10"
    assert document["config"]["retrieval"]["top_k"] == 10
    assert document["config"]["experiment"] == {
        "baseline": BASELINE,
        "parameter": "retrieval.top_k",
        "baseline_value": 5,
        "value": 10,
    }
    assert document["uncommitted_changes"] is False, (
        "AC-010: the record states that the code did not differ from its commit"
    )

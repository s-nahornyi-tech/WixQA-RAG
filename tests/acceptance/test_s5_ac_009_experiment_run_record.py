"""Acceptance test of check AC-009 (specs/005-exp-title-in-passage/spec.md, "Acceptance Checks").

    b=$(jq -r '.baselines[] | select(.accepted == "2026-11-30") | .run'
      evals/baseline.json)
    && e=$(sed -n 's/^- Experiment run: `\\([^`]*\\)`$/\\1/p'
      specs/005-exp-title-in-passage/experiment.md)
    && test "$b" = 20261129T223523Z-baseline && test -n "$e"
    && python -m wixqa_rag run check && python -m wixqa_rag run check --run "$e"
    && python -m wixqa_rag run compare --first "$b" --second "$e"

(one line)

→ exit code 0; `experiment.md` holds exactly one line that starts with `- Experiment run: `;
the check of the registry prints `failed runs: 0`, `runs on held-out sets: 0` and `run check:
passed`; the check of the run prints `question set: golden-001 (golden)`, `questions: 200`,
`baseline: 20261129T223523Z-baseline` and `run check: passed`, and no line that starts with
`incomplete run:`; `run.json` of the run names the pipeline config `exp-title`, the index
`wixqa-002`, and `config.experiment` with the baseline `20261129T223523Z-baseline`, the
parameter `index`, the baseline value `wixqa-001` and the value `wixqa-002`, and states that
the code did not differ from its commit; the comparison prints `compared:`, `left out:`,
`gained:`, `lost:` and `run compare: done`.

Covers US3, US4, FR-016, FR-017, FR-020, SC-005 and SC-007.

The second test reads SC-005 and SC-007 in the records: the run has 200 entries, none with
the status `not_asked`, and spent no more than 1 US dollar; `PROJECT.md` names the same
baseline run, and `evals/configs/baseline-001.json` keeps the index `wixqa-001` (FR-016).

The command reads the registry of the study, `evals/runs/`, and writes nothing. It passes only
once the record of the experiment run is on the branch and `experiment.md` names it
(tasks.md, T037 and T039): until then the line reads `- Experiment run: not made yet`, which
the expression does not match, so `test -n "$e"` ends the command with exit code 1. The test
carries the marker `experiment` and is left out of every tier until T040.

Since 2026-12-04 (issue #37) the check reads the former baseline, the baseline accepted on
2026-11-30, from `evals/baseline.json` and no longer from the line `- Former baseline run:` of
`PROJECT.md`; `python -m wixqa_rag baseline check` confirms that the file and the line agree.
"""

import json

import pytest
from _held_out_runs import HELD_OUT_LINE

from wixqa_rag import baselines

pytestmark = pytest.mark.experiment

BASELINE = "20261129T223523Z-baseline"
EXPERIMENT_DOCUMENT = "specs/005-exp-title-in-passage/experiment.md"

COMMAND = (
    "b=$(jq -r '.baselines[] | select(.accepted == \"2026-11-30\") | .run' evals/baseline.json)"
    " && e=$(sed -n 's/^- Experiment run: `\\([^`]*\\)`$/\\1/p'"
    " specs/005-exp-title-in-passage/experiment.md)"
    ' && test "$b" = 20261129T223523Z-baseline && test -n "$e"'
    ' && python -m wixqa_rag run check && python -m wixqa_rag run check --run "$e"'
    ' && python -m wixqa_rag run compare --first "$b" --second "$e"'
)


def experiment_run(repository_root) -> str:
    text = (repository_root / EXPERIMENT_DOCUMENT).read_text(encoding="utf-8")
    lines = [line for line in text.split("\n") if line.startswith("- Experiment run: ")]
    assert len(lines) == 1, (
        f"AC-009: experiment.md holds exactly one line `- Experiment run: `; got {lines}"
    )
    line = lines[0]
    assert line.startswith("- Experiment run: `") and line.endswith("`"), (
        f"AC-009: the line names the run between backticks; got {line!r}"
    )
    return line[len("- Experiment run: `") : -1]


def test_ac_009_the_experiment_run_is_recorded_checked_and_compared(run_command, repository_root):
    """AC-009: the registry passes its check; the experiment run passes its check as a run on
    `golden-001` on the baseline run; its record is that of `exp-title` with the index
    `wixqa-002`; it is compared with the baseline run."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-009: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    run = experiment_run(repository_root)
    blocks = result.blocks()
    assert len(blocks) == 3, (
        f"AC-009: the check of the registry, the check of the run and the comparison; got {blocks}"
    )
    registry, check, comparison = blocks

    for line in ("failed runs: 0", HELD_OUT_LINE, "run check: passed"):
        assert line in registry, f"AC-009: the check of the registry prints `{line}`; {registry}"
    assert registry[-1] == "run check: passed"
    for line in (
        "question set: golden-001 (golden)",
        "questions: 200",
        f"baseline: {BASELINE}",
        "run check: passed",
    ):
        assert line in check, f"AC-009: the check of the run prints `{line}`; it printed {check}"
    assert check[-1] == "run check: passed"
    assert not [line for line in check if line.startswith("incomplete run:")], (
        "AC-009: the experiment run is complete"
    )
    for start in ("compared: ", "left out: ", "gained: ", "lost: "):
        assert [line for line in comparison if line.startswith(start)], (
            f"AC-009: the comparison prints `{start.strip()}`; it printed {comparison}"
        )
    assert comparison[-1] == "run compare: done"

    document = json.loads(
        (repository_root / "evals/runs" / run / "run.json").read_text(encoding="utf-8")
    )
    assert document["pipeline_config"] == "exp-title"
    assert document["config"]["index"] == "wixqa-002"
    assert document["config"]["experiment"] == {
        "baseline": BASELINE,
        "parameter": "index",
        "baseline_value": "wixqa-001",
        "value": "wixqa-002",
    }
    assert document["uncommitted_changes"] is False, (
        "AC-009: the record states that the code did not differ from its commit"
    )


def test_ac_009_the_run_is_complete_within_its_budget_and_the_baseline_is_unchanged(
    repository_root,
):
    """SC-005: 200 entries, none with the status `not_asked`; what it spent is not above 1 US
    dollar. SC-007 and FR-016: `PROJECT.md` names the same baseline run as before, and
    `baseline-001` keeps the index `wixqa-001`."""
    run = experiment_run(repository_root)
    folder = repository_root / "evals/runs" / run
    entries = [
        json.loads(line)
        for line in (folder / "results.jsonl").read_text(encoding="utf-8").split("\n")
        if line
    ]
    assert len(entries) == 200, "SC-005: 200 entries"
    assert not [entry for entry in entries if entry["status"] == "not_asked"], (
        "SC-005: no entry with the status `not_asked`"
    )
    document = json.loads((folder / "run.json").read_text(encoding="utf-8"))
    assert document["budget_usd"] == 1.0, "FR-012: the budget of 1.00 US dollar"
    assert document["spent_usd"] <= 1.0, (
        f"SC-005: the run spent {document['spent_usd']}, not above 1 US dollar"
    )

    former = baselines.load(repository_root / baselines.BASELINE_FILE).accepted_on("2026-11-30")
    assert former is not None and former.run == BASELINE, (
        "SC-007: the study names the same baseline run as before: since spec 010 (FR-009) the "
        "former baseline, and since 2026-12-04 (issue #37) the baseline of evals/baseline.json "
        "accepted on 2026-11-30"
    )
    config = json.loads(
        (repository_root / "evals/configs/baseline-001.json").read_text(encoding="utf-8")
    )
    assert config["index"] == "wixqa-001", "FR-016: baseline-001 keeps the index wixqa-001"

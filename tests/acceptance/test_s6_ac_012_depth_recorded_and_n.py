"""Acceptance test of check AC-012 (specs/006-exp-hybrid-search/spec.md, "Acceptance Checks").

    d=$(ls evals/diagnostics | grep -- '-depth$') && test "$(echo "$d" | wc -l)" -eq 1
    && grep -q "$d" specs/006-exp-hybrid-search/spec.md
    && grep -q "$d" specs/006-exp-hybrid-search/experiment.md

(one line)

→ exit code 0; the result of the depth check has 200 entries and a summary equal to the one
recomputed from them; FR-002, step 1, of this spec records a value of *N*, not "not chosen
yet", with the day of the owner's choice and the identifier `$d`, and section 2 of
`experiment.md` records the same value, day and identifier; that day is not later than the
start time of the experiment run.

Covers US2, FR-024, FR-027 and SC-009.

**Readings.** The lines of *N* are read as tests/acceptance/_experiment_document_006.py says
(contracts/records.md, "the lines that the checks read"). "The summary equal to the one
recomputed" is checked with `depth.summary_of` on the entries of `places.jsonl`. "That day is
not later than the start time of the experiment run" is read as plan.md, "Points the spec
leaves open", point 9, gives it: the day of the amendment in FR-002 against the date of
`started_at` of the `run.json` of the run that the line ``- Experiment run: `<id>` `` of
`experiment.md` names; that run is recorded after the choice (tasks.md, T050), so this test
passes only once the experiment run is on the branch.

The command reads files of the checkout and writes nothing. Until the depth check is recorded
and *N* is written (tasks.md, T045 to T047), `evals/diagnostics/` does not exist and the
command ends with exit code 1. The test carries the marker `experiment` and is left out of
every tier until T053.
"""

import importlib
import json

import pytest
from _experiment_document_006 import (
    EXPERIMENT_DOCUMENT,
    chosen_in_experiment_document,
    chosen_in_spec,
    named_line,
)

pytestmark = pytest.mark.experiment

COMMAND = (
    "d=$(ls evals/diagnostics | grep -- '-depth$')"
    ' && test "$(echo "$d" | wc -l)" -eq 1'
    ' && grep -q "$d" specs/006-exp-hybrid-search/spec.md'
    ' && grep -q "$d" specs/006-exp-hybrid-search/experiment.md'
)


def test_ac_012_the_depth_check_is_recorded_and_n_is_written_with_its_identifier(
    run_command, repository_root
):
    """AC-012, every result that the check names."""
    result = run_command(COMMAND)
    assert result.exit_code == 0, (
        f"AC-012: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    diagnostics = repository_root / "evals" / "diagnostics"
    (depth_check,) = [path.name for path in diagnostics.iterdir() if path.name.endswith("-depth")]
    folder = diagnostics / depth_check

    text = (folder / "places.jsonl").read_text(encoding="utf-8")
    entries = [json.loads(line) for line in text.split("\n") if line]
    assert len(entries) == 200, f"AC-012: the result has 200 entries; it has {len(entries)}"
    summary = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
    assert summary == importlib.import_module("wixqa_rag.depth").summary_of(entries), (
        "AC-012: the summary equals the one recomputed from the entries"
    )

    in_spec = chosen_in_spec(repository_root)
    in_document = chosen_in_experiment_document(repository_root)
    assert in_spec.depth_check == depth_check, "FR-002, step 1, names the depth check `$d`"
    assert in_document == in_spec, (
        "AC-012: section 2 of experiment.md records the same value, day and identifier"
    )

    run = named_line(
        (repository_root / EXPERIMENT_DOCUMENT).read_text(encoding="utf-8"), "- Experiment run: "
    )
    started = json.loads(
        (repository_root / "evals" / "runs" / run / "run.json").read_text(encoding="utf-8")
    )["started_at"]
    assert in_spec.day <= started[:10], (
        f"AC-012: the day of the choice, {in_spec.day}, is not later than the start of the "
        f"experiment run, {started}"
    )

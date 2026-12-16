"""Acceptance test of check AC-005 (specs/021-baseline-held-out/spec.md, "Acceptance Checks").

The step "Make the run" of `.github/workflows/acceptance.yml` has no fixed `--set golden-001`
and takes `--set` from the output `question_set` of the request, with `golden-001` when it is
empty. The workflow is read as text: the project has no YAML library. Spends nothing.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github" / "workflows" / "acceptance.yml"
NAME = "      - name: Make the run (the one command of the request)"


def _step() -> str:
    lines = WORKFLOW.read_text(encoding="utf-8").split("\n")
    starts = [number for number, line in enumerate(lines) if line == NAME]
    assert len(starts) == 1, f"one step \"Make the run\" expected, found {len(starts)}"
    start = starts[0]
    end = next(
        (n for n in range(start + 1, len(lines)) if re.match(r"      - name: |  \S", lines[n])),
        len(lines),
    )
    return "\n".join(lines[start:end])


def test_ac_005_make_the_run_takes_the_question_set_from_the_request():
    step = _step()
    assert "--set golden-001" not in step, "the step still fixes --set golden-001"
    assert "QUESTION_SET: ${{ steps.request.outputs.question_set }}" in step, (
        "the env of the step has no QUESTION_SET from the output question_set of the request"
    )
    assert '--set "${QUESTION_SET:-golden-001}"' in step, (
        "the command does not pass --set from QUESTION_SET with golden-001 when it is empty"
    )

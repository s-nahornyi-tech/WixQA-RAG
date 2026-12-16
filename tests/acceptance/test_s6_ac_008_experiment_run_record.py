"""Acceptance test of check AC-008 (specs/006-exp-hybrid-search/spec.md, "Acceptance Checks").

    b=$(jq -r '.baselines[] | select(.accepted == "2026-11-30") | .run'
      evals/baseline.json)
    && e=$(sed -n 's/^- Experiment run: `\\([^`]*\\)`$/\\1/p'
      specs/006-exp-hybrid-search/experiment.md)
    && test "$b" = 20261129T223523Z-baseline && test -n "$e"
    && printf '%s\\n' '<sha256>  evals/indexes/wixqa-001/audit.json'
      '<sha256>  evals/indexes/wixqa-001/build.json'
      '<sha256>  evals/indexes/wixqa-001/snapshot.json' | sha256sum --check
    && python -m wixqa_rag run check && python -m wixqa_rag run check --run "$e"
    && python -m wixqa_rag run compare --first "$b" --second "$e"

(one line; the three fingerprints as the spec writes them)

→ exit code 0; `experiment.md` holds exactly one line that starts with `- Experiment run: `;
the build record, the audit result and the snapshot record of `wixqa-001` have the SHA-256
fingerprints that they had when this spec was written; the check of the registry prints
`failed runs: 0`, `runs on held-out sets: 0` and `run check: passed`; the check of the run
prints `question set: golden-001 (golden)`, `questions: 200`, `baseline:
20261129T223523Z-baseline` and `run check: passed`, and no line that starts with `incomplete
run:`; `run.json` of the run names the pipeline config `exp-hybrid`, `config.experiment` with
the baseline `20261129T223523Z-baseline`, the parameter `retrieval.method`, the baseline value
`null` and the value `hybrid-rrf-v1`, `keyword_side` with `index` `wixqa-001`, `passages`
11656 and `candidates_per_list` the value of *N* that FR-002, step 1, records, and states
that the code did not differ from its commit; the comparison prints `compared:`, `left out:`,
`gained:`, `lost:` and `run compare: done`.

Covers US3, US4, FR-004, FR-027, FR-013, FR-016, FR-020, SC-005 and SC-007.

`sha256sum --check` prints one line `<file>: OK` per file and no verdict line, so its lines
stand in the first block of the output, before the check of the registry. "States that the
code did not differ from its commit" is `uncommitted_changes` `false` in `run.json` (spec 3's
record). The line of *N* in FR-002, step 1, is read as tests/acceptance/
_experiment_document_006.py says.

The command reads the registry of the study, `evals/runs/`, and writes nothing. It passes only
once the record of the experiment run is on the branch and `experiment.md` names it
(tasks.md, T050 to T052): until then the line reads `- Experiment run: not made yet`, so
`test -n "$e"` ends the command with exit code 1. The test carries the marker `experiment`
and is left out of every tier until T053.

Since 2026-12-04 (issue #37) the check reads the former baseline, the baseline accepted on
2026-11-30, from `evals/baseline.json` and no longer from the line `- Former baseline run:` of
`PROJECT.md`; `python -m wixqa_rag baseline check` confirms that the file and the line agree.
"""

import json

import pytest
from _experiment_document_006 import EXPERIMENT_DOCUMENT, chosen_in_spec, named_line
from _held_out_runs import HELD_OUT_LINE

pytestmark = pytest.mark.experiment

BASELINE = "20261129T223523Z-baseline"

COMMAND = (
    "b=$(jq -r '.baselines[] | select(.accepted == \"2026-11-30\") | .run' evals/baseline.json)"
    " && e=$(sed -n 's/^- Experiment run: `\\([^`]*\\)`$/\\1/p'"
    " specs/006-exp-hybrid-search/experiment.md)"
    ' && test "$b" = 20261129T223523Z-baseline && test -n "$e"'
    " && printf '%s\\n'"
    " '5960d04c82bb8325008c026a7d034fd28e00246c0dc846c5b9e632585d4da9c7"
    "  evals/indexes/wixqa-001/audit.json'"
    " '35af5182978080ba70ea90cc2f1162dad5a61d75ebe488c5632a22f895093d8c"
    "  evals/indexes/wixqa-001/build.json'"
    " '8803f274affc84b486b7ff30e1c7fcdb208e7e3705c337c338d6ae3d456054f8"
    "  evals/indexes/wixqa-001/snapshot.json'"
    " | sha256sum --check"
    ' && python -m wixqa_rag run check && python -m wixqa_rag run check --run "$e"'
    ' && python -m wixqa_rag run compare --first "$b" --second "$e"'
)


def test_ac_008_the_experiment_run_is_recorded_checked_and_compared(run_command, repository_root):
    """AC-008, every result that the check names."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-008: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    text = (repository_root / EXPERIMENT_DOCUMENT).read_text(encoding="utf-8")
    run = named_line(text, "- Experiment run: ")
    for name in ("audit.json", "build.json", "snapshot.json"):
        assert f"evals/indexes/wixqa-001/{name}: OK" in result.lines, (
            f"AC-008: the fingerprint of {name} is that of the day the spec was written"
        )

    blocks = result.blocks()
    assert len(blocks) == 3, (
        f"AC-008: the check of the registry, the check of the run and the comparison; got {blocks}"
    )
    registry, check, comparison = blocks
    for line in ("failed runs: 0", HELD_OUT_LINE, "run check: passed"):
        assert line in registry, f"AC-008: the check of the registry prints `{line}`"
    assert registry[-1] == "run check: passed"
    for line in (
        "question set: golden-001 (golden)",
        "questions: 200",
        f"baseline: {BASELINE}",
        "run check: passed",
    ):
        assert line in check, f"AC-008: the check of the run prints `{line}`; it printed {check}"
    assert check[-1] == "run check: passed"
    assert not [line for line in check if line.startswith("incomplete run:")]
    for start in ("compared: ", "left out: ", "gained: ", "lost: "):
        assert [line for line in comparison if line.startswith(start)], (
            f"AC-008: the comparison prints `{start.strip()}`"
        )
    assert comparison[-1] == "run compare: done"

    document = json.loads(
        (repository_root / "evals" / "runs" / run / "run.json").read_text(encoding="utf-8")
    )
    assert document["pipeline_config"] == "exp-hybrid"
    assert document["config"]["experiment"] == {
        "baseline": BASELINE,
        "parameter": "retrieval.method",
        "baseline_value": None,
        "value": "hybrid-rrf-v1",
    }
    side = document["keyword_side"]
    assert side["index"] == "wixqa-001"
    assert side["passages"] == 11656
    assert side["candidates_per_list"] == chosen_in_spec(repository_root).n, (
        "AC-008: `candidates_per_list` is the value of N that FR-002, step 1, records"
    )
    assert document["uncommitted_changes"] is False, (
        "AC-008: the code did not differ from its commit"
    )

"""Acceptance test of check AC-009 (specs/007-exp-reranker/spec.md, "Acceptance Checks").

    b=$(jq -r '.baselines[] | select(.accepted == "2026-11-30") | .run'
      evals/baseline.json)
    && e=$(sed -n 's/^- Experiment run: `\\([^`]*\\)`$/\\1/p'
      specs/007-exp-reranker/experiment.md)
    && test "$b" = 20261129T223523Z-baseline && test -n "$e"
    && python -m wixqa_rag run check && python -m wixqa_rag run check --run "$e"
    && python -m wixqa_rag run compare --first "$b" --second "$e"

(one line)

→ exit code 0; `experiment.md` holds exactly one line that starts with `- Experiment run: `;
the check of the registry prints `failed runs: 0`, `runs on held-out sets: 0` and `run check:
passed`; the check of the run prints `question set: golden-001 (golden)`, `questions: 200`,
`baseline: 20261129T223523Z-baseline` and `run check: passed`, and no line that starts with
`incomplete run:`; `run.json` of the run names the pipeline config `exp-rerank-n50`, k = 5,
`config.experiment` with the baseline `20261129T223523Z-baseline`, the parameter
`reranking.enabled`, the baseline value `false` and the value `ce-minilm-l6-n50`, and states
that the code did not differ from its commit; in `results.jsonl`, every retrieved list that
exists has 50 items and every generation list 5; the comparison prints `compared:`, `left
out:`, `gained:`, `lost:` and `run compare: done`.

Covers US2, US3, FR-009, FR-017, FR-020, FR-024, SC-004 and SC-006.

Task T035 adds one confirmation (research.md, section 4): `reranking_recipe` of the run's
`run.json` equals the recipe file `evals/rerankers/ce-minilm-l6-n50.json`, read as JSON, so a
recipe file changed after the run is seen. SC-004: 200 entries, none `not_asked`.

The command reads the registry of the study, `evals/runs/`, and writes nothing. It passes only
once the record of the experiment run is on the branch and `experiment.md` names it (tasks.md,
T046 and T047): until then the line reads `- Experiment run: not made yet`, which the
expression does not match, so `test -n "$e"` ends the command with exit code 1. The test
carries the marker `experiment` and is left out of every tier until T048.

Since 2026-12-04 (issue #37) the check reads the former baseline, the baseline accepted on
2026-11-30, from `evals/baseline.json` and no longer from the line `- Former baseline run:` of
`PROJECT.md`; `python -m wixqa_rag baseline check` confirms that the file and the line agree.
"""

import json

import pytest
from _held_out_runs import HELD_OUT_LINE

pytestmark = pytest.mark.experiment

BASELINE = "20261129T223523Z-baseline"
RECIPE = "ce-minilm-l6-n50"

COMMAND = (
    "b=$(jq -r '.baselines[] | select(.accepted == \"2026-11-30\") | .run' evals/baseline.json)"
    " && e=$(sed -n 's/^- Experiment run: `\\([^`]*\\)`$/\\1/p'"
    " specs/007-exp-reranker/experiment.md)"
    ' && test "$b" = 20261129T223523Z-baseline && test -n "$e"'
    ' && python -m wixqa_rag run check && python -m wixqa_rag run check --run "$e"'
    ' && python -m wixqa_rag run compare --first "$b" --second "$e"'
)


def experiment_run(repository_root) -> str:
    text = (repository_root / "specs/007-exp-reranker/experiment.md").read_text(encoding="utf-8")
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
    `golden-001` on the baseline run; its record is that of `exp-rerank-n50` with 50
    candidates and 5 passages per question; it is compared with the baseline run."""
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

    record = repository_root / "evals/runs" / run
    document = json.loads((record / "run.json").read_text(encoding="utf-8"))
    assert document["pipeline_config"] == "exp-rerank-n50"
    assert document["config"]["retrieval"]["top_k"] == 5
    assert document["config"]["reranking"]["enabled"] == RECIPE
    assert document["config"]["experiment"] == {
        "baseline": BASELINE,
        "parameter": "reranking.enabled",
        "baseline_value": False,
        "value": RECIPE,
    }
    assert document["uncommitted_changes"] is False, (
        "AC-009: the record states that the code did not differ from its commit"
    )

    entries = [
        json.loads(line)
        for line in (record / "results.jsonl").read_text(encoding="utf-8").split("\n")
        if line
    ]
    assert len(entries) == 200, f"SC-004: 200 entries; got {len(entries)}"
    assert not [entry for entry in entries if entry["status"] == "not_asked"], (
        "SC-004: no entry has the status not_asked"
    )
    for entry in entries:
        if entry["retrieved_list"] is not None:
            assert len(entry["retrieved_list"]) == 50, (
                f"AC-009: {entry['question_id']} has a retrieved list of "
                f"{len(entry['retrieved_list'])} items; every one has 50"
            )
        if entry["generation_list"] is not None:
            assert len(entry["generation_list"]) == 5, (
                f"AC-009: {entry['question_id']} has a generation list of "
                f"{len(entry['generation_list'])} items; every one has 5"
            )


def test_ac_009_the_recorded_recipe_is_the_recipe_file(repository_root):
    """tasks.md, T035, and research.md, section 4: `reranking_recipe` of the run's `run.json`
    equals `evals/rerankers/ce-minilm-l6-n50.json`; data-model.md, "Additions to the run
    record": `reranking_runtime` names the installed versions of `onnxruntime`, `tokenizers`
    and `numpy`."""
    run = experiment_run(repository_root)
    document = json.loads(
        (repository_root / "evals/runs" / run / "run.json").read_text(encoding="utf-8")
    )
    recipe_file = repository_root / "evals/rerankers" / f"{RECIPE}.json"
    assert recipe_file.is_file(), f"FR-003: {recipe_file.relative_to(repository_root)} exists"
    recipe = json.loads(recipe_file.read_text(encoding="utf-8"))
    assert document.get("reranking_recipe") == recipe, (
        "research.md, section 4: the recipe recorded in the run is the recipe file"
    )
    runtime = document.get("reranking_runtime")
    assert isinstance(runtime, dict) and sorted(runtime) == ["numpy", "onnxruntime", "tokenizers"]
    assert all(isinstance(version, str) and version for version in runtime.values())

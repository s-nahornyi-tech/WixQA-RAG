"""Acceptance test of check AC-010 (specs/008-exp-combination/spec.md, "Acceptance Checks").

    b=$(jq -r '.baselines[] | select(.accepted == "2026-11-30") | .run'
      evals/baseline.json)
    && c=$(sed -n 's/^- Combination run: `\\([^`]*\\)`$/\\1/p'
      specs/008-exp-combination/experiment.md)
    && test "$b" = 20261129T223523Z-baseline && test -n "$c"
    && printf '%s\\n' '<sha256>  evals/runs/20261129T223523Z-baseline/run.json'
      '<sha256>  evals/runs/20261130T004700Z-exp-k10/run.json'
      '<sha256>  evals/runs/20261130T085525Z-exp-title/run.json'
      '<sha256>  evals/runs/20261130T093313Z-exp-hybrid/run.json'
      '<sha256>  evals/runs/20261130T080441Z-exp-rerank-n50/run.json' | sha256sum --check
    && python -m wixqa_rag run check && python -m wixqa_rag run check --run "$c"
    && python -m wixqa_rag run compare --first "$b" --second "$c"
    && python -m wixqa_rag run compare --first 20261130T004700Z-exp-k10 --second "$c"

(one line; the five fingerprints as the spec writes them)

→ exit code 0; `experiment.md` holds exactly one line that starts with `- Combination run: `;
the records of the baseline run and of the four experiment runs have the SHA-256 fingerprints
that they had when this spec was written; the check of the registry prints `failed runs: 0`,
`runs on held-out sets: 0` and `run check: passed`; the check of the run prints `question set:
golden-001 (golden)`, `questions: 200`, `baseline: 20261129T223523Z-baseline`, `combination: 4
parameters` and `run check: passed`, and no line that starts with `incomplete run:`; `run.json`
of the run names the pipeline config `exp-combination` and `config.combination` with the
baseline `20261129T223523Z-baseline` and the four changes and measuring runs of AC-009, and
states that the code did not differ from its commit; in its `results.jsonl`, recomputed from
that file alone, for every entry whose `candidates` is not `null`: the fused list computed as
in AC-003 holds between 50 and 100 passages, `retrieved` holds exactly its first 50, in the
same order, each with the `dense_place`, `keyword_place` and `fused_score` of the
recomputation, and `generation_list` is the article ids of the first ten of `retrieved` ordered
by their recorded `score`, higher first, equal scores by the earlier place; each comparison
prints `compared:`, `left out:`, `gained:`, `lost:` and `run compare: done`.

Covers US2, US3, US4, FR-006, FR-007, FR-010, FR-013, FR-021, FR-022, FR-023, FR-024, FR-027,
SC-004 and SC-006.

How the check is read:

- `sha256sum --check` prints one line `<file>: OK` per file and no verdict line, so its lines
  stand in the first block of the output, before the check of the registry (as in spec 006's
  AC-008).
- "Names ... `config.combination` with the baseline ... and the four changes and measuring
  runs of AC-009" is read with the values of contracts/records.md, "`run.json` of the
  combination run": each change with its `parameter`, `baseline_value`, `value` and
  `experiment_run`, in the order of the dotted paths. FR-006 (covered): `config.experiment`
  is `null`.
- "States that the code did not differ from its commit" is `uncommitted_changes` `false` in
  `run.json` (spec 3's record).
- The fusion is recomputed in tests/acceptance/_combination.py with `fractions.Fraction` and
  no code of the package, as for AC-003; "the article ids of `retrieved`" for
  `retrieved_list` is checked there too (FR-011, as in AC-003).
- SC-004 (covered): 200 entries, none with the status `not_asked`.

The command reads the registry of the study, `evals/runs/`, and the experiment document, and
writes nothing. It passes only once the record of the combination run is on the branch and
`experiment.md` names it (tasks.md, T041 to T043): until then the line reads `- Combination
run: not made yet`, which the expression does not match, so `test -n "$c"` ends the command
with exit code 1. The test carries the marker `experiment` and is left out of every tier until
T045.

Since 2026-12-04 (issue #37) the check reads the former baseline, the baseline accepted on
2026-11-30, from `evals/baseline.json` and no longer from the line `- Former baseline run:` of
`PROJECT.md`; `python -m wixqa_rag baseline check` confirms that the file and the line agree.
"""

import json

import pytest
from _combination import check_retrieved_against_fusion, fused
from _held_out_runs import HELD_OUT_LINE

pytestmark = pytest.mark.experiment

BASELINE = "20261129T223523Z-baseline"
K10 = "20261130T004700Z-exp-k10"
EXPERIMENT_DOCUMENT = "specs/008-exp-combination/experiment.md"

FINGERPRINTS = (
    ("1e8cead7eb80a3151e5b05d4c3b2e1dc4e926ae3d9b8267f8631d4e960741903", BASELINE),
    ("fcc4c47a881572178b653b22b1a8883397a63ecf8aa09597bc48d2373721c0f5", K10),
    (
        "b3c2c46fad1c6fa11414b9c8784204b0cf2f3526a9e0879cea65012e213ec5d8",
        "20261130T085525Z-exp-title",
    ),
    (
        "8313b9144cbd79eddbb821337ed57669f0cf8120e9a89c8752188130b040100e",
        "20261130T093313Z-exp-hybrid",
    ),
    (
        "5daff944e5bc623209cd0c45421d7d92744db9c4300b2ae4739f303c8bed6b92",
        "20261130T080441Z-exp-rerank-n50",
    ),
)

COMMAND = (
    "b=$(jq -r '.baselines[] | select(.accepted == \"2026-11-30\") | .run' evals/baseline.json)"
    " && c=$(sed -n 's/^- Combination run: `\\([^`]*\\)`$/\\1/p'"
    " specs/008-exp-combination/experiment.md)"
    ' && test "$b" = 20261129T223523Z-baseline && test -n "$c"'
    " && printf '%s\\n'"
    + "".join(f" '{digest}  evals/runs/{run}/run.json'" for digest, run in FINGERPRINTS)
    + " | sha256sum --check"
    ' && python -m wixqa_rag run check && python -m wixqa_rag run check --run "$c"'
    ' && python -m wixqa_rag run compare --first "$b" --second "$c"'
    ' && python -m wixqa_rag run compare --first 20261130T004700Z-exp-k10 --second "$c"'
)

# contracts/records.md, "`run.json` of the combination run".
COMBINATION = {
    "baseline": BASELINE,
    "changes": [
        {
            "parameter": "index",
            "baseline_value": "wixqa-001",
            "value": "wixqa-002",
            "experiment_run": "20261130T085525Z-exp-title",
        },
        {
            "parameter": "reranking.enabled",
            "baseline_value": False,
            "value": "ce-minilm-l6-n50",
            "experiment_run": "20261130T080441Z-exp-rerank-n50",
        },
        {
            "parameter": "retrieval.method",
            "baseline_value": None,
            "value": "hybrid-rrf-v1",
            "experiment_run": "20261130T093313Z-exp-hybrid",
        },
        {
            "parameter": "retrieval.top_k",
            "baseline_value": 5,
            "value": 10,
            "experiment_run": K10,
        },
    ],
}


def combination_run(repository_root) -> str:
    """The run that the one line `- Combination run: ` of experiment.md names."""
    text = (repository_root / EXPERIMENT_DOCUMENT).read_text(encoding="utf-8")
    lines = [line for line in text.split("\n") if line.startswith("- Combination run: ")]
    assert len(lines) == 1, (
        f"AC-010: experiment.md holds exactly one line `- Combination run: `; got {lines}"
    )
    line = lines[0]
    assert line.startswith("- Combination run: `") and line.endswith("`"), (
        f"AC-010: the line names the run between backticks; got {line!r}"
    )
    return line[len("- Combination run: `") : -1]


def test_ac_010_the_combination_run_is_recorded_checked_and_compared(run_command, repository_root):
    """AC-010: the five earlier records unchanged; the registry and the combination run pass
    their checks; the run's record names the four changes and their measuring runs; it is
    compared with the baseline run and with the k = 10 run."""
    result = run_command(COMMAND)

    assert result.exit_code == 0, (
        f"AC-010: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    run = combination_run(repository_root)
    for _, earlier in FINGERPRINTS:
        assert f"evals/runs/{earlier}/run.json: OK" in result.lines, (
            f"AC-010 and SC-006: the record of {earlier} has the fingerprint of the day the spec "
            "was written"
        )

    blocks = result.blocks()
    assert len(blocks) == 4, (
        f"AC-010: the check of the registry, the check of the run and two comparisons; got {blocks}"
    )
    registry, check, with_baseline, with_k10 = blocks
    for line in ("failed runs: 0", HELD_OUT_LINE, "run check: passed"):
        assert line in registry, f"AC-010: the check of the registry prints `{line}`; {registry}"
    assert registry[-1] == "run check: passed"
    for line in (
        "question set: golden-001 (golden)",
        "questions: 200",
        f"baseline: {BASELINE}",
        "combination: 4 parameters",
        "run check: passed",
    ):
        assert line in check, f"AC-010: the check of the run prints `{line}`; it printed {check}"
    assert check[-1] == "run check: passed"
    assert not [line for line in check if line.startswith("incomplete run:")], (
        "AC-010 and FR-027: the combination run is complete"
    )
    for name, comparison in (("baseline run", with_baseline), ("k = 10 run", with_k10)):
        for start in ("compared: ", "left out: ", "gained: ", "lost: "):
            assert [line for line in comparison if line.startswith(start)], (
                f"AC-010: the comparison with the {name} prints `{start.strip()}`; it printed "
                f"{comparison}"
            )
        assert comparison[-1] == "run compare: done", (
            f"AC-010: the comparison with the {name} ends with `run compare: done`"
        )

    record = repository_root / "evals" / "runs" / run
    document = json.loads((record / "run.json").read_text(encoding="utf-8"))
    assert document["pipeline_config"] == "exp-combination"
    assert document["config"]["experiment"] is None, (
        "FR-006: `config.experiment` of a combination run is null"
    )
    assert document["config"].get("combination") == COMBINATION, (
        "AC-010: `config.combination` names the baseline run and the four changes with their "
        "measuring runs"
    )
    assert document["uncommitted_changes"] is False, (
        "AC-010: the record states that the code did not differ from its commit"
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
    failures = []
    with_lists = [entry for entry in entries if entry["candidates"] is not None]
    assert with_lists, "AC-010: entries with `candidates` exist"
    for entry in with_lists:
        length = len(fused(entry))
        if not 50 <= length <= 100:
            failures.append(
                f"{entry['question_id']}: the fused list holds {length} passages; between 50 "
                "and 100 expected"
            )
            continue
        failures.extend(check_retrieved_against_fusion(entry, n=50, k=10))
    assert failures == [], "AC-010:\n" + "\n".join(failures)

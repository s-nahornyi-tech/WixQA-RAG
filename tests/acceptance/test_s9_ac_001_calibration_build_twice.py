"""Acceptance test of check AC-001 (specs/009-judge-and-calibration/spec.md, "Acceptance
Checks").

    env -u OPENAI_API_KEY python -m wixqa_rag calibration build --question-set harness
      --size 4 --seed 7 --name example --out-dir data/calibration --data-dir tests/data/harness
      --sets-dir tests/data/sets
    && cp data/calibration/example.json data/first.json && rm -r data/calibration
    && env -u OPENAI_API_KEY python -m wixqa_rag calibration build (the same)
    && cmp data/first.json data/calibration/example.json

(one line)

→ exit code 0; each build prints `questions drawn: 4`, `hxa: 2`, `hxb: 2`, `items: 16`,
`correct: known-good 4, known-bad 4`, `grounded: known-good 4, known-bad 4` and
`calibration build: done`; the record holds the same questions, items, kinds, parameters,
known labels and hashes as `tests/data/calibration-sets/harness-s7.json`.

Covers US2, FR-008, FR-009, FR-010, FR-011, SC-003 and SC-007 (no key: `env -u
OPENAI_API_KEY`). Task T010: the record is compared with `harness-s7.json` byte for byte (plan.md,
"Points the spec leaves open", 9: the name inside it is `example`). The second test reads the
whole output of a build against contracts/cli.md, "`calibration build`".

The test needs no store, no key and no dataset copy; it runs in the workspace tier. It writes
`data/calibration/` and `data/first.json`, which the fixture `judge_check_data` removes.
"""

from _judge_checks import AC_001, REPOSITORY, failure_text

EXAMPLE_RECORD = REPOSITORY / "tests" / "data" / "calibration-sets" / "harness-s7.json"

LINES_OF_THE_SPEC = (
    "questions drawn: 4",
    "hxa: 2",
    "hxb: 2",
    "items: 16",
    "correct: known-good 4, known-bad 4",
    "grounded: known-good 4, known-bad 4",
    "calibration build: done",
)

# contracts/cli.md, "`calibration build`", the output of AC-001.
OUTPUT_OF_THE_CONTRACT = [
    "calibration set: example",
    "question set: harness (golden)",
    "dataset revision: none",
    "seed: 7",
    "questions drawn: 4",
    "hxa: 2",
    "hxb: 2",
    "skipped: 0",
    "items: 16",
    "correct: known-good 4, known-bad 4",
    "correct kinds: gold 4, step_removed 0, fact_changed 2, other_answer 2",
    "grounded: known-good 4, known-bad 4",
    "grounded kinds: gold_with_articles 4, statement_added 2, other_context 2",
    "gold articles: 6 distinct, mean 300 bytes, longest 345 bytes",
    "item texts: answers 3584 bytes, contexts 3913 bytes, longest context 762 bytes",
    "record: data/calibration/example.json",
    "calibration build: done",
]


def builds_of(result) -> list[list[str]]:
    blocks = result.blocks()
    assert len(blocks) == 2, (
        "AC-001: two builds, each ending with its verdict line, and `cmp` prints nothing when "
        f"the two records are equal; got {blocks}. {failure_text(result)}"
    )
    return blocks


def test_ac_001_two_builds_give_the_record_of_harness_s7(run_command, judge_check_data):
    """AC-001: the calibration set built twice with the same inputs is the same, item for item
    and hash for hash, and it is the record that the plan computed by hand."""
    result = run_command(AC_001)

    assert result.exit_code == 0, (
        f"AC-001: exit code 0 expected, got {result.exit_code}. {failure_text(result)}"
    )
    for number, build in enumerate(builds_of(result), 1):
        for line in LINES_OF_THE_SPEC:
            assert line in build, f"AC-001: build {number} prints `{line}`; it printed {build}"
        assert build[-1] == "calibration build: done"
    record = (judge_check_data / "calibration" / "example.json").read_bytes()
    assert record == (judge_check_data / "first.json").read_bytes(), "the two builds agree"
    assert record == EXAMPLE_RECORD.read_bytes(), (
        "AC-001, T010: the record is byte for byte tests/data/calibration-sets/harness-s7.json"
    )
    assert result.settings_printed == (), "SC-007: no value of a setting is printed"


def test_ac_001_each_build_prints_the_output_of_the_contract(run_command, judge_check_data):
    """contracts/cli.md, "`calibration build`": the lines of the output of AC-001 in their
    order, the parts in the order of the rule's `take`, `skipped: 0`, the byte counts of the
    gold articles and of the item texts, and the place of the record."""
    result = run_command(AC_001)
    assert result.exit_code == 0, failure_text(result)
    for number, build in enumerate(builds_of(result), 1):
        assert build == OUTPUT_OF_THE_CONTRACT, (
            f'contracts/cli.md, "`calibration build`": build {number}; got {build}'
        )

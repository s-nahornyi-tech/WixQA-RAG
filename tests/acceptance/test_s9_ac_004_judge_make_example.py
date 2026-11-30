"""Acceptance test of check AC-004 (specs/009-judge-and-calibration/spec.md, "Acceptance
Checks").

    <the build of AC-001>
    && cp -r tests/data/runs data/runs-judge
    && sha256sum data/runs-judge/20261101T100000Z-example-a/* data/calibration/* > data/before.txt
    && env -u OPENAI_API_KEY python -m wixqa_rag judge make --run 20261101T100000Z-example-a
       --calibration-set example --calibration-dir data/calibration
       --judge-config tests/data/judges/harness.json --name harness
       --stand-in tests/data/stand-in --data-dir tests/data/harness --sets-dir tests/data/sets
       --runs-dir data/runs-judge
    && sha256sum -c data/before.txt

(one line)

→ exit code 0; the output contains `items judged: 16`, `questions judged: 4`,
`not_answered: 4`, `judging complete: yes`, `record check: passed` and `judge make: done`; the
files of the run and of the calibration set are unchanged; the run's directory holds one
judging, whose item entries hold the stand-in's verdicts on the items, whose entries of
`hxa-001`, `hxa-002`, `hxa-003` and `hxb-003` hold the verdicts of the table, and whose entries
of the other four questions hold no verdict.

Covers US1, FR-001, FR-004, FR-007, FR-015, FR-016, SC-001 and SC-007. Task T020. The second
test reads the whole output against contracts/cli.md, "`judge make`" (output of AC-004), and
the four files of the judging against contracts/records.md, "A judging".

Workspace tier: no store, no key, no dataset copy. The fixture `judge_check_data` removes
`data/calibration/`, `data/runs-judge/`, `data/before.txt` and `data/stand-in-requests/`.
"""

import json
import re

from _judge_checks import (
    AC_004,
    DATA,
    JUDGING_ID,
    RUN,
    block_ending_with,
    example,
    failure_text,
    judgings_of,
    read_lines,
    value_of,
)

LINES_OF_THE_SPEC = (
    "items judged: 16",
    "questions judged: 4",
    "not_answered: 4",
    "judging complete: yes",
    "record check: passed",
    "judge make: done",
)

# spec.md, "Acceptance Checks": the stand-in's verdicts on the run's answers.
VERDICTS = {
    "hxa-001": ("accept", "accept"),
    "hxa-002": ("accept", "accept"),
    "hxa-003": ("accept", "accept"),
    "hxb-003": ("reject", "reject"),
}
NO_VERDICT = ("hxa-004", "hxa-005", "hxb-001", "hxb-002")
# "it accepts every known-good item and rejects every known-bad item, with two exceptions".
EXCEPTIONS = {"hxa-002/correct/known-bad": "accept", "hxb-002/grounded/known-good": "reject"}


PROGRESS = re.compile(r"\d+ of \d+: (\S+) (\S+)")


def expected_item_verdict(item_id: str) -> str:
    if item_id in EXCEPTIONS:
        return EXCEPTIONS[item_id]
    return "accept" if item_id.endswith("known-good") else "reject"


def make_lines(result) -> list[str]:
    return block_ending_with(result, "judge make:")


def test_ac_004_the_stand_in_judging_is_recorded_beside_the_run(run_command, judge_check_data):
    """AC-004: 16 items and 4 answered questions judged, the other 4 not answered; the record
    passes its check; the files of the run and of the calibration set are byte for byte as
    before; one judging with the verdicts of the stand-in."""
    runs = judge_check_data / "runs-judge"
    result = run_command(AC_004)

    assert result.exit_code == 0, (
        f"AC-004: exit code 0 expected, got {result.exit_code}. {failure_text(result)}"
    )
    lines = make_lines(result)
    for line in LINES_OF_THE_SPEC:
        assert line in lines, f"AC-004: the output contains `{line}`; got {lines}"
    assert lines[-1] == "judge make: done"
    # `sha256sum -c` passed, so the run's three files and the calibration set are unchanged.
    run_files = sorted(p.name for p in (runs / RUN).iterdir())
    assert run_files == ["judgings", "results.jsonl", "run.json", "summary.json"], run_files
    for name in ("results.jsonl", "run.json", "summary.json"):
        original = DATA.parent / "tests" / "data" / "runs" / RUN / name
        assert (runs / RUN / name).read_bytes() == original.read_bytes(), name

    judgings = judgings_of(runs)
    assert len(judgings) == 1, f"AC-004: one judging in the run's directory; got {judgings}"
    folder = runs / RUN / "judgings" / judgings[0]

    items = read_lines(folder / "items.jsonl")
    assert len(items) == 16
    for entry in items:
        assert entry["status"] == "judged", entry
        assert entry["verdict"] == expected_item_verdict(entry["item_id"]), entry

    questions = {entry["question_id"]: entry for entry in read_lines(folder / "questions.jsonl")}
    assert list(questions) == [
        "hxa-001",
        "hxa-002",
        "hxa-003",
        "hxa-004",
        "hxa-005",
        "hxb-001",
        "hxb-002",
        "hxb-003",
    ]
    for question_id, (correct, grounded) in VERDICTS.items():
        entry = questions[question_id]
        assert entry["status"] == "judged", entry
        assert entry["verdicts"]["correct"]["verdict"] == correct, question_id
        assert entry["verdicts"]["grounded"]["verdict"] == grounded, question_id
    for question_id in NO_VERDICT:
        entry = questions[question_id]
        assert entry["status"] == "not_answered", entry
        assert entry["verdicts"] is None, f"AC-004: {question_id} holds no verdict"
    assert result.settings_printed == (), "SC-007: no value of a setting is printed"


# contracts/cli.md, "`judge make`", the output of AC-004, without its first line and the line
# `record:`, whose values hold the judging identifier.
OUTPUT_OF_THE_CONTRACT = [
    "run: 20261101T100000Z-example-a",
    "question set: harness (golden)",
    "calibration set: example",
    "judge config: harness",
    "judge model: stand-in-judge",
    "stand-ins: tests/data/stand-in",
    "items: 16",
    "questions: 8",
    "answered questions: 4",
    "largest bound of a request: 0.00215600",
    "bound of the judging: 0.07962800",
    "items judged: 16",
    "items error: 0",
    "items timeout: 0",
    "items call_limit: 0",
    "items not_judged: 0",
    "questions judged: 4",
    "not_answered: 4",
    "questions error: 0",
    "questions timeout: 0",
    "questions call_limit: 0",
    "not_judged: 0",
    "judging complete: yes",
    "calls counted at their bound: 0",
    "calls above their bound: 0",
    "replies off price: 0",
    "cost of judging the answers: 0.00576000 total, 0.00072000 per question",
    "cost of judging the calibration set: 0.00608000 total, 0.00038000 per item",
    "budget_usd: 2.00000000",
    "spent_usd: 0.01184000",
]


def test_ac_004_the_output_and_the_record_are_those_of_the_contract(run_command, judge_check_data):
    """contracts/cli.md, "`judge make`": the output of AC-004 line by line; contracts/
    records.md, "A judging": the four files, their keys in order, and the entries of the
    complete example judging (data-model.md, "What the example judging gives")."""
    result = run_command(AC_004)
    assert result.exit_code == 0, failure_text(result)
    lines = make_lines(result)
    judging = value_of(lines, "judging")
    assert JUDGING_ID.fullmatch(judging) and judging.endswith("Z-harness"), judging
    assert lines[0] == f"judging: {judging}"
    assert lines[1:-3] == OUTPUT_OF_THE_CONTRACT, f'contracts/cli.md, "`judge make`"; got {lines}'
    assert lines[-3:] == [
        f"record: data/runs-judge/{RUN}/judgings/{judging}",
        "record check: passed",
        "judge make: done",
    ]

    helpers = example()
    folder = judge_check_data / "runs-judge" / RUN / "judgings" / judging
    assert sorted(p.name for p in folder.iterdir()) == [
        "items.jsonl",
        "judging.json",
        "questions.jsonl",
        "summary.json",
    ]
    document = json.loads((folder / "judging.json").read_text(encoding="utf-8"))
    expected = helpers.judging_document(judging, *helpers.sound_entries())
    assert list(document) == list(expected)
    for key in expected:
        if key not in ("started_at", "commit", "uncommitted_changes"):
            assert document[key] == expected[key], key
    summary = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
    assert summary == json.loads(helpers.sound_judging(judging)["summary.json"])

    sound_items, sound_questions = helpers.sound_entries()
    for entry, sound in zip(read_lines(folder / "items.jsonl"), sound_items, strict=True):
        assert list(entry) == list(sound)
        for key in ("item_id", "status", "answer_sha256", "context_sha256", "verdict", "reason"):
            assert entry[key] == sound[key], (sound["item_id"], key)
        assert entry["reply"] == sound["reply"] and entry["calls"] == 1
        assert entry["tokens"] == sound["tokens"] and entry["cost_usd"] == sound["cost_usd"]
    for entry, sound in zip(read_lines(folder / "questions.jsonl"), sound_questions, strict=True):
        assert list(entry) == list(sound)
        for key in (
            "question_id",
            "status",
            "question",
            "gold_answer",
            "answer_sha256",
            "context_sha256",
            "tokens",
            "cost_usd",
        ):
            assert entry[key] == sound[key], (sound["question_id"], key)
        if sound["verdicts"] is None:
            assert entry["verdicts"] is None and entry["latency_seconds"] is None
        else:
            for criterion in ("correct", "grounded"):
                got, want = entry["verdicts"][criterion], sound["verdicts"][criterion]
                assert list(got) == list(want)
                for key in ("verdict", "reason", "reply", "calls"):
                    assert got[key] == want[key], (sound["question_id"], criterion, key)

    progress = [m for m in map(PROGRESS.fullmatch, result.stderr.splitlines()) if m]
    names = [m.group(1) for m in progress]
    assert names == helpers.ITEM_IDS + helpers.QUESTION_ORDER, (
        "contracts/cli.md: progress on standard error, `<n> of <N>: <item or question> "
        f"<status>`, the items first, then the questions in the order of the set; got {names}"
    )
    assert [m.group(2) for m in progress] == ["judged"] * 16 + [
        "judged",
        "judged",
        "judged",
        "not_answered",
        "not_answered",
        "not_answered",
        "not_answered",
        "judged",
    ]

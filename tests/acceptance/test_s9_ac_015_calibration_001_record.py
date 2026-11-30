"""Test of the record of check AC-015 (specs/009-judge-and-calibration/spec.md, "Acceptance
Checks"; task T048).

AC-015 is the command of a workflow job, made once (plan.md, "Points the spec leaves open", 12;
contracts/workflow.md, the label `run:calibration-001`):

    python -m wixqa_rag calibration build --question-set golden-001 --size 100
      --seed 20261130 --name calibration-001
    && python -m wixqa_rag calibration check --name calibration-001

Its record enters the repository. This test reads what it left: `evals/calibration/
calibration-001.json` exists with 400 items, 100 known-good and 100 known-bad for each
criterion, 50 questions of each part, the seed 20261130; `python -m wixqa_rag calibration check
--name calibration-001` passes; `PROJECT.md` names it in exactly one line `- Calibration set:`
(spec, P8: "- Calibration set: `calibration-001`, built on [day] from `golden-001`, 100
questions, seed 20261130.").

Covers US4, FR-008, FR-009, FR-013 and SC-008. Markers: `real_data`, because the check reads
the pinned dataset copy (plan.md, point 3), and `judging`, because it needs the recorded
calibration set; it is left out of `checks` and of the scopes `example` and `full` until that
record is on the branch (task T071). It stays red until the free build of T064 and the line of
T065.
"""

import json
import re

import pytest
from _judge_checks import REPOSITORY, failure_text

pytestmark = [pytest.mark.real_data, pytest.mark.judging]

RECORD = REPOSITORY / "evals" / "calibration" / "calibration-001.json"
PROJECT = REPOSITORY / "PROJECT.md"
LINE = re.compile(
    r"- Calibration set: `calibration-001`, built on (?P<day>\d{4}-\d{2}-\d{2}) from"
    r" `golden-001`, 100 questions, seed 20261130\."
)


def test_ac_015_the_record_of_calibration_001_holds_400_items():
    assert RECORD.is_file(), f"{RECORD} exists: the record of the free build (task T064)"
    data = RECORD.read_bytes()
    document = json.loads(data)
    assert data == (json.dumps(document, indent=2, ensure_ascii=False) + "\n").encode()
    assert document["name"] == "calibration-001"
    assert document["rule"] == "known-labels-v1"
    assert document["question_set"]["version"] == "golden-001"
    assert document["question_set"]["role"] == "golden"
    assert document["draw"]["method"] == "sha256-order-v1"
    assert document["draw"]["seed"] == 20261130
    assert document["draw"]["questions"] == 100
    assert document["draw"]["parts"] == [
        {"part": "wixqa_expertwritten", "questions": 50},
        {"part": "wixqa_simulated", "questions": 50},
    ]
    counts = document["counts"]
    assert counts["items"] == len(document["items"]) == 400
    for criterion in ("correct", "grounded"):
        assert counts[criterion]["known_good"] == counts[criterion]["known_bad"] == 100
        items = [i for i in document["items"] if i["criterion"] == criterion]
        assert sum(1 for i in items if i["known_label"] == "good") == 100
        assert sum(1 for i in items if i["known_label"] == "bad") == 100
    parts = [i["part"] for i in document["items"]]
    assert parts.count("wixqa_expertwritten") == parts.count("wixqa_simulated") == 200


def test_ac_015_the_calibration_set_passes_its_check(run_command):
    assert RECORD.is_file(), f"{RECORD} exists (task T064)"
    result = run_command("python -m wixqa_rag calibration check --name calibration-001")
    assert result.exit_code == 0, failure_text(result)
    assert "items: 400" in result.lines
    assert result.last_line == "calibration check: passed"


def test_ac_015_project_md_names_it_in_exactly_one_line():
    lines = PROJECT.read_text(encoding="utf-8").split("\n")
    found = [line for line in lines if line.startswith("- Calibration set: ")]
    assert len(found) == 1, (
        f"PROJECT.md names the calibration set in exactly one line; got {found} (task T065)"
    )
    assert LINE.fullmatch(found[0]), f"the line of the spec, P8: {found[0]!r}"
    decided = lines.index("### Decided")
    opened = lines.index("### Open")
    assert decided < lines.index(found[0]) < opened, "the line stands under `### Decided`"

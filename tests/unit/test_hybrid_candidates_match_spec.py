"""The number of candidates per list in the code is the owner's value written in the spec
(task T020 of specs/006-exp-hybrid-search/tasks.md).

Covers:

- spec.md, FR-002, step 1, and FR-027: *N* is chosen by the owner from the depth check and
  recorded in FR-002, step 1, and in section 2 of `experiment.md`, "with the day of the choice
  and the identifier of the result"; "once recorded, the value is part of `hybrid-rrf-v1` and
  is never changed under that name";
- research.md, section 5: "A unit test compares the constant with the value written in
  FR-002, step 1, and in section 2 of `experiment.md`; it fails until both exist and agree";
- contracts/records.md, "the lines that the checks read": FR-002, step 1:
  ``*N* = <whole number>, chosen by the owner on <YYYY-MM-DD> from the depth check `<id>` ``
  in place of `*N* = not chosen yet`; the experiment document, section 2, the recipe, step 1:
  the same words;
- data-model.md, "The recipe `hybrid-rrf-v1`": `CANDIDATES_PER_LIST` is `None` until then,
  "then that whole number".

**How the lines are found.** In `spec.md`, the line of step 1 is the one line that starts with
`  1. **Dense list.**` (FR-002 is the only list with that step). In `experiment.md`, it is the
one line of section 2 that starts with `1. **Dense list:**`. On each, the words of the
contract are looked for once; the identifier has the form of a run identifier of spec 2.

The test is red while either document reads "not chosen yet" and while `wixqa_rag.hybrid` does
not exist; it turns green with task T048, after the owner's choice (T047). No marker: it reads
two files of the checkout.
"""

import importlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC = ROOT / "specs" / "006-exp-hybrid-search" / "spec.md"
EXPERIMENT = ROOT / "specs" / "006-exp-hybrid-search" / "experiment.md"

CHOSEN = re.compile(
    r"\*N\* = (?P<n>[0-9]+), chosen by the owner on (?P<day>[0-9]{4}-[0-9]{2}-[0-9]{2})"
    r" from the depth check `(?P<id>[0-9]{8}T[0-9]{6}Z-[a-z0-9]+(?:-[a-z0-9]+)*)`"
)


def step_1_of_the_spec() -> str:
    lines = [
        line
        for line in SPEC.read_text(encoding="utf-8").split("\n")
        if line.startswith("  1. **Dense list.**")
    ]
    assert len(lines) == 1, f"spec.md has one line of FR-002, step 1; got {len(lines)}"
    return lines[0]


def step_1_of_the_experiment_document() -> str:
    lines = EXPERIMENT.read_text(encoding="utf-8").split("\n")
    starts = [number for number, line in enumerate(lines) if line.startswith("## 2.")]
    ends = [number for number, line in enumerate(lines) if line.startswith("## 3.")]
    assert len(starts) == 1 and len(ends) == 1 and starts[0] < ends[0]
    found = [line for line in lines[starts[0] : ends[0]] if line.startswith("1. **Dense list:**")]
    assert len(found) == 1, f"section 2 of experiment.md has one step 1; got {len(found)}"
    return found[0]


def chosen_in(line: str, where: str) -> re.Match:
    assert "not chosen yet" not in line, (
        f"FR-027: {where} still reads `*N* = not chosen yet`; the owner's value is written "
        "there by the amendment of task T047"
    )
    matches = list(CHOSEN.finditer(line))
    assert len(matches) == 1, (
        f"{where} holds the words of contracts/records.md once: `*N* = <whole number>, chosen "
        f"by the owner on <YYYY-MM-DD> from the depth check `<id>``; got {line!r}"
    )
    return matches[0]


def test_the_constant_is_the_value_that_the_spec_and_the_experiment_document_record():
    """FR-027 and research.md, section 5: the value in the code, in FR-002, step 1, and in
    section 2 of the experiment document is one whole number."""
    in_spec = chosen_in(step_1_of_the_spec(), "spec.md, FR-002, step 1,")
    in_document = chosen_in(
        step_1_of_the_experiment_document(), "experiment.md, section 2, step 1,"
    )
    constant = importlib.import_module("wixqa_rag.hybrid").CANDIDATES_PER_LIST

    assert type(constant) is int and constant >= 1, (
        f"hybrid.CANDIDATES_PER_LIST is a whole number once the owner chose it; got {constant!r}"
    )
    assert int(in_spec.group("n")) == constant, (
        f"FR-002, step 1, records {in_spec.group('n')}; the code holds {constant}"
    )
    assert int(in_document.group("n")) == constant, (
        f"experiment.md, section 2, records {in_document.group('n')}; the code holds {constant}"
    )


def test_the_two_documents_record_the_same_day_and_the_same_depth_check():
    """FR-027: "with the day of the choice and the identifier of the result", the same in
    both documents."""
    in_spec = chosen_in(step_1_of_the_spec(), "spec.md, FR-002, step 1,")
    in_document = chosen_in(
        step_1_of_the_experiment_document(), "experiment.md, section 2, step 1,"
    )
    assert in_spec.group("day") == in_document.group("day")
    assert in_spec.group("id") == in_document.group("id")
    assert in_spec.group("id").endswith("-depth"), (
        "specs/006-exp-hybrid-search/runs.json names the depth check `depth`"
    )

"""Neighbor passages in the context: `context.passages` `neighbors-1-v1` and `neighbors-2-v1`
(specs/027-exp-neighbor-passages: spec.md, FR-001 to FR-006, AC-001, AC-002 and AC-004).

- AC-001: `pipelineconfig.read` accepts `all-retrieved`, `neighbors-1-v1` and
  `neighbors-2-v1` and refuses any other value, naming `context.passages`;
- AC-002: with `neighbors-<w>-v1` the context holds, for each passage of the generation list,
  the passages of its article at most `w` away by `passage_no`, the windows of one article
  merged when they overlap or touch, one block per span in the order of its first passage in
  the generation list; the generation list is that of `all-retrieved`;
- FR-004: a failed read ends the question as `error`;
- FR-006: with `all-retrieved` the request is byte for byte that of before;
- AC-004: the bound of a generation call covers `(2w + 1) x top_k` passages.

The search double returns the passages of `PLACED`, so the generation list of the config
`harness` (k = 3) is exactly `PLACED`. The reader double holds, for each article, the
passages `0 .. LENGTHS[article] - 1` with texts that differ from those of the search, so a
test can tell which text reached the context.
"""

import dataclasses
import importlib
import json
from pathlib import Path

import pytest
import test_pipeline_selection as selection_test

REPOSITORY = Path(__file__).resolve().parents[2]
CONFIGS = REPOSITORY / "tests" / "data" / "configs"

# The generation list of the search double, best first: (article, passage number).
PLACED = [("hx-002", 4), ("hx-001", 0), ("hx-002", 1)]
# How many passages each article has in the reader double.
LENGTHS = {"hx-001": 2, "hx-002": 5}


def pipelineconfig():
    return importlib.import_module("wixqa_rag.pipelineconfig")


def written(tmp_path: Path, value) -> Path:
    document = json.loads((CONFIGS / "harness.json").read_text(encoding="utf-8"))
    document["name"] = "harness-neighbors"
    document["context"]["passages"] = value
    file = tmp_path / "harness-neighbors.json"
    file.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    return file


# --- AC-001 -------------------------------------------------------------------------------------


@pytest.mark.parametrize("value", ["all-retrieved", "neighbors-1-v1", "neighbors-2-v1"])
def test_the_values_are_read(tmp_path, value):
    assert pipelineconfig().read(written(tmp_path, value)).context_passages == value


@pytest.mark.parametrize(
    "value", ["neighbors-3-v1", "neighbors-0-v1", "neighbors-1", "", None, 1]
)
def test_another_value_is_refused_naming_the_field(tmp_path, value):
    module = pipelineconfig()
    with pytest.raises(module.NotSound) as raised:
        module.read(written(tmp_path, value))
    assert "context.passages" in raised.value.reason


def test_a_config_of_before_reads_as_all_retrieved():
    assert pipelineconfig().read(CONFIGS / "harness.json").context_passages == "all-retrieved"


@pytest.mark.parametrize(
    ("value", "window"), [("all-retrieved", 0), ("neighbors-1-v1", 1), ("neighbors-2-v1", 2)]
)
def test_the_window_of_each_value(value, window):
    assert pipelineconfig().neighbor_window(value) == window


# --- AC-002, FR-003, FR-004 and FR-006 ----------------------------------------------------------


def index_text(article_id: str, number: int) -> str:
    return f"Index passage {number} of {article_id}."


class Reader:
    """`numbered_passages(wanted)`: the texts of the asked pairs that the double holds."""

    def __init__(self) -> None:
        self.asked: list[list[tuple[str, int]]] = []

    def __call__(self, wanted):
        wanted = list(wanted)
        self.asked.append(wanted)
        return {
            (article_id, number): index_text(article_id, number)
            for article_id, number in wanted
            if 0 <= number < LENGTHS.get(article_id, 0)
        }


class PlacedSearch(selection_test.Search):
    def __call__(self, vector, top_k, time_left):
        self.asked.append(top_k)
        return [
            selection_test.passage(article_id, number, place)
            for place, (article_id, number) in enumerate(PLACED[:top_k], 1)
        ]


def world(context_passages: str, reader=None):
    made = selection_test.World("harness", search=PlacedSearch(), types=False)
    config = dataclasses.replace(made.settings.config, context_passages=context_passages)
    made.settings = dataclasses.replace(made.settings, config=config, numbered_passages=reader)
    return made


def urls() -> dict[str, str]:
    return {article["id"]: article["url"] for article in selection_test.articles()}


def blocks_of(context: str) -> list[list[str]]:
    parts = context.split("\n\n")
    assert parts[0] == "Passages:"
    return [part.split("\n") for part in parts[1:]]


def test_settings_has_the_field_numbered_passages_with_none_as_its_default():
    fields = selection_test.pipeline().Settings.__dataclass_fields__
    assert fields["numbered_passages"].default is None


def test_window_one_merges_touching_spans_and_keeps_the_order_of_the_generation_list():
    reader = Reader()
    entry = world("neighbors-1-v1", reader).answer().entry
    assert entry["status"] == "answered", entry
    # hx-002/4 -> 3..5, hx-001/0 -> 0..1, hx-002/1 -> 0..2; 0..2 touches 3..5 -> 0..5.
    assert reader.asked == [
        [("hx-002", n) for n in range(6)] + [("hx-001", 0), ("hx-001", 1)]
    ]
    assert blocks_of(entry["context"]) == [
        [f"[1] {urls()['hx-002']}", *(index_text("hx-002", n) for n in range(5))],
        [f"[2] {urls()['hx-001']}", index_text("hx-001", 0), index_text("hx-001", 1)],
    ]


def test_spans_that_do_not_touch_stay_apart():
    global PLACED
    before = PLACED
    PLACED = [("hx-002", 4), ("hx-001", 0), ("hx-002", 0)]
    try:
        entry = world("neighbors-1-v1", Reader()).answer().entry
    finally:
        PLACED = before
    # hx-002/4 -> 3..5 and hx-002/0 -> 0..1: a gap at 2, so two blocks of hx-002.
    assert blocks_of(entry["context"]) == [
        [f"[1] {urls()['hx-002']}", index_text("hx-002", 3), index_text("hx-002", 4)],
        [f"[2] {urls()['hx-001']}", index_text("hx-001", 0), index_text("hx-001", 1)],
        [f"[3] {urls()['hx-002']}", index_text("hx-002", 0), index_text("hx-002", 1)],
    ]


def test_window_two_reaches_two_passages_away():
    entry = world("neighbors-2-v1", Reader()).answer().entry
    assert blocks_of(entry["context"]) == [
        [f"[1] {urls()['hx-002']}", *(index_text("hx-002", n) for n in range(5))],
        [f"[2] {urls()['hx-001']}", index_text("hx-001", 0), index_text("hx-001", 1)],
    ]


def test_a_placed_passage_that_the_read_misses_keeps_its_own_text():
    def misses_the_placed(wanted):
        return {
            pair: text
            for pair, text in Reader()(wanted).items()
            if pair not in {("hx-001", 0)}
        }

    entry = world("neighbors-1-v1", misses_the_placed).answer().entry
    second = blocks_of(entry["context"])[1]
    assert second == [f"[2] {urls()['hx-001']}", "Passage 0 of hx-001.", index_text("hx-001", 1)]


def test_the_lists_and_sources_are_those_of_all_retrieved():
    neighbors = world("neighbors-1-v1", Reader()).answer().entry
    before = world("all-retrieved").answer().entry
    for field in ("retrieved_list", "generation_list", "sources", "retrieved"):
        assert neighbors[field] == before[field], field
    assert neighbors["generation_list"] == [article for article, _ in PLACED]


def test_all_retrieved_sends_the_message_of_before_and_reads_nothing():
    reader = Reader()
    made = world("all-retrieved", reader)
    plain = world("all-retrieved")
    made.answer()
    plain.answer()
    assert made.generator.messages == plain.generator.messages
    assert reader.asked == []


def test_a_failing_read_ends_the_question_as_error():
    def fails(wanted):
        raise RuntimeError("the store double fails")

    outcome = world("neighbors-1-v1", fails).answer()
    assert outcome.entry["status"] == "error"
    assert outcome.entry["reason"]


def test_neighbors_without_a_reader_end_the_question_as_error():
    outcome = world("neighbors-1-v1", None).answer()
    assert outcome.entry["status"] == "error"


# --- AC-004 -------------------------------------------------------------------------------------


@pytest.mark.parametrize(("value", "per_place"), [("neighbors-1-v1", 3), ("neighbors-2-v1", 5)])
def test_the_bound_covers_the_window_of_every_placed_passage(value, per_place):
    module = pipelineconfig()
    assert module.passages_per_place(value) == per_place
    assert module.passages_per_place("all-retrieved") == 1

"""Difference 21 of the check of a run record (task T018 of specs/007-exp-reranker/tasks.md):
`runs.examine` of `src/wixqa_rag/runs.py`, on records built from the record of AC-001.

Covers data-model.md, "The check of a run record: difference 21": "for a run whose
`config.reranking.enabled` is a string; examined when `run.json` and the entries can be
read":

- `reranking_recipe` is absent, or its `name` is not `config.reranking.enabled`;
- a retrieved list has more than `candidates` items;
- an entry with a generation list lacks a score of a retrieved item or `reranked`;
- the generation list is not the article ids of the first `top_k` candidates of the order by
  score descending and retrieved position ascending; "Each is reported with the question:
  `<question id>: the generation list is not the first <k> of its reranked order`";
- `reranked` does not name those candidates with their scores and positions;

and FR-009: "The check of a run record MUST also verify, for a run with a recipe, that the
generation list of every entry is the first k of the reranked order restored from the
recorded scores"; FR-007: a record without a recipe is not examined for it.

**How the records are built.** The two runs of AC-001 are made once for this module, as
AC-001 makes them but without the store: `making.command` in a temporary repository root with
the doubles of spec 3's `World` (tests/unit/_rerank_helpers.py, `RerankWorld`), first the run
`base` of `harness.json`, then the run `rerank` of `harness-rerank.json` on it, both with the
time limit shortened to 0.3 seconds (`World.quick_config`), which changes no list. Each test
copies both records into a registry of its own, changes the copy of the second by hand as its
case says, and examines it with the first as its baseline. A change of a list changes what
the summary should state, so the check may report that too (difference 12); each test asks for
the difference of its case. Where the case is about one question, the difference names it at
the start of its line, as data-model.md writes it.

What fails before spec 7 is implemented: the run `rerank` cannot be made, because
`reranking.enabled` names a recipe; once it can, `runs.examine` does not yet report
difference 21.
"""

import contextlib
import importlib
import io
import json
import shutil
from dataclasses import dataclass
from pathlib import Path

import pytest
from _rerank_helpers import RerankWorld
from _skeleton_helpers import make_checkout

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
ORDER = "the generation list is not the first 3 of its reranked order"


@dataclass
class Made:
    world: RerankWorld | None
    base: str | None
    rerank: str | None
    problem: str | None


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    """The two runs of AC-001, made once; see the module's text."""
    root = tmp_path_factory.mktemp("difference-21") / "repository-root"
    root.mkdir()
    shutil.copyfile(REPOSITORY_ROOT / "dataset.json", root / "dataset.json")
    world = RerankWorld(root)
    make_checkout(root, ignore=("data/",))
    patch = pytest.MonkeyPatch()
    try:
        try:
            world.settle(patch)
        except ImportError as error:
            yield Made(None, None, None, f"a module of the pipeline does not exist: {error}")
            return
        making = importlib.import_module("wixqa_rag.making")
        base_config = world.quick_config("harness")
        rerank_config = world.quick_config("harness-rerank")
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            exit_code = making.command(**world.arguments(config_file=base_config, name="base"))
        if exit_code != 0:
            yield Made(None, None, None, f"the run base was not made:\n{output.getvalue()}")
            return
        (base,) = [path.name for path in world.runs_dir.iterdir()]
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            exit_code = making.command(
                **world.arguments(config_file=rerank_config, name="rerank"), baseline=base
            )
        if exit_code != 0:
            yield Made(None, None, None, f"the run rerank was not made:\n{output.getvalue()}")
            return
        (rerank,) = [path.name for path in world.runs_dir.iterdir() if path.name != base]
        yield Made(world, base, rerank, None)
    finally:
        patch.undo()


class Copy:
    """A registry of one test with copies of the two records."""

    def __init__(self, made: Made, directory: Path) -> None:
        self.made = made
        self.runs = directory
        if made.problem is not None:
            return
        for run in (made.base, made.rerank):
            shutil.copytree(made.world.runs_dir / run, directory / run)
        self.sets = made.world.root / "data" / "sets"

    def __getattribute__(self, name):
        # A test fails, rather than errs, when the two runs could not be made.
        made = object.__getattribute__(self, "made")
        if made.problem is not None and name not in ("made", "runs"):
            pytest.fail(made.problem, pytrace=False)
        return object.__getattribute__(self, name)

    def run_document(self, run: str | None = None) -> dict:
        file = self.runs / (run or self.made.rerank) / "run.json"
        return json.loads(file.read_text(encoding="utf-8"))

    def change_run(self, change) -> None:
        document = self.run_document()
        change(document)
        file = self.runs / self.made.rerank / "run.json"
        file.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    def entries(self, run: str | None = None) -> list[dict]:
        file = self.runs / (run or self.made.rerank) / "results.jsonl"
        return [json.loads(line) for line in file.read_text(encoding="utf-8").split("\n") if line]

    def change_entry(self, question: str, change) -> None:
        entries = self.entries()
        (entry,) = [entry for entry in entries if entry["question_id"] == question]
        change(entry)
        file = self.runs / self.made.rerank / "results.jsonl"
        text = "".join(json.dumps(found, ensure_ascii=False) + "\n" for found in entries)
        file.write_text(text, encoding="utf-8")

    def differences(self, run: str | None = None) -> list[str]:
        runs = importlib.import_module("wixqa_rag.runs")
        examination = runs.examine(
            run or self.made.rerank, self.runs, self.sets, baselines_dir=self.runs
        )
        return list(examination.differences)


@pytest.fixture
def copy(made, tmp_path) -> Copy:
    return Copy(made, tmp_path / "runs")


def of_question(differences: list[str], question: str) -> list[str]:
    return [text for text in differences if text.startswith(f"{question}: ")]


# =============================================================================================
# The records as they are made
# =============================================================================================


def test_the_record_of_the_run_with_the_recipe_passes_its_check(copy):
    """The record that `run make` writes for the run of AC-001 passes the check: every
    generation list is the first 3 of its reranked order (FR-009; AC-001, `record check:
    passed`)."""
    assert copy.differences() == []
    document = copy.run_document()
    assert document["config"]["reranking"]["enabled"] == "stand-in-rerank-n6"
    assert document["reranking_recipe"]["name"] == "stand-in-rerank-n6"


def test_a_record_without_a_recipe_is_not_examined_for_difference_21(copy):
    """data-model.md: difference 21 is "for a run whose `config.reranking.enabled` is a
    string". The record of the first run has `false`, no `reranking_recipe`, no scores and no
    `reranked`, and passes."""
    base = copy.made.base
    document = copy.run_document(base)
    assert document["config"]["reranking"]["enabled"] is False
    assert "reranking_recipe" not in document
    assert copy.differences(base) == []


# =============================================================================================
# The record of the run: `reranking_recipe`
# =============================================================================================


def test_a_record_without_reranking_recipe_is_reported(copy):
    copy.change_run(lambda document: document.pop("reranking_recipe"))
    found = [text for text in copy.differences() if "reranking_recipe" in text]
    assert found, f"difference 21: `reranking_recipe` is absent; got {copy.differences()}"


def test_a_recipe_of_another_name_than_the_config_is_reported(copy):
    def other_name(document):
        document["reranking_recipe"]["name"] = "stand-in-rerank-n2"

    copy.change_run(other_name)
    found = [text for text in copy.differences() if "reranking_recipe" in text]
    assert found, (
        "difference 21: the `name` of `reranking_recipe` is not `config.reranking.enabled`; "
        f"got {copy.differences()}"
    )


# =============================================================================================
# An entry
# =============================================================================================


def test_a_retrieved_list_of_more_than_n_items_is_reported_with_its_question(copy):
    """A retrieved list of 7 items, with `candidates` 6."""

    def seventh(entry):
        entry["retrieved_list"].append("hx-001")
        entry["retrieved"].append(
            {"article_id": "hx-001", "passage_no": 1, "similarity": 0.0, "score": 0.5}
        )

    copy.change_entry("hxa-003", seventh)
    assert of_question(copy.differences(), "hxa-003"), copy.differences()


def test_a_retrieved_item_without_a_score_is_reported_with_its_question(copy):
    copy.change_entry("hxa-003", lambda entry: entry["retrieved"][5].pop("score"))
    assert of_question(copy.differences(), "hxa-003"), copy.differences()


@pytest.mark.parametrize("how", ["null", "absent"])
def test_an_entry_with_a_generation_list_and_no_reranked_is_reported(copy, how):
    def no_reranked(entry):
        if how == "null":
            entry["reranked"] = None
        else:
            entry.pop("reranked")

    copy.change_entry("hxa-003", no_reranked)
    assert of_question(copy.differences(), "hxa-003"), copy.differences()


def test_a_generation_list_that_is_not_the_first_k_is_reported_in_the_words_of_the_model(copy):
    """AC-003's case, here without the store: the generation list of `hxa-002` is the first
    three of the search, not of its reranked order."""

    def first_of_the_search(entry):
        entry["generation_list"] = ["hx-003", "hx-001", "hx-004"]

    copy.change_entry("hxa-002", first_of_the_search)
    assert f"hxa-002: {ORDER}" in copy.differences(), copy.differences()


def test_scores_that_give_another_order_are_reported(copy):
    """The order is restored from the recorded scores: a score that puts `hx-002` (fourth of
    the search) first makes the recorded generation list of `hxa-003` wrong."""

    def higher(entry):
        assert entry["retrieved"][3]["article_id"] == "hx-002"
        entry["retrieved"][3]["score"] = 10.0

    copy.change_entry("hxa-003", higher)
    assert f"hxa-003: {ORDER}" in copy.differences(), copy.differences()


def test_equal_scores_are_ordered_by_the_retrieved_list(copy):
    """FR-003: equal scores, the earlier candidate first. Every score of `hxa-003` made equal,
    in `retrieved` and in `reranked`: the first three of the search are its generation list,
    so the record still passes."""

    def equal(entry):
        for item in entry["retrieved"]:
            item["score"] = 1.0
        for item in entry["reranked"]:
            item["score"] = 1.0

    copy.change_entry("hxa-003", equal)
    assert copy.differences() == []


def test_equal_scores_that_contradict_the_recorded_order_are_reported(copy):
    """Every score of `hxa-001` made equal: its reranked order is then that of the search,
    `hx-001`, `hx-002`, `hx-003`, and its recorded generation list `hx-002`, `hx-003`,
    `hx-004` is not the first 3 of it."""

    def equal(entry):
        for item in entry["retrieved"]:
            item["score"] = 1.0
        for item in entry["reranked"]:
            item["score"] = 1.0

    copy.change_entry("hxa-001", equal)
    assert f"hxa-001: {ORDER}" in copy.differences(), copy.differences()


@pytest.mark.parametrize(
    ("field", "value"),
    [("retrieved_position", 1), ("score", 9.0), ("passage_no", 1), ("article_id", "hx-005")],
)
def test_reranked_that_does_not_name_the_candidates_with_their_scores_and_positions(
    copy, field, value
):
    """data-model.md: "`reranked` does not name those candidates with their scores and
    positions". The second passage of `reranked` of `hxa-001` changed in one field."""

    def wrong(entry):
        entry["reranked"][1][field] = value

    copy.change_entry("hxa-001", wrong)
    assert of_question(copy.differences(), "hxa-001"), copy.differences()


def test_reranked_in_another_order_is_reported(copy):
    def swapped(entry):
        entry["reranked"][0], entry["reranked"][1] = entry["reranked"][1], entry["reranked"][0]

    copy.change_entry("hxa-001", swapped)
    assert of_question(copy.differences(), "hxa-001"), copy.differences()


def test_only_the_changed_question_is_named(copy):
    """Each difference is reported with its question: a change of `hxa-001` names no other
    question for its order."""

    def equal(entry):
        for item in entry["retrieved"]:
            item["score"] = 1.0
        for item in entry["reranked"]:
            item["score"] = 1.0

    copy.change_entry("hxa-001", equal)
    named = [text for text in copy.differences() if text.endswith("reranked order")]
    assert named == [f"hxa-001: {ORDER}"], copy.differences()

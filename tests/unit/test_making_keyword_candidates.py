"""A run with the keyword candidates `fts-top10-v1`, made and checked
(specs/019-exp-keyword-candidates: spec.md, FR-004, FR-006 and FR-007): `making.command` and
`runs.examine`, on the example with stand-ins, without the store, as
tests/unit/test_making_selection.py makes its runs.

The store is replaced as in `RerankWorld`, and further: the dense search returns the
`top_k` nearest passages of the example index; the keyword search returns the six passages of
the index in the reverse order of their similarity, at most `n`; the keyword side is a
`store.KeywordSide` of the six passages. The stand-in recipe `stand-in-rerank-n2` asks for 2
dense candidates, so every question has 4 added keyword candidates.

Three runs are made once for this module, each of `harness-rerank.json` with the recipe
`stand-in-rerank-n2`, k = 2 and short limits: `base`; `keyword`, with
`retrieval.keyword_candidates` `fts-top10-v1`, with `base` as its baseline; `both`, with the
setting and `retrieval.selection` `articles-v1`, with no baseline.

Covers:

- FR-004: `run.json` records `keyword_candidates` and the keyword side; the result line
  `keyword candidates:` is printed; every entry with a retrieved list has
  `keyword_candidates`;
- FR-006: the experiment run names `retrieval.keyword_candidates`, `null` ->
  `"fts-top10-v1"`, as its one change;
- FR-007: the records pass their check (differences 21 and 23 allow the added candidates);
  the check reports a record without `keyword_candidates` in `run.json`, an entry without
  `keyword_candidates`, items that do not name passages of the retrieved list at their
  positions, keyword places that are not 1 to n, added candidates out of their place at the
  end of the retrieved list, more passages that are not added than the recipe's candidates,
  and a passage retrieved twice.

What fails before the feature is implemented: a config with `retrieval.keyword_candidates` is
refused, so no run is made.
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
from _skeleton_helpers import make_checkout, nearest

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
NAME = "fts-top10-v1"


@dataclass
class Made:
    world: RerankWorld | None
    runs: dict
    outputs: dict
    problem: str | None


def settle_keyword_side(patch) -> None:
    store = importlib.import_module("wixqa_rag.store")

    def keyword_search(connection, index, question, vector, n, time_left):
        rows = list(reversed(nearest(vector, 6)))[:n]
        return [
            (article, number, text, 1.0 / place, similarity)
            for place, (article, number, text, similarity) in enumerate(rows, 1)
        ]

    patch.setattr(
        store,
        "make_keyword_side",
        lambda connection, index: store.KeywordSide(6, 6, 0, 0, 0, "17.0"),
    )
    patch.setattr(store, "keyword_search", keyword_search)
    patch.setattr(store, "drop_keyword_side", lambda connection: None)


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    root = tmp_path_factory.mktemp("keyword") / "repository-root"
    root.mkdir()
    shutil.copyfile(REPOSITORY_ROOT / "dataset.json", root / "dataset.json")
    world = RerankWorld(root)
    make_checkout(root, ignore=("data/",))
    patch = pytest.MonkeyPatch()
    runs, outputs = {}, {}
    try:
        try:
            world.settle(patch)
            settle_keyword_side(patch)
        except (ImportError, AttributeError) as error:
            yield Made(None, {}, {}, f"a part of the pipeline does not exist: {error}")
            return
        making = importlib.import_module("wixqa_rag.making")
        for name, keyword, selected, baseline in (
            ("base", False, False, None),
            ("keyword", True, False, "base"),
            ("both", True, True, None),
        ):
            config_file = world.quick_config("harness-rerank")
            document = json.loads((world.root / config_file).read_text(encoding="utf-8"))
            document["name"] = f"keyword-{name}"
            document["reranking"]["enabled"] = "stand-in-rerank-n2"
            document["retrieval"]["top_k"] = 2
            if selected:
                document["retrieval"]["selection"] = "articles-v1"
            if keyword:
                document["retrieval"]["keyword_candidates"] = NAME
            config_file = world.write_config(document)
            output = io.StringIO()
            options = {} if baseline is None else {"baseline": runs[baseline]}
            with contextlib.redirect_stdout(output):
                exit_code = making.command(
                    **world.arguments(config_file=config_file, name=name), **options
                )
            outputs[name] = output.getvalue()
            if exit_code != 0:
                yield Made(
                    None, runs, outputs, f"the run {name} was not made:\n{output.getvalue()}"
                )
                return
            (runs[name],) = [
                path.name for path in world.runs_dir.iterdir() if path.name not in runs.values()
            ]
        yield Made(world, runs, outputs, None)
    finally:
        patch.undo()


class Copy:
    def __init__(self, made: Made, directory: Path) -> None:
        if made.problem is not None:
            pytest.fail(made.problem, pytrace=False)
        self.made = made
        self.runs = directory
        for run in made.runs.values():
            shutil.copytree(made.world.runs_dir / run, directory / run)
        self.sets = made.world.root / "data" / "sets"

    def run_document(self, name: str) -> dict:
        file = self.runs / self.made.runs[name] / "run.json"
        return json.loads(file.read_text(encoding="utf-8"))

    def write_run_document(self, name: str, document: dict) -> None:
        file = self.runs / self.made.runs[name] / "run.json"
        file.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    def entries(self, name: str) -> list[dict]:
        file = self.runs / self.made.runs[name] / "results.jsonl"
        return [json.loads(line) for line in file.read_text(encoding="utf-8").split("\n") if line]

    def change_entry(self, name: str, change) -> str:
        """Change the first entry with a generation list; return its question."""
        entries = self.entries(name)
        entry = next(found for found in entries if found.get("generation_list"))
        change(entry)
        file = self.runs / self.made.runs[name] / "results.jsonl"
        text = "".join(json.dumps(found, ensure_ascii=False) + "\n" for found in entries)
        file.write_text(text, encoding="utf-8")
        return entry["question_id"]

    def differences(self, name: str) -> list[str]:
        runs = importlib.import_module("wixqa_rag.runs")
        examination = runs.examine(
            self.made.runs[name], self.runs, self.sets, baselines_dir=self.runs
        )
        return list(examination.differences)


@pytest.fixture
def copy(made, tmp_path) -> Copy:
    return Copy(made, tmp_path / "runs")


# --- The records as they are made ---------------------------------------------------------------


def test_the_records_pass_their_check(copy):
    assert copy.differences("keyword") == []
    assert copy.differences("both") == []


def test_run_json_records_the_keyword_candidates_and_the_keyword_side(copy):
    document = copy.run_document("keyword")
    assert (
        document["keyword_candidates"]
        == importlib.import_module("wixqa_rag.keywordcandidates").document()
    )
    assert document["keyword_side"]["method"] == NAME
    assert document["keyword_side"]["passages"] == 6
    assert "keyword_candidates" not in copy.run_document("base")
    assert "keyword_side" not in copy.run_document("base")


def test_the_result_line_names_the_keyword_candidates(made):
    if made.problem is not None:
        pytest.fail(made.problem, pytrace=False)
    assert (
        "keyword candidates: fts-top10-v1, the first 10 passages of the keyword search, "
        "those not among the 2 dense candidates added after them"
    ) in made.outputs["keyword"]


def test_the_experiment_names_the_setting_as_its_one_change(copy, made):
    experiment = copy.run_document("keyword")["config"]["experiment"]
    assert experiment["parameter"] == "retrieval.keyword_candidates"
    assert experiment["baseline_value"] is None
    assert experiment["value"] == NAME
    assert (
        'changed parameter: retrieval.keyword_candidates, null -> "fts-top10-v1"'
        in (made.outputs["keyword"])
    )


def test_every_retrieved_list_holds_the_dense_and_the_added_candidates(copy):
    for name in ("keyword", "both"):
        for entry in copy.entries(name):
            if entry["retrieved_list"] is None:
                assert entry["keyword_candidates"] is None
                continue
            assert len(entry["retrieved_list"]) == 6, entry["question_id"]
            added = [item for item in entry["keyword_candidates"] if item["added"]]
            assert [item["retrieved_position"] for item in added] == [3, 4, 5, 6]


def test_the_base_run_has_no_keyword_candidates(copy):
    assert all("keyword_candidates" not in entry for entry in copy.entries("base"))


# --- The check reports a record that breaks the rule --------------------------------------------


def test_a_record_without_keyword_candidates_in_run_json_is_reported(copy):
    document = copy.run_document("keyword")
    document.pop("keyword_candidates")
    copy.write_run_document("keyword", document)
    assert (
        "run.json lacks the field keyword_candidates of the keyword candidates fts-top10-v1"
    ) in copy.differences("keyword")


def test_an_entry_without_keyword_candidates_is_reported(copy):
    question = copy.change_entry("keyword", lambda entry: entry.pop("keyword_candidates"))
    assert f"{question}: the entry has a retrieved list and no keyword_candidates" in (
        copy.differences("keyword")
    )


def test_an_item_at_a_wrong_position_is_reported(copy):
    def change(entry):
        entry["keyword_candidates"][0]["retrieved_position"] = 1 + (
            entry["keyword_candidates"][0]["retrieved_position"] % 6
        )

    question = copy.change_entry("keyword", change)
    assert (
        f"{question}: keyword_candidates does not name passages of the retrieved list at their "
        "positions"
    ) in copy.differences("keyword")


def test_keyword_places_that_are_not_one_to_n_are_reported(copy):
    def change(entry):
        entry["keyword_candidates"][0]["keyword_place"] = 7

    question = copy.change_entry("keyword", change)
    assert f"{question}: the keyword places of keyword_candidates are not 1 to 6" in (
        copy.differences("keyword")
    )


def test_added_candidates_out_of_their_keyword_order_are_reported(copy):
    def change(entry):
        for field in ("retrieved", "retrieved_list"):
            entry[field][2], entry[field][3] = entry[field][3], entry[field][2]
        for item in entry["keyword_candidates"]:
            if item["retrieved_position"] in (3, 4):
                item["retrieved_position"] = 7 - item["retrieved_position"]

    question = copy.change_entry("keyword", change)
    assert (
        f"{question}: the added keyword candidates are not the last 4 passages of the retrieved "
        "list, in their keyword order"
    ) in copy.differences("keyword")


def test_more_passages_not_added_than_the_candidates_of_the_recipe_are_reported(copy):
    def change(entry):
        first = next(item for item in entry["keyword_candidates"] if item["added"])
        first["added"] = False

    question = copy.change_entry("keyword", change)
    assert (
        f"{question}: the retrieved list holds 3 passages that are not added keyword "
        "candidates, more than the 2 candidates of the recipe stand-in-rerank-n2"
    ) in copy.differences("keyword")


def test_a_passage_retrieved_twice_is_reported(copy):
    def change(entry):
        entry["retrieved"].append(dict(entry["retrieved"][0]))
        entry["retrieved_list"].append(entry["retrieved_list"][0])

    question = copy.change_entry("keyword", change)
    found = copy.differences("keyword")
    assert any(
        text.startswith(f"{question}: the retrieved list holds the passage ")
        and text.endswith(" twice")
        for text in found
    ), found

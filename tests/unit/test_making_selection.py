"""A run with the selection `articles-v1`, made and checked (specs/014-exp-article-selection:
spec.md, FR-005, FR-007 and FR-008; plan.md, "The record" and "The check of a run record:
difference 23"): `making.command` and `runs.examine`, on the example with stand-ins, without
the store, as tests/unit/test_runs_difference_21.py makes its runs.

Three runs are made once for this module: `base` of `harness.json`; `select`, of
`harness.json` with `retrieval.selection` `articles-v1`, with `base` as its baseline, so an
experiment run whose one change is `retrieval.selection`; and `both`, of `harness-rerank.json`
(the stand-in reranker of spec 7) with the selection, with no baseline. All three have the
short limits of `World.quick_config`. Each test copies the records into a registry of
its own and may change the copy by hand.

Covers:

- FR-005: `run.json` of a run with the selection has `selection`, the recipe as the run
  carried it out, with the candidates the search was asked for (the reranker's with one);
  the result line `selection:` is printed; every entry has `selected`;
- FR-007: the experiment run names `retrieval.selection`, `null` -> `"articles-v1"`, as its
  one change;
- FR-003 on real records: no generation list holds a `feature_request` article (`hx-005`) or
  an article twice;
- FR-008: the records pass their check; the check reports a record whose `selection` is
  missing, an entry whose `selected` does not name passages of the retrieved list at their
  positions, a generation list that is not the articles of `selected`, an article selected
  twice, more than k passages, a later passage of an article selected in place of its first,
  passages out of the order of the candidates, and, with a reranker, `reranked` that does not
  name the selected passages with their scores.

What fails before the feature is implemented: a config with `retrieval.selection` is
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
from _skeleton_helpers import make_checkout

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]


@dataclass
class Made:
    world: RerankWorld | None
    runs: dict
    outputs: dict
    problem: str | None


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    root = tmp_path_factory.mktemp("selection") / "repository-root"
    root.mkdir()
    shutil.copyfile(REPOSITORY_ROOT / "dataset.json", root / "dataset.json")
    world = RerankWorld(root)
    make_checkout(root, ignore=("data/",))
    patch = pytest.MonkeyPatch()
    runs, outputs = {}, {}
    try:
        try:
            world.settle(patch)
        except ImportError as error:
            yield Made(None, {}, {}, f"a module of the pipeline does not exist: {error}")
            return
        making = importlib.import_module("wixqa_rag.making")
        for name, source, selected, baseline in (
            ("base", "harness", False, None),
            ("select", "harness", True, "base"),
            ("both", "harness-rerank", True, None),
        ):
            config_file = world.quick_config(source)
            if selected:
                document = json.loads((world.root / config_file).read_text(encoding="utf-8"))
                document["name"] = f"{source}-select-quick"
                document["retrieval"]["selection"] = "articles-v1"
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
        """Change the first entry with a generation list of two passages or more; return its
        question."""
        entries = self.entries(name)
        (entry,) = [found for found in entries if len(found.get("generation_list") or []) >= 2][:1]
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


SELECTION_DOCUMENT = {
    "name": "articles-v1",
    "candidates": 50,
    "dropped_article_types": ["feature_request"],
    "per_article": "first-passage",
    "to_generation": "first-top_k",
}


# --- The records as they are made ---------------------------------------------------------------


def test_the_records_pass_their_check(copy):
    assert copy.differences("select") == []
    assert copy.differences("both") == []


def test_run_json_records_the_selection(copy):
    assert copy.run_document("select")["selection"] == SELECTION_DOCUMENT
    # With a reranker the candidates are those of its recipe, six for the stand-in.
    assert copy.run_document("both")["selection"] == SELECTION_DOCUMENT | {"candidates": 6}
    assert "selection" not in copy.run_document("base")


def test_the_result_line_names_the_selection(made):
    if made.problem is not None:
        pytest.fail(made.problem, pytrace=False)
    assert (
        "selection: articles-v1, 50 candidates, dropped article types feature_request, "
        "first passage of each article, first 3 to generation"
    ) in made.outputs["select"]


def test_the_experiment_names_retrieval_selection_as_its_one_change(copy):
    experiment = copy.run_document("select")["config"]["experiment"]
    assert experiment["parameter"] == "retrieval.selection"
    assert experiment["baseline_value"] is None
    assert experiment["value"] == "articles-v1"


def test_no_generation_list_holds_a_feature_request_or_an_article_twice(copy):
    for name in ("select", "both"):
        for entry in copy.entries(name):
            listed = entry["generation_list"]
            if listed is None:
                assert entry["selected"] is None
                continue
            assert "hx-005" not in listed, entry["question_id"]
            assert len(listed) == len(set(listed)), entry["question_id"]
            assert [item["article_id"] for item in entry["selected"]] == listed


def test_the_retrieved_list_holds_every_passage_of_the_example(copy):
    """The selection asks for 50 candidates; the example index has six passages."""
    for entry in copy.entries("select"):
        if entry["retrieved_list"] is not None:
            assert len(entry["retrieved_list"]) == 6


def test_the_base_run_has_no_selected(copy):
    assert all("selected" not in entry for entry in copy.entries("base"))


# --- The check reports a record that breaks the selection ---------------------------------------


def test_a_record_without_selection_in_run_json_is_reported(copy):
    document = copy.run_document("select")
    document.pop("selection")
    copy.write_run_document("select", document)
    assert "run.json lacks the field selection of the selection articles-v1" in copy.differences(
        "select"
    )


def test_selected_that_does_not_name_a_retrieved_passage_at_its_position_is_reported(copy):
    def change(entry):
        entry["selected"][0]["retrieved_position"] += 1

    question = copy.change_entry("select", change)
    assert (
        f"{question}: selected does not name passages of the retrieved list at their positions"
        in copy.differences("select")
    )


def test_an_entry_with_a_generation_list_and_no_selected_is_reported(copy):
    question = copy.change_entry("select", lambda entry: entry.pop("selected"))
    assert f"{question}: the entry has a generation list and no selected" in copy.differences(
        "select"
    )


def test_a_generation_list_that_is_not_the_articles_of_selected_is_reported(copy):
    def change(entry):
        entry["generation_list"] = list(reversed(entry["generation_list"]))

    question = copy.change_entry("select", change)
    assert f"{question}: the generation list is not the articles of selected" in copy.differences(
        "select"
    )


def test_selected_out_of_the_order_of_the_candidates_is_reported(copy):
    def change(entry):
        entry["selected"] = list(reversed(entry["selected"]))
        entry["generation_list"] = [item["article_id"] for item in entry["selected"]]

    question = copy.change_entry("select", change)
    assert f"{question}: selected is not in the order of its candidates" in copy.differences(
        "select"
    )


def test_an_article_selected_twice_is_reported(copy):
    def change(entry):
        entry["selected"] = [entry["selected"][0], entry["selected"][0]]
        entry["generation_list"] = [item["article_id"] for item in entry["selected"]]

    question = copy.change_entry("select", change)
    article = copy.entries("select")
    found = copy.differences("select")
    assert any(
        text.startswith(f"{question}: selected names the article ") and text.endswith(" twice")
        for text in found
    ), (found, article)


def test_more_than_k_selected_is_reported(copy):
    def change(entry):
        positions = [item["retrieved_position"] for item in entry["selected"]]
        extra = [
            position
            for position in range(1, len(entry["retrieved"]) + 1)
            if position not in positions
            and entry["retrieved"][position - 1]["article_id"] not in entry["generation_list"]
        ]
        chosen = sorted([*positions, *extra])[:4]
        entry["selected"] = [
            {
                "article_id": entry["retrieved"][position - 1]["article_id"],
                "passage_no": entry["retrieved"][position - 1]["passage_no"],
                "retrieved_position": position,
            }
            for position in chosen
        ]
        entry["generation_list"] = [item["article_id"] for item in entry["selected"]]

    question = copy.change_entry("select", change)
    assert f"{question}: selected has 4 passages, more than k = 3" in copy.differences("select")


def test_a_later_passage_of_an_article_in_place_of_its_first_is_reported(copy):
    """A retrieved list is changed so that the selected article stands earlier with another
    passage: the selected passage is then not the first of its article."""

    def change(entry):
        first = entry["selected"][0]
        position = first["retrieved_position"]
        earlier = dict(entry["retrieved"][position - 1])
        earlier["passage_no"] = first["passage_no"] + 1
        entry["retrieved"].insert(0, earlier)
        entry["retrieved_list"].insert(0, earlier["article_id"])
        for item in entry["selected"]:
            item["retrieved_position"] += 1

    question = copy.change_entry("select", change)
    found = copy.differences("select")
    assert any(
        text.startswith(f"{question}: selected does not name the first passage of the article ")
        for text in found
    ), found


def test_with_a_reranker_reranked_that_does_not_name_the_selected_passages_is_reported(copy):
    def change(entry):
        entry["reranked"][0]["score"] = entry["reranked"][0]["score"] + 100

    question = copy.change_entry("both", change)
    assert (
        f"{question}: reranked does not name the selected candidates with their scores and "
        "positions"
    ) in copy.differences("both")


def test_with_a_reranker_selected_out_of_the_reranked_order_is_reported(copy):
    def change(entry):
        entry["selected"] = list(reversed(entry["selected"]))
        entry["generation_list"] = [item["article_id"] for item in entry["selected"]]
        scores = {item["retrieved_position"]: item["score"] for item in entry["reranked"]}
        entry["reranked"] = [
            {
                "article_id": item["article_id"],
                "passage_no": item["passage_no"],
                "score": scores[item["retrieved_position"]],
                "retrieved_position": item["retrieved_position"],
            }
            for item in entry["selected"]
        ]

    question = copy.change_entry("both", change)
    assert f"{question}: selected is not in the order of its candidates" in copy.differences("both")

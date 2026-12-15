"""A run with the setting `retrieval.queries`, made and checked (specs/017-exp-query-decomposition:
spec.md, FR-006, FR-008 to FR-010; plan.md, "The record", "The bounds and the budget" and "The
check of a run record: difference 24"): `making.command` and `runs.examine`, on the example
with stand-ins, without the store, as tests/unit/test_making_selection.py makes its runs.

The generator of the stand-ins answers the decomposition of one question,
`How do I connect a domain that I already own to my site?`, with two queries, that question
and `How do I create a mailbox that uses my own domain name?`; for every other question it
gives the prescribed answer, which is not JSON, so those questions fall back to the question
itself.

Two runs are made once for this module: `base` of `harness.json`, and `queries`, of
`harness.json` with `retrieval.queries` `decompose-luna-v1`, with `base` as its baseline. Each
test copies the records into a registry of its own and may change the copy.

Covers:

- FR-006: every asked entry has `queries` with the cost of the decomposition; `run.json` has
  `queries`, the recipe with the totals of the run; the cost of an entry holds the
  decomposition;
- FR-008: the bound of an embedding call covers the queries; the bound of a generation call
  covers the decomposition call; the result lines name the setting;
- FR-009: the experiment run names `retrieval.queries`, `null` -> `"decompose-luna-v1"`, as
  its one change;
- FR-010: the record passes its check; the check reports a record without `queries`, totals
  that are not the sums of the entries, an entry with a retrieved list and no `queries`,
  `query_places` of the wrong length, a retrieved list out of its merged order, and a cost of
  the decomposition that its tokens do not give.

What fails before the feature is implemented: a config with `retrieval.queries` is refused, so
no run is made.
"""

import contextlib
import importlib
import io
import json
import shutil
from dataclasses import dataclass
from pathlib import Path

import pytest
from _skeleton_helpers import World, make_checkout

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
DECOMPOSED = "How do I connect a domain that I already own to my site?"
SECOND = "How do I create a mailbox that uses my own domain name?"


class QueriesWorld(World):
    """`World`, whose stand-in generator answers the decomposition of `DECOMPOSED`."""

    def _count_model_calls(self, monkeypatch) -> None:
        standin = importlib.import_module("wixqa_rag.standin")
        real_read = standin.read

        class Decomposing:
            def __init__(self, real) -> None:
                self._real = real
                self.model = real.model

            def generate(self, instructions, message, time_left):
                queries = importlib.import_module("wixqa_rag.queries")
                reply = self._real.generate(instructions, message, time_left)
                if instructions == queries.INSTRUCTIONS and message == DECOMPOSED:
                    text = json.dumps({"queries": [DECOMPOSED, SECOND]})
                    return type(reply)(**{**reply.__dict__, "text": text, "output_tokens": 20})
                return reply

        def read(directory):
            stand_ins = real_read(directory)
            real_generator = stand_ins.generator
            stand_ins.generator = lambda service_tier: Decomposing(real_generator(service_tier))
            return stand_ins

        monkeypatch.setattr(standin, "read", read)


@dataclass
class Made:
    world: QueriesWorld | None
    runs: dict
    outputs: dict
    problem: str | None


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    root = tmp_path_factory.mktemp("queries") / "repository-root"
    root.mkdir()
    shutil.copyfile(REPOSITORY_ROOT / "dataset.json", root / "dataset.json")
    world = QueriesWorld(root)
    make_checkout(root, ignore=("data/",))
    patch = pytest.MonkeyPatch()
    runs, outputs = {}, {}
    try:
        world.settle(patch)
        making = importlib.import_module("wixqa_rag.making")
        for name, with_queries, baseline in (("base", False, None), ("queries", True, "base")):
            config_file = world.quick_config("harness")
            if with_queries:
                document = json.loads((world.root / config_file).read_text(encoding="utf-8"))
                document["name"] = "harness-queries-quick"
                document["retrieval"]["queries"] = "decompose-luna-v1"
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

    def file(self, name: str, part: str) -> Path:
        return self.runs / self.made.runs[name] / part

    def run_document(self, name: str) -> dict:
        return json.loads(self.file(name, "run.json").read_text(encoding="utf-8"))

    def write_run_document(self, name: str, document: dict) -> None:
        text = json.dumps(document, indent=2, ensure_ascii=False) + "\n"
        self.file(name, "run.json").write_text(text, encoding="utf-8")

    def entries(self, name: str) -> list[dict]:
        text = self.file(name, "results.jsonl").read_text(encoding="utf-8")
        return [json.loads(line) for line in text.split("\n") if line]

    def change_entry(self, name: str, choose, change) -> str:
        entries = self.entries(name)
        (entry,) = [found for found in entries if choose(found)][:1]
        change(entry)
        text = "".join(json.dumps(found, ensure_ascii=False) + "\n" for found in entries)
        self.file(name, "results.jsonl").write_text(text, encoding="utf-8")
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


def decomposed(entry: dict) -> bool:
    return bool(entry.get("queries")) and entry["queries"]["decomposed"]


def with_list(entry: dict) -> bool:
    return entry.get("retrieved_list") is not None and len(entry["retrieved_list"]) >= 2


# --- The records as they are made ---------------------------------------------------------------


def test_the_records_pass_their_check(copy):
    assert copy.differences("base") == []
    assert copy.differences("queries") == []


def test_the_experiment_names_retrieval_queries_as_its_one_change(copy):
    experiment = copy.run_document("queries")["config"]["experiment"]
    assert experiment["parameter"] == "retrieval.queries"
    assert experiment["baseline_value"] is None
    assert experiment["value"] == "decompose-luna-v1"


def test_every_asked_entry_records_its_queries_with_their_cost(copy):
    metrics = importlib.import_module("wixqa_rag.metrics")
    prices = copy.run_document("queries")["config"]["prices"]
    entries = copy.entries("queries")
    asked = [entry for entry in entries if entry["status"] != "not_asked"]
    assert asked
    for entry in asked:
        found = entry["queries"]
        if found is None:
            # Its time ended during the decomposition: nothing was retrieved.
            assert entry["retrieved_list"] is None, entry["question_id"]
            continue
        assert list(found) == [
            "queries",
            "decomposed",
            "fallback",
            "input_tokens",
            "output_tokens",
            "cost_usd",
        ]
        if found["input_tokens"] is not None:
            tokens = [
                {
                    "model": "stand-in-generation",
                    "input_tokens": found["input_tokens"],
                    "output_tokens": found["output_tokens"],
                }
            ]
            assert found["cost_usd"] == metrics.entry_cost(tokens, prices)
    (two,) = [entry for entry in entries if decomposed(entry)]
    assert two["queries"]["queries"] == [DECOMPOSED, SECOND]
    assert all(len(item["query_places"]) == 2 for item in two["retrieved"])
    for entry in asked:
        if not decomposed(entry) and entry["queries"] is not None:
            assert entry["queries"]["fallback"] == "the reply is not a JSON object" or (
                entry["queries"]["fallback"].startswith("the call failed: ")
            )


def test_the_decomposition_is_part_of_the_calls_and_the_cost(copy):
    base = {entry["question_id"]: entry for entry in copy.entries("base")}
    for entry in copy.entries("queries"):
        if entry["status"] == "answered" and base[entry["question_id"]]["status"] == "answered":
            assert entry["model_calls"] == base[entry["question_id"]]["model_calls"] + 1
            assert entry["cost_usd"] > base[entry["question_id"]]["cost_usd"]


def test_run_json_records_the_recipe_and_the_totals(copy):
    queries = importlib.import_module("wixqa_rag.queries")
    document = copy.run_document("queries")["queries"]
    entries = [entry for entry in copy.entries("queries") if entry.get("queries")]
    recipe = queries.document(3, "stand-in-generation", "none")
    assert {key: document[key] for key in recipe} == recipe
    assert document["decomposed"] == 1
    assert document["fallbacks"] == len(entries) - 1
    assert document["input_tokens"] == sum(
        entry["queries"]["input_tokens"] or 0 for entry in entries
    )
    assert document["output_tokens"] == sum(
        entry["queries"]["output_tokens"] or 0 for entry in entries
    )
    assert list(document)[-5:] == [
        "decomposed",
        "fallbacks",
        "input_tokens",
        "output_tokens",
        "cost_usd",
    ]
    assert "queries" not in copy.run_document("base")


def test_the_result_lines_name_the_setting(made):
    if made.problem is not None:
        pytest.fail(made.problem, pytrace=False)
    output = made.outputs["queries"]
    assert (
        "queries: decompose-luna-v1, at most 3 queries by stand-in-generation, "
        "3 candidates per query, merged by rrf-c60-v1, the question on a failure"
    ) in output
    assert "bound of a decomposition call: " in output
    assert "bound of a decomposition call: " not in made.outputs["base"]


# --- What the check reports ---------------------------------------------------------------------


def test_the_check_reports_a_record_without_queries(copy):
    document = copy.run_document("queries")
    del document["queries"]
    copy.write_run_document("queries", document)
    assert "run.json lacks the field queries of the setting decompose-luna-v1" in (
        copy.differences("queries")
    )


def test_the_check_reports_totals_that_are_not_the_sums(copy):
    document = copy.run_document("queries")
    document["queries"]["decomposed"] = 7
    copy.write_run_document("queries", document)
    assert "run.json: queries.decomposed 7 is not the sum of the entries, 1" in (
        copy.differences("queries")
    )


def test_the_check_reports_an_entry_without_queries(copy):
    def drop(entry):
        entry["queries"] = None

    question = copy.change_entry("queries", decomposed, drop)
    assert f"{question}: the entry has a retrieved list and no queries" in (
        copy.differences("queries")
    )


def test_the_check_reports_places_of_the_wrong_length(copy):
    def shorten(entry):
        entry["retrieved"][0]["query_places"] = entry["retrieved"][0]["query_places"][:1]

    question = copy.change_entry("queries", decomposed, shorten)
    assert f"{question}: an item of retrieved has no query_places of its 2 queries" in (
        copy.differences("queries")
    )


def test_the_check_reports_a_list_out_of_its_merged_order(copy):
    def swap(entry):
        entry["retrieved"][0]["query_places"], entry["retrieved"][1]["query_places"] = (
            entry["retrieved"][1]["query_places"],
            entry["retrieved"][0]["query_places"],
        )

    question = copy.change_entry("queries", decomposed, swap)
    assert f"{question}: the retrieved list is not in the merged order of its queries" in (
        copy.differences("queries")
    )


def test_the_check_reports_a_cost_that_the_tokens_do_not_give(copy):
    def costlier(entry):
        entry["queries"]["cost_usd"] = 1.0

    question = copy.change_entry(
        "queries", lambda entry: with_list(entry) and entry["queries"]["input_tokens"], costlier
    )
    found = copy.differences("queries")
    assert any(
        text.startswith(f"{question}: queries.cost_usd 1.0, its tokens and the prices give ")
        for text in found
    ), found

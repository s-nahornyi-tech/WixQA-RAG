"""The run and its record (task T059 of spec 3): `command` of `src/wixqa_rag/making.py`, from
the first question to the record in the registry, with doubles for the audit and the store.

Covers:

- spec.md, FR-011 (the questions of the set once each, in the order of the set), FR-013 (one
  run record in the form of spec 2; "The record MUST enter the registry only as a whole and
  only when it passes the run check"), FR-015 (the config in the record), FR-021 (what a run
  has spent: the cost of the reported token counts plus the bound of every call that ended
  without token counts) and FR-029 (the four outcomes; a record that fails its check);
- data-model.md, "The budget of a run", rules 1 to 3, and "`run.json`": `pipeline_config`,
  `budget_usd`, `spent_usd`, `calls_at_bound`, `calls_above_bound`,
  `bound_of_a_question_usd`, `replies_off_price`, `stand_ins`;
- contracts/records.md, "Run record" and "Rejected record"; research.md, section 13;
- contracts/pipeline.md, "`wixqa_rag.making`" and "How `making.command` records a run".

**`Budget.count`.** The contract names `Budget` with `spent`, `calls_at_bound`,
`calls_above_bound`, `covers_a_question()` and `count(call, bound)`, and gives no arguments
for making one. So the three cases that tasks.md names (a call with tokens, a call without
tokens, a call above its bound) are shown on what the command records and prints for runs
that hold such calls: `spent_usd`, `calls_at_bound` and `calls_above_bound` of `run.json`.

The command is typed in a temporary repository root that is a Git checkout, so that the
record can name the commit of the code; `data/` is ignored there, as in the repository. The
doubles are those of `World` in tests/unit/_skeleton_helpers.py. The run on the example uses
a copy of `harness.json` with a time limit of 0.3 seconds, so that the one question whose
generation does not answer in time costs a third of a second. Every expected number is
computed here by hand or from the example files. The documents named are in
specs/003-end-to-end-skeleton/.
"""

import hashlib
import importlib
import json
import re
from fractions import Fraction
from pathlib import Path

import pytest
from _skeleton_helpers import (
    SETS,
    STAND_IN,
    World,
    articles,
    audit_document,
    example_config,
    longest_passage_bytes,
    make_checkout,
    questions,
    read_json,
    read_rows,
    write_json,
)

HARNESS = ["hxa-001", "hxa-002", "hxa-003", "hxa-004", "hxa-005", "hxb-001", "hxb-002", "hxb-003"]
RUN_FIELDS = [
    "run_id",
    "started_at",
    "commit",
    "uncommitted_changes",
    "pipeline_config",
    "stand_ins",
    "budget_usd",
    "spent_usd",
    "bound_of_a_question_usd",
    "calls_at_bound",
    "calls_above_bound",
    "replies_off_price",
    "config",
]
ENTRY_FIELDS = [
    "question_id",
    "status",
    "retrieved_list",
    "generation_list",
    "context",
    "answer",
    "answer_sha256",
    "tokens",
    "cost_usd",
    "latency_seconds",
    "retrieved",
    "sources",
    "model_reported",
    "answer_cut_off",
    "model_calls",
    "reason",
    "generation_usage",
]
# data-model.md, "What the run on the example gives": status, both lists, model calls, cost.
EXAMPLE = {
    "hxa-001": ("answered", ["hx-001", "hx-002", "hx-003"], 2, 0.00121),
    "hxa-002": ("answered", ["hx-003", "hx-001", "hx-004"], 2, 0.00121),
    "hxa-003": ("answered", ["hx-001", "hx-004", "hx-003"], 2, 0.00241),
    "hxa-004": ("no_answer", ["hx-002", "hx-003", "hx-005"], 2, 0.00202),
    "hxa-005": ("error", None, 1, 0.0),
    "hxb-001": ("timeout", ["hx-004", "hx-005", "hx-001"], 2, 0.00001),
    "hxb-002": ("call_limit", ["hx-003", "hx-002", "hx-001"], 4, 0.00001),
    "hxb-003": ("answered", ["hx-006", "hx-001", "hx-002"], 2, 0.00181),
}
# contracts/cli.md, "`run make`": the names of the result lines of a run with stand-ins.
LINES_OF_A_RUN = [
    "run",
    "config",
    "stand-ins",
    "question set",
    "questions",
    "index",
    "audit outcome",
    "bound of an embedding call",
    "bound of a generation call",
    "bound of a question",
    "status, all questions",
    "questions asked",
    "questions not asked",
    "answers cut off",
    "calls counted at their bound",
    "calls above their bound",
    "replies off price",
    "budget_usd",
    "spent_usd",
    "record",
    "record check",
]


@pytest.fixture
def world(temporary_root, monkeypatch):
    """The temporary root as a Git checkout, with its doubles; see `World`."""
    found = World(temporary_root)
    found.commit = make_checkout(temporary_root, ignore=("data/",))
    try:
        found.settle(monkeypatch)
    except ImportError as error:
        found.missing = error
    return found


def typed(world, capsys, **changes):
    """Type the command; it fails while a module of the pipeline does not exist."""
    missing = getattr(world, "missing", None)
    if missing is not None:
        pytest.fail(f"a module of the pipeline does not exist yet: {missing}")
    return world.command(capsys, **changes)


def the_record(world, runs_dir: str = "data/runs") -> tuple[str, Path]:
    """The one directory of the runs directory: the run identifier and its place."""
    (directory,) = [found for found in (world.root / runs_dir).iterdir()]
    return directory.name, directory


def read_record(directory: Path) -> tuple[dict, list[dict], dict]:
    return (
        read_json(directory / "run.json"),
        read_rows(directory / "results.jsonl"),
        read_json(directory / "summary.json"),
    )


def bounds_of(config: dict, version: str = "harness") -> dict[str, Fraction]:
    """data-model.md, "The bounds", computed here from the example files: the bytes of the
    longest question of the set, of the longest passage of the index and of the longest
    article url of the corpus."""

    def size(text: str) -> int:
        return len(text.encode("utf-8"))

    def exact(number) -> Fraction:
        return Fraction(str(number))

    prices = {price["model"]: price for price in config["prices"]}
    of_embedding = prices[config["models"]["embedding"]]
    of_generation = prices[config["models"]["generation"]]
    asked = questions()
    longest_question = max(
        size(asked[question["id"]]["question"])
        for question in read_json(SETS / f"{version}.json")["questions"]
    )
    longest_url = max(size(article["url"]) for article in articles())
    generation_limit = (
        size(config["prompts"]["instructions"])
        + 32
        + config["retrieval"]["top_k"] * (longest_passage_bytes() + longest_url + 16)
        + longest_question
        + 256
    )
    embedding = (
        (longest_question + 16) * exact(of_embedding["usd_per_million_input_tokens"]) / 10**6
    )
    generation = (
        generation_limit * exact(of_generation["usd_per_million_input_tokens"]) / 10**6
        + config["generation"]["max_output_tokens"]
        * exact(of_generation["usd_per_million_output_tokens"])
        / 10**6
    )
    calls = config["limits"]["max_calls"]
    return {
        "embedding": embedding,
        "generation": generation,
        "question": max(embedding + (calls - 1) * generation, calls * embedding),
    }


class ExampleRun:
    """The run of AC-002, with the quick config: its output, its identifier, its place and
    its three documents. The run is made when a test first reads one of them, so that a test
    fails in its own body while the command does not exist."""

    def __init__(self, world, capsys) -> None:
        self._world, self._capsys = world, capsys

    def __getattr__(self, name: str):
        if name.startswith("_"):
            raise AttributeError(name)
        world = self._world
        result = typed(world, self._capsys, config_file=world.quick_config())
        assert result.exit_code == 0, result.stdout
        run_id, directory = the_record(world)
        run, entries, summary = read_record(directory)
        self.__dict__.update(
            exit_code=result.exit_code,
            stdout=result.stdout,
            lines=result.lines,
            last_line=result.last_line,
            value=result.value,
            run_id=run_id,
            directory=directory,
            run=run,
            entries=entries,
            summary=summary,
        )
        return self.__dict__[name]


@pytest.fixture
def example_run(world, capsys):
    return ExampleRun(world, capsys)


# --- A complete run -----------------------------------------------------------------------------


def test_a_complete_run_ends_as_done_with_one_new_record_of_three_files(world, example_run):
    """FR-029: "done, when the record of a complete run was written": exit code 0; contracts/
    cli.md: "After exit codes 0 and 3 it holds one more directory, named by the run
    identifier, with three files." The identifier is the one that the command printed."""
    assert example_run.last_line == "run make: done"
    assert example_run.run_id == example_run.value("run")
    assert re.fullmatch(r"[0-9]{8}T[0-9]{6}Z-harness", example_run.run_id)
    assert sorted(found.name for found in example_run.directory.iterdir()) == [
        "results.jsonl",
        "run.json",
        "summary.json",
    ]
    assert not (world.root / "data" / "rejected-runs").exists()
    assert not (world.root / "evals").exists(), "nothing is written to the study's registry"


def test_the_command_prints_the_result_lines_of_the_contract_in_their_order(world, example_run):
    """contracts/cli.md, "`run make`", the output of a complete run; FR-017: the run
    identifier, the question set with its role, the number of questions, the index, the
    outcome of the audit, the count of each status, the questions asked and not asked, the
    answers cut off, the budget, what the run spent, the calls counted at their bound, and
    the outcome of the run check. AC-002 reads the same values on the real store."""
    names = [line.split(": ", 1)[0] for line in example_run.lines[:-1]]

    assert names == LINES_OF_A_RUN
    for line in (
        "config: harness-quick",
        "stand-ins: stand-in",
        "question set: harness (golden)",
        "questions: 8",
        "index: harness",
        "audit outcome: passed",
        "status, all questions: 8 questions, answered 4, no_answer 1, error 1, timeout 1,"
        " call_limit 1",
        "questions asked: 8",
        "questions not asked: 0",
        "answers cut off: 0",
        "calls counted at their bound: 5",
        "calls above their bound: 0",
        "replies off price: 0",
        "budget_usd: 1.00000000",
        f"record: data/runs/{example_run.run_id}",
        "record check: passed",
    ):
        assert line in example_run.lines, f"the output lacks the line `{line}`"


def test_the_three_bounds_are_printed_before_the_first_question(world, example_run):
    """contracts/cli.md, step 12: "The bounds are computed and printed", with eight digits
    after the decimal point; data-model.md, "The bounds"."""
    expected = bounds_of(example_config("harness"))

    assert example_run.value("bound of an embedding call") == f"{float(expected['embedding']):.8f}"
    assert example_run.value("bound of a generation call") == f"{float(expected['generation']):.8f}"
    assert example_run.value("bound of a question") == f"{float(expected['question']):.8f}"


def test_every_question_is_asked_once_in_the_order_of_the_set(world, example_run):
    """FR-011: the run asks "the questions of the set once each, in the order of the set";
    FR-001: one search per question that reached it. Seven questions were searched for:
    the embedding of `hxa-005` fails before the search."""
    assert example_run.exit_code == 0, "the run is made here"
    vector_of = {
        entry["text"]: entry["vector"]
        for entry in read_json(STAND_IN / "embedding.json")["texts"]
        if "vector" in entry
    }
    asked = questions()

    assert [search["vector"] for search in world.searches] == [
        vector_of[asked[identifier]["question"]]
        for identifier in HARNESS
        if identifier != "hxa-005"
    ]
    assert {search["top_k"] for search in world.searches} == {3}
    assert {search["index"] for search in world.searches} == {"harness"}
    assert world.model_calls.count("embedding") == 8
    assert world.model_calls.count("generation") == 4 + 1 + 1 + 3


# --- `run.json` ---------------------------------------------------------------------------------


def test_run_json_has_the_fields_of_the_contract_in_their_order(world, example_run):
    """tasks.md, T059: "`run.json` has the fields of contracts/records.md": "The five fields
    of spec 2 and eight more, after `uncommitted_changes` and before `config`"; written
    with an indentation of two spaces and a line feed at the end."""
    data = (example_run.directory / "run.json").read_bytes()

    assert list(example_run.run) == RUN_FIELDS
    assert data == (json.dumps(example_run.run, indent=2, ensure_ascii=False) + "\n").encode()


def test_run_json_states_the_identity_of_the_run(world, example_run):
    """FR-014: "The record names the commit of the code"; spec 2's data-model.md, "Run
    identifier": `started_at` is the time part of the identifier."""
    run = example_run.run
    time = example_run.run_id[:16]

    assert run["run_id"] == example_run.run_id
    assert run["started_at"] == (
        f"{time[0:4]}-{time[4:6]}-{time[6:8]}T{time[9:11]}:{time[11:13]}:{time[13:15]}Z"
    )
    assert run["commit"] == world.commit
    assert run["uncommitted_changes"] is True, "the quick config was written after the commit"


def test_run_json_states_the_config_the_budget_and_the_stand_ins(world, example_run):
    """data-model.md, "`run.json`": `pipeline_config` is the `name` of the pipeline config;
    `budget_usd` the budget of the run, 1.00 without a request (FR-018); `stand_ins` is
    `true` when the run was made with stand-ins; `replies_off_price` and `calls_above_bound`
    are expected 0."""
    run = example_run.run

    assert run["pipeline_config"] == "harness-quick"
    assert run["stand_ins"] is True
    assert run["budget_usd"] == 1.0
    assert run["calls_above_bound"] == 0
    assert run["replies_off_price"] == 0


def test_the_config_of_the_record_is_the_file_without_its_name(world, example_run):
    """tasks.md, T059: "with the config of the file without `name`"; data-model.md: "`config`
    holds the fourteen fields: `dataset` and `question_set` as spec 2 defines them, the
    fields of the pipeline config without `name`, and `experiment: null`"; contracts/
    records.md: "in the order of the example, between `question_set` and `experiment`"
    (FR-015)."""
    config = example_run.run["config"]  # The run is made here, and with it its config file.
    of_the_file = read_json(world.root / "configs" / "harness-quick.json")
    assert of_the_file.pop("name") == "harness-quick"
    expected = {
        "dataset": {"name": "harness", "revision": None},
        "question_set": {
            "version": "harness",
            "role": "golden",
            "fingerprint": hashlib.sha256((SETS / "harness.json").read_bytes()).hexdigest(),
        },
        **of_the_file,
        "experiment": None,
    }

    assert config == expected
    assert json.dumps(config) == json.dumps(expected), "the keys in order"
    assert len(config) == 14


def test_what_the_run_spent_is_the_cost_plus_the_bound_of_every_call_without_tokens(
    world, example_run
):
    """tasks.md, T059: "`Budget.count` for a call with tokens, without tokens"; data-model.md,
    "The budget of a run", rules 2 and 3; FR-021. The reported tokens cost 0.00868. Five
    calls ended without token counts and count at their bound: the embedding call of
    `hxa-005`, the generation call of `hxb-001` and the three generation calls of
    `hxb-002`."""
    expected = bounds_of(example_config("harness"))
    spent = Fraction("0.00868") + expected["embedding"] + 4 * expected["generation"]
    run = example_run.run

    assert run["calls_at_bound"] == 5
    assert run["spent_usd"] == float(spent)
    assert run["bound_of_a_question_usd"] == float(expected["question"])
    assert example_run.value("spent_usd") == f"{float(spent):.8f}"
    assert example_run.summary["breakdowns"]["all"]["cost_usd"]["total"] == 0.00868
    assert 0.00868 <= run["spent_usd"] <= run["budget_usd"], "FR-021: never below the cost"


# --- `results.jsonl` ----------------------------------------------------------------------------


def test_the_results_are_in_the_order_of_the_set_one_line_per_question(world, example_run):
    """tasks.md, T059: "`results.jsonl` is in the order of the set" (FR-023); contracts/
    records.md: "The ten fields of spec 2 in their order, then the seven of this feature";
    research.md, section 13: "with the bytes that `json.dumps(entry, ensure_ascii=False)`
    gives"."""
    lines = (example_run.directory / "results.jsonl").read_bytes().splitlines(keepends=True)

    assert [entry["question_id"] for entry in example_run.entries] == HARNESS
    for line, entry in zip(lines, example_run.entries, strict=True):
        assert list(entry) == ENTRY_FIELDS, entry["question_id"]
        assert line == (json.dumps(entry, ensure_ascii=False) + "\n").encode("utf-8")


@pytest.mark.parametrize("question", EXAMPLE)
def test_an_entry_of_the_example_run_is_the_one_of_the_data_model(world, example_run, question):
    """data-model.md, "What the run on the example gives": the status, both lists, the model
    calls and the cost with the prices of `harness.json`; the cost is computed by the caller
    of the pipeline from the tokens (contracts/pipeline.md, `Outcome`)."""
    status, lists, calls, cost = EXAMPLE[question]
    entry = example_run.entries[HARNESS.index(question)]

    assert entry["status"] == status
    assert entry["retrieved_list"] == lists
    assert entry["generation_list"] == lists
    assert entry["model_calls"] == calls
    assert entry["cost_usd"] == cost


def test_the_entry_of_an_answered_question_holds_its_sources_with_the_urls_of_the_corpus(
    world, example_run
):
    """FR-006 and data-model.md, "The layout": "`<url>` is the `url` of the article of the
    passage in the corpus file": the command joins what the search returns with the corpus
    file. AC-007 reads the same entry on the real store."""
    urls = {article["id"]: article["url"] for article in articles()}
    entry = example_run.entries[0]

    assert entry["sources"] == [
        {"article_id": article, "url": urls[article]} for article in ("hx-001", "hx-002", "hx-003")
    ]
    assert entry["context"].startswith(f"Passages:\n\n[1] {urls['hx-001']}\n")
    assert entry["answer_sha256"] == hashlib.sha256(entry["answer"].encode("utf-8")).hexdigest()
    assert [item["similarity"] for item in entry["retrieved"]] == pytest.approx(
        [0.8017837257372732, 0.5345224838248488, 0.2672612419124244]
    )


def test_the_question_that_ran_out_of_time_has_a_latency_of_about_the_limit(world, example_run):
    """FR-009 and US2, scenario 3: "its latency is about the limit": at least the 0.3 seconds
    of the quick config and well below the 10 seconds of the prescribed delay (research.md,
    section 9: "the run waits for it for the time limit of the config")."""
    entry = example_run.entries[HARNESS.index("hxb-001")]

    assert entry["status"] == "timeout"
    assert 0.3 <= entry["latency_seconds"] < 2.0


# --- `summary.json` -----------------------------------------------------------------------------


def test_the_summary_is_the_document_of_the_one_computation_of_spec_2(world, example_run):
    """tasks.md, T059: "`summary.json` is the document of `runs.summary_document`"; FR-013:
    "the summary, which is the document that the one computation of spec 2 gives, with the
    audit result of FR-012"."""
    runs = importlib.import_module("wixqa_rag.runs")
    questionsets = importlib.import_module("wixqa_rag.questionsets")
    question_set = questionsets.read("harness", world.root / "data" / "sets")
    expected = runs.summary_document(
        example_run.run, question_set, example_run.entries, audit_document("harness")
    )

    assert example_run.summary == expected
    assert (example_run.directory / "summary.json").read_bytes() == (
        json.dumps(expected, indent=2, ensure_ascii=False) + "\n"
    ).encode("utf-8")
    assert example_run.summary["audit"] == audit_document("harness"), "the result of the gate"


def test_the_record_of_the_example_run_passes_the_run_check_of_spec_2(world, example_run):
    """FR-013: the record "passes the run check" (AC-003 on the real store): `runs.examine`
    of the registry finds no difference, and the run is complete."""
    runs = importlib.import_module("wixqa_rag.runs")

    examination = runs.examine(example_run.run_id, world.runs_dir, world.root / "data" / "sets")

    assert examination.differences == []
    assert examination.incomplete is False and examination.asked == 8


# --- The record enters the registry as a whole --------------------------------------------------


def spy_on_the_check(world, monkeypatch, differences: list[str] | None = None) -> list[dict]:
    """Wrap `runs.examine`: keep where the record stood when it was checked and what the
    registry held at that moment, and, when asked, add differences to the examination."""
    import dataclasses

    runs = importlib.import_module("wixqa_rag.runs")
    real = runs.examine
    seen: list[dict] = []

    def examine(run, runs_dir=None, sets_dir=None):
        checked = Path(runs_dir)
        seen.append(
            {
                "run": run,
                "runs_dir": checked,
                "files": sorted(found.name for found in (checked / run).iterdir()),
                "registry": world.held(),
            }
        )
        examination = real(run, runs_dir, sets_dir)
        if differences is None:
            return examination
        return dataclasses.replace(examination, differences=list(differences))

    monkeypatch.setattr(runs, "examine", examine)
    return seen


def test_the_record_is_written_next_to_the_registry_checked_there_and_then_moved(
    world, capsys, monkeypatch
):
    """tasks.md, T059: "the three files are written next to the runs directory and appear in
    it by one rename"; research.md, section 13: "written into a new directory next to the
    runs directory, `<runs directory>.writing/<run id>/` ..., checked there with the run
    check of spec 2, and the directory is then renamed"; FR-013: "until then the registry
    does not show the run". When the record is checked, its three files stand in
    `data/runs.writing/<run id>`, and `data/runs` holds nothing of the run."""
    seen = spy_on_the_check(world, monkeypatch)

    result = typed(world, capsys, config_file=world.quick_config(), question_set="harness-hxc")

    assert result.exit_code == 0, result.stdout
    run_id, directory = the_record(world)
    (checked,) = seen
    assert checked["run"] == run_id
    assert checked["runs_dir"].resolve() == (world.root / "data" / "runs.writing").resolve()
    assert checked["files"] == ["results.jsonl", "run.json", "summary.json"]
    assert checked["registry"] == {}, "the registry does not show the run before its check"
    assert not (world.root / "data" / "runs.writing" / run_id).exists(), "moved, not copied"
    assert sorted(found.name for found in directory.iterdir()) == checked["files"]


def test_a_record_that_fails_its_check_goes_to_the_rejected_runs(world, capsys, monkeypatch):
    """tasks.md, T059: "a record that fails its check goes to `data/rejected-runs/<run id>/`
    with `differences.txt`, the command ends as not carried out, and the registry holds what
    it held"; FR-029; contracts/cli.md: `record check: failed`, every `difference:` line of
    the check, `reason: the record did not pass the run check; it is kept in
    data/rejected-runs/<run id>`; contracts/records.md, "Rejected record"."""
    found = ["hxc-001 has the status answered and no context", "another difference of the check"]
    spy_on_the_check(world, monkeypatch, found)
    (world.runs_dir / "20261101T100000Z-earlier").mkdir(parents=True)
    before = world.held()

    result = typed(world, capsys, config_file=world.quick_config(), question_set="harness-hxc")

    assert result.exit_code == 2, result.stdout
    assert result.last_line == "run make: not carried out"
    assert "record check: failed" in result.lines
    assert result.differences == found
    run_id = result.value("run")
    assert result.reasons == [
        f"the record did not pass the run check; it is kept in data/rejected-runs/{run_id}"
    ]
    assert world.held() == before, "the registry holds what it held"
    rejected = world.root / "data" / "rejected-runs" / run_id
    assert sorted(file.name for file in rejected.iterdir()) == [
        "differences.txt",
        "results.jsonl",
        "run.json",
        "summary.json",
    ]
    kept = (rejected / "differences.txt").read_text(encoding="utf-8")
    for difference in found:
        assert difference in kept
    assert read_json(rejected / "run.json")["run_id"] == run_id
    assert not (world.root / "data" / "runs.writing" / run_id).exists()


def test_a_second_run_leaves_the_first_record_as_it_is(world, capsys):
    """FR-013: "No command of this feature changes a file of a record that exists"; US4,
    scenario 4: "the first record stays in the registry as it is, and the new run has its
    own identifier". US1, scenario 5: the second record has the same status, lists, context,
    answer and token counts for every question."""
    config = world.quick_config()
    first = typed(world, capsys, config_file=config, question_set="harness-hxc", name="first")
    held = world.held()

    second = typed(world, capsys, config_file=config, question_set="harness-hxc", name="second")

    assert (first.exit_code, second.exit_code) == (0, 0)
    now = world.held()
    assert {name: data for name, data in now.items() if name in held} == held
    one, other = sorted(found for found in world.runs_dir.iterdir())
    assert (one.name.endswith("-first"), other.name.endswith("-second")) == (True, True)
    same = (
        "question_id",
        "status",
        "retrieved_list",
        "generation_list",
        "context",
        "answer",
        "tokens",
    )
    for entry, again in zip(read_record(one)[1], read_record(other)[1], strict=True):
        assert {key: entry[key] for key in same} == {key: again[key] for key in same}


# --- A call above its bound ---------------------------------------------------------------------


def test_a_call_whose_reported_cost_is_above_its_bound_is_counted(world, capsys):
    """tasks.md, T059: "`Budget.count` for a call ... above its bound"; data-model.md, "The
    budget of a run", rule 2: "When that cost is above the bound of the call,
    `calls_above_bound` grows by 1", and `spent` still grows by the cost of the tokens. The
    stand-in prescribes 1,000,000 input tokens for `hxc-002`, the last question of the set,
    which no bound of this config covers: at 1.0 per million they cost 1.0002 with the 100
    output tokens, and 1.00021 with the embedding of the question."""
    generation = read_json(world.root / "stand-in" / "generation.json")
    asked = questions()["hxc-002"]["question"]
    next(e for e in generation["questions"] if e["question"] == asked)["input_tokens"] = 10**6
    write_json(world.root / "stand-in" / "generation.json", generation)

    result = typed(world, capsys, config_file=world.quick_config(), question_set="harness-hxc")

    assert result.exit_code == 0, result.stdout
    run, entries, _ = read_record(the_record(world)[1])
    assert run["calls_above_bound"] == 1
    assert run["calls_at_bound"] == 0
    assert "calls above their bound: 1" in result.lines
    assert entries[1]["cost_usd"] == 1.00021
    assert run["spent_usd"] == float(Fraction("1.00021") + Fraction("0.00121"))
    assert run["spent_usd"] > run["budget_usd"], "the bound did not hold, and the record says so"


# --- A run that stops at its budget -------------------------------------------------------------


def test_a_run_that_stops_at_its_budget_writes_its_record_and_ends_as_stopped(world, capsys):
    """data-model.md, "The budget of a run", rule 1; FR-019, FR-020 and FR-029: "stopped,
    with the reason, when the run stopped at its budget and the record of an incomplete run
    was written": exit code 3. With `harness-budget.json` and a budget of 0.012 three
    questions are asked and 0.004 is spent (AC-017 on the real store); contracts/cli.md
    gives the reason."""
    result = typed(
        world, capsys, config_file=world.config("harness-budget"), budget_usd="0.012", name="budget"
    )

    assert result.exit_code == 3, result.stdout
    assert result.last_line == "run make: stopped"
    assert result.reasons == [
        "the run stopped at its budget of 0.01200000 before hxa-004: 0.00400000 spent, "
        "and one question can cost 0.00900000"
    ]
    for line in (
        "status, all questions: 8 questions, answered 3, no_answer 0, error 0, timeout 0,"
        " call_limit 0, not_asked 5",
        "questions asked: 3",
        "questions not asked: 5",
        "calls counted at their bound: 0",
        "budget_usd: 0.01200000",
        "spent_usd: 0.00400000",
        "bound of an embedding call: 0.00000000",
        "bound of a generation call: 0.00300000",
        "bound of a question: 0.00900000",
        "record check: passed",
    ):
        assert line in result.lines, f"the output lacks the line `{line}`"
    run, entries, summary = read_record(the_record(world)[1])
    assert (run["budget_usd"], run["spent_usd"], run["bound_of_a_question_usd"]) == (
        0.012,
        0.004,
        0.009,
    )
    assert [entry["status"] for entry in entries] == ["answered"] * 3 + ["not_asked"] * 5
    assert world.model_calls.count("embedding") == 3, "the pipeline did not receive the others"


def test_the_entry_of_a_question_that_was_not_asked_is_the_one_of_the_contract(world, capsys):
    """contracts/records.md, "The entry of a question that was not asked"; FR-020: "the
    lists, the context, the answer, its hash and the latency are recorded as absent, there
    are no token counts, and the cost is zero"; FR-010: "0 model calls and every other
    additional field absent"."""
    typed(world, capsys, config_file=world.config("harness-budget"), budget_usd="0.012")

    _, entries, _ = read_record(the_record(world)[1])

    for question, entry in zip(HARNESS[3:], entries[3:], strict=True):
        assert entry == {
            "question_id": question,
            "status": "not_asked",
            "retrieved_list": None,
            "generation_list": None,
            "context": None,
            "answer": None,
            "answer_sha256": None,
            "tokens": [],
            "cost_usd": 0.0,
            "latency_seconds": None,
            "retrieved": None,
            "sources": None,
            "model_reported": None,
            "answer_cut_off": None,
            "model_calls": 0,
            "reason": None,
            "generation_usage": None,
        }
        assert list(entry) == ENTRY_FIELDS


# --- A failure about the run, in the middle of a run --------------------------------------------


def test_a_failure_about_the_run_ends_it_as_not_carried_out_with_no_record(world, capsys):
    """tasks.md, T059: "a `RunFailure` in the middle of a run ends it as not carried out with
    no record and prints what was spent"; FR-007 and FR-012: such a failure "ends the run as
    not carried out, without a record"; contracts/cli.md: "`spent_usd: …`, then `reason: the
    provider …`". Here the generation model rejects the key at the third question, after
    two questions were answered at 0.00121 each."""
    world.fail_generation_at = 3
    (world.runs_dir / "20261101T100000Z-earlier").mkdir(parents=True)
    before = world.held()

    result = typed(world, capsys, config_file=world.quick_config())

    assert result.exit_code == 2, result.stdout
    assert result.last_line == "run make: not carried out"
    assert result.reasons == ["the provider rejected the key (HTTP 401)"]
    assert result.lines[-3].startswith("spent_usd: "), result.lines[-3:]
    spent = Fraction(result.value("spent_usd"))
    assert spent >= Fraction("0.00242"), "what the two answered questions cost was spent"
    assert world.held() == before, "the registry holds what it held"
    assert not (world.root / "data" / "rejected-runs").exists()
    assert not [line for line in result.lines if line.startswith(("record:", "record check:"))]
    assert world.model_calls.count("generation") == 3, "no question is asked after the failure"

"""The module `reranking` (task T016 of specs/007-exp-reranker/tasks.md): `read_recipe`,
`reranked`, `fetch` and `ready` for a stand-in recipe, with no network and no runtime.

Covers:

- contracts/records.md, "Python names": `Recipe` (the fields of the record, `stand_in`,
  `candidates`), `read_recipe(name, rerankers_dir, stand_in)` raising `UnknownRecipe` or
  `NotSound(reason)`, `reranked(passages, scores, top_k)`, `fetch(recipe, models_dir,
  opener)`, `ready(recipe, models_dir)`; "`reranking.py` imports neither the store nor a
  provider; it imports the runtime only inside `ready`";
- data-model.md, "The recipe record": every field required and no other (rule 1), the name
  equal to the file name, `candidates` at least 1 (rule 3); "The stand-in reranker": the
  recipes of `tests/data/stand-in/rerank.json`, with `"stand_in": true`;
- research.md, sections 3, 4 and 11: with a stand-in directory only stand-in recipes are
  known, without one only the files of the recipes directory; a file is fetched from
  `https://huggingface.co/<repository>/resolve/<revision>/<path>`, first into a temporary
  file of the same directory, and kept only when its bytes and its SHA-256 are those of the
  record; a file that is there and matches is not fetched again;
- contracts/cli.md, "`rerank fetch`": the lines and exit codes of its four outcomes;
- FR-003 and spec.md, edge cases: the order by score descending, equal scores in the order
  of the retrieved list.

**Readings that these tests rest on**, where the contract names a function and not its
result: `reranked` returns the pair (the whole order, its first `top_k`), each a list of the
passages given; `fetch` is "the work of `rerank fetch`": it prints the lines of
contracts/cli.md, "`rerank fetch`", and returns the exit code, as `runs.check` and
`making.command` do; `opener` is called as `urllib.request.urlopen` is, with the address as
its first argument (a text or a `urllib.request.Request`), and returns a file-like object that
is a context manager; `NotSound` carries its text as `reason`; a recipe without a digest is
refused either by `read_recipe` (as not sound) or by `fetch` (exit code 2), since both end
`rerank fetch` as refused.

What fails before spec 7 is implemented: the module `wixqa_rag.reranking` does not exist,
and `standin.read` does not read `rerank.json`.
"""

import ast
import importlib
import io
import json
import sys
import urllib.error
from pathlib import Path

import pytest
from _rerank_helpers import (
    MODEL_BYTES,
    STAND_IN,
    TOKENIZER_BYTES,
    real_recipe_record,
    sha256,
    write_recipe,
)

REAL = "test-cross-encoder-n4"
SOURCE = Path(__file__).resolve().parents[2] / "src" / "wixqa_rag" / "reranking.py"


def reranking():
    """Import the module; it fails while `src/wixqa_rag/reranking.py` does not exist."""
    return importlib.import_module("wixqa_rag.reranking")


def stand_ins():
    return importlib.import_module("wixqa_rag.standin").read(STAND_IN)


def reason_of(error) -> str:
    return getattr(error, "reason", None) or str(error)


@pytest.fixture
def rerankers_dir(tmp_path) -> Path:
    """A recipes directory with one sound recipe that is not a stand-in."""
    directory = tmp_path / "rerankers"
    write_recipe(directory, real_recipe_record(REAL))
    return directory


# =============================================================================================
# read_recipe
# =============================================================================================


def test_a_stand_in_recipe_is_read_from_the_stand_in_directory(rerankers_dir):
    """research.md, section 4: with `--stand-in`, the recipes of `rerank.json`; data-model.md:
    `stand-in-rerank-n6` has 6 candidates and is a stand-in."""
    recipe = reranking().read_recipe("stand-in-rerank-n6", rerankers_dir, stand_ins())
    assert recipe.candidates == 6
    assert recipe.stand_in is True
    assert recipe.name == "stand-in-rerank-n6"
    two = reranking().read_recipe("stand-in-rerank-n2", rerankers_dir, stand_ins())
    assert two.candidates == 2 and two.stand_in is True


def test_a_recipe_of_the_recipes_directory_is_read_without_a_stand_in(rerankers_dir):
    """research.md, section 4: without `--stand-in`, the files of `evals/rerankers/`."""
    recipe = reranking().read_recipe(REAL, rerankers_dir, None)
    assert recipe.candidates == 4
    assert recipe.stand_in is False
    assert recipe.name == REAL


def test_an_unknown_name_is_an_unknown_recipe(rerankers_dir):
    """data-model.md, step 4b: a name that is no recipe; with or without a stand-in."""
    module = reranking()
    with pytest.raises(module.UnknownRecipe):
        module.read_recipe("no-such-recipe", rerankers_dir, None)
    with pytest.raises(module.UnknownRecipe):
        module.read_recipe("no-such-recipe", rerankers_dir, stand_ins())


def test_a_real_recipe_is_unknown_with_a_stand_in_and_a_stand_in_recipe_without(rerankers_dir):
    """plan.md, "Points the spec leaves open", 2, and research.md, section 11: with
    `--stand-in` only stand-in recipes are known, so a test can never fetch a model; and a
    paid run can never use a stand-in."""
    module = reranking()
    with pytest.raises(module.UnknownRecipe):
        module.read_recipe(REAL, rerankers_dir, stand_ins())
    with pytest.raises(module.UnknownRecipe):
        module.read_recipe("stand-in-rerank-n6", rerankers_dir, None)


def without(record: dict, path: str) -> dict:
    record = json.loads(json.dumps(record))
    target = record
    *parents, last = path.split(".")
    for key in parents:
        target = target[key]
    del target[last]
    return record


def changed(record: dict, path: str, value) -> dict:
    record = json.loads(json.dumps(record))
    target = record
    *parents, last = path.split(".")
    for key in parents:
        target = target[int(key)] if isinstance(target, list) else target[key]
    target[last] = value
    return record


REQUIRED = [
    "name",
    "reranker",
    "reranker.kind",
    "reranker.repository",
    "reranker.revision",
    "reranker.files",
    "runtime",
    "runtime.name",
    "runtime.execution_provider",
    "runtime.intra_op_threads",
    "runtime.inter_op_threads",
    "runtime.execution_mode",
    "runtime.graph_optimization",
    "runtime.pairs_per_pass",
    "candidates",
    "input",
    "input.order",
    "input.passage_text",
    "input.max_tokens",
    "input.truncation",
    "score",
    "ties",
    "to_generation",
]


@pytest.mark.parametrize("path", REQUIRED)
def test_a_record_without_a_required_field_is_not_sound(tmp_path, path):
    """data-model.md, "The recipe record", rule 1: "Every field is required"; "A record that
    breaks a rule makes the config that names it not sound at step 4b, and the reason names
    the record"."""
    directory = tmp_path / "rerankers"
    write_recipe(directory, without(real_recipe_record(REAL), path), name=REAL)
    module = reranking()
    with pytest.raises(module.NotSound) as raised:
        module.read_recipe(REAL, directory, None)
    assert reason_of(raised.value), "the reason is a text"


@pytest.mark.parametrize("path", ["extra", "reranker.extra", "runtime.extra", "input.extra"])
def test_a_record_with_another_field_is_not_sound(tmp_path, path):
    """data-model.md, "The recipe record", rule 1: "no other field"."""
    directory = tmp_path / "rerankers"
    write_recipe(directory, changed(real_recipe_record(REAL), path, "more"), name=REAL)
    module = reranking()
    with pytest.raises(module.NotSound):
        module.read_recipe(REAL, directory, None)


@pytest.mark.parametrize(
    ("path", "value"),
    [
        ("candidates", 0),
        ("candidates", -1),
        ("candidates", 2.5),
        ("candidates", "4"),
        ("candidates", True),
        ("name", "another-name"),
        ("reranker.files.0.bytes", "91011230"),
        ("reranker.files.0.role", "weights"),
        ("runtime.intra_op_threads", "4"),
        ("input.max_tokens", "512"),
    ],
)
def test_a_record_whose_value_breaks_a_rule_is_not_sound(tmp_path, path, value):
    """data-model.md, "The recipe record": `name` equal to the file name without `.json`;
    `candidates` an integer of at least 1 (rule 3); `files` one object per file, with a
    `role` of `model` or `tokenizer` and `bytes` an integer; the integers of `runtime` and
    `input` are integers."""
    directory = tmp_path / "rerankers"
    write_recipe(directory, changed(real_recipe_record(REAL), path, value), name=REAL)
    module = reranking()
    with pytest.raises(module.NotSound):
        module.read_recipe(REAL, directory, None)


def test_a_record_that_is_not_json_is_not_sound(tmp_path):
    directory = tmp_path / "rerankers"
    directory.mkdir()
    (directory / f"{REAL}.json").write_text("{ not json", encoding="utf-8")
    module = reranking()
    with pytest.raises(module.NotSound):
        module.read_recipe(REAL, directory, None)


def test_the_recipes_of_the_stand_in_file_are_those_of_the_data_model():
    """data-model.md, "The stand-in reranker": two recipes, and nothing else in the file
    names a recipe; a stand-in recipe has no files and no runtime."""
    module = reranking()
    for name, candidates in (("stand-in-rerank-n6", 6), ("stand-in-rerank-n2", 2)):
        recipe = module.read_recipe(name, Path("evals/rerankers"), stand_ins())
        assert (recipe.name, recipe.candidates, recipe.stand_in) == (name, candidates, True)


# =============================================================================================
# reranked
# =============================================================================================


def passages(count: int) -> list:
    pipeline = importlib.import_module("wixqa_rag.pipeline")
    return [
        pipeline.Passage(
            article_id=f"hx-00{number}",
            passage_no=0,
            text=f"the text of passage {number}",
            similarity=1.0 - number / 10,
            url=f"https://example.invalid/{number}",
        )
        for number in range(1, count + 1)
    ]


def test_reranked_orders_by_score_descending():
    """FR-003: "the score: the single number that the model gives for the pair, higher
    meaning more relevant"; the first k of the reranked order go to generation."""
    found = passages(6)
    order, first = reranking().reranked(found, [3.0, 6.0, 5.0, 4.0, 2.0, 1.0], 3)
    assert list(order) == [found[1], found[2], found[3], found[0], found[4], found[5]]
    assert list(first) == [found[1], found[2], found[3]]


def test_reranked_puts_the_earlier_candidate_first_on_equal_scores():
    """FR-003 and spec.md, edge cases: "The one that stands earlier in the retrieved list
    comes first"."""
    found = passages(6)
    order, first = reranking().reranked(found, [1.0, 2.0, 2.0, 1.0, 2.0, 0.5], 4)
    assert list(order) == [found[1], found[2], found[4], found[0], found[3], found[5]]
    assert list(first) == [found[1], found[2], found[4], found[0]]


def test_reranked_with_all_scores_equal_keeps_the_order_of_the_search():
    found = passages(5)
    order, first = reranking().reranked(found, [0.25] * 5, 2)
    assert list(order) == found
    assert list(first) == found[:2]


def test_reranked_with_negative_and_fractional_scores():
    """The model's single output is a logit: any 32-bit float, negative ones included."""
    found = passages(4)
    order, first = reranking().reranked(found, [-3.5, 0.0, -0.25, 7.125], 2)
    assert list(order) == [found[3], found[1], found[2], found[0]]
    assert list(first) == [found[3], found[1]]


def test_reranked_with_fewer_candidates_than_k_gives_every_candidate():
    """spec.md, edge cases: an index with fewer passages than N gives a shorter list."""
    found = passages(2)
    order, first = reranking().reranked(found, [1.0, 2.0], 5)
    assert list(order) == [found[1], found[0]]
    assert list(first) == [found[1], found[0]]


def test_reranked_does_not_change_its_arguments():
    found = passages(3)
    scores = [1.0, 3.0, 2.0]
    reranking().reranked(found, scores, 2)
    assert found == passages(3) and scores == [1.0, 3.0, 2.0]


# =============================================================================================
# fetch
# =============================================================================================


class Opener:
    """Stands for `urllib.request.urlopen`: it answers an address with the bytes a test
    gives, or raises what a test gives, and lists the addresses it was asked for."""

    def __init__(self, answers: dict[str, bytes | Exception]) -> None:
        self.answers = answers
        self.asked: list[str] = []

    def __call__(self, address, *arguments, **options):
        url = getattr(address, "full_url", address)
        self.asked.append(url)
        answer = self.answers.get(url)
        if answer is None:
            raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)
        if isinstance(answer, Exception):
            raise answer
        return io.BytesIO(answer)


def both_files() -> dict[str, bytes]:
    return {url_of("onnx/model.onnx"): MODEL_BYTES, url_of("tokenizer.json"): TOKENIZER_BYTES}


def url_of(path: str) -> str:
    """research.md, section 3; contracts/cli.md, "`rerank fetch`"."""
    return (
        "https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2/resolve/"
        f"233902d25c440f23af6f7d6e94d2946bac0bee0a/{path}"
    )


def fetched(module, recipe, models_dir, opener, capsys) -> tuple[int, list[str]]:
    capsys.readouterr()
    exit_code = module.fetch(recipe, models_dir, opener)
    return exit_code, capsys.readouterr().out.splitlines()


def files_below(directory: Path) -> dict[str, bytes]:
    if not directory.exists():
        return {}
    return {
        found.relative_to(directory).as_posix(): found.read_bytes()
        for found in sorted(directory.rglob("*"))
        if found.is_file()
    }


def test_fetch_keeps_files_that_match_and_prints_the_lines_of_the_contract(
    rerankers_dir, tmp_path, capsys
):
    """contracts/cli.md, "`rerank fetch`": every file fetched and matched: exit code 0, the
    lines `recipe:`, `revision:`, one `file:` line per file with its bytes and SHA-256,
    `model files: matched`, `rerank fetch: done`; each file in `DIR/NAME/<path>`, and no
    other file left in the models directory."""
    module = reranking()
    recipe = module.read_recipe(REAL, rerankers_dir, None)
    models = tmp_path / "models"
    opener = Opener(both_files())

    exit_code, lines = fetched(module, recipe, models, opener, capsys)

    assert exit_code == 0, lines
    assert lines == [
        f"recipe: {REAL}",
        "revision: 233902d25c440f23af6f7d6e94d2946bac0bee0a",
        f"file: onnx/model.onnx, {len(MODEL_BYTES)} bytes, sha256 {sha256(MODEL_BYTES)}",
        f"file: tokenizer.json, {len(TOKENIZER_BYTES)} bytes, sha256 {sha256(TOKENIZER_BYTES)}",
        "model files: matched",
        "rerank fetch: done",
    ]
    assert files_below(models) == {
        f"{REAL}/onnx/model.onnx": MODEL_BYTES,
        f"{REAL}/tokenizer.json": TOKENIZER_BYTES,
    }, "research.md, section 3: the files are kept, and no temporary file is left"
    assert sorted(opener.asked) == sorted([url_of("onnx/model.onnx"), url_of("tokenizer.json")])


def test_fetch_does_not_keep_a_file_that_does_not_match_and_reports_it(
    rerankers_dir, tmp_path, capsys
):
    """contracts/cli.md: "A fetched file does not match": exit code 1, `difference: <path>:
    <bytes> bytes, sha256 <hex>; recorded <bytes> bytes, sha256 <hex>`, then `model files: not
    matched`, `rerank fetch: failed`; the file is not kept."""
    module = reranking()
    recipe = module.read_recipe(REAL, rerankers_dir, None)
    models = tmp_path / "models"
    other = b"other bytes than the recorded ones\n"
    opener = Opener({url_of("onnx/model.onnx"): other, url_of("tokenizer.json"): TOKENIZER_BYTES})

    exit_code, lines = fetched(module, recipe, models, opener, capsys)

    assert exit_code == 1, lines
    assert (
        f"difference: onnx/model.onnx: {len(other)} bytes, sha256 {sha256(other)}; recorded "
        f"{len(MODEL_BYTES)} bytes, sha256 {sha256(MODEL_BYTES)}"
    ) in lines
    assert lines[-2:] == ["model files: not matched", "rerank fetch: failed"]
    assert f"{REAL}/onnx/model.onnx" not in files_below(models), "the file is not kept"
    assert not [path for path in files_below(models) if path.startswith(f"{REAL}/onnx/")], (
        "no temporary file of the model is left"
    )


def test_fetch_of_a_file_already_there_and_matching_fetches_it_not_again(
    rerankers_dir, tmp_path, capsys
):
    """contracts/cli.md: "A file that is already there and matches is not fetched again"."""
    module = reranking()
    recipe = module.read_recipe(REAL, rerankers_dir, None)
    models = tmp_path / "models"
    (models / REAL / "onnx").mkdir(parents=True)
    (models / REAL / "onnx" / "model.onnx").write_bytes(MODEL_BYTES)
    opener = Opener({url_of("tokenizer.json"): TOKENIZER_BYTES})

    exit_code, lines = fetched(module, recipe, models, opener, capsys)

    assert exit_code == 0, lines
    assert opener.asked == [url_of("tokenizer.json")]
    assert lines[-2:] == ["model files: matched", "rerank fetch: done"]
    assert files_below(models)[f"{REAL}/onnx/model.onnx"] == MODEL_BYTES


def test_fetch_of_a_file_already_there_that_does_not_match_fetches_it(
    rerankers_dir, tmp_path, capsys
):
    """A file that is there and does not match is not kept as it is: it is fetched, and kept
    when the fetched bytes match."""
    module = reranking()
    recipe = module.read_recipe(REAL, rerankers_dir, None)
    models = tmp_path / "models"
    (models / REAL / "onnx").mkdir(parents=True)
    (models / REAL / "onnx" / "model.onnx").write_bytes(b"a damaged copy\n")
    opener = Opener(both_files())

    exit_code, lines = fetched(module, recipe, models, opener, capsys)

    assert exit_code == 0, lines
    assert url_of("onnx/model.onnx") in opener.asked
    assert files_below(models)[f"{REAL}/onnx/model.onnx"] == MODEL_BYTES


@pytest.mark.parametrize(
    "failure",
    [
        urllib.error.URLError("the host cannot be reached"),
        urllib.error.HTTPError(url_of("onnx/model.onnx"), 503, "Service Unavailable", {}, None),
        TimeoutError("timed out"),
    ],
    ids=["unreachable", "http-503", "timeout"],
)
def test_a_failed_fetch_is_not_carried_out(rerankers_dir, tmp_path, capsys, failure):
    """contracts/cli.md: "The host cannot be reached, or a fetch fails": exit code 2,
    `reason: the file <path> could not be fetched: <what>`, `rerank fetch: not carried out`;
    nothing of the file is kept."""
    module = reranking()
    recipe = module.read_recipe(REAL, rerankers_dir, None)
    models = tmp_path / "models"
    opener = Opener({url_of("onnx/model.onnx"): failure, url_of("tokenizer.json"): TOKENIZER_BYTES})

    exit_code, lines = fetched(module, recipe, models, opener, capsys)

    assert exit_code == 2, lines
    start = "reason: the file onnx/model.onnx could not be fetched: "
    assert [line for line in lines if line.startswith(start)], lines
    assert lines[-1] == "rerank fetch: not carried out"
    assert not [path for path in files_below(models) if path.startswith(f"{REAL}/onnx/")]


def test_a_recipe_without_a_digest_is_refused(tmp_path, capsys):
    """contracts/cli.md: "The recipe is unknown, or a stand-in, or records no digest for a
    file": `reason: …`, `rerank fetch: refused`, exit code 2; nothing is fetched. A record
    whose `sha256` is not a digest is refused at `read_recipe` as not sound or at `fetch`."""
    directory = tmp_path / "rerankers"
    record = changed(real_recipe_record(REAL), "reranker.files.0.sha256", "<from T005>")
    write_recipe(directory, record)
    module = reranking()
    opener = Opener(both_files())
    try:
        recipe = module.read_recipe(REAL, directory, None)
    except module.NotSound:
        return
    exit_code, lines = fetched(module, recipe, tmp_path / "models", opener, capsys)
    assert exit_code == 2, lines
    assert [line for line in lines if line.startswith("reason: ")], lines
    assert lines[-1] == "rerank fetch: refused"
    assert opener.asked == []


def test_a_stand_in_recipe_is_not_fetched(tmp_path, capsys):
    """contracts/cli.md: a stand-in recipe is refused by `rerank fetch`; nothing is fetched."""
    module = reranking()
    recipe = module.read_recipe("stand-in-rerank-n6", tmp_path, stand_ins())
    opener = Opener({})
    exit_code, lines = fetched(module, recipe, tmp_path / "models", opener, capsys)
    assert exit_code == 2, lines
    assert lines[-1] == "rerank fetch: refused"
    assert opener.asked == []
    assert files_below(tmp_path / "models") == {}


# =============================================================================================
# ready, and what the module imports
# =============================================================================================


def test_ready_for_a_stand_in_recipe_imports_no_runtime(tmp_path, monkeypatch):
    """contracts/records.md: "`ready(recipe, models_dir)`: the stand-in reranker for a
    stand-in recipe; for a real one, checks the files and opens the runtime, importing
    `onnxruntime`, `tokenizers` and `numpy` only here". A stand-in recipe imports none of
    them and reads no models directory."""
    for name in list(sys.modules):
        if name.split(".")[0] in ("onnxruntime", "tokenizers"):
            monkeypatch.delitem(sys.modules, name)
    module = reranking()
    recipe = module.read_recipe("stand-in-rerank-n6", tmp_path, stand_ins())
    reranker = module.ready(recipe, tmp_path / "no-models-here")
    assert hasattr(reranker, "score"), "a Reranker has the method score"
    assert "onnxruntime" not in sys.modules, "the runtime is not imported for a stand-in"
    assert "tokenizers" not in sys.modules
    assert not (tmp_path / "no-models-here").exists()


def imported_names(source: str) -> tuple[set[str], set[str]]:
    """The modules imported at the top level of the module, and those imported inside a
    function."""
    tree = ast.parse(source)
    top, inner = set(), set()

    def names(node) -> set[str]:
        if isinstance(node, ast.Import):
            return {alias.name for alias in node.names}
        if isinstance(node, ast.ImportFrom):
            base = node.module or ""
            return {base} | {f"{base}.{alias.name}" for alias in node.names}
        return set()

    for node in tree.body:
        top |= names(node)
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for inner_node in ast.walk(node):
                inner |= names(inner_node)
    return top, inner


def test_the_module_imports_neither_the_store_nor_a_provider_nor_the_runtime_at_its_top():
    """contracts/records.md: "`reranking.py` imports neither the store nor a provider; it
    imports the runtime only inside `ready`"; plan.md, "Constraints"."""
    assert SOURCE.is_file(), "src/wixqa_rag/reranking.py exists"
    top, inner = imported_names(SOURCE.read_text(encoding="utf-8"))
    every = top | inner
    for forbidden in ("wixqa_rag.store", "wixqa_rag.providers", "psycopg", "openai"):
        assert not [name for name in every if name == forbidden or name.startswith(forbidden)], (
            f"reranking.py does not import {forbidden}"
        )
    for name in ("store", "providers"):
        assert f"wixqa_rag.{name}" not in every
    for runtime in ("onnxruntime", "tokenizers", "numpy"):
        assert not [name for name in top if name.split(".")[0] == runtime], (
            f"reranking.py does not import {runtime} at its top"
        )

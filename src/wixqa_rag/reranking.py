"""The reranking recipes and the reranker of spec 7 (specs/007-exp-reranker: spec.md, FR-001
to FR-003 and FR-016; data-model.md, "The recipe record", "The stand-in reranker" and "The
steps before a run", steps 4b and 10b; contracts/cli.md, "`rerank fetch`"; contracts/records.md,
"Python names"; research.md, sections 1, 3, 4 and 11).

A recipe is read from one file of `evals/rerankers/`, or, with a stand-in directory, from its
`rerank.json`, and from nowhere else: a test can never fetch a model, and a run of the study
can never use a stand-in. `ready` gives the `Reranker` of a recipe; for a recipe that is not a
stand-in it checks the files and opens the runtime, and only there are `onnxruntime`,
`tokenizers` and `numpy` imported. The module imports neither the store nor a provider.
"""

import hashlib
import http.client
import importlib.metadata
import json
import os
import re
import tempfile
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path

from wixqa_rag import cli

# Where the recipes are read, under the current directory, as the registry `evals/runs/` is.
RERANKERS_DIR = Path("evals", "rerankers")
# Where the files of a recipe are, one directory per recipe (contracts/cli.md, `--models-dir`).
MODELS_DIR = Path("data", "models")
# The packages of the extra `rerank`, in the order of `reranking_runtime`.
RUNTIME = ("onnxruntime", "tokenizers", "numpy")
# Where a file of a revision is fetched from (research.md, section 3).
_FETCH_URL = "https://huggingface.co/{repository}/resolve/{revision}/{path}"
_FETCH_TIMEOUT_SECONDS = 120
_CHUNK = 1 << 20

FETCH = "rerank fetch"

_NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
_HEX_40 = re.compile(r"[0-9a-f]{40}")
_HEX_64 = re.compile(r"[0-9a-f]{64}")
_FILE_FIELDS = ("path", "role", "bytes", "sha256")
# The rules of `to_generation`: the first k of the reranker order (spec 7), or the first k of the
# order that fuses the search order and the reranker order by Reciprocal Rank Fusion with c = 60
# (specs/015-exp-fused-rerank, FR-001 and FR-002).
FIRST_TOP_K = "first-top_k"
RRF_C60 = "rrf-c60-first-top_k"
TO_GENERATION = (FIRST_TOP_K, RRF_C60)
_RRF_C = 60
_ROLES = ("model", "tokenizer")


class UnknownRecipe(Exception):
    """No recipe of that name is known where recipes are read."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.reason = f"there is no reranking recipe {name}"
        super().__init__(self.reason)


class NotSound(Exception):
    """A recipe record breaks a rule of data-model.md, "The recipe record"; `reason` is the
    reason line of step 4b, which names the record."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class NotReady(Exception):
    """The reranker of a recipe cannot be made ready (step 10b); `reason` is the reason line."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class RecipeFile:
    """One file of a recipe: its path in the revision, its role, its size and its digest."""

    path: str
    role: str
    bytes: int
    sha256: str


@dataclass(frozen=True)
class Recipe:
    """A recipe as read. `record` is what the record of a run states as `reranking_recipe`:
    the recipe record as read, or, for a stand-in, the object of its row with `"stand_in":
    true`."""

    name: str
    candidates: int
    stand_in: bool
    record: dict
    repository: str | None = None
    revision: str | None = None
    files: tuple[RecipeFile, ...] = ()
    runtime: dict | None = None
    input: dict | None = None
    # The rule of `to_generation`; a stand-in recipe has the rule of spec 7.
    to_generation: str = FIRST_TOP_K
    # The stand-ins whose reranker a stand-in recipe uses.
    _stand_ins: object = field(default=None, repr=False, compare=False)


class Reranker:
    """The reranker of a recipe: `score` gives the score of one pair, higher meaning more
    relevant. It is not a model call."""

    def __init__(self, recipe: Recipe, score: Callable[..., float]) -> None:
        self.recipe = recipe
        self.candidates = recipe.candidates
        self._score = score

    def score(
        self, question: str, text: str, *, article_id: str | None = None, position: int = 0
    ) -> float:
        """The score of the pair of the question and one passage text. `article_id` and
        `position` (the place among the candidates, from 0) are read by the stand-in only."""
        return self._score(question, text, article_id=article_id, position=position)


# --- Reading a recipe ---------------------------------------------------------------------------


def _is_whole(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_filled_text(value: object) -> bool:
    return isinstance(value, str) and value != ""


def _is_relative_path(value: object) -> bool:
    if not _is_filled_text(value) or value.startswith("/") or "\\" in value:
        return False
    return all(part not in ("", ".", "..") for part in value.split("/"))


def _the(wanted: object):
    return lambda value: isinstance(value, type(wanted)) and value == wanted


def _whole_from(least: int):
    return lambda value: _is_whole(value) and value >= least


# Every field of a recipe record but `name` and `reranker.files`, in the order of
# contracts/records.md: its dotted path, its rule and the rule in words. A value the code does
# not carry out is not sound: the record would state a recipe that no run follows.
_FIELDS = (
    ("reranker.kind", _the("cross-encoder"), "cross-encoder"),
    ("reranker.repository", _is_filled_text, "a text"),
    (
        "reranker.revision",
        lambda value: isinstance(value, str) and bool(_HEX_40.fullmatch(value)),
        "a revision of 40 lower-case hexadecimal characters",
    ),
    ("runtime.name", _the("onnxruntime"), "onnxruntime"),
    ("runtime.execution_provider", _the("CPUExecutionProvider"), "CPUExecutionProvider"),
    ("runtime.intra_op_threads", _whole_from(1), "a whole number of 1 or more"),
    ("runtime.inter_op_threads", _whole_from(1), "a whole number of 1 or more"),
    ("runtime.execution_mode", _the("sequential"), "sequential"),
    ("runtime.graph_optimization", _the("all"), "all"),
    ("runtime.pairs_per_pass", lambda value: _is_whole(value) and value == 1, "1"),
    ("candidates", _whole_from(1), "a whole number of 1 or more"),
    ("input.order", _the("question, passage"), "question, passage"),
    ("input.passage_text", _the("as-indexed"), "as-indexed"),
    ("input.max_tokens", _whole_from(1), "a whole number of 1 or more"),
    ("input.truncation", _the("only_second"), "only_second"),
    ("score", _the("logits[0]"), "logits[0]"),
    ("ties", _the("earlier-retrieved-first"), "earlier-retrieved-first"),
    (
        "to_generation",
        lambda value: isinstance(value, str) and value in TO_GENERATION,
        " or ".join(TO_GENERATION),
    ),
)
_OBJECTS = {"reranker": ["kind", "repository", "revision", "files"]}
for _path, _, _ in _FIELDS:
    if "." in _path:
        _parent, _key = _path.split(".")
        _OBJECTS.setdefault(_parent, [])
        if _key not in _OBJECTS[_parent]:
            _OBJECTS[_parent].append(_key)
_TOP = ("name", "reranker", "runtime", "candidates", "input", "score", "ties", "to_generation")
del _path, _parent, _key


def _files_of(files: object, not_sound) -> tuple[RecipeFile, ...]:
    """The files of `reranker.files`: one object per file, exactly one model and one
    tokenizer, each path once."""
    if not isinstance(files, list) or not files:
        raise not_sound("its reranker.files is not a list of files")
    found = []
    for number, entry in enumerate(files, start=1):
        where = f"file {number} of reranker.files"
        if not isinstance(entry, dict):
            raise not_sound(f"{where} is not an object")
        for key in _FILE_FIELDS:
            if key not in entry:
                raise not_sound(f"{where} lacks the field {key}")
        for key in entry:
            if key not in _FILE_FIELDS:
                raise not_sound(f"{where} has the field {key}, which is not a field of a file")
        if not _is_relative_path(entry["path"]):
            raise not_sound(f"{where} has a path that is not a relative path")
        if entry["role"] not in _ROLES or not isinstance(entry["role"], str):
            raise not_sound(f"{where} has a role that is neither model nor tokenizer")
        if not _whole_from(1)(entry["bytes"]):
            raise not_sound(f"{where} has bytes that are not a whole number of 1 or more")
        if not (isinstance(entry["sha256"], str) and _HEX_64.fullmatch(entry["sha256"])):
            raise not_sound(
                f"{where} has a sha256 that is not a digest of 64 hexadecimal characters"
            )
        found.append(RecipeFile(entry["path"], entry["role"], entry["bytes"], entry["sha256"]))
    paths = [item.path for item in found]
    if len(set(paths)) != len(paths):
        raise not_sound("its reranker.files names a path twice")
    for role in _ROLES:
        if [item.role for item in found].count(role) != 1:
            raise not_sound(f"its reranker.files does not hold exactly one file of the role {role}")
    return tuple(found)


def _read_record(name: str, file: Path) -> Recipe:
    def not_sound(what: str) -> NotSound:
        return NotSound(f"the reranking recipe {name} is not sound: {what}")

    try:
        document = json.loads(file.read_bytes().decode("utf-8"))
    except OSError, ValueError:
        raise not_sound(f"{file.as_posix()} cannot be read as JSON") from None
    if not isinstance(document, dict):
        raise not_sound(f"{file.as_posix()} is not a JSON object")

    if "name" not in document:
        raise not_sound("it lacks the field name")
    if document["name"] != name or not isinstance(document["name"], str):
        raise not_sound(f"its name is not {name}, the name of its file without .json")
    for parent in _OBJECTS:
        if parent not in document:
            raise not_sound(f"it lacks the field {parent}")
        if not isinstance(document[parent], dict):
            raise not_sound(f"its {parent} is not an object")
    for key in document:
        if key not in _TOP:
            raise not_sound(f"it has the field {key}, which is not a field of a recipe")
    for parent, keys in _OBJECTS.items():
        for key in document[parent]:
            if key not in keys:
                raise not_sound(
                    f"it has the field {parent}.{key}, which is not a field of a recipe"
                )
    values = {}
    for path, holds, rule in _FIELDS:
        value = document
        for key in path.split("."):
            if key not in value:
                raise not_sound(f"it lacks the field {path}")
            value = value[key]
        if not holds(value):
            raise not_sound(f"its {path} is not {rule}")
        values[path] = value
    if "files" not in document["reranker"]:
        raise not_sound("it lacks the field reranker.files")
    files = _files_of(document["reranker"]["files"], not_sound)
    return Recipe(
        name=name,
        candidates=values["candidates"],
        stand_in=False,
        record=document,
        repository=values["reranker.repository"],
        revision=values["reranker.revision"],
        files=files,
        runtime=dict(document["runtime"]),
        input=dict(document["input"]),
        to_generation=values["to_generation"],
    )


def read_recipe(name: str, rerankers_dir: Path | None, stand_in=None) -> Recipe:
    """The recipe of that name: from `stand_in` (a `standin.StandIns`) when it is given, and
    then only a stand-in recipe; otherwise from the file `<rerankers_dir>/<name>.json`, and
    then never a stand-in recipe. Raises `UnknownRecipe` or `NotSound`."""
    if stand_in is not None:
        row = stand_in.rerank_recipes.get(name)
        if row is None:
            raise UnknownRecipe(name)
        return Recipe(
            name=name,
            candidates=row["candidates"],
            stand_in=True,
            record={**row, "stand_in": True},
            _stand_ins=stand_in,
        )
    if not isinstance(name, str) or _NAME.fullmatch(name) is None:
        raise UnknownRecipe(name)
    file = Path(RERANKERS_DIR if rerankers_dir is None else rerankers_dir) / f"{name}.json"
    if not file.is_file():
        raise UnknownRecipe(name)
    return _read_record(name, file)


# --- The order ----------------------------------------------------------------------------------


def order_positions(scores: Sequence[float], rule: str = FIRST_TOP_K) -> list[int]:
    """The positions in the search (from 0) of the candidates in the order of `rule`.

    `first-top_k`: by score, highest first, equal scores in the order of the search (spec 7,
    FR-003). `rrf-c60-first-top_k`: by the fused score 1/(60 + rank in the search) + 1/(60 +
    rank in the order of `first-top_k`), both ranks counted from 1, highest first, equal fused
    scores in the order of the search; the fused scores are exact fractions, so equal sums are
    equal (specs/015-exp-fused-rerank, FR-002). Raises `ValueError` for another rule."""
    by_score = sorted(range(len(scores)), key=lambda position: (-scores[position], position))
    if rule == FIRST_TOP_K:
        return by_score
    if rule != RRF_C60:
        raise ValueError(f"there is no rule {rule!r} of to_generation")
    fused = [Fraction(1, _RRF_C + position + 1) for position in range(len(scores))]
    for rank, position in enumerate(by_score, start=1):
        fused[position] += Fraction(1, _RRF_C + rank)
    return sorted(range(len(scores)), key=lambda position: (-fused[position], position))


def reranked(
    passages: Sequence, scores: Sequence[float], top_k: int, rule: str = FIRST_TOP_K
) -> tuple[list, list]:
    """The pair (order, first): `order` every passage in the order of `rule` (see
    `order_positions`); `first` the first `top_k` of it, or all of them when there are fewer.
    Neither argument is changed."""
    order = [passages[position] for position in order_positions(scores, rule)]
    return order, order[:top_k]


# --- The files of a recipe ----------------------------------------------------------------------


def _digest_of(file: Path) -> tuple[int, str]:
    """The size and the SHA-256 of a file."""
    digest, size = hashlib.sha256(), 0
    with file.open("rb") as opened:
        while chunk := opened.read(_CHUNK):
            digest.update(chunk)
            size += len(chunk)
    return size, digest.hexdigest()


def _matches(file: Path, recorded: RecipeFile) -> bool:
    if not file.is_file():
        return False
    return _digest_of(file) == (recorded.bytes, recorded.sha256)


def _what(error: BaseException) -> str:
    """The failure of a fetch in words, without the library's message."""
    code = getattr(error, "code", None)
    if isinstance(code, int):
        return f"HTTP {code}"
    reason = getattr(error, "reason", None)
    if reason is not None:
        return str(reason)
    return str(error) or type(error).__name__


def _fetch_one(address: str, target: Path, item: RecipeFile, opener: Callable):
    """Fetch one file into a temporary file next to `target` and move it into place when its
    bytes and its SHA-256 are those of the record; return None then. Otherwise return the
    size and the SHA-256 of what arrived; reading stops once more bytes than recorded have
    arrived. The temporary file never stays behind. A failure of the fetch is raised."""
    target.parent.mkdir(parents=True, exist_ok=True)
    handle, name = tempfile.mkstemp(dir=target.parent, prefix=f".{target.name}.", suffix=".part")
    temporary = Path(name)
    try:
        digest, size = hashlib.sha256(), 0
        with (
            os.fdopen(handle, "wb") as written,
            opener(address, timeout=_FETCH_TIMEOUT_SECONDS) as response,
        ):
            while size <= item.bytes and (chunk := response.read(_CHUNK)):
                written.write(chunk)
                digest.update(chunk)
                size += len(chunk)
        if (size, digest.hexdigest()) != (item.bytes, item.sha256):
            return size, digest.hexdigest()
        os.replace(temporary, target)
        return None
    finally:
        temporary.unlink(missing_ok=True)


def fetch(recipe: Recipe, models_dir: Path | None, opener: Callable) -> int:
    """The work of `rerank fetch` (contracts/cli.md): fetch every file of the recipe into
    `<models_dir>/<recipe>/<path>`, each first into a temporary file of the same directory,
    and keep it only when its bytes and its SHA-256 are those of the record. A file that is
    there and matches is not fetched again. `opener` is called as `urllib.request.urlopen`
    is. Prints the lines and the verdict and returns the exit code."""
    if recipe.stand_in:
        cli.reason(f"the reranking recipe {recipe.name} is a stand-in and has no files to fetch")
        return cli.verdict(FETCH, "refused")
    for item in recipe.files:
        if not _HEX_64.fullmatch(item.sha256 or ""):
            cli.reason(f"the reranking recipe {recipe.name} records no digest for {item.path}")
            return cli.verdict(FETCH, "refused")
    directory = Path(MODELS_DIR if models_dir is None else models_dir) / recipe.name
    cli.result("recipe", recipe.name)
    cli.result("revision", recipe.revision)
    matched = True
    for item in recipe.files:
        target = directory / item.path
        if not _matches(target, item):
            address = _FETCH_URL.format(
                repository=recipe.repository, revision=recipe.revision, path=item.path
            )
            try:
                fetched = _fetch_one(address, target, item, opener)
            except (OSError, ValueError, http.client.HTTPException) as error:
                cli.reason(f"the file {item.path} could not be fetched: {_what(error)}")
                return cli.verdict(FETCH, "not carried out")
            if fetched is not None:
                size, hexdigest = fetched
                cli.difference(
                    f"{item.path}: {size} bytes, sha256 {hexdigest}; recorded "
                    f"{item.bytes} bytes, sha256 {item.sha256}"
                )
                matched = False
                continue
        cli.result("file", f"{item.path}, {item.bytes} bytes, sha256 {item.sha256}")
    if not matched:
        cli.result("model files", "not matched")
        return cli.verdict(FETCH, "failed")
    cli.result("model files", "matched")
    return cli.verdict(FETCH, "done")


# --- The reranker -------------------------------------------------------------------------------


def installed_versions() -> dict[str, str]:
    """`reranking_runtime`: the installed versions of the three packages of the runtime, read
    from their distribution metadata."""
    return {name: importlib.metadata.version(name) for name in RUNTIME}


def ready(recipe: Recipe, models_dir: Path | None) -> Reranker:
    """The `Reranker` of a recipe (step 10b). For a stand-in recipe, the stand-in reranker; no
    models directory is read and no runtime is imported. For any other: the runtime is
    installed, every file of the recipe is in `<models_dir>/<recipe>/` and matches its size
    and SHA-256, and the runtime opens the model with the settings of the recipe. Raises
    `NotReady`."""
    if recipe.stand_in:
        stand_in = recipe._stand_ins.reranker()
        return Reranker(recipe, stand_in.score)

    try:
        import numpy
        import onnxruntime
        import tokenizers
    except ImportError:
        raise NotReady(
            "the runtime of the reranker is not installed: uv sync --extra rerank"
        ) from None

    typed = Path(MODELS_DIR if models_dir is None else models_dir)
    directory = typed / recipe.name
    for item in recipe.files:
        file = directory / item.path
        if not file.is_file():
            raise NotReady(
                f"the file {item.path} of the reranking recipe {recipe.name} is missing in "
                f"{typed.as_posix()}"
            )
        if not _matches(file, item):
            raise NotReady(
                f"the file {item.path} of the reranking recipe {recipe.name} does not match "
                "its recorded digest"
            )
    of_role = {item.role: directory / item.path for item in recipe.files}

    try:
        options = onnxruntime.SessionOptions()
        options.intra_op_num_threads = recipe.runtime["intra_op_threads"]
        options.inter_op_num_threads = recipe.runtime["inter_op_threads"]
        options.execution_mode = onnxruntime.ExecutionMode.ORT_SEQUENTIAL
        options.graph_optimization_level = onnxruntime.GraphOptimizationLevel.ORT_ENABLE_ALL
        session = onnxruntime.InferenceSession(
            str(of_role["model"]),
            sess_options=options,
            providers=[recipe.runtime["execution_provider"]],
        )
        tokenizer = tokenizers.Tokenizer.from_file(str(of_role["tokenizer"]))
        tokenizer.enable_truncation(
            max_length=recipe.input["max_tokens"], strategy=recipe.input["truncation"]
        )
        tokenizer.no_padding()
    except Exception as error:
        raise NotReady(
            f"the reranker {recipe.name} could not be opened ({type(error).__name__})"
        ) from None

    def score(question: str, text: str, *, article_id=None, position=0) -> float:
        # One pair per pass, without padding: the question first, the passage as indexed.
        encoded = tokenizer.encode(question, text)
        feed = {
            "input_ids": numpy.array([encoded.ids], dtype=numpy.int64),
            "attention_mask": numpy.array([encoded.attention_mask], dtype=numpy.int64),
            "token_type_ids": numpy.array([encoded.type_ids], dtype=numpy.int64),
        }
        logits = session.run(["logits"], feed)[0]
        return float(numpy.float32(logits[0][0]))

    return Reranker(recipe, score)

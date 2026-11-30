"""Helpers shared by the unit tests of spec 7 (tasks T016 to T020 of
specs/007-exp-reranker/tasks.md). Nothing here is a test, and nothing here imports the package
at import time: a test that needs a module of the package imports it itself and fails on its
own while the module does not exist.

- `RerankWorld`: spec 3's `World` (tests/unit/_skeleton_helpers.py), with the stand-ins read
  as they are and only their embedder and generator wrapped to count model calls, so that
  whatever the stand-in directory gives for the reranker reaches the command unchanged.
- `real_recipe_record`: a recipe record in the form and key order of contracts/records.md,
  for files written by a test, with their own bytes and SHA-256.
- `FakeRuntime`: three small packages `onnxruntime`, `tokenizers` and `numpy`, each with the
  metadata of an installed distribution, put on `sys.path` for one test, so that step 10b
  finds a runtime "installed" without the real one; and `BlockedRuntime`, which makes the
  three names impossible to import for one test. Neither imports the real runtime.
- `Through`: a reranker that hands every call to the reranker that `reranking.ready` gave,
  with a test's change to `score`; it takes the arguments of `score` as they come, so the
  tests do not fix how the pipeline passes a pair.

The documents named are in specs/007-exp-reranker/.
"""

import hashlib
import importlib
import json
import sys
from pathlib import Path

from _skeleton_helpers import World

DATA = Path(__file__).resolve().parents[1] / "data"
STAND_IN = DATA / "stand-in"
CONFIGS = DATA / "configs"
RUNTIME = ("onnxruntime", "tokenizers", "numpy")
REVISION = "233902d25c440f23af6f7d6e94d2946bac0bee0a"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# --- A world in which the stand-in reranker reaches the command ---------------------------------


class RerankWorld(World):
    """`World`, whose `standin.read` returns the `StandIns` of the directory itself, with its
    question embedder replaced by a counting one and its `generator` by a method that returns
    a counting generator. Everything else of the stand-ins, the reranker included, is that of
    the package."""

    def _count_model_calls(self, monkeypatch) -> None:
        standin = importlib.import_module("wixqa_rag.standin")
        providers = importlib.import_module("wixqa_rag.providers")
        real_read = standin.read
        world = self

        class CountingEmbedder:
            def __init__(self, real) -> None:
                self._real = real
                self.model = real.model

            def embed(self, text, time_left):
                world.model_calls.append("embedding")
                return self._real.embed(text, time_left)

        class CountingGenerator:
            def __init__(self, real) -> None:
                self._real = real
                self.model = real.model

            def generate(self, instructions, message, time_left):
                world.model_calls.append("generation")
                made = world.model_calls.count("generation")
                if world.fail_generation_at == made:
                    raise providers.RunFailure("the provider rejected the key (HTTP 401)")
                return self._real.generate(instructions, message, time_left)

        def counted(directory):
            stand_ins = real_read(directory)
            stand_ins.question_embedder = CountingEmbedder(stand_ins.question_embedder)
            real_generator = stand_ins.generator
            stand_ins.generator = lambda service_tier: CountingGenerator(
                real_generator(service_tier)
            )
            return stand_ins

        monkeypatch.setattr(standin, "read", counted)


# --- A recipe that is not a stand-in, with files of a test --------------------------------------

MODEL_BYTES = b"a file that stands for onnx/model.onnx in a test\n"
TOKENIZER_BYTES = b'{"a file that stands for": "tokenizer.json in a test"}\n'


def real_recipe_record(
    name: str,
    candidates: int = 4,
    model: bytes = MODEL_BYTES,
    tokenizer: bytes = TOKENIZER_BYTES,
) -> dict:
    """A recipe record of contracts/records.md, "`evals/rerankers/ce-minilm-l6-n50.json`",
    for two small files of a test: their bytes and SHA-256 are those of `model` and
    `tokenizer`. Every other value is that of the contract."""
    return {
        "name": name,
        "reranker": {
            "kind": "cross-encoder",
            "repository": "cross-encoder/ms-marco-MiniLM-L6-v2",
            "revision": REVISION,
            "files": [
                {
                    "path": "onnx/model.onnx",
                    "role": "model",
                    "bytes": len(model),
                    "sha256": sha256(model),
                },
                {
                    "path": "tokenizer.json",
                    "role": "tokenizer",
                    "bytes": len(tokenizer),
                    "sha256": sha256(tokenizer),
                },
            ],
        },
        "runtime": {
            "name": "onnxruntime",
            "execution_provider": "CPUExecutionProvider",
            "intra_op_threads": 4,
            "inter_op_threads": 1,
            "execution_mode": "sequential",
            "graph_optimization": "all",
            "pairs_per_pass": 1,
        },
        "candidates": candidates,
        "input": {
            "order": "question, passage",
            "passage_text": "as-indexed",
            "max_tokens": 512,
            "truncation": "only_second",
        },
        "score": "logits[0]",
        "ties": "earlier-retrieved-first",
        "to_generation": "first-top_k",
    }


def write_recipe(directory: Path, record: dict, name: str | None = None) -> Path:
    """Write a recipe record as `<directory>/<name>.json`, two spaces and a final line
    feed."""
    file = directory / f"{name or record['name']}.json"
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return file


def write_model_files(
    models_dir: Path,
    recipe: str,
    model: bytes | None = MODEL_BYTES,
    tokenizer: bytes | None = TOKENIZER_BYTES,
) -> None:
    """The files of a recipe in a models directory, `<models_dir>/<recipe>/<path>`
    (contracts/cli.md, `--models-dir`); None leaves a file out."""
    for path, data in (("onnx/model.onnx", model), ("tokenizer.json", tokenizer)):
        if data is not None:
            file = models_dir / recipe / path
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(data)


# --- A runtime that stands for the real one, and a runtime that is absent -----------------------

VERSIONS = {"onnxruntime": "1.32.0", "tokenizers": "0.23.3", "numpy": "2.5.5"}

_ONNXRUNTIME = '''"""Stands for onnxruntime in a test of spec 7. It opens no model."""

opened = []


class Fail(Exception):
    """What the real runtime raises for a file that is not a model."""


class GraphOptimizationLevel:
    ORT_DISABLE_ALL = 0
    ORT_ENABLE_BASIC = 1
    ORT_ENABLE_EXTENDED = 2
    ORT_ENABLE_ALL = 99


class ExecutionMode:
    ORT_SEQUENTIAL = 0
    ORT_PARALLEL = 1


class SessionOptions:
    def __init__(self):
        self.intra_op_num_threads = 0
        self.inter_op_num_threads = 0
        self.execution_mode = ExecutionMode.ORT_SEQUENTIAL
        self.graph_optimization_level = GraphOptimizationLevel.ORT_ENABLE_ALL


class InferenceSession:
    def __init__(self, path, sess_options=None, providers=None, **options):
        opened.append(str(path))
        raise Fail("the file is not a model")


def get_available_providers():
    return ["CPUExecutionProvider"]


__version__ = "1.32.0"
'''

_TOKENIZERS = '''"""Stands for tokenizers in a test of spec 7."""


class _Anything:
    def __getattr__(self, name):
        return lambda *arguments, **options: None


class Tokenizer(_Anything):
    @staticmethod
    def from_file(path):
        return Tokenizer()


__version__ = "0.23.3"
'''

_NUMPY = '''"""Stands for numpy in a test of spec 7."""

int64 = int
float32 = float
__version__ = "2.5.5"
'''


class FakeRuntime:
    """Writes the three packages and their distribution metadata under `root` and puts `root`
    first on `sys.path` for one test (with `monkeypatch`), removing any of the three names
    from `sys.modules` before and after. `opened()` lists the model files that the stand-in
    `onnxruntime.InferenceSession` was asked to open."""

    def __init__(self, root: Path, monkeypatch) -> None:
        self.root = root
        for name, text in (
            ("onnxruntime", _ONNXRUNTIME),
            ("tokenizers", _TOKENIZERS),
            ("numpy", _NUMPY),
        ):
            package = root / name
            package.mkdir(parents=True, exist_ok=True)
            (package / "__init__.py").write_text(text, encoding="utf-8")
            info = root / f"{name}-{VERSIONS[name]}.dist-info"
            info.mkdir(exist_ok=True)
            (info / "METADATA").write_text(
                f"Metadata-Version: 2.1\nName: {name}\nVersion: {VERSIONS[name]}\n",
                encoding="utf-8",
            )
            (info / "RECORD").write_text("", encoding="utf-8")
        _forget_runtime(monkeypatch)
        monkeypatch.syspath_prepend(str(root))
        importlib.invalidate_caches()

    def opened(self) -> list[str]:
        module = sys.modules.get("onnxruntime")
        return [] if module is None else list(getattr(module, "opened", []))


class _Blocker:
    """A finder that refuses the three names of the runtime."""

    @staticmethod
    def find_spec(name, path=None, target=None):
        if name.split(".")[0] in RUNTIME:
            raise ModuleNotFoundError(f"No module named {name!r}", name=name)
        return None


class BlockedRuntime:
    """Makes `onnxruntime`, `tokenizers` and `numpy` impossible to import for one test: they
    are removed from `sys.modules` and a finder before every other refuses them. Where the
    extra is installed, its distribution metadata is still found; the tiers in which these
    tests run do not install it (plan.md, "Where the commands run")."""

    def __init__(self, monkeypatch) -> None:
        _forget_runtime(monkeypatch)
        monkeypatch.setattr(sys, "meta_path", [_Blocker(), *sys.meta_path])
        importlib.invalidate_caches()


def _forget_runtime(monkeypatch) -> None:
    """Remove the three names, and what is imported below them, from `sys.modules` for one
    test: after it, `sys.modules` holds what it held before, and nothing that the test
    imported under these names."""
    for name in list(sys.modules):
        if name.split(".")[0] in RUNTIME:
            monkeypatch.delitem(sys.modules, name)
    for name in RUNTIME:
        # Recorded as absent, so that the undo removes what the test imports under it.
        monkeypatch.setitem(sys.modules, name, None)
        del sys.modules[name]


# --- A reranker that hands its calls on ---------------------------------------------------------


class Through:
    """A reranker that hands every attribute to `inner`, the reranker that `reranking.ready`
    returned, and every call of `score` to `on_score(number, call)`, where `number` counts
    the calls from 1 and `call()` asks `inner`. The arguments of `score` are passed on as they
    come."""

    def __init__(self, inner, on_score) -> None:
        self._inner = inner
        self._on_score = on_score
        self.calls = 0

    def score(self, *arguments, **options):
        self.calls += 1
        return self._on_score(self.calls, lambda: self._inner.score(*arguments, **options))

    def __getattr__(self, name):
        return getattr(self._inner, name)

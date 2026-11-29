"""Helpers shared by the unit tests of spec 3's Phase 4 (tasks T051 to T059).

Nothing here is a test, and nothing here imports the package at import time: a test that
needs a module of the package imports it itself and fails on its own while the module does
not exist. The documents named are in specs/003-end-to-end-skeleton/.
"""

import copy
import json
import math
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
HARNESS = DATA / "harness"
SETS = DATA / "sets"
CONFIGS = DATA / "configs"
STAND_IN = DATA / "stand-in"

INSTRUCTIONS = (
    "You answer questions from users of Wix, a website builder. Use only the help-center "
    "passages given in the message. When the answer is a procedure, give the steps in order. "
    "Do not add anything that the passages do not say. If the passages do not contain what is "
    "needed to answer the question, reply with exactly this sentence and nothing else: "
    "I don't know."
)


def read_json(file: Path):
    return json.loads(file.read_text(encoding="utf-8"))


def read_rows(file: Path) -> list[dict]:
    return [json.loads(line) for line in file.read_text(encoding="utf-8").split("\n") if line]


def write_json(file: Path, document) -> Path:
    """Write a document as contracts/records.md writes a config: two spaces, a line feed."""
    file.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(document, indent=2, ensure_ascii=False) + "\n"
    file.write_text(text, encoding="utf-8")
    return file


def baseline_001() -> dict:
    """contracts/records.md, "Pipeline config": `evals/configs/baseline-001.json`, copied by
    hand."""
    return {
        "name": "baseline-001",
        "index": "wixqa-001",
        "models": {"embedding": "text-embedding-3-small", "generation": "gpt-6-luna"},
        "prompts": {
            "instructions": INSTRUCTIONS,
            "layout": "passages-question-v1",
            "no_answer": "I don't know.",
        },
        "retrieval": {"similarity": "cosine", "search": "exact", "top_k": 5},
        "reranking": {"enabled": False},
        "context": {"passages": "all-retrieved", "passage_text": "whole"},
        "generation": {
            "reasoning_effort": "none",
            "max_output_tokens": 1000,
            "temperature": None,
            "prompt_cache": "off",
            "service_tier": "default",
        },
        "limits": {"timeout_seconds": 60, "max_calls": 4, "retry_wait_seconds": 2},
        "seeds": {},
        "concurrency": 1,
        "prices": [
            {
                "model": "text-embedding-3-small",
                "usd_per_million_input_tokens": 0.02,
                "usd_per_million_output_tokens": 0.0,
            },
            {
                "model": "gpt-6-luna",
                "usd_per_million_input_tokens": 0.1,
                "usd_per_million_output_tokens": 0.5,
            },
        ],
    }


def example_config(name: str) -> dict:
    """The document of a config of `tests/data/configs/`."""
    return read_json(CONFIGS / f"{name}.json")


def changed(document: dict, path: str, value) -> dict:
    """A copy of a config with the value at a dotted path replaced."""
    result = copy.deepcopy(document)
    target = result
    *parents, last = path.split(".")
    for key in parents:
        target = target[key]
    target[last] = value
    return result


def without(document: dict, path: str) -> dict:
    """A copy of a config without the field at a dotted path."""
    result = copy.deepcopy(document)
    target = result
    *parents, last = path.split(".")
    for key in parents:
        target = target[key]
    del target[last]
    return result


def articles() -> list[dict]:
    return read_rows(HARNESS / "hx.jsonl")


def questions() -> dict[str, dict]:
    """Question identifier -> row, for the three question parts of `tests/data/harness/`."""
    return {
        f"{part}-{number:03d}": row
        for part in ("hxa", "hxb", "hxc")
        for number, row in enumerate(read_rows(HARNESS / f"{part}.jsonl"), 1)
    }


def stand_in_vectors() -> dict[str, list]:
    """Text -> vector, for every text of the embedding stand-in that has one."""
    return {
        entry["text"]: entry["vector"]
        for entry in read_json(STAND_IN / "embedding.json")["texts"]
        if "vector" in entry
    }


def cosine(first, second) -> float:
    dot = sum(a * b for a, b in zip(first, second, strict=True))
    return dot / (math.sqrt(sum(a * a for a in first)) * math.sqrt(sum(b * b for b in second)))


def passages_of_the_harness() -> list[tuple[str, int, str, list]]:
    """The six passages of the index `harness`, in the order of the corpus: article id,
    position, text and vector. Each article is one passage, and the texts of the stand-in
    file are those passages (tests/unit/test_skeleton_example_data.py shows both)."""
    texts = read_json(STAND_IN / "embedding.json")["texts"][:6]
    return [
        (article["id"], 0, entry["text"], entry["vector"])
        for article, entry in zip(articles(), texts, strict=True)
    ]


def nearest(vector, top_k: int) -> list[tuple[str, int, str, float]]:
    """What `store.search` returns for the index `harness` (contracts/pipeline.md): the
    `top_k` passages most similar to the vector, most similar first, passages of equal
    similarity by article id and position, as tuples of article id, position, text and
    similarity."""
    scored = [
        (article_id, number, text, cosine(vector, of_passage))
        for article_id, number, text, of_passage in passages_of_the_harness()
    ]
    return sorted(scored, key=lambda item: (-item[3], item[0], item[1]))[:top_k]


class FakeClock:
    """A clock of the test: it moves only when a double says that time passed."""

    def __init__(self, start: float = 1000.0) -> None:
        self.now = start
        self.slept: list[float] = []

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds

    def sleep(self, seconds: float) -> None:
        """The function that waits: it records the wait and moves the clock by it."""
        self.slept.append(seconds)
        self.now += seconds


# --- A world for `making.command` (tasks T058 and T059) -----------------------------------------

INVENTED_STORE = "postgresql://invented-user:invented-word@store.invalid:5432/never-reached"
INVENTED_KEY = "sk-invented-key-that-is-never-sent-4b8d1e"
VERDICTS = ("done", "stopped", "refused", "not carried out")


def build_record_of_the_harness(model: str = "stand-in-embedding") -> dict:
    """The build record of the index `harness` as a build with the stand-in writes it (spec
    1's contracts/records.md, "Build record"; contracts/cli.md, the output of AC-001)."""
    import hashlib

    corpus = (HARNESS / "hx.jsonl").read_bytes()
    return {
        "index": "harness",
        "dataset": {
            "name": "harness",
            "revision": None,
            "corpus_sha256": hashlib.sha256(corpus).hexdigest(),
        },
        "embedding": {
            "provider": "stand-in",
            "model_requested": model,
            "model_reported": model,
            "dimensions": 6,
        },
        "splitting": {"rule": "line-pack-v1", "max_chars": 2000},
        "articles": 6,
        "passages": 6,
        "articles_without_passages": [],
        "tokens_embedded": 300,
        "price_usd_per_million_tokens": 1.0,
        "cost_usd": 0.0003,
        "started_at": "2026-12-01T09:00:00Z",
        "commit": "0123456789abcdef0123456789abcdef01234567",
        "uncommitted_changes": False,
    }


def audit_document(version: str, outcome: str = "passed", missing: tuple[str, ...] = ()) -> dict:
    """The audit result of the index `harness` with a question set of `tests/data/sets`, as
    the gate of spec 1 returns it for an audit with `--set`."""
    import hashlib

    record = read_json(SETS / f"{version}.json")
    return {
        "index": "harness",
        "dataset": {"name": "harness", "revision": None},
        "question_set": {
            "description": f"question set {version} ({record['role']})",
            "parts": [part["name"] for part in record["dataset"]["parts"]],
            "questions": record["count"],
            "version": version,
            "role": record["role"],
            "fingerprint": hashlib.sha256((SETS / f"{version}.json").read_bytes()).hexdigest(),
        },
        "articles_in_corpus": 6 + len(missing),
        "articles_in_index": 6,
        "missing_from_index": list(missing),
        "not_in_corpus": [],
        "unknown_references": [],
        "questions_without_article_ids": 0,
        "outcome": outcome,
        "audited_at": "2026-12-01T09:29:00Z",
    }


class ConnectionDouble:
    """Stands for a connection to the store. Every SQL statement of the project stays in
    `store.py` (contracts/pipeline.md), so nothing executes a statement on it."""

    closed = False

    def execute(self, *arguments, **keywords):
        raise AssertionError("a statement was executed outside the functions of `store`")

    def cursor(self, *arguments, **keywords):
        raise AssertionError("a cursor was opened outside the functions of `store`")

    def commit(self) -> None:
        pass

    def rollback(self) -> None:
        pass

    def close(self) -> None:
        self.closed = True

    def __enter__(self):
        return self

    def __exit__(self, *arguments) -> None:
        self.close()


class World:
    """A temporary repository root in which `making.command` is typed, with doubles for the
    audit gate and for the store.

    The root holds `dataset.json`, the data directory `data/harness`, the sets directory
    `data/sets`, the configs `configs/`, the stand-in directory `stand-in/`, and the build
    record `data/indexes/harness/build.json`. `settle(monkeypatch)` makes the root the
    current directory, sets an invented connection string, removes the provider key, and
    replaces:

    - `audit.require_passed_audit`, the gate of spec 1, by a function that returns a passed
      result for the question set, or raises `AuditNotPassed` with `self.audit_result`;
    - `store.connect`, `store.state_of`, `store.article_ids`, `store.search` and
      `store.longest_passage_bytes`, the names through which the command reaches the store,
      by functions that answer for the index `harness` from the example data;
    - `standin.read` by a function that reads the directory and counts every model call;
    - `openai.OpenAI` by a function that fails the test: no real client is ever made.
    """

    def __init__(self, root: Path) -> None:
        import shutil

        self.root = root
        shutil.copytree(HARNESS, root / "data" / "harness")
        shutil.copytree(SETS, root / "data" / "sets")
        shutil.copytree(CONFIGS, root / "configs")
        shutil.copytree(STAND_IN, root / "stand-in")
        self.build_record = build_record_of_the_harness()
        write_json(root / "data" / "indexes" / "harness" / "build.json", self.build_record)
        self.runs_dir = root / "data" / "runs"
        self.audit_calls: list[dict] = []
        self.audit_result = None
        self.connections: list[ConnectionDouble] = []
        self.searches: list[dict] = []
        self.model_calls: list[str] = []
        self.fail_generation_at: int | None = None
        self.unreachable = False

    # The arguments of the command, as the command line gives them: paths relative to the
    # root, and the budget as the text that was typed.
    DATA_DIR = Path("data/harness")
    SETS_DIR = Path("data/sets")
    RUNS_DIR = Path("data/runs")
    STAND_IN_DIR = Path("stand-in")

    def config(self, name: str) -> Path:
        return Path("configs") / f"{name}.json"

    def write_config(self, document: dict) -> Path:
        write_json(self.root / "configs" / f"{document['name']}.json", document)
        return self.config(document["name"])

    def quick_config(self, source: str = "harness", **limits) -> Path:
        """A copy of an example config with short limits, so that the question whose
        generation does not answer in time costs a third of a second and not two."""
        document = example_config(source)
        document["name"] = f"{source}-quick"
        document["limits"] = {
            "timeout_seconds": 0.3,
            "max_calls": 4,
            "retry_wait_seconds": 0.01,
        } | limits
        return self.write_config(document)

    def arguments(self, **changes) -> dict:
        """The arguments of a run on the example with stand-ins, into `data/runs`."""
        arguments = {
            "config_file": self.config("harness"),
            "question_set": "harness",
            "name": "harness",
            "budget_usd": None,
            "stand_in": self.STAND_IN_DIR,
            "data_dir": self.DATA_DIR,
            "sets_dir": self.SETS_DIR,
            "runs_dir": self.RUNS_DIR,
        }
        return arguments | changes

    def settle(self, monkeypatch) -> None:
        import importlib

        import openai

        monkeypatch.chdir(self.root)
        monkeypatch.setenv("DATABASE_URL", INVENTED_STORE)
        monkeypatch.delenv("OPENAI_API_KEY", raising=False)

        audit = importlib.import_module("wixqa_rag.audit")
        store = importlib.import_module("wixqa_rag.store")

        def require_passed_audit(
            index, data_dir=None, questions=None, *, question_set=None, sets_dir=None
        ):
            self.audit_calls.append(
                {
                    "index": index,
                    "data_dir": data_dir,
                    "question_set": question_set,
                    "sets_dir": sets_dir,
                }
            )
            if self.audit_result is not None:
                raise audit.AuditNotPassed(self.audit_result)
            return audit.AuditResult.from_document(audit_document(question_set))

        def connect():
            if self.unreachable:
                raise store.Unreachable()
            self.connections.append(ConnectionDouble())
            return self.connections[-1]

        def search(connection, index, vector, top_k, time_left):
            self.searches.append({"index": index, "vector": list(vector), "top_k": top_k})
            return nearest(vector, top_k)

        monkeypatch.setattr(audit, "require_passed_audit", require_passed_audit)
        monkeypatch.setattr(store, "connect", connect)
        monkeypatch.setattr(
            store, "state_of", lambda connection, index: (store.COMPLETE, self.build_record)
        )
        monkeypatch.setattr(
            store, "article_ids", lambda connection, index: {a["id"] for a in articles()}
        )
        monkeypatch.setattr(store, "search", search, raising=False)
        monkeypatch.setattr(
            store,
            "longest_passage_bytes",
            lambda connection, index: longest_passage_bytes(),
            raising=False,
        )

        def no_client(**options):
            raise AssertionError("a client of the provider was made")

        monkeypatch.setattr(openai, "OpenAI", no_client)
        self._count_model_calls(monkeypatch)

    def _count_model_calls(self, monkeypatch) -> None:
        import importlib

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

        class CountingStandIns:
            def __init__(self, real) -> None:
                self._real = real
                self.question_embedder = CountingEmbedder(real.question_embedder)
                self.index_embedder = real.index_embedder

            def generator(self, service_tier):
                return CountingGenerator(self._real.generator(service_tier))

        monkeypatch.setattr(
            standin, "read", lambda directory: CountingStandIns(real_read(directory))
        )

    def command(self, capsys, **changes):
        """Type the command with the arguments of the example and the changes of a test."""
        import importlib

        making = importlib.import_module("wixqa_rag.making")
        capsys.readouterr()
        exit_code = making.command(**self.arguments(**changes))
        captured = capsys.readouterr()
        return Typed(exit_code, captured.out, captured.err)

    def held(self, directory: Path | None = None) -> dict[str, bytes]:
        """Every file and every directory below a runs directory of the root: what it holds."""
        folder = self.runs_dir if directory is None else self.root / directory
        if not folder.exists():
            return {}
        return {
            found.relative_to(folder).as_posix() + ("/" if found.is_dir() else ""): (
                b"" if found.is_dir() else found.read_bytes()
            )
            for found in sorted(folder.rglob("*"))
        }


class Typed:
    """What one call of the command left behind: its exit code and its output."""

    def __init__(self, exit_code: int, stdout: str, stderr: str) -> None:
        self.exit_code = exit_code
        self.stdout = stdout
        self.stderr = stderr
        self.lines = stdout.splitlines()

    @property
    def last_line(self) -> str:
        return self.lines[-1] if self.lines else ""

    @property
    def reasons(self) -> list[str]:
        return [line[len("reason: ") :] for line in self.lines if line.startswith("reason: ")]

    @property
    def differences(self) -> list[str]:
        return [
            line[len("difference: ") :] for line in self.lines if line.startswith("difference: ")
        ]

    def value(self, name: str) -> str:
        """The value of the one result line `name: value`."""
        (line,) = [line for line in self.lines if line.startswith(f"{name}: ")]
        return line[len(name) + 2 :]


def longest_passage_bytes() -> int:
    return max(len(text.encode("utf-8")) for _, _, text, _ in passages_of_the_harness())


def git(root: Path, *arguments: str) -> str:
    """Run Git in a temporary checkout, with an invented author and no settings of the
    person who runs the tests."""
    import os
    import subprocess

    environment = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith("GIT_") and key not in ("DATABASE_URL", "OPENAI_API_KEY")
    } | {
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_SYSTEM": os.devnull,
        "GIT_AUTHOR_NAME": "A test",
        "GIT_AUTHOR_EMAIL": "test@example.invalid",
        "GIT_COMMITTER_NAME": "A test",
        "GIT_COMMITTER_EMAIL": "test@example.invalid",
    }
    done = subprocess.run(
        ["git", *arguments], cwd=root, env=environment, capture_output=True, text=True, check=True
    )
    return done.stdout.strip()


def make_checkout(root: Path, ignore: tuple[str, ...] = ()) -> str:
    """Make the root a Git checkout with one commit that holds every file of the root but
    the ignored folders, and return the hash of the commit."""
    if ignore:
        (root / ".gitignore").write_text("".join(f"{name}\n" for name in ignore), encoding="utf-8")
    git(root, "init", "--quiet")
    git(root, "add", "--all")
    git(root, "commit", "--quiet", "--message", "the code of the test")
    return git(root, "rev-parse", "HEAD")

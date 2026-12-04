"""Helpers shared by every test.

The helper `run_command` runs a command line exactly as the spec writes it
(specs/001-corpus-and-audit/spec.md, "Acceptance Checks" and "Assumptions"): through a POSIX
shell, at the repository root, in the Python environment of the test run.

It also prints the command line and the standard output of the command to the standard output
of the test. pytest captures that output for each test, and the workflows read the verdict
lines of the commands from pytest's JUnit report (.github/scripts/junit_annotations.py).

The value of a setting (contracts/cli.md, "Settings") never leaves the helper: where a command
printed one, the helper replaces it before it prints or returns the text, and the result names
the setting in `settings_printed`.
"""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path

import pytest

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent

# The settings of contracts/cli.md, "Settings". A command never prints the value of one.
SETTING_NAMES = ("DATABASE_URL", "OPENAI_API_KEY")

# A shorter value is not looked for in the output: it would be found by chance.
SHORTEST_VALUE_LOOKED_FOR = 8

EXAMPLE_DATA = REPOSITORY_ROOT / "tests" / "data" / "example"

# The verdict lines of the commands of spec 1 and of spec 2 (their contracts/cli.md, "Verdict
# lines"), and those of `run make` of spec 3 (specs/003-end-to-end-skeleton/contracts/cli.md,
# "Verdict lines"): `run make` alone has the verdict word `stopped`, for a run that stopped at
# its budget (exit code 3), and it has neither `passed` nor `failed`.
VERDICT_LINE = re.compile(
    r"(dataset fetch|dataset check|index build|audit|set build|set check"
    r"|run report|run check|run compare): (done|passed|failed|refused|not carried out)"
    r"|run make: (done|stopped|refused|not carried out)"
    # The commands of spec 009 (specs/009-judge-and-calibration/contracts/cli.md): `judge make`
    # alone has the verdict word `stopped`, for a judging that stopped at its budget.
    r"|(calibration build|calibration check|judge check|judge report):"
    r" (done|passed|failed|refused|not carried out)"
    r"|judge make: (done|stopped|refused|not carried out)"
)

HARNESS_DATA = REPOSITORY_ROOT / "tests" / "data" / "harness"
EXAMPLE_SETS = REPOSITORY_ROOT / "tests" / "data" / "sets"

# Where an acceptance check of spec 2 writes the question sets that it builds from example
# data: `--sets-dir data/sets`, in the folder `data/` that Git ignores
# (specs/002-evaluation-harness/data-model.md, "Question set").
BUILT_SETS = REPOSITORY_ROOT / "data" / "sets"

# A full commit hash that is not the pinned revision of the repository, so that a place or an
# address in a test can only come from the `dataset.json` of the temporary repository root.
OTHER_REVISION = "0123456789abcdef0123456789abcdef01234567"


@dataclass(frozen=True)
class CommandResult:
    """What one command line left behind."""

    command: str
    exit_code: int
    # Standard output and standard error as text. Where the command printed the value of a
    # setting, the value is replaced by "<value of NAME>".
    stdout: str
    stderr: str
    # The names of the settings whose value the command printed, on either stream. A test of
    # FR-017 expects this to be empty.
    settings_printed: tuple[str, ...] = ()

    @property
    def lines(self) -> list[str]:
        """The lines of standard output, in order."""
        return self.stdout.splitlines()

    @property
    def last_line(self) -> str:
        """The last line of standard output: the verdict line (contracts/cli.md, "Output")."""
        lines = self.lines
        return lines[-1] if lines else ""

    def blocks(self) -> list[list[str]]:
        """The lines of standard output, one list for each command of a line that chains
        several commands with `&&`: a command prints its verdict line last, so a block ends
        with a verdict line. Lines after the last verdict line form a block of their own."""
        blocks: list[list[str]] = [[]]
        for line in self.lines:
            blocks[-1].append(line)
            if VERDICT_LINE.fullmatch(line):
                blocks.append([])
        return blocks if blocks[-1] else blocks[:-1]

    @property
    def reasons(self) -> list[str]:
        """The `reason:` lines of standard output, without the `reason: ` in front."""
        return [line[len("reason: ") :] for line in self.lines if line.startswith("reason: ")]

    @property
    def differences(self) -> list[str]:
        """The `difference:` lines of standard output, without the `difference: ` in front."""
        return [
            line[len("difference: ") :] for line in self.lines if line.startswith("difference: ")
        ]


def _environment(changes: Mapping[str, str | None] | None) -> dict[str, str]:
    """The environment of the test run, with the changes of one command applied."""
    environment = dict(os.environ)
    # "python" in a command line is the interpreter of the test run, also when the tests were
    # started without activating the project's environment.
    interpreter_folder = str(Path(sys.executable).parent)
    folders = environment.get("PATH", "").split(os.pathsep)
    if folders[0] != interpreter_folder:
        environment["PATH"] = os.pathsep.join([interpreter_folder, *filter(None, folders)])
    for name, value in (changes or {}).items():
        if value is None:
            environment.pop(name, None)
        else:
            environment[name] = value
    return environment


def _values_to_hide(environment: Mapping[str, str]) -> dict[str, set[str]]:
    """The values of the settings that a command could have received."""
    values: dict[str, set[str]] = {}
    for name in SETTING_NAMES:
        for source in (os.environ, environment):
            value = source.get(name, "")
            if len(value) >= SHORTEST_VALUE_LOOKED_FOR:
                values.setdefault(name, set()).add(value)
    return values


def _hide(text: str, values: Mapping[str, set[str]]) -> tuple[str, set[str]]:
    """Replace every value of a setting in the text; return the text and the settings found."""
    found: set[str] = set()
    for name, candidates in values.items():
        for value in sorted(candidates, key=len, reverse=True):
            if value in text:
                found.add(name)
                text = text.replace(value, f"<value of {name}>")
    return text, found


def _run_command(
    command: str,
    *,
    env: Mapping[str, str | None] | None = None,
    cwd: Path | None = None,
    timeout: float | None = None,
) -> CommandResult:
    environment = _environment(env)
    folder = REPOSITORY_ROOT if cwd is None else Path(cwd)
    completed = subprocess.run(
        ["/bin/sh", "-c", command],
        cwd=folder,
        env=environment,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        timeout=timeout,
        check=False,
    )

    values = _values_to_hide(environment)
    shown_command, _ = _hide(command, values)
    stdout, found_in_stdout = _hide(completed.stdout.decode("utf-8", errors="replace"), values)
    stderr, found_in_stderr = _hide(completed.stderr.decode("utf-8", errors="replace"), values)

    # The output of the test: the command line, then the standard output of the command as
    # the command printed it, so that a verdict line stays a line of its own.
    print(f"$ {shown_command}")
    if folder != REPOSITORY_ROOT:
        print(f"[typed in {folder}]")
    if stdout:
        print(stdout, end="" if stdout.endswith("\n") else "\n")
    print(f"[exit code {completed.returncode}]", flush=True)
    if stderr:
        print(stderr, end="" if stderr.endswith("\n") else "\n", file=sys.stderr, flush=True)

    return CommandResult(
        command=shown_command,
        exit_code=completed.returncode,
        stdout=stdout,
        stderr=stderr,
        settings_printed=tuple(sorted(found_in_stdout | found_in_stderr)),
    )


@pytest.fixture
def run_command() -> Callable[..., CommandResult]:
    """Run one command line of the spec and return its exit code and its output.

        result = run_command("python -m wixqa_rag dataset check --data-dir tests/data/example")
        assert result.exit_code == 0
        assert result.last_line == "dataset check: passed"

    - `command` is passed unchanged to a POSIX shell (`/bin/sh -c`), so `&&` and `env -u NAME`
      work as they do when an operator types the line.
    - The command is typed at the repository root. `cwd` names another folder, for a command
      that is tried in a temporary repository root.
    - The environment is that of the test run, so `DATABASE_URL` and `OPENAI_API_KEY` reach
      the command when the run has them. `env` changes it for this one command: a string sets
      a variable, and `None` removes it, for example `env={"OPENAI_API_KEY": None}`.
    - `timeout` is in seconds. Without it the helper sets no time limit.
    """
    return _run_command


@pytest.fixture(scope="session")
def repository_root() -> Path:
    """The root of the checkout, where the commands of the spec are typed."""
    return REPOSITORY_ROOT


@pytest.fixture
def temporary_root(tmp_path: Path) -> Path:
    """A temporary folder that stands for the repository root.

    It holds a copy of the repository's `dataset.json` and nothing else. A test that tries code
    which reads or writes below the current directory works here, so that no file appears in
    the checkout (specs/001-corpus-and-audit/research.md, section 4; tasks.md, T039).
    """
    root = tmp_path / "repository-root"
    root.mkdir()
    shutil.copyfile(REPOSITORY_ROOT / "dataset.json", root / "dataset.json")
    return root


def count_rows(data: bytes) -> int:
    """The rows of a part file: its non-empty lines (data-model.md, "Part")."""
    return sum(1 for line in data.split(b"\n") if line.strip())


@dataclass(frozen=True)
class PinnedExample:
    """A temporary repository root whose `dataset.json` pins a small dataset of example data.

    It stands for the checkout with the published dataset: one corpus part and two question
    parts, in folders of their own and with two files of the same name, as `Wix/WixQA` has
    them (contracts/records.md, "`dataset.json`"). The second question part has no line feed
    after its last row. `sources` holds, for each path inside the dataset, the bytes that the
    dataset host would return. The default data directory does not exist until a test stores
    a copy or fetches one.
    """

    root: Path
    name: str
    revision: str
    # As `dataset.json` lists them: `name`, `role`, `path` and `rows`.
    parts: tuple[dict, ...]
    sources: dict[str, bytes]

    @property
    def data_dir(self) -> Path:
        """The default data directory (data-model.md, "Data directory")."""
        return self.root / "data" / "wixqa" / self.revision

    @property
    def manifest_file(self) -> Path:
        return self.data_dir / "manifest.json"

    def read_dataset_json(self) -> dict:
        return json.loads((self.root / "dataset.json").read_text(encoding="utf-8"))

    def write_dataset_json(self, document: object) -> None:
        text = json.dumps(document, indent=2) + "\n"
        (self.root / "dataset.json").write_text(text, encoding="utf-8")

    def manifest_parts(self) -> list[dict]:
        """The parts as the manifest of a complete, matching copy records them."""
        return [
            {
                **part,
                "bytes": len(self.sources[part["path"]]),
                "sha256": hashlib.sha256(self.sources[part["path"]]).hexdigest(),
            }
            for part in self.parts
        ]

    def write_manifest(self, document: object) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        text = json.dumps(document, indent=2) + "\n"
        self.manifest_file.write_text(text, encoding="utf-8")

    def store_copy(self) -> None:
        """Write a complete, matching local copy by hand: the part files, then the manifest."""
        for path, data in self.sources.items():
            file = self.data_dir / path
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(data)
        self.write_manifest(
            {
                "name": self.name,
                "revision": self.revision,
                "fetched_at": "2026-11-24T10:15:00Z",
                "parts": self.manifest_parts(),
            }
        )

    def stored_files(self) -> dict[str, bytes]:
        """Every file below the default data directory: its path inside it -> its bytes."""
        if not self.data_dir.is_dir():
            return {}
        return {
            file.relative_to(self.data_dir).as_posix(): file.read_bytes()
            for file in sorted(self.data_dir.rglob("*"))
            if file.is_file()
        }


@pytest.fixture
def pinned_example(tmp_path: Path) -> PinnedExample:
    """A temporary repository root that pins example data; see `PinnedExample`.

    The root holds `dataset.json` and nothing else. A test that works here leaves no file in
    the checkout (specs/001-corpus-and-audit/research.md, section 4; tasks.md, T039).
    """
    root = tmp_path / "pinned-example-root"
    root.mkdir()
    articles = (EXAMPLE_DATA / "ex.jsonl").read_bytes()
    questions = (EXAMPLE_DATA / "exq.jsonl").read_bytes()
    sources = {
        "ex/ex.jsonl": articles,
        "exq/test.jsonl": questions,
        # The same questions, published without a line feed after the last row.
        "exq_more/test.jsonl": questions.removesuffix(b"\n"),
    }
    parts = tuple(
        {"name": name, "role": role, "path": path, "rows": count_rows(sources[path])}
        for name, role, path in (
            ("ex", "corpus", "ex/ex.jsonl"),
            ("exq", "questions", "exq/test.jsonl"),
            ("exq_more", "questions", "exq_more/test.jsonl"),
        )
    )
    example = PinnedExample(
        root=root, name="Wix/WixQA", revision=OTHER_REVISION, parts=parts, sources=sources
    )
    example.write_dataset_json(
        {"name": example.name, "revision": example.revision, "parts": list(parts)}
    )
    return example


# --- The example data of spec 2 (specs/002-evaluation-harness) --------------------------------


@pytest.fixture
def built_sets() -> Path:
    """`data/sets` of the checkout, empty of what an earlier test or an operator left there.

    Several acceptance checks of spec 2 build question sets with `--sets-dir data/sets`, typed
    at the repository root, and the command line of a check is not changed. A version is
    written once, so a record left by another test would change the outcome. The fixture
    removes the folder `data/sets` before the test and again after it. `data/` is ignored by
    Git, and nothing outside `data/sets` is touched: never `evals/`.
    """
    shutil.rmtree(BUILT_SETS, ignore_errors=True)
    yield BUILT_SETS
    shutil.rmtree(BUILT_SETS, ignore_errors=True)


def canonical_record(document: object) -> bytes:
    """The canonical form of a question-set record (specs/002-evaluation-harness/contracts/
    records.md, "The canonical form"), written here without code of the package."""
    return (json.dumps(document, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


@dataclass(frozen=True)
class HarnessCopy:
    """A temporary repository root with a copy of the example data of spec 2.

    `root` holds `dataset.json`, the data directory `data/harness` (a copy of
    `tests/data/harness`) and the sets directory `data/sets` (a copy of `tests/data/sets`). A
    test changes the copies as it needs and never a file of the checkout. A command is typed
    in `root` with the relative paths `DATA_DIR` and `SETS_DIR`.
    """

    root: Path

    DATA_DIR = "data/harness"
    SETS_DIR = "data/sets"

    @property
    def data_dir(self) -> Path:
        return self.root / "data" / "harness"

    @property
    def sets_dir(self) -> Path:
        return self.root / "data" / "sets"

    def rows(self, part: str) -> list[dict]:
        text = (self.data_dir / f"{part}.jsonl").read_text(encoding="utf-8")
        return [json.loads(line) for line in text.split("\n") if line.strip()]

    def change_rows(self, part: str, change: Callable[[list[dict]], None]) -> None:
        """Change the rows of one part and write the manifest again from the file, so that
        the data directory still passes the dataset check."""
        rows = self.rows(part)
        change(rows)
        data = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows).encode("utf-8")
        (self.data_dir / f"{part}.jsonl").write_bytes(data)
        manifest = json.loads((self.data_dir / "manifest.json").read_text(encoding="utf-8"))
        for entry in manifest["parts"]:
            if entry["name"] == part:
                entry.update(
                    rows=len(rows), bytes=len(data), sha256=hashlib.sha256(data).hexdigest()
                )
        text = json.dumps(manifest, indent=2) + "\n"
        (self.data_dir / "manifest.json").write_text(text, encoding="utf-8")

    def part_entry(self, part: str) -> dict:
        """A part as a question-set record names it: name, rows and SHA-256 of its file."""
        data = (self.data_dir / f"{part}.jsonl").read_bytes()
        return {"name": part, "rows": count_rows(data), "sha256": hashlib.sha256(data).hexdigest()}

    def gold(self) -> dict[str, list[str]]:
        """Question identifier -> the `article_ids` of its row, for the three question parts."""
        return {
            f"{part}-{number:03d}": row["article_ids"]
            for part in ("hxa", "hxb", "hxc")
            for number, row in enumerate(self.rows(part), 1)
        }

    def record(self, version: str) -> dict:
        """The document of a record of the sets directory."""
        return json.loads((self.sets_dir / f"{version}.json").read_text(encoding="utf-8"))

    def fingerprint(self, version: str) -> str:
        return hashlib.sha256((self.sets_dir / f"{version}.json").read_bytes()).hexdigest()

    def write_record(self, document: dict) -> Path:
        """Write a record by hand, in the canonical form, under its `version`."""
        file = self.sets_dir / f"{document['version']}.json"
        file.write_bytes(canonical_record(document))
        return file

    def change_record(self, version: str, change: Callable[[dict], None]) -> dict:
        """Change one record of the sets directory by hand and write it again."""
        document = self.record(version)
        change(document)
        (self.sets_dir / f"{version}.json").write_bytes(canonical_record(document))
        return document

    def rewrite_records(self) -> None:
        """Bring the records `harness`, `harness-hxc`, `harness-half` and `harness-half-rest`
        in line with the data directory after `change_rows`: the fingerprints of the parts,
        the gold article ids of every question, and `of_fingerprint` of the complement. The
        questions that each record holds stay as they are."""
        gold = self.gold()
        for version in ("harness", "harness-hxc", "harness-half", "harness-half-rest"):
            document = self.record(version)
            document["dataset"]["parts"] = [
                self.part_entry(part["name"]) for part in document["dataset"]["parts"]
            ]
            for question in document["questions"]:
                question["article_ids"] = gold[question["id"]]
            if document["rule"]["kind"] == "complement":
                document["rule"]["of_fingerprint"] = self.fingerprint(document["rule"]["of"])
            self.write_record(document)

    def sets(self) -> dict[str, bytes]:
        """Every file below the sets directory: its path inside it -> its bytes."""
        if not self.sets_dir.is_dir():
            return {}
        return {
            file.relative_to(self.sets_dir).as_posix(): file.read_bytes()
            for file in sorted(self.sets_dir.rglob("*"))
            if file.is_file()
        }


@pytest.fixture
def harness_copy(temporary_root: Path) -> HarnessCopy:
    """A temporary repository root with a copy of `tests/data/harness` and of
    `tests/data/sets`; see `HarnessCopy`. It is not the current directory of the test."""
    copy = HarnessCopy(root=temporary_root)
    shutil.copytree(HARNESS_DATA, copy.data_dir)
    shutil.copytree(EXAMPLE_SETS, copy.sets_dir)
    return copy


EXAMPLE_RUNS = REPOSITORY_ROOT / "tests" / "data" / "runs"
EXAMPLE_RUNS_INVALID = REPOSITORY_ROOT / "tests" / "data" / "runs-invalid"


@dataclass(frozen=True)
class RegistryCopy:
    """A temporary repository root with copies of the example registries of spec 2.

    `root` holds `dataset.json`, the sets directory `data/sets` (a copy of `tests/data/sets`)
    and the two runs directories `data/runs` and `data/runs-invalid` (copies of
    `tests/data/runs` and `tests/data/runs-invalid`). A test changes the copies by hand,
    without code of the package, and never a file of the checkout. A command is typed in
    `root` with the relative paths `RUNS_DIR`, `RUNS_INVALID_DIR` and `SETS_DIR`.
    """

    root: Path

    RUNS_DIR = "data/runs"
    RUNS_INVALID_DIR = "data/runs-invalid"
    SETS_DIR = "data/sets"

    @property
    def runs_dir(self) -> Path:
        return self.root / "data" / "runs"

    @property
    def runs_invalid_dir(self) -> Path:
        return self.root / "data" / "runs-invalid"

    @property
    def sets_dir(self) -> Path:
        return self.root / "data" / "sets"

    def file(self, run: str, name: str, registry: Path | None = None) -> Path:
        return (self.runs_dir if registry is None else registry) / run / name

    def run_document(self, run: str, registry: Path | None = None) -> dict:
        return json.loads(self.file(run, "run.json", registry).read_text(encoding="utf-8"))

    def entries(self, run: str, registry: Path | None = None) -> list[dict]:
        text = self.file(run, "results.jsonl", registry).read_text(encoding="utf-8")
        return [json.loads(line) for line in text.split("\n") if line]

    def summary(self, run: str, registry: Path | None = None) -> dict:
        return json.loads(self.file(run, "summary.json", registry).read_text(encoding="utf-8"))

    def change_run(self, run: str, change: Callable[[dict], None]) -> dict:
        """Change `run.json` of a run of `data/runs` by hand and write it again."""
        document = self.run_document(run)
        change(document)
        self.file(run, "run.json").write_bytes(canonical_record(document))
        return document

    def change_entries(self, run: str, change: Callable[[list[dict]], None]) -> list[dict]:
        """Change the entries of a run of `data/runs` by hand and write `results.jsonl`."""
        entries = self.entries(run)
        change(entries)
        text = "".join(json.dumps(entry, ensure_ascii=False) + "\n" for entry in entries)
        self.file(run, "results.jsonl").write_text(text, encoding="utf-8")
        return entries

    def change_summary(self, run: str, change: Callable[[dict], None]) -> dict:
        """Change `summary.json` of a run of `data/runs` by hand and write it again."""
        document = self.summary(run)
        change(document)
        self.file(run, "summary.json").write_bytes(canonical_record(document))
        return document

    def files(self) -> dict[str, bytes]:
        """Every file below the temporary root: its path inside it -> its bytes."""
        return {
            file.relative_to(self.root).as_posix(): file.read_bytes()
            for file in sorted(self.root.rglob("*"))
            if file.is_file()
        }


@pytest.fixture
def registry_copy(temporary_root: Path) -> RegistryCopy:
    """A temporary repository root with copies of `tests/data/sets`, `tests/data/runs` and
    `tests/data/runs-invalid`; see `RegistryCopy`. It is not the current directory of the
    test."""
    copy = RegistryCopy(root=temporary_root)
    shutil.copytree(EXAMPLE_SETS, copy.sets_dir)
    shutil.copytree(EXAMPLE_RUNS, copy.runs_dir)
    shutil.copytree(EXAMPLE_RUNS_INVALID, copy.runs_invalid_dir)
    return copy


# --- The example registry of spec 3 (specs/003-end-to-end-skeleton) ---------------------------

EXAMPLE_RUNS_INVALID_003 = REPOSITORY_ROOT / "tests" / "data" / "runs-invalid-003"


@dataclass(frozen=True)
class SkeletonRegistryCopy:
    """A temporary repository root with a copy of the example registry of spec 3.

    `root` holds `dataset.json`, the sets directory `data/sets` (a copy of `tests/data/sets`)
    and the runs directory `data/runs-invalid-003` (a copy of `tests/data/runs-invalid-003`:
    `example-a`, the incomplete run `example-e` and five records with one defect each). A test
    changes the copies by hand, without code of the package, and never a file of the checkout.
    A command is typed in `root` with the relative paths `RUNS_DIR` and `SETS_DIR`.
    """

    root: Path

    RUNS_DIR = "data/runs-invalid-003"
    SETS_DIR = "data/sets"

    @property
    def runs_dir(self) -> Path:
        return self.root / "data" / "runs-invalid-003"

    @property
    def sets_dir(self) -> Path:
        return self.root / "data" / "sets"

    def file(self, run: str, name: str) -> Path:
        return self.runs_dir / run / name

    def run_document(self, run: str) -> dict:
        return json.loads(self.file(run, "run.json").read_text(encoding="utf-8"))

    def entries(self, run: str) -> list[dict]:
        text = self.file(run, "results.jsonl").read_text(encoding="utf-8")
        return [json.loads(line) for line in text.split("\n") if line]

    def summary(self, run: str) -> dict:
        return json.loads(self.file(run, "summary.json").read_text(encoding="utf-8"))

    def change_run(self, run: str, change: Callable[[dict], None]) -> dict:
        """Change `run.json` of a run by hand and write it again."""
        document = self.run_document(run)
        change(document)
        self.file(run, "run.json").write_bytes(canonical_record(document))
        return document

    def change_entries(self, run: str, change: Callable[[list[dict]], None]) -> list[dict]:
        """Change the entries of a run by hand and write `results.jsonl` again."""
        entries = self.entries(run)
        change(entries)
        text = "".join(json.dumps(entry, ensure_ascii=False) + "\n" for entry in entries)
        self.file(run, "results.jsonl").write_text(text, encoding="utf-8")
        return entries

    def change_summary(self, run: str, change: Callable[[dict], None]) -> dict:
        """Change `summary.json` of a run by hand and write it again."""
        document = self.summary(run)
        change(document)
        self.file(run, "summary.json").write_bytes(canonical_record(document))
        return document

    def copy_run(self, source: str, run: str) -> str:
        """A new record: the three files of `source` under the identifier `run`, with `run_id`
        and `started_at` of its own and a summary that names the same run."""
        time = re.fullmatch(r"(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})Z-[a-z0-9-]+", run)
        assert time, f"{run} does not have the form of a run identifier"
        year, month, day, hour, minute, second = time.groups()
        shutil.copytree(self.runs_dir / source, self.runs_dir / run)
        self.change_run(
            run,
            lambda document: document.update(
                run_id=run, started_at=f"{year}-{month}-{day}T{hour}:{minute}:{second}Z"
            ),
        )
        self.change_summary(run, lambda document: document.update(run_id=run))
        return run

    def remove_run(self, run: str) -> None:
        shutil.rmtree(self.runs_dir / run)

    def files(self) -> dict[str, bytes]:
        """Every file below the temporary root: its path inside it -> its bytes."""
        return {
            file.relative_to(self.root).as_posix(): file.read_bytes()
            for file in sorted(self.root.rglob("*"))
            if file.is_file()
        }


@pytest.fixture
def skeleton_registry(temporary_root: Path) -> SkeletonRegistryCopy:
    """A temporary repository root with copies of `tests/data/sets` and of
    `tests/data/runs-invalid-003`; see `SkeletonRegistryCopy`. It is not the current directory
    of the test."""
    copy = SkeletonRegistryCopy(root=temporary_root)
    shutil.copytree(EXAMPLE_SETS, copy.sets_dir)
    shutil.copytree(EXAMPLE_RUNS_INVALID_003, copy.runs_dir)
    return copy


# --- The run on the example of spec 3 (specs/003-end-to-end-skeleton, "Acceptance Checks") -----

STAND_IN = REPOSITORY_ROOT / "tests" / "data" / "stand-in"
EXAMPLE_CONFIGS = REPOSITORY_ROOT / "tests" / "data" / "configs"

# Where the acceptance checks AC-002 to AC-013 and AC-023 of spec 3 write their run records:
# `--runs-dir data/runs`, in the folder `data/` that Git ignores.
MADE_RUNS = REPOSITORY_ROOT / "data" / "runs"

# The schema of the index `harness` in the store (spec 1's data-model.md, "Index"), and the
# place of its build record for a build with `--data-dir` (spec 1's contracts/cli.md).
HARNESS_INDEX_SCHEMA = "idx_harness"
HARNESS_BUILD_RECORD = REPOSITORY_ROOT / "data" / "indexes" / "harness"


@dataclass(frozen=True)
class HarnessExample:
    """The example of the spec's "Acceptance Checks", read from `tests/data/harness` and
    `tests/data/configs` and put together by hand, without code of the package: the passages,
    the urls, the questions, and the context of data-model.md, "The layout
    `passages-question-v1`"."""

    def articles(self) -> dict[str, dict]:
        """Article id -> its row of the corpus file, in the order of the file."""
        text = (HARNESS_DATA / "hx.jsonl").read_text(encoding="utf-8")
        rows = [json.loads(line) for line in text.split("\n") if line.strip()]
        return {row["id"]: row for row in rows}

    def url(self, article_id: str) -> str:
        return self.articles()[article_id]["url"]

    def passage(self, article_id: str) -> str:
        """The one passage of an example article under `line-pack-v1`: its non-empty lines,
        stripped and joined by a line feed (spec 1's research.md, section 12). Every article
        of the harness is shorter than one passage."""
        contents = self.articles()[article_id]["contents"]
        lines = [line.strip() for line in contents.replace("\r", "\n").split("\n") if line.strip()]
        text = "\n".join(lines)
        assert 0 < len(text) <= 2000, "an article of the harness gives exactly one passage"
        return text

    def context(self, article_ids: list[str]) -> str:
        """The context of the passages of these articles, in this order: the line `Passages:`,
        an empty line, and for each passage the line `[i] <url>` followed by its text, with an
        empty line between two passages and no line feed at the end."""
        passages = [
            f"[{number}] {self.url(article_id)}\n{self.passage(article_id)}"
            for number, article_id in enumerate(article_ids, 1)
        ]
        return "\n\n".join(["Passages:", *passages])

    def sources(self, article_ids: list[str]) -> list[dict]:
        """The sources of FR-006 for a list without a repeated article."""
        return [
            {"article_id": article_id, "url": self.url(article_id)} for article_id in article_ids
        ]

    def questions(self, version: str = "harness") -> dict[str, str]:
        """Question identifier -> the question as published, in the order of the set."""
        record = json.loads((EXAMPLE_SETS / f"{version}.json").read_text(encoding="utf-8"))
        published: dict[str, str] = {}
        for part in ("hxa", "hxb", "hxc"):
            text = (HARNESS_DATA / f"{part}.jsonl").read_text(encoding="utf-8")
            rows = [json.loads(line) for line in text.split("\n") if line.strip()]
            for number, row in enumerate(rows, 1):
                published[f"{part}-{number:03d}"] = row["question"]
        return {question["id"]: published[question["id"]] for question in record["questions"]}

    def config(self, name: str = "harness") -> dict:
        return json.loads((EXAMPLE_CONFIGS / f"{name}.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def harness_example() -> HarnessExample:
    """What the example of spec 3 holds; see `HarnessExample`."""
    return HarnessExample()


@dataclass(frozen=True)
class MadeRuns:
    """A runs directory of the checkout that `run make` writes into, read by hand."""

    directory: Path

    def run_ids(self) -> list[str]:
        """The names of everything that the runs directory holds, sorted."""
        if not self.directory.is_dir():
            return []
        return sorted(path.name for path in self.directory.iterdir())

    def only_run(self) -> str:
        """The identifier of the one run of the directory."""
        runs = self.run_ids()
        assert len(runs) == 1, f"{self.directory} holds exactly one directory; it holds {runs}"
        return runs[0]

    def run_named(self, name: str) -> str:
        """The identifier of the one run whose name in the identifier is `name`."""
        runs = [run for run in self.run_ids() if run.endswith(f"Z-{name}")]
        assert len(runs) == 1, f"one run named {name} expected in {self.directory}; got {runs}"
        return runs[0]

    def file_names(self, run: str) -> list[str]:
        return sorted(path.name for path in (self.directory / run).iterdir())

    def text(self, run: str, name: str) -> str:
        return (self.directory / run / name).read_text(encoding="utf-8")

    def run_document(self, run: str) -> dict:
        return json.loads(self.text(run, "run.json"))

    def entries(self, run: str) -> list[dict]:
        return [json.loads(line) for line in self.text(run, "results.jsonl").split("\n") if line]

    def entry(self, run: str, question: str) -> dict:
        entries = [entry for entry in self.entries(run) if entry.get("question_id") == question]
        assert len(entries) == 1, f"one entry of {question} expected in {run}; got {len(entries)}"
        return entries[0]

    def summary(self, run: str) -> dict:
        return json.loads(self.text(run, "summary.json"))


def _remove_runs_directory(directory: Path) -> None:
    """Remove a runs directory under `data/` and the working place next to it
    (specs/003-end-to-end-skeleton/research.md, section 13: `<runs directory>.writing`)."""
    assert REPOSITORY_ROOT / "data" in directory.parents, "only a folder under data/ is removed"
    shutil.rmtree(directory, ignore_errors=True)
    shutil.rmtree(directory.with_name(directory.name + ".writing"), ignore_errors=True)


@pytest.fixture
def made_runs() -> MadeRuns:
    """`data/runs` of the checkout, absent before the test and removed after it.

    The spec says of its checks: "Every check starts with the directories under `data/` that
    it names absent or empty." The checks AC-002 to AC-013 and AC-023 of spec 3 name
    `--runs-dir data/runs`, typed at the repository root, and the command line of a check is
    not changed; a record left by another test would change `ls data/runs`. `data/` is ignored
    by Git, and nothing outside `data/runs` and `data/runs.writing` is touched: never
    `evals/`. A record that failed its check and was moved to `data/rejected-runs/` is left
    where it is, for a person to read.
    """
    _remove_runs_directory(MADE_RUNS)
    yield MadeRuns(directory=MADE_RUNS)
    _remove_runs_directory(MADE_RUNS)


# Where the acceptance checks AC-017, AC-018, AC-020 and AC-021 of spec 3 write their run
# records, `--runs-dir data/runs-budget`, and where AC-032 writes its record,
# `--runs-dir data/runs-provider` (plan.md, "Project Structure"): both in the folder `data/`.
BUDGET_RUNS = REPOSITORY_ROOT / "data" / "runs-budget"
PROVIDER_RUNS = REPOSITORY_ROOT / "data" / "runs-provider"


@pytest.fixture
def budget_runs() -> MadeRuns:
    """`data/runs-budget` of the checkout, absent before the test and removed after it.

    As `made_runs`, for the checks of the budget: AC-017, AC-018, AC-020 and AC-021 name
    `--runs-dir data/runs-budget`, and two of them read `ls data/runs-budget`, so a record
    left by another test would change the command. Nothing outside `data/runs-budget` and
    `data/runs-budget.writing` is touched: never `evals/`.
    """
    _remove_runs_directory(BUDGET_RUNS)
    yield MadeRuns(directory=BUDGET_RUNS)
    _remove_runs_directory(BUDGET_RUNS)


@pytest.fixture
def provider_runs() -> MadeRuns:
    """`data/runs-provider` of the checkout, absent before the test and left in place after it.

    For AC-032 alone. The record of the three-question check stays where the command wrote
    it: the workflow saves `data/runs-provider/` as an artifact, and an agent reads the three
    entries there (tasks.md, T087 and T104; plan.md, "What the DevOps agent builds", point 3).
    The directory is under `data/`, which Git ignores; the next test that uses the fixture
    removes it first.
    """
    _remove_runs_directory(PROVIDER_RUNS)
    return MadeRuns(directory=PROVIDER_RUNS)


@pytest.fixture
def harness_index_absent() -> None:
    """The index `harness` is absent before the test: neither its schema in the store that
    `DATABASE_URL` names nor its build record `data/indexes/harness/` exists.

    Only for a test marked `store` that has to see the first build of the index. `harness` is
    the index of the example data of spec 3 and of nothing else: no index of the study has
    this name, and no other schema is touched. The value of `DATABASE_URL` and the text of a
    connection error are never shown.
    """
    import psycopg

    address = os.environ.get("DATABASE_URL", "")
    if not address:
        pytest.fail("a test marked `store` needs the environment variable DATABASE_URL")
    try:
        connection = psycopg.connect(address, autocommit=True, connect_timeout=15)
    except psycopg.Error as error:
        pytest.fail(
            f"the store cannot be reached through DATABASE_URL ({type(error).__name__})",
            pytrace=False,
        )
    with connection:
        connection.execute(f"DROP SCHEMA IF EXISTS {HARNESS_INDEX_SCHEMA} CASCADE")
    shutil.rmtree(HARNESS_BUILD_RECORD, ignore_errors=True)


# --- The record of the baseline in `PROJECT.md` (spec 3: FR-026, AC-034) ------------------------

# The start of the line (data-model.md, "The record of the baseline in `PROJECT.md`").
BASELINE_LINE_START = "- Baseline run: "

# The whole line, in the form of FR-026: the run identifier between the only two backticks,
# the day as `2026-12-01`, the full stop last, and nothing else on the line. The identifier has
# the form of a run identifier of spec 2.
BASELINE_LINE = re.compile(
    r"- Baseline run: `(?P<run>[0-9]{8}T[0-9]{6}Z-[a-z0-9]+(?:-[a-z0-9]+)*)`,"
    r" accepted by the owner on (?P<day>[0-9]{4}-[0-9]{2}-[0-9]{2})\."
)


@dataclass(frozen=True)
class BaselineRecord:
    """What a `PROJECT.md` says about the baseline, read by hand from its text.

    `lines` holds every line that starts with `- Baseline run: `, as it stands. `defects`
    names what is against the rules of data-model.md, "The record of the baseline in
    `PROJECT.md`": more than one such line; a line outside the list under `### Decided`, so
    not between that heading and `### Open`; a line of another form. `run` is the run
    identifier when exactly one line exists and nothing is wrong with it, otherwise `None`.
    No line at all is no defect: it is the state before the owner has accepted a run.
    """

    lines: tuple[str, ...]
    defects: tuple[str, ...]
    run: str | None
    day: str | None


def read_baseline_record(project_file: Path) -> BaselineRecord:
    """Read the record of the baseline from a `PROJECT.md`; see `BaselineRecord`."""
    lines = project_file.read_text(encoding="utf-8").split("\n")
    decided = [number for number, line in enumerate(lines) if line.rstrip() == "### Decided"]
    found = [
        (number, line) for number, line in enumerate(lines) if line.startswith(BASELINE_LINE_START)
    ]
    defects: list[str] = []
    if len(found) > 1:
        defects.append(
            f"{len(found)} lines start with `{BASELINE_LINE_START}`; at most one may (FR-026)"
        )
    for number, line in found:
        # Under the heading: after it, with no other heading in between. `### Open` is the
        # heading that follows the list in `PROJECT.md`.
        under_decided = (
            len(decided) == 1
            and decided[0] < number
            and not any(between.startswith("#") for between in lines[decided[0] + 1 : number])
        )
        if not under_decided:
            defects.append(
                f"line {number + 1} does not stand in the list under `### Decided`, between "
                "that heading and `### Open`"
            )
        if not BASELINE_LINE.fullmatch(line):
            defects.append(
                f"line {number + 1} does not have the form "
                "``- Baseline run: `<run id>`, accepted by the owner on <YYYY-MM-DD>.``"
            )
    match = BASELINE_LINE.fullmatch(found[0][1]) if len(found) == 1 and not defects else None
    return BaselineRecord(
        lines=tuple(line for _, line in found),
        defects=tuple(defects),
        run=match.group("run") if match else None,
        day=match.group("day") if match else None,
    )


@pytest.fixture(scope="session")
def baseline_record_of() -> Callable[[Path], BaselineRecord]:
    """The function `read_baseline_record`, for the test of AC-034 and for the unit tests of
    the reading itself (tests/unit/test_baseline_line.py)."""
    return read_baseline_record


# --- The record of the former baseline in `PROJECT.md` (spec 010: FR-007, FR-009, AC-005) -------

# The start of the line (specs/010-baseline-k10-judged/data-model.md, "The two lines of
# `PROJECT.md`").
FORMER_BASELINE_LINE_START = "- Former baseline run: "

# The whole line, in the form of spec 010, FR-007: the run identifier between the only two
# backticks, the day of the acceptance and the day of the replacement as `2026-12-03`, the full
# stop last, and nothing else on the line.
FORMER_BASELINE_LINE = re.compile(
    r"- Former baseline run: `(?P<run>[0-9]{8}T[0-9]{6}Z-[a-z0-9]+(?:-[a-z0-9]+)*)`,"
    r" accepted by the owner on (?P<accepted>[0-9]{4}-[0-9]{2}-[0-9]{2}),"
    r" replaced on (?P<replaced>[0-9]{4}-[0-9]{2}-[0-9]{2})\."
)


@dataclass(frozen=True)
class FormerBaselineRecord:
    """What a `PROJECT.md` says about the former baseline, read by hand from its text, with the
    rules of `read_baseline_record` (data-model.md of spec 010): `lines` holds every line that
    starts with `- Former baseline run: `; `defects` names more than one such line, a line
    outside the list under `### Decided`, or a line of another form; `run`, `accepted` and
    `replaced` are set when exactly one line exists and nothing is wrong with it. No line at
    all is no defect: it is the state before the owner has replaced a baseline."""

    lines: tuple[str, ...]
    defects: tuple[str, ...]
    run: str | None
    accepted: str | None
    replaced: str | None


def read_former_baseline_record(project_file: Path) -> FormerBaselineRecord:
    """Read the record of the former baseline from a `PROJECT.md`; see `FormerBaselineRecord`."""
    lines = project_file.read_text(encoding="utf-8").split("\n")
    decided = [number for number, line in enumerate(lines) if line.rstrip() == "### Decided"]
    found = [
        (number, line)
        for number, line in enumerate(lines)
        if line.startswith(FORMER_BASELINE_LINE_START)
    ]
    defects: list[str] = []
    if len(found) > 1:
        defects.append(
            f"{len(found)} lines start with `{FORMER_BASELINE_LINE_START}`; at most one may "
            "(spec 010, FR-007)"
        )
    for number, line in found:
        under_decided = (
            len(decided) == 1
            and decided[0] < number
            and not any(between.startswith("#") for between in lines[decided[0] + 1 : number])
        )
        if not under_decided:
            defects.append(
                f"line {number + 1} does not stand in the list under `### Decided`, between "
                "that heading and `### Open`"
            )
        if not FORMER_BASELINE_LINE.fullmatch(line):
            defects.append(
                f"line {number + 1} does not have the form ``- Former baseline run: `<run id>`, "
                "accepted by the owner on <YYYY-MM-DD>, replaced on <YYYY-MM-DD>.``"
            )
    match = FORMER_BASELINE_LINE.fullmatch(found[0][1]) if len(found) == 1 and not defects else None
    return FormerBaselineRecord(
        lines=tuple(line for _, line in found),
        defects=tuple(defects),
        run=match.group("run") if match else None,
        accepted=match.group("accepted") if match else None,
        replaced=match.group("replaced") if match else None,
    )


@pytest.fixture(scope="session")
def former_baseline_record_of() -> Callable[[Path], FormerBaselineRecord]:
    """The function `read_former_baseline_record`, for the tests of the checks of FR-009 of
    spec 010 and for the unit tests of the reading (tests/unit/test_former_baseline_line.py)."""
    return read_former_baseline_record


# --- The example of spec 5 (specs/005-exp-title-in-passage, "Acceptance Checks") ---------------

TITLED_DATA = REPOSITORY_ROOT / "tests" / "data" / "titled"

# The indexes that the acceptance checks of spec 5 build from `tests/data/titled`, or try to
# build: `titled-a` with `line-pack-v1`, `titled-b` with `title-line-pack-v1`, and `titled-x`,
# which AC-002 names with a rule that does not exist.
TITLED_INDEXES = ("titled-a", "titled-b", "titled-x")


def _remove_titled_indexes() -> None:
    import psycopg

    address = os.environ.get("DATABASE_URL", "")
    if not address:
        pytest.fail("a test marked `store` needs the environment variable DATABASE_URL")
    try:
        connection = psycopg.connect(address, autocommit=True, connect_timeout=15)
    except psycopg.Error as error:
        pytest.fail(
            f"the store cannot be reached through DATABASE_URL ({type(error).__name__})",
            pytrace=False,
        )
    with connection:
        for index in TITLED_INDEXES:
            schema = "idx_" + index.replace("-", "_")
            connection.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
    for index in TITLED_INDEXES:
        shutil.rmtree(REPOSITORY_ROOT / "data" / "indexes" / index, ignore_errors=True)


@pytest.fixture
def titled_indexes_absent():
    """The indexes `titled-a`, `titled-b` and `titled-x` are absent before the test, and
    removed after it: neither their schemas in the store that `DATABASE_URL` names nor their
    build records `data/indexes/<index>/` exist.

    The spec of spec 5 says of its checks: "Every check starts with the directories under
    `data/` that it names absent or empty, and with a store that holds no index of the names
    it builds." These names belong to the example of spec 5 and to nothing else: no index of
    the study has them, and no other schema is touched. `data/` is ignored by Git. The value
    of `DATABASE_URL` and the text of a connection error are never shown.
    """
    _remove_titled_indexes()
    yield
    _remove_titled_indexes()


# --- The example of spec 8 (specs/008-exp-combination, "Acceptance Checks") ---------------------

# The indexes that the shorthand `BUILD` of spec 8 builds from `tests/data/harness`: `harness`,
# and `harness-titled` with the splitting rule `title-line-pack-v1`.
COMBINATION_INDEXES = ("harness", "harness-titled")

# The two copies of `data/runs/` that AC-006 of spec 8 makes and edits by hand.
EDITED_RUNS = (
    REPOSITORY_ROOT / "data" / "runs-edited-a",
    REPOSITORY_ROOT / "data" / "runs-edited-b",
)


def _remove_combination_indexes(indexes: tuple[str, ...] = COMBINATION_INDEXES) -> None:
    import psycopg

    address = os.environ.get("DATABASE_URL", "")
    if not address:
        pytest.fail("a test marked `store` needs the environment variable DATABASE_URL")
    try:
        connection = psycopg.connect(address, autocommit=True, connect_timeout=15)
    except psycopg.Error as error:
        pytest.fail(
            f"the store cannot be reached through DATABASE_URL ({type(error).__name__})",
            pytrace=False,
        )
    with connection:
        for index in indexes:
            schema = "idx_" + index.replace("-", "_")
            connection.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
    for index in indexes:
        shutil.rmtree(REPOSITORY_ROOT / "data" / "indexes" / index, ignore_errors=True)


@pytest.fixture
def combination_indexes_absent():
    """The indexes `harness` and `harness-titled` are absent before the test, and
    `harness-titled` is removed after it: neither their schemas in the store that
    `DATABASE_URL` names nor their build records `data/indexes/<index>/` exist.

    The spec of spec 8 says of its checks: "Every check starts with the directories under
    `data/` that it names absent or empty, and with a store that holds no index of the names
    it builds." `harness` is the index of the example data of specs 3 to 007 and
    `harness-titled` that of spec 8; no index of the study has either name, and no other
    schema is touched. `harness` is left in place after the test, as the tests of specs 3 to
    007 leave it, since they build it again themselves. `data/` is ignored by Git. The value
    of `DATABASE_URL` and the text of a connection error are never shown.
    """
    _remove_combination_indexes()
    yield
    _remove_combination_indexes(("harness-titled",))


@pytest.fixture
def edited_runs() -> tuple[Path, Path]:
    """`data/runs-edited-a` and `data/runs-edited-b` of the checkout, absent before the test
    and removed after it: the two copies of `data/runs/` that AC-006 of spec 8 makes and
    edits by hand. Both are under `data/`, which Git ignores, and never under `evals/`."""
    for directory in EDITED_RUNS:
        _remove_runs_directory(directory)
    yield EDITED_RUNS
    for directory in EDITED_RUNS:
        _remove_runs_directory(directory)


# --- The example of spec 009 (specs/009-judge-and-calibration, "Acceptance Checks") -------------

# What the acceptance checks of spec 009 write under `data/` of the checkout, typed at the
# repository root: the calibration sets they build (`data/calibration`, and
# `data/calibration-other` for AC-009), the copy of the example runs (`data/runs-judge`), the
# files the commands of the checks write (`data/first.json`, `data/before.txt`), the requests
# the stand-in judge receives (`data/stand-in-requests`) and the judgings that fail their check
# (`data/rejected-judgings`); and the copies of AC-009 (`data/runs-invalid-003`).
JUDGE_CHECK_PATHS = tuple(
    REPOSITORY_ROOT / "data" / name
    for name in (
        "calibration",
        "calibration-other",
        "runs-judge",
        "runs-judge.writing",
        "runs-invalid-003",
        "first.json",
        "before.txt",
        "stand-in-requests",
        "rejected-judgings",
    )
)


def _remove_judge_check_paths() -> None:
    for path in JUDGE_CHECK_PATHS:
        assert REPOSITORY_ROOT / "data" in path.parents, "only a path under data/ is removed"
        if path.is_dir():
            shutil.rmtree(path)
        elif path.exists():
            path.unlink()


@pytest.fixture
def judge_check_data():
    """The paths under `data/` that the checks of spec 009 name, absent before the test and
    removed after it.

    The spec says: "Every check starts with `data/` absent". The checks are typed at the
    repository root and their command lines are not changed, so a file left by another test
    or an operator would change what `ls`, `cp -r` and `cmp` see. `data/` is ignored by Git;
    the fixture removes exactly the paths of `JUDGE_CHECK_PATHS` and nothing else under it,
    so the dataset copy and the files of other checks stay (never `evals/`).
    """
    _remove_judge_check_paths()
    yield REPOSITORY_ROOT / "data"
    _remove_judge_check_paths()


@pytest.fixture
def judge_check_data_kept():
    """The paths under `data/` that the checks of spec 009 name, absent before the test and
    left in place after it.

    For AC-014 alone, the check that calls the judge's provider (task T047): what the command
    left, the calibration set `data/calibration/`, the judging in `data/runs-judge/` and a record
    that failed its check in `data/rejected-judgings/`, stays where the command wrote it, so that
    the workflow of the paid tests can save it and an agent can read it there, as the fixture
    `provider_runs` does for spec 3's paid check. `data/` is ignored by Git; the next test that
    uses `judge_check_data` or this fixture removes the paths first.
    """
    _remove_judge_check_paths()
    return REPOSITORY_ROOT / "data"

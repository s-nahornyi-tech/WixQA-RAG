"""The baselines of the study, read from `evals/baseline.json`.

The file is the one place where tests, scripts and workflows find the baseline. `PROJECT.md`
keeps its two human lines (spec 3, FR-026; spec 010, FR-007), and `baseline check` confirms
that they name the same runs and days as the file. Nothing else reads those lines.

The form of the file:

    {"baselines": [
      {"run": "<run id>", "accepted": "<YYYY-MM-DD>", "replaced": "<YYYY-MM-DD>"},
      ...
      {"run": "<run id>", "accepted": "<YYYY-MM-DD>", "replaced": null}
    ]}

- the list holds every baseline the owner has accepted, in the order of acceptance;
- each entry has exactly the keys `run`, `accepted` and `replaced`; `run` has the form of a run
  identifier (spec 2); the days are real days in the form `2026-12-03`;
- the last entry is the current baseline, and it alone has `replaced` set to `null`;
- every other entry was replaced on the day the next entry was accepted;
- no run is named twice, and no two baselines were accepted on the same day.

The current baseline in a shell, with nothing installed but `jq`:

    jq -r '.baselines[] | select(.replaced == null) | .run' evals/baseline.json

and the baseline accepted on a given day:

    jq -r '.baselines[] | select(.accepted == "2026-11-30") | .run' evals/baseline.json
"""

import datetime
import json
import re
from dataclasses import dataclass
from pathlib import Path

BASELINE_FILE = Path("evals", "baseline.json")
PROJECT_FILE = Path("PROJECT.md")

# The form of a run identifier (specs/002-evaluation-harness/data-model.md).
RUN_ID = re.compile(r"[0-9]{8}T[0-9]{6}Z-[a-z0-9]+(?:-[a-z0-9]+)*")

# The two human lines of `PROJECT.md`, each in its whole form: spec 3, FR-026, and spec 010,
# FR-007. The run identifier stands between the only two backticks; nothing else is on the line.
BASELINE_LINE_START = "- Baseline run: "
BASELINE_LINE = re.compile(
    r"- Baseline run: `(?P<run>" + RUN_ID.pattern + r")`,"
    r" accepted by the owner on (?P<accepted>[0-9]{4}-[0-9]{2}-[0-9]{2})\."
)
FORMER_LINE_START = "- Former baseline run: "
FORMER_LINE = re.compile(
    r"- Former baseline run: `(?P<run>" + RUN_ID.pattern + r")`,"
    r" accepted by the owner on (?P<accepted>[0-9]{4}-[0-9]{2}-[0-9]{2}),"
    r" replaced on (?P<replaced>[0-9]{4}-[0-9]{2}-[0-9]{2})\."
)


class BaselineFileError(Exception):
    """The baseline file is missing, cannot be read, or breaks a rule of its form."""


@dataclass(frozen=True)
class Baseline:
    """One baseline: its run, the day the owner accepted it, and the day it was replaced
    (`None` for the current baseline)."""

    run: str
    accepted: str
    replaced: str | None


@dataclass(frozen=True)
class Baselines:
    """Every baseline of the file, in the order of acceptance."""

    entries: tuple[Baseline, ...]

    @property
    def current(self) -> Baseline:
        return self.entries[-1]

    @property
    def former(self) -> Baseline | None:
        """The baseline that the current one replaced, or `None` before any replacement."""
        return self.entries[-2] if len(self.entries) > 1 else None

    def accepted_on(self, day: str) -> Baseline | None:
        """The baseline accepted on `day`, or `None`."""
        found = [entry for entry in self.entries if entry.accepted == day]
        return found[0] if len(found) == 1 else None


def _day(value: object, where: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise BaselineFileError(f"{where} is not a day in the form YYYY-MM-DD: {value!r}")
    try:
        datetime.date.fromisoformat(value)
    except ValueError:
        raise BaselineFileError(f"{where} is not a real day: {value!r}") from None
    return value


def parse(text: str) -> Baselines:
    """Read the text of a baseline file. Raises `BaselineFileError` naming the first rule
    that the text breaks."""
    try:
        document = json.loads(text)
    except json.JSONDecodeError as error:
        raise BaselineFileError(f"the file is not JSON: {error}") from None
    if not isinstance(document, dict) or set(document) != {"baselines"}:
        raise BaselineFileError('the file is not an object with the one key "baselines"')
    items = document["baselines"]
    if not isinstance(items, list) or not items:
        raise BaselineFileError('"baselines" is not a list with at least one entry')

    entries: list[Baseline] = []
    for number, item in enumerate(items, start=1):
        where = f"entry {number}"
        if not isinstance(item, dict) or set(item) != {"run", "accepted", "replaced"}:
            raise BaselineFileError(
                f'{where} does not have exactly the keys "run", "accepted" and "replaced"'
            )
        run = item["run"]
        if not isinstance(run, str) or not RUN_ID.fullmatch(run):
            raise BaselineFileError(f"{where}: {run!r} is not a run identifier")
        accepted = _day(item["accepted"], f"{where}, accepted,")
        replaced = item["replaced"]
        if replaced is not None:
            replaced = _day(replaced, f"{where}, replaced,")
            if replaced < accepted:
                raise BaselineFileError(f"{where} was replaced before it was accepted")
        entries.append(Baseline(run, accepted, replaced))

    runs = [entry.run for entry in entries]
    if len(set(runs)) != len(runs):
        raise BaselineFileError("a run is named twice")
    days = [entry.accepted for entry in entries]
    if len(set(days)) != len(days):
        raise BaselineFileError("two baselines were accepted on the same day")
    if entries[-1].replaced is not None:
        raise BaselineFileError("the last entry, the current baseline, has a day of replacement")
    for number, (entry, following) in enumerate(zip(entries, entries[1:], strict=False), start=1):
        if entry.replaced is None:
            raise BaselineFileError(
                f"entry {number} has no day of replacement, but only the last entry is current"
            )
        if entry.replaced != following.accepted:
            raise BaselineFileError(
                f"entry {number} was replaced on {entry.replaced}, but entry {number + 1} was "
                f"accepted on {following.accepted}"
            )
    return Baselines(tuple(entries))


def load(path: Path = BASELINE_FILE) -> Baselines:
    """Read the baseline file at `path`; see `parse`."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as error:
        raise BaselineFileError(f"the file cannot be read ({error.strerror})") from None
    return parse(text)


@dataclass(frozen=True)
class ProjectLine:
    """What `PROJECT.md` says in the lines that start with one of the two labels.

    `lines` holds every such line as it stands. `defects` names more than one line, a line
    outside the list under `### Decided`, or a line of another form. `run`, `accepted` and
    `replaced` are set when exactly one line exists and nothing is wrong with it."""

    lines: tuple[str, ...]
    defects: tuple[str, ...]
    run: str | None
    accepted: str | None
    replaced: str | None


def _project_line(text: str, start: str, form: re.Pattern[str], shown: str) -> ProjectLine:
    lines = text.split("\n")
    decided = [number for number, line in enumerate(lines) if line.rstrip() == "### Decided"]
    found = [(number, line) for number, line in enumerate(lines) if line.startswith(start)]
    defects: list[str] = []
    if len(found) > 1:
        defects.append(f"{len(found)} lines start with `{start}`; at most one may")
    for number, line in found:
        under_decided = (
            len(decided) == 1
            and decided[0] < number
            and not any(between.startswith("#") for between in lines[decided[0] + 1 : number])
        )
        if not under_decided:
            defects.append(
                f"line {number + 1} does not stand in the list under `### Decided`, between "
                "that heading and the next heading"
            )
        if not form.fullmatch(line):
            defects.append(f"line {number + 1} does not have the form ``{shown}``")
    match = form.fullmatch(found[0][1]) if len(found) == 1 and not defects else None
    groups = match.groupdict() if match else {}
    return ProjectLine(
        lines=tuple(line for _, line in found),
        defects=tuple(defects),
        run=groups.get("run"),
        accepted=groups.get("accepted"),
        replaced=groups.get("replaced"),
    )


def baseline_line(text: str) -> ProjectLine:
    """The line `- Baseline run:` of the text of a `PROJECT.md` (spec 3, FR-026)."""
    return _project_line(
        text,
        BASELINE_LINE_START,
        BASELINE_LINE,
        "- Baseline run: `<run id>`, accepted by the owner on <YYYY-MM-DD>.",
    )


def former_line(text: str) -> ProjectLine:
    """The line `- Former baseline run:` of the text of a `PROJECT.md` (spec 010, FR-007)."""
    return _project_line(
        text,
        FORMER_LINE_START,
        FORMER_LINE,
        "- Former baseline run: `<run id>`, accepted by the owner on <YYYY-MM-DD>, "
        "replaced on <YYYY-MM-DD>.",
    )


def _decided_list(text: str) -> str:
    """The lines under the heading `### Decided`, up to the next heading."""
    lines = text.split("\n")
    starts = [number for number, line in enumerate(lines) if line.rstrip() == "### Decided"]
    if len(starts) != 1:
        return ""
    block: list[str] = []
    for line in lines[starts[0] + 1 :]:
        if line.startswith("#"):
            break
        block.append(line)
    return "\n".join(block)


def differences_with_project(baselines: Baselines, text: str) -> list[str]:
    """Where the text of a `PROJECT.md` and the baselines of the file disagree; empty when
    they agree.

    They agree when `PROJECT.md` names the file `evals/baseline.json` in the list under
    `### Decided`; holds exactly one line
    `- Baseline run:` of its form, naming the current baseline and the day it was accepted;
    and, once a baseline has been replaced, exactly one line `- Former baseline run:` of its
    form, naming the baseline that the current one replaced with its two days. Before any
    replacement it holds no such line."""
    found: list[str] = []
    if BASELINE_FILE.as_posix() not in _decided_list(text):
        found.append(
            f"PROJECT.md does not name the file {BASELINE_FILE.as_posix()} in the list under "
            "`### Decided`"
        )

    current = baselines.current
    line = baseline_line(text)
    if not line.lines:
        found.append(f"PROJECT.md has no line that starts with `{BASELINE_LINE_START}`")
    found.extend(f"PROJECT.md: {defect}" for defect in line.defects)
    if line.run is not None and (line.run, line.accepted) != (current.run, current.accepted):
        found.append(
            f"PROJECT.md names the baseline {line.run}, accepted on {line.accepted}; "
            f"{BASELINE_FILE.as_posix()} names {current.run}, accepted on {current.accepted}"
        )

    former = baselines.former
    line = former_line(text)
    found.extend(f"PROJECT.md: {defect}" for defect in line.defects)
    if former is None:
        if line.lines:
            found.append(
                f"PROJECT.md has a line `{FORMER_LINE_START}`, but "
                f"{BASELINE_FILE.as_posix()} names no former baseline"
            )
    elif not line.lines:
        found.append(f"PROJECT.md has no line that starts with `{FORMER_LINE_START}`")
    elif line.run is not None and (line.run, line.accepted, line.replaced) != (
        former.run,
        former.accepted,
        former.replaced,
    ):
        found.append(
            f"PROJECT.md names the former baseline {line.run}, accepted on {line.accepted}, "
            f"replaced on {line.replaced}; {BASELINE_FILE.as_posix()} names {former.run}, "
            f"accepted on {former.accepted}, replaced on {former.replaced}"
        )
    return found


def check(
    path: Path = BASELINE_FILE, project_file: Path = PROJECT_FILE, runs_dir: Path | None = None
) -> int:
    """`baseline check`: the file has its form, each of its runs is in the registry, and
    `PROJECT.md` agrees with it. Prints the baselines, every difference, and the verdict.

    A file, a `PROJECT.md` or a registry that cannot be read ends as `not carried out` (exit
    code 2); a check that ran to the end and found a difference ends as `failed` (exit code 1),
    as contracts/cli.md of spec 1 gives them."""
    from wixqa_rag import cli, settings

    name = "baseline check"
    runs_dir = settings.RUNS_DIR if runs_dir is None else runs_dir
    try:
        file_text = path.read_text(encoding="utf-8")
    except OSError as error:
        cli.reason(f"{path.as_posix()} cannot be read ({error.strerror})")
        return cli.verdict(name, "not carried out")
    try:
        project_text = project_file.read_text(encoding="utf-8")
    except OSError as error:
        cli.reason(f"{project_file.as_posix()} cannot be read ({error.strerror})")
        return cli.verdict(name, "not carried out")
    if not runs_dir.is_dir():
        cli.reason(f"the run registry {runs_dir.as_posix()} is not a directory")
        return cli.verdict(name, "not carried out")
    try:
        baselines = parse(file_text)
    except BaselineFileError as error:
        cli.difference(f"{path.as_posix()}: {error}")
        return cli.verdict(name, "failed")

    cli.result("baseline", baselines.current.run)
    if baselines.former is not None:
        cli.result("former baseline", baselines.former.run)
    found = [
        f"the run {entry.run} of {path.as_posix()} is not in {runs_dir.as_posix()}"
        for entry in baselines.entries
        if not (runs_dir / entry.run / "run.json").is_file()
    ]
    found.extend(differences_with_project(baselines, project_text))
    for text in found:
        cli.difference(text)
    return cli.verdict(name, "failed" if found else "passed")

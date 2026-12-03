"""Acceptance test of check AC-014 (specs/010-baseline-k10-judged/spec.md, "Acceptance Checks",
amendment D; tasks.md, T021a).

    python scripts/render_results.py --check

→ exit code 0 and the line `README.md Results section is up to date`;
`evals/results-manifest.json` names as `baseline` the run of the line `- Baseline run:` of
`PROJECT.md`; in the section `## Results` of `README.md`, the row of each of the five runs
`20261130T004700Z-exp-k10`, `20261130T085525Z-exp-title`, `20261130T093313Z-exp-hybrid`,
`20261130T080441Z-exp-rerank-n50` and `20261130T162118Z-exp-combination` names
`20261129T223523Z-baseline` as the run it is compared with, and its difference and its
questions gained / lost are those of the same row at `912ce14`; when the registry holds the new
run, its row names `20261129T223523Z-baseline` as the run it is compared with and carries no
decision, and it is labelled as waiting for the owner's acceptance while the line
`- Baseline run:` names `20261129T223523Z-baseline`, and as the baseline once it names the new
run, with the row of `20261129T223523Z-baseline` labelled as the former baseline.

Covers US1, US2, US4, FR-020 and SC-006. It spends nothing and writes nothing.

**Readings** (contracts/results.md fixes the column and its content, not these words; reported
to the orchestrator):

- The table of retrieval is the first Markdown table after the heading that starts with
  `### Retrieval:` in the section between `<!-- results:start -->` and `<!-- results:end -->`.
  A row is found by the run link of its cell `Run`, `[<label>](evals/runs/<run id>/)`.
- "names `20261129T223523Z-baseline` as the run it is compared with": the cell
  `Compared with` links `evals/runs/20261129T223523Z-baseline/`.
- "its difference and its questions gained / lost": the cell whose header starts with `Δ`
  and the cell `Questions gained / lost`, compared as text with the same cells of the row at
  `912ce14`, read with `git show 912ce14:README.md` (the check needs that commit in the
  history; `checks` fetches the whole history).
- The new run is the run of the registry whose `run.json` names the pipeline config
  `baseline-002`. "carries no decision": its cell `Decision` is `—`. "labelled as waiting for the
  owner's acceptance": its label holds the words `waiting for the owner's acceptance`
  (contracts/results.md, state 2). "as the baseline": its manifest role is `baseline` and its
  label does not hold those words. "labelled as the former baseline": the label of the row of
  `20261129T223523Z-baseline` holds the words `former baseline`, in any letter case
  (contracts/results.md, state 3: `Former baseline (5 passages)`).

No marker: it reads files of the checkout and the history. Red before T021b: the table has no
column `Compared with`.
"""

import json
import re

from _s10_checks import (
    FORMER_BASELINE,
    REPOSITORY,
    RUNS,
    baseline_run_of_project,
    failure_text,
    read_json,
)

COMMAND = "python scripts/render_results.py --check"
MANIFEST = REPOSITORY / "evals" / "results-manifest.json"
FIVE = (
    "20261130T004700Z-exp-k10",
    "20261130T085525Z-exp-title",
    "20261130T093313Z-exp-hybrid",
    "20261130T080441Z-exp-rerank-n50",
    "20261130T162118Z-exp-combination",
)
RUN_LINK = re.compile(r"\[(?P<label>[^\]]+)\]\(evals/runs/(?P<run>[^/)]+)/\)")
NOTHING = "—"
WAITING = "waiting for the owner's acceptance"


def retrieval_table(readme: str) -> dict[str, dict[str, str]]:
    """The rows of the table of retrieval of the section, by run identifier: header -> cell."""
    start, end = "<!-- results:start -->", "<!-- results:end -->"
    assert readme.count(start) == 1 and readme.count(end) == 1, "the section's two markers"
    lines = readme.split(start, 1)[1].split(end, 1)[0].split("\n")
    starts = [n for n, line in enumerate(lines) if line.startswith("### Retrieval:")]
    assert len(starts) == 1, f"one heading `### Retrieval:`; found {len(starts)}"
    table: list[list[str]] = []
    for line in lines[starts[0] + 1 :]:
        if line.startswith("|"):
            table.append([cell.strip() for cell in line.strip().strip("|").split("|")])
        elif table:
            break
    header, rows = table[0], table[2:]
    found: dict[str, dict[str, str]] = {}
    for row in rows:
        cells = dict(zip(header, row, strict=True))
        match = RUN_LINK.fullmatch(cells["Run"])
        assert match, f"the cell Run is a run link; got {cells['Run']!r}"
        found[match.group("run")] = {**cells, "label": match.group("label")}
    return found


def delta(cells: dict[str, str]) -> str:
    names = [name for name in cells if name.startswith("Δ")]
    assert len(names) == 1, f"one column whose header starts with `Δ`; got {list(cells)}"
    return cells[names[0]]


def compared_with(cells: dict[str, str]) -> str | None:
    assert "Compared with" in cells, (
        f"contracts/results.md: the table of retrieval has a column `Compared with`; {list(cells)}"
    )
    cell = cells["Compared with"]
    if cell == NOTHING:
        return None
    match = RUN_LINK.fullmatch(cell)
    assert match, f"the cell `Compared with` is a run link or `—`; got {cell!r}"
    return match.group("run")


def new_runs() -> list[str]:
    return sorted(
        folder.name
        for folder in RUNS.iterdir()
        if folder.is_dir()
        and read_json(folder / "run.json").get("pipeline_config") == "baseline-002"
    )


def test_ac_014_the_section_is_up_to_date(run_command):
    result = run_command(COMMAND)
    assert result.exit_code == 0, f"AC-014: exit code 0 expected; {failure_text(result)}"
    assert "README.md Results section is up to date" in result.lines, failure_text(result)


def test_ac_014_the_manifest_names_the_baseline_of_project_md():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    baseline = baseline_run_of_project()
    assert baseline is not None, "PROJECT.md names one baseline run"
    assert manifest["baseline"] == baseline, (
        f"FR-020: the manifest's baseline {manifest['baseline']} is the run of the line "
        f"`- Baseline run:`, {baseline}"
    )


def test_ac_014_the_five_rows_are_compared_with_the_former_baseline_as_at_912ce14(run_command):
    now = retrieval_table((REPOSITORY / "README.md").read_text(encoding="utf-8"))
    shown = run_command("git show 912ce14:README.md")
    assert shown.exit_code == 0, f"the history holds 912ce14; {failure_text(shown)}"
    then = retrieval_table(shown.stdout)
    for run in FIVE:
        assert run in now and run in then, f"the row of {run} at the head and at 912ce14"
        assert compared_with(now[run]) == FORMER_BASELINE, (
            f"AC-014: the row of {run} names {FORMER_BASELINE} as the run it is compared with; "
            f"got {now[run]}"
        )
        assert (delta(now[run]), now[run]["Questions gained / lost"]) == (
            delta(then[run]),
            then[run]["Questions gained / lost"],
        ), f"AC-014: the difference and gained / lost of {run} are those of 912ce14"


def test_ac_014_the_new_run_is_shown_as_waiting_or_as_the_baseline():
    """Passes with nothing more to check while the registry does not hold the new run."""
    found = new_runs()
    assert len(found) <= 1, f"at most one run of baseline-002; got {found}"
    rows = retrieval_table((REPOSITORY / "README.md").read_text(encoding="utf-8"))
    if not found:
        return
    run = found[0]
    assert run in rows, f"AC-014: the section has a row of the new run {run}"
    cells = rows[run]
    assert compared_with(cells) == FORMER_BASELINE, (
        f"AC-014: the new run's row names {FORMER_BASELINE} as the run it is compared with"
    )
    assert cells["Decision"] == NOTHING, "AC-014: the new run's row carries no decision"
    roles = {
        item["id"]: item["role"]
        for item in json.loads(MANIFEST.read_text(encoding="utf-8"))["runs"]
    }
    baseline = baseline_run_of_project()
    if baseline == FORMER_BASELINE:
        assert WAITING in cells["label"], (
            f"AC-014: while `- Baseline run:` names {FORMER_BASELINE}, the new run is labelled "
            f"as waiting for the owner's acceptance; got {cells['label']!r}"
        )
    else:
        assert baseline == run, f"`- Baseline run:` names the new run {run}; got {baseline}"
        assert roles[run] == "baseline" and WAITING not in cells["label"], (
            f"AC-014: the new run is shown as the baseline; got {roles[run]}, {cells['label']!r}"
        )
        assert "former baseline" in rows[FORMER_BASELINE]["label"].lower(), (
            f"AC-014: the row of {FORMER_BASELINE} is labelled as the former baseline; got "
            f"{rows[FORMER_BASELINE]['label']!r}"
        )

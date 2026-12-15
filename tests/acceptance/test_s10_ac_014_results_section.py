"""Acceptance test of check AC-014 (specs/010-baseline-k10-judged/spec.md, "Acceptance Checks",
amendment D; tasks.md, T021a).

    python scripts/render_results.py --check

→ exit code 0 and the line `README.md Results section is up to date`;
`evals/results-manifest.json` names as `baseline` the current baseline of
`evals/baseline.json` (until 2026-12-04: the run of the line `- Baseline run:` of `PROJECT.md`;
issue #37); in the section `## Results` of `README.md`, the row of each of the five runs
`20261130T004700Z-exp-k10`, `20261130T085525Z-exp-title`, `20261130T093313Z-exp-hybrid`,
`20261130T080441Z-exp-rerank-n50` and `20261130T162118Z-exp-combination` names
`20261129T223523Z-baseline` as the run it is compared with, and its difference and its
questions gained / lost are those of the same row at `912ce14`; when the registry holds the new
run, its row names `20261129T223523Z-baseline` as the run it is compared with and carries no
decision, and it is labelled as waiting for the owner's acceptance while the current baseline
is `20261129T223523Z-baseline`, and as the baseline once it is the new run, with the row of
`20261129T223523Z-baseline` labelled as the former baseline.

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


def test_ac_014_the_manifest_names_the_current_baseline():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    baseline = baseline_run_of_project()
    assert baseline is not None, "evals/baseline.json names one current baseline"
    assert manifest["baseline"] == baseline, (
        f"FR-020: the manifest's baseline {manifest['baseline']} is the current baseline of "
        f"evals/baseline.json, {baseline}"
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
            f"AC-014: while the current baseline is {FORMER_BASELINE}, the new run is labelled "
            f"as waiting for the owner's acceptance; got {cells['label']!r}"
        )
        return
    # Changed by spec 013 (FR-009, FR-010, approved by the owner on 2026-12-15): once spec 013
    # replaces this run as the baseline, it is shown as a former baseline. It was: the current
    # baseline is the new run, shown with the role `baseline`.
    expected = "baseline" if baseline == run else "former-baseline"
    assert roles[run] == expected and WAITING not in cells["label"], (
        f"AC-014: the new run is shown as the {expected}; got {roles[run]}, {cells['label']!r}"
    )
    assert "former baseline" in rows[FORMER_BASELINE]["label"].lower(), (
        f"AC-014: the row of {FORMER_BASELINE} is labelled as the former baseline; got "
        f"{rows[FORMER_BASELINE]['label']!r}"
    )


# --- T021c: what each state prints (contracts/results.md, after the re-review of a218d10) -------

REPEAT_RUN = "20261130T003933Z-baseline-repeat"
SENTENCE_1 = (
    "Each change alters **one** setting of the baseline it names and is compared with it; the "
    "combination row alters all four changes together."
)
SENTENCE_2 = (
    "The row of the run that waits for the owner's acceptance as the baseline compares it with "
    "the baseline and carries no decision."
)
# Changed by spec 013 (FR-010; plan.md, Decision 3, approved with the spec by the owner on
# 2026-12-15): the changes are compared with the baseline that they name, which is no longer
# always a former baseline. It was: "The row of the baseline compares it with the former
# baseline and carries no decision; the changes stay compared with the former baseline, which
# they name."
SENTENCE_3 = (
    "The row of the baseline compares it with the former baseline that it replaced and carries "
    "no decision; each change and the combination stay compared with the baseline that they "
    "name."
)
# Spec 013: a candidate can stand next to a former baseline; the state "2+3" prints both
# sentences, the heading of state 3.
PRINTS = {
    "1": ("### Retrieval: baseline vs changes", [SENTENCE_1]),
    "2": ("### Retrieval: baseline vs changes", [SENTENCE_1, SENTENCE_2]),
    "3": ("### Retrieval: baselines and changes", [SENTENCE_1, SENTENCE_3]),
    "2+3": ("### Retrieval: baselines and changes", [SENTENCE_1, SENTENCE_2, SENTENCE_3]),
}
HEADINGS = ("### Retrieval: baseline vs changes", "### Retrieval: baselines and changes")


def flat(text: str) -> str:
    return re.sub(r"\s+", " ", text)


def manifest_state() -> str:
    """contracts/results.md, "What each state prints": 2 with a `candidate`, 3 with a
    `former-baseline`, 1 with neither; "2+3" with both (spec 013)."""
    roles = [item["role"] for item in json.loads(MANIFEST.read_text(encoding="utf-8"))["runs"]]
    candidate, former = "candidate" in roles, "former-baseline" in roles
    return "2+3" if candidate and former else "3" if former else "2" if candidate else "1"


def results_section() -> str:
    readme = (REPOSITORY / "README.md").read_text(encoding="utf-8")
    return readme.split("<!-- results:start -->", 1)[1].split("<!-- results:end -->", 1)[0]


def test_ac_014_the_difference_column_is_delta_vs_compared_run():
    """contracts/results.md: the header `Δ vs compared run` in every state (T021c, point 1)."""
    rows = retrieval_table((REPOSITORY / "README.md").read_text(encoding="utf-8"))
    headers = [name for name in next(iter(rows.values())) if name.startswith("Δ")]
    assert headers == ["Δ vs compared run"], f"the header of the difference column; {headers}"


def test_ac_014_the_section_prints_the_heading_and_the_sentence_of_its_state():
    """contracts/results.md, "What each state prints" (T021c, point 4). Reading as in
    tests/unit/test_render_results_baselines.py: the sentences of the state follow one another
    with nothing but white space between them; no sentence of another state stands in the
    section."""
    state = manifest_state()
    heading, sentences = PRINTS[state]
    section = results_section()
    found = [line for line in section.split("\n") if line in HEADINGS]
    assert found == [heading], f"state {state}: the heading `{heading}`; got {found}"
    assert flat(" ".join(sentences)) in flat(section), (
        f"state {state}: the sentence under the chart is {sentences}"
    )
    others = [
        s for s in (SENTENCE_2, SENTENCE_3) if s not in sentences and flat(s) in flat(section)
    ]
    assert others == [], f"state {state}: no sentence about a row of another state; {others}"


def test_ac_014_in_state_3_the_repeat_row_is_the_former_baselines_repeat():
    """contracts/results.md, state 3 (T021c, point 2): the repeat run's label is
    `Former baseline, repeated` and its change `none: the former baseline's config run again`,
    in the manifest and in its row. Nothing to check in states 1 and 2."""
    if manifest_state() not in ("3", "2+3"):
        return
    entries = {
        item["id"]: item for item in json.loads(MANIFEST.read_text(encoding="utf-8"))["runs"]
    }
    entry = entries[REPEAT_RUN]
    expected = ("Former baseline, repeated", "none: the former baseline's config run again")
    assert (entry["label"], entry["change"]) == expected, entry
    row = retrieval_table((REPOSITORY / "README.md").read_text(encoding="utf-8"))[REPEAT_RUN]
    assert (row["label"], row["What changed"]) == expected, row

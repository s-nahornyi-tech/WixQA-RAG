"""Fill the Results section of README.md from the run registry.

The numbers come from ``evals/runs/<run id>/summary.json`` and ``run.json``. The labels and the
owner's decisions come from ``evals/results-manifest.json``; this script decides nothing itself.

Each row is compared with one run (specs/010-baseline-k10-judged/contracts/results.md): a change
or a combination with the baseline that its own ``run.json`` names; any other row with the run of
its manifest field ``compared_with``, a baseline or the former baseline, or with no run (null).

    python scripts/render_results.py          # rewrite the section in README.md
    python scripts/render_results.py --check  # exit 1 if README.md is out of date
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
RUNS_DIR = ROOT / "evals" / "runs"
MANIFEST = ROOT / "evals" / "results-manifest.json"
README = ROOT / "README.md"
START = "<!-- results:start -->"
END = "<!-- results:end -->"
ANCHOR = "## Approach"
GOLDEN_QUESTIONS = 200
ROLES = {
    # role: (has an experiment field in run.json, has a combination field in run.json)
    "baseline": (False, False),
    "former-baseline": (False, False),
    "candidate": (False, False),
    "repeat": (False, False),
    "change": (True, False),
    "combination": (False, True),
    # Spec 021: a run on a held-out set, reported in a table of its own and compared with none.
    "held-out": (False, False),
}
# Roles whose run.json names the run they are compared with; they carry a decision.
DECIDED = ("change", "combination")
# Roles that another row may be compared with through `compared_with`.
COMPARABLE = ("baseline", "former-baseline")
DECISION_TEXT = {"adopted": "✅ adopted", "not adopted": "❌ not adopted", None: "—"}


@dataclass(frozen=True)
class Run:
    id: str
    role: str
    label: str
    change: str
    decision: str | None
    spec: str | None
    compared_with: str | None  # the run this row is compared with, or None
    found: float  # share of questions with every gold article found, list passed to generation
    mean_found: float  # share of gold articles found, same list
    single_found: float
    multi_found: float
    multi_all: float
    misses: frozenset[str]  # questions without every gold article found
    answered: int
    no_answer: int
    errors: int
    timeouts: int
    call_limits: int
    cost: float
    cost_per_question: float
    median_s: float
    p95_s: float
    question_set: str  # the version of the question set of the run
    questions: int


def load_manifest() -> tuple[str, list[dict[str, Any]]]:
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    return data["baseline"], data["runs"]


def load_run(entry: dict[str, Any]) -> Run:
    run_id, role = entry["id"], entry["role"]
    folder = RUNS_DIR / run_id
    summary = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
    config = json.loads((folder / "run.json").read_text(encoding="utf-8"))["config"]

    if role not in ROLES:
        raise SystemExit(f"{run_id}: unknown role {role!r} in the manifest")
    is_experiment = config.get("experiment") is not None
    is_combination = config.get("combination") is not None
    if (is_experiment, is_combination) != ROLES[role]:
        raise SystemExit(f"{run_id}: the manifest says {role!r}, but run.json disagrees")
    if (role not in DECIDED) != (entry["decision"] is None):
        raise SystemExit(f"{run_id}: a decision belongs to a change, and only to a change")
    if role in DECIDED:
        if "compared_with" in entry:
            raise SystemExit(
                f"{run_id}: a {role} is compared with the baseline of its run.json; "
                "compared_with must be absent"
            )
        compared_with = config["experiment" if role == "change" else "combination"]["baseline"]
    else:
        if "compared_with" not in entry:
            raise SystemExit(f"{run_id}: compared_with must be a run identifier or null")
        compared_with = entry["compared_with"]
        if role == "held-out" and compared_with is not None:
            raise SystemExit(f"{run_id}: a run on a held-out set is compared with no run")
        if compared_with is None and role not in COMPARABLE and role != "held-out":
            raise SystemExit(f"{run_id}: a {role} must name the run it is compared with")
    if entry["decision"] not in DECISION_TEXT:
        raise SystemExit(f"{run_id}: decision must be 'adopted', 'not adopted' or null")

    breakdowns = summary["breakdowns"]
    everything = breakdowns["all"]
    # Stand-in summaries of the unit tests may lack the question set: golden-001 is assumed.
    question_set = summary.get("question_set", {"version": "golden-001", "role": "golden"})
    if (role == "held-out") != (question_set["role"] == "held-out"):
        raise SystemExit(f"{run_id}: the manifest role and the role of its question set disagree")
    if role != "held-out" and everything["questions"] != GOLDEN_QUESTIONS:
        raise SystemExit(f"{run_id}: expected {GOLDEN_QUESTIONS} questions")
    gen = everything["generation_list"]
    status = everything["status"]
    cost = everything["cost_usd"]
    latency = everything["latency_seconds"]
    return Run(
        id=run_id,
        role=role,
        label=entry["label"],
        change=entry["change"],
        decision=entry["decision"],
        spec=entry["spec"],
        compared_with=compared_with,
        found=gen["share_all_found"],
        mean_found=gen["mean_share_found"],
        single_found=breakdowns["single_article"]["generation_list"]["mean_share_found"],
        multi_found=breakdowns["multi_article"]["generation_list"]["mean_share_found"],
        multi_all=breakdowns["multi_article"]["generation_list"]["share_all_found"],
        misses=frozenset(summary["retrieval_misses"]),
        answered=status["answered"],
        no_answer=status["no_answer"],
        errors=status["error"],
        timeouts=status["timeout"],
        call_limits=status["call_limit"],
        cost=cost["total"],
        cost_per_question=cost["per_question"],
        median_s=latency["median"],
        p95_s=latency["p95"],
        question_set=question_set["version"],
        questions=everything["questions"],
    )


def load_runs() -> list[Run]:
    baseline_id, entries = load_manifest()
    listed = {entry["id"] for entry in entries}
    on_disk = {path.name for path in RUNS_DIR.iterdir() if path.is_dir()}
    if listed != on_disk:
        new = sorted(on_disk - listed)
        gone = sorted(listed - on_disk)
        raise SystemExit(
            f"runs not in evals/results-manifest.json: {new or 'none'}; "
            f"manifest entries without a run folder: {gone or 'none'}. "
            "The owner records a decision for each new run in the manifest."
        )
    roles = [entry["role"] for entry in entries]
    if roles.count("baseline") != 1 or entries[roles.index("baseline")]["id"] != baseline_id:
        raise SystemExit("the manifest must name exactly one baseline, the one in 'baseline'")
    # Spec 013 (plan.md, Decision 2): several former baselines, and a candidate next to them.
    if roles.count("candidate") > 1:
        raise SystemExit("the manifest names at most one candidate")
    runs = [load_run(entry) for entry in entries]
    by_id = {run.id: run for run in runs}
    for run in runs:
        target = by_id.get(run.compared_with) if run.compared_with is not None else None
        if run.compared_with is None:
            if run.role in DECIDED:
                raise SystemExit(f"{run.id}: run.json names no baseline")
        elif target is None:
            raise SystemExit(f"{run.id}: compared with {run.compared_with}, not in the manifest")
        elif run.role not in DECIDED and (target.role not in COMPARABLE or target.id == run.id):
            raise SystemExit(
                f"{run.id}: compared_with must name a baseline or the former baseline, "
                "not the run itself"
            )
    return runs


def pct(value: float) -> str:
    return f"{value * 100:.1f}%"


def moves(run: Run, base: Run) -> tuple[int, int]:
    """Questions that gained, and that lost, every gold article found, against `base`."""
    return len(base.misses - run.misses), len(run.misses - base.misses)


def shield(alt: str, label: str, message: str, color: str) -> str:
    def encode(text: str) -> str:
        return quote(text.replace("-", "--").replace("_", "__").replace(" ", "_"), safe="")

    url = f"https://img.shields.io/badge/{encode(label)}-{encode(message)}-{color}"
    return f"![{alt}]({url})"


def md_table(
    headers: list[str], rows: list[list[str]], right: frozenset[int] = frozenset()
) -> list[str]:
    separator = ["---:" if i in right else "---" for i in range(len(headers))]
    lines = [f"| {' | '.join(headers)} |", f"| {' | '.join(separator)} |"]
    lines += [f"| {' | '.join(row)} |" for row in rows]
    return lines


def run_link(run: Run) -> str:
    return f"[{run.label}](evals/runs/{run.id}/)"


def decision_cell(run: Run) -> str:
    text = DECISION_TEXT[run.decision]
    # A row with no decision shows `—` alone, even when its entry names a spec.
    return f"[{text}]({run.spec})" if run.spec and run.decision is not None else text


def mermaid_chart(runs: list[Run]) -> list[str]:
    shown = [run for run in runs if run.role != "repeat"]
    labels = ", ".join(f'"{run.label}"' for run in shown)
    values = ", ".join(f"{run.found * 100:.1f}" for run in shown)
    return [
        "```mermaid",
        "---",
        "config:",
        "  xyChart:",
        "    showDataLabel: true",
        "---",
        "xychart-beta horizontal",
        '    title "Questions with every gold article found, % (golden-001, 200 questions)"',
        f"    x-axis [{labels}]",
        '    y-axis "%" 0 --> 100',
        f"    bar [{values}]",
        "```",
    ]


def held_out_lines(runs: list[Run]) -> list[str]:
    """The table of the runs on held-out sets (spec 021); nothing when there are none."""
    if not runs:
        return []
    rows = [
        [
            run_link(run),
            f"`{run.question_set}`",
            str(run.questions),
            pct(run.found),
            pct(run.mean_found),
            str(run.answered),
            str(run.no_answer),
            f"${run.cost:.4f}",
            f"{run.median_s:.2f} s",
        ]
        for run in runs
    ]
    return [
        "### Held-out sets",
        "",
        "Runs on question sets that took part in no decision. Each is reported on its own and "
        "compared with no run, and no setting is chosen on it.",
        "",
        *md_table(
            [
                "Run",
                "Question set",
                "Questions",
                "Every gold article found",
                "Share of gold articles found",
                "Answered",
                "No answer",
                "Cost per run",
                "Median latency",
            ],
            rows,
            right=frozenset({2, 3, 4, 5, 6, 7, 8}),
        ),
        "",
    ]


def render(all_runs: list[Run]) -> str:
    held_out = [run for run in all_runs if run.role == "held-out"]
    runs = [run for run in all_runs if run.role != "held-out"]
    by_id = {run.id: run for run in runs}
    # The best change is the adopted change with the highest share; a change that was not
    # adopted is named only when no change was adopted.
    changes = [run for run in runs if run.role == "change"]
    adopted = [run for run in changes if run.decision == "adopted"]
    best = max(adopted or changes, key=lambda run: run.found)
    base = by_id[best.compared_with]
    best_gained, best_lost = moves(best, base)
    extra_cost = best.cost - base.cost
    roles = {run.role for run in runs}
    # contracts/results.md, "What each state prints": only rows that exist are described.
    heading = (
        "### Retrieval: baselines and changes"
        if "former-baseline" in roles
        else "### Retrieval: baseline vs changes"
    )
    under_chart = (
        "Each change alters **one** setting of the baseline it names and is compared with it; "
        "the combination row alters all four changes together."
    )
    if "candidate" in roles:
        under_chart += (
            " The row of the run that waits for the owner's acceptance as the baseline compares "
            "it with the baseline and carries no decision."
        )
    if "former-baseline" in roles:
        under_chart += (
            " The row of the baseline compares it with the former baseline that it replaced and "
            "carries no decision; each change and the combination stay compared with the "
            "baseline that they name."
        )

    retrieval_rows = []
    for run in runs:
        other = by_id[run.compared_with] if run.compared_with is not None else None
        if other is None:
            compared, delta, counts = "—", "—", "—"
        else:
            gained, lost = moves(run, other)
            compared = run_link(other)
            delta = f"{(run.found - other.found) * 100:+.1f} pp"
            counts = f"{gained} / {lost}"
        retrieval_rows.append(
            [
                run_link(run),
                run.change,
                compared,
                pct(run.found),
                delta,
                pct(run.mean_found),
                counts,
                decision_cell(run),
            ]
        )

    cost_rows = [
        [
            run_link(run),
            f"${run.cost:.4f}",
            f"${run.cost_per_question:.5f}",
            f"{run.median_s:.2f} s",
            f"{run.p95_s:.2f} s",
        ]
        for run in runs
    ]
    split_rows = [
        [run_link(run), pct(run.single_found), pct(run.multi_found), pct(run.multi_all)]
        for run in runs
    ]
    failure_rows = [
        [
            run_link(run),
            str(run.answered),
            str(run.no_answer),
            str(run.errors),
            str(run.timeouts),
            str(run.call_limits),
        ]
        for run in runs
    ]

    lines = [
        "## Results",
        "",
        " ".join(
            [
                shield(
                    "every gold article found, best change", "best change", pct(best.found), "blue"
                ),
                shield(
                    "cost of the best change", "cost, best change", f"${best.cost:.3f}", "green"
                ),
                shield("golden set", "golden set", "200 questions", "lightgrey"),
            ]
        ),
        "",
        f"**Best single change:** {best.label} moved the share of questions with every gold "
        f"article found from {pct(base.found)} to {pct(best.found)}: "
        f"{best_gained} questions gained, {best_lost} lost, "
        f"for ${extra_cost:.3f} more per run.",
        "",
        heading,
        "",
        *mermaid_chart(runs),
        "",
        under_chart,
        "",
        *md_table(
            [
                "Run",
                "What changed",
                "Compared with",
                "Every gold article found",
                "Δ vs compared run",
                "Share of gold articles found",
                "Questions gained / lost",
                "Decision",
            ],
            retrieval_rows,
            right=frozenset({3, 4, 5, 6}),
        ),
        "",
        "### Single-article vs multi-article questions",
        "",
        *md_table(
            [
                "Run",
                "Single-article: article found",
                "Multi-article: share of gold articles found",
                "Multi-article: every gold article found",
            ],
            split_rows,
            right=frozenset({1, 2, 3}),
        ),
        "",
        "### Cost and latency",
        "",
        *md_table(
            ["Run", "Cost per run (200 questions)", "Cost per question", "Median latency", "p95"],
            cost_rows,
            right=frozenset({1, 2, 3, 4}),
        ),
        "",
        "Budget of one run: $1.00.",
        "",
        "### Answers and failures",
        "",
        'Counted apart from retrieval misses. "No answer" means the model declined to answer '
        "from the passages it got.",
        "",
        *md_table(
            ["Run", "Answered", "No answer", "Error", "Timeout", "Call limit"],
            failure_rows,
            right=frozenset({1, 2, 3, 4, 5}),
        ),
        "",
        *held_out_lines(held_out),
        "### How the numbers are measured",
        "",
        "- **Questions:** golden set `golden-001`: 100 expert-written and 100 simulated questions "
        "from [WixQA](https://huggingface.co/datasets/Wix/WixQA), drawn with the recorded seed "
        "20261127. Settings are chosen on this set only"
        + ("." if held_out else "; no held-out set has been run yet."),
        "- **Every gold article found:** for a question, all of its gold articles (`article_ids`) "
        "are in the list of passages passed to the answer model. The share of questions is shown "
        "in the first column; the share of gold articles is averaged over all questions.",
        "- **Questions gained / lost:** questions that start, or stop, having every gold article "
        "found, compared with the run named in the column `Compared with`. With 200 questions, "
        "a gain of one or two points can be noise.",
        "- **Models:** embeddings `text-embedding-3-small`, answers `gpt-6-luna`.",
        "- **Every number** comes from the run record linked in its row: `run.json` for the "
        "config, `results.jsonl` for each question, `summary.json` for the totals.",
        "- Whether answers are *correct* is judged separately and is not part of this section.",
        "",
        "<sub>Generated by `scripts/render_results.py` from `evals/runs`. Do not edit by hand; "
        "run the script after each new run.</sub>",
    ]
    return "\n".join(lines)


def update_readme(text: str, body: str) -> str:
    section = f"{START}\n{body}\n{END}"
    if START in text and END in text:
        before, rest = text.split(START, 1)
        _, after = rest.split(END, 1)
        return before + section + after
    if text.count(ANCHOR) != 1:
        raise SystemExit(f"README.md must contain '{ANCHOR}' exactly once, to place the section")
    before, after = text.split(ANCHOR, 1)
    return before + section + "\n\n" + ANCHOR + after


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="fail if README.md is out of date")
    args = parser.parse_args(argv)

    text = README.read_text(encoding="utf-8")
    updated = update_readme(text, render(load_runs()))
    if args.check:
        if updated != text:
            print(
                "README.md Results section is out of date: run python scripts/render_results.py",
                file=sys.stderr,
            )
            return 1
        print("README.md Results section is up to date")
        return 0
    if updated != text:
        README.write_text(updated, encoding="utf-8", newline="\n")
        print("README.md Results section updated")
    else:
        print("README.md Results section already up to date")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

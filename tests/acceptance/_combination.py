"""Helpers shared by the acceptance tests of spec 8 (specs/008-exp-combination/spec.md,
"Acceptance Checks"). Nothing here is a test, and nothing here imports the package.

- The three shorthands of the spec, written out word for word: `MAKE`, `ID(x)` and `BUILD`.
  The spec: "`MAKE` stands for `env -u OPENAI_API_KEY python -m wixqa_rag run make --data-dir
  tests/data/harness --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in
  --runs-dir data/runs`; `ID(x)` for `"$(ls data/runs | grep -- '-x$')"`; and `BUILD` for
  `env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness --index
  harness --stand-in tests/data/stand-in && env -u OPENAI_API_KEY python -m wixqa_rag index
  build --data-dir tests/data/harness --index harness-titled --splitting title-line-pack-v1
  --stand-in tests/data/stand-in`."
- The commands of AC-001, which AC-002, AC-003 and AC-006 start with.
- The fused list of spec 006, FR-002, steps 3 and 4, computed here with exact fractions from
  the two lists that an entry of `results.jsonl` records, with no code of the package.
- Small readers of the output of a chain of commands.
"""

import math
import re
from fractions import Fraction

MAKE = (
    "env -u OPENAI_API_KEY python -m wixqa_rag run make --data-dir tests/data/harness"
    " --sets-dir tests/data/sets --set harness --stand-in tests/data/stand-in"
    " --runs-dir data/runs"
)
BUILD = (
    "env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness"
    " --index harness --stand-in tests/data/stand-in"
    " && env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness"
    " --index harness-titled --splitting title-line-pack-v1 --stand-in tests/data/stand-in"
)


def ID(name: str) -> str:  # noqa: N802 - the name of the spec's shorthand
    """The shorthand `ID(x)` of the spec, for the run named `name`."""
    return f"\"$(ls data/runs | grep -- '-{name}$')\""


def config(name: str) -> str:
    return f"tests/data/configs/{name}.json"


# AC-001: `BUILD && MAKE --config tests/data/configs/harness.json --name base && MAKE --config
# tests/data/configs/harness-k4.json --name k4 --baseline ID(base) && MAKE --config
# tests/data/configs/harness-titled.json --name titled --baseline ID(base) && MAKE --config
# tests/data/configs/harness-hybrid.json --name hybrid --baseline ID(base) && MAKE --config
# tests/data/configs/harness-rerank.json --name rerank --baseline ID(base) && MAKE --config
# tests/data/configs/harness-combination.json --name comb --baseline ID(base)`
AC_001_RUNS = (
    ("harness", "base"),
    ("harness-k4", "k4"),
    ("harness-titled", "titled"),
    ("harness-hybrid", "hybrid"),
    ("harness-rerank", "rerank"),
    ("harness-combination", "comb"),
)


def make(config_name: str, name: str, baseline: str | None = None) -> str:
    """`MAKE --config tests/data/configs/<config>.json --name <name> [--baseline ID(...)]`."""
    command = f"{MAKE} --config {config(config_name)} --name {name}"
    if baseline is not None:
        command += f" --baseline {ID(baseline)}"
    return command


AC_001 = " && ".join(
    [
        BUILD,
        *(
            make(config_name, name, None if name == "base" else "base")
            for config_name, name in AC_001_RUNS
        ),
    ]
)

# Two index builds and six runs, each with its verdict line.
AC_001_BLOCKS = 2 + len(AC_001_RUNS)

RUN_LINE = re.compile(r"run: (\d{8}T\d{6}Z-[a-z0-9]+(?:-[a-z0-9]+)*)")


def run_of(lines: list[str]) -> str:
    """The identifier of the one run whose line `run:` the block holds."""
    found = [RUN_LINE.fullmatch(line) for line in lines if line.startswith("run: ")]
    assert len(found) == 1 and found[0], f"one line `run:` with a run identifier; got {lines}"
    return found[0].group(1)


def listed_after(lines: list[str], line: str) -> list[str]:
    """The identifiers listed under a line, each on a line of its own that starts with two
    spaces (spec 2's contracts/cli.md, "`run compare`")."""
    start = lines.index(line) + 1
    listed = []
    for found in lines[start:]:
        if not found.startswith("  "):
            break
        listed.append(found[2:])
    return listed


def heading(lines: list[str], start: str) -> str:
    """The one line that starts with `start`."""
    found = [line for line in lines if line.startswith(start)]
    assert len(found) == 1, f"one line that starts with `{start}`; got {found} in {lines}"
    return found[0]


# Spec 006, FR-002, step 3: the constant of Reciprocal Rank Fusion of `hybrid-rrf-v1`.
CONSTANT = 60


def fused(entry: dict) -> list[tuple[tuple[str, int], int | None, int | None, Fraction]]:
    """The fused list of an entry, computed from `candidates.dense` and `candidates.keyword`
    by spec 006, FR-002, steps 3 and 4, with exact fractions: every passage of either list
    once, scored 1/(60 + place) for each list it is in, ordered by score, higher first, then
    by the place in the dense list, then by the place in the keyword list, a passage absent
    from a list standing after every passage in it. Each item is (passage, dense place,
    keyword place, score), a passage being (article id, passage number) and a place counted
    from 1, or None."""
    dense = [(item["article_id"], item["passage_no"]) for item in entry["candidates"]["dense"]]
    keyword = [(item["article_id"], item["passage_no"]) for item in entry["candidates"]["keyword"]]
    dense_place = {passage: place for place, passage in enumerate(dense, 1)}
    keyword_place = {passage: place for place, passage in enumerate(keyword, 1)}
    scored = []
    for passage in dict.fromkeys([*dense, *keyword]):
        score = Fraction(0)
        if passage in dense_place:
            score += Fraction(1, CONSTANT + dense_place[passage])
        if passage in keyword_place:
            score += Fraction(1, CONSTANT + keyword_place[passage])
        scored.append((passage, dense_place.get(passage), keyword_place.get(passage), score))
    return sorted(
        scored,
        key=lambda item: (
            -item[3],
            item[1] if item[1] is not None else math.inf,
            item[2] if item[2] is not None else math.inf,
        ),
    )


def reranked_ids(retrieved: list[dict], k: int) -> list[str]:
    """The article ids of the first k of `retrieved` ordered by their recorded `score`,
    higher first, equal scores by the earlier place in `retrieved`."""
    order = sorted(range(len(retrieved)), key=lambda at: (-retrieved[at]["score"], at))
    return [retrieved[at]["article_id"] for at in order[:k]]


def check_retrieved_against_fusion(entry: dict, n: int, k: int) -> list[str]:
    """What AC-003, AC-004 and AC-010 check of one entry whose `candidates` is not `null`,
    as a list of failures (empty when the entry holds): `retrieved` holds exactly the first
    `n` of the recomputed fused list, in the same order, each with the `dense_place`,
    `keyword_place` and `fused_score` of the recomputation and a `score`; `retrieved_list` is
    their article ids; `generation_list` is the article ids of the first `k` of `retrieved`
    by recorded score."""
    question = entry.get("question_id")
    failures = []
    recomputed = fused(entry)
    retrieved = entry.get("retrieved") or []
    head = recomputed[:n]
    if [(item["article_id"], item["passage_no"]) for item in retrieved] != [
        passage for passage, _, _, _ in head
    ]:
        failures.append(
            f"{question}: `retrieved` is not the first {n} of the fused list recomputed from "
            f"`candidates`: {[(i['article_id'], i['passage_no']) for i in retrieved]} against "
            f"{[passage for passage, _, _, _ in head]}"
        )
        return failures
    for item, (passage, dense_place, keyword_place, score) in zip(retrieved, head, strict=True):
        if item.get("dense_place") != dense_place or item.get("keyword_place") != keyword_place:
            failures.append(
                f"{question}: {passage} has the places {item.get('dense_place')}, "
                f"{item.get('keyword_place')}; the recomputation gives {dense_place}, "
                f"{keyword_place}"
            )
        if type(item.get("fused_score")) is not float or item["fused_score"] != float(score):
            failures.append(
                f"{question}: {passage} has the fused score {item.get('fused_score')!r}; the "
                f"recomputation gives {float(score)!r}"
            )
        if not isinstance(item.get("score"), int | float) or isinstance(item.get("score"), bool):
            failures.append(f"{question}: {passage} has no reranker score: {item}")
    if failures:
        return failures
    if entry.get("retrieved_list") != [item["article_id"] for item in retrieved]:
        failures.append(
            f"{question}: `retrieved_list` {entry.get('retrieved_list')} is not the article ids "
            "of `retrieved`"
        )
    if entry.get("generation_list") != reranked_ids(retrieved, k):
        failures.append(
            f"{question}: `generation_list` {entry.get('generation_list')} is not the first {k} of "
            f"`retrieved` by recorded score, {reranked_ids(retrieved, k)}"
        )
    return failures

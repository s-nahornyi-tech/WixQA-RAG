"""Acceptance test of check AC-002 (specs/006-exp-hybrid-search/spec.md, "Acceptance Checks").

    the commands of AC-001

→ exit code 0; in `results.jsonl` of the second run, recomputed from that file alone, for
every entry whose `candidates` is not `null`: the fused list computed from `candidates.dense`
and `candidates.keyword` by steps 3 and 4 of FR-002, with exact fractions, begins with the
passages of `retrieved` in the same order; `retrieved_list` and `generation_list` are their
article ids; each item's `dense_place`, `keyword_place` and `fused_score` are those of the
recomputation; and each list before fusion is in the order of step 1 or step 2 of its own
values.

Covers US1, FR-002, FR-008, FR-009 and SC-002.

The recomputation uses `hybrid.fuse` (tasks.md, T016), and, so that the check does not rest on
the function it checks, also a computation of steps 3 and 4 written in this file with
`fractions.Fraction`; both must give the same list. "Begins with the passages of `retrieved`"
is read with the length of `retrieved`, which is k = 3 for the example, or the length of the
fused list when it is shorter. `fused_score` is the `float` of the exact score (data-model.md,
"An entry of `results.jsonl`"). FR-009 also requires that each passage of the retrieved list
keep its similarity to the question: where the passage is in the dense list, it is the
similarity recorded there.

**Red until the owner's *N*,** as AC-001: the hybrid run is refused while
`hybrid.CANDIDATES_PER_LIST` is not set (tasks.md, T026 and T048).

The test needs the store, carries the marker `store` and runs in the tier `checks`; the
records go to `data/runs/` of the checkout, which the fixture `made_runs` removes before and
after the test.
"""

import importlib
import math
import re
from fractions import Fraction

import pytest

pytestmark = pytest.mark.store

BUILD = (
    "env -u OPENAI_API_KEY python -m wixqa_rag index build --data-dir tests/data/harness"
    " --index harness --stand-in tests/data/stand-in"
)
MAKE_DENSE = (
    "env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness.json --data-dir tests/data/harness --sets-dir tests/data/sets"
    " --set harness --stand-in tests/data/stand-in --runs-dir data/runs --name dense"
)
MAKE_HYBRID = (
    "env -u OPENAI_API_KEY python -m wixqa_rag run make --config"
    " tests/data/configs/harness-hybrid.json --data-dir tests/data/harness --sets-dir"
    " tests/data/sets --set harness --stand-in tests/data/stand-in --runs-dir data/runs"
    " --name hybrid --baseline \"$(ls data/runs | grep -- '-dense$')\""
)
CHECK = (
    "python -m wixqa_rag run check --runs-dir data/runs --sets-dir tests/data/sets"
    " --run \"$(ls data/runs | grep -- '-hybrid$')\""
)
COMPARE = (
    "python -m wixqa_rag run compare --runs-dir data/runs --sets-dir tests/data/sets"
    " --first \"$(ls data/runs | grep -- '-dense$')\""
    " --second \"$(ls data/runs | grep -- '-hybrid$')\""
)
COMMAND = f"{BUILD} && {MAKE_DENSE} && {MAKE_HYBRID} && {CHECK} && {COMPARE}"

RUN_LINE = re.compile(r"run: (\d{8}T\d{6}Z-hybrid)")
CONSTANT = 60


def fused_here(dense: list[tuple], keyword: list[tuple]) -> list[tuple]:
    """FR-002, steps 3 and 4, written here: (passage, dense place, keyword place, score)."""
    dense_place = {passage: place for place, passage in enumerate(dense, 1)}
    keyword_place = {passage: place for place, passage in enumerate(keyword, 1)}
    every = list(dict.fromkeys([*dense, *keyword]))
    scored = []
    for passage in every:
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


def test_ac_002_every_generation_list_is_the_head_of_the_fused_list_recomputed(
    run_command, made_runs
):
    """AC-002: recomputed from `results.jsonl` of the second run alone."""
    result = run_command(COMMAND)
    assert result.exit_code == 0, (
        f"AC-002: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    # The line `run: <id>-hybrid` is printed by `run make` and again by `run check --run`
    # (spec 2's contracts/cli.md, `run check`), so the id is taken once from the distinct ids.
    (second,) = dict.fromkeys(
        m.group(1) for line in result.lines if (m := RUN_LINE.fullmatch(line))
    )
    hybrid = importlib.import_module("wixqa_rag.hybrid")
    entries = [entry for entry in made_runs.entries(second) if entry["candidates"] is not None]
    assert len(entries) == 7, "AC-002: seven questions of the example have lists"

    for entry in entries:
        question = entry["question_id"]
        dense = [(item["article_id"], item["passage_no"]) for item in entry["candidates"]["dense"]]
        keyword = [
            (item["article_id"], item["passage_no"]) for item in entry["candidates"]["keyword"]
        ]

        # Each list before fusion is in the order of step 1 or step 2 of its own values.
        similarities = [item["similarity"] for item in entry["candidates"]["dense"]]
        assert entry["candidates"]["dense"] == sorted(
            entry["candidates"]["dense"],
            key=lambda item: (-item["similarity"], item["article_id"], item["passage_no"]),
        ), f"{question}: the dense list is in the order of FR-002, step 1: {similarities}"
        ranks = [item["keyword_rank_value"] for item in entry["candidates"]["keyword"]]
        assert entry["candidates"]["keyword"] == sorted(
            entry["candidates"]["keyword"],
            key=lambda item: (-item["keyword_rank_value"], item["article_id"], item["passage_no"]),
        ), f"{question}: the keyword list is in the order of FR-002, step 2: {ranks}"
        assert len(set(dense)) == len(dense) and len(set(keyword)) == len(keyword)

        # Steps 3 and 4, with exact fractions, by `hybrid.fuse` and by this file.
        by_module = [
            (
                (item.article_id, item.passage_no),
                item.dense_place,
                item.keyword_place,
                item.score,
            )
            for item in hybrid.fuse(dense, keyword)
        ]
        here = fused_here(dense, keyword)
        assert by_module == here, f"{question}: `hybrid.fuse` gives the fused list of FR-002"

        retrieved = entry["retrieved"]
        head = here[: len(retrieved)]
        assert len(retrieved) == min(3, len(here)), f"{question}: the first k = 3 passages"
        assert [(item["article_id"], item["passage_no"]) for item in retrieved] == [
            passage for passage, _, _, _ in head
        ], f"{question}: the fused list begins with the passages of `retrieved`, in order"
        assert entry["retrieved_list"] == [item["article_id"] for item in retrieved]
        assert entry["generation_list"] == [item["article_id"] for item in retrieved]
        dense_similarity = {
            (item["article_id"], item["passage_no"]): item["similarity"]
            for item in entry["candidates"]["dense"]
        }
        for item, (passage, dense_place, keyword_place, score) in zip(retrieved, head, strict=True):
            assert item["dense_place"] == dense_place, (question, passage)
            assert item["keyword_place"] == keyword_place, (question, passage)
            assert type(item["fused_score"]) is float
            assert item["fused_score"] == float(score), (question, passage, item["fused_score"])
            if passage in dense_similarity:
                assert item["similarity"] == dense_similarity[passage], (question, passage)

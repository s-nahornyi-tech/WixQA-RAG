"""The example data of spec 006 under tests/data/configs/ is what the documents say it is, and
the fused lists that the spec fixes by hand for the example follow from it (task T010 of
specs/006-exp-hybrid-search/tasks.md).

Covers:

- spec.md, "Acceptance Checks", the table of configs, and data-model.md, "Example data for
  the checks": `harness-hybrid.json`, `harness-method-dense.json` and
  `harness-method-unknown.json` are `harness.json` with their `name` and with
  `retrieval.method` `hybrid-rrf-v1`, `dense` and `hybrid-rrf-v2`, "the key placed after
  `top_k`"; each differs from `harness.json` in the fields of its row and in no other, and is
  written as spec 3's contracts/records.md writes a config;
- spec.md, "Acceptance Checks", the paragraph on the example: the example index has six
  passages, one per article, so the dense list of every question holds all six: its three
  nearest passages of spec 3's table, then the other three, of similarity 0, by article id;
- spec.md, the table of the two questions fixed by hand, `hxb-002` and `hxa-004`, computed
  here with exact fractions by steps 3 and 4 of FR-002, written in this file without code of
  the package: for every keyword list that the table allows (any order of the passages it
  names, since the order depends on the rank values), the generation list at k = 3 is that of
  the table, and `all_found` goes from 0 to 1. The keyword lists themselves, which depend on
  the stems of the configuration `english`, were confirmed on a PostgreSQL by task T007; the
  acceptance tests of AC-001 and AC-010 check them on the store of their tier.

These tests read the files themselves and use no code of the package, so they pass before any
implementation of spec 006 exists: they test data. The documents named are in
specs/006-exp-hybrid-search/ unless another spec is named.
"""

import itertools
import json
import math
from fractions import Fraction
from pathlib import Path

import pytest

DATA = Path(__file__).resolve().parents[1] / "data"
HARNESS = DATA / "harness"
CONFIGS = DATA / "configs"
STAND_IN = DATA / "stand-in"
SETS = DATA / "sets"

# FR-002, step 3: the constant of Reciprocal Rank Fusion.
CONSTANT = 60
TOP_K = 3


def read_json(file: Path):
    return json.loads(file.read_text(encoding="utf-8"))


def read_rows(file: Path) -> list[dict]:
    return [json.loads(line) for line in file.read_text(encoding="utf-8").split("\n") if line]


def canonical(document) -> bytes:
    """Spec 3's contracts/records.md, "Pipeline config": an indentation of two spaces and a
    line feed at the end."""
    return (json.dumps(document, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def leaves(document: dict, path: str = "") -> dict[str, object]:
    """Every leaf of a config under its dotted path (spec 2: a parameter is one leaf)."""
    found: dict[str, object] = {}
    for key, value in document.items():
        inner = f"{path}.{key}" if path else key
        if isinstance(value, dict):
            found |= leaves(value, inner)
        else:
            found[inner] = value
    return found


def differing(first: dict, second: dict) -> dict[str, tuple[object, object]]:
    """Path -> (value in the first, value in the second), for every leaf that differs or that
    only one of them has. JSON values are compared as JSON."""
    one, other = leaves(first), leaves(second)
    missing = "<absent>"

    def same(path: str) -> bool:
        if (path in one) != (path in other):
            return False
        return json.dumps(one[path], sort_keys=True) == json.dumps(other[path], sort_keys=True)

    return {
        path: (one.get(path, missing), other.get(path, missing))
        for path in sorted(one.keys() | other.keys())
        if not same(path)
    }


# =============================================================================================
# The three configs (T006)
# =============================================================================================

# spec.md, "Acceptance Checks", the table of configs: file -> the changed fields.
CONFIG_ROWS = {
    "harness-hybrid": {"name": "harness-hybrid", "retrieval.method": "hybrid-rrf-v1"},
    "harness-method-dense": {"name": "harness-method-dense", "retrieval.method": "dense"},
    "harness-method-unknown": {
        "name": "harness-method-unknown",
        "retrieval.method": "hybrid-rrf-v2",
    },
}


@pytest.mark.parametrize("name", CONFIG_ROWS)
def test_a_config_of_spec_6_is_written_as_a_config_is_written(name):
    """Spec 3's contracts/records.md, "Pipeline config": one JSON document, two spaces, a
    line feed at the end; UTF-8, no carriage return."""
    data = (CONFIGS / f"{name}.json").read_bytes()
    assert b"\r" not in data
    assert data == canonical(json.loads(data.decode("utf-8")))


@pytest.mark.parametrize("name", CONFIG_ROWS)
def test_a_config_of_spec_6_differs_from_harness_in_the_fields_of_its_row_only(name):
    """spec.md, "Acceptance Checks", the table of configs: `harness.json` with `name` and
    `retrieval.method`, and no other difference; `harness.json` has no `retrieval.method`."""
    changes = CONFIG_ROWS[name]
    config, original = read_json(CONFIGS / f"{name}.json"), read_json(CONFIGS / "harness.json")
    found = differing(original, config)
    assert sorted(found) == sorted(changes), (
        f"{name}.json differs from harness.json in {sorted(found)}; the table names "
        f"{sorted(changes)}"
    )
    for path, value in changes.items():
        assert found[path][1] == value and type(found[path][1]) is type(value), (
            f"{name}.json: {path} is {value!r}; got {found[path][1]!r}"
        )
    assert found["retrieval.method"][0] == "<absent>", "harness.json has no retrieval.method"


@pytest.mark.parametrize("name", CONFIG_ROWS)
def test_a_config_of_spec_6_has_the_method_after_top_k(name):
    """data-model.md, "Example data for the checks": "the key placed after `top_k`"; every
    other key in the order of `harness.json`."""
    config, original = read_json(CONFIGS / f"{name}.json"), read_json(CONFIGS / "harness.json")
    assert list(config) == list(original)
    for key, value in original.items():
        if isinstance(value, dict) and key != "retrieval":
            assert list(config[key]) == list(value), key
    assert list(config["retrieval"]) == [*original["retrieval"], "method"]


def test_the_three_configs_have_k_3_as_harness():
    """spec.md, "The example data": the config `tests/data/configs/harness.json` (k = 3);
    the generation list of the table is the list "at k = 3"."""
    for name in CONFIG_ROWS:
        assert read_json(CONFIGS / f"{name}.json")["retrieval"]["top_k"] == TOP_K


# =============================================================================================
# The dense lists of the example
# =============================================================================================


def cosine(first, second) -> float:
    dot = sum(a * b for a, b in zip(first, second, strict=True))
    return dot / (math.sqrt(sum(a * a for a in first)) * math.sqrt(sum(b * b for b in second)))


def passages() -> list[tuple[str, list]]:
    """The six passages of the index `harness`: article id and vector. The first six texts
    of the stand-in file are those passages in the order of the corpus (spec 3's
    tests/unit/test_skeleton_example_data.py shows it)."""
    texts = read_json(STAND_IN / "embedding.json")["texts"][:6]
    articles = read_rows(HARNESS / "hx.jsonl")
    return [
        (article["id"], entry["vector"]) for article, entry in zip(articles, texts, strict=True)
    ]


def question_rows() -> dict[str, dict]:
    rows = {
        f"{part}-{number:03d}": row
        for part in ("hxa", "hxb")
        for number, row in enumerate(read_rows(HARNESS / f"{part}.jsonl"), 1)
    }
    return {
        question["id"]: rows[question["id"]]
        for question in read_json(SETS / "harness.json")["questions"]
    }


def vector_of(question: str) -> list | None:
    text = question_rows()[question]["question"]
    (entry,) = [
        entry for entry in read_json(STAND_IN / "embedding.json")["texts"] if entry["text"] == text
    ]
    return entry.get("vector")


def dense_list(question: str) -> list[str]:
    """FR-002, step 1, on the example: every passage, most similar first, equal similarity
    by article id (each article is one passage, number 0)."""
    vector = vector_of(question)
    scored = [(article, cosine(vector, of_passage)) for article, of_passage in passages()]
    return [article for article, _ in sorted(scored, key=lambda item: (-item[1], item[0]))]


# spec.md, the table of the example: the dense list, first three, then the other three.
DENSE = {
    "hxb-002": ["hx-003", "hx-002", "hx-001", "hx-004", "hx-005", "hx-006"],
    "hxa-004": ["hx-002", "hx-003", "hx-005", "hx-001", "hx-004", "hx-006"],
}
QUESTIONS_WITH_LISTS = [
    "hxa-001",
    "hxa-002",
    "hxa-003",
    "hxa-004",
    "hxb-001",
    "hxb-002",
    "hxb-003",
]


@pytest.mark.parametrize("question", QUESTIONS_WITH_LISTS)
def test_the_dense_list_of_every_question_holds_all_six_passages(question):
    """spec.md: "the dense list of every question holds all six: its three nearest passages
    of spec 3's table, then the other three, whose similarity is 0, by article id"."""
    vector = vector_of(question)
    ranked = dense_list(question)
    assert sorted(ranked) == [f"hx-00{number}" for number in range(1, 7)]
    similarities = {article: cosine(vector, of_passage) for article, of_passage in passages()}
    assert all(similarities[article] > 0 for article in ranked[:3])
    assert all(similarities[article] == 0 for article in ranked[3:])
    assert ranked[3:] == sorted(ranked[3:])


@pytest.mark.parametrize("question", DENSE)
def test_the_dense_list_of_a_question_fixed_by_hand_is_that_of_the_table(question):
    assert dense_list(question) == DENSE[question]


def test_hxa_005_has_no_vector():
    """AC-001: the entry of `hxa-005` has `candidates` `null`: its embedding fails for good."""
    assert vector_of("hxa-005") is None


# =============================================================================================
# The fused lists of the table, by exact fractions
# =============================================================================================


def fused(dense: list[str], keyword: list[str]) -> list[tuple[str, Fraction]]:
    """FR-002, steps 3 and 4, written here without the package: the score is the sum over
    the lists of 1 / (60 + place); highest first; then the better dense place (a passage of
    the dense list before one that is not), then the better keyword place."""
    scores: dict[str, Fraction] = {}
    for ranked in (dense, keyword):
        for place, article in enumerate(ranked, 1):
            scores[article] = scores.get(article, Fraction(0)) + Fraction(1, CONSTANT + place)

    def place_in(ranked: list[str], article: str) -> float:
        return ranked.index(article) + 1 if article in ranked else math.inf

    order = sorted(
        scores,
        key=lambda article: (
            -scores[article],
            place_in(dense, article),
            place_in(keyword, article),
        ),
    )
    return [(article, scores[article]) for article in order]


# spec.md, the table: the gold articles and the passages that hold a stem of the question.
GOLD = {"hxb-002": ["hx-006"], "hxa-004": ["hx-002", "hx-003", "hx-004"]}
KEYWORD_PASSAGES = {"hxb-002": ["hx-006", "hx-002"], "hxa-004": ["hx-002", "hx-003", "hx-004"]}


def all_found(gold: list[str], found: list[str]) -> int:
    return int(all(article in found for article in gold))


@pytest.mark.parametrize(
    "keyword", [list(order) for order in itertools.permutations(KEYWORD_PASSAGES["hxb-002"])]
)
def test_hxb_002_gives_hx_002_hx_006_hx_003_whichever_is_first_in_the_keyword_list(keyword):
    """spec.md, the table: `hx-002` (1/62 + its keyword term), `hx-006` (1/66 + its keyword
    term), `hx-003` (1/61), "in this order whichever of the two is first in the keyword
    list"."""
    result = fused(DENSE["hxb-002"], keyword)
    assert [article for article, _ in result[:TOP_K]] == ["hx-002", "hx-006", "hx-003"]
    scores = dict(result)
    assert scores["hx-002"] == Fraction(1, 62) + Fraction(1, 60 + keyword.index("hx-002") + 1)
    assert scores["hx-006"] == Fraction(1, 66) + Fraction(1, 60 + keyword.index("hx-006") + 1)
    assert scores["hx-003"] == Fraction(1, 61)


def test_hxb_002_with_the_keyword_list_that_t007_found():
    """Task T007 found the keyword list `hx-006`, `hx-002` on PostgreSQL 16 (rank values
    0.0065 and 0.0024): `hx-002` scores 1/62 + 1/62 = 1/31, `hx-006` 1/66 + 1/61 =
    127/4026, `hx-003` 1/61. data-model.md, "An entry of `results.jsonl`": `fused_score` is
    the `float` of the exact score. (The illustration of contracts/records.md writes
    0.03154495777446872 for `hx-006`, the sum 1/66 + 1/61 in floating point; the `float` of
    127/4026 is 0.03154495777446597. The contract calls its values illustrations.)"""
    result = dict(fused(DENSE["hxb-002"], ["hx-006", "hx-002"]))
    assert result["hx-002"] == Fraction(1, 31)
    assert result["hx-006"] == Fraction(127, 4026)
    assert result["hx-003"] == Fraction(1, 61)
    assert float(result["hx-002"]) == 0.03225806451612903
    assert float(result["hx-006"]) == 0.03154495777446597
    assert float(result["hx-003"]) == 0.01639344262295082


@pytest.mark.parametrize(
    "keyword", [list(order) for order in itertools.permutations(KEYWORD_PASSAGES["hxa-004"])]
)
def test_hxa_004_gives_its_three_gold_articles_in_any_keyword_order(keyword):
    """spec.md, the table: `hx-002`, `hx-003` and `hx-004`, "in an order that depends on
    the keyword list: each scores at least 1/65 + 1/63, above `hx-005` (1/63) and `hx-001`
    (1/64), which are in the dense list only"."""
    result = fused(DENSE["hxa-004"], keyword)
    first = [article for article, _ in result[:TOP_K]]
    assert sorted(first) == ["hx-002", "hx-003", "hx-004"]
    scores = dict(result)
    for article in first:
        assert scores[article] >= Fraction(1, 65) + Fraction(1, 63)
    assert scores["hx-005"] == Fraction(1, 63)
    assert scores["hx-001"] == Fraction(1, 64)
    assert min(scores[article] for article in first) > scores["hx-005"]


@pytest.mark.parametrize("question", GOLD)
def test_all_found_goes_from_0_to_1_for_the_two_questions(question):
    """spec.md, the table, the last column: `all_found`, dense -> hybrid, 0 -> 1, gained."""
    dense_first = DENSE[question][:TOP_K]
    for keyword in itertools.permutations(KEYWORD_PASSAGES[question]):
        hybrid_first = [article for article, _ in fused(DENSE[question], list(keyword))[:TOP_K]]
        assert (
            all_found(GOLD[question], dense_first),
            all_found(GOLD[question], hybrid_first),
        ) == (
            0,
            1,
        )


@pytest.mark.parametrize("question", GOLD)
def test_the_gold_articles_are_those_of_the_table(question):
    assert question_rows()[question]["article_ids"] == GOLD[question]

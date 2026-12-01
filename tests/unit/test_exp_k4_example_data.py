"""The example data of spec 4 under tests/data/configs/ is what the documents say it is (task
T006 of specs/004-exp-more-passages/tasks.md).

Covers, for the three configs of task T005:

- spec.md, "Acceptance Checks", the table of configs, and data-model.md, "Example data for
  the checks": `harness-k4.json` is `harness.json` with `name` `harness-k4` and
  `retrieval.top_k` 4; `harness-k4-two-changes.json` is `harness.json` with `name`
  `harness-k4-two-changes`, `retrieval.top_k` 4 and `generation.max_output_tokens` 200;
  `harness-budget-k4.json` is `harness-budget.json` with `name` `harness-budget-k4` and
  `retrieval.top_k` 4; each differs from its source in the fields of its row and in no other,
  and is written as spec 3's contracts/records.md writes a config (two spaces, a final line
  feed, the keys in the order of the source);
- spec.md, "Acceptance Checks", the table of the eight questions at k = 4, and SC-001: by
  cosine similarity on the vectors of `tests/data/stand-in/embedding.json`, with passages of
  equal similarity ordered by article id (spec 3, FR-003), the list of each question at k = 4
  is its three nearest passages of spec 3's table followed by the passage with the lowest
  article id among the other three; `hxa-002` gains `hx-002`, nothing is lost, `hxa-005` is
  left out; so the comparison of a run with k = 3 and a run with k = 4 gives 7 compared,
  1 left out, 1 gained and 0 lost (AC-002);
- AC-003: the two parameters in which `harness-k4-two-changes` differs from `harness.json`,
  in sorted order, are `generation.max_output_tokens` and `retrieval.top_k`; AC-004: `harness`
  differs from itself in none; AC-006: `harness-budget-k4` differs from `harness-budget` in
  `retrieval.top_k` alone, so that an incomplete baseline is the only reason of its refusal.

These tests read the files themselves and use no code of the package, so they pass before any
implementation of spec 4 exists: they test data. The documents named are in
specs/004-exp-more-passages/ unless another spec is named.
"""

import json
import math
from pathlib import Path

import pytest

DATA = Path(__file__).resolve().parents[1] / "data"
HARNESS = DATA / "harness"
CONFIGS = DATA / "configs"
STAND_IN = DATA / "stand-in"
SETS = DATA / "sets"


def read_json(file: Path):
    return json.loads(file.read_text(encoding="utf-8"))


def read_rows(file: Path) -> list[dict]:
    return [json.loads(line) for line in file.read_text(encoding="utf-8").split("\n") if line]


def canonical(document) -> bytes:
    """Spec 3's contracts/records.md, "Pipeline config": an indentation of two spaces and a
    line feed at the end."""
    return (json.dumps(document, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def leaves(document: dict, path: str = "") -> dict[str, object]:
    """Every leaf of a config under its dotted path; a list is a leaf (spec 2: a parameter is
    one leaf of the config, named by its dotted path)."""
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
    only one of them has. JSON values are compared as JSON: 4 is not 4.0 and not "4"."""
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
# The three configs (T005)
# =============================================================================================

# spec.md, "Acceptance Checks", the table of configs: file -> (source, the changed fields).
CONFIG_ROWS = {
    "harness-k4": ("harness", {"name": "harness-k4", "retrieval.top_k": 4}),
    "harness-k4-two-changes": (
        "harness",
        {
            "name": "harness-k4-two-changes",
            "retrieval.top_k": 4,
            "generation.max_output_tokens": 200,
        },
    ),
    "harness-budget-k4": ("harness-budget", {"name": "harness-budget-k4", "retrieval.top_k": 4}),
}
# The configs of spec 3 (specs/003-end-to-end-skeleton/tasks.md, T008).
CONFIGS_OF_SPEC_3 = (
    "harness",
    "harness-budget",
    "harness-no-index",
    "harness-other-embedding",
    "example-provider",
)
# The configs of spec 5 (specs/005-exp-title-in-passage/tasks.md, T005);
# tests/unit/test_titled_example_data.py tests their content.
CONFIGS_OF_SPEC_5 = ("titled-a", "titled-b")
# The configs that spec 006 adds (specs/006-exp-hybrid-search/spec.md, "Acceptance Checks",
# the table of configs); tests/unit/test_hybrid_example_data.py tests their content.
CONFIGS_OF_SPEC_6 = (
    "harness-hybrid",
    "harness-method-dense",
    "harness-method-unknown",
)


# The configs that spec 7 adds to the same directory (specs/007-exp-reranker/spec.md,
# "Acceptance Checks", "The example data"); tests/unit/test_rerank_example_data.py tests
# their content.
CONFIGS_OF_SPEC_7 = (
    "harness-rerank",
    "harness-rerank-k4",
    "harness-rerank-unknown",
    "harness-rerank-n2",
)
# The configs that spec 8 adds to the same directory (specs/008-exp-combination/spec.md,
# "Acceptance Checks", "The example data"); tests/unit/test_combination_example_data.py tests
# their content.
CONFIGS_OF_SPEC_8 = (
    "harness-titled",
    "harness-combination",
    "harness-combination-unmeasured",
    "harness-hybrid-rerank-n2",
)


def test_the_configs_directory_holds_the_configs_of_spec_3_and_the_three_of_spec_4():
    """tasks.md, T005: three files more in `tests/data/configs/`, and nothing else changes
    there but the configs of specs 5, 6, 7 and 8."""
    names = sorted(entry.name for entry in CONFIGS.iterdir())
    assert names == sorted(
        f"{name}.json"
        for name in (
            *CONFIGS_OF_SPEC_3,
            *CONFIG_ROWS,
            *CONFIGS_OF_SPEC_5,
            *CONFIGS_OF_SPEC_6,
            *CONFIGS_OF_SPEC_7,
            *CONFIGS_OF_SPEC_8,
        )
    )


@pytest.mark.parametrize("name", CONFIG_ROWS)
def test_a_config_of_spec_4_is_written_as_a_config_is_written(name):
    """Spec 3's contracts/records.md, "Pipeline config": one JSON document, two spaces, a
    line feed at the end; UTF-8, no carriage return."""
    data = (CONFIGS / f"{name}.json").read_bytes()
    assert b"\r" not in data
    assert data == canonical(json.loads(data.decode("utf-8")))


@pytest.mark.parametrize("name", CONFIG_ROWS)
def test_a_config_of_spec_4_differs_from_its_source_in_the_fields_of_its_row_only(name):
    """spec.md, "Acceptance Checks", the table of configs; data-model.md, "Example data for
    the checks": the changed fields with their values, and no other difference."""
    source, changes = CONFIG_ROWS[name]
    config, original = read_json(CONFIGS / f"{name}.json"), read_json(CONFIGS / f"{source}.json")
    found = differing(original, config)
    assert sorted(found) == sorted(changes), (
        f"{name}.json differs from {source}.json in {sorted(found)}; the table names "
        f"{sorted(changes)}"
    )
    for path, value in changes.items():
        assert found[path][1] == value and type(found[path][1]) is type(value), (
            f"{name}.json: {path} is {value!r}; got {found[path][1]!r}"
        )


@pytest.mark.parametrize("name", CONFIG_ROWS)
def test_a_config_of_spec_4_keeps_the_order_of_its_source(name):
    """Spec 3's contracts/records.md, "Pipeline config": the keys in the order of
    `baseline-001`, which the source already has; a run copies them into `run.json` in that
    order."""
    source, _ = CONFIG_ROWS[name]
    config, original = read_json(CONFIGS / f"{name}.json"), read_json(CONFIGS / f"{source}.json")
    assert list(config) == list(original)
    for key, value in original.items():
        if isinstance(value, dict):
            assert list(config[key]) == list(value), key


def parameters_between(first: str, second: str) -> list[str]:
    """The parameters in which two configs differ, without `name`, which stands outside
    `config` of a run record (spec 3's contracts/records.md, "`run.json`"), sorted."""
    return [
        path
        for path in differing(
            read_json(CONFIGS / f"{first}.json"), read_json(CONFIGS / f"{second}.json")
        )
        if path != "name"
    ]


def test_the_parameters_of_each_refusal_and_acceptance_of_the_checks():
    """AC-001: `harness-k4` differs from `harness` in `retrieval.top_k` only, from 3 to 4.
    AC-003: `harness-k4-two-changes` in `generation.max_output_tokens` and `retrieval.top_k`,
    in this order. AC-004: `harness` differs from itself in none. AC-006: `harness-budget-k4`
    differs from `harness-budget` in `retrieval.top_k` only."""
    assert parameters_between("harness", "harness-k4") == ["retrieval.top_k"]
    assert parameters_between("harness", "harness-k4-two-changes") == [
        "generation.max_output_tokens",
        "retrieval.top_k",
    ]
    assert parameters_between("harness", "harness") == []
    assert parameters_between("harness-budget", "harness-budget-k4") == ["retrieval.top_k"]
    assert read_json(CONFIGS / "harness.json")["retrieval"]["top_k"] == 3
    assert read_json(CONFIGS / "harness-budget.json")["retrieval"]["top_k"] == 3


# =============================================================================================
# The lists at k = 4 (spec.md, "Acceptance Checks", the table of the eight questions)
# =============================================================================================

# The table of the spec: question -> (gold articles, list at k = 3, fourth passage at k = 4);
# None where the embedding fails.
TABLE = {
    "hxa-001": (["hx-001"], ["hx-001", "hx-002", "hx-003"], "hx-004"),
    "hxa-002": (["hx-002"], ["hx-003", "hx-001", "hx-004"], "hx-002"),
    "hxa-003": (["hx-001", "hx-003"], ["hx-001", "hx-004", "hx-003"], "hx-002"),
    "hxa-004": (["hx-002", "hx-003", "hx-004"], ["hx-002", "hx-003", "hx-005"], "hx-001"),
    "hxa-005": (["hx-005"], None, None),
    "hxb-001": (["hx-004", "hx-005"], ["hx-004", "hx-005", "hx-001"], "hx-002"),
    "hxb-002": (["hx-006"], ["hx-003", "hx-002", "hx-001"], "hx-004"),
    "hxb-003": (["hx-001", "hx-006"], ["hx-006", "hx-001", "hx-002"], "hx-003"),
}
# The same table, the last column: `all_found` at k = 3 and at k = 4.
ALL_FOUND = {
    "hxa-001": (1, 1),
    "hxa-002": (0, 1),
    "hxa-003": (1, 1),
    "hxa-004": (0, 0),
    "hxa-005": None,
    "hxb-001": (1, 1),
    "hxb-002": (0, 0),
    "hxb-003": (1, 1),
}


def cosine(first, second) -> float:
    dot = sum(a * b for a, b in zip(first, second, strict=True))
    return dot / (math.sqrt(sum(a * a for a in first)) * math.sqrt(sum(b * b for b in second)))


def passages() -> list[tuple[str, list]]:
    """The six passages of the index `harness`: article id and vector. Every article of the
    harness is one passage, and the first six texts of the stand-in file are those passages
    in the order of the corpus (tests/unit/test_skeleton_example_data.py shows both)."""
    texts = read_json(STAND_IN / "embedding.json")["texts"][:6]
    articles = read_rows(HARNESS / "hx.jsonl")
    return [
        (article["id"], entry["vector"]) for article, entry in zip(articles, texts, strict=True)
    ]


def question_rows() -> dict[str, dict]:
    """Question identifier -> row, for the questions of the example set `harness`."""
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
    """The vector that the stand-in gives for the question, or None where it fails."""
    text = question_rows()[question]["question"]
    (entry,) = [
        entry for entry in read_json(STAND_IN / "embedding.json")["texts"] if entry["text"] == text
    ]
    return entry.get("vector")


def nearest(vector, top_k: int) -> list[tuple[str, float]]:
    """The `top_k` most similar passages, most similar first; of equal similarity the lower
    article id first (spec 3, FR-003)."""
    scored = [(article, cosine(vector, of_passage)) for article, of_passage in passages()]
    return sorted(scored, key=lambda item: (-item[1], item[0]))[:top_k]


def all_found(gold: list[str], found: list[str]) -> int:
    """Spec 2's definition: 1 when every gold article is in the list."""
    return int(all(article in found for article in gold))


def test_the_example_set_holds_the_eight_questions_of_the_table():
    assert list(question_rows()) == list(TABLE)


@pytest.mark.parametrize("question", TABLE)
def test_the_gold_articles_of_a_question_are_those_of_the_table(question):
    assert question_rows()[question]["article_ids"] == TABLE[question][0]


@pytest.mark.parametrize("question", TABLE)
def test_the_list_of_a_question_at_k_3_and_at_k_4_is_that_of_the_table(question):
    """spec.md: "at k = 4 each question's list is its three nearest passages of spec 3's
    table followed by the passage with the lowest article id among the other three"."""
    _, at_three, fourth = TABLE[question]
    vector = vector_of(question)
    if at_three is None:
        assert vector is None, f"{question}: the embedding fails, so the question has no list"
        return
    assert [article for article, _ in nearest(vector, 3)] == at_three
    assert [article for article, _ in nearest(vector, 4)] == [*at_three, fourth]


@pytest.mark.parametrize("question", [question for question, row in TABLE.items() if row[1]])
def test_the_fourth_fifth_and_sixth_passages_have_the_similarity_0(question):
    """spec.md: every question vector has three numbers above 0, so the fourth passage of a
    question has the similarity 0, as do the fifth and the sixth; the fourth is the one of
    the lowest article id among them."""
    vector = vector_of(question)
    assert sum(1 for number in vector if number > 0) == 3
    ranked = nearest(vector, 6)
    assert all(similarity > 0 for _, similarity in ranked[:3])
    assert all(similarity == 0 for _, similarity in ranked[3:])
    assert ranked[3][0] == min(article for article, _ in ranked[3:])


@pytest.mark.parametrize("question", TABLE)
def test_all_found_of_a_question_at_k_3_and_at_k_4_is_that_of_the_table(question):
    gold, at_three, _ = TABLE[question]
    vector = vector_of(question)
    if vector is None:
        assert ALL_FOUND[question] is None
        return
    found = tuple(all_found(gold, [article for article, _ in nearest(vector, k)]) for k in (3, 4))
    assert found == ALL_FOUND[question]


def test_the_comparison_of_k_3_with_k_4_gives_7_compared_1_left_out_1_gained_0_lost():
    """SC-001 and AC-002: computed here from the vectors, by spec 2's pairwise comparison on
    `all_found` of the generation list: a question without a list in either run is left out;
    gained goes from 0 to 1, lost from 1 to 0."""
    compared, left_out, gained, lost = [], [], [], []
    for question, (gold, _, _) in TABLE.items():
        vector = vector_of(question)
        if vector is None:
            left_out.append(question)
            continue
        compared.append(question)
        before, after = (
            all_found(gold, [article for article, _ in nearest(vector, k)]) for k in (3, 4)
        )
        if (before, after) == (0, 1):
            gained.append(question)
        if (before, after) == (1, 0):
            lost.append(question)
    assert (len(compared), left_out, gained, lost) == (7, ["hxa-005"], ["hxa-002"], [])


def test_hxa_002_gains_hx_002_as_its_fourth_passage():
    """AC-001: in `results.jsonl` of the run with k = 4 the generation list of `hxa-002` is
    `hx-003`, `hx-001`, `hx-004`, `hx-002`."""
    vector = vector_of("hxa-002")
    assert [article for article, _ in nearest(vector, 4)] == [
        "hx-003",
        "hx-001",
        "hx-004",
        "hx-002",
    ]

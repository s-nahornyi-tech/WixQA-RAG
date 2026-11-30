"""The example data of spec 7 under tests/data/ is what the documents say it is (task T010 of
specs/007-exp-reranker/tasks.md).

Covers, for the files of task T009:

- spec.md, "Acceptance Checks", "The example data", the table of files, and data-model.md,
  "Example data for the checks": `harness-rerank.json` is `harness.json` with `name`
  `harness-rerank` and `reranking.enabled` `stand-in-rerank-n6`; `harness-rerank-k4.json` is
  `harness-rerank.json` with `name` `harness-rerank-k4` and `retrieval.top_k` 4;
  `harness-rerank-unknown.json` is `harness.json` with `name` `harness-rerank-unknown` and
  `reranking.enabled` `no-such-recipe`; `harness-rerank-n2.json` is `harness.json` with
  `name` `harness-rerank-n2` and `reranking.enabled` `stand-in-rerank-n2`; each differs from
  its source in the fields of its row and in no other, and is written as spec 3's
  contracts/records.md writes a config;
- data-model.md, "The stand-in reranker": `tests/data/stand-in/rerank.json` has the two
  recipes `stand-in-rerank-n6` (6 candidates) and `stand-in-rerank-n2` (2 candidates), and
  the scores of `hxa-001` (3, 6, 5, 4, 2, 1) and `hxa-002` (5, 6, 4, 3, 2, 1) for `hx-001` to
  `hx-006`, each question named by its text in `tests/data/harness/`;
- spec.md, "Acceptance Checks", the table of the eight questions, SC-001, AC-001 and AC-002:
  from the stand-in vectors (cosine similarity, equal similarities by article id; spec 3,
  FR-003) and the stand-in scores (score descending, the earlier candidate first; every pair
  that the file does not name gets 6 minus its position in the retrieved list, counted from
  0), the retrieved list of six and the generation list of three of each question are those
  of the table; the entry of `hxa-001` has the positions 2, 3, 4; `all_found` is 7 of 7 on
  the retrieved list and 4 of 7 on the generation list in both runs; `hxa-002` is gained,
  `hxa-001` lost, `hxa-005` left out;
- AC-004: `stand-in-rerank-n2` has fewer candidates than k = 3 of `harness.json`; the
  parameters in which `harness-rerank-k4` differs from `harness` are `reranking.enabled` and
  `retrieval.top_k`; `harness-rerank` differs from `harness` in `reranking.enabled` alone,
  from `false` to `"stand-in-rerank-n6"` (AC-001's `changed parameter:` line).

These tests read the files themselves and use no code of the package, so they pass before any
implementation of spec 7 exists: they test data. The documents named are in
specs/007-exp-reranker/ unless another spec is named.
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
RERANK_FILE = STAND_IN / "rerank.json"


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
    only one of them has. JSON values are compared as JSON: false is not 0 and not "false"."""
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
# The four configs (T009)
# =============================================================================================

# spec.md, "The example data", the table of files: file -> (source, the changed fields).
CONFIG_ROWS = {
    "harness-rerank": (
        "harness",
        {"name": "harness-rerank", "reranking.enabled": "stand-in-rerank-n6"},
    ),
    "harness-rerank-k4": (
        "harness-rerank",
        {"name": "harness-rerank-k4", "retrieval.top_k": 4},
    ),
    "harness-rerank-unknown": (
        "harness",
        {"name": "harness-rerank-unknown", "reranking.enabled": "no-such-recipe"},
    ),
    "harness-rerank-n2": (
        "harness",
        {"name": "harness-rerank-n2", "reranking.enabled": "stand-in-rerank-n2"},
    ),
}


@pytest.mark.parametrize("name", CONFIG_ROWS)
def test_a_config_of_spec_7_is_written_as_a_config_is_written(name):
    """Spec 3's contracts/records.md, "Pipeline config": one JSON document, two spaces, a
    line feed at the end; UTF-8, no carriage return."""
    data = (CONFIGS / f"{name}.json").read_bytes()
    assert b"\r" not in data
    assert data == canonical(json.loads(data.decode("utf-8")))


@pytest.mark.parametrize("name", CONFIG_ROWS)
def test_a_config_of_spec_7_differs_from_its_source_in_the_fields_of_its_row_only(name):
    """spec.md, the table of files; data-model.md, "Example data for the checks": the changed
    fields with their values, and no other difference."""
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
def test_a_config_of_spec_7_keeps_the_order_of_its_source(name):
    """Spec 3's contracts/records.md, "Pipeline config": the keys in the order of the
    source; a run copies them into `run.json` in that order."""
    source, _ = CONFIG_ROWS[name]
    config, original = read_json(CONFIGS / f"{name}.json"), read_json(CONFIGS / f"{source}.json")
    assert list(config) == list(original)
    for key, value in original.items():
        if isinstance(value, dict):
            assert list(config[key]) == list(value), key


def parameters_between(first: str, second: str) -> dict[str, tuple[object, object]]:
    """The parameters in which two configs differ, without `name`, which stands outside
    `config` of a run record (spec 3's contracts/records.md, "`run.json`")."""
    return {
        path: values
        for path, values in differing(
            read_json(CONFIGS / f"{first}.json"), read_json(CONFIGS / f"{second}.json")
        ).items()
        if path != "name"
    }


def test_the_parameters_of_the_runs_and_refusals_of_the_checks():
    """AC-001: `harness-rerank` differs from `harness` in `reranking.enabled` alone, from
    `false` to `"stand-in-rerank-n6"`, as the line `changed parameter: reranking.enabled,
    false -> "stand-in-rerank-n6"` writes it. AC-004: `harness-rerank-k4` differs from
    `harness` in `reranking.enabled` and `retrieval.top_k`, in this order; k is 3 in
    `harness.json` and 4 in `harness-rerank-k4.json`."""
    assert parameters_between("harness", "harness-rerank") == {
        "reranking.enabled": (False, "stand-in-rerank-n6")
    }
    assert json.dumps(False) + " -> " + json.dumps("stand-in-rerank-n6") == (
        'false -> "stand-in-rerank-n6"'
    )
    assert list(parameters_between("harness", "harness-rerank-k4")) == [
        "reranking.enabled",
        "retrieval.top_k",
    ]
    assert read_json(CONFIGS / "harness.json")["retrieval"]["top_k"] == 3
    assert read_json(CONFIGS / "harness-rerank-k4.json")["retrieval"]["top_k"] == 4


def test_a_recipe_name_of_the_configs_has_the_form_of_the_setting():
    """data-model.md, "The setting `reranking.enabled`": a string is the name of a recipe,
    lower-case letters, digits and single hyphens."""
    import re

    for name in CONFIG_ROWS:
        value = read_json(CONFIGS / f"{name}.json")["reranking"]["enabled"]
        assert isinstance(value, str)
        assert re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", value), value


# =============================================================================================
# The stand-in reranker (T009)
# =============================================================================================

# data-model.md, "The stand-in reranker": the scores of `hx-001` to `hx-006`.
SCORES = {
    "hxa-001": [3, 6, 5, 4, 2, 1],
    "hxa-002": [5, 6, 4, 3, 2, 1],
}
ARTICLES = [f"hx-00{number}" for number in range(1, 7)]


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


def test_the_stand_in_file_is_written_with_two_spaces_and_a_final_line_feed():
    """The form of the other stand-in files: one JSON document, UTF-8, LF line endings, two
    spaces, a final line feed."""
    data = RERANK_FILE.read_bytes()
    assert b"\r" not in data
    assert data == canonical(json.loads(data.decode("utf-8")))


def test_the_stand_in_file_has_the_two_recipes_of_the_data_model():
    """data-model.md, "The stand-in reranker": `recipes`, in this order, with their names and
    their numbers of candidates, as whole numbers; no other field."""
    document = read_json(RERANK_FILE)
    assert list(document) == ["recipes", "questions"]
    assert document["recipes"] == [
        {"name": "stand-in-rerank-n6", "candidates": 6},
        {"name": "stand-in-rerank-n2", "candidates": 2},
    ]
    for recipe in document["recipes"]:
        assert type(recipe["candidates"]) is int


def test_the_stand_in_file_names_hxa_001_and_hxa_002_by_their_texts_with_their_scores():
    """data-model.md: "The texts are those of `hxa-001` and `hxa-002` in
    `tests/data/harness/`"; spec.md: "The stand-in reranker gives `hxa-001` the scores 3, 6,
    5, 4, 2, 1 for `hx-001` to `hx-006`, and `hxa-002` the scores 5, 6, 4, 3, 2, 1"."""
    rows = question_rows()
    document = read_json(RERANK_FILE)
    assert [entry["question"] for entry in document["questions"]] == [
        rows["hxa-001"]["question"],
        rows["hxa-002"]["question"],
    ]
    for entry, question in zip(document["questions"], ("hxa-001", "hxa-002"), strict=True):
        assert list(entry) == ["question", "scores"]
        assert list(entry["scores"]) == ARTICLES, "the article ids in the order hx-001 to hx-006"
        assert list(entry["scores"].values()) == SCORES[question]
        assert all(type(score) is int for score in entry["scores"].values())


def test_the_article_ids_of_the_stand_in_file_are_those_of_the_corpus():
    corpus = [row["id"] for row in read_rows(HARNESS / "hx.jsonl")]
    assert corpus == ARTICLES
    for entry in read_json(RERANK_FILE)["questions"]:
        assert set(entry["scores"]) <= set(corpus)


def test_the_recipe_of_two_candidates_has_fewer_candidates_than_k_of_harness():
    """AC-004: `harness-rerank-n2` names a recipe whose 2 candidates are fewer than k = 3
    (data-model.md, "The recipe record", rule 3); `harness-rerank-k4` keeps k = 4 within the
    6 candidates of `stand-in-rerank-n6`, so step 4b holds for it and step 10a refuses it."""
    recipes = {recipe["name"]: recipe for recipe in read_json(RERANK_FILE)["recipes"]}
    of_n2 = read_json(CONFIGS / "harness-rerank-n2.json")
    assert recipes[of_n2["reranking"]["enabled"]]["candidates"] < of_n2["retrieval"]["top_k"]
    of_k4 = read_json(CONFIGS / "harness-rerank-k4.json")
    assert of_k4["retrieval"]["top_k"] <= recipes[of_k4["reranking"]["enabled"]]["candidates"]
    of_unknown = read_json(CONFIGS / "harness-rerank-unknown.json")
    assert of_unknown["reranking"]["enabled"] not in recipes


# =============================================================================================
# The lists of the table (spec.md, "Acceptance Checks", the table of the eight questions)
# =============================================================================================

# The table of the spec: question -> (gold, retrieved list of 6, generation list without a
# reranker, generation list with `stand-in-rerank-n6`); None where the embedding fails.
TABLE = {
    "hxa-001": (
        ["hx-001"],
        ["hx-001", "hx-002", "hx-003", "hx-004", "hx-005", "hx-006"],
        ["hx-001", "hx-002", "hx-003"],
        ["hx-002", "hx-003", "hx-004"],
    ),
    "hxa-002": (
        ["hx-002"],
        ["hx-003", "hx-001", "hx-004", "hx-002", "hx-005", "hx-006"],
        ["hx-003", "hx-001", "hx-004"],
        ["hx-002", "hx-001", "hx-003"],
    ),
    "hxa-003": (
        ["hx-001", "hx-003"],
        ["hx-001", "hx-004", "hx-003", "hx-002", "hx-005", "hx-006"],
        ["hx-001", "hx-004", "hx-003"],
        ["hx-001", "hx-004", "hx-003"],
    ),
    "hxa-004": (
        ["hx-002", "hx-003", "hx-004"],
        ["hx-002", "hx-003", "hx-005", "hx-001", "hx-004", "hx-006"],
        ["hx-002", "hx-003", "hx-005"],
        ["hx-002", "hx-003", "hx-005"],
    ),
    "hxa-005": (["hx-005"], None, None, None),
    "hxb-001": (
        ["hx-004", "hx-005"],
        ["hx-004", "hx-005", "hx-001", "hx-002", "hx-003", "hx-006"],
        ["hx-004", "hx-005", "hx-001"],
        ["hx-004", "hx-005", "hx-001"],
    ),
    "hxb-002": (
        ["hx-006"],
        ["hx-003", "hx-002", "hx-001", "hx-004", "hx-005", "hx-006"],
        ["hx-003", "hx-002", "hx-001"],
        ["hx-003", "hx-002", "hx-001"],
    ),
    "hxb-003": (
        ["hx-001", "hx-006"],
        ["hx-006", "hx-001", "hx-002", "hx-003", "hx-004", "hx-005"],
        ["hx-006", "hx-001", "hx-002"],
        ["hx-006", "hx-001", "hx-002"],
    ),
}
# The last column of the table: `all_found` on the generation list, baseline -> experiment.
ALL_FOUND = {
    "hxa-001": (1, 0),
    "hxa-002": (0, 1),
    "hxa-003": (1, 1),
    "hxa-004": (0, 0),
    "hxa-005": None,
    "hxb-001": (1, 1),
    "hxb-002": (0, 0),
    "hxb-003": (1, 1),
}
TOP_K, CANDIDATES = 3, 6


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


def vector_of(question: str) -> list | None:
    text = question_rows()[question]["question"]
    (entry,) = [
        entry for entry in read_json(STAND_IN / "embedding.json")["texts"] if entry["text"] == text
    ]
    return entry.get("vector")


def retrieved(vector, candidates: int = CANDIDATES) -> list[tuple[str, float]]:
    """The search of the baseline: the most similar passages first; of equal similarity the
    lower article id first (spec 3, FR-003)."""
    scored = [(article, cosine(vector, of_passage)) for article, of_passage in passages()]
    return sorted(scored, key=lambda item: (-item[1], item[0]))[:candidates]


def stand_in_scores(question: str, retrieved_list: list[str]) -> list[float]:
    """data-model.md, "The stand-in reranker": the score of each candidate, by the question's
    text and the candidate's article id; a pair that the file does not name gets 6 minus the
    candidate's position in the retrieved list, counted from 0."""
    text = question_rows()[question]["question"]
    named = {entry["question"]: entry["scores"] for entry in read_json(RERANK_FILE)["questions"]}
    scores = named.get(text, {})
    return [
        scores[article] if article in scores else 6 - position
        for position, article in enumerate(retrieved_list)
    ]


def reranked(scores: list[float]) -> list[int]:
    """FR-003 and data-model.md, "Difference 21": the positions of the retrieved list in the
    order by score descending and retrieved position ascending."""
    return sorted(range(len(scores)), key=lambda position: (-scores[position], position))


def all_found(gold: list[str], found: list[str]) -> int:
    """Spec 2's definition: 1 when every gold article is in the list."""
    return int(all(article in found for article in gold))


def test_the_example_set_holds_the_eight_questions_of_the_table():
    assert list(question_rows()) == list(TABLE)


@pytest.mark.parametrize("question", TABLE)
def test_the_gold_articles_of_a_question_are_those_of_the_table(question):
    assert question_rows()[question]["article_ids"] == TABLE[question][0]


@pytest.mark.parametrize("question", TABLE)
def test_the_retrieved_list_of_six_is_that_of_the_table(question):
    """spec.md: "The example index holds six passages, one per article. Every question vector
    has three numbers above 0, so the fourth to sixth passages have the similarity 0 and come
    in the order of their article ids"."""
    _, of_six, _, _ = TABLE[question]
    vector = vector_of(question)
    if of_six is None:
        assert vector is None, f"{question}: the embedding fails, so the question has no list"
        return
    found = retrieved(vector)
    assert [article for article, _ in found] == of_six
    assert all(similarity > 0 for _, similarity in found[:3])
    assert all(similarity == 0 for _, similarity in found[3:])
    assert [article for article, _ in found[3:]] == sorted(article for article, _ in found[3:])


@pytest.mark.parametrize("question", TABLE)
def test_the_generation_list_without_a_reranker_is_the_first_three_of_the_search(question):
    _, of_six, without, _ = TABLE[question]
    vector = vector_of(question)
    if of_six is None:
        assert vector is None and without is None
        return
    assert [article for article, _ in retrieved(vector, TOP_K)] == without
    assert without == of_six[:TOP_K]


@pytest.mark.parametrize("question", TABLE)
def test_the_generation_list_with_the_stand_in_recipe_is_that_of_the_table(question):
    """spec.md, the column "Generation list with `stand-in-rerank-n6`": the first 3 of the
    order of the stand-in scores, equal scores in the order of the retrieved list."""
    _, of_six, _, with_reranker = TABLE[question]
    vector = vector_of(question)
    if of_six is None:
        assert vector is None and with_reranker is None
        return
    found = [article for article, _ in retrieved(vector)]
    order = reranked(stand_in_scores(question, found))
    assert [found[position] for position in order[:TOP_K]] == with_reranker


def test_the_scores_and_positions_of_hxa_001_are_those_of_ac_001():
    """AC-001: "the entry of `hxa-001` records the scores 3, 6, 5, 4, 2, 1 for its candidates
    `hx-001` to `hx-006` and, for its generation list, the positions 2, 3, 4 in the retrieved
    list, counted from 1"."""
    found = [article for article, _ in retrieved(vector_of("hxa-001"))]
    assert found == ARTICLES
    scores = stand_in_scores("hxa-001", found)
    assert scores == [3, 6, 5, 4, 2, 1]
    assert [position + 1 for position in reranked(scores)[:TOP_K]] == [2, 3, 4]


def test_the_positions_of_hxa_002_and_of_a_question_the_file_does_not_name():
    """The order of `hxa-002`: `hx-002` (4th), `hx-001` (2nd), `hx-003` (1st); a question the
    file does not name keeps the order of the search: positions 1, 2, 3."""
    found = [article for article, _ in retrieved(vector_of("hxa-002"))]
    assert [position + 1 for position in reranked(stand_in_scores("hxa-002", found))[:3]] == [
        4,
        2,
        1,
    ]
    for question in ("hxa-003", "hxa-004", "hxb-001", "hxb-002", "hxb-003"):
        found = [article for article, _ in retrieved(vector_of(question))]
        scores = stand_in_scores(question, found)
        assert scores == [6, 5, 4, 3, 2, 1]
        assert reranked(scores) == list(range(6))


@pytest.mark.parametrize("question", TABLE)
def test_all_found_of_a_question_in_both_runs_is_that_of_the_table(question):
    gold, of_six, without, with_reranker = TABLE[question]
    if of_six is None:
        assert ALL_FOUND[question] is None
        return
    assert (all_found(gold, without), all_found(gold, with_reranker)) == ALL_FOUND[question]


def test_all_found_is_7_of_7_on_the_retrieved_list_and_4_of_7_on_the_generation_lists():
    """spec.md: "On the retrieved list of six, every gold article of every question with a
    list is found: `all_found` 7 of 7. On the generation list, 4 of 7 in both runs." (AC-002:
    the report gives 7 of 7 and 4 of 7.)"""
    with_lists = [question for question, row in TABLE.items() if row[1] is not None]
    assert len(with_lists) == 7
    assert sum(all_found(TABLE[question][0], TABLE[question][1]) for question in with_lists) == 7
    for column in (2, 3):
        assert (
            sum(all_found(TABLE[question][0], TABLE[question][column]) for question in with_lists)
            == 4
        )


def test_the_comparison_gives_7_compared_1_left_out_1_gained_1_lost():
    """SC-001 and AC-002: computed here from the vectors and the stand-in scores, by spec 2's
    pairwise comparison on `all_found` of the generation list: a question without a list in
    either run is left out; gained goes from 0 to 1, lost from 1 to 0."""
    compared, left_out, gained, lost = [], [], [], []
    for question, (gold, _, _, _) in TABLE.items():
        vector = vector_of(question)
        if vector is None:
            left_out.append(question)
            continue
        compared.append(question)
        found = [article for article, _ in retrieved(vector)]
        order = reranked(stand_in_scores(question, found))
        before = all_found(gold, found[:TOP_K])
        after = all_found(gold, [found[position] for position in order[:TOP_K]])
        if (before, after) == (0, 1):
            gained.append(question)
        if (before, after) == (1, 0):
            lost.append(question)
    assert (len(compared), left_out, gained, lost) == (7, ["hxa-005"], ["hxa-002"], ["hxa-001"])


def test_the_edited_generation_list_of_ac_003_is_not_the_first_three_of_the_reranked_order():
    """AC-003: the copy in which the generation list of `hxa-002` is `hx-003`, `hx-001`,
    `hx-004` (the first three of the search) is not the first 3 of its reranked order."""
    found = [article for article, _ in retrieved(vector_of("hxa-002"))]
    order = reranked(stand_in_scores("hxa-002", found))
    first_three = [found[position] for position in order[:TOP_K]]
    assert ["hx-003", "hx-001", "hx-004"] != first_three
    assert first_three == ["hx-002", "hx-001", "hx-003"]

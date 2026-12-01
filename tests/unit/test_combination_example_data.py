"""The example data of spec 8 under tests/data/ is what the documents say it is (task T007 of
specs/008-exp-combination/tasks.md).

Covers, for the files of task T006:

- spec.md, "Acceptance Checks", "The example data", the table of files, and data-model.md,
  "Example data for the checks": `harness-titled.json` is `harness.json` with `name` and
  `index` `harness-titled`; `harness-combination.json` is `harness.json` with `name`
  `harness-combination`, `index` `harness-titled`, k = 4, `retrieval.method`
  `hybrid-rrf-v1` after `top_k`, and `reranking.enabled` `stand-in-rerank-n6`;
  `harness-combination-unmeasured.json` is `harness-combination.json` with its own `name` and
  `generation.max_output_tokens` 200; `harness-hybrid-rerank-n2.json` is `harness-hybrid.json`
  with its own `name`, k = 2 and `reranking.enabled` `stand-in-rerank-n2`; each differs from
  its base in the fields of its row and in no other, keeps the key order of its base, and is
  written as spec 3's contracts/records.md writes a config (UTF-8, LF, two spaces, one final
  line feed);
- AC-001 and data-model.md, "The combination config" for the example: the leaves of
  `harness-combination.json` differ from those of `harness.json` in exactly `index`,
  `reranking.enabled`, `retrieval.method` and `retrieval.top_k`, and each value equals that of
  the config whose run measures it alone: `harness-titled.json`, `harness-rerank.json`,
  `harness-hybrid.json` and `harness-k4.json`; each of those four differs from `harness.json`
  in its one parameter only, so that each of their runs is an experiment run on the run of
  `harness.json`; `harness-combination-unmeasured.json` differs from `harness.json` in five
  parameters, the fifth `generation.max_output_tokens`, which no config of the example
  measures alone (AC-005);
- spec.md, the table of the example index: every article of `tests/data/harness/hx.jsonl`
  has fewer than 2,000 characters, so each is one passage and the index `harness-titled`
  has the passages of `harness` (research.md, section 8: 218 to 345 characters);
- spec.md, the table of the four questions fixed by hand: from the stand-in scores of
  `tests/data/stand-in/rerank.json`, the first four of the six candidates of `hxa-001` and
  `hxa-002`, ordered by score, are the generation lists of the table, whatever the order of
  the fused list, because the six candidates of the example are always the same six and the
  file scores each of them by its article; the recipe `stand-in-rerank-n2` has 2 candidates,
  so with k = 2 (`harness-hybrid-rerank-n2.json`) the reranker hands both on (AC-004).

The leaves are computed here as spec 004's `config_differences` computes them (objects
descended into, every other value a leaf, an absent leaf differing from a present one), with
no code of the package: these tests test data, and pass before any implementation of spec 8.
The documents named are in specs/008-exp-combination/ unless another spec is named.
"""

import json
from pathlib import Path

import pytest

DATA = Path(__file__).resolve().parents[1] / "data"
HARNESS = DATA / "harness"
CONFIGS = DATA / "configs"
STAND_IN = DATA / "stand-in"

# data-model.md, "Example data for the checks": each config of spec 8, its base, and the
# leaves in which it differs from its base, with their values.
ROWS = {
    "harness-titled": (
        "harness",
        {"name": "harness-titled", "index": "harness-titled"},
    ),
    "harness-combination": (
        "harness",
        {
            "name": "harness-combination",
            "index": "harness-titled",
            "retrieval.top_k": 4,
            "retrieval.method": "hybrid-rrf-v1",
            "reranking.enabled": "stand-in-rerank-n6",
        },
    ),
    "harness-combination-unmeasured": (
        "harness-combination",
        {
            "name": "harness-combination-unmeasured",
            "generation.max_output_tokens": 200,
        },
    ),
    "harness-hybrid-rerank-n2": (
        "harness-hybrid",
        {
            "name": "harness-hybrid-rerank-n2",
            "retrieval.top_k": 2,
            "reranking.enabled": "stand-in-rerank-n2",
        },
    ),
}
ABSENT = object()

# AC-001: the four parameters of the combination, in the order of their dotted paths, each
# with the config whose run measures it alone.
MEASURED_BY = {
    "index": "harness-titled",
    "reranking.enabled": "harness-rerank",
    "retrieval.method": "harness-hybrid",
    "retrieval.top_k": "harness-k4",
}

# spec.md, the table of the questions fixed by hand: the generation list of the combination
# (k = 4) of the two questions that the stand-in file scores by article.
GENERATION_LISTS = {
    "hxa-001": ["hx-002", "hx-003", "hx-004", "hx-001"],
    "hxa-002": ["hx-002", "hx-001", "hx-003", "hx-004"],
}
ARTICLES_OF_THE_EXAMPLE = ["hx-001", "hx-002", "hx-003", "hx-004", "hx-005", "hx-006"]


def read_json(file: Path):
    return json.loads(file.read_text(encoding="utf-8"))


def read_rows(file: Path) -> list[dict]:
    return [json.loads(line) for line in file.read_text(encoding="utf-8").split("\n") if line]


def config(name: str) -> dict:
    return read_json(CONFIGS / f"{name}.json")


def canonical(document) -> bytes:
    """Spec 3's contracts/records.md, "Pipeline config": two spaces, non-ASCII characters as
    they are, one line feed at the end."""
    return (json.dumps(document, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def leaves(document: dict, path: str = "") -> dict[str, object]:
    """Every leaf of a config under its dotted path: objects are descended into, every other
    value, a list included, is a leaf."""
    found: dict[str, object] = {}
    for key, value in document.items():
        dotted = f"{path}.{key}" if path else key
        if isinstance(value, dict):
            found.update(leaves(value, dotted))
        else:
            found[dotted] = value
    return found


def same(first: object, second: object) -> bool:
    """The same JSON value: `true` is not 1, and 1 is not 1.0."""
    return json.dumps(first, sort_keys=True) == json.dumps(second, sort_keys=True)


def differing(first: dict, second: dict) -> dict[str, tuple[object, object]]:
    """The leaves in which two configs differ, with their two values (ABSENT for a leaf that
    one of them lacks)."""
    one, other = leaves(first), leaves(second)
    return {
        path: (one.get(path, ABSENT), other.get(path, ABSENT))
        for path in sorted(one.keys() | other.keys())
        if path not in one or path not in other or not same(one[path], other[path])
    }


def key_paths(document: dict, path: str = "") -> list[str]:
    """Every key of a config under its dotted path, in the order of the file."""
    found = []
    for key, value in document.items():
        dotted = f"{path}.{key}" if path else key
        found.append(dotted)
        if isinstance(value, dict):
            found.extend(key_paths(value, dotted))
    return found


# =============================================================================================
# The four configs
# =============================================================================================


@pytest.mark.parametrize("name", ROWS)
def test_a_config_of_spec_8_is_written_as_a_config_is_written(name):
    """Spec 3's contracts/records.md, "Pipeline config"; tasks.md, T006: UTF-8, LF line
    endings, two spaces, one final line feed."""
    data = (CONFIGS / f"{name}.json").read_bytes()
    assert b"\r" not in data, f"{name}.json has a carriage return"
    document = json.loads(data.decode("utf-8"))
    assert data == canonical(document), f"{name}.json is not written with two spaces and an LF"
    assert document["name"] == name, "the name of a config is the name of its file"


@pytest.mark.parametrize("name", ROWS)
def test_a_config_of_spec_8_differs_from_its_base_in_the_fields_of_its_row_only(name):
    """data-model.md, "Example data for the checks": each config is its base with the
    changes of its row and nothing else."""
    base, changes = ROWS[name]
    found = differing(config(base), config(name))
    assert set(found) == set(changes), (
        f"{name}.json differs from {base}.json in {sorted(found)}; its row names {sorted(changes)}"
    )
    for path, value in changes.items():
        before, after = found[path]
        assert same(after, value), f"{name}.json: {path} is {after!r}; its row gives {value!r}"


@pytest.mark.parametrize("name", ROWS)
def test_a_config_of_spec_8_keeps_the_key_order_of_its_base(name):
    """tasks.md, T006: "the key order of their base"; data-model.md: `"top_k": 4,` followed
    by `"method": "hybrid-rrf-v1"` in `harness-combination.json`, as `harness-hybrid.json`
    places the method after `top_k`."""
    base, _ = ROWS[name]
    expected = key_paths(config(base))
    if "retrieval.method" in ROWS[name][1]:
        at = expected.index("retrieval.top_k")
        expected.insert(at + 1, "retrieval.method")
    assert key_paths(config(name)) == expected


def test_harness_combination_has_the_method_line_right_after_top_k():
    """data-model.md, "Example data for the checks": `"top_k": 4,` followed by
    `"method": "hybrid-rrf-v1"`, the bytes of the line that `harness-hybrid.json` has."""
    text = (CONFIGS / "harness-combination.json").read_text(encoding="utf-8")
    assert '    "top_k": 4,\n    "method": "hybrid-rrf-v1"\n  },' in text
    hybrid = (CONFIGS / "harness-hybrid.json").read_text(encoding="utf-8")
    assert '    "method": "hybrid-rrf-v1"\n' in hybrid


def test_harness_hybrid_rerank_n2_has_k_2_and_the_recipe_of_two_candidates():
    """data-model.md: `"top_k": 2,` and `"enabled": "stand-in-rerank-n2"`; the recipe has 2
    candidates, so k is not above N and the first two of the fused list are the candidates
    (AC-004)."""
    document = config("harness-hybrid-rerank-n2")
    assert document["retrieval"]["top_k"] == 2
    assert document["retrieval"]["method"] == "hybrid-rrf-v1"
    assert document["reranking"]["enabled"] == "stand-in-rerank-n2"
    recipes = {recipe["name"]: recipe for recipe in read_json(STAND_IN / "rerank.json")["recipes"]}
    assert recipes["stand-in-rerank-n2"]["candidates"] == 2
    assert recipes["stand-in-rerank-n6"]["candidates"] == 6


# =============================================================================================
# The combination of the example and the runs that measure its parameters
# =============================================================================================


def test_the_combination_differs_from_harness_in_exactly_the_four_parameters():
    """AC-001; data-model.md, "The combination config": the leaves of
    `harness-combination.json` differ from those of `harness.json` in exactly `index`,
    `reranking.enabled`, `retrieval.method` and `retrieval.top_k`, besides its name, which is
    not a parameter of the recorded config."""
    found = differing(config("harness"), config("harness-combination"))
    found.pop("name")
    assert list(found) == list(MEASURED_BY), (
        f"the parameters of the combination, in the order of their dotted paths; got {found}"
    )


@pytest.mark.parametrize("parameter", MEASURED_BY)
def test_each_value_of_the_combination_is_that_of_the_config_that_measures_it(parameter):
    """AC-001, the four `changed parameter:` lines: `index, "harness" -> "harness-titled"`,
    `reranking.enabled, false -> "stand-in-rerank-n6"`, `retrieval.method, null ->
    "hybrid-rrf-v1"`, `retrieval.top_k, 3 -> 4`; each value that of its experiment config."""
    measured = config(MEASURED_BY[parameter])
    value = leaves(config("harness-combination"))[parameter]
    assert same(value, leaves(measured)[parameter]), (
        f"{parameter} of harness-combination.json is {value!r}; "
        f"{MEASURED_BY[parameter]}.json has {leaves(measured)[parameter]!r}"
    )
    expected = {
        "index": ("harness", "harness-titled"),
        "reranking.enabled": (False, "stand-in-rerank-n6"),
        "retrieval.method": (ABSENT, "hybrid-rrf-v1"),
        "retrieval.top_k": (3, 4),
    }[parameter]
    assert differing(config("harness"), config("harness-combination"))[parameter] == expected


@pytest.mark.parametrize("parameter", MEASURED_BY)
def test_each_measuring_config_differs_from_harness_in_its_one_parameter(parameter):
    """AC-001 and AC-005: each of the four runs `titled`, `rerank`, `hybrid` and `k4` is an
    experiment run on the run `base` of `harness.json`, so its config differs from
    `harness.json` in its one parameter and its name only."""
    found = differing(config("harness"), config(MEASURED_BY[parameter]))
    found.pop("name")
    assert list(found) == [parameter]


def test_the_unmeasured_combination_differs_in_five_parameters_one_of_them_unmeasured():
    """AC-005: the run `unmeasured` differs from the run `base` in
    `generation.max_output_tokens`, `index`, `reranking.enabled`, `retrieval.method` and
    `retrieval.top_k`, and its limit on output tokens goes from 300 to 200; no config of the
    example changes that parameter alone."""
    found = differing(config("harness"), config("harness-combination-unmeasured"))
    found.pop("name")
    assert list(found) == ["generation.max_output_tokens", *MEASURED_BY]
    assert found["generation.max_output_tokens"] == (300, 200)
    for name in MEASURED_BY.values():
        alone = differing(config("harness"), config(name))
        assert "generation.max_output_tokens" not in alone


# =============================================================================================
# The index `harness-titled` and the generation lists fixed by hand
# =============================================================================================


def test_every_article_of_the_example_is_shorter_than_2000_characters():
    """spec.md, the table of the example data: every article of `tests/data/harness/` is
    shorter than 2,000 characters and makes one passage, and `title-line-pack-v1` changes only
    passages after the first of an article, so `harness-titled` has the passages of
    `harness`."""
    rows = read_rows(HARNESS / "hx.jsonl")
    assert [row["id"] for row in rows] == ARTICLES_OF_THE_EXAMPLE
    lengths = {row["id"]: len(row["contents"]) for row in rows}
    assert all(length < 2000 for length in lengths.values()), lengths


@pytest.mark.parametrize("question", GENERATION_LISTS)
def test_the_first_four_by_stand_in_score_are_the_generation_list_of_the_table(question):
    """spec.md, the table: the generation list of `hxa-001` is the order of its scores 3, 6,
    5, 4, 2, 1 for `hx-001` to `hx-006`, and that of `hxa-002` the order of 5, 6, 4, 3, 2, 1;
    the first four of the six candidates by score, higher first. The six candidates of every
    question of the example are its six articles, so the order of the fused list decides
    only between equal scores, of which these two questions have none."""
    texts = {
        f"{part}-{number:03d}": row["question"]
        for part in ("hxa", "hxb")
        for number, row in enumerate(read_rows(HARNESS / f"{part}.jsonl"), 1)
    }
    stand_in = read_json(STAND_IN / "rerank.json")
    (scored,) = [item for item in stand_in["questions"] if item["question"] == texts[question]]
    scores = scored["scores"]
    assert sorted(scores) == ARTICLES_OF_THE_EXAMPLE
    assert len(set(scores.values())) == 6, "no two candidates have the same score"
    order = sorted(scores, key=lambda article: -scores[article])
    assert order[:4] == GENERATION_LISTS[question]
    expected_scores = {
        "hxa-001": [3, 6, 5, 4, 2, 1],
        "hxa-002": [5, 6, 4, 3, 2, 1],
    }[question]
    assert [scores[article] for article in ARTICLES_OF_THE_EXAMPLE] == expected_scores

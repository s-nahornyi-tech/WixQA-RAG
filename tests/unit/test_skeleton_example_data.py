"""The example data of spec 3 under tests/data/ is what the documents say it is (task T011).

Covers, for the data of tasks T007 to T010:

- data-model.md, "Stand-in directory" and "Example data", "`tests/data/stand-in/`", and the
  table of the ten questions in spec.md, "Acceptance Checks": the sixteen texts of
  `embedding.json` with their vectors and token counts; every text of a passage is a passage
  that `splitting.split` gives for an article of `tests/data/harness/`; by cosine similarity
  the three nearest passages of each question are those of the column "Nearest passages", in
  that order, with no two of the three equal; the nine questions of `generation.json` with
  their replies, token counts, delay and failure;
- data-model.md, "Pipeline config" and "Example data", "`tests/data/configs/`", and
  contracts/records.md, "Pipeline config": the five configs have every field of the table,
  each within its rule, and differ from `harness.json` only where their row says;
- data-model.md, "`tests/data/harness-one-more-article/`": the manifest matches its files,
  and the directory is `tests/data/harness/` with the one article `hx-007` more;
- data-model.md, "`tests/data/runs-invalid-003/`", and spec 2's contracts/records.md as
  edited for `not_asked`: in the seven records the fingerprints, the hashes of the answers
  and the costs hold, each record is the one it is built from with its one change, and the
  summary of `example-e` is the one of the table;
- the numbers that spec.md and data-model.md state for the runs on the example, computed
  here from the files by the rules of data-model.md, "The bounds", "The budget of a run" and
  "How a question ends": the status, the model calls, the tokens and the cost of every
  question with `harness.json` (0.00868 in all, five calls without token counts), the
  retrieval numbers of AC-004 and AC-021, and the budget example with `harness-budget.json`
  (with a budget of 0.012 three questions are asked, 0.004 is spent and five are
  `not_asked`; with 0.05 the run is complete and has spent 0.01755).

These tests read the files themselves and compute every vector comparison, fingerprint, hash,
cost and number on their own. The one piece of the package they use is `splitting.split`, as
tasks.md, T011, says; it exists since spec 1, so the tests pass before any implementation of
this feature exists. The documents named here are in specs/003-end-to-end-skeleton/ unless
another spec is named.
"""

import copy
import hashlib
import json
import math
import re
from fractions import Fraction
from pathlib import Path

import pytest

from wixqa_rag import splitting

DATA = Path(__file__).resolve().parents[1] / "data"
HARNESS = DATA / "harness"
SETS = DATA / "sets"
RUNS = DATA / "runs"
STAND_IN = DATA / "stand-in"
CONFIGS = DATA / "configs"
ONE_MORE = DATA / "harness-one-more-article"
RUNS_003 = DATA / "runs-invalid-003"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_json(file: Path):
    return json.loads(file.read_text(encoding="utf-8"))


def read_rows(file: Path) -> list[dict]:
    """One JSON object for each non-empty line of a JSON Lines file."""
    return [json.loads(line) for line in file.read_text(encoding="utf-8").split("\n") if line]


def canonical(document) -> bytes:
    """An indentation of two spaces, non-ASCII characters as they are, one line feed at the
    end: contracts/records.md, "Pipeline config", and spec 2's canonical form of a record."""
    return (json.dumps(document, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def exact(number) -> Fraction:
    """A number of a file as the decimal number that its JSON text states: `0.1` is 1/10."""
    return Fraction(str(number))


def articles() -> list[dict]:
    return read_rows(HARNESS / "hx.jsonl")


def questions() -> dict[str, dict]:
    """Question identifier -> row, for the three question parts of `tests/data/harness/`."""
    return {
        f"{part}-{number:03d}": row
        for part in ("hxa", "hxb", "hxc")
        for number, row in enumerate(read_rows(HARNESS / f"{part}.jsonl"), 1)
    }


def set_questions(version: str) -> list[dict]:
    return read_json(SETS / f"{version}.json")["questions"]


# =============================================================================================
# Every file of the example data of spec 3: UTF-8, LF line endings, a final line feed
# =============================================================================================

RUNS_OF_003 = (
    "20261101T100000Z-example-a",
    "20261101T100700Z-other-order",
    "20261101T100800Z-no-context",
    "20261105T100000Z-example-e",
    "20261105T100100Z-asked-after-not-asked",
    "20261105T100200Z-not-asked-with-latency",
    "20261105T100300Z-incomplete-baseline",
)
CONFIG_NAMES = (
    "harness",
    "harness-budget",
    "harness-no-index",
    "harness-other-embedding",
    "example-provider",
)
# The configs that spec 4 adds to the same directory (specs/004-exp-more-passages/spec.md,
# "Acceptance Checks", the table of configs); tests/unit/test_exp_k4_example_data.py tests
# their content.
CONFIG_NAMES_OF_SPEC_4 = ("harness-k4", "harness-k4-two-changes", "harness-budget-k4")
# The configs that spec 5 adds to the same directory (specs/005-exp-title-in-passage/spec.md,
# "Acceptance Checks", the table of the example data); tests/unit/test_titled_example_data.py
# tests their content.
CONFIG_NAMES_OF_SPEC_5 = ("titled-a", "titled-b")
# Spec 5 appends six texts to `embedding.json` and two questions to `generation.json`, after
# those of spec 3 (specs/005-exp-title-in-passage/tasks.md, T005); the tests of this file read
# the entries of spec 3, the first sixteen and the first nine, and
# tests/unit/test_titled_example_data.py reads the others.
TEXTS_OF_SPEC_3 = 16
REPLIES_OF_SPEC_3 = 9
# The configs that spec 006 adds to the same directory (specs/006-exp-hybrid-search/spec.md,
# "Acceptance Checks", the table of configs); tests/unit/test_hybrid_example_data.py tests
# their content.
CONFIG_NAMES_OF_SPEC_6 = (
    "harness-hybrid",
    "harness-method-dense",
    "harness-method-unknown",
)
# The stand-in file and the configs that spec 7 adds (specs/007-exp-reranker/spec.md,
# "Acceptance Checks", "The example data"); tests/unit/test_rerank_example_data.py tests
# their content.
STAND_IN_FILES_OF_SPEC_7 = ("stand-in/rerank.json",)
# The stand-in judge that spec 009 adds to the same directory
# (specs/009-judge-and-calibration/data-model.md, "The stand-in judge"; tasks.md, T006);
# tests/unit/test_judge_example_data.py tests its content.
STAND_IN_FILES_OF_SPEC_9 = ("stand-in/judge.json",)
CONFIG_NAMES_OF_SPEC_7 = (
    "harness-rerank",
    "harness-rerank-k4",
    "harness-rerank-unknown",
    "harness-rerank-n2",
)
# The configs that spec 8 adds to the same directory (specs/008-exp-combination/spec.md,
# "Acceptance Checks", "The example data"); tests/unit/test_combination_example_data.py tests
# their content.
CONFIG_NAMES_OF_SPEC_8 = (
    "harness-titled",
    "harness-combination",
    "harness-combination-unmeasured",
    "harness-hybrid-rerank-n2",
)
EXPECTED_FILES = sorted(
    [
        "stand-in/embedding.json",
        "stand-in/generation.json",
        *STAND_IN_FILES_OF_SPEC_7,
        *STAND_IN_FILES_OF_SPEC_9,
        *(
            f"configs/{name}.json"
            for name in (
                *CONFIG_NAMES,
                *CONFIG_NAMES_OF_SPEC_4,
                *CONFIG_NAMES_OF_SPEC_5,
                *CONFIG_NAMES_OF_SPEC_6,
                *CONFIG_NAMES_OF_SPEC_7,
                *CONFIG_NAMES_OF_SPEC_8,
            )
        ),
        *(
            f"harness-one-more-article/{name}"
            for name in ("hx.jsonl", "hxa.jsonl", "hxb.jsonl", "hxc.jsonl", "manifest.json")
        ),
        *(
            f"runs-invalid-003/{run}/{name}"
            for run in RUNS_OF_003
            for name in ("run.json", "results.jsonl", "summary.json")
        ),
    ]
)


def test_the_example_data_of_spec_3_is_these_files_and_no_other():
    """tasks.md, T007 to T010: two stand-in files, five configs, the five files of the data
    directory with one more article, and three files for each of the seven run records."""
    found = sorted(
        file.relative_to(DATA).as_posix()
        for directory in (STAND_IN, CONFIGS, ONE_MORE, RUNS_003)
        for file in directory.rglob("*")
        if file.is_file()
    )
    assert found == EXPECTED_FILES
    # Spec 006's three configs (spec 8 removed the config of the guard of spec 006, FR-008);
    # spec 8's four; spec 009's stand-in judge, the last 1.
    assert len(found) == 2 + 5 + 3 + 2 + 3 + 5 + 3 * 7 + 1 + 4 + 4 + 1


@pytest.mark.parametrize("name", EXPECTED_FILES)
def test_a_file_of_the_example_data_is_utf8_with_lf_line_endings(name):
    """contracts/records.md: "Every file is UTF-8 text." A fingerprint is taken of bytes, so
    the files have LF line endings, no carriage return and exactly one final line feed."""
    data = (DATA / name).read_bytes()
    data.decode("utf-8")
    assert b"\r" not in data
    assert data.endswith(b"\n") and not data.endswith(b"\n\n")
    assert not data.startswith(b"\xef\xbb\xbf"), "no byte order mark"


# =============================================================================================
# tests/data/stand-in/embedding.json (T007)
# =============================================================================================

# data-model.md, "`tests/data/stand-in/`", the table of `embedding.json`: the vector of each
# question; None where `fails` is `for good`.
QUESTION_VECTORS = {
    "hxa-001": [3, 2, 1, 0, 0, 0],
    "hxa-002": [2, 0, 3, 1, 0, 0],
    "hxa-003": [3, 0, 1, 2, 0, 0],
    "hxa-004": [0, 3, 2, 0, 1, 0],
    "hxa-005": None,
    "hxb-001": [1, 0, 0, 3, 2, 0],
    "hxb-002": [1, 2, 3, 0, 0, 0],
    "hxb-003": [2, 1, 0, 0, 0, 3],
    "hxc-001": [3, 2, 1, 0, 0, 0],
    "hxc-002": [2, 3, 0, 0, 0, 1],
}
# spec.md, "Acceptance Checks", the table of the ten questions, column "Nearest passages".
NEAREST = {
    "hxa-001": ["hx-001", "hx-002", "hx-003"],
    "hxa-002": ["hx-003", "hx-001", "hx-004"],
    "hxa-003": ["hx-001", "hx-004", "hx-003"],
    "hxa-004": ["hx-002", "hx-003", "hx-005"],
    "hxa-005": None,
    "hxb-001": ["hx-004", "hx-005", "hx-001"],
    "hxb-002": ["hx-003", "hx-002", "hx-001"],
    "hxb-003": ["hx-006", "hx-001", "hx-002"],
    "hxc-001": ["hx-001", "hx-002", "hx-003"],
    "hxc-002": ["hx-002", "hx-001", "hx-006"],
}
ASKED_WITH_A_VECTOR = tuple(question for question, vector in QUESTION_VECTORS.items() if vector)


def embedding_file() -> dict:
    return read_json(STAND_IN / "embedding.json")


def embedding_by_text() -> dict[str, dict]:
    return {entry["text"]: entry for entry in embedding_file()["texts"]}


def passages() -> list[tuple[str, int, str]]:
    """Every passage of `tests/data/harness/` as `splitting.split` gives it: article id,
    position in its article from 0, text."""
    return [
        (article["id"], number, text)
        for article in articles()
        for number, text in enumerate(splitting.split(article["contents"]))
    ]


def cosine(first: list, second: list) -> float:
    dot = sum(a * b for a, b in zip(first, second, strict=True))
    return dot / (math.sqrt(sum(a * a for a in first)) * math.sqrt(sum(b * b for b in second)))


def ranked(question: str) -> list[tuple[str, int, float]]:
    """The passages of the index for a question, most similar first; passages of equal
    similarity by article id and then by their position in the article (FR-003). Computed
    here from the vectors of the stand-in file: article id, position, cosine similarity."""
    by_text = embedding_by_text()
    vector = by_text[questions()[question]["question"]]["vector"]
    scored = [
        (article_id, number, cosine(vector, by_text[text]["vector"]))
        for article_id, number, text in passages()
    ]
    return sorted(scored, key=lambda item: (-item[2], item[0], item[1]))


def test_the_embedding_stand_in_names_its_model_its_size_and_its_price():
    """data-model.md, "`tests/data/stand-in/`": the model `stand-in-embedding`, 6 dimensions,
    a price of 1.0; "Stand-in directory": the four fields of `embedding.json`."""
    document = embedding_file()
    assert list(document) == ["model", "dimensions", "price_usd_per_million_tokens", "texts"]
    assert document["model"] == "stand-in-embedding"
    assert document["dimensions"] == 6 and type(document["dimensions"]) is int
    assert document["price_usd_per_million_tokens"] == 1.0
    assert type(document["price_usd_per_million_tokens"]) is float


def test_the_embedding_stand_in_has_sixteen_texts_and_none_twice():
    """data-model.md: "Sixteen texts": six passages and ten questions. "Stand-in directory",
    rules: "No text and no question occurs twice." """
    every_text = [entry["text"] for entry in embedding_file()["texts"]]
    texts = every_text[:TEXTS_OF_SPEC_3]
    assert len(texts) == 16
    assert len(set(texts)) == 16
    assert len(set(every_text)) == len(every_text)
    assert all(type(text) is str and text for text in texts)


def test_every_article_of_the_harness_gives_exactly_one_passage():
    """spec.md, "Acceptance Checks": "six articles, `hx-001` to `hx-006`, each of which is one
    passage"; data-model.md: "`splitting.split` of the article's `contents`, which gives one
    passage each"."""
    assert [(article_id, number) for article_id, number, _ in passages()] == [
        (f"hx-{number:03d}", 0) for number in range(1, 7)
    ]


def test_the_first_six_texts_are_the_passages_in_the_order_of_the_corpus():
    """tasks.md, T007: "the passage texts taken as `splitting.split` gives them for the six
    articles of `tests/data/harness/hx.jsonl`"."""
    texts = [entry["text"] for entry in embedding_file()["texts"][:6]]
    assert texts == [text for _, _, text in passages()]


def test_every_stand_in_text_of_a_passage_is_a_passage_of_the_harness():
    """tasks.md, T011: every text of the stand-in file that is not a question is a passage of
    `tests/data/harness/`, and every passage has its text in the file: a build of the index
    `harness` with the stand-in finds a vector for each."""
    question_texts = {row["question"] for row in questions().values()}
    of_spec_3 = [entry["text"] for entry in embedding_file()["texts"][:TEXTS_OF_SPEC_3]]
    of_passages = {text for text in of_spec_3 if text not in question_texts}
    assert of_passages == {text for _, _, text in passages()}


def test_a_passage_text_is_not_the_contents_of_its_article():
    """The texts are passages and not article texts: the splitting rule drops the empty line
    after the title, so a text copied from `contents` would prescribe nothing for the
    passage (data-model.md, `texts[].text`: "the exact text")."""
    contents = {article["contents"] for article in articles()}
    assert not contents & set(embedding_by_text())


@pytest.mark.parametrize("position", range(6))
def test_the_vector_of_a_passage_has_1_at_the_position_of_its_article(position):
    """data-model.md: "1 at position *i* for `hx-00i`, 0 elsewhere", and 50 tokens."""
    article_id, _, text = passages()[position]
    entry = embedding_by_text()[text]
    assert article_id == f"hx-{position + 1:03d}"
    assert list(entry) == ["text", "vector", "tokens"]
    assert entry["vector"] == [1 if place == position else 0 for place in range(6)]
    assert entry["tokens"] == 50 and type(entry["tokens"]) is int


def test_the_last_ten_texts_are_the_questions_as_published_in_order():
    """data-model.md, `texts[].text`: "a question as published". The ten questions of `hxa`,
    `hxb` and `hxc` in the order of the dataset."""
    texts = [entry["text"] for entry in embedding_file()["texts"][6:TEXTS_OF_SPEC_3]]
    assert texts == [row["question"] for row in questions().values()]


@pytest.mark.parametrize("question", ASKED_WITH_A_VECTOR)
def test_the_vector_of_a_question_is_the_one_of_the_table(question):
    """data-model.md, the table of `embedding.json`: the vector of the question, 10 tokens."""
    entry = embedding_by_text()[questions()[question]["question"]]
    assert list(entry) == ["text", "vector", "tokens"]
    assert entry["vector"] == QUESTION_VECTORS[question]
    assert len(entry["vector"]) == embedding_file()["dimensions"]
    assert entry["tokens"] == 10 and type(entry["tokens"]) is int


def test_the_embedding_of_hxa_005_fails_for_good_and_has_no_vector_and_no_tokens():
    """data-model.md: `hxa-005`: "none: `fails` is `for good`", tokens "none"; "Stand-in
    directory": `vector` is absent when `fails` is set, and the call reports no tokens."""
    entry = embedding_by_text()[questions()["hxa-005"]["question"]]
    assert entry == {"text": questions()["hxa-005"]["question"], "fails": "for good"}


def test_no_other_text_of_the_embedding_stand_in_fails():
    """spec.md, the table of the ten questions: the embedding fails for `hxa-005` only."""
    failing = [entry["text"] for entry in embedding_file()["texts"] if "fails" in entry]
    assert failing == [questions()["hxa-005"]["question"]]


@pytest.mark.parametrize("question", ASKED_WITH_A_VECTOR)
def test_the_three_nearest_passages_of_a_question_are_those_of_the_spec(question):
    """spec.md, the column "Nearest passages"; tasks.md, T011: by cosine similarity the three
    nearest passages of each question, in the order of the table."""
    assert [article_id for article_id, _, _ in ranked(question)[:3]] == NEAREST[question]


@pytest.mark.parametrize("question", ASKED_WITH_A_VECTOR)
def test_no_two_of_the_three_nearest_passages_are_equally_similar(question):
    """data-model.md: the cosine similarities to the three passages "are 3, 2 and 1 divided by
    √14, so no two of the three are equal; the other three passages have the similarity 0
    and are beyond k = 3". So the order does not rest on the rule for equal similarity."""
    similarities = [similarity for _, _, similarity in ranked(question)]
    assert similarities[:3] == pytest.approx(
        [3 / math.sqrt(14), 2 / math.sqrt(14), 1 / math.sqrt(14)]
    )
    assert similarities[0] > similarities[1] > similarities[2] > similarities[3]
    assert similarities[3:] == [0.0, 0.0, 0.0]


def test_the_similarities_of_hxa_001_are_those_of_the_contract():
    """contracts/records.md, "`results.jsonl`", the entry of `hxa-001`: the three
    similarities, compared with a tolerance as the contract asks."""
    assert [similarity for _, _, similarity in ranked("hxa-001")[:3]] == pytest.approx(
        [0.8017837257372732, 0.5345224838248488, 0.2672612419124244]
    )


# =============================================================================================
# tests/data/stand-in/generation.json (T007)
# =============================================================================================

# data-model.md, the table of `generation.json`: the question -> text, input tokens, output
# tokens, the other fields. `hxa-005` is not listed.
REPLIES = {
    "hxa-001": (
        "Open Settings > Domains, select Connect a domain, enter the domain name, and enter "
        "the two name servers that are shown at the company where you bought the domain.",
        1000,
        100,
        {},
    ),
    "hxa-002": (
        "Check the DNS records of your domain under Settings > Domains > DNS records.",
        1000,
        100,
        {},
    ),
    "hxa-003": (
        "Check that the name servers at the company where you bought the domain are the two "
        "shown under Settings > Domains, then look at the DNS records.",
        2000,
        200,
        {},
    ),
    "hxa-004": ("I don't know.", 2000, 5, {}),
    "hxb-001": (
        "Turn Secure connection off, wait 5 minutes, and turn it on again.",
        500,
        50,
        {"delay_seconds": 10},
    ),
    "hxb-002": (None, None, None, {"fails": "temporarily"}),
    "hxb-003": ("A connected domain stays connected after the plan ends.", 1500, 150, {}),
    "hxc-001": (
        "They are shown under Settings > Domains after you select Connect a domain.",
        1000,
        100,
        {},
    ),
    "hxc-002": ("The Basic plan includes 3 mailboxes for each domain.", 1000, 100, {}),
}


def generation_file() -> dict:
    return read_json(STAND_IN / "generation.json")


def generation_by_question() -> dict[str, dict]:
    return {entry["question"]: entry for entry in generation_file()["questions"]}


def test_the_generation_stand_in_names_its_model():
    """data-model.md: "`generation.json`: the model `stand-in-generation`"."""
    document = generation_file()
    assert list(document) == ["model", "questions"]
    assert document["model"] == "stand-in-generation"


def test_the_generation_stand_in_lists_nine_questions_in_order_and_none_twice():
    """data-model.md, the table of `generation.json`: every question of the dataset but
    `hxa-005`, which is "not listed: the embedding fails first"."""
    listed = [entry["question"] for entry in generation_file()["questions"]][:REPLIES_OF_SPEC_3]
    assert listed == [questions()[question]["question"] for question in REPLIES]
    assert len(set(listed)) == 9
    assert questions()["hxa-005"]["question"] not in listed


@pytest.mark.parametrize("question", REPLIES)
def test_the_generation_stand_in_prescribes_what_the_table_says(question):
    """data-model.md, the table of `generation.json`, and "Stand-in directory": `text` and
    the two token counts, absent when `fails` is set; `delay_seconds` and `fails` where the
    table names them, and nowhere else. The token counts are those of spec.md, column
    "Generation tokens, input / output"."""
    text, input_tokens, output_tokens, other = REPLIES[question]
    expected = {"question": questions()[question]["question"]}
    if text is not None:
        expected |= {"text": text, "input_tokens": input_tokens, "output_tokens": output_tokens}
    expected |= other

    entry = generation_by_question()[questions()[question]["question"]]
    assert entry == expected
    assert list(entry) == list(expected), "the fields in the order of the contract's example"
    for name in ("input_tokens", "output_tokens"):
        assert name not in entry or type(entry[name]) is int


def test_no_reply_of_the_generation_stand_in_is_cut_off():
    """spec.md, AC-002: `answers cut off: 0`. No question of the file sets `cut_off`."""
    assert not [entry for entry in generation_file()["questions"] if entry.get("cut_off")]


# =============================================================================================
# tests/data/configs/ (T008)
# =============================================================================================

INSTRUCTIONS = (
    "You answer questions from users of Wix, a website builder. Use only the help-center "
    "passages given in the message. When the answer is a procedure, give the steps in order. "
    "Do not add anything that the passages do not say. If the passages do not contain what is "
    "needed to answer the question, reply with exactly this sentence and nothing else: "
    "I don't know."
)


def price(model: str, input_price: float, output_price: float) -> dict:
    return {
        "model": model,
        "usd_per_million_input_tokens": input_price,
        "usd_per_million_output_tokens": output_price,
    }


def baseline_001() -> dict:
    """contracts/records.md, "Pipeline config": `evals/configs/baseline-001.json`, copied
    here by hand; the instructions are the text of FR-005."""
    return {
        "name": "baseline-001",
        "index": "wixqa-001",
        "models": {"embedding": "text-embedding-3-small", "generation": "gpt-6-luna"},
        "prompts": {
            "instructions": INSTRUCTIONS,
            "layout": "passages-question-v1",
            "no_answer": "I don't know.",
        },
        "retrieval": {"similarity": "cosine", "search": "exact", "top_k": 5},
        "reranking": {"enabled": False},
        "context": {"passages": "all-retrieved", "passage_text": "whole"},
        "generation": {
            "reasoning_effort": "none",
            "max_output_tokens": 1000,
            "temperature": None,
            "prompt_cache": "off",
            "service_tier": "default",
        },
        "limits": {"timeout_seconds": 60, "max_calls": 4, "retry_wait_seconds": 2},
        "seeds": {},
        "concurrency": 1,
        "prices": [price("text-embedding-3-small", 0.02, 0.0), price("gpt-6-luna", 0.1, 0.5)],
    }


def expected_harness() -> dict:
    """data-model.md, "`tests/data/configs/`", the row of `harness.json`: `baseline-001`
    with the values that the row names, "every other field as in `baseline-001`"."""
    config = baseline_001()
    config["name"] = "harness"
    config["index"] = "harness"
    config["models"] = {"embedding": "stand-in-embedding", "generation": "stand-in-generation"}
    config["retrieval"]["top_k"] = 3
    config["generation"]["max_output_tokens"] = 300
    config["limits"] = {"timeout_seconds": 2, "max_calls": 4, "retry_wait_seconds": 0.1}
    config["prices"] = [
        price("stand-in-embedding", 1.0, 0.0),
        price("stand-in-generation", 1.0, 2.0),
    ]
    return config


def expected_config(name: str) -> dict:
    """The rows of the table of data-model.md, "`tests/data/configs/`"."""
    if name == "example-provider":
        return baseline_001() | {"name": "example-provider", "index": "example"}
    config = expected_harness()
    config["name"] = name
    if name == "harness-budget":
        config["prices"] = [
            price("stand-in-embedding", 0.0, 0.0),
            price("stand-in-generation", 0.0, 10.0),
        ]
    elif name == "harness-no-index":
        config["index"] = "no-such-index"
    elif name == "harness-other-embedding":
        config["models"]["embedding"] = "other-embedding"
        config["prices"][0] = price("other-embedding", 1.0, 0.0)
    return config


def read_config(name: str) -> dict:
    return read_json(CONFIGS / f"{name}.json")


def flat(document, prefix: str = "") -> dict[str, object]:
    """Every value of a config by its dotted path; a list counts as one value."""
    if not isinstance(document, dict) or not document:
        return {prefix: document}
    values: dict[str, object] = {}
    for key, value in document.items():
        values |= flat(value, f"{prefix}.{key}" if prefix else key)
    return values


def changed_paths(first: dict, second: dict) -> set[str]:
    one, other = flat(first), flat(second)
    return {path for path in one.keys() | other.keys() if one.get(path) != other.get(path)}


def is_number(value) -> bool:
    return type(value) in (int, float)


# data-model.md, "Pipeline config": every field of the table with its type and its rule.
FIELD_RULES = {
    "name": lambda value: (
        type(value) is str and re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", value) is not None
    ),
    "index": lambda value: type(value) is str and value != "",
    "models.embedding": lambda value: type(value) is str and value != "",
    "models.generation": lambda value: type(value) is str and value != "",
    "prompts.instructions": lambda value: type(value) is str and value != "",
    "prompts.layout": lambda value: value == "passages-question-v1",
    "prompts.no_answer": lambda value: type(value) is str and value != "",
    "retrieval.similarity": lambda value: value == "cosine",
    "retrieval.search": lambda value: value == "exact",
    "retrieval.top_k": lambda value: type(value) is int and value >= 1,
    "reranking.enabled": lambda value: value is False,
    "context.passages": lambda value: value == "all-retrieved",
    "context.passage_text": lambda value: value == "whole",
    "generation.reasoning_effort": lambda value: type(value) is str and value != "",
    "generation.max_output_tokens": lambda value: type(value) is int and value >= 1,
    "generation.temperature": lambda value: value is None,
    "generation.prompt_cache": lambda value: value == "off",
    "generation.service_tier": lambda value: value == "default",
    "limits.timeout_seconds": lambda value: is_number(value) and value > 0,
    "limits.max_calls": lambda value: type(value) is int and value >= 2,
    "limits.retry_wait_seconds": lambda value: is_number(value) and value >= 0,
    "seeds": lambda value: value == {},
    "concurrency": lambda value: type(value) is int and value == 1,
    "prices": lambda value: type(value) is list and len(value) == 2,
}
PRICE_FIELDS = ["model", "usd_per_million_input_tokens", "usd_per_million_output_tokens"]


def test_the_configs_directory_holds_the_five_configs():
    """tasks.md, T008: the five configs, one file `<name>.json` each."""
    names = sorted(entry.name for entry in CONFIGS.iterdir())
    assert names == sorted(
        f"{name}.json"
        for name in (
            *CONFIG_NAMES,
            *CONFIG_NAMES_OF_SPEC_4,
            *CONFIG_NAMES_OF_SPEC_5,
            *CONFIG_NAMES_OF_SPEC_6,
            *CONFIG_NAMES_OF_SPEC_7,
            *CONFIG_NAMES_OF_SPEC_8,
        )
    )


@pytest.mark.parametrize("name", CONFIG_NAMES)
def test_a_config_is_written_with_two_spaces_and_a_final_line_feed(name):
    """contracts/records.md, "Pipeline config": "One JSON document, written with an
    indentation of two spaces and a line feed at the end." """
    data = (CONFIGS / f"{name}.json").read_bytes()
    assert data == canonical(json.loads(data))


@pytest.mark.parametrize("name", CONFIG_NAMES)
def test_a_config_has_every_field_of_the_table_and_no_other(name):
    """data-model.md, "Pipeline config", rules 1 and 2: every field of the table is
    required, and a further field is not sound. The paths of the config are exactly those of
    the table."""
    assert set(flat(read_config(name))) == set(FIELD_RULES)


@pytest.mark.parametrize("name", CONFIG_NAMES)
def test_a_config_has_its_fields_in_the_order_of_the_contract(name):
    """contracts/records.md, "Pipeline config": the keys in the order of `baseline-001`. A
    run copies them into `run.json` "in the order of the example"."""
    config, baseline = read_config(name), baseline_001()
    assert list(config) == list(baseline)
    for key, value in baseline.items():
        if isinstance(value, dict):
            assert list(config[key]) == list(value), key
    for entry in config["prices"]:
        assert list(entry) == PRICE_FIELDS


@pytest.mark.parametrize("name", CONFIG_NAMES)
@pytest.mark.parametrize("field", FIELD_RULES)
def test_a_field_of_a_config_keeps_the_rule_of_its_row(name, field):
    """data-model.md, "Pipeline config", the column "Rule", for every field: the five configs
    are sound, so each passes step 4 of "The steps before a run"."""
    value = flat(read_config(name))[field]
    assert FIELD_RULES[field](value), f"{field} of {name}.json is {value!r}"


@pytest.mark.parametrize("name", CONFIG_NAMES)
def test_the_name_of_a_config_is_the_name_of_its_file(name):
    """data-model.md, `name`: "The name of the file without `.json`"."""
    assert read_config(name)["name"] == name


@pytest.mark.parametrize("name", CONFIG_NAMES)
def test_a_config_has_one_price_for_each_of_its_two_models_and_none_twice(name):
    """data-model.md, `prices[]`: "one for each of the two models, none twice"; the embedding
    model first, as in `baseline-001`. Each price is a number of 0 or more."""
    config = read_config(name)
    models = [entry["model"] for entry in config["prices"]]
    assert models == [config["models"]["embedding"], config["models"]["generation"]]
    assert len(set(models)) == 2
    for entry in config["prices"]:
        for field in PRICE_FIELDS[1:]:
            assert type(entry[field]) is float and entry[field] >= 0, (entry["model"], field)


def test_harness_json_is_baseline_001_with_the_values_of_its_row():
    """data-model.md, the row of `harness.json`; spec.md, "Acceptance Checks": the index
    `harness`, the two stand-in models, k = 3, 300 output tokens, a time limit of 2 seconds,
    4 model calls, a wait of 0.1 seconds, concurrency 1, and the prices 1.0 / 0.0 and
    1.0 / 2.0. It is also the `config` of the `run.json` of contracts/records.md."""
    assert read_config("harness") == expected_harness()
    assert (CONFIGS / "harness.json").read_bytes() == canonical(expected_harness())


def test_harness_json_differs_from_baseline_001_only_in_the_fields_of_its_row():
    """data-model.md: "every other field as in `baseline-001`": the instructions, the layout
    and the sentence among them."""
    assert changed_paths(read_config("harness"), baseline_001()) == {
        "name",
        "index",
        "models.embedding",
        "models.generation",
        "retrieval.top_k",
        "generation.max_output_tokens",
        "limits.timeout_seconds",
        "limits.retry_wait_seconds",
        "prices",
    }
    assert read_config("harness")["prompts"]["instructions"] == INSTRUCTIONS


@pytest.mark.parametrize(
    ("name", "changed"),
    [
        ("harness-budget", {"name", "prices"}),
        ("harness-no-index", {"name", "index"}),
        ("harness-other-embedding", {"name", "models.embedding", "prices"}),
    ],
)
def test_a_config_of_the_example_differs_from_harness_json_only_where_its_row_says(name, changed):
    """tasks.md, T011: the configs "differ from `harness.json` only where their row says"
    (data-model.md, "`tests/data/configs/`")."""
    assert changed_paths(read_config(name), read_config("harness")) == changed
    assert read_config(name) == expected_config(name)
    assert (CONFIGS / f"{name}.json").read_bytes() == canonical(expected_config(name))


def test_harness_budget_prices_only_the_output_of_the_generation_model():
    """data-model.md and spec.md: `stand-in-embedding` costs nothing, `stand-in-generation`
    nothing per input token and 10.00 US dollars per million output tokens."""
    assert read_config("harness-budget")["prices"] == [
        price("stand-in-embedding", 0.0, 0.0),
        price("stand-in-generation", 0.0, 10.0),
    ]


def test_harness_other_embedding_names_and_prices_another_embedding_model():
    """data-model.md: "`models.embedding` `other-embedding`, and the price of
    `other-embedding` in place of that of `stand-in-embedding`": the config is sound, so the
    run is refused at step 10 and not at step 4 (AC-013). The index `harness` is built with
    the model of the stand-in file, which this config does not name."""
    config = read_config("harness-other-embedding")
    assert config["models"]["embedding"] == "other-embedding"
    assert config["prices"][0] == price("other-embedding", 1.0, 0.0)
    assert config["models"]["embedding"] != embedding_file()["model"]


def test_example_provider_is_baseline_001_with_its_name_and_the_index_example():
    """data-model.md: "`baseline-001` with `name` `example-provider` and `index` `example`:
    the real models, for AC-032"."""
    assert changed_paths(read_config("example-provider"), baseline_001()) == {"name", "index"}
    assert read_config("example-provider") == expected_config("example-provider")
    assert (CONFIGS / "example-provider.json").read_bytes() == canonical(
        expected_config("example-provider")
    )


@pytest.mark.parametrize("name", ["harness", "harness-budget", "harness-no-index"])
def test_a_stand_in_config_names_the_models_of_the_stand_in_files(name):
    """data-model.md, "Pipeline config", rule 5: with stand-ins the config still names the
    models; "Stand-in directory", `model`: "the name in a build record and in a config"."""
    models = read_config(name)["models"]
    assert models["embedding"] == embedding_file()["model"]
    assert models["generation"] == generation_file()["model"]


def test_i_dont_know_of_the_stand_in_is_the_sentence_of_the_config():
    """FR-006: the reply prescribed for `hxa-004` is exactly the sentence for "cannot
    answer" of the config; no other reply is that sentence, with or without white space."""
    sentence = read_config("harness")["prompts"]["no_answer"]
    replies = {
        question: generation_by_question()[questions()[question]["question"]].get("text")
        for question in REPLIES
    }
    assert replies["hxa-004"] == sentence == "I don't know."
    assert [q for q, text in replies.items() if text is not None and text.strip() == sentence] == [
        "hxa-004"
    ]


# =============================================================================================
# The runs on the example, computed from the files (data-model.md, "The bounds", "The budget
# of a run", "How a question ends", "What the run on the example gives")
# =============================================================================================


def bounds(config: dict, version: str) -> dict[str, Fraction]:
    """data-model.md, "The bounds", with *B(x)* the number of UTF-8 bytes of *x*; computed
    exactly, as fractions."""

    def size(text: str) -> int:
        return len(text.encode("utf-8"))

    prices = {entry["model"]: entry for entry in config["prices"]}
    of_embedding = prices[config["models"]["embedding"]]
    of_generation = prices[config["models"]["generation"]]
    asked = questions()
    longest_question = max(
        size(asked[question["id"]]["question"]) for question in set_questions(version)
    )
    longest_passage = max(size(text) for _, _, text in passages())
    longest_url = max(size(article["url"]) for article in articles())

    embedding_limit = longest_question + 16
    generation_limit = (
        size(config["prompts"]["instructions"])
        + 32
        + config["retrieval"]["top_k"] * (longest_passage + longest_url + 16)
        + longest_question
        + 256
    )
    embedding = embedding_limit * exact(of_embedding["usd_per_million_input_tokens"]) / 10**6
    generation = (
        generation_limit * exact(of_generation["usd_per_million_input_tokens"]) / 10**6
        + config["generation"]["max_output_tokens"]
        * exact(of_generation["usd_per_million_output_tokens"])
        / 10**6
    )
    calls = config["limits"]["max_calls"]
    return {
        "embedding": embedding,
        "generation": generation,
        "question": max(embedding + (calls - 1) * generation, calls * embedding),
    }


def cost_of(tokens: list[dict], config: dict) -> Fraction:
    """FR-016: the reported token counts multiplied by the prices of the config."""
    prices = {entry["model"]: entry for entry in config["prices"]}
    total = Fraction(0)
    for count in tokens:
        of_model = prices[count["model"]]
        total += count["input_tokens"] * exact(of_model["usd_per_million_input_tokens"]) / 10**6
        total += count["output_tokens"] * exact(of_model["usd_per_million_output_tokens"]) / 10**6
    return total


def run_on_the_example(name: str, version: str, budget: str) -> dict:
    """What a run of a config on a question set with the stand-ins has to give, by the rules
    of data-model.md: "The budget of a run", rules 1 to 3, and "How a question ends". Written
    here without code of the package, from the two stand-in files, the config and the set.

    Returns the entries (status, both lists, model calls, tokens, cost), what the run spent,
    the calls counted at their bound, and the most it had spent before a question."""
    config = read_config(name)
    limit = bounds(config, version)
    embedding_model = config["models"]["embedding"]
    generation_model = config["models"]["generation"]
    max_calls = config["limits"]["max_calls"]
    top_k = config["retrieval"]["top_k"]
    to_embed, to_answer, asked = embedding_by_text(), generation_by_question(), questions()

    spent, at_bound, spent_before, entries, stopped = Fraction(0), 0, [], [], False
    for question in set_questions(version):
        identifier = question["id"]
        text = asked[identifier]["question"]
        entry = {"question": identifier, "lists": None, "tokens": [], "calls": 0}
        # Rule 1: before the pipeline receives a question.
        if stopped or spent + limit["question"] > exact(budget):
            stopped = True
            entries.append(entry | {"status": "not_asked", "cost": Fraction(0)})
            continue
        spent_before.append(spent)

        embedded = to_embed[text]
        entry["calls"] = 1
        if embedded.get("fails") == "for good":
            # Rule 3: a call that ended without token counts is counted at its bound.
            spent += limit["embedding"]
            at_bound += 1
            entries.append(entry | {"status": "error", "cost": Fraction(0)})
            continue
        assert "fails" not in embedded, "the example has no embedding that fails temporarily"
        entry["tokens"].append(
            {"model": embedding_model, "input_tokens": embedded["tokens"], "output_tokens": 0}
        )
        entry["lists"] = [article_id for article_id, _, _ in ranked(identifier)[:top_k]]

        reply = to_answer[text]
        if reply.get("fails") == "temporarily":
            # On every attempt, until the calls of the question reach the limit.
            attempts = max_calls - 1
            assert (attempts - 1) * config["limits"]["retry_wait_seconds"] < config["limits"][
                "timeout_seconds"
            ], "the waits between the attempts stay within the time limit"
            entry["calls"] += attempts
            spent += attempts * limit["generation"]
            at_bound += attempts
            status = "call_limit"
        elif reply.get("delay_seconds", 0) >= config["limits"]["timeout_seconds"]:
            entry["calls"] += 1
            spent += limit["generation"]
            at_bound += 1
            status = "timeout"
        else:
            assert "fails" not in reply
            entry["calls"] += 1
            entry["tokens"].append(
                {
                    "model": generation_model,
                    "input_tokens": reply["input_tokens"],
                    "output_tokens": reply["output_tokens"],
                }
            )
            sentence = config["prompts"]["no_answer"]
            status = "no_answer" if reply["text"].strip() == sentence else "answered"
        cost = cost_of(entry["tokens"], config)
        # Rule 2: the cost of the reported tokens.
        spent += cost
        entries.append(entry | {"status": status, "cost": cost})

    return {
        "entries": {entry["question"]: entry for entry in entries},
        "spent": spent,
        "calls_at_bound": at_bound,
        "most_spent_before_a_question": max(spent_before, default=Fraction(0)),
        "bounds": limit,
    }


def retrieval_numbers(version: str, entries: dict[str, dict]) -> tuple[int, Fraction, int]:
    """spec 2's data-model.md, "The four numbers of a list in a breakdown": the questions
    with a list, the mean share found and the number with all found."""
    shares = [
        Fraction(len(set(question["article_ids"]) & set(lists)), len(set(question["article_ids"])))
        for question in set_questions(version)
        if (lists := entries[question["id"]]["lists"]) is not None
    ]
    return len(shares), sum(shares) / len(shares), sum(1 for share in shares if share == 1)


def kind_of(question: dict) -> str:
    return "single" if len(set(question["article_ids"])) == 1 else "multi"


def tokens(embedding: int | None, generation: tuple[int, int] | None) -> list[dict]:
    counts = []
    if embedding is not None:
        counts.append(
            {"model": "stand-in-embedding", "input_tokens": embedding, "output_tokens": 0}
        )
    if generation is not None:
        counts.append(
            {
                "model": "stand-in-generation",
                "input_tokens": generation[0],
                "output_tokens": generation[1],
            }
        )
    return counts


# data-model.md, "What the run on the example gives": question -> status, both lists, model
# calls, tokens of the embedding model, tokens of the generation model, cost with
# `harness.json`.
RUN_TABLE = {
    "hxa-001": ("answered", ["hx-001", "hx-002", "hx-003"], 2, 10, (1000, 100), "0.00121"),
    "hxa-002": ("answered", ["hx-003", "hx-001", "hx-004"], 2, 10, (1000, 100), "0.00121"),
    "hxa-003": ("answered", ["hx-001", "hx-004", "hx-003"], 2, 10, (2000, 200), "0.00241"),
    "hxa-004": ("no_answer", ["hx-002", "hx-003", "hx-005"], 2, 10, (2000, 5), "0.00202"),
    "hxa-005": ("error", None, 1, None, None, "0"),
    "hxb-001": ("timeout", ["hx-004", "hx-005", "hx-001"], 2, 10, None, "0.00001"),
    "hxb-002": ("call_limit", ["hx-003", "hx-002", "hx-001"], 4, 10, None, "0.00001"),
    "hxb-003": ("answered", ["hx-006", "hx-001", "hx-002"], 2, 10, (1500, 150), "0.00181"),
}


@pytest.mark.parametrize("question", RUN_TABLE)
def test_a_question_of_the_example_run_ends_as_the_table_says(question):
    """data-model.md, "What the run on the example gives", and spec.md, the table of the ten
    questions and the paragraph on the costs with `harness.json`: the status, both lists, the
    model calls, the tokens of each model and the cost, computed here from the stand-in
    files and `harness.json`."""
    status, lists, calls, embedding, generation, cost = RUN_TABLE[question]
    entry = run_on_the_example("harness", "harness", "1.00")["entries"][question]

    assert entry["status"] == status
    assert entry["lists"] == lists
    assert entry["calls"] == calls
    assert entry["tokens"] == tokens(embedding, generation)
    assert entry["cost"] == Fraction(cost)


def test_the_example_run_holds_each_of_the_five_statuses_of_an_asked_question():
    """SC-002 and AC-002: `answered 4, no_answer 1, error 1, timeout 1, call_limit 1`; the
    counts add up to the size of the question set, and no question is `not_asked` with the
    default budget of 1.00."""
    entries = run_on_the_example("harness", "harness", "1.00")["entries"]
    statuses = [entry["status"] for entry in entries.values()]
    assert {status: statuses.count(status) for status in set(statuses)} == {
        "answered": 4,
        "no_answer": 1,
        "error": 1,
        "timeout": 1,
        "call_limit": 1,
    }
    assert len(statuses) == 8


def test_the_example_run_costs_0_00868_and_five_calls_end_without_token_counts():
    """spec.md: "together 0.00868"; "Five calls end without token counts: one of `hxa-005`,
    one of `hxb-001` and three of `hxb-002`" (AC-002: `calls counted at their bound: 5`).
    AC-005: the totals 0.00243 of the single-article and 0.00625 of the multi-article
    questions, and 0.00108500, 0.00060750 and 0.00156250 per question."""
    run = run_on_the_example("harness", "harness", "1.00")
    cost = {"single": Fraction(0), "multi": Fraction(0)}
    for question in set_questions("harness"):
        cost[kind_of(question)] += run["entries"][question["id"]]["cost"]

    assert cost["single"] + cost["multi"] == Fraction("0.00868")
    assert run["calls_at_bound"] == 5
    assert cost == {"single": Fraction("0.00243"), "multi": Fraction("0.00625")}
    assert f"{float(Fraction('0.00868') / 8):.8f}" == "0.00108500"
    assert f"{float(cost['single'] / 4):.8f}" == "0.00060750"
    assert f"{float(cost['multi'] / 4):.8f}" == "0.00156250"


def test_the_default_budget_covers_the_example_run():
    """FR-018, FR-019 and AC-002: with `harness.json` and the budget of 1.00 the bound of a
    question is below the budget (step 11 holds), every question is asked, and what the run
    spent is not above the budget and not below the cost of the record (FR-021)."""
    run = run_on_the_example("harness", "harness", "1.00")
    assert 0 < run["bounds"]["question"] < 1
    assert run["bounds"]["generation"] > run["bounds"]["embedding"] > 0
    assert run["most_spent_before_a_question"] + run["bounds"]["question"] <= 1
    assert Fraction("0.00868") <= run["spent"] <= 1
    assert run["spent"] == (
        Fraction("0.00868") + run["bounds"]["embedding"] + 4 * run["bounds"]["generation"]
    )


def test_the_retrieval_numbers_of_the_example_run_are_those_of_ac_004():
    """AC-004: `generation list, all questions: 7 questions, mean share_found 0.6667,
    all_found 4 of 7 (0.5714)`, and the lines of the two other breakdowns; both lists are
    equal in this pipeline (FR-004). The retrieval misses are `hxa-002`, `hxa-004` and
    `hxb-002`. Computed here from the vectors and the gold articles of the set."""
    entries = run_on_the_example("harness", "harness", "1.00")["entries"]
    count, mean, found = retrieval_numbers("harness", entries)
    assert (count, f"{float(mean):.4f}", found, f"{found / count:.4f}") == (
        7,
        "0.6667",
        4,
        "0.5714",
    )

    by_kind = {"single": [], "multi": []}
    for question in set_questions("harness"):
        lists = entries[question["id"]]["lists"]
        if lists is not None:
            gold = set(question["article_ids"])
            by_kind[kind_of(question)].append(Fraction(len(gold & set(lists)), len(gold)))
    single, multi = by_kind["single"], by_kind["multi"]
    assert (len(single), f"{float(sum(single) / 3):.4f}", single.count(1)) == (3, "0.3333", 1)
    assert (len(multi), f"{float(sum(multi) / 4):.4f}", multi.count(1)) == (4, "0.9167", 3)

    misses = [
        question["id"]
        for question in set_questions("harness")
        if (lists := entries[question["id"]]["lists"]) is not None
        and not set(question["article_ids"]) <= set(lists)
    ]
    assert misses == ["hxa-002", "hxa-004", "hxb-002"]


def test_the_per_question_lines_of_ac_006_follow_from_the_example():
    """AC-006: `hxa-004` 2 of 3, `hxb-001` 2 of 2 with all found, `hxb-002` 0 of 1, and
    `hxa-005` with both lists absent."""
    entries = run_on_the_example("harness", "harness", "1.00")["entries"]
    gold = {question["id"]: set(question["article_ids"]) for question in set_questions("harness")}

    def found(question: str) -> tuple[int, int]:
        return len(gold[question] & set(entries[question]["lists"])), len(gold[question])

    assert found("hxa-004") == (2, 3)
    assert found("hxb-001") == (2, 2)
    assert found("hxb-002") == (0, 1)
    assert entries["hxa-005"]["lists"] is None


def test_the_run_on_the_held_out_example_set_answers_both_questions():
    """AC-010: the run on `harness-hxc` prints `status, all questions: 2 questions,
    answered 2, no_answer 0, error 0, timeout 0, call_limit 0`; spec.md, the table: the
    nearest passages of `hxc-001` and `hxc-002`."""
    entries = run_on_the_example("harness", "harness-hxc", "1.00")["entries"]
    assert {question: entry["status"] for question, entry in entries.items()} == {
        "hxc-001": "answered",
        "hxc-002": "answered",
    }
    assert entries["hxc-001"]["lists"] == NEAREST["hxc-001"]
    assert entries["hxc-002"]["lists"] == NEAREST["hxc-002"]


def test_the_bounds_of_harness_budget_are_0_and_0_003_and_0_009():
    """data-model.md, "`tests/data/configs/`", and spec.md: with `harness-budget.json` the
    input prices are 0, so "the bound of a generation call is 300 × 10.0 ÷ 1,000,000 = 0.003
    whatever the input limit is, the bound of an embedding call is 0, and the bound of a
    question is 0 + 3 × 0.003 = 0.009"."""
    assert bounds(read_config("harness-budget"), "harness") == {
        "embedding": Fraction(0),
        "generation": Fraction("0.003"),
        "question": Fraction("0.009"),
    }


def test_with_a_budget_of_0_012_three_questions_are_asked_and_five_are_not():
    """spec.md, the paragraph on `harness-budget.json`, AC-017 and SC-003: the first three
    questions cost 0.001, 0.001 and 0.002; before each, what was spent plus 0.009 is 0.009,
    0.010 and 0.011; before `hxa-004` it is 0.013, above 0.012. Three questions are asked,
    0.004 is spent, and `hxa-004` to `hxb-003` are `not_asked`, with no call and no cost."""
    run = run_on_the_example("harness-budget", "harness", "0.012")
    entries = run["entries"]

    assert [entries[q]["cost"] for q in ("hxa-001", "hxa-002", "hxa-003")] == [
        Fraction("0.001"),
        Fraction("0.001"),
        Fraction("0.002"),
    ]
    assert [entry["status"] for entry in entries.values()] == ["answered"] * 3 + ["not_asked"] * 5
    assert run["spent"] == Fraction("0.004")
    assert run["spent"] + run["bounds"]["question"] == Fraction("0.013") > Fraction("0.012")
    assert run["most_spent_before_a_question"] + run["bounds"]["question"] == Fraction("0.011")
    assert run["calls_at_bound"] == 0
    for question in ("hxa-004", "hxa-005", "hxb-001", "hxb-002", "hxb-003"):
        assert entries[question] == {
            "question": question,
            "lists": None,
            "tokens": [],
            "calls": 0,
            "status": "not_asked",
            "cost": Fraction(0),
        }


def test_the_report_of_the_stopped_run_has_the_numbers_of_ac_021():
    """AC-021 and spec.md: of the three asked, `hxa-001` and `hxa-002` are single-article and
    `hxa-003` is multi-article; `generation list, all questions: 3 questions, mean
    share_found 0.6667, all_found 2 of 3 (0.6667)`; the one retrieval miss is `hxa-002`; the
    cost is 0.004, and 0.00133333 per question asked."""
    entries = run_on_the_example("harness-budget", "harness", "0.012")["entries"]
    asked = [q for q in set_questions("harness") if entries[q["id"]]["status"] != "not_asked"]

    assert [(question["id"], kind_of(question)) for question in asked] == [
        ("hxa-001", "single"),
        ("hxa-002", "single"),
        ("hxa-003", "multi"),
    ]
    count, mean, found = retrieval_numbers("harness", entries)
    assert (count, f"{float(mean):.4f}", found) == (3, "0.6667", 2)
    assert not set(asked[1]["article_ids"]) <= set(entries["hxa-002"]["lists"])
    total = sum(entry["cost"] for entry in entries.values())
    assert f"{float(total):.8f}" == "0.00400000"
    assert f"{float(total / len(asked)):.8f}" == "0.00133333"


def test_with_a_budget_of_0_05_the_run_is_complete_and_has_spent_0_01755():
    """spec.md and AC-018: with a budget of 0.05 the record gives a cost of 0.00555
    (0.001 + 0.001 + 0.002 + 0.00005 + 0.0015) and 0.00069375 per question; the run has
    spent 0.01755, that cost plus the bound of the four generation calls that ended without
    token counts; five calls are counted at their bound, the embedding call of `hxa-005`
    at a bound of 0; the most it has spent before a question is 0.01605."""
    run = run_on_the_example("harness-budget", "harness", "0.05")
    costs = [entry["cost"] for entry in run["entries"].values()]

    assert all(entry["status"] != "not_asked" for entry in run["entries"].values())
    assert [cost for cost in costs if cost] == [
        Fraction("0.001"),
        Fraction("0.001"),
        Fraction("0.002"),
        Fraction("0.00005"),
        Fraction("0.0015"),
    ]
    assert sum(costs) == Fraction("0.00555")
    assert f"{float(sum(costs) / 8):.8f}" == "0.00069375"
    assert run["spent"] == Fraction("0.01755") == Fraction("0.00555") + 4 * Fraction("0.003")
    assert run["calls_at_bound"] == 5
    assert run["most_spent_before_a_question"] == Fraction("0.01605")
    assert run["most_spent_before_a_question"] + Fraction("0.009") < Fraction("0.05")


def test_a_budget_of_0_005_does_not_cover_one_question_of_harness_budget():
    """AC-020: the budget `0.005` is below the bound of a question, `0.009`, so no question
    is asked; step 11 refuses the run."""
    run = run_on_the_example("harness-budget", "harness", "0.005")
    assert Fraction("0.005") < run["bounds"]["question"]
    assert all(entry["status"] == "not_asked" for entry in run["entries"].values())
    assert run["spent"] == 0


def test_the_delay_of_hxb_001_is_longer_than_the_time_limit_of_the_example():
    """data-model.md: "The reply prescribed for `hxb-001` never reaches a record: the time
    limit of 2 seconds passes first." AC-008: its latency is at least 2 and below 10."""
    reply = generation_by_question()[questions()["hxb-001"]["question"]]
    assert read_config("harness")["limits"]["timeout_seconds"] == 2 < reply["delay_seconds"] == 10


# =============================================================================================
# tests/data/harness-one-more-article/ (T009)
# =============================================================================================

QUESTION_FILES = ("hxa.jsonl", "hxb.jsonl", "hxc.jsonl")


def test_the_directory_with_one_more_article_holds_the_files_of_the_harness():
    """data-model.md, "`tests/data/harness-one-more-article/`": a copy of
    `tests/data/harness/`."""
    assert sorted(entry.name for entry in ONE_MORE.iterdir()) == sorted(
        entry.name for entry in HARNESS.iterdir()
    )


@pytest.mark.parametrize("name", QUESTION_FILES)
def test_the_question_parts_are_the_same_files(name):
    """data-model.md: "The question parts are the same files, so the question set `harness`
    passes its check against this directory." """
    assert (ONE_MORE / name).read_bytes() == (HARNESS / name).read_bytes()


def test_the_corpus_file_has_one_more_row_the_article_hx_007():
    """data-model.md: "one more row in the corpus file: the article `hx-007`, with a url and
    a text of its own". The six rows before it are the bytes of `tests/data/harness/`."""
    old, new = (HARNESS / "hx.jsonl").read_bytes(), (ONE_MORE / "hx.jsonl").read_bytes()
    assert new.startswith(old)
    (row,) = [json.loads(line) for line in new[len(old) :].decode("utf-8").split("\n") if line]

    assert list(row) == ["id", "url", "contents", "article_type"]
    assert row["id"] == "hx-007"
    assert row["url"] not in {article["url"] for article in articles()}
    assert row["contents"] not in {article["contents"] for article in articles()}
    assert row["article_type"] in {"article", "feature_request", "known_issue"}
    assert splitting.split(row["contents"]), "the article has text: an index would hold it"
    assert [article["id"] for article in read_rows(ONE_MORE / "hx.jsonl")] == [
        f"hx-{number:03d}" for number in range(1, 8)
    ]


def test_the_manifest_with_one_more_article_matches_its_files():
    """tasks.md, T011: "the manifest of `tests/data/harness-one-more-article/` matches its
    files": the row count, the size in bytes and the SHA-256 of every part (spec 1's
    contracts/records.md, "`manifest.json`")."""
    manifest = read_json(ONE_MORE / "manifest.json")
    assert [entry["path"] for entry in manifest["parts"]] == ["hx.jsonl", *QUESTION_FILES]
    for entry in manifest["parts"]:
        data = (ONE_MORE / entry["path"]).read_bytes()
        assert entry["rows"] == sum(1 for line in data.split(b"\n") if line.strip()), entry["name"]
        assert entry["bytes"] == len(data), entry["name"]
        assert entry["sha256"] == sha256(data), entry["name"]


def test_the_manifest_with_one_more_article_differs_in_the_corpus_part_only():
    """data-model.md: "a manifest with the new row count, size and fingerprint of the corpus
    part and the same dataset name"."""
    old, new = read_json(HARNESS / "manifest.json"), read_json(ONE_MORE / "manifest.json")
    assert new["name"] == old["name"] == "harness"
    assert changed_paths(
        {**new, "parts": {entry["name"]: entry for entry in new["parts"]}},
        {**old, "parts": {entry["name"]: entry for entry in old["parts"]}},
    ) == {"parts.hx.rows", "parts.hx.bytes", "parts.hx.sha256"}
    (corpus,) = [entry for entry in new["parts"] if entry["name"] == "hx"]
    assert corpus["rows"] == 7 and corpus["role"] == "corpus"


def test_the_question_set_harness_names_the_question_parts_of_this_directory():
    """data-model.md: the question set `harness` passes its check against this directory:
    the fingerprints of its parts are those of the files here."""
    for part in read_json(SETS / "harness.json")["dataset"]["parts"]:
        assert part["sha256"] == sha256((ONE_MORE / f"{part['name']}.jsonl").read_bytes())


# =============================================================================================
# tests/data/runs-invalid-003/ (T010)
# =============================================================================================

RUN_A = "20261101T100000Z-example-a"
OTHER_ORDER = "20261101T100700Z-other-order"
NO_CONTEXT = "20261101T100800Z-no-context"
RUN_E = "20261105T100000Z-example-e"
ASKED_AFTER = "20261105T100100Z-asked-after-not-asked"
WITH_LATENCY = "20261105T100200Z-not-asked-with-latency"
INCOMPLETE_BASELINE = "20261105T100300Z-incomplete-baseline"
# data-model.md, the column "Built from".
BUILT_FROM = {
    OTHER_ORDER: RUN_A,
    NO_CONTEXT: RUN_A,
    RUN_E: RUN_A,
    ASKED_AFTER: RUN_E,
    WITH_LATENCY: RUN_E,
    INCOMPLETE_BASELINE: RUN_E,
}
NOT_ASKED_IN_E = ("hxa-004", "hxa-005", "hxb-001", "hxb-002", "hxb-003")
STATUSES = ("answered", "no_answer", "error", "timeout", "call_limit", "not_asked")
ENTRY_FIELDS = [
    "question_id",
    "status",
    "retrieved_list",
    "generation_list",
    "context",
    "answer",
    "answer_sha256",
    "tokens",
    "cost_usd",
    "latency_seconds",
]


def read_run(run: str) -> tuple[dict, list[dict], dict]:
    """The three documents of a record of `tests/data/runs-invalid-003/`."""
    folder = RUNS_003 / run
    return (
        read_json(folder / "run.json"),
        read_rows(folder / "results.jsonl"),
        read_json(folder / "summary.json"),
    )


def result_lines(run: str) -> list[bytes]:
    return (RUNS_003 / run / "results.jsonl").read_bytes().splitlines(keepends=True)


def started_at_of(run: str) -> str:
    """spec 2's data-model.md, "Run identifier": the time part of an identifier in the form
    of `started_at`."""
    time = re.fullmatch(r"(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})Z-[a-z0-9-]+", run)
    assert time, f"{run} does not have the form of a run identifier"
    year, month, day, hour, minute, second = time.groups()
    return f"{year}-{month}-{day}T{hour}:{minute}:{second}Z"


def with_identity(document: dict, run: str) -> dict:
    """A `run.json` or a `summary.json` under the identity of another run."""
    changed = copy.deepcopy(document)
    changed["run_id"] = run
    if "started_at" in changed:
        changed["started_at"] = started_at_of(run)
    return changed


def not_asked_entry(question: str) -> dict:
    """spec 2's contracts/records.md, as edited by spec 3: the entry of a question that was
    not asked, with the ten fields of spec 2."""
    return {
        "question_id": question,
        "status": "not_asked",
        "retrieved_list": None,
        "generation_list": None,
        "context": None,
        "answer": None,
        "answer_sha256": None,
        "tokens": [],
        "cost_usd": 0.0,
        "latency_seconds": None,
    }


def list_numbers(pairs: list[tuple[list[str], dict]], name: str) -> dict:
    """spec 2's data-model.md, "The four numbers of a list in a breakdown": over the
    questions that have a gold article and for which the list exists."""
    shares = [
        Fraction(len(set(gold) & set(entry[name])), len(set(gold)))
        for gold, entry in pairs
        if gold and entry[name] is not None
    ]
    found = sum(1 for share in shares if share == 1)
    return {
        "questions": len(shares),
        "mean_share_found": float(sum(shares) / len(shares)) if shares else None,
        "all_found": found,
        "share_all_found": float(Fraction(found, len(shares))) if shares else None,
    }


def breakdown(pairs: list[tuple[list[str], dict]], prices: list[dict]) -> dict:
    """spec 2's data-model.md, "One breakdown" and "The numbers, defined", as edited by
    spec 3 (FR-034): six status keys, the cost per question as the total divided by the
    number of questions asked, and the median and the 95th percentile (the value at position
    ceil(0.95 x m), counted from 1) over the questions asked. Exact fractions throughout."""
    config = {"prices": prices}
    asked = [entry for _, entry in pairs if entry["status"] != "not_asked"]
    total = sum((cost_of(entry["tokens"], config) for _, entry in pairs), Fraction(0))
    latencies = sorted(exact(entry["latency_seconds"]) for entry in asked)
    count = len(latencies)
    median = p95 = None
    if count:
        median = latencies[count // 2]
        if count % 2 == 0:
            median = (latencies[count // 2 - 1] + latencies[count // 2]) / 2
        p95 = latencies[-(-95 * count // 100) - 1]
    return {
        "questions": len(pairs),
        "status": {
            status: sum(1 for _, entry in pairs if entry["status"] == status) for status in STATUSES
        },
        "generation_list": list_numbers(pairs, "generation_list"),
        "retrieved_list": list_numbers(pairs, "retrieved_list"),
        "cost_usd": {
            "total": float(total),
            "per_question": float(total / count) if count else None,
        },
        "latency_seconds": {
            "median": None if median is None else float(median),
            "p95": None if p95 is None else float(p95),
        },
    }


def recomputed_numbers(entries: list[dict], prices: list[dict]) -> dict:
    """The three derived keys of the summary of an incomplete run on `harness`, from the
    record of the set and the entries, whatever the order of the lines."""
    by_question = {entry["question_id"]: entry for entry in entries}
    pairs = [(q["article_ids"], by_question[q["id"]]) for q in set_questions("harness")]
    return {
        "breakdowns": {
            "all": breakdown(pairs, prices),
            "single_article": breakdown([p for p in pairs if len(set(p[0])) == 1], prices),
            "multi_article": breakdown([p for p in pairs if len(set(p[0])) >= 2], prices),
        },
        "retrieval_misses": [
            entry["question_id"]
            for gold, entry in pairs
            if gold
            and entry["generation_list"] is not None
            and not set(gold) <= set(entry["generation_list"])
        ],
        "questions_without_gold_articles": sum(1 for gold, _ in pairs if not gold),
    }


def test_the_registry_holds_the_seven_records():
    """tasks.md, T010: seven records, each a directory with the three files of a record."""
    assert sorted(entry.name for entry in RUNS_003.iterdir()) == sorted(RUNS_OF_003)
    for run in RUNS_OF_003:
        assert sorted(entry.name for entry in (RUNS_003 / run).iterdir()) == [
            "results.jsonl",
            "run.json",
            "summary.json",
        ]


@pytest.mark.parametrize("file", ["run.json", "results.jsonl", "summary.json"])
def test_example_a_is_a_copy_of_the_record_of_spec_2(file):
    """data-model.md: `20261101T100000Z-example-a`: "A copy of the record of spec 2"."""
    assert (RUNS_003 / RUN_A / file).read_bytes() == (RUNS / RUN_A / file).read_bytes()


@pytest.mark.parametrize("run", RUNS_OF_003)
def test_a_record_has_its_own_run_id_and_started_at_and_its_summary_names_it(run):
    """data-model.md: "Each record has its own `run_id` and `started_at`, and `summary.json`
    names the same run." `run_id` is the name of the directory, and its time part is
    `started_at`; `example-e` starts at `2026-11-05T10:00:00Z`."""
    document, _, summary = read_run(run)
    assert document["run_id"] == run
    assert document["started_at"] == started_at_of(run)
    assert summary["run_id"] == run
    assert summary["audit"]["audited_at"] < document["started_at"]
    if run == RUN_E:
        assert document["started_at"] == "2026-11-05T10:00:00Z"


@pytest.mark.parametrize("run", RUNS_OF_003)
def test_a_record_has_none_of_the_fields_that_this_feature_adds(run):
    """data-model.md: "None has the fields that this feature adds to `run.json`; the check
    does not require them." The entries have the ten fields of spec 2, in their order, and
    the config the thirteen of spec 2."""
    document, entries, _ = read_run(run)
    assert list(document) == ["run_id", "started_at", "commit", "uncommitted_changes", "config"]
    assert len(document["config"]) == 13 and "generation" not in document["config"]
    for entry in entries:
        assert list(entry) == ENTRY_FIELDS, entry["question_id"]


@pytest.mark.parametrize("run", RUNS_OF_003)
def test_the_fingerprint_of_the_question_set_is_the_sha256_of_harness_json(run):
    """tasks.md, T011: "in the seven records the fingerprints ... hold". Every record is on
    the question set `harness`, a golden set, in `run.json` and in `summary.json`."""
    document, _, summary = read_run(run)
    expected = {
        "version": "harness",
        "role": "golden",
        "fingerprint": sha256((SETS / "harness.json").read_bytes()),
    }
    assert document["config"]["question_set"] == expected
    assert summary["question_set"] == expected
    assert summary["audit"]["question_set"]["fingerprint"] == expected["fingerprint"]
    assert summary["questions"] == 8


@pytest.mark.parametrize("run", RUNS_OF_003)
def test_every_answer_sha256_is_the_hash_of_its_answer(run):
    """tasks.md, T011: "the hashes of the answers ... hold": `answer_sha256` is the SHA-256
    of the UTF-8 bytes of `answer`, and both are `null` together."""
    _, entries, _ = read_run(run)
    for entry in entries:
        if entry["answer"] is None:
            assert entry["answer_sha256"] is None, entry["question_id"]
        else:
            assert entry["answer_sha256"] == sha256(entry["answer"].encode("utf-8"))
    assert any(entry["answer"] is not None for entry in entries)


@pytest.mark.parametrize("run", RUNS_OF_003)
def test_every_cost_usd_follows_from_the_tokens_and_the_prices(run):
    """tasks.md, T011: "the costs hold": `cost_usd` is the cost computed from `tokens` and
    `config.prices`, exactly; a `not_asked` entry has no tokens and a cost of 0."""
    document, entries, _ = read_run(run)
    for entry in entries:
        assert exact(entry["cost_usd"]) == cost_of(entry["tokens"], document["config"]), entry[
            "question_id"
        ]
        if entry["status"] == "not_asked":
            assert entry["tokens"] == [] and entry["cost_usd"] == 0.0


@pytest.mark.parametrize("run", RUNS_OF_003)
def test_every_record_has_one_entry_for_each_question_of_the_set(run):
    """spec 2's data-model.md, difference 5: no record of this registry lacks a question or
    has one twice; the one defect of each is another."""
    _, entries, _ = read_run(run)
    assert sorted(entry["question_id"] for entry in entries) == sorted(
        question["id"] for question in set_questions("harness")
    )


@pytest.mark.parametrize("run", [OTHER_ORDER, NO_CONTEXT, RUN_E, ASKED_AFTER, WITH_LATENCY])
def test_a_record_with_a_change_in_its_results_keeps_run_json_of_what_it_is_built_from(run):
    """spec.md: the first two defective records "differ from `example-a` in their identifier
    and in the defect, the last three from `example-e`"; `example-e` has the `run.json` of
    `example-a` under its own identity."""
    document, _, _ = read_run(run)
    assert document == with_identity(read_run(BUILT_FROM[run])[0], run)


def test_other_order_has_the_lines_of_hxa_002_and_hxa_001_in_this_order():
    """data-model.md: "`example-a`; the lines of `hxa-002` and `hxa-001` in this order":
    difference 17 names `hxa-002`, the first entry out of order. Nothing else differs, and
    the summary is that of `example-a`: the numbers do not depend on the order of the lines."""
    of_a, lines = result_lines(RUN_A), result_lines(OTHER_ORDER)
    assert lines == [of_a[1], of_a[0], *of_a[2:]]
    assert [entry["question_id"] for entry in read_run(OTHER_ORDER)[1]][:2] == [
        "hxa-002",
        "hxa-001",
    ]
    assert read_run(OTHER_ORDER)[2] == with_identity(read_run(RUN_A)[2], OTHER_ORDER)


def test_no_context_has_no_context_for_hxa_001_and_nothing_else():
    """data-model.md: "`example-a`; `context` of `hxa-001` is `null`", an entry whose status
    is `answered` (difference 18). The summary is that of `example-a`."""
    of_a, lines = result_lines(RUN_A), result_lines(NO_CONTEXT)
    assert lines[1:] == of_a[1:]
    changed, original = json.loads(lines[0]), json.loads(of_a[0])
    assert original["question_id"] == "hxa-001" and original["status"] == "answered"
    assert original["context"] is not None
    assert changed == original | {"context": None}
    assert read_run(NO_CONTEXT)[2] == with_identity(read_run(RUN_A)[2], NO_CONTEXT)


def test_example_e_has_three_entries_of_example_a_and_five_that_were_not_asked():
    """data-model.md: "`example-a`; the entries of `hxa-004` to `hxb-003` are `not_asked`
    entries"; spec.md: "its entries of `hxa-001`, `hxa-002` and `hxa-003` are those of
    `example-a`". The five entries are the entry of spec 2's contract; the lines stand in
    the order of the set."""
    of_a, lines = result_lines(RUN_A), result_lines(RUN_E)
    assert lines[:3] == of_a[:3]
    assert [json.loads(line) for line in lines[3:]] == [
        not_asked_entry(question) for question in NOT_ASKED_IN_E
    ]
    assert [entry["question_id"] for entry in read_run(RUN_E)[1]] == [
        question["id"] for question in set_questions("harness")
    ]


def test_the_asked_entries_of_example_e_are_those_that_data_model_md_lists():
    """data-model.md, "The numbers of `example-e`": the gold articles, both lists, the
    latency and the cost of the three asked entries."""
    gold = {question["id"]: question["article_ids"] for question in set_questions("harness")}
    listed = [
        (
            entry["question_id"],
            gold[entry["question_id"]],
            entry["retrieved_list"],
            entry["generation_list"],
            entry["latency_seconds"],
            entry["cost_usd"],
        )
        for entry in read_run(RUN_E)[1][:3]
    ]
    one, two, three, four = "hx-001", "hx-002", "hx-003", "hx-004"
    assert listed == [
        ("hxa-001", [one], [one, two, three], [one, two], 1.0, 0.0012),
        ("hxa-002", [two], [three, two, one], [three, one], 2.0, 0.0012),
        ("hxa-003", [one, three], [one, four, one], [one, four], 3.0, 0.0024),
    ]


# data-model.md, "The numbers of `example-e`", the table: breakdown -> questions, the status
# counts (answered, not_asked; the other four are 0), the generation list, the retrieved
# list, the cost (total, per question asked), the latency (median, 95th percentile).
THIRD, TWO_THIRDS, FIVE_SIXTHS = 1 / 3, 2 / 3, 5 / 6
SUMMARY_OF_E = {
    "all": (
        8,
        (3, 5),
        (3, 0.5, 1, THIRD),
        (3, FIVE_SIXTHS, 2, TWO_THIRDS),
        (0.0048, 0.0016),
        (2.0, 3.0),
    ),
    "single_article": (4, (2, 2), (2, 0.5, 1, 0.5), (2, 1.0, 2, 1.0), (0.0024, 0.0012), (1.5, 2.0)),
    "multi_article": (4, (1, 3), (1, 0.5, 0, 0.0), (1, 0.5, 0, 0.0), (0.0024, 0.0024), (3.0, 3.0)),
}


def breakdown_of_the_table(row: tuple) -> dict:
    """One column of the table of `example-e` as the object of `summary.json`."""
    count, (answered, not_asked), generation, retrieved, cost, latency = row
    names = ("questions", "mean_share_found", "all_found", "share_all_found")
    return {
        "questions": count,
        "status": dict(zip(STATUSES, (answered, 0, 0, 0, 0, not_asked), strict=True)),
        "generation_list": dict(zip(names, generation, strict=True)),
        "retrieved_list": dict(zip(names, retrieved, strict=True)),
        "cost_usd": {"total": cost[0], "per_question": cost[1]},
        "latency_seconds": {"median": latency[0], "p95": latency[1]},
    }


@pytest.mark.parametrize("name", SUMMARY_OF_E)
def test_a_breakdown_of_example_e_has_the_numbers_of_data_model_md(name):
    """tasks.md, T010 and T011: "the summary of `example-e` is the one of data-model.md":
    every number of the table, copied here by hand."""
    assert read_run(RUN_E)[2]["breakdowns"][name] == breakdown_of_the_table(SUMMARY_OF_E[name])


@pytest.mark.parametrize("name", SUMMARY_OF_E)
def test_every_status_object_of_example_e_has_six_keys_with_not_asked_last(name):
    """data-model.md: "In `summary.json` every status object of `example-e` has six keys,
    with `not_asked` last"; the counts add up to the questions of the breakdown (FR-034)."""
    status = read_run(RUN_E)[2]["breakdowns"][name]["status"]
    assert list(status) == list(STATUSES)
    assert sum(status.values()) == read_run(RUN_E)[2]["breakdowns"][name]["questions"]


def test_the_summary_of_example_e_follows_from_its_entries():
    """spec.md: "its summary is the one that follows from them". The breakdowns, the
    retrieval misses (`hxa-002` and `hxa-003`; no question that was not asked is one) and the
    number of questions without gold articles, computed here with exact fractions by the
    rules of spec 2's data-model.md as edited (FR-034)."""
    document, entries, summary = read_run(RUN_E)
    recomputed = recomputed_numbers(entries, document["config"]["prices"])
    for key, value in recomputed.items():
        assert summary[key] == value, key
    assert summary["retrieval_misses"] == ["hxa-002", "hxa-003"]
    assert summary["questions_without_gold_articles"] == 0


def test_the_summary_of_example_e_is_that_of_example_a_with_its_own_numbers():
    """data-model.md: built from `example-a`, with "the summary below": the fields in the
    order of spec 2's contract, the audit of `example-a` with a time of its own before the
    start of the run, and the canonical form."""
    data = (RUNS_003 / RUN_E / "summary.json").read_bytes()
    summary, of_a = json.loads(data), read_run(RUN_A)[2]
    expected = with_identity(of_a, RUN_E)
    expected["audit"]["audited_at"] = summary["audit"]["audited_at"]
    expected["breakdowns"] = {
        name: breakdown_of_the_table(row) for name, row in SUMMARY_OF_E.items()
    }
    expected["retrieval_misses"] = ["hxa-002", "hxa-003"]

    assert summary == expected
    assert data == canonical(expected), "the keys in the order of the contract, canonical form"
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", summary["audit"]["audited_at"])


def test_asked_after_not_asked_has_the_entry_of_hxb_003_of_example_a():
    """data-model.md: "`example-e`; the entry of `hxb-003` is that of `example-a`"; spec.md:
    "with the status `answered`, after four entries with the status `not_asked`"."""
    of_a, of_e, lines = result_lines(RUN_A), result_lines(RUN_E), result_lines(ASKED_AFTER)
    assert lines == [*of_e[:7], of_a[7]]
    statuses = [(entry["question_id"], entry["status"]) for entry in read_run(ASKED_AFTER)[1]]
    assert statuses[3:] == [
        ("hxa-004", "not_asked"),
        ("hxa-005", "not_asked"),
        ("hxb-001", "not_asked"),
        ("hxb-002", "not_asked"),
        ("hxb-003", "answered"),
    ]


def test_the_summary_of_asked_after_not_asked_is_the_one_its_entries_give():
    """data-model.md: "the summary is the one that the computation gives from these
    entries", so the record has no stale number and its one difference is 19. Four questions
    were asked: the cost per question and the latency are taken over them."""
    document, entries, summary = read_run(ASKED_AFTER)
    expected = with_identity(read_run(RUN_E)[2], ASKED_AFTER)
    expected |= recomputed_numbers(entries, document["config"]["prices"])

    assert summary == expected
    assert (RUNS_003 / ASKED_AFTER / "summary.json").read_bytes() == canonical(expected)
    everything = summary["breakdowns"]["all"]
    assert everything["status"] == dict(zip(STATUSES, (4, 0, 0, 0, 0, 4), strict=True))
    assert everything["cost_usd"] == {"total": 0.0066, "per_question": 0.00165}
    assert everything["latency_seconds"] == {"median": 2.5, "p95": 8.0}


def test_not_asked_with_latency_has_a_latency_of_4_for_hxa_004_and_nothing_else():
    """data-model.md: "`example-e`; `latency_seconds` of `hxa-004` is 4.0; the summary of
    `example-e`" (difference 19)."""
    of_e, lines = result_lines(RUN_E), result_lines(WITH_LATENCY)
    assert lines[:3] == of_e[:3] and lines[4:] == of_e[4:]
    assert json.loads(lines[3]) == not_asked_entry("hxa-004") | {"latency_seconds": 4.0}
    assert read_run(WITH_LATENCY)[2] == with_identity(read_run(RUN_E)[2], WITH_LATENCY)


def test_incomplete_baseline_is_an_experiment_whose_baseline_is_example_e():
    """data-model.md: "`example-e`; `config.reranking.enabled` is `true`, and
    `config.experiment` names `20261105T100000Z-example-e`, the parameter
    `reranking.enabled`, the baseline value `false` and the value `true`". The two configs
    differ in that one parameter only, so the one difference is 20."""
    document, _, summary = read_run(INCOMPLETE_BASELINE)
    of_e = read_run(RUN_E)

    assert document["config"]["experiment"] == {
        "baseline": RUN_E,
        "parameter": "reranking.enabled",
        "baseline_value": False,
        "value": True,
    }
    assert of_e[0]["config"]["reranking"]["enabled"] is False
    assert of_e[0]["config"]["experiment"] is None
    without_experiment = copy.deepcopy(document)
    del without_experiment["config"]["experiment"]
    of_e_without_experiment = with_identity(of_e[0], INCOMPLETE_BASELINE)
    del of_e_without_experiment["config"]["experiment"]
    assert changed_paths(without_experiment, of_e_without_experiment) == {
        "config.reranking.enabled"
    }
    assert document["config"]["reranking"]["enabled"] is True
    assert result_lines(INCOMPLETE_BASELINE) == result_lines(RUN_E)
    assert summary == with_identity(of_e[2], INCOMPLETE_BASELINE)


@pytest.mark.parametrize("run", RUNS_OF_003)
def test_run_json_and_the_summary_of_a_record_are_in_the_canonical_form(run):
    """spec 2's contracts/records.md: `run.json` and `summary.json` are written with an
    indentation of two spaces and a final line feed; `results.jsonl` has one JSON object on
    each line."""
    for name in ("run.json", "summary.json"):
        data = (RUNS_003 / run / name).read_bytes()
        assert data == canonical(json.loads(data)), name
    for line in result_lines(run):
        entry = json.loads(line)
        assert line == (json.dumps(entry, ensure_ascii=False) + "\n").encode("utf-8")


def test_the_registry_holds_four_incomplete_records_and_seven_on_a_golden_set():
    """spec.md: two records pass the check, `example-a` and `example-e`; `example-e` and the
    three records built from it hold an entry with the status `not_asked`. All seven are on
    the golden set `harness`."""
    incomplete = [
        run
        for run in RUNS_OF_003
        if any(entry["status"] == "not_asked" for entry in read_run(run)[1])
    ]
    assert incomplete == [RUN_E, ASKED_AFTER, WITH_LATENCY, INCOMPLETE_BASELINE]
    assert all(
        read_run(run)[0]["config"]["question_set"]["role"] == "golden" for run in RUNS_OF_003
    )

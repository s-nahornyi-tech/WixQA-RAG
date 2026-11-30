"""The example data of spec 5 is what the documents say it is (task T006 of
specs/005-exp-title-in-passage/tasks.md).

Covers, for the example data of task T005:

- spec.md, "Acceptance Checks", the table of the example data, and data-model.md, "Example
  data": the data directory `tests/data/titled/` with its manifest, the corpus part `tt` and
  the question part `ttq`; `tt-001` has the first line `Move a site to another account` and
  gives exactly two passages under `line-pack-v1`, the second starting with `Step 4. Confirm
  the transfer` and not with the title; `tt-002` has the first line `Delete a site` and gives
  one passage; `ttq-001` names `tt-001`, `ttq-002` names `tt-002`; the manifest's counts,
  sizes and SHA-256 match the files;
- the question set `titled` (golden) of `tests/data/sets/`: both questions of `ttq`, recorded
  as spec 2 records `harness`;
- the six entries appended to `tests/data/stand-in/embedding.json`: the four passage texts,
  the titled one equal to `Move a site to another account` + `"\\n"` + the second passage,
  and the two questions, with the vectors and token counts of data-model.md; the two replies
  appended to `generation.json`, neither of them the sentence for "cannot answer";
- data-model.md, the table of similarities at k = 1: by cosine similarity on the stand-in
  vectors, the nearest passage of `ttq-001` is the passage of `tt-002` in the index of
  `line-pack-v1` and the second passage of `tt-001` in the index of `title-line-pack-v1`; that
  of `ttq-002` is the passage of `tt-002` in both; so the comparison of a run on each index
  gives 2 compared, 0 left out, 1 gained (`ttq-001`) and 0 lost (spec.md, SC-002);
- the configs `titled-a.json` and `titled-b.json`: `harness.json` with `name` and `index`
  `titled-a` and `retrieval.top_k` 1, and `titled-a.json` with `name` and `index` `titled-b`.

These tests read the files themselves and use no code of the package but `splitting.split`,
the rule `line-pack-v1` of spec 1, which exists before spec 5: they test data and pass before
any implementation of spec 5 exists. The passages under `title-line-pack-v1` are worked out
here from data-model.md, "The splitting rule `title-line-pack-v1`", without the function of
spec 5. The documents named are in specs/005-exp-title-in-passage/ unless another spec is
named.
"""

import hashlib
import json
import math
from pathlib import Path

import pytest

from wixqa_rag import splitting

DATA = Path(__file__).resolve().parents[1] / "data"
TITLED = DATA / "titled"
SETS = DATA / "sets"
STAND_IN = DATA / "stand-in"
CONFIGS = DATA / "configs"

TITLE = "Move a site to another account"
# The texts and replies of spec 3 come first in the stand-in files
# (tests/unit/test_skeleton_example_data.py); those of spec 5 follow them.
TEXTS_OF_SPEC_3 = 16
REPLIES_OF_SPEC_3 = 9


def read_json(file: Path):
    return json.loads(file.read_text(encoding="utf-8"))


def read_rows(file: Path) -> list[dict]:
    return [json.loads(line) for line in file.read_text(encoding="utf-8").split("\n") if line]


def canonical(document) -> bytes:
    """An indentation of two spaces and a line feed at the end: the form of a config (spec 3)
    and of a question-set record (spec 2, "The canonical form")."""
    return (json.dumps(document, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def articles() -> dict[str, dict]:
    return {row["id"]: row for row in read_rows(TITLED / "tt.jsonl")}


def question_rows() -> dict[str, dict]:
    """Question identifier -> row: `ttq-001` is the first row of `ttq.jsonl` (spec 2)."""
    return {
        f"ttq-{number:03d}": row for number, row in enumerate(read_rows(TITLED / "ttq.jsonl"), 1)
    }


def passages_line_pack(article_id: str) -> list[str]:
    return splitting.split(articles()[article_id]["contents"])


def passages_title_line_pack(article_id: str) -> list[str]:
    """data-model.md: passage 0 unchanged; every later passage the title, a line feed and the
    passage of `line-pack-v1`; the title is the first line of passage 0."""
    found = passages_line_pack(article_id)
    if not found:
        return []
    title = found[0].split("\n", 1)[0]
    return [found[0], *(f"{title}\n{text}" for text in found[1:])]


def index_of(rule: str) -> list[tuple[str, int, str]]:
    """The passages of the index built from `tests/data/titled` with a rule: article id,
    passage number, text, in the order of the corpus."""
    of_rule = passages_line_pack if rule == "line-pack-v1" else passages_title_line_pack
    return [
        (article_id, number, text)
        for article_id in articles()
        for number, text in enumerate(of_rule(article_id))
    ]


# =============================================================================================
# tests/data/titled/
# =============================================================================================


def test_the_data_directory_holds_its_manifest_and_its_two_parts():
    """spec.md, the table of the example data: a data directory with a manifest, the corpus
    part `tt` and the question part `ttq`."""
    names = sorted(entry.name for entry in TITLED.iterdir())
    assert names == ["manifest.json", "tt.jsonl", "ttq.jsonl"]


@pytest.mark.parametrize("name", ["manifest.json", "tt.jsonl", "ttq.jsonl"])
def test_a_file_of_the_data_directory_is_utf8_with_lf_line_endings(name):
    """Spec 1's contracts/records.md: UTF-8 text; a fingerprint is taken of bytes, so LF line
    endings, no carriage return and exactly one final line feed."""
    data = (TITLED / name).read_bytes()
    data.decode("utf-8")
    assert b"\r" not in data
    assert data.endswith(b"\n") and not data.endswith(b"\n\n")
    assert not data.startswith(b"\xef\xbb\xbf")


def test_the_manifest_names_the_example_and_matches_its_files():
    """data-model.md: name `titled`, revision `null`, `fetched_at` `null`, and the row counts,
    sizes and SHA-256 of its two files, in the form of the manifest of `tests/data/harness`."""
    manifest = read_json(TITLED / "manifest.json")
    assert list(manifest) == ["name", "revision", "fetched_at", "parts"]
    assert manifest["name"] == "titled"
    assert manifest["revision"] is None and manifest["fetched_at"] is None
    expected = []
    for name, role in (("tt", "corpus"), ("ttq", "questions")):
        data = (TITLED / f"{name}.jsonl").read_bytes()
        expected.append(
            {
                "name": name,
                "role": role,
                "path": f"{name}.jsonl",
                "rows": sum(1 for line in data.split(b"\n") if line.strip()),
                "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
            }
        )
    assert manifest["parts"] == expected
    for part in manifest["parts"]:
        assert list(part) == ["name", "role", "path", "rows", "bytes", "sha256"]
    assert [part["rows"] for part in manifest["parts"]] == [2, 2]


def test_the_corpus_holds_tt_001_and_tt_002_with_the_fields_of_an_article():
    """data-model.md, the table of the articles: ids, urls and `article_type`; the fields of
    an article of the corpus (PROJECT.md, "Data"), in the order of `tests/data/harness`."""
    rows = read_rows(TITLED / "tt.jsonl")
    assert [row["id"] for row in rows] == ["tt-001", "tt-002"]
    for row in rows:
        assert list(row) == ["id", "url", "contents", "article_type"]
        assert row["url"] == f"https://help.example.com/articles/{row['id']}"
        assert row["article_type"] == "article"
        assert type(row["contents"]) is str


def test_tt_001_has_five_lines_title_three_steps_and_the_step_that_confirms():
    """data-model.md: five lines: `Move a site to another account`; three lines that start
    `Step 1.`, `Step 2.` and `Step 3.`; one line that starts `Step 4. Confirm the transfer`.
    The first four lines, joined by line feeds, have at most 2,000 characters and the five
    lines more than 2,000."""
    lines = articles()["tt-001"]["contents"].split("\n")
    assert len(lines) == 5
    assert lines[0] == TITLE
    for number in (1, 2, 3):
        assert lines[number].startswith(f"Step {number}. ")
    assert lines[4].startswith("Step 4. Confirm the transfer")
    assert all(line == line.strip() and line for line in lines)
    assert len("\n".join(lines[:4])) <= 2000 < len("\n".join(lines))


def test_tt_001_gives_two_passages_and_the_second_does_not_start_with_the_title():
    """spec.md: "contents that `line-pack-v1` with `max_chars` 2000 cuts into exactly two
    passages, the second of which does not start with that line"; tasks.md, T006: the second
    starting with `Step 4. Confirm the transfer`."""
    found = passages_line_pack("tt-001")
    lines = articles()["tt-001"]["contents"].split("\n")
    assert len(found) == 2
    assert found[0] == "\n".join(lines[:4])
    assert found[0].split("\n", 1)[0] == TITLE
    assert found[1] == lines[4]
    assert found[1].startswith("Step 4. Confirm the transfer")
    assert not found[1].startswith(TITLE)


def test_tt_002_has_the_first_line_delete_a_site_and_gives_one_passage():
    """spec.md: "`tt-002` has the first line `Delete a site` and makes one passage"."""
    contents = articles()["tt-002"]["contents"]
    assert contents.split("\n", 1)[0] == "Delete a site"
    found = passages_line_pack("tt-002")
    assert len(found) == 1
    assert found[0].split("\n", 1)[0] == "Delete a site"


def test_the_questions_name_their_articles():
    """spec.md: "`ttq-001` names `tt-001`; `ttq-002` names `tt-002`"; the fields of a
    question (PROJECT.md, "Data")."""
    rows = question_rows()
    assert list(rows) == ["ttq-001", "ttq-002"]
    for row in rows.values():
        assert list(row) == ["question", "answer", "article_ids"]
        assert type(row["question"]) is str and row["question"]
        assert type(row["answer"]) is str and row["answer"]
    assert rows["ttq-001"]["article_ids"] == ["tt-001"]
    assert rows["ttq-002"]["article_ids"] == ["tt-002"]


def test_the_passages_of_the_two_indexes_are_those_of_the_rule():
    """data-model.md, consequences 1 and 2, on the example: three passages under each rule,
    numbered alike; only the second passage of `tt-001` differs, and every passage under
    `title-line-pack-v1` starts with its article's title."""
    plain, titled = index_of("line-pack-v1"), index_of("title-line-pack-v1")
    assert [(a, n) for a, n, _ in plain] == [("tt-001", 0), ("tt-001", 1), ("tt-002", 0)]
    assert [(a, n) for a, n, _ in titled] == [(a, n) for a, n, _ in plain]
    differing = [
        (a, n) for (a, n, one), (_, _, other) in zip(plain, titled, strict=True) if one != other
    ]
    assert differing == [("tt-001", 1)]
    assert titled[1][2] == f"{TITLE}\n{plain[1][2]}"
    assert titled[1][2].startswith(TITLE) and not plain[1][2].startswith(TITLE)


# =============================================================================================
# tests/data/sets/titled.json
# =============================================================================================


def test_the_question_set_titled_holds_both_questions_of_ttq():
    """spec.md: "The question set `titled` (golden): both questions of `ttq`", recorded as
    spec 2 records `harness` (specs/002-evaluation-harness/contracts/records.md, "A set whose
    rule draws"): the fingerprint of the part file, the draw `sha256-order-v1` with seed 1
    that takes both questions, the gold articles of each question, and the count."""
    file = SETS / "titled.json"
    data = (TITLED / "ttq.jsonl").read_bytes()
    expected = {
        "version": "titled",
        "role": "golden",
        "dataset": {
            "name": "titled",
            "revision": None,
            "parts": [{"name": "ttq", "rows": 2, "sha256": hashlib.sha256(data).hexdigest()}],
        },
        "rule": {
            "kind": "draw",
            "method": "sha256-order-v1",
            "seed": 1,
            "take": [{"part": "ttq", "questions": 2}],
        },
        "questions": [
            {"id": "ttq-001", "article_ids": ["tt-001"]},
            {"id": "ttq-002", "article_ids": ["tt-002"]},
        ],
        "count": 2,
    }
    assert read_json(file) == expected
    assert file.read_bytes() == canonical(expected), "the canonical form of spec 2"


# =============================================================================================
# tests/data/stand-in/ (the entries of spec 5)
# =============================================================================================

# data-model.md, the table of the entries added to `embedding.json`, in its order.
EMBEDDING_ROWS = [
    ("passage 0 of tt-001", [1, 0, 0, 0, 0, 0], 50),
    ("passage 1 of tt-001 under line-pack-v1", [0, 0, 1, 0, 0, 0], 50),
    ("passage 1 of tt-001 under title-line-pack-v1", [0.8, 0.6, 0, 0, 0, 0], 55),
    ("passage 0 of tt-002", [0, 1, 0, 0, 0, 0], 50),
    ("the question of ttq-001", [0.6, 0.8, 0, 0, 0, 0], 20),
    ("the question of ttq-002", [0, 1, 0, 0, 0, 0], 20),
]


def texts_of_the_table() -> list[str]:
    first, second = passages_line_pack("tt-001")
    (only,) = passages_line_pack("tt-002")
    rows = question_rows()
    return [
        first,
        second,
        f"{TITLE}\n{second}",
        only,
        rows["ttq-001"]["question"],
        rows["ttq-002"]["question"],
    ]


def embedding_entries() -> list[dict]:
    return read_json(STAND_IN / "embedding.json")["texts"]


def test_six_texts_follow_those_of_spec_3_in_the_order_of_the_table():
    """tasks.md, T005: six entries added to `embedding.json`, no existing entry changed; four
    passage texts, since the opening passages are the same under both rules, and the two
    questions."""
    entries = embedding_entries()
    assert len(entries) == TEXTS_OF_SPEC_3 + 6
    assert [entry["text"] for entry in entries[TEXTS_OF_SPEC_3:]] == texts_of_the_table()


@pytest.mark.parametrize("row", range(6), ids=[row[0] for row in EMBEDDING_ROWS])
def test_an_added_text_has_the_vector_and_the_tokens_of_the_table(row):
    """data-model.md, the table of `embedding.json`: six numbers each, and the tokens; the
    fields of an entry of spec 3's "Stand-in directory"."""
    _, vector, tokens = EMBEDDING_ROWS[row]
    entry = embedding_entries()[TEXTS_OF_SPEC_3 + row]
    assert list(entry) == ["text", "vector", "tokens"]
    assert entry["vector"] == vector and len(entry["vector"]) == 6
    assert entry["tokens"] == tokens and type(entry["tokens"]) is int


def test_the_titled_text_is_the_title_a_line_feed_and_the_second_passage():
    """tasks.md, T006: "the titled one equal to `Move a site to another account` + `"\\n"` +
    the second passage"."""
    titled = embedding_entries()[TEXTS_OF_SPEC_3 + 2]["text"]
    assert titled == "Move a site to another account" + "\n" + passages_line_pack("tt-001")[1]


def test_every_passage_of_both_indexes_and_every_question_has_a_text_in_the_stand_in():
    """A build of each index with the stand-in finds a vector for each of its passages, and a
    run finds a vector for each question (spec 3, "Stand-in directory": by the exact text)."""
    texts = {entry["text"] for entry in embedding_entries()}
    for rule in ("line-pack-v1", "title-line-pack-v1"):
        for article_id, number, text in index_of(rule):
            assert text in texts, f"{rule}: no stand-in text for passage {number} of {article_id}"
    for question, row in question_rows().items():
        assert row["question"] in texts, f"no stand-in text for {question}"


def test_no_added_text_fails_and_none_is_a_text_of_spec_3():
    entries = embedding_entries()
    added = entries[TEXTS_OF_SPEC_3:]
    assert not [entry for entry in added if "fails" in entry]
    of_spec_3 = {entry["text"] for entry in entries[:TEXTS_OF_SPEC_3]}
    assert not of_spec_3 & {entry["text"] for entry in added}


def generation_entries() -> list[dict]:
    return read_json(STAND_IN / "generation.json")["questions"]


def test_two_replies_follow_those_of_spec_3_one_for_each_question():
    """tasks.md, T005: two replies added to `generation.json`; data-model.md: one reply for
    each of the two questions, neither of them the sentence for "cannot answer", with the
    token counts of the existing entries (1,000 in and 100 out, as most of them)."""
    entries = generation_entries()
    assert len(entries) == REPLIES_OF_SPEC_3 + 2
    added = entries[REPLIES_OF_SPEC_3:]
    rows = question_rows()
    assert [entry["question"] for entry in added] == [
        rows["ttq-001"]["question"],
        rows["ttq-002"]["question"],
    ]
    no_answer = read_json(CONFIGS / "titled-a.json")["prompts"]["no_answer"]
    for entry in added:
        assert list(entry) == ["question", "text", "input_tokens", "output_tokens"]
        assert type(entry["text"]) is str and entry["text"]
        assert entry["text"].strip() != no_answer
        assert (entry["input_tokens"], entry["output_tokens"]) == (1000, 100)
        assert type(entry["input_tokens"]) is int and type(entry["output_tokens"]) is int


# =============================================================================================
# The similarities at k = 1 (data-model.md, the table "So the similarities at k = 1")
# =============================================================================================


def cosine(first, second) -> float:
    dot = sum(a * b for a, b in zip(first, second, strict=True))
    return dot / (math.sqrt(sum(a * a for a in first)) * math.sqrt(sum(b * b for b in second)))


def vector_of(text: str) -> list:
    (entry,) = [entry for entry in embedding_entries() if entry["text"] == text]
    return entry["vector"]


def ranked(question: str, rule: str) -> list[tuple[str, int, float]]:
    """The passages of the index of a rule for a question, most similar first; of equal
    similarity by article id and passage number (spec 3, FR-003)."""
    vector = vector_of(question_rows()[question]["question"])
    scored = [
        (article_id, number, cosine(vector, vector_of(text)))
        for article_id, number, text in index_of(rule)
    ]
    return sorted(scored, key=lambda item: (-item[2], item[0], item[1]))


# question -> rule -> the passages in order with their similarity, from data-model.md.
SIMILARITIES = {
    "ttq-001": {
        "line-pack-v1": [("tt-002", 0, 0.8), ("tt-001", 0, 0.6), ("tt-001", 1, 0.0)],
        "title-line-pack-v1": [("tt-001", 1, 0.96), ("tt-002", 0, 0.8), ("tt-001", 0, 0.6)],
    },
    "ttq-002": {
        "line-pack-v1": [("tt-002", 0, 1.0)],
        "title-line-pack-v1": [("tt-002", 0, 1.0), ("tt-001", 1, 0.6)],
    },
}


@pytest.mark.parametrize("rule", ["line-pack-v1", "title-line-pack-v1"])
@pytest.mark.parametrize("question", ["ttq-001", "ttq-002"])
def test_the_similarities_are_those_of_the_table(question, rule):
    """data-model.md: `ttq-001`: `tt-002` 0.8 > `tt-001`/0 0.6 > `tt-001`/1 0 with
    `titled-a`, and `tt-001`/1 0.96 > `tt-002` 0.8 > `tt-001`/0 0.6 with `titled-b`;
    `ttq-002`: `tt-002` 1.0 first in both, then `tt-001`/1 0.6 with `titled-b`. The first
    passage is ahead of the second by a margin, so k = 1 does not rest on the rule for equal
    similarity."""
    found = ranked(question, rule)
    expected = SIMILARITIES[question][rule]
    assert [(a, n) for a, n, _ in found[: len(expected)]] == [(a, n) for a, n, _ in expected]
    assert [s for _, _, s in found[: len(expected)]] == pytest.approx([s for *_, s in expected])
    assert found[0][2] > found[1][2] + 0.1


# question -> (the nearest article with titled-a, with titled-b), spec.md, "So with k = 1".
NEAREST_AT_K_1 = {"ttq-001": ("tt-002", "tt-001"), "ttq-002": ("tt-002", "tt-002")}


def all_found(gold: list[str], found: list[str]) -> int:
    """Spec 2's definition: 1 when every gold article is in the list."""
    return int(all(article in found for article in gold))


def test_the_comparison_gives_2_compared_0_left_out_1_gained_0_lost():
    """spec.md, SC-002 and AC-003: computed here from the vectors, by spec 2's pairwise
    comparison on `all_found` of the generation list, the run on `titled-a` first: 2
    compared, 0 left out, 1 gained (`ttq-001`), 0 lost."""
    gained, lost = [], []
    for question, row in question_rows().items():
        first, second = (
            [ranked(question, rule)[0][0]] for rule in ("line-pack-v1", "title-line-pack-v1")
        )
        assert (first[0], second[0]) == NEAREST_AT_K_1[question]
        before, after = all_found(row["article_ids"], first), all_found(row["article_ids"], second)
        if (before, after) == (0, 1):
            gained.append(question)
        if (before, after) == (1, 0):
            lost.append(question)
    assert (len(question_rows()), gained, lost) == (2, ["ttq-001"], [])


def test_with_titled_b_the_nearest_passage_of_ttq_001_is_the_second_of_tt_001():
    """spec.md, AC-003: "the entry of `ttq-001` has the retrieved item `tt-001` with
    `passage_no` 1"."""
    article_id, number, _ = ranked("ttq-001", "title-line-pack-v1")[0]
    assert (article_id, number) == ("tt-001", 1)


# =============================================================================================
# tests/data/configs/titled-a.json and titled-b.json
# =============================================================================================


def leaves(document: dict, path: str = "") -> dict[str, object]:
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
    only one of them has; JSON values compared as JSON."""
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


# spec.md, the table of the example data: file -> (source, the changed fields).
CONFIG_ROWS = {
    "titled-a": ("harness", {"name": "titled-a", "index": "titled-a", "retrieval.top_k": 1}),
    "titled-b": ("titled-a", {"name": "titled-b", "index": "titled-b"}),
}


@pytest.mark.parametrize("name", CONFIG_ROWS)
def test_a_config_of_spec_5_is_written_as_a_config_is_written(name):
    """Spec 3's contracts/records.md, "Pipeline config": two spaces, a final line feed."""
    data = (CONFIGS / f"{name}.json").read_bytes()
    assert b"\r" not in data
    assert data == canonical(json.loads(data.decode("utf-8")))


@pytest.mark.parametrize("name", CONFIG_ROWS)
def test_a_config_of_spec_5_differs_from_its_source_in_the_fields_of_its_row_only(name):
    """spec.md: `titled-a.json` is `harness.json` with `name` `titled-a`, `index` `titled-a`
    and k = 1; `titled-b.json` is `titled-a.json` with `name` `titled-b` and `index`
    `titled-b`. The keys in the order of the source."""
    source, changes = CONFIG_ROWS[name]
    config, original = read_json(CONFIGS / f"{name}.json"), read_json(CONFIGS / f"{source}.json")
    found = differing(original, config)
    assert sorted(found) == sorted(changes)
    for path, value in changes.items():
        assert found[path][1] == value and type(found[path][1]) is type(value), path
    assert list(config) == list(original)
    for key, value in original.items():
        if isinstance(value, dict):
            assert list(config[key]) == list(value), key


def test_the_two_configs_differ_in_index_alone():
    """AC-003: the second run names the first as its baseline and is recorded with the
    changed parameter `index`; without `name`, which stands outside `config` of a run record,
    the two configs differ in `index` only, from `titled-a` to `titled-b`."""
    found = differing(read_json(CONFIGS / "titled-a.json"), read_json(CONFIGS / "titled-b.json"))
    found.pop("name")
    assert found == {"index": ("titled-a", "titled-b")}

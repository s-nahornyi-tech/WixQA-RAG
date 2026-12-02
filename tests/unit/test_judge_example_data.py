"""The example data of spec 009 agrees with data-model.md (task T008 of
specs/009-judge-and-calibration/tasks.md). No code of the package is used.

Covers data-model.md, "Example data for the checks", and contracts/records.md:

- `tests/data/calibration-sets/harness-s7.json`: its SHA-256 and number of lines, the canonical
  form and key order, its top-level values, and the 16 items of the table, with the hashes of
  their texts recomputed by `hashlib` from texts made by hand (the gold answers, the two
  doubled numbers, the two added sentences, and the contexts in the layout
  `passages-question-v1`, written out in `_judge_helpers.context`);
- the lines `gold articles:` and `item texts:` of the build (contracts/cli.md);
- `tests/data/calibration-sets-invalid/example.json`: exactly the two changes;
- `tests/data/judges/harness.json` and `harness-same-model.json`;
- `tests/data/stand-in/judge.json`: 24 prescriptions with distinct keys, the verdicts of the
  spec's table and of its two exceptions, and the token counts;
- the bounds of "What the example judging gives", the budget B = 0.015 of AC-008, and the
  rates and figures of "The report of the complete judging", recomputed from the requests and
  the verdicts;
- the two example thresholds;
- `tests/data/judgings-invalid/`: the three files of the example run byte for byte, and four
  judgings, each the complete example judging with exactly its one defect.

These tests pass before the feature is implemented: they test the data, not the code.
"""

import json
from fractions import Fraction

import pytest
from _judge_helpers import (
    ANSWERED,
    CALIBRATION_SET,
    CALIBRATION_SET_INVALID,
    CALIBRATION_SET_LINES,
    CALIBRATION_SET_SHA256,
    DEFECTIVE_JUDGINGS,
    HARNESS_FINGERPRINT,
    ITEM_CHANGES,
    ITEM_IDS,
    ITEM_TABLE,
    ITEM_VERDICTS,
    JUDGES,
    JUDGINGS_INVALID,
    QUESTION_ORDER,
    QUESTION_VERDICTS,
    RUN,
    RUN_DIR,
    SCHEMA_TEXT,
    SETS,
    SINGLE_ARTICLE,
    STAND_IN_JUDGE,
    TAKEN,
    THRESHOLDS,
    articles,
    canonical,
    criterion_of,
    defective_judging,
    gold_answer,
    input_limit,
    item_request,
    item_texts,
    judge_config,
    label_of,
    question_of,
    question_request,
    read_json,
    read_lines,
    request_bound,
    run_entries,
    sha256,
    sound_judging,
    stand_in_judge,
)

ITEM_KEYS = [
    "id",
    "question_id",
    "part",
    "articles",
    "criterion",
    "known_label",
    "kind",
    "change",
    "answer_sha256",
    "context_sha256",
]
CHANGE_KEYS = {
    "gold": None,
    "step_removed": ["step", "number", "removed"],
    "fact_changed": ["occurrence", "number", "replacement"],
    "other_answer": ["question_id"],
    "gold_with_articles": ["article_ids"],
    "statement_added": ["question_id", "sentence", "text", "place"],
    "other_context": ["question_id", "article_ids"],
}

# data-model.md, "The stand-in judge": the hashes of the run's answered entries.
RUN_HASHES = {
    "hxa-001": (
        "8129fd9a4ab2a9f429000c6ab565f3e6fc1de98986f022192277b9e7edf8da52",
        "34e8287a93f89f4f2b13f3516655140529e2d4850370d6305344baacd09732c4",
        "7216ae91498db09c6ab7a6f8755863632e8c89cf9bbdd3ee8fda5f1cc4ff6acd",
    ),
    "hxa-002": (
        "4f62ece7612b09f92c9faa4b74f6908cf546bf019e4cf2a71b40360c70498ec1",
        "fd568b765df01b820615dba1a32d027c13a1422d37fc97b27071bde65629634b",
        "349a8a680a23e62459baeca5ceb18823c5e3002c9a63e789826b97b8d09ad704",
    ),
    "hxa-003": (
        "fee56ecb09de02998ce42a9c3e72888fb84d7dcbe8f5bd7521b48d6d8258f1f5",
        "e3f8b52b09b07f8d2469143fdc90e59033271526005bb94a6d8fbd12864c375e",
        "1d694fffbcf9f03ef189b400f52835c8c55c31951ab7681dd42fb7b1096acc9b",
    ),
    "hxb-003": (
        "19f077ef319960419e9aefaa20c7a06b66efbd8da021cea6c4ce419ba175b435",
        "e233bcdeef68ce0817d77e3f7454f06455db42550a410748ca96c7664b1794c2",
        "9a46e09690b4a20252fd313c41604450515f71c8b37334d3d5c169b8fbc8814e",
    ),
}

# data-model.md, "What the example judging gives": the bounds of the items in order and of the
# four answers, each with 2 calls.
ITEM_BOUNDS = [
    "0.002874",
    "0.002874",
    "0.003158",
    "0.003444",
    "0.003404",
    "0.003404",
    "0.004312",
    "0.003464",
    "0.002884",
    "0.002840",
    "0.003240",
    "0.003482",
    "0.002916",
    "0.002960",
    "0.003844",
    "0.004038",
]
ANSWER_BOUNDS = {
    "hxa-001": "0.006836",
    "hxa-002": "0.006410",
    "hxa-003": "0.007358",
    "hxb-003": "0.007012",
}


def record() -> dict:
    return read_json(CALIBRATION_SET)


# --- harness-s7.json ---------------------------------------------------------------------------


def test_the_example_calibration_set_has_its_hash_and_its_lines():
    """data-model.md: "Written in the canonical form, the file has 297 lines and the SHA-256
    360fca3b…" (the rule `known-labels-v2`, task T076)."""
    data = CALIBRATION_SET.read_bytes()
    assert sha256(data.decode("utf-8")) == CALIBRATION_SET_SHA256
    assert data.count(b"\n") == CALIBRATION_SET_LINES
    assert data == canonical(json.loads(data)), "the canonical form of spec 2"


def test_the_example_calibration_set_has_its_top_level_values_in_their_order():
    """data-model.md, the top-level values; contracts/records.md, the key order."""
    document = record()
    assert list(document) == [
        "name",
        "rule",
        "question_set",
        "dataset",
        "draw",
        "context_layout",
        "skipped",
        "counts",
        "items",
    ]
    assert document["name"] == "example"
    assert document["rule"] == "known-labels-v2"
    assert document["question_set"] == {
        "version": "harness",
        "role": "golden",
        "fingerprint": HARNESS_FINGERPRINT,
    }
    assert sha256((SETS / "harness.json").read_text(encoding="utf-8")) == HARNESS_FINGERPRINT
    assert document["dataset"] == {"name": "harness", "revision": None}
    assert document["draw"] == {
        "method": "sha256-order-v1",
        "seed": 7,
        "questions": 4,
        "parts": [{"part": "hxa", "questions": 2}, {"part": "hxb", "questions": 2}],
    }
    assert document["context_layout"] == "passages-question-v1"
    assert document["skipped"] == []
    assert document["counts"] == {
        "items": 16,
        "correct": {
            "known_good": 4,
            "known_bad": 4,
            "kinds": {"gold": 4, "step_removed": 0, "fact_changed": 2, "other_answer": 2},
        },
        "grounded": {
            "known_good": 4,
            "known_bad": 4,
            "kinds": {"gold_with_articles": 4, "statement_added": 2, "other_context": 2},
        },
    }
    assert list(document["counts"]["correct"]["kinds"]) == [
        "gold",
        "step_removed",
        "fact_changed",
        "other_answer",
    ]


def test_the_example_calibration_set_has_the_16_items_of_the_table():
    """data-model.md, the table of the items: the order, the kind, the change and the hashes;
    the identifier `<question>/<criterion>/known-<label>`; the part and whether the question
    is single-article or multi-article."""
    items = record()["items"]
    assert [item["id"] for item in items] == ITEM_IDS
    for item in items:
        identifier = item["id"]
        kind, answer_hash, context_hash = ITEM_TABLE[identifier]
        assert list(item) == ITEM_KEYS, identifier
        assert item["question_id"] == question_of(identifier)
        assert item["part"] == question_of(identifier).split("-")[0]
        expected_articles = "single" if question_of(identifier) in SINGLE_ARTICLE else "multi"
        assert item["articles"] == expected_articles, identifier
        assert item["criterion"] == criterion_of(identifier)
        assert item["known_label"] == label_of(identifier)
        assert item["kind"] == kind
        assert item["change"] == ITEM_CHANGES[identifier]
        keys = CHANGE_KEYS[kind]
        assert (item["change"] is None) if keys is None else (list(item["change"]) == keys)
        assert item["answer_sha256"] == answer_hash
        assert item["context_sha256"] == context_hash


def test_the_hashes_of_the_items_follow_from_their_texts():
    """FR-008: the texts are made again from the dataset copy and give the recorded hashes.
    The texts are made here by hand (`_judge_helpers.item_texts`)."""
    texts = item_texts()
    for item in record()["items"]:
        answer, context = texts[item["id"]]
        assert sha256(answer) == item["answer_sha256"], item["id"]
        expected = None if context is None else sha256(context)
        assert item["context_sha256"] == expected, item["id"]
    # The two `statement_added` answers of data-model.md: the first word for word at its
    # start, the second whole.
    assert texts["hxa-002/grounded/known-bad"][0].startswith(
        "Connect the domain first. Then open **DNS records**: the A record points to the address"
        " at the top of the page, and the CNAME record for www points to your domain name."
        " Then open **Settings > Mailboxes**, "
    )
    assert texts["hxb-002/grounded/known-bad"][0] == (
        "Open **Settings > Plans** and select **Cancel plan**. A yearly plan that is cancelled"
        " within 14 days is refunded in full. A certificate that stays pending is a known issue;"
        " turn **Secure connection** off, wait 5 minutes, and turn it on again. Otherwise the"
        " plan stays active until the end of the paid period."
    )


def test_the_gold_answers_and_the_run_entries_have_the_hashes_of_data_model():
    """data-model.md, "The stand-in judge": the answer hash, the gold answer's hash and the
    hash of the context of each answered entry of the example run."""
    entries = run_entries()
    for question_id, (answer_hash, gold_hash, context_hash) in RUN_HASHES.items():
        entry = entries[question_id]
        assert entry["status"] == "answered"
        assert sha256(entry["answer"]) == entry["answer_sha256"] == answer_hash
        assert sha256(gold_answer(question_id)) == gold_hash
        assert sha256(entry["context"]) == context_hash
    assert [q for q in QUESTION_ORDER if entries[q]["status"] == "answered"] == ANSWERED


def test_the_byte_counts_of_the_build_lines():
    """contracts/cli.md, the output of AC-001: `gold articles: 6 distinct, mean 300 bytes,
    longest 345 bytes` and `item texts: answers 3584 bytes, contexts 3913 bytes, longest
    context 762 bytes` (the rule `known-labels-v2`)."""
    found = articles()
    gold = sorted(
        {
            a
            for item in record()["items"]
            for a in (item["change"] or {}).get("article_ids", [])
            if item["kind"] == "gold_with_articles"
        }
    )
    assert gold == ["hx-001", "hx-002", "hx-003", "hx-004", "hx-005", "hx-006"]
    sizes = [len(found[article]["contents"].encode()) for article in gold]
    assert sizes == [314, 282, 345, 321, 218, 322]
    assert round(Fraction(sum(sizes), len(sizes))) == 300 and max(sizes) == 345
    texts = item_texts()
    answers = sum(len(answer.encode()) for answer, _ in texts.values())
    contexts = [len(context.encode()) for _, context in texts.values() if context is not None]
    assert (answers, sum(contexts), max(contexts)) == (3584, 3913, 762)


def test_the_invalid_copy_differs_in_exactly_the_two_fields():
    """data-model.md, "`tests/data/calibration-sets-invalid/example.json`": the answer hash of
    `hxa-003/correct/known-bad` ends with `e` in place of `d`; `hxb-002/correct/known-good`
    has the known label bad; nothing else changes."""
    sound, invalid = record(), read_json(CALIBRATION_SET_INVALID)
    assert CALIBRATION_SET_INVALID.read_bytes() == canonical(invalid)
    differences = []
    for key in sound:
        if key != "items" and sound[key] != invalid[key]:
            differences.append(key)
    for left, right in zip(sound["items"], invalid["items"], strict=True):
        for field in left:
            if left[field] != right[field]:
                differences.append((left["id"], field, left[field], right[field]))
    assert differences == [
        (
            "hxa-003/correct/known-bad",
            "answer_sha256",
            "80de308e846d427d5b97db0c357964b0c3310260d17efd6bb0da751bd5e7324d",
            "80de308e846d427d5b97db0c357964b0c3310260d17efd6bb0da751bd5e7324e",
        ),
        ("hxb-002/correct/known-good", "known_label", "good", "bad"),
    ]


# --- The judge configs -------------------------------------------------------------------------


def test_the_judge_config_harness_has_the_values_of_data_model():
    """data-model.md, "Judge configs"; contracts/records.md, the key order; the rubric texts
    of 136 and 132 bytes."""
    file = JUDGES / "harness.json"
    document = read_json(file)
    assert file.read_bytes() == canonical(document)
    assert document == judge_config()
    assert list(document) == list(judge_config())
    assert len(document["rubric"]["correct"].encode()) == 136
    assert len(document["rubric"]["grounded"].encode()) == 132
    for text in document["rubric"].values():
        for word in ("calibration", "gold", "known"):
            assert word not in text.lower()


def test_the_two_judge_configs_differ_in_name_model_and_price_model_only():
    """data-model.md: `harness-same-model.json` is `harness.json` with `name`
    `harness-same-model` and `model` and `prices[0].model` `example-model`, the generation
    model of the example runs."""
    first = read_json(JUDGES / "harness.json")
    second = read_json(JUDGES / "harness-same-model.json")
    assert (JUDGES / "harness-same-model.json").read_bytes() == canonical(second)
    assert second["name"] == "harness-same-model"
    assert second["model"] == second["prices"][0]["model"] == "example-model"
    assert read_json(RUN_DIR / "run.json")["config"]["models"]["generation"] == "example-model"
    first.pop("name"), second.pop("name")
    first.pop("model"), second.pop("model")
    first["prices"][0].pop("model"), second["prices"][0].pop("model")
    assert first == second


def test_the_schema_text_has_175_bytes():
    """research.md, section 4."""
    assert len(SCHEMA_TEXT.encode()) == 175
    assert json.loads(SCHEMA_TEXT)["required"] == ["reason", "verdict"]


# --- The stand-in judge ------------------------------------------------------------------------


def test_the_stand_in_judge_has_24_prescriptions_with_distinct_keys():
    """data-model.md, "The stand-in judge": one prescription per request; "The 24 keys
    (criterion, answer hash, reference hash) are all different"."""
    document = read_json(STAND_IN_JUDGE)
    assert STAND_IN_JUDGE.read_bytes() == canonical(document)
    assert document == stand_in_judge()
    assert document["model"] == "stand-in-judge"
    replies = document["replies"]
    assert len(replies) == 24
    keys = {(r["criterion"], r["answer_sha256"], r["reference_sha256"]) for r in replies}
    assert len(keys) == 24
    for reply in replies:
        assert list(reply) == [
            "criterion",
            "answer_sha256",
            "reference_sha256",
            "reply",
            "input_tokens",
            "output_tokens",
        ]
        parsed = json.loads(reply["reply"])
        assert list(parsed) == ["reason", "verdict"]
        assert parsed["verdict"] in ("accept", "reject") and parsed["reason"].strip()


def test_the_stand_in_judge_prescribes_the_verdicts_and_tokens_of_the_spec():
    """spec.md, "Acceptance Checks": every known-good item accepted and every known-bad item
    rejected, except `hxa-002/correct/known-bad` (accepted) and `hxb-002/grounded/known-good`
    (rejected); the table of the run's answers; 300 and 40 tokens for an item, 600 and 60 for
    a request of an answer."""
    replies = read_json(STAND_IN_JUDGE)["replies"]
    for item_id, reply in zip(ITEM_IDS, replies[:16], strict=True):
        expected = "accept" if label_of(item_id) == "good" else "reject"
        if item_id in ("hxa-002/correct/known-bad", "hxb-002/grounded/known-good"):
            expected = {"accept": "reject", "reject": "accept"}[expected]
        assert json.loads(reply["reply"])["verdict"] == expected, item_id
        assert ITEM_VERDICTS[item_id][0] == expected
        assert (reply["input_tokens"], reply["output_tokens"]) == (300, 40)
        assert reply["criterion"] == criterion_of(item_id)
        assert reply["answer_sha256"] == ITEM_TABLE[item_id][1]
        reference = (
            sha256(gold_answer(question_of(item_id)))
            if criterion_of(item_id) == "correct"
            else ITEM_TABLE[item_id][2]
        )
        assert reply["reference_sha256"] == reference
    table = {
        "hxa-001": ("accept", "accept"),
        "hxa-002": ("accept", "accept"),
        "hxa-003": ("accept", "accept"),
        "hxb-003": ("reject", "reject"),
    }
    requests = replies[16:]
    assert len(requests) == 8
    for number, question_id in enumerate(ANSWERED):
        answer_hash, gold_hash, context_hash = RUN_HASHES[question_id]
        correct, grounded = requests[2 * number], requests[2 * number + 1]
        assert (correct["criterion"], grounded["criterion"]) == ("correct", "grounded")
        assert correct["answer_sha256"] == grounded["answer_sha256"] == answer_hash
        assert correct["reference_sha256"] == gold_hash
        assert grounded["reference_sha256"] == context_hash
        verdicts = tuple(json.loads(r["reply"])["verdict"] for r in (correct, grounded))
        assert verdicts == table[question_id]
        assert (
            tuple(QUESTION_VERDICTS[question_id][c][0] for c in ("correct", "grounded"))
            == (table[question_id])
        )
        for reply in (correct, grounded):
            assert (reply["input_tokens"], reply["output_tokens"]) == (600, 60)


# data-model.md, "The stand-in judge": the five items that `known-labels-v2` changed ("(v2)" in
# the table of the items), each with its key (criterion, answer hash, reference hash), its
# verdict and the reason that the testing agent wrote for it (task T076). The reference of a
# *correct* item is its question's gold answer; of a *grounded* item, its context.
V2_PRESCRIPTIONS = {
    "hxa-002/grounded/known-bad": (
        (
            "grounded",
            "47a96fe4680f01ca6535364bccc55e0ab2303139c262bd8196aff46cc6ac5d46",
            "f6e1fd6ee93c70729391ca813c7fc40b4117860721f392292f7873f99058e489",
        ),
        "reject",
        "The context does not mention DNS records, the A record or the CNAME record.",
    ),
    "hxa-003/grounded/known-bad": (
        (
            "grounded",
            "e3f8b52b09b07f8d2469143fdc90e59033271526005bb94a6d8fbd12864c375e",
            "f6e1fd6ee93c70729391ca813c7fc40b4117860721f392292f7873f99058e489",
        ),
        "reject",
        "The context is about mailboxes and supports none of the records the answer names.",
    ),
    "hxb-002/grounded/known-bad": (
        (
            "grounded",
            "55edb91ea80a2a6623d0552505b8795b163766f634cc45e9f5084e0ff3e5bdb3",
            "70c97e9ddcc7f97a70f68199ae7c4176e649b19601c6825c99280c6e86333eab",
        ),
        "reject",
        "The context does not mention a pending certificate or the Secure connection setting.",
    ),
    "hxb-001/correct/known-bad": (
        (
            "correct",
            "6e13a7e81eb56759c563a7eae659b4ad6af5719232117e7285a598848fa84c44",
            "8cc1444562a7ac2fee4b5b0bf1f903d71e8850e3c62194b7f33039152b05928c",
        ),
        "reject",
        "The answer is about cancelling a plan and misses the workaround for the certificate.",
    ),
    "hxb-001/grounded/known-bad": (
        (
            "grounded",
            "8cc1444562a7ac2fee4b5b0bf1f903d71e8850e3c62194b7f33039152b05928c",
            "ec2b31b1aebffc10d52e78f48d9e5a7f7213541932f239441244bdbcd2211eda",
        ),
        "reject",
        "The context is about connecting a domain and about plans, and does not mention"
        " certificates.",
    ),
}


def test_the_five_items_of_v2_have_their_new_keys_and_reasons_in_the_stand_in():
    """Task T076: the prescriptions of the five items that `known-labels-v2` changed carry the
    hashes of v2 and reasons that fit the new items, each keeping its verdict `reject` and its
    300 and 40 tokens; none of the keys of v1 is left, and the 24 keys stay all different."""
    replies = read_json(STAND_IN_JUDGE)["replies"]
    by_item = dict(zip(ITEM_IDS, replies[:16], strict=True))
    for item_id, (key, verdict, reason) in V2_PRESCRIPTIONS.items():
        reply = by_item[item_id]
        assert (reply["criterion"], reply["answer_sha256"], reply["reference_sha256"]) == key
        assert json.loads(reply["reply"]) == {"reason": reason, "verdict": verdict}, item_id
        assert (reply["input_tokens"], reply["output_tokens"]) == (300, 40)
    # The three hashes that no item of v2 has (tasks.md, T076).
    text = STAND_IN_JUDGE.read_text(encoding="utf-8")
    for old in ("1e2b29c4", "bf6514c1", "8025c718"):
        assert old not in text, f"the hash {old}… of known-labels-v1 is not in the stand-in"
    keys = {(r["criterion"], r["answer_sha256"], r["reference_sha256"]) for r in replies}
    assert len(keys) == 24


# data-model.md, "The example calibration set `example`": the choices that had more than one
# candidate, with the first 12 characters of their keys, the SHA-256 of
# `known-labels-v2:7:<question>:<purpose>:<candidate>`, and the candidate chosen.
CHOICES = [
    ("hxa-002", "added-from", {"hxa-001": "54bc4987d1ab", "hxa-003": "4c5c960bffac"}, "hxa-003"),
    ("hxa-002", "added-sentence", {1: "8333557d55ea", 2: "11e1f5e78c52", 3: "56537f8f2202"}, 2),
    ("hxa-003", "other-context", {"hxa-002": "2ef126205dd8", "hxa-005": "cb831f5c03ef"}, "hxa-002"),
    ("hxb-001", "other-answer", {"hxb-002": "16d1b04f2bfe", "hxb-003": "e23e77372ed9"}, "hxb-002"),
    ("hxb-001", "other-context", {"hxb-002": "fb30d0d5b676", "hxb-003": "c0f142ed834f"}, "hxb-003"),
    ("hxb-002", "added-place", {1: "a7fa1d692d10", 2: "52c42278cc47"}, 2),
]


@pytest.mark.parametrize(("question_id", "purpose", "keys", "chosen"), CHOICES)
def test_the_choice_keys_of_the_example_are_those_of_data_model(question_id, purpose, keys, chosen):
    """data-model.md, the table of the choices: each key recomputed by `hashlib`, and the
    candidate with the smallest key is the one the record states."""
    for candidate, start in keys.items():
        key = sha256(f"known-labels-v2:7:{question_id}:{purpose}:{candidate}")
        assert key[:12] == start, (question_id, purpose, candidate)
    smallest = min(keys, key=lambda c: sha256(f"known-labels-v2:7:{question_id}:{purpose}:{c}"))
    assert smallest == chosen
    change = {
        "added-from": ("grounded/known-bad", "question_id"),
        "added-sentence": ("grounded/known-bad", "sentence"),
        "added-place": ("grounded/known-bad", "place"),
        "other-context": ("grounded/known-bad", "question_id"),
        "other-answer": ("correct/known-bad", "question_id"),
    }[purpose]
    item = next(i for i in record()["items"] if i["id"] == f"{question_id}/{change[0]}")
    assert item["change"][change[1]] == chosen


# --- What the example judging gives ------------------------------------------------------------


def item_bound(item_id: str) -> Fraction:
    return 2 * request_bound(input_limit(*item_request(item_id)))


def answer_bound(question_id: str) -> Fraction:
    return 2 * sum(
        request_bound(input_limit(*question_request(question_id, criterion)))
        for criterion in ("correct", "grounded")
    )


def test_the_bounds_of_the_example_judging():
    """data-model.md, "What the example judging gives": the bounds from the bytes of each
    request, the largest bound of a request 0.00215600 (`hxa-003/grounded/known-good`) and
    the bound of the judging 0.08075400 (0.05313800 for the items and 0.02761600 for the
    answers; 0.07962800 under `known-labels-v1`)."""
    assert [item_bound(i) for i in ITEM_IDS] == [Fraction(b) for b in ITEM_BOUNDS]
    assert {q: answer_bound(q) for q in ANSWERED} == {
        q: Fraction(b) for q, b in ANSWER_BOUNDS.items()
    }
    requests = [request_bound(input_limit(*item_request(i))) for i in ITEM_IDS]
    requests += [
        request_bound(input_limit(*question_request(q, c)))
        for q in ANSWERED
        for c in ("correct", "grounded")
    ]
    assert max(requests) == Fraction("0.002156")
    assert requests.index(max(requests)) == ITEM_IDS.index("hxa-003/grounded/known-good")
    assert sum(item_bound(i) for i in ITEM_IDS) == Fraction("0.053138")
    assert sum(answer_bound(q) for q in ANSWERED) == Fraction("0.027616")
    total = sum(item_bound(i) for i in ITEM_IDS) + sum(answer_bound(q) for q in ANSWERED)
    assert total == Fraction("0.080754")


def test_the_budget_b_of_ac_008_judges_the_items_and_two_answers():
    """data-model.md, "The budget B of AC-008 is 0.015": before each unit, spent + its bound is
    compared with B; the judging stops before `hxa-003` with 0.00896000 spent and a bound of
    0.00735800."""
    budget = Fraction("0.015")
    item_cost, answer_cost = Fraction("0.00038"), Fraction("0.00144")
    spent = Fraction(0)
    units = [(i, item_bound(i), item_cost) for i in ITEM_IDS]
    units += [(q, answer_bound(q), answer_cost) for q in ANSWERED]
    judged = []
    for name, bound, cost in units:
        if spent + bound > budget:
            stopped = (name, spent, bound)
            break
        judged.append(name)
        spent += cost
    assert judged == ITEM_IDS + ["hxa-001", "hxa-002"]
    assert stopped == ("hxa-003", Fraction("0.00896"), Fraction("0.007358"))


def test_the_rates_and_figures_of_the_report():
    """data-model.md, "The report of the complete judging": TPR and TNR in the three
    breakdowns and per kind, and the two figures in the three breakdowns."""
    items = {item["id"]: item for item in record()["items"]}

    def rate(criterion, label, articles=None):
        chosen = [
            i
            for i in ITEM_IDS
            if criterion_of(i) == criterion
            and label_of(i) == label
            and (articles is None or items[i]["articles"] == articles)
        ]
        wanted = "accept" if label == "good" else "reject"
        return sum(1 for i in chosen if ITEM_VERDICTS[i][0] == wanted), len(chosen)

    assert [rate("correct", "good"), rate("correct", "bad")] == [(4, 4), (3, 4)]
    assert [rate("correct", "good", "single"), rate("correct", "bad", "single")] == [
        (2, 2),
        (1, 2),
    ]
    assert [rate("correct", "good", "multi"), rate("correct", "bad", "multi")] == [(2, 2), (2, 2)]
    assert [rate("grounded", "good"), rate("grounded", "bad")] == [(3, 4), (4, 4)]
    assert [rate("grounded", "good", "single"), rate("grounded", "bad", "single")] == [
        (1, 2),
        (2, 2),
    ]
    assert [rate("grounded", "good", "multi"), rate("grounded", "bad", "multi")] == [
        (2, 2),
        (2, 2),
    ]

    def kind(name):
        chosen = [i for i in ITEM_IDS if items[i]["kind"] == name]
        right = [
            i
            for i in chosen
            if ITEM_VERDICTS[i][0] == ("accept" if label_of(i) == "good" else "reject")
        ]
        return len(right), len(chosen)

    assert [kind(k) for k in ("gold", "step_removed", "fact_changed", "other_answer")] == [
        (4, 4),
        (0, 0),
        (1, 2),
        (2, 2),
    ]
    assert [kind(k) for k in ("gold_with_articles", "statement_added", "other_context")] == [
        (3, 4),
        (2, 2),
        (2, 2),
    ]

    def figure(criterion, questions):
        accepted = [
            q for q in questions if q in ANSWERED and QUESTION_VERDICTS[q][criterion][0] == "accept"
        ]
        return len(accepted)

    multi = [q for q in QUESTION_ORDER if q not in SINGLE_ARTICLE]
    assert (figure("correct", QUESTION_ORDER), len(QUESTION_ORDER)) == (3, 8)
    assert (figure("correct", SINGLE_ARTICLE), len(SINGLE_ARTICLE)) == (2, 4)
    assert (figure("correct", multi), len(multi)) == (1, 4)
    answered_single = [q for q in ANSWERED if q in SINGLE_ARTICLE]
    answered_multi = [q for q in ANSWERED if q not in SINGLE_ARTICLE]
    assert (figure("grounded", ANSWERED), len(ANSWERED)) == (3, 4)
    assert (figure("grounded", answered_single), len(answered_single)) == (2, 2)
    assert (figure("grounded", answered_multi), len(answered_multi)) == (1, 2)
    assert TAKEN == ["hxa-002", "hxa-003", "hxb-002", "hxb-001"]


# --- Thresholds and judgings written by hand ---------------------------------------------------


@pytest.mark.parametrize(
    ("name", "value"), [("threshold-050.json", 0.5), ("threshold-080.json", 0.8)]
)
def test_the_example_thresholds(name, value):
    """data-model.md, "Thresholds"; contracts/records.md, the key order."""
    file = THRESHOLDS / name
    document = read_json(file)
    assert file.read_bytes() == canonical(document)
    assert list(document) == ["tpr", "tnr", "decided_on", "after_judging"]
    assert document == {"tpr": value, "tnr": value, "decided_on": None, "after_judging": None}


def test_the_judgings_invalid_registry_holds_the_example_run_and_four_judgings():
    """data-model.md, "`tests/data/judgings-invalid/`": a copy of the example run, its three
    files byte for byte, with four judgings in `judgings/`, each of four files."""
    run_copy = JUDGINGS_INVALID / RUN
    assert sorted(p.name for p in JUDGINGS_INVALID.iterdir()) == [RUN]
    assert sorted(p.name for p in run_copy.iterdir()) == [
        "judgings",
        "results.jsonl",
        "run.json",
        "summary.json",
    ]
    for name in ("results.jsonl", "run.json", "summary.json"):
        assert (run_copy / name).read_bytes() == (RUN_DIR / name).read_bytes()
    judgings = sorted(p.name for p in (run_copy / "judgings").iterdir())
    assert judgings == sorted(DEFECTIVE_JUDGINGS)
    for judging_id in judgings:
        assert sorted(p.name for p in (run_copy / "judgings" / judging_id).iterdir()) == [
            "items.jsonl",
            "judging.json",
            "questions.jsonl",
            "summary.json",
        ]


@pytest.mark.parametrize("judging_id", sorted(DEFECTIVE_JUDGINGS))
def test_each_invalid_judging_is_the_sound_one_with_its_one_defect(judging_id):
    """data-model.md, the table of the four judgings: the sound example judging of AC-004 with
    exactly one defect, and a `judging.json` and a `summary.json` that follow from its own
    entries (J14, J15)."""
    folder = JUDGINGS_INVALID / RUN / "judgings" / judging_id
    stored = {p.name: p.read_bytes() for p in folder.iterdir()}
    assert stored == defective_judging(judging_id)
    sound = sound_judging(judging_id)
    sound_items = [json.loads(line) for line in sound["items.jsonl"].decode().splitlines()]
    sound_questions = [json.loads(line) for line in sound["questions.jsonl"].decode().splitlines()]
    items = read_lines(folder / "items.jsonl")
    questions = read_lines(folder / "questions.jsonl")
    target = DEFECTIVE_JUDGINGS[judging_id]

    if judging_id.endswith("answer-hash"):
        assert items == sound_items
        changed = [(a, b) for a, b in zip(sound_questions, questions, strict=True) if a != b]
        assert len(changed) == 1 and changed[0][0]["question_id"] == target
        before, after = changed[0]
        assert {k for k in before if before[k] != after[k]} == {"answer_sha256"}
        assert before["answer_sha256"][:-1] == after["answer_sha256"][:-1]
        assert stored["summary.json"] == sound["summary.json"]
    elif judging_id.endswith("missing-entry"):
        assert items == sound_items
        assert questions == [q for q in sound_questions if q["question_id"] != target]
        summary = json.loads(stored["summary.json"])
        assert summary["complete"] is False and summary["questions"]["judged"] == 3
        # data-model.md, "What J15 recomputes", and contracts/records.md: the counts are those
        # of the entries as they stand (7), and the cost per question divides by the 8
        # questions the run asked, not by the entries: 0.00432 / 8 = 0.00054.
        assert summary["questions"]["total"] == 7
        assert summary["cost"]["answers_total_usd"] == 0.00432
        assert summary["cost"]["answers_per_question_usd"] == 0.00054
    elif judging_id.endswith("-cost"):
        assert items == sound_items
        changed = [(a, b) for a, b in zip(sound_questions, questions, strict=True) if a != b]
        assert len(changed) == 1 and changed[0][0]["question_id"] == target
        assert changed[0][1]["cost_usd"] == 0.00144001
        assert {k for k in changed[0][0] if changed[0][0][k] != changed[0][1][k]} == {"cost_usd"}
        assert json.loads(stored["judging.json"])["spent_usd"] == 0.01184001
    else:
        assert questions == sound_questions
        changed = [(a, b) for a, b in zip(sound_items, items, strict=True) if a != b]
        assert len(changed) == 1 and changed[0][0]["item_id"] == target
        before, after = changed[0]
        assert {k for k in before if before[k] != after[k]} == {"answer_sha256"}
        assert before["answer_sha256"][:-1] == after["answer_sha256"][:-1]
        assert stored["summary.json"] == sound["summary.json"]

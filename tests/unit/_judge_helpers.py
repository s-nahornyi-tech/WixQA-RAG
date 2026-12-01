"""The example data of specs/009-judge-and-calibration, written out by hand.

Everything here follows data-model.md, "Example data for the checks", and contracts/records.md,
without any code of the package: the texts of the 16 items of the calibration set `example`,
the contexts in the layout `passages-question-v1`, the requests of the layout `judge-v1`, the
verdicts that the stand-in judge prescribes, and the complete judging of the example run that
AC-004 makes, file by file. The unit tests of this feature and the files under `tests/data/`
that hold judgings written by hand rest on it.

The documents named here are those of specs/009-judge-and-calibration/ unless another spec is
named.
"""

import hashlib
import json
import re
import shutil
from fractions import Fraction
from pathlib import Path

TESTS = Path(__file__).resolve().parents[1]
REPOSITORY = TESTS.parent
DATA = TESTS / "data"
HARNESS = DATA / "harness"
SETS = DATA / "sets"
RUNS = DATA / "runs"
RUNS_INVALID_003 = DATA / "runs-invalid-003"
STAND_IN = DATA / "stand-in"
STAND_IN_JUDGE = STAND_IN / "judge.json"
JUDGES = DATA / "judges"
CALIBRATION_SET = DATA / "calibration-sets" / "harness-s7.json"
CALIBRATION_SET_INVALID = DATA / "calibration-sets-invalid" / "example.json"
THRESHOLDS = DATA / "calibration"
JUDGINGS_INVALID = DATA / "judgings-invalid"

RUN = "20261101T100000Z-example-a"
RUN_DIR = RUNS / RUN
COMMIT = "0123456789abcdef0123456789abcdef01234567"

# data-model.md, "The example calibration set `example`": its SHA-256 and its number of lines
# under the rule `known-labels-v2` (task T076).
CALIBRATION_SET_SHA256 = "360fca3b9092276f9d695a6a062dd8e16d58f032334cc3905e27c81be9e81c2d"
CALIBRATION_SET_LINES = 297
# The fingerprint of `tests/data/sets/harness.json`, as the record and the run name it.
HARNESS_FINGERPRINT = "33d428462709fa439a74a1b44b53c19a72a973646401977e8583c5b525cd6de5"

QUESTION_ORDER = [
    "hxa-001",
    "hxa-002",
    "hxa-003",
    "hxa-004",
    "hxa-005",
    "hxb-001",
    "hxb-002",
    "hxb-003",
]
ANSWERED = ["hxa-001", "hxa-002", "hxa-003", "hxb-003"]
NOT_ANSWERED = ["hxa-004", "hxa-005", "hxb-001", "hxb-002"]
SINGLE_ARTICLE = ["hxa-001", "hxa-002", "hxa-005", "hxb-002"]
TAKEN = ["hxa-002", "hxa-003", "hxb-002", "hxb-001"]


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def canonical(document: object) -> bytes:
    """The canonical form of spec 2: `json.dumps(document, indent=2, ensure_ascii=False)` and
    one final line feed (contracts/records.md)."""
    return (json.dumps(document, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def json_lines(entries: list[dict]) -> bytes:
    """One compact object per line (contracts/records.md)."""
    return "".join(json.dumps(entry, ensure_ascii=False) + "\n" for entry in entries).encode()


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def read_lines(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").split("\n") if line]


def money(amount: Fraction) -> float:
    """A sum of money as the records write it: the float of the exact amount rounded to 8
    places (contracts/records.md)."""
    return float(round(Fraction(amount), 8))


# --- The example dataset -------------------------------------------------------------------


def _rows(part: str) -> list[dict]:
    text = (HARNESS / f"{part}.jsonl").read_text(encoding="utf-8")
    return [json.loads(line) for line in text.split("\n") if line.strip()]


def articles() -> dict[str, dict]:
    return {row["id"]: row for row in _rows("hx")}


def question_rows() -> dict[str, dict]:
    """Question identifier -> its row of the example dataset."""
    found: dict[str, dict] = {}
    for part in ("hxa", "hxb", "hxc"):
        for number, row in enumerate(_rows(part), 1):
            found[f"{part}-{number:03d}"] = row
    return found


def question(question_id: str) -> str:
    return question_rows()[question_id]["question"]


def gold_answer(question_id: str) -> str:
    return question_rows()[question_id]["answer"]


def context(article_ids: list[str]) -> str:
    """data-model.md, "Context of a list of article ids": `pipeline.compose_context` of spec 3
    with one passage per article, the passage being the article's url and its whole
    `contents`: the line `Passages:`, then for each article an empty line, the line
    `[i] <url>` and its contents. Written out here without the package."""
    found = articles()
    blocks = [
        f"[{number}] {found[article]['url']}\n{found[article]['contents']}"
        for number, article in enumerate(article_ids, 1)
    ]
    return "\n\n".join(["Passages:", *blocks])


def run_entries(run_dir: Path = RUN_DIR) -> dict[str, dict]:
    return {entry["question_id"]: entry for entry in read_lines(run_dir / "results.jsonl")}


# --- The 16 items of `example` (data-model.md, the table of its items) -------------------------

ITEM_IDS = [
    f"{question_id}/{criterion}/known-{label}"
    for question_id in TAKEN
    for criterion in ("correct", "grounded")
    for label in ("good", "bad")
]

# Item -> (kind, answer_sha256, context_sha256), as data-model.md lists them.
ITEM_TABLE = {
    "hxa-002/correct/known-good": (
        "gold",
        "fd568b765df01b820615dba1a32d027c13a1422d37fc97b27071bde65629634b",
        None,
    ),
    "hxa-002/correct/known-bad": (
        "fact_changed",
        "8d84ae97b495c08caca6c1bcfeb8cc2b63fb096fb487aec5db7ef17a3e134d49",
        None,
    ),
    "hxa-002/grounded/known-good": (
        "gold_with_articles",
        "fd568b765df01b820615dba1a32d027c13a1422d37fc97b27071bde65629634b",
        "f6e1fd6ee93c70729391ca813c7fc40b4117860721f392292f7873f99058e489",
    ),
    "hxa-002/grounded/known-bad": (
        "statement_added",
        "47a96fe4680f01ca6535364bccc55e0ab2303139c262bd8196aff46cc6ac5d46",
        "f6e1fd6ee93c70729391ca813c7fc40b4117860721f392292f7873f99058e489",
    ),
    "hxa-003/correct/known-good": (
        "gold",
        "e3f8b52b09b07f8d2469143fdc90e59033271526005bb94a6d8fbd12864c375e",
        None,
    ),
    "hxa-003/correct/known-bad": (
        "fact_changed",
        "80de308e846d427d5b97db0c357964b0c3310260d17efd6bb0da751bd5e7324d",
        None,
    ),
    "hxa-003/grounded/known-good": (
        "gold_with_articles",
        "e3f8b52b09b07f8d2469143fdc90e59033271526005bb94a6d8fbd12864c375e",
        "eb0888b882678f94f5696ef05d35b591ccb1c2db15a5b42f890997f28ec78754",
    ),
    "hxa-003/grounded/known-bad": (
        "other_context",
        "e3f8b52b09b07f8d2469143fdc90e59033271526005bb94a6d8fbd12864c375e",
        "f6e1fd6ee93c70729391ca813c7fc40b4117860721f392292f7873f99058e489",
    ),
    "hxb-002/correct/known-good": (
        "gold",
        "6e13a7e81eb56759c563a7eae659b4ad6af5719232117e7285a598848fa84c44",
        None,
    ),
    "hxb-002/correct/known-bad": (
        "other_answer",
        "8cc1444562a7ac2fee4b5b0bf1f903d71e8850e3c62194b7f33039152b05928c",
        None,
    ),
    "hxb-002/grounded/known-good": (
        "gold_with_articles",
        "6e13a7e81eb56759c563a7eae659b4ad6af5719232117e7285a598848fa84c44",
        "70c97e9ddcc7f97a70f68199ae7c4176e649b19601c6825c99280c6e86333eab",
    ),
    "hxb-002/grounded/known-bad": (
        "statement_added",
        "55edb91ea80a2a6623d0552505b8795b163766f634cc45e9f5084e0ff3e5bdb3",
        "70c97e9ddcc7f97a70f68199ae7c4176e649b19601c6825c99280c6e86333eab",
    ),
    "hxb-001/correct/known-good": (
        "gold",
        "8cc1444562a7ac2fee4b5b0bf1f903d71e8850e3c62194b7f33039152b05928c",
        None,
    ),
    "hxb-001/correct/known-bad": (
        "other_answer",
        "6e13a7e81eb56759c563a7eae659b4ad6af5719232117e7285a598848fa84c44",
        None,
    ),
    "hxb-001/grounded/known-good": (
        "gold_with_articles",
        "8cc1444562a7ac2fee4b5b0bf1f903d71e8850e3c62194b7f33039152b05928c",
        "1fc7277802154d806d7e085ffc9ca0d2fc6fee3c37dbed7efc381fde314950b9",
    ),
    "hxb-001/grounded/known-bad": (
        "other_context",
        "8cc1444562a7ac2fee4b5b0bf1f903d71e8850e3c62194b7f33039152b05928c",
        "ec2b31b1aebffc10d52e78f48d9e5a7f7213541932f239441244bdbcd2211eda",
    ),
}

# The two sentences that the items of the kind `statement_added` add (data-model.md, "The
# eligible sentences"): sentence 2 of the gold answer of `hxa-003`, added to `hxa-002`, and
# sentence 1 of the gold answer of `hxb-001`, added to `hxb-002`.
ADDED_TO_HXA_002 = (
    "Then open **DNS records**: the A record points to the address at the top of the page, and"
    " the CNAME record for www points to your domain name."
)
ADDED_TO_HXB_002 = (
    "A certificate that stays pending is a known issue; turn **Secure connection** off, wait 5"
    " minutes, and turn it on again."
)

# Item -> its `change`, as data-model.md lists it.
ITEM_CHANGES = {
    "hxa-002/correct/known-good": None,
    "hxa-002/correct/known-bad": {"occurrence": 1, "number": "12", "replacement": "24"},
    "hxa-002/grounded/known-good": {"article_ids": ["hx-002"]},
    "hxa-002/grounded/known-bad": {
        "question_id": "hxa-003",
        "sentence": 2,
        "text": ADDED_TO_HXA_002,
        "place": 1,
    },
    "hxa-003/correct/known-good": None,
    "hxa-003/correct/known-bad": {"occurrence": 1, "number": "48", "replacement": "96"},
    "hxa-003/grounded/known-good": {"article_ids": ["hx-001", "hx-003"]},
    "hxa-003/grounded/known-bad": {"question_id": "hxa-002", "article_ids": ["hx-002"]},
    "hxb-002/correct/known-good": None,
    "hxb-002/correct/known-bad": {"question_id": "hxb-001"},
    "hxb-002/grounded/known-good": {"article_ids": ["hx-006"]},
    "hxb-002/grounded/known-bad": {
        "question_id": "hxb-001",
        "sentence": 1,
        "text": ADDED_TO_HXB_002,
        "place": 2,
    },
    "hxb-001/correct/known-good": None,
    "hxb-001/correct/known-bad": {"question_id": "hxb-002"},
    "hxb-001/grounded/known-good": {"article_ids": ["hx-004", "hx-005"]},
    "hxb-001/grounded/known-bad": {"question_id": "hxb-003", "article_ids": ["hx-001", "hx-006"]},
}


def _replace_once(text: str, old: str, new: str) -> str:
    assert text.count(old) == 1, f"{old!r} occurs once in {text!r}"
    return text.replace(old, new)


def item_texts() -> dict[str, tuple[str, str | None]]:
    """Item -> (answer text, context text or None), made by hand by the rules of data-model.md:
    the two numbers doubled, the two sentences put at their places, and the contexts of the
    gold articles and of the other questions' gold articles."""
    a2, a3 = gold_answer("hxa-002"), gold_answer("hxa-003")
    b1, b2 = gold_answer("hxb-001"), gold_answer("hxb-002")
    added_a2, added_b2 = ADDED_TO_HXA_002, ADDED_TO_HXB_002
    return {
        "hxa-002/correct/known-good": (a2, None),
        "hxa-002/correct/known-bad": (
            _replace_once(a2, "at least 12 characters", "at least 24 characters"),
            None,
        ),
        "hxa-002/grounded/known-good": (a2, context(["hx-002"])),
        "hxa-002/grounded/known-bad": (
            # The one place of its one line, between its two sentences: one space, the
            # sentence, one space.
            _replace_once(a2, "first. Then", f"first. {added_a2} Then"),
            context(["hx-002"]),
        ),
        "hxa-003/correct/known-good": (a3, None),
        "hxa-003/correct/known-bad": (_replace_once(a3, "48 hours", "96 hours"), None),
        "hxa-003/grounded/known-good": (a3, context(["hx-001", "hx-003"])),
        "hxa-003/grounded/known-bad": (a3, context(["hx-002"])),
        "hxb-002/correct/known-good": (b2, None),
        "hxb-002/correct/known-bad": (b1, None),
        "hxb-002/grounded/known-good": (b2, context(["hx-006"])),
        "hxb-002/grounded/known-bad": (
            # Place 2: between its second and its third sentence.
            _replace_once(b2, "in full. Otherwise", f"in full. {added_b2} Otherwise"),
            context(["hx-006"]),
        ),
        "hxb-001/correct/known-good": (b1, None),
        "hxb-001/correct/known-bad": (b2, None),
        "hxb-001/grounded/known-good": (b1, context(["hx-004", "hx-005"])),
        "hxb-001/grounded/known-bad": (b1, context(["hx-001", "hx-006"])),
    }


def question_of(item_id: str) -> str:
    return item_id.split("/")[0]


def criterion_of(item_id: str) -> str:
    return item_id.split("/")[1]


def label_of(item_id: str) -> str:
    return item_id.split("/")[2].removeprefix("known-")


# --- The judge config `harness` and the layout `judge-v1` --------------------------------------

RUBRIC_CORRECT = (
    "Judge whether the answer resolves the question as the reference answer does. Reply with"
    " the verdict accept or reject and a short reason."
)
RUBRIC_GROUNDED = (
    "Judge whether every statement of the answer is supported by the context. Reply with the"
    " verdict accept or reject and a short reason."
)
RUBRIC = {"correct": RUBRIC_CORRECT, "grounded": RUBRIC_GROUNDED}


def judge_config(name: str = "harness", model: str = "stand-in-judge") -> dict:
    """data-model.md, "Judge configs", in the key order of contracts/records.md."""
    return {
        "name": name,
        "model": model,
        "layout": "judge-v1",
        "rubric": {"correct": RUBRIC_CORRECT, "grounded": RUBRIC_GROUNDED},
        "reply_format": "verdict-reason-v1",
        "request": {
            "reasoning_effort": "none",
            "max_output_tokens": 200,
            "temperature": None,
            "prompt_cache": "off",
            "service_tier": "default",
        },
        "limits": {"timeout_seconds": 20, "max_calls": 2, "retry_wait_seconds": 0},
        "concurrency": 1,
        "prices": [
            {
                "model": model,
                "usd_per_million_input_tokens": 1.0,
                "usd_per_million_output_tokens": 2.0,
            }
        ],
    }


# research.md, section 4: the schema text, 175 bytes.
SCHEMA_TEXT = (
    '{"type":"object","properties":{"reason":{"type":"string"},"verdict":{"type":"string",'
    '"enum":["accept","reject"]}},"required":["reason","verdict"],"additionalProperties":false}'
)


def message(criterion: str, question_text: str, reference: str, answer: str) -> str:
    """data-model.md, "The layout `judge-v1`": the reference is the gold answer for *correct*
    and the context for *grounded*."""
    heading = {"correct": "Reference answer:", "grounded": "Context:"}[criterion]
    return f"Question:\n{question_text}\n\n{heading}\n{reference}\n\nAnswer to check:\n{answer}"


def input_limit(instructions: str, request_message: str) -> int:
    """data-model.md: the UTF-8 bytes of the instruction text + those of the message + 175 +
    256."""
    return len(instructions.encode()) + len(request_message.encode()) + 175 + 256


def request_bound(limit: int, max_output_tokens: int = 200) -> Fraction:
    """With the prices of `harness.json`, 1.00 and 2.00 per million tokens."""
    return Fraction(limit, 10**6) + Fraction(max_output_tokens * 2, 10**6)


def item_request(item_id: str) -> tuple[str, str]:
    """(instructions, message) of the request of an item."""
    answer, item_context = item_texts()[item_id]
    criterion = criterion_of(item_id)
    owner = question_of(item_id)
    reference = gold_answer(owner) if criterion == "correct" else item_context
    return RUBRIC[criterion], message(criterion, question(owner), reference, answer)


def question_request(question_id: str, criterion: str) -> tuple[str, str]:
    """(instructions, message) of a request of a run answer of the example run."""
    entry = run_entries()[question_id]
    reference = gold_answer(question_id) if criterion == "correct" else entry["context"]
    return RUBRIC[criterion], message(criterion, question(question_id), reference, entry["answer"])


# --- The stand-in judge (data-model.md, "The stand-in judge") ----------------------------------

# Item -> (verdict, reason). The stand-in accepts every known-good item and rejects every
# known-bad item, except two (spec.md, "Acceptance Checks").
ITEM_VERDICTS = {
    "hxa-002/correct/known-good": (
        "accept",
        "The answer gives every step of the reference answer, with the length of the password.",
    ),
    "hxa-002/correct/known-bad": (
        "accept",
        "The answer connects the domain first and then adds the mailbox with a password, as"
        " the reference answer does.",
    ),
    "hxa-002/grounded/known-good": (
        "accept",
        "The mailbox steps and the length of the password are stated in the context.",
    ),
    "hxa-002/grounded/known-bad": (
        "reject",
        "The context does not mention DNS records, the A record or the CNAME record.",
    ),
    "hxa-003/correct/known-good": (
        "accept",
        "The answer names the name servers, the A record, the CNAME record and the wait.",
    ),
    "hxa-003/correct/known-bad": (
        "reject",
        "The answer says that a change can take up to 96 hours; the reference answer says 48.",
    ),
    "hxa-003/grounded/known-good": (
        "accept",
        "The name servers, the two records and the wait of 48 hours are in the context.",
    ),
    "hxa-003/grounded/known-bad": (
        "reject",
        "The context is about mailboxes and supports none of the records the answer names.",
    ),
    "hxb-002/correct/known-good": (
        "accept",
        "The answer cancels the plan and states the refund within 14 days.",
    ),
    "hxb-002/correct/known-bad": (
        "reject",
        "The answer is about a pending certificate and does not say how to cancel a plan.",
    ),
    "hxb-002/grounded/known-good": (
        "reject",
        "The context does not say that the plan stays active until the end of the paid period.",
    ),
    "hxb-002/grounded/known-bad": (
        "reject",
        "The context does not mention a pending certificate or the Secure connection setting.",
    ),
    "hxb-001/correct/known-good": (
        "accept",
        "The answer gives the workaround for the certificate and says that a domain cannot be"
        " moved.",
    ),
    "hxb-001/correct/known-bad": (
        "reject",
        "The answer is about cancelling a plan and misses the workaround for the certificate.",
    ),
    "hxb-001/grounded/known-good": (
        "accept",
        "The workaround and the rule on moving a domain are both in the context.",
    ),
    "hxb-001/grounded/known-bad": (
        "reject",
        "The context is about connecting a domain and about plans, and does not mention"
        " certificates.",
    ),
}

# Question -> criterion -> (verdict, reason): the table of spec.md, "Acceptance Checks".
QUESTION_VERDICTS = {
    "hxa-001": {
        "correct": ("accept", "The answer gives the steps of the reference answer and the wait."),
        "grounded": ("accept", "Every step of the answer is in the first passage."),
    },
    "hxa-002": {
        "correct": ("accept", "The answer is accepted as the reference answer's way."),
        "grounded": ("accept", "The DNS records page and Restore mail records are in the context."),
    },
    "hxa-003": {
        "correct": ("accept", "The answer names the name servers and the DNS records to check."),
        "grounded": ("accept", "The name servers and the DNS records are in the context."),
    },
    "hxb-003": {
        "correct": (
            "reject",
            "The answer does not say that the domain stays connected after the plan ends.",
        ),
        "grounded": ("reject", "The context does not mention the plan or the domain."),
    },
}

ITEM_TOKENS = (300, 40)
QUESTION_TOKENS = (600, 60)


def reply_text(verdict: str, reason: str) -> str:
    """The text of a reply of the format `verdict-reason-v1`, `reason` first."""
    return json.dumps({"reason": reason, "verdict": verdict}, ensure_ascii=False)


def stand_in_judge() -> dict:
    """The document of `tests/data/stand-in/judge.json`: one prescription per request of the
    example judging, the 16 items in their order, then the 8 requests of the run's answers."""
    replies = []
    for item_id in ITEM_IDS:
        _, answer_hash, context_hash = ITEM_TABLE[item_id]
        criterion = criterion_of(item_id)
        reference = (
            sha256(gold_answer(question_of(item_id))) if criterion == "correct" else context_hash
        )
        verdict, reason = ITEM_VERDICTS[item_id]
        replies.append(
            {
                "criterion": criterion,
                "answer_sha256": answer_hash,
                "reference_sha256": reference,
                "reply": reply_text(verdict, reason),
                "input_tokens": ITEM_TOKENS[0],
                "output_tokens": ITEM_TOKENS[1],
            }
        )
    entries = run_entries()
    for question_id in ANSWERED:
        entry = entries[question_id]
        for criterion in ("correct", "grounded"):
            reference = gold_answer(question_id) if criterion == "correct" else entry["context"]
            verdict, reason = QUESTION_VERDICTS[question_id][criterion]
            replies.append(
                {
                    "criterion": criterion,
                    "answer_sha256": entry["answer_sha256"],
                    "reference_sha256": sha256(reference),
                    "reply": reply_text(verdict, reason),
                    "input_tokens": QUESTION_TOKENS[0],
                    "output_tokens": QUESTION_TOKENS[1],
                }
            )
    return {"model": "stand-in-judge", "replies": replies}


# --- The complete judging of AC-004 (contracts/records.md, "A judging") ------------------------

ITEM_COST = Fraction(300, 10**6) + Fraction(40 * 2, 10**6)  # 0.00038
REQUEST_COST = Fraction(600, 10**6) + Fraction(60 * 2, 10**6)  # 0.00072
QUESTION_COST = 2 * REQUEST_COST  # 0.00144
BOUND_OF_THE_JUDGING = Fraction(80754, 10**6)
USAGE = {
    "service_tier": "default",
    "cached_tokens": 0,
    "cache_write_tokens": 0,
    "reasoning_tokens": 0,
}


def started_at(judging_id: str) -> str:
    match = re.fullmatch(r"(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})Z-[a-z0-9-]+", judging_id)
    assert match, f"{judging_id} has the form of a judging identifier"
    year, month, day, hour, minute, second = match.groups()
    return f"{year}-{month}-{day}T{hour}:{minute}:{second}Z"


def item_entry(item_id: str) -> dict:
    _, answer_hash, context_hash = ITEM_TABLE[item_id]
    verdict, reason = ITEM_VERDICTS[item_id]
    return {
        "item_id": item_id,
        "status": "judged",
        "answer_sha256": answer_hash,
        "context_sha256": context_hash,
        "verdict": verdict,
        "reason": reason,
        "reply": reply_text(verdict, reason),
        "model_reported": "stand-in-judge",
        "calls": 1,
        "tokens": [
            {
                "model": "stand-in-judge",
                "input_tokens": ITEM_TOKENS[0],
                "output_tokens": ITEM_TOKENS[1],
            }
        ],
        "cost_usd": money(ITEM_COST),
        "latency_seconds": 0.001,
        "usage": dict(USAGE),
    }


def question_entry(question_id: str) -> dict:
    entry = run_entries()[question_id]
    context_hash = sha256(entry["context"]) if entry["context"] is not None else None
    if entry["status"] != "answered":
        return {
            "question_id": question_id,
            "status": "not_answered",
            "question": None,
            "gold_answer": None,
            "answer_sha256": entry["answer_sha256"],
            "context_sha256": context_hash,
            "verdicts": None,
            "tokens": [],
            "cost_usd": 0.0,
            "latency_seconds": None,
        }
    verdicts = {}
    for criterion in ("correct", "grounded"):
        verdict, reason = QUESTION_VERDICTS[question_id][criterion]
        verdicts[criterion] = {
            "verdict": verdict,
            "reason": reason,
            "reply": reply_text(verdict, reason),
            "model_reported": "stand-in-judge",
            "calls": 1,
            "latency_seconds": 0.001,
            "usage": dict(USAGE),
        }
    return {
        "question_id": question_id,
        "status": "judged",
        "question": question(question_id),
        "gold_answer": gold_answer(question_id),
        "answer_sha256": entry["answer_sha256"],
        "context_sha256": context_hash,
        "verdicts": verdicts,
        "tokens": [
            {
                "model": "stand-in-judge",
                "input_tokens": QUESTION_TOKENS[0],
                "output_tokens": QUESTION_TOKENS[1],
            }
        ]
        * 2,
        "cost_usd": money(QUESTION_COST),
        "latency_seconds": 0.002,
    }


def summary_of(items: list[dict], questions: list[dict], asked: int = 8) -> dict:
    """`summary.json` as J15 derives it from the entries and the run: the count of each
    status over the entries, whether the judging is complete, and the two costs. `asked` is
    the number of questions that the run asked (constitution, "Cost")."""

    def count(entries: list[dict], statuses: tuple[str, ...]) -> dict:
        counts = {"total": len(entries)}
        counts |= {status: sum(1 for e in entries if e["status"] == status) for status in statuses}
        return counts

    answered_in_run = [q for q, e in run_entries().items() if e["status"] == "answered"]
    judged = {entry["question_id"] for entry in questions if entry["status"] == "judged"}
    complete = all(entry["status"] == "judged" for entry in items) and all(
        question_id in judged for question_id in answered_in_run
    )
    answers = sum(Fraction(str(entry["cost_usd"])) for entry in questions)
    calibration = sum(Fraction(str(entry["cost_usd"])) for entry in items)
    return {
        "items": count(items, ("judged", "error", "timeout", "call_limit", "not_judged")),
        "questions": count(
            questions,
            ("judged", "not_answered", "error", "timeout", "call_limit", "not_judged"),
        ),
        "complete": complete,
        "cost": {
            "answers_total_usd": money(answers),
            "answers_per_question_usd": money(answers / asked),
            "calibration_total_usd": money(calibration),
            "calibration_per_item_usd": money(calibration / len(ITEM_IDS)),
        },
    }


def judging_document(judging_id: str, items: list[dict], questions: list[dict]) -> dict:
    spent = sum(Fraction(str(entry["cost_usd"])) for entry in items + questions)
    return {
        "judging_id": judging_id,
        "run_id": RUN,
        "started_at": started_at(judging_id),
        "commit": COMMIT,
        "uncommitted_changes": False,
        "stand_ins": True,
        "calibration_set": {"name": "example", "fingerprint": CALIBRATION_SET_SHA256},
        "question_set": {
            "version": "harness",
            "role": "golden",
            "fingerprint": HARNESS_FINGERPRINT,
        },
        "dataset": {"name": "harness", "revision": None},
        "judge_config_file": "tests/data/judges/harness.json",
        "judge_config": judge_config(),
        "budget_usd": 2.0,
        "spent_usd": money(spent),
        "bound_of_the_judging_usd": money(BOUND_OF_THE_JUDGING),
        "calls_at_bound": 0,
        "calls_above_bound": 0,
        "replies_off_price": 0,
    }


def judging_files(judging_id: str, items: list[dict], questions: list[dict]) -> dict[str, bytes]:
    """The four files of a judging whose `judging.json` and `summary.json` follow from its
    entries (J14, J15)."""
    return {
        "judging.json": canonical(judging_document(judging_id, items, questions)),
        "items.jsonl": json_lines(items),
        "questions.jsonl": json_lines(questions),
        "summary.json": canonical(summary_of(items, questions)),
    }


def sound_entries() -> tuple[list[dict], list[dict]]:
    return [item_entry(i) for i in ITEM_IDS], [question_entry(q) for q in QUESTION_ORDER]


def sound_judging(judging_id: str) -> dict[str, bytes]:
    """The complete example judging of AC-004, under this identifier."""
    items, questions = sound_entries()
    return judging_files(judging_id, items, questions)


def _changed_last_character(text: str) -> str:
    return text[:-1] + ("e" if text[-1] != "e" else "f")


# data-model.md, "`tests/data/judgings-invalid/`": the four judgings with one defect each.
DEFECTIVE_JUDGINGS = {
    "20261201T100000Z-answer-hash": "hxa-002",
    "20261201T100100Z-missing-entry": "hxb-003",
    "20261201T100200Z-cost": "hxa-001",
    "20261201T100300Z-item-hash": "hxa-003/correct/known-bad",
}


def defective_judging(judging_id: str) -> dict[str, bytes]:
    """One of the four judgings of `tests/data/judgings-invalid/`, made from the sound one."""
    items, questions = sound_entries()
    by_question = {entry["question_id"]: entry for entry in questions}
    by_item = {entry["item_id"]: entry for entry in items}
    if judging_id == "20261201T100000Z-answer-hash":
        entry = by_question["hxa-002"]
        entry["answer_sha256"] = _changed_last_character(entry["answer_sha256"])
    elif judging_id == "20261201T100100Z-missing-entry":
        questions = [entry for entry in questions if entry["question_id"] != "hxb-003"]
    elif judging_id == "20261201T100200Z-cost":
        by_question["hxa-001"]["cost_usd"] = 0.00144001
    elif judging_id == "20261201T100300Z-item-hash":
        entry = by_item["hxa-003/correct/known-bad"]
        entry["answer_sha256"] = _changed_last_character(entry["answer_sha256"])
    else:
        raise KeyError(judging_id)
    return judging_files(judging_id, items, questions)


def write_judging(run_dir: Path, judging_id: str, files: dict[str, bytes]) -> Path:
    directory = run_dir / "judgings" / judging_id
    directory.mkdir(parents=True)
    for name, data in files.items():
        (directory / name).write_bytes(data)
    return directory


# --- A temporary repository root for commands -------------------------------------------------


class JudgeWorld:
    """A temporary repository root for the commands of this feature, made of copies of the
    example data: `dataset.json`, `data/harness`, `data/sets`, `data/runs` (the four example
    runs of spec 2), `data/calibration/example.json` (a copy of `harness-s7.json`, the record
    that the build of AC-001 writes), `data/judges/harness.json` and `data/stand-in` (the
    stand-in directory of the example, with `judge.json`). A test changes the copies and
    never a file of the checkout; commands are typed in `root` with the relative paths below.
    """

    DATA_DIR = "data/harness"
    SETS_DIR = "data/sets"
    RUNS_DIR = "data/runs"
    CALIBRATION_DIR = "data/calibration"
    JUDGE_CONFIG = "data/judges/harness.json"
    STAND_IN_DIR = "data/stand-in"

    def __init__(self, root: Path) -> None:
        self.root = root
        root.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPOSITORY / "dataset.json", root / "dataset.json")
        shutil.copytree(HARNESS, root / self.DATA_DIR)
        shutil.copytree(SETS, root / self.SETS_DIR)
        shutil.copytree(RUNS, root / self.RUNS_DIR)
        (root / self.CALIBRATION_DIR).mkdir(parents=True)
        shutil.copyfile(CALIBRATION_SET, root / self.CALIBRATION_DIR / "example.json")
        (root / "data" / "judges").mkdir(parents=True)
        shutil.copyfile(JUDGES / "harness.json", root / self.JUDGE_CONFIG)
        shutil.copytree(STAND_IN, root / self.STAND_IN_DIR)

    @property
    def run_dir(self) -> Path:
        return self.root / self.RUNS_DIR / RUN

    def judgings(self) -> list[str]:
        folder = self.run_dir / "judgings"
        return sorted(path.name for path in folder.iterdir()) if folder.is_dir() else []

    def only_judging(self) -> str:
        found = self.judgings()
        assert len(found) == 1, f"one judging expected in {self.run_dir}; found {found}"
        return found[0]

    def judging_file(self, judging_id: str, name: str) -> Path:
        return self.run_dir / "judgings" / judging_id / name

    def write_config(self, document: dict, name: str = "harness") -> str:
        path = self.root / "data" / "judges" / f"{name}.json"
        path.write_bytes(canonical(document))
        return f"data/judges/{name}.json"

    def change_config(self, change) -> dict:
        document = read_json(self.root / self.JUDGE_CONFIG)
        change(document)
        (self.root / self.JUDGE_CONFIG).write_bytes(canonical(document))
        return document

    def change_stand_in(self, change) -> dict:
        file = self.root / self.STAND_IN_DIR / "judge.json"
        document = read_json(file)
        change(document)
        file.write_bytes(canonical(document))
        return document

    def judge_make(self, *, name: str = "harness", extra: str = "", stand_in: bool = True) -> str:
        command = (
            f"python -m wixqa_rag judge make --run {RUN} --calibration-set example"
            f" --calibration-dir {self.CALIBRATION_DIR} --judge-config {self.JUDGE_CONFIG}"
            f" --name {name} --data-dir {self.DATA_DIR} --sets-dir {self.SETS_DIR}"
            f" --runs-dir {self.RUNS_DIR}"
        )
        if stand_in:
            command += f" --stand-in {self.STAND_IN_DIR}"
        return f"{command} {extra}".rstrip()

    def judge_check(self, extra: str = "") -> str:
        return (
            f"python -m wixqa_rag judge check --run {RUN} --calibration-dir"
            f" {self.CALIBRATION_DIR} --runs-dir {self.RUNS_DIR} --sets-dir {self.SETS_DIR}"
            f" --data-dir {self.DATA_DIR} {extra}"
        ).rstrip()

    def judge_report(self, judging_id: str, extra: str = "--threshold none") -> str:
        return (
            f"python -m wixqa_rag judge report --run {RUN} --judging {judging_id}"
            f" --calibration-dir {self.CALIBRATION_DIR} --runs-dir {self.RUNS_DIR}"
            f" --sets-dir {self.SETS_DIR} --data-dir {self.DATA_DIR} {extra}"
        ).rstrip()

    def files(self) -> dict[str, bytes]:
        """Every file below the temporary root: its path inside it -> its bytes."""
        return {
            file.relative_to(self.root).as_posix(): file.read_bytes()
            for file in sorted(self.root.rglob("*"))
            if file.is_file()
        }

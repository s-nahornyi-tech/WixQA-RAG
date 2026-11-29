"""The stand-ins for the two model providers (task T053 of spec 3): `src/wixqa_rag/standin.py`.

Covers:

- spec.md, FR-025: a stand-in returns what a directory of files written beforehand
  prescribes: for a text to embed, its vector and its token count; for a question, what the
  generation model returns, with its token counts, or how the call fails: at once and for
  good, temporarily on every attempt, or by not answering in time. With stand-ins a command
  reads no provider key and spends nothing; and SC-007;
- data-model.md, "Stand-in directory": every field of both tables, and the rules under them;
- contracts/pipeline.md, "`wixqa_rag.standin`" and the rules of "`wixqa_rag.providers`" that
  the stand-ins follow.

    StandInError                      # the message names the file
    read(directory) -> StandIns
    StandIns
        question_embedder             # .model, .embed(text, time_left) -> EmbeddingReply
        generator(service_tier)       # .model, .generate(instructions, message, time_left)
                                      #   -> GenerationReply
        index_embedder                # .provider, .model, .dimensions,
                                      # .price_usd_per_million_tokens, .embed(texts)

The directory of the example is `tests/data/stand-in/`; a directory with another
prescription is written into a temporary folder. **The clock of the test.** The contract
gives the stand-ins no argument for a clock, so a prescribed delay is observed in two ways at
once: `time.sleep` is replaced by a function that records the wait and returns at once, and
the time that really passed is measured. A stand-in that waits through `time.sleep` is seen
by the first, one that waits in another way by the second; the delays here are short enough
for either. The documents named are in specs/003-end-to-end-skeleton/.
"""

import copy
import importlib
import json
import shutil
import socket
import time

import pytest
from _skeleton_helpers import STAND_IN, questions, read_json

EMBEDDING_FILE = "embedding.json"
GENERATION_FILE = "generation.json"
INSTRUCTIONS = "Answer from the passages."
LONG = 60.0


def load():
    """Import the module; it fails while `src/wixqa_rag/standin.py` does not exist."""
    return importlib.import_module("wixqa_rag.standin")


def providers():
    return importlib.import_module("wixqa_rag.providers")


def question_of(identifier: str) -> str:
    return questions()[identifier]["question"]


def message_for(question: str) -> str:
    """A message in the layout of FR-005, with one passage."""
    passage = "[1] https://help.example.com/articles/hx-001\nA text."
    return f"Passages:\n\n{passage}\n\nQuestion: {question}"


class Example:
    """The stand-ins of the example directory, read when a test first uses them: a test fails
    in its own body, and not in its preparation, while the module does not exist."""

    def __getattr__(self, name: str):
        stand_ins = load().read(STAND_IN)
        self.__dict__.update(
            question_embedder=stand_ins.question_embedder,
            generator=stand_ins.generator,
            index_embedder=stand_ins.index_embedder,
        )
        return self.__dict__[name]


@pytest.fixture
def example():
    return Example()


@pytest.fixture
def directory(tmp_path):
    """A copy of the example directory that a test changes by hand."""
    target = tmp_path / "stand-in"
    shutil.copytree(STAND_IN, target)
    return target


def change(directory, file: str, edit) -> None:
    document = read_json(directory / file)
    edit(document)
    (directory / file).write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")


@pytest.fixture
def waits(monkeypatch):
    """The waits made through `time.sleep`, recorded and not waited."""
    made: list[float] = []
    monkeypatch.setattr(time, "sleep", lambda seconds: made.append(seconds))
    return made


# --- Reading the directory of the example -------------------------------------------------------


def test_the_example_directory_is_read(example):
    """tasks.md, T053: "`standin.read` of `tests/data/stand-in/`"; contracts/pipeline.md,
    `StandIns`: the embedder of questions, the generator and the embedder of an index."""
    assert example.question_embedder.model == "stand-in-embedding"
    assert example.generator("default").model == "stand-in-generation"
    assert example.index_embedder.model == "stand-in-embedding"


def test_reading_takes_a_path_or_a_text(example):
    """The directory is named on the command line as a text (`--stand-in DIR`)."""
    assert load().read(str(STAND_IN)).question_embedder.model == example.question_embedder.model


def test_reading_writes_nothing(directory):
    """contracts/records.md, "Stand-in directory": "never written by a command"."""
    before = {file.name: file.read_bytes() for file in directory.iterdir()}

    stand_ins = load().read(directory)
    stand_ins.question_embedder.embed(question_of("hxa-001"), LONG)

    assert {file.name: file.read_bytes() for file in directory.iterdir()} == before


# --- The embedder of questions ------------------------------------------------------------------


@pytest.mark.parametrize(
    ("question", "vector"),
    [
        ("hxa-001", [3, 2, 1, 0, 0, 0]),
        ("hxa-004", [0, 3, 2, 0, 1, 0]),
        ("hxb-003", [2, 1, 0, 0, 0, 3]),
        ("hxc-002", [2, 3, 0, 0, 0, 1]),
    ],
)
def test_a_question_gets_its_prescribed_vector_and_token_count(example, question, vector):
    """tasks.md, T053: "a prescribed vector"; data-model.md, `texts[].vector` and
    `texts[].tokens`; contracts/pipeline.md, `EmbeddingReply`: `vector`, `input_tokens` and
    `model`, the name of the stand-in model."""
    reply = example.question_embedder.embed(question_of(question), LONG)

    assert isinstance(reply, providers().EmbeddingReply)
    assert list(reply.vector) == vector
    assert reply.input_tokens == 10
    assert reply.model == "stand-in-embedding"


def test_the_text_of_a_passage_can_be_embedded_as_well(example):
    """data-model.md, `texts[].text`: "a passage as `splitting.split` gives it, or a question
    as published": the file is one table for both."""
    passage = read_json(STAND_IN / EMBEDDING_FILE)["texts"][1]

    reply = example.question_embedder.embed(passage["text"], LONG)

    assert list(reply.vector) == [0, 1, 0, 0, 0, 0]
    assert reply.input_tokens == 50


def test_a_text_is_found_by_its_exact_text_only(example):
    """research.md, section 12: "The stand-in finds its prescription by the exact text". A
    question with a space more is another text and has no prescription."""
    module = providers()

    for text in (question_of("hxa-001") + " ", question_of("hxa-001").lower(), ""):
        with pytest.raises(module.FailureForGood):
            example.question_embedder.embed(text, LONG)


def test_a_text_without_a_prescription_fails_for_good_with_the_reason_of_the_data_model(example):
    """tasks.md, T053: "a text without a prescription fails for good with the reason of
    data-model.md": `the stand-in prescribes nothing for <the first 60 characters>`."""
    text = "A question that no file lists, and that is longer than sixty characters by far?"
    assert len(text) > 60

    with pytest.raises(providers().FailureForGood) as failed:
        example.question_embedder.embed(text, LONG)

    assert failed.value.reason == f"the stand-in prescribes nothing for {text[:60]}"


def test_a_short_text_without_a_prescription_is_named_whole(example):
    """The same reason for a text of fewer than 60 characters."""
    with pytest.raises(providers().FailureForGood) as failed:
        example.question_embedder.embed("Why?", LONG)

    assert failed.value.reason == "the stand-in prescribes nothing for Why?"


def test_the_embedding_of_hxa_005_fails_for_good_on_every_call(example):
    """tasks.md, T053: "`fails` in both kinds"; data-model.md, `texts[].fails`: `for good`:
    "The call then fails in that way and reports no tokens." """
    for _ in range(3):
        with pytest.raises(providers().FailureForGood) as failed:
            example.question_embedder.embed(question_of("hxa-005"), LONG)
        assert isinstance(failed.value.reason, str) and failed.value.reason


def test_an_embedding_that_fails_temporarily_does_so_on_every_call(directory):
    """data-model.md, `texts[].fails`: `temporarily`. The example has no such text, so the
    prescription of `hxa-001` is changed in a copy."""

    def edit(document: dict) -> None:
        entry = next(e for e in document["texts"] if e["text"] == question_of("hxa-001"))
        del entry["vector"], entry["tokens"]
        entry["fails"] = "temporarily"

    change(directory, EMBEDDING_FILE, edit)
    embedder = load().read(directory).question_embedder

    for _ in range(3):
        with pytest.raises(providers().TemporaryFailure) as failed:
            embedder.embed(question_of("hxa-001"), LONG)
        assert isinstance(failed.value.reason, str) and failed.value.reason


# --- The generator ------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("question", "text", "tokens"),
    [
        (
            "hxa-002",
            "Check the DNS records of your domain under Settings > Domains > DNS records.",
            (1000, 100),
        ),
        ("hxa-004", "I don't know.", (2000, 5)),
        ("hxb-003", "A connected domain stays connected after the plan ends.", (1500, 150)),
        ("hxc-002", "The Basic plan includes 3 mailboxes for each domain.", (1000, 100)),
    ],
)
def test_a_question_gets_its_prescribed_reply(example, question, text, tokens):
    """tasks.md, T053: "a prescribed ... reply"; data-model.md, `questions[].text`,
    `questions[].input_tokens`, `questions[].output_tokens`; the rules: "The stand-in
    generator reports the service tier of the config and no cached, cache-write or reasoning
    tokens." """
    reply = example.generator("default").generate(
        INSTRUCTIONS, message_for(question_of(question)), LONG
    )

    assert isinstance(reply, providers().GenerationReply)
    assert reply.text == text
    assert (reply.input_tokens, reply.output_tokens) == tokens
    assert reply.model == "stand-in-generation"
    assert not reply.cut_off
    assert reply.service_tier == "default"
    assert (reply.cached_tokens, reply.cache_write_tokens, reply.reasoning_tokens) == (0, 0, 0)


def test_the_generator_reports_the_service_tier_it_was_made_with(example):
    """contracts/pipeline.md: `generator(service_tier)`; data-model.md: the stand-in "reports
    the service tier of the config"."""
    reply = example.generator("another-tier").generate(
        INSTRUCTIONS, message_for(question_of("hxa-001")), LONG
    )

    assert reply.service_tier == "another-tier"


def test_the_question_is_the_text_after_the_last_question_marker(example):
    """data-model.md, `questions[].question`: "the text after the last `Question: ` of the
    message". A passage that holds the words `Question: ` does not hide the question."""
    question = question_of("hxc-001")
    message = (
        "Passages:\n\n[1] https://help.example.com/articles/hx-001\n"
        f"Question: {question_of('hxa-004')}\nAn answer in a passage.\n\nQuestion: {question}"
    )

    reply = example.generator("default").generate(INSTRUCTIONS, message, LONG)

    assert (
        reply.text == "They are shown under Settings > Domains after you select Connect a domain."
    )


def test_the_reply_does_not_depend_on_the_instructions_or_the_passages(example):
    """FR-025: a stand-in "returns what a directory of files written beforehand prescribes":
    the same question gets the same reply, whatever stands before it (SC-004)."""
    generator = example.generator("default")
    question = question_of("hxa-001")

    first = generator.generate(INSTRUCTIONS, message_for(question), LONG)
    second = generator.generate("Other instructions.", f"Passages:\n\nQuestion: {question}", 1.0)

    assert (first.text, first.input_tokens, first.output_tokens) == (
        second.text,
        second.input_tokens,
        second.output_tokens,
    )


def test_a_question_without_a_prescription_fails_for_good(example):
    """data-model.md, the rules: "a question that the file does not list fails for good, with
    the reason `the stand-in prescribes nothing for <the first 60 characters>`". The question
    of `hxa-005` is not listed in `generation.json`."""
    question = question_of("hxa-005")
    assert len(question) > 60

    with pytest.raises(providers().FailureForGood) as failed:
        example.generator("default").generate(INSTRUCTIONS, message_for(question), LONG)

    assert failed.value.reason == f"the stand-in prescribes nothing for {question[:60]}"


def test_the_generation_of_hxb_002_fails_temporarily_on_every_attempt(example):
    """data-model.md, `questions[].fails`: "`for good` or `temporarily`, on every attempt,
    without token counts"; spec.md, the table: `hxb-002`."""
    generator = example.generator("default")

    for _ in range(4):
        with pytest.raises(providers().TemporaryFailure) as failed:
            generator.generate(INSTRUCTIONS, message_for(question_of("hxb-002")), LONG)
        assert isinstance(failed.value.reason, str) and failed.value.reason


def test_a_generation_that_fails_for_good(directory):
    """tasks.md, T053: "`fails` in both kinds": `for good` for a question, in a copy."""

    def edit(document: dict) -> None:
        entry = next(e for e in document["questions"] if e["question"] == question_of("hxa-001"))
        for field in ("text", "input_tokens", "output_tokens"):
            del entry[field]
        entry["fails"] = "for good"

    change(directory, GENERATION_FILE, edit)

    with pytest.raises(providers().FailureForGood):
        load().read(directory).generator("default").generate(
            INSTRUCTIONS, message_for(question_of("hxa-001")), LONG
        )


def test_a_reply_that_is_prescribed_as_cut_off_is_reported_so(directory):
    """data-model.md, `questions[].cut_off`: "the reply is reported as cut off at the limit
    on output tokens"; contracts/pipeline.md, rule 4: "A reply that was cut off and has text
    is returned with `cut_off` set." """

    def edit(document: dict) -> None:
        next(e for e in document["questions"] if e["question"] == question_of("hxa-003"))[
            "cut_off"
        ] = True

    change(directory, GENERATION_FILE, edit)
    generator = load().read(directory).generator("default")

    cut_off = generator.generate(INSTRUCTIONS, message_for(question_of("hxa-003")), LONG)
    whole = generator.generate(INSTRUCTIONS, message_for(question_of("hxa-001")), LONG)

    assert cut_off.cut_off
    assert cut_off.text.startswith("Check that the name servers")
    assert not whole.cut_off


# --- A prescribed delay -------------------------------------------------------------------------


def test_a_delay_longer_than_the_time_left_waits_the_time_left_and_fails_temporarily(
    example, waits
):
    """tasks.md, T053: "a delay longer than `time_left` waits `time_left` and raises
    `TemporaryFailure`"; contracts/pipeline.md: "a prescribed delay is waited, at most
    `time_left`, and then the call raises `TemporaryFailure` as a real call that ran out of
    time does". The delay of `hxb-001` is 10 seconds; the time left is a fifth of a second."""
    started = time.monotonic()

    with pytest.raises(providers().TemporaryFailure) as failed:
        example.generator("default").generate(
            INSTRUCTIONS, message_for(question_of("hxb-001")), 0.2
        )

    passed = time.monotonic() - started
    assert passed < 5, "the stand-in waited longer than the time left"
    assert sum(waits) == pytest.approx(0.2) or passed >= 0.19, (
        f"the stand-in did not wait the time left: it slept {waits} and {passed} seconds passed"
    )
    assert sum(waits) <= 0.2 + 1e-9, "the wait is at most the time left"
    assert isinstance(failed.value.reason, str) and failed.value.reason


def test_a_delay_shorter_than_the_time_left_is_waited_and_the_reply_comes(directory, waits):
    """data-model.md, `questions[].delay_seconds`: "the stand-in waits this long before it
    replies or fails". With a delay of 0.05 seconds and 60 seconds left, the reply of
    `hxb-001` comes after the delay."""

    def edit(document: dict) -> None:
        next(e for e in document["questions"] if e["question"] == question_of("hxb-001"))[
            "delay_seconds"
        ] = 0.05

    change(directory, GENERATION_FILE, edit)
    started = time.monotonic()

    reply = (
        load()
        .read(directory)
        .generator("default")
        .generate(INSTRUCTIONS, message_for(question_of("hxb-001")), LONG)
    )

    passed = time.monotonic() - started
    assert reply.text == "Turn Secure connection off, wait 5 minutes, and turn it on again."
    assert (reply.input_tokens, reply.output_tokens) == (500, 50)
    assert sum(waits) == pytest.approx(0.05) or passed >= 0.045
    assert passed < 5


def test_a_reply_without_a_delay_does_not_wait(example, waits):
    """A question without `delay_seconds` is answered at once."""
    started = time.monotonic()

    example.generator("default").generate(INSTRUCTIONS, message_for(question_of("hxa-001")), LONG)

    assert sum(waits) == 0
    assert time.monotonic() - started < 1


# --- The embedder of an index -------------------------------------------------------------------


def passage_texts() -> list[str]:
    return [entry["text"] for entry in read_json(STAND_IN / EMBEDDING_FILE)["texts"][:6]]


def test_the_index_embedder_has_the_attributes_of_the_embedder_of_spec_1(example):
    """tasks.md, T053: "`index_embedder` has the attributes of `embedding.Embedder`";
    contracts/pipeline.md: `provider`, `model`, `dimensions`,
    `price_usd_per_million_tokens`; data-model.md, "`tests/data/stand-in/`": the model
    `stand-in-embedding`, 6 dimensions, a price of 1.0. FR-025: "The models of a build ...
    made with stand-ins carry names that show it."""
    embedder = example.index_embedder

    assert isinstance(embedder.provider, str) and embedder.provider
    assert embedder.provider != "openai", "a build with stand-ins does not name the provider"
    assert embedder.model == "stand-in-embedding"
    assert embedder.dimensions == 6
    assert embedder.price_usd_per_million_tokens == 1.0


def test_the_index_embedder_embeds_the_passages_as_the_embedder_of_spec_1_does(example):
    """contracts/pipeline.md: "the method `embed(texts)` of `embedding.Embedder`, for
    `index.build`": one vector for each text in the order of the texts, the sum of the
    prescribed token counts, and the model. contracts/cli.md, the output of AC-001: `tokens
    embedded: 300` for the six passages."""
    texts = passage_texts()

    embedded = example.index_embedder.embed(texts)

    assert [list(vector) for vector in embedded.vectors] == [
        [1 if place == position else 0 for place in range(6)] for position in range(6)
    ]
    assert embedded.tokens == 300
    assert embedded.model == "stand-in-embedding"


def test_the_index_embedder_keeps_the_order_of_the_texts(example):
    """The same for another order and a part of the texts; no text gives no vector."""
    texts = passage_texts()

    embedded = example.index_embedder.embed([texts[4], texts[0]])

    assert [list(vector) for vector in embedded.vectors] == [[0, 0, 0, 0, 1, 0], [1, 0, 0, 0, 0, 0]]
    assert embedded.tokens == 100
    assert list(example.index_embedder.embed([]).vectors) == []


def test_the_index_embedder_raises_for_a_text_it_does_not_know(example):
    """tasks.md, T053: "raises for a text it does not know"; contracts/pipeline.md:
    "`index_embedder.embed` raises `RuntimeError` for a text without a prescription or with a
    prescribed failure, which ends `index build` as not carried out"."""
    with pytest.raises(RuntimeError):
        example.index_embedder.embed([passage_texts()[0], "A passage that no file lists."])


def test_the_index_embedder_raises_for_a_text_with_a_prescribed_failure(example):
    """The same sentence: "or with a prescribed failure": the text of `hxa-005`."""
    with pytest.raises(RuntimeError):
        example.index_embedder.embed([question_of("hxa-005")])


# --- No key and no network ----------------------------------------------------------------------


def test_the_stand_ins_need_no_key_and_no_network(monkeypatch):
    """tasks.md, T053: "no network and no key"; data-model.md: "The stand-ins never read
    `OPENAI_API_KEY` and never open a network connection" (FR-025, SC-007). Here without the
    two settings, and with every new connection refused by the test."""
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)

    def refuse(*arguments, **keywords):
        raise AssertionError("a stand-in opened a network connection")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)

    stand_ins = load().read(STAND_IN)
    embedded = stand_ins.question_embedder.embed(question_of("hxa-001"), LONG)
    reply = stand_ins.generator("default").generate(
        INSTRUCTIONS, message_for(question_of("hxa-001")), LONG
    )
    stand_ins.index_embedder.embed(passage_texts())

    assert embedded.input_tokens == 10 and reply.output_tokens == 100


# --- A directory or a file of the wrong form ----------------------------------------------------


def stand_in_error(directory, file: str) -> str:
    """The message of the `StandInError` that reading the directory raises."""
    with pytest.raises(load().StandInError) as refused:
        load().read(directory)
    message = str(refused.value)
    assert file in message, f"the message names the file {file}: {message}"
    return message


def test_a_directory_that_does_not_exist_cannot_be_read(tmp_path):
    """contracts/pipeline.md, `StandInError`: "The directory cannot be read"."""
    with pytest.raises(load().StandInError):
        load().read(tmp_path / "no-such-directory")


@pytest.mark.parametrize("file", [EMBEDDING_FILE, GENERATION_FILE])
def test_a_directory_without_one_of_its_two_files_cannot_be_read(directory, file):
    """data-model.md, "Stand-in directory": "Two JSON files"; contracts/pipeline.md: "The
    message names the file"."""
    (directory / file).unlink()

    stand_in_error(directory, file)


@pytest.mark.parametrize("file", [EMBEDDING_FILE, GENERATION_FILE])
@pytest.mark.parametrize("text", ["", "{", "[]", '"a text"'], ids=["empty", "cut", "list", "text"])
def test_a_file_that_is_not_a_json_object_cannot_be_read(directory, file, text):
    """tasks.md, T053: "a directory or a file of the wrong form raises `StandInError` that
    names the file"."""
    (directory / file).write_text(text, encoding="utf-8")

    stand_in_error(directory, file)


def remove(field: str):
    return lambda document: document.pop(field)


def put(field: str, value):
    return lambda document: document.update({field: value})


def in_first(key: str, edit):
    return lambda document: edit(document[key][0])


def repeat_first(key: str):
    return lambda document: document[key].append(copy.deepcopy(document[key][0]))


EMBEDDING_DEFECTS = {
    "no model": remove("model"),
    "a model that is no text": put("model", 5),
    "no dimensions": remove("dimensions"),
    "dimensions that are no whole number": put("dimensions", "6"),
    "no price": remove("price_usd_per_million_tokens"),
    "a price that is a text": put("price_usd_per_million_tokens", "1.0"),
    "no texts": remove("texts"),
    "texts that are no list": put("texts", {}),
    "an entry that is no object": lambda document: document["texts"].insert(0, "a text"),
    "an entry without its text": in_first("texts", remove("text")),
    "an entry whose text is no text": in_first("texts", put("text", 5)),
    "an entry without its vector": in_first("texts", remove("vector")),
    "a vector of another size": in_first("texts", put("vector", [1, 0, 0])),
    "a vector that holds a text": in_first("texts", put("vector", [1, 0, 0, 0, 0, "0"])),
    "an entry without its tokens": in_first("texts", remove("tokens")),
    "tokens that are no whole number": in_first("texts", put("tokens", 1.5)),
    "a way to fail that is not one of the two": in_first("texts", put("fails", "sometimes")),
    "a text twice": repeat_first("texts"),
}
GENERATION_DEFECTS = {
    "no model": remove("model"),
    "a model that is no text": put("model", None),
    "no questions": remove("questions"),
    "questions that are no list": put("questions", "none"),
    "an entry without its question": in_first("questions", remove("question")),
    "an entry without its text": in_first("questions", remove("text")),
    "a text that is no text": in_first("questions", put("text", 5)),
    "an entry without its input tokens": in_first("questions", remove("input_tokens")),
    "an entry without its output tokens": in_first("questions", remove("output_tokens")),
    "output tokens that are a text": in_first("questions", put("output_tokens", "100")),
    "cut_off that is no truth value": in_first("questions", put("cut_off", "yes")),
    "a delay that is a text": in_first("questions", put("delay_seconds", "10")),
    "a delay below zero": in_first("questions", put("delay_seconds", -1)),
    "a way to fail that is not one of the two": in_first("questions", put("fails", "often")),
    "a question twice": repeat_first("questions"),
}


@pytest.mark.parametrize("defect", EMBEDDING_DEFECTS)
def test_an_embedding_file_of_the_wrong_form_cannot_be_read(directory, defect):
    """data-model.md, "Stand-in directory", the table of `embedding.json`, every field:
    `model`, `dimensions`, `price_usd_per_million_tokens`, `texts[]`, `texts[].text`,
    `texts[].vector` ("of `dimensions` numbers"), `texts[].tokens`, `texts[].fails` ("`for
    good` or `temporarily`"); the rules: "No text and no question occurs twice." """
    change(directory, EMBEDDING_FILE, EMBEDDING_DEFECTS[defect])

    stand_in_error(directory, EMBEDDING_FILE)


@pytest.mark.parametrize("defect", GENERATION_DEFECTS)
def test_a_generation_file_of_the_wrong_form_cannot_be_read(directory, defect):
    """data-model.md, the table of `generation.json`, every field: `model`, `questions[]`,
    `questions[].question`, `questions[].text`, the two token counts, `questions[].cut_off`,
    `questions[].delay_seconds`, `questions[].fails`; no question occurs twice."""
    change(directory, GENERATION_FILE, GENERATION_DEFECTS[defect])

    stand_in_error(directory, GENERATION_FILE)


def test_an_entry_that_fails_needs_neither_vector_nor_tokens_nor_text(directory):
    """data-model.md: `texts[].vector` is "absent when `fails` is set", and `questions[].text`
    likewise: the example itself has such entries, and a copy with one more is read."""

    def edit(document: dict) -> None:
        document["questions"][0] = {
            "question": document["questions"][0]["question"],
            "fails": "for good",
        }

    change(directory, GENERATION_FILE, edit)

    load().read(directory)

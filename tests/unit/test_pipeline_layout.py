"""The layout of the request and what is read from a reply (task T055 of spec 3): the pure
functions of `src/wixqa_rag/pipeline.py`.

Covers:

- spec.md, FR-005 (the message is the context, an empty line, and the line of the question),
  FR-006 (the status of an answer; the sources of an answered question) and FR-004 (the lists
  hold an article id once per passage);
- data-model.md, "The layout `passages-question-v1`": the bytes of the context and of the
  message; with no passage the context is `Passages:` alone;
- contracts/pipeline.md, "`wixqa_rag.pipeline`": the names below.

    LAYOUT                                    # "passages-question-v1"
    Passage                                   # article_id, passage_no, text, similarity, url
    compose_context(passages) -> str
    compose_message(context, question) -> str # context + "\\n\\nQuestion: " + question
    status_of(text, no_answer) -> "no_answer" | "answered"
    sources_of(passages) -> [{"article_id": ..., "url": ...}, ...]

A `Passage` is made with its five fields by name. The documents named are in
specs/003-end-to-end-skeleton/.
"""

import importlib

import pytest
from _skeleton_helpers import articles, passages_of_the_harness, questions

SENTENCE = "I don't know."


def load():
    """Import the module; it fails while `src/wixqa_rag/pipeline.py` does not exist."""
    return importlib.import_module("wixqa_rag.pipeline")


def passage(article_id: str, text: str, passage_no: int = 0, similarity: float = 0.5):
    return load().Passage(
        article_id=article_id,
        passage_no=passage_no,
        text=text,
        similarity=similarity,
        url=f"https://help.example.com/articles/{article_id}",
    )


def of_the_harness(*numbers: int) -> list:
    """The passages of the articles `hx-00<n>` of the example, with their urls."""
    urls = {article["id"]: article["url"] for article in articles()}
    by_article = {article_id: text for article_id, _, text, _ in passages_of_the_harness()}
    return [
        load().Passage(
            article_id=f"hx-{number:03d}",
            passage_no=0,
            text=by_article[f"hx-{number:03d}"],
            similarity=1 / (place + 1),
            url=urls[f"hx-{number:03d}"],
        )
        for place, number in enumerate(numbers)
    ]


def test_the_layout_has_its_name():
    """contracts/pipeline.md: `LAYOUT` is `"passages-question-v1"`, the `prompts.layout` of a
    config (data-model.md, "Pipeline config")."""
    assert load().LAYOUT == "passages-question-v1"


def test_a_passage_has_its_five_fields():
    """contracts/pipeline.md, `Passage`: `article_id`, `passage_no`, `text`, `similarity`,
    `url`."""
    found = passage("hx-001", "A text.", passage_no=2, similarity=0.25)

    assert (found.article_id, found.passage_no, found.text, found.similarity, found.url) == (
        "hx-001",
        2,
        "A text.",
        0.25,
        "https://help.example.com/articles/hx-001",
    )


# --- The context --------------------------------------------------------------------------------


def test_the_context_of_three_passages_has_exactly_these_bytes():
    """tasks.md, T055: "the bytes of `compose_context` for three passages"; data-model.md:
    "the line `Passages:`, an empty line, and for each passage the line `[i] <url>` followed
    by the text of the passage, with an empty line between two passages. It ends with the
    last character of the last passage, without a line feed." """
    passages = [
        passage("hx-001", "First line.\nSecond line."),
        passage("hx-002", "One line."),
        passage("hx-003", "Ünïcödé — 96 €."),
    ]

    context = load().compose_context(passages)

    assert context == (
        "Passages:\n"
        "\n"
        "[1] https://help.example.com/articles/hx-001\n"
        "First line.\n"
        "Second line.\n"
        "\n"
        "[2] https://help.example.com/articles/hx-002\n"
        "One line.\n"
        "\n"
        "[3] https://help.example.com/articles/hx-003\n"
        "Ünïcödé — 96 €."
    )
    assert context.encode("utf-8").endswith("96 €.".encode()), "no line feed at the end"


def test_the_context_of_one_passage():
    """tasks.md, T055: "for one"."""
    context = load().compose_context([passage("hx-004", "The only passage.")])

    assert context == (
        "Passages:\n\n[1] https://help.example.com/articles/hx-004\nThe only passage."
    )


def test_the_context_of_no_passage_is_the_first_line_alone():
    """tasks.md, T055: "and for none"; data-model.md: "With no passage (an index without
    passages) the context is `Passages:` alone." """
    assert load().compose_context([]) == "Passages:"


def test_the_context_of_the_example_is_the_one_of_the_contract():
    """contracts/records.md, "`results.jsonl`", the entry of `hxa-001`: the context of the
    passages of `hx-001`, `hx-002` and `hx-003`, with the urls of the corpus file and the
    texts as the index stores them (AC-007)."""
    passages = of_the_harness(1, 2, 3)

    context = load().compose_context(passages)

    assert context == "Passages:\n\n" + "\n\n".join(
        f"[{number}] {found.url}\n{found.text}" for number, found in enumerate(passages, 1)
    )
    assert context.startswith("Passages:\n\n[1] https://help.example.com/articles/hx-001\n")
    assert "\n\n[3] https://help.example.com/articles/hx-003\n" in context


def test_the_passages_keep_their_order_and_their_text():
    """FR-002: "All k, in the order retrieved, each whole as the index stores it": the
    passages are numbered in the order given, not by similarity or article id, and no text is
    cut or stripped."""
    passages = [
        passage("hx-003", "  Third, with spaces around.  ", similarity=0.1),
        passage("hx-001", "First.", similarity=0.9),
    ]

    context = load().compose_context(passages)

    assert context == (
        "Passages:\n\n"
        "[1] https://help.example.com/articles/hx-003\n"
        "  Third, with spaces around.  \n\n"
        "[2] https://help.example.com/articles/hx-001\n"
        "First."
    )


def test_two_passages_of_one_article_are_two_passages_of_the_context():
    """spec.md, edge cases: "Every passage is passed to generation", also when several come
    from one article: each has its number and the url of the article."""
    passages = [
        passage("hx-001", "The first part.", passage_no=0),
        passage("hx-001", "The second part.", passage_no=1),
    ]

    assert load().compose_context(passages) == (
        "Passages:\n\n"
        "[1] https://help.example.com/articles/hx-001\nThe first part.\n\n"
        "[2] https://help.example.com/articles/hx-001\nThe second part."
    )


# --- The message --------------------------------------------------------------------------------


def test_the_message_is_the_context_an_empty_line_and_the_question():
    """tasks.md, T055: the bytes of `compose_message`; data-model.md: "In bytes: `context +
    "\\n\\nQuestion: " + q`"."""
    module = load()
    context = module.compose_context(of_the_harness(1, 2, 3))
    question = questions()["hxa-001"]["question"]

    message = module.compose_message(context, question)

    assert message == context + "\n\nQuestion: " + question
    assert message.endswith(
        "\n\nQuestion: How do I connect a domain that I already own to my site?"
    )


@pytest.mark.parametrize(
    "question",
    [
        "  A question with spaces around.  ",
        "A question\nof two lines?",
        "Question: what follows Question: here?",
        "Wie verbinde ich meine Domain — für 96 €?",
        "",
    ],
)
def test_the_question_is_placed_as_published(question):
    """FR-005: "Question: <the question, as published>": nothing is stripped, joined or
    escaped."""
    message = load().compose_message("Passages:", question)

    assert message == "Passages:\n\nQuestion: " + question


def test_the_message_of_no_passage():
    """data-model.md: with no passage the context is `Passages:` alone, and the message
    follows from it."""
    module = load()

    assert module.compose_message(module.compose_context([]), "Why?") == (
        "Passages:\n\nQuestion: Why?"
    )


# --- The status of an answer --------------------------------------------------------------------


def test_the_sentence_alone_is_no_answer():
    """tasks.md, T055: "`status_of` for the sentence alone"; FR-006."""
    assert load().status_of(SENTENCE, SENTENCE) == "no_answer"


@pytest.mark.parametrize(
    "text",
    [
        " I don't know.",
        "I don't know. ",
        "\nI don't know.\n",
        "\t I don't know.\r\n",
        "  I don't know.  \n\n",
    ],
)
def test_the_sentence_with_white_space_around_it_is_no_answer(text):
    """tasks.md, T055: "with white space around it"; FR-006: "An answer that, with the white
    space at its two ends removed, is exactly the sentence"."""
    assert load().status_of(text, SENTENCE) == "no_answer"


@pytest.mark.parametrize(
    "text",
    [
        "I don't know. Check the DNS records.",
        "Sorry, I don't know.",
        "I don't know.\n\nYou could ask support.",
        "I don't know",
        "i don't know.",
        "I don't  know.",
        "I do not know.",
        "Open Settings > Domains.",
        "x",
    ],
)
def test_the_sentence_inside_other_text_is_an_answer(text):
    """tasks.md, T055: "and inside other text"; spec.md, edge cases: "Only an answer that
    consists of that sentence is `no_answer`". The comparison is exact: another case, another
    spacing inside or a missing full stop is another text."""
    assert load().status_of(text, SENTENCE) == "answered"


def test_the_sentence_is_the_one_of_the_config():
    """data-model.md, `prompts.no_answer`: the sentence is a value of the config, not a
    fixed text of the code."""
    module = load()

    assert module.status_of("No answer.", "No answer.") == "no_answer"
    assert module.status_of(SENTENCE, "No answer.") == "answered"


# --- The sources --------------------------------------------------------------------------------


def test_the_sources_are_the_articles_with_id_and_url_in_order():
    """FR-006: "The *sources* of an answered question are the articles of its generation
    list, each once, in the order of their first passage, each with its id and its url";
    contracts/records.md, the entry of `hxa-001`."""
    assert load().sources_of(of_the_harness(1, 2, 3)) == [
        {"article_id": "hx-001", "url": "https://help.example.com/articles/hx-001"},
        {"article_id": "hx-002", "url": "https://help.example.com/articles/hx-002"},
        {"article_id": "hx-003", "url": "https://help.example.com/articles/hx-003"},
    ]


def test_two_passages_of_one_article_give_one_source():
    """tasks.md, T055: "`sources_of` with two passages of one article": the article is named
    once, at the place of its first passage."""
    passages = [
        passage("hx-003", "A.", passage_no=1),
        passage("hx-001", "B.", passage_no=0),
        passage("hx-003", "C.", passage_no=0),
        passage("hx-001", "D.", passage_no=4),
        passage("hx-002", "E.", passage_no=0),
    ]

    sources = load().sources_of(passages)

    assert sources == [
        {"article_id": "hx-003", "url": "https://help.example.com/articles/hx-003"},
        {"article_id": "hx-001", "url": "https://help.example.com/articles/hx-001"},
        {"article_id": "hx-002", "url": "https://help.example.com/articles/hx-002"},
    ]
    assert [list(source) for source in sources] == [["article_id", "url"]] * 3


def test_no_passage_gives_no_source():
    """An answer from an index without passages has an empty list of sources."""
    assert load().sources_of([]) == []

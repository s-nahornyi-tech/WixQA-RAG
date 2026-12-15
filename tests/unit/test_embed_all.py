"""One embedding call for several queries (specs/017-exp-query-decomposition: spec.md, FR-003;
plan.md, "One embedding call"): `OpenAIQuestionEmbedder.embed_all` and the stand-in's.

- the real embedder sends one request with the texts as a list and returns one vector per
  text in the order of the texts (by the `index` of each item), the prompt tokens and the
  reported model;
- a failure is classified as for `embed`;
- the stand-in embeds each text as `embed` does and adds the tokens; a text it has no
  prescription for, or one it prescribes a failure for, fails the call.

What fails before the feature is implemented: neither embedder has `embed_all`, and
`providers` has no `EmbeddingsReply`.
"""

import importlib
from types import SimpleNamespace

import pytest
from _skeleton_helpers import STAND_IN

INVENTED_KEY = "sk-invented-key-that-is-never-sent-4b8d1e"


def providers():
    return importlib.import_module("wixqa_rag.providers")


class Client:
    def __init__(self, reply) -> None:
        self.requests: list[dict] = []
        self._reply = reply
        self.embeddings = SimpleNamespace(create=self._embed)

    def _embed(self, **request):
        self.requests.append(request)
        if isinstance(self._reply, Exception):
            raise self._reply
        return self._reply


@pytest.fixture
def client(monkeypatch):
    import openai

    reply = SimpleNamespace(
        model="text-embedding-3-small-reported",
        data=[
            SimpleNamespace(index=1, embedding=[0.0, 1.0]),
            SimpleNamespace(index=0, embedding=[1.0, 0.0]),
        ],
        usage=SimpleNamespace(prompt_tokens=9, total_tokens=109),
    )
    made = Client(reply)
    monkeypatch.setattr(openai, "OpenAI", lambda **options: made)
    monkeypatch.setenv("OPENAI_API_KEY", INVENTED_KEY)
    return made


def test_embed_all_sends_one_request_and_returns_the_vectors_in_order(client):
    embedder = providers().OpenAIQuestionEmbedder("text-embedding-3-small")
    reply = embedder.embed_all(["first", "second"], 12.0)
    assert client.requests == [
        {"model": "text-embedding-3-small", "input": ["first", "second"], "timeout": 12.0}
    ]
    assert isinstance(reply, providers().EmbeddingsReply)
    assert reply.vectors == [[1.0, 0.0], [0.0, 1.0]]
    assert reply.input_tokens == 9
    assert reply.model == "text-embedding-3-small-reported"


def test_a_reply_with_another_number_of_vectors_cannot_be_read(client):
    embedder = providers().OpenAIQuestionEmbedder("text-embedding-3-small")
    with pytest.raises(providers().FailureForGood):
        embedder.embed_all(["first", "second", "third"], 12.0)


def test_the_stand_in_embeds_each_text_and_adds_the_tokens():
    stand_ins = importlib.import_module("wixqa_rag.standin").read(STAND_IN)
    embedder = stand_ins.question_embedder
    first = "How do I connect a domain that I already own to my site?"
    second = "How do I create a mailbox that uses my own domain name?"
    one, two = embedder.embed(first, 1.0), embedder.embed(second, 1.0)
    reply = embedder.embed_all([first, second], 1.0)
    assert reply.vectors == [one.vector, two.vector]
    assert reply.input_tokens == one.input_tokens + two.input_tokens
    assert reply.model == embedder.model


def test_the_stand_in_fails_for_a_text_it_does_not_know():
    stand_ins = importlib.import_module("wixqa_rag.standin").read(STAND_IN)
    with pytest.raises(providers().FailureForGood):
        stand_ins.question_embedder.embed_all(["a text with no prescription"], 1.0)

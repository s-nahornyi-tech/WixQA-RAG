"""Reading and checking a pipeline config (task T054 of spec 3):
`src/wixqa_rag/pipelineconfig.py`.

Covers:

- spec.md, FR-002 (everything the pipeline does with a question follows from one pipeline
  config) and FR-012, steps 3 (the config can be read) and 4 (the config is sound: every
  parameter is present, and every model it names has a price);
- data-model.md, "Pipeline config": every field of the table with its rule, and rules 1 and
  2: a config that lacks a field, or has one of another type or outside its rule, is not
  sound, "and the reason names the field"; a further field is not sound either;
- data-model.md, "The steps before a run", steps 3 and 4: the wording of the reasons;
- contracts/records.md, "Pipeline config": `baseline-001` as the contract gives it;
- contracts/pipeline.md, "`wixqa_rag.pipelineconfig`": the names below.

    ConfigError                    # the file cannot be read as one JSON object
    NotSound                       # .reason names the field
    PipelineConfig                 # name, document, index, embedding_model, generation_model,
                                   # instructions, no_answer, top_k, reasoning_effort,
                                   # max_output_tokens, service_tier, timeout_seconds,
                                   # max_calls, retry_wait_seconds, prices
    read(file) -> PipelineConfig

Every config with a defect is written into a temporary directory, as the file
`<name>.json` of its `name`. A field is named by its dotted path, as data-model.md writes it
(`limits.max_calls`). The documents named are in specs/003-end-to-end-skeleton/.
"""

import importlib
import json

import pytest
from _skeleton_helpers import CONFIGS, baseline_001, changed, example_config, without, write_json

EXAMPLES = (
    "harness",
    "harness-budget",
    "harness-no-index",
    "harness-other-embedding",
    "example-provider",
)
# data-model.md, "Pipeline config": every field of the table but `name` and `prices[]`.
FIELDS = (
    "index",
    "models.embedding",
    "models.generation",
    "prompts.instructions",
    "prompts.layout",
    "prompts.no_answer",
    "retrieval.similarity",
    "retrieval.search",
    "retrieval.top_k",
    "reranking.enabled",
    "context.passages",
    "context.passage_text",
    "generation.reasoning_effort",
    "generation.max_output_tokens",
    "generation.temperature",
    "generation.prompt_cache",
    "generation.service_tier",
    "limits.timeout_seconds",
    "limits.max_calls",
    "limits.retry_wait_seconds",
    "seeds",
    "concurrency",
)
# A value outside the rule of each field (data-model.md, the column "Rule").
OUTSIDE_THE_RULE = [
    ("index", 5),
    ("index", ""),
    ("models.embedding", 5),
    ("models.generation", None),
    ("prompts.instructions", ""),
    ("prompts.instructions", 5),
    ("prompts.layout", "question-passages-v1"),
    ("prompts.no_answer", 5),
    ("retrieval.similarity", "dot"),
    ("retrieval.search", "approximate"),
    ("retrieval.top_k", 0),
    ("retrieval.top_k", "5"),
    ("retrieval.top_k", 2.5),
    ("reranking.enabled", True),
    ("reranking.enabled", "false"),
    ("context.passages", "first-two"),
    ("context.passage_text", "cut"),
    ("generation.reasoning_effort", 5),
    ("generation.max_output_tokens", 0),
    ("generation.max_output_tokens", "1000"),
    ("generation.temperature", 0.2),
    ("generation.prompt_cache", "on"),
    ("generation.service_tier", "flex"),
    ("limits.timeout_seconds", 0),
    ("limits.timeout_seconds", -1),
    ("limits.timeout_seconds", "60"),
    ("limits.max_calls", 1),
    ("limits.max_calls", 2.5),
    ("limits.retry_wait_seconds", -0.1),
    ("limits.retry_wait_seconds", "2"),
    ("seeds", {"generation": 7}),
    ("seeds", []),
    ("concurrency", 2),
    ("concurrency", 0),
]


def load():
    """Import the module; it fails while `src/wixqa_rag/pipelineconfig.py` does not exist."""
    return importlib.import_module("wixqa_rag.pipelineconfig")


@pytest.fixture
def read_document(tmp_path):
    """Write a config into a temporary directory, under the name it states, and read it."""

    def read(document: dict, file_name: str | None = None):
        name = document.get("name") if isinstance(document.get("name"), str) else "unnamed"
        file = write_json(tmp_path / (file_name or f"{name}.json"), document)
        return load().read(file)

    return read


def reason_of(read_document, document: dict, file_name: str | None = None) -> str:
    """The reason for which a config is not sound; the test fails when it is read."""
    module = load()
    with pytest.raises(module.NotSound) as refused:
        read_document(document, file_name)
    reason = refused.value.reason
    assert isinstance(reason, str) and reason and "\n" not in reason, "one line"
    return reason


# --- Sound configs ------------------------------------------------------------------------------


def test_baseline_001_is_read_as_the_contract_gives_it(read_document):
    """tasks.md, T054: "`baseline-001` as contracts/records.md gives it"; contracts/
    pipeline.md, `PipelineConfig`: the name, and every value as an attribute."""
    config = read_document(baseline_001())

    assert config.name == "baseline-001"
    assert config.index == "wixqa-001"
    assert config.embedding_model == "text-embedding-3-small"
    assert config.generation_model == "gpt-6-luna"
    assert config.instructions == baseline_001()["prompts"]["instructions"]
    assert config.no_answer == "I don't know."
    assert config.top_k == 5
    assert config.reasoning_effort == "none"
    assert config.max_output_tokens == 1000
    assert config.service_tier == "default"
    assert config.timeout_seconds == 60
    assert config.max_calls == 4
    assert config.retry_wait_seconds == 2
    assert [dict(price) for price in config.prices] == baseline_001()["prices"]


def test_the_document_is_the_file_without_its_name_in_the_order_of_the_contract(read_document):
    """contracts/pipeline.md: "`document` (the fields of the file without `name`, in the
    order of the contract: what goes into `config` of `run.json`)". Its JSON text is that of
    the file's fields after `name`."""
    config = read_document(baseline_001())
    expected = baseline_001()
    del expected["name"]

    assert config.document == expected
    assert json.dumps(config.document) == json.dumps(expected), "the keys in their order"
    assert "name" not in config.document


@pytest.mark.parametrize("name", EXAMPLES)
def test_an_example_config_is_read(name):
    """tasks.md, T054: "the five example configs read". Each is sound (data-model.md,
    "`tests/data/configs/`"): `harness-other-embedding.json` among them, which "passes step
    4" and is refused only at step 10."""
    config = load().read(CONFIGS / f"{name}.json")
    document = example_config(name)

    assert config.name == name
    assert config.index == document["index"]
    assert config.embedding_model == document["models"]["embedding"]
    assert config.generation_model == document["models"]["generation"]
    assert config.top_k == document["retrieval"]["top_k"]
    assert config.max_output_tokens == document["generation"]["max_output_tokens"]
    assert config.timeout_seconds == document["limits"]["timeout_seconds"]
    assert config.max_calls == document["limits"]["max_calls"]
    assert config.retry_wait_seconds == document["limits"]["retry_wait_seconds"]
    assert [dict(price) for price in config.prices] == document["prices"]
    assert config.document == {key: value for key, value in document.items() if key != "name"}


def test_harness_json_has_the_limits_of_the_example(read_document):
    """data-model.md, the row of `harness.json`: k = 3, 300 output tokens, a time limit of 2
    seconds, 4 model calls and a wait of 0.1 seconds: a number may be whole or not."""
    config = load().read(CONFIGS / "harness.json")

    assert (config.top_k, config.max_output_tokens) == (3, 300)
    assert (config.timeout_seconds, config.max_calls, config.retry_wait_seconds) == (2, 4, 0.1)


def test_reading_a_config_does_not_change_the_file(tmp_path):
    """contracts/records.md, "Pipeline config": "Read by `run make --config`; never written
    by a command." """
    file = write_json(tmp_path / "baseline-001.json", baseline_001())
    before = file.read_bytes()

    load().read(file)

    assert file.read_bytes() == before
    assert sorted(entry.name for entry in tmp_path.iterdir()) == ["baseline-001.json"]


@pytest.mark.parametrize(
    ("path", "value"),
    [
        ("retrieval.top_k", 1),
        ("generation.max_output_tokens", 1),
        ("generation.reasoning_effort", "low"),
        ("limits.timeout_seconds", 0.5),
        ("limits.max_calls", 2),
        ("limits.retry_wait_seconds", 0),
        ("prompts.no_answer", "No answer."),
    ],
)
def test_a_value_at_the_edge_of_its_rule_is_sound(read_document, path, value):
    """data-model.md, the column "Rule": `top_k` at least 1; `max_output_tokens` at least 1;
    the reasoning effort "sent as it stands"; a time limit above 0; at least 2 model calls; a
    wait of 0 or more; a sentence of its own."""
    read_document(changed(baseline_001(), path, value))


# --- Step 4: a config that is not sound ---------------------------------------------------------


@pytest.mark.parametrize("field", FIELDS)
def test_a_config_without_a_field_is_not_sound_and_the_reason_names_the_field(read_document, field):
    """data-model.md, "Pipeline config", rule 1: "Every field of the table is required. A
    config that lacks one ... is not sound (FR-012, step 4), and the reason names the field";
    "The steps before a run", step 4: `the config <FILE> lacks <field>`."""
    reason = reason_of(read_document, without(baseline_001(), field))

    assert f"lacks {field}" in reason, reason


def test_a_config_without_its_name_is_not_sound(read_document):
    """The same rule for `name`, the first field of the table."""
    reason = reason_of(read_document, without(baseline_001(), "name"), "baseline-001.json")

    assert "lacks name" in reason, reason


@pytest.mark.parametrize(("field", "value"), OUTSIDE_THE_RULE)
def test_a_value_outside_the_rule_of_its_field_is_not_sound_and_the_reason_names_the_field(
    read_document, field, value
):
    """data-model.md, rule 1: a config that "has one of another type or outside its rule, is
    not sound ..., and the reason names the field"; step 4: `… has a <field> that is not
    <rule>`."""
    reason = reason_of(read_document, changed(baseline_001(), field, value))

    assert f"has a {field} that is not" in reason, reason


@pytest.mark.parametrize("name", ["Baseline-001", "baseline_001", "baseline--001", "-baseline", ""])
def test_a_name_of_another_form_is_not_sound(read_document, name):
    """data-model.md, `name`: "lower-case letters, digits and single hyphens"."""
    reason = reason_of(read_document, changed(baseline_001(), "name", name), "some.json")

    assert "name" in reason, reason


def test_a_name_that_is_not_the_name_of_the_file_is_not_sound(read_document):
    """data-model.md, `name`: "The name of the file without `.json`". A config that states
    another name than its file is not the config that the operator named."""
    reason = reason_of(read_document, baseline_001(), "baseline-002.json")

    assert "name" in reason, reason


@pytest.mark.parametrize(
    ("path", "named"),
    [
        ("note", "note"),
        ("limits.budget_usd", "limits.budget_usd"),
        ("generation.top_p", "generation.top_p"),
        ("retrieval.rerank", "retrieval.rerank"),
        ("experiment", "experiment"),
        ("dataset", "dataset"),
    ],
)
def test_a_further_field_is_not_sound(read_document, path, named):
    """data-model.md, rule 2: "A further field is not sound either: the config is what a paid
    run does, and a field that the command does not know would be recorded as if it
    mattered"; step 4: `… has the field <field>, which is not a field of a pipeline config`.
    `dataset` and `experiment` are added by the run and are no fields of the file."""
    document = baseline_001()
    target = document
    *parents, last = path.split(".")
    for key in parents:
        target = target[key]
    target[last] = None if path == "experiment" else 1

    reason = reason_of(read_document, document)

    assert f"has the field {named}, which is not a field of a pipeline config" in reason, reason


@pytest.mark.parametrize("which", ["embedding", "generation"])
def test_a_model_without_a_price_is_not_sound(read_document, which):
    """tasks.md, T054: "a model without a price"; FR-012, step 4: "every model it names has a
    price"; step 4: `… has no price for the model <model>`."""
    document = baseline_001()
    model = document["models"][which]
    document["prices"] = [price for price in document["prices"] if price["model"] != model]

    reason = reason_of(read_document, document)

    assert f"has no price for the model {model}" in reason, reason


def test_a_config_without_prices_is_not_sound(read_document):
    """data-model.md, rule 1, for `prices[]`."""
    reason = reason_of(read_document, without(baseline_001(), "prices"))

    assert "prices" in reason, reason


def bad_prices() -> list[tuple[str, list]]:
    prices = baseline_001()["prices"]
    luna = prices[1]
    return [
        ("a model twice", [prices[0], luna, dict(luna)]),
        ("not a list", {"gpt-6-luna": 0.1}),
        (
            "a price without its output price",
            [prices[0], {k: v for k, v in luna.items() if k != "usd_per_million_output_tokens"}],
        ),
        ("a price that is a text", [prices[0], luna | {"usd_per_million_input_tokens": "0.1"}]),
        ("a negative price", [prices[0], luna | {"usd_per_million_output_tokens": -0.5}]),
    ]


@pytest.mark.parametrize(
    "prices", [value for _, value in bad_prices()], ids=[name for name, _ in bad_prices()]
)
def test_prices_outside_their_rule_are_not_sound(read_document, prices):
    """data-model.md, `prices[]`: "As in spec 2: `model`, `usd_per_million_input_tokens`,
    `usd_per_million_output_tokens`; one for each of the two models, none twice". The reason
    names `prices`."""
    reason = reason_of(read_document, changed(baseline_001(), "prices", prices))

    assert "prices" in reason, reason


def test_the_reason_names_the_file(read_document, tmp_path):
    """data-model.md, step 4: "`the config <FILE> lacks <field>`"; contracts/cli.md: a reason
    "always names the file, the field ... concerned"."""
    reason = reason_of(read_document, without(baseline_001(), "limits.max_calls"))

    assert "baseline-001.json" in reason, reason
    assert reason.startswith("the config "), reason


# --- Step 3: a file that cannot be read ---------------------------------------------------------


def test_a_file_that_does_not_exist_cannot_be_read(tmp_path):
    """data-model.md, step 3: "The config file exists and is one JSON object"."""
    with pytest.raises(load().ConfigError):
        load().read(tmp_path / "no-such-config.json")


@pytest.mark.parametrize(
    "text",
    ["", "{", "not json", "[]", '[{"name": "baseline-001"}]', '"baseline-001"', "5", "null"],
    ids=["empty", "cut off", "words", "a list", "a list of one", "a text", "a number", "null"],
)
def test_a_file_that_is_not_one_json_object_cannot_be_read(tmp_path, text):
    """tasks.md, T054: "a file that is not one JSON object raises `ConfigError`": step 3 and
    not step 4, so the verdict is "not carried out" and not "refused"."""
    file = tmp_path / "baseline-001.json"
    file.write_text(text, encoding="utf-8")
    module = load()

    with pytest.raises(module.ConfigError):
        module.read(file)


def test_a_file_that_is_not_utf8_cannot_be_read(tmp_path):
    """contracts/records.md: "Every file is UTF-8 text." """
    file = tmp_path / "baseline-001.json"
    file.write_bytes(b'{"name": "baseline-001\xff"}')
    module = load()

    with pytest.raises(module.ConfigError):
        module.read(file)


def test_a_directory_in_place_of_the_file_cannot_be_read(tmp_path):
    """Step 3, for a path that is no file."""
    (tmp_path / "baseline-001.json").mkdir()
    module = load()

    with pytest.raises(module.ConfigError):
        module.read(tmp_path / "baseline-001.json")


def test_the_two_exceptions_are_two_kinds(read_document):
    """FR-012: step 3 ends as not carried out and step 4 as refused, so the caller has to
    tell them apart: a config that is not sound is not a file that cannot be read."""
    module = load()

    assert not issubclass(module.NotSound, module.ConfigError)
    assert not issubclass(module.ConfigError, module.NotSound)

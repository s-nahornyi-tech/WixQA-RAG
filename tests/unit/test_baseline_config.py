"""The config of the baseline (task T089 of spec 3): the file
`evals/configs/baseline-001.json`.

Covers:

- spec.md, FR-002: "Everything that the pipeline does with a question MUST follow from one
  *pipeline config*: a document kept in the repository, so that what a paid run will do can
  be read before it starts. ... The config of the baseline is `baseline-001`", with the table
  of its values; FR-005: the instructions of `baseline-001`;
- contracts/records.md, "Pipeline config": the document of `evals/configs/baseline-001.json`,
  "written with an indentation of two spaces and a line feed at the end";
- data-model.md, "Pipeline config", the column `baseline-001`, and "Example data",
  "`tests/data/configs/`": `example-provider.json` is "`baseline-001` with `name`
  `example-provider` and `index` `example`: the real models, for AC-032".

tasks.md, T089: the file "is, byte for byte, the document of contracts/records.md"; "its
instructions are the text of FR-005 of spec.md"; "`tests/data/configs/example-provider.json`
differs from it in `name` and `index` only".

**The document is written here by hand**, as `BASELINE_001`, so that a change of a value of
the baseline, a price for example, changes this test first (tasks.md, T101). Two tests keep
the copy honest: they read the block of contracts/records.md and the block of FR-005 of
spec.md from the documents themselves and compare them with the copy. These two test the
copy and the documents, not the code, and pass while the file does not exist; every other
test here reads the file and fails until it is written (T091).

Every value of the document is "chosen as a starting point, no run" (spec.md, "Evidence");
none is a finding. The two prices are those read on 2026-11-29 (research.md, section 3); a
person confirms them before the first paid call.

The documents named are in specs/003-end-to-end-skeleton/. Nothing here needs the store, a
provider or the dataset host.
"""

import importlib
import json
from pathlib import Path

import pytest
from _skeleton_helpers import INSTRUCTIONS, baseline_001

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
SPEC = REPOSITORY_ROOT / "specs" / "003-end-to-end-skeleton"
BASELINE_FILE = REPOSITORY_ROOT / "evals" / "configs" / "baseline-001.json"
EXAMPLE_PROVIDER_FILE = REPOSITORY_ROOT / "tests" / "data" / "configs" / "example-provider.json"

# contracts/records.md, "Pipeline config": `evals/configs/baseline-001.json`, copied by hand,
# line for line. The file ends with one line feed.
BASELINE_001 = """\
{
  "name": "baseline-001",
  "index": "wixqa-001",
  "models": {
    "embedding": "text-embedding-3-small",
    "generation": "gpt-6-luna"
  },
  "prompts": {
    "instructions": "You answer questions from users of Wix, a website builder. Use only the help-center passages given in the message. When the answer is a procedure, give the steps in order. Do not add anything that the passages do not say. If the passages do not contain what is needed to answer the question, reply with exactly this sentence and nothing else: I don't know.",
    "layout": "passages-question-v1",
    "no_answer": "I don't know."
  },
  "retrieval": {
    "similarity": "cosine",
    "search": "exact",
    "top_k": 5
  },
  "reranking": {
    "enabled": false
  },
  "context": {
    "passages": "all-retrieved",
    "passage_text": "whole"
  },
  "generation": {
    "reasoning_effort": "none",
    "max_output_tokens": 1000,
    "temperature": null,
    "prompt_cache": "off",
    "service_tier": "default"
  },
  "limits": {
    "timeout_seconds": 60,
    "max_calls": 4,
    "retry_wait_seconds": 2
  },
  "seeds": {},
  "concurrency": 1,
  "prices": [
    {
      "model": "text-embedding-3-small",
      "usd_per_million_input_tokens": 0.02,
      "usd_per_million_output_tokens": 0.0
    },
    {
      "model": "gpt-6-luna",
      "usd_per_million_input_tokens": 0.1,
      "usd_per_million_output_tokens": 0.5
    }
  ]
}
"""  # noqa: E501

# spec.md, FR-005: "The instructions of `baseline-001`", copied by hand.
INSTRUCTIONS_OF_FR_005 = (
    "You answer questions from users of Wix, a website builder. Use only the help-center "
    "passages given in the message. When the answer is a procedure, give the steps in order. "
    "Do not add anything that the passages do not say. If the passages do not contain what is "
    "needed to answer the question, reply with exactly this sentence and nothing else: "
    "I don't know."
)

# spec.md, FR-002: the table of `baseline-001`, as dotted paths of data-model.md, "Pipeline
# config". The prices are not in the table: they are "those the provider publishes for the two
# models on the day of the plan".
VALUES_OF_FR_002 = {
    "index": "wixqa-001",
    "models.embedding": "text-embedding-3-small",
    "retrieval.similarity": "cosine",
    "retrieval.search": "exact",
    "retrieval.top_k": 5,
    "reranking.enabled": False,
    "context.passages": "all-retrieved",
    "context.passage_text": "whole",
    "models.generation": "gpt-6-luna",
    "generation.reasoning_effort": "none",
    "generation.temperature": None,
    "generation.prompt_cache": "off",
    "generation.service_tier": "default",
    "generation.max_output_tokens": 1000,
    "prompts.instructions": INSTRUCTIONS_OF_FR_005,
    "prompts.layout": "passages-question-v1",
    "prompts.no_answer": "I don't know.",
    "limits.timeout_seconds": 60,
    "limits.max_calls": 4,
    "limits.retry_wait_seconds": 2,
    "concurrency": 1,
    "seeds": {},
}


def block_after(document: Path, heading: str, fence: str) -> str:
    """The text of the first fenced block of a Markdown document that follows the line
    `heading`: the lines between the opening fence and the closing one, each without the
    indentation of the fence, with a line feed after each."""
    lines = document.read_text(encoding="utf-8").split("\n")
    start = next(number for number, line in enumerate(lines) if line.strip() == heading)
    opening = next(
        number for number in range(start + 1, len(lines)) if lines[number].strip() == fence
    )
    indentation = len(lines[opening]) - len(lines[opening].lstrip())
    closing = next(
        number for number in range(opening + 1, len(lines)) if lines[number].strip() == "```"
    )
    return "".join(line[indentation:] + "\n" for line in lines[opening + 1 : closing])


def at(document: dict, path: str):
    for key in path.split("."):
        document = document[key]
    return document


def file_bytes() -> bytes:
    """The bytes of the config of the baseline; the test fails while the file does not exist."""
    if not BASELINE_FILE.is_file():
        pytest.fail(
            "evals/configs/baseline-001.json does not exist: the config of the baseline is "
            "not in the repository yet (tasks.md, T091)",
            pytrace=False,
        )
    return BASELINE_FILE.read_bytes()


# --- The copy of this test and the documents ----------------------------------------------------


def test_the_copy_of_this_test_is_the_document_of_the_contract():
    """contracts/records.md, "Pipeline config": the block under
    "`evals/configs/baseline-001.json`:" is, character for character, the copy that the
    tests below compare the file with; the helper of the other unit tests holds the same
    document. This test reads no file of `evals/`."""
    in_the_contract = block_after(
        SPEC / "contracts" / "records.md", "`evals/configs/baseline-001.json`:", "```json"
    )

    assert in_the_contract == BASELINE_001
    assert json.loads(BASELINE_001) == baseline_001()
    assert json.dumps(json.loads(BASELINE_001), indent=2, ensure_ascii=False) + "\n" == (
        BASELINE_001
    ), 'contracts/records.md: "an indentation of two spaces and a line feed at the end"'


def test_the_instructions_of_this_test_are_the_text_of_fr_005():
    """spec.md, FR-005: the block under "The instructions of `baseline-001`:" is the text
    that the tests below compare the config with. This test reads no file of `evals/`."""
    in_the_spec = block_after(SPEC / "spec.md", "The instructions of `baseline-001`:", "```text")

    assert in_the_spec == INSTRUCTIONS_OF_FR_005 + "\n"
    assert INSTRUCTIONS == INSTRUCTIONS_OF_FR_005
    assert len(INSTRUCTIONS_OF_FR_005.encode("utf-8")) == 356, (
        'data-model.md, "What the run on the example gives": the instructions have 356 bytes'
    )
    assert json.loads(BASELINE_001)["prompts"]["instructions"] == INSTRUCTIONS_OF_FR_005


# --- The file -----------------------------------------------------------------------------------


def test_the_config_of_the_baseline_is_byte_for_byte_the_document_of_the_contract():
    """tasks.md, T089: "`evals/configs/baseline-001.json` is, byte for byte, the document of
    contracts/records.md, "Pipeline config"": two spaces of indentation, the fields in the
    order of the contract, one line feed at the end, UTF-8."""
    assert file_bytes() == BASELINE_001.encode("utf-8")


def test_the_instructions_of_the_baseline_are_the_text_of_fr_005():
    """tasks.md, T089: "its instructions are the text of FR-005 of spec.md"; FR-002: the
    sentence for "cannot answer" is `I don't know.`, the sentence that the instructions end
    with."""
    config = json.loads(file_bytes())

    assert config["prompts"]["instructions"] == INSTRUCTIONS_OF_FR_005
    assert config["prompts"]["instructions"].endswith(": " + config["prompts"]["no_answer"])


@pytest.mark.parametrize("path", VALUES_OF_FR_002)
def test_the_config_of_the_baseline_has_the_value_of_the_table_of_fr_002(path):
    """spec.md, FR-002: every row of the table "Value in `baseline-001`"."""
    config = json.loads(file_bytes())

    value = at(config, path)
    assert value == VALUES_OF_FR_002[path] and type(value) is type(VALUES_OF_FR_002[path])


def test_the_config_of_the_baseline_has_one_price_for_each_of_its_two_models():
    """FR-002, "Prices"; FR-012, step 4: "every model it names has a price"; data-model.md,
    "Pipeline config": "one for each of the two models, none twice". The values are those of
    contracts/records.md, read on 2026-11-29 (research.md, section 3)."""
    config = json.loads(file_bytes())

    assert config["prices"] == [
        {
            "model": "text-embedding-3-small",
            "usd_per_million_input_tokens": 0.02,
            "usd_per_million_output_tokens": 0.0,
        },
        {
            "model": "gpt-6-luna",
            "usd_per_million_input_tokens": 0.1,
            "usd_per_million_output_tokens": 0.5,
        },
    ]
    assert sorted(price["model"] for price in config["prices"]) == sorted(config["models"].values())


def test_the_config_of_the_baseline_is_named_by_its_file_and_is_sound():
    """data-model.md, "Pipeline config": `name` is "the name of the file without `.json`";
    FR-012, steps 3 and 4: the config can be read and is sound, so that AC-016 and AC-033
    reach the settings. contracts/pipeline.md, "`wixqa_rag.pipelineconfig`": `read`."""
    assert json.loads(file_bytes())["name"] == BASELINE_FILE.stem == "baseline-001"

    pipelineconfig = importlib.import_module("wixqa_rag.pipelineconfig")
    pipelineconfig.read(BASELINE_FILE)  # Raises `ConfigError` or `NotSound` otherwise.


def test_the_example_config_of_the_provider_check_differs_in_name_and_index_only():
    """tasks.md, T089: "`tests/data/configs/example-provider.json` differs from it in `name`
    and `index` only"; AC-032: "`example-provider.json` is `baseline-001` with the index
    `example` of spec 1 in place of `wixqa-001`". So the three-question check sends the
    requests of the baseline: the same models, instructions, settings and prices."""
    baseline = json.loads(file_bytes())
    example = json.loads(EXAMPLE_PROVIDER_FILE.read_bytes())

    assert list(example) == list(baseline), "the same fields in the same order"
    different = [name for name in baseline if example[name] != baseline[name]]
    assert different == ["name", "index"]
    assert (example["name"], example["index"]) == ("example-provider", "example")
    assert (baseline["name"], baseline["index"]) == ("baseline-001", "wixqa-001")
    expected = json.dumps(
        baseline | {"name": "example-provider", "index": "example"}, indent=2, ensure_ascii=False
    )
    assert EXAMPLE_PROVIDER_FILE.read_text(encoding="utf-8") == expected + "\n", (
        "written as the contract writes a config: every other byte is that of the baseline"
    )

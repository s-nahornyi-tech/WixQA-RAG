"""The setting `retrieval.method` of a pipeline config (task T019 of
specs/006-exp-hybrid-search/tasks.md): `pipelineconfig.read` of
`src/wixqa_rag/pipelineconfig.py`.

Covers each row of data-model.md, "The setting `retrieval.method`", with its reason text:

| Value in the config file | Sound | What is recorded in `config` of `run.json` |
|---|---|---|
| The key is absent | Yes | No key `method`: byte for byte as before |
| `"hybrid-rrf-v1"` | Yes, once `hybrid.CANDIDATES_PER_LIST` is set | `"method": "hybrid-rrf-v1"` |
| `"dense"` | No | `retrieval.method: dense is the method of a config without this setting; write no
  setting for it` |
| Any other value, `null` included | No | `retrieval.method: <value as JSON> is not a method;
  the one method that is written is hybrid-rrf-v1` |
| `"hybrid-rrf-v1"` while *N* is not set | No | `retrieval.method: the recipe hybrid-rrf-v1 has
  no number of candidates per list yet (spec 006, FR-027)` |

and spec.md, FR-001 (one setting; absent means `dense`; `dense` written and every other value
refused, with a reason that names `retrieval.method`), FR-011 (a config without the setting is
read exactly as before this feature) and FR-027 (no run of `hybrid-rrf-v1` before *N* is
recorded; research.md, section 5).

**Readings these tests rest on.** A refusal is `pipelineconfig.NotSound`, as every config that
is not sound (spec 3, step 4), and its `reason` is the text of the table: contracts/cli.md
prints it as `reason: retrieval.method: …`. The reader looks at `hybrid.CANDIDATES_PER_LIST`
when it reads a config, so a test sets the constant with `monkeypatch` on the module
`wixqa_rag.hybrid` to read a config of `hybrid-rrf-v1` as it will be read once the owner's
value is in the code; no test records a run with that value. `document` is the attribute of
spec 3 that goes into `config` of `run.json`; with the method, the key `method` stands after
`top_k`, the place that data-model.md, "Example data for the checks", and contracts/records.md,
"`run.json` of the experiment run", give it.

The tests that refuse or accept the setting fail while `pipelineconfig.read` knows no such
field (it refuses it as a further field, with another reason) and while `wixqa_rag.hybrid`
does not exist.
"""

import importlib
import json
from pathlib import Path

import pytest

CONFIGS = Path(__file__).resolve().parents[1] / "data" / "configs"

DENSE_REASON = (
    "retrieval.method: dense is the method of a config without this setting; "
    "write no setting for it"
)
NO_N_REASON = (
    "retrieval.method: the recipe hybrid-rrf-v1 has no number of candidates per list yet "
    "(spec 006, FR-027)"
)


def unknown_reason(value) -> str:
    return (
        f"retrieval.method: {json.dumps(value)} is not a method; "
        "the one method that is written is hybrid-rrf-v1"
    )


def pipelineconfig():
    return importlib.import_module("wixqa_rag.pipelineconfig")


def harness() -> dict:
    return json.loads((CONFIGS / "harness.json").read_text(encoding="utf-8"))


def write_config(tmp_path: Path, name: str, method=None, *, absent: bool = False) -> Path:
    """`harness.json` with its name and, unless `absent`, `retrieval.method` after
    `top_k`."""
    document = harness()
    document["name"] = name
    if not absent:
        document["retrieval"]["method"] = method
    file = tmp_path / f"{name}.json"
    file.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    return file


@pytest.fixture
def n_set(monkeypatch):
    """`hybrid.CANDIDATES_PER_LIST` as it will be once the owner's value is in the code."""
    monkeypatch.setattr("wixqa_rag.hybrid.CANDIDATES_PER_LIST", 50)


@pytest.fixture
def n_not_set(monkeypatch):
    """`hybrid.CANDIDATES_PER_LIST` as research.md, section 5, has it today: `None`."""
    monkeypatch.setattr("wixqa_rag.hybrid.CANDIDATES_PER_LIST", None)


def document_of_today(file: Path) -> dict:
    """What spec 3's reader gives as `document` for a config without the setting: the fields
    of the file without `name`, in the order of spec 3's contract, which the example configs
    already have."""
    document = json.loads(file.read_text(encoding="utf-8"))
    document.pop("name")
    return document


def refused(file: Path) -> str:
    module = pipelineconfig()
    with pytest.raises(module.NotSound) as raised:
        module.read(file)
    return raised.value.reason


# --- The key is absent -------------------------------------------------------------------------


def test_a_config_without_the_setting_gives_the_document_of_today_byte_for_byte():
    """FR-001 and FR-011; data-model.md, the first row: "No key `method`: byte for byte as
    before". This test passes before the feature and must go on passing."""
    file = CONFIGS / "harness.json"
    config = pipelineconfig().read(file)
    assert "method" not in config.document["retrieval"]
    assert json.dumps(config.document) == json.dumps(document_of_today(file))
    assert config.top_k == 3


def test_a_config_without_the_setting_is_read_as_before_once_n_is_set(n_set):
    """The same, with the owner's value in the code: *N* changes nothing for a config without
    the setting."""
    file = CONFIGS / "harness.json"
    config = pipelineconfig().read(file)
    assert "method" not in config.document["retrieval"]
    assert json.dumps(config.document) == json.dumps(document_of_today(file))
    assert config.top_k == 3


def test_the_baseline_config_has_no_setting_and_is_read_as_before():
    """FR-001: "the config `baseline-001` and the record of the baseline run have no such
    setting, and both stay as they are"."""
    file = Path(__file__).resolve().parents[2] / "evals" / "configs" / "baseline-001.json"
    config = pipelineconfig().read(file)
    assert "method" not in config.document["retrieval"]
    assert json.dumps(config.document) == json.dumps(document_of_today(file))


# --- "hybrid-rrf-v1" ---------------------------------------------------------------------------


def test_the_one_written_method_is_sound_once_n_is_set(tmp_path, n_set):
    """data-model.md, the second row: `"method": "hybrid-rrf-v1"` in `config` of `run.json`,
    after `top_k`; nothing else of the document differs from that of `harness.json`."""
    file = write_config(tmp_path, "harness-hybrid", "hybrid-rrf-v1")
    config = pipelineconfig().read(file)
    retrieval = config.document["retrieval"]
    assert list(retrieval) == ["similarity", "search", "top_k", "method"]
    assert retrieval["method"] == "hybrid-rrf-v1"
    expected = document_of_today(CONFIGS / "harness.json")
    expected["retrieval"]["method"] = "hybrid-rrf-v1"
    assert json.dumps(config.document) == json.dumps(expected)
    assert config.name == "harness-hybrid"


def test_the_example_config_of_the_checks_is_sound_once_n_is_set(n_set):
    """tests/data/configs/harness-hybrid.json, the config of AC-001 to AC-003."""
    config = pipelineconfig().read(CONFIGS / "harness-hybrid.json")
    assert config.document["retrieval"]["method"] == "hybrid-rrf-v1"


def test_the_one_written_method_is_refused_while_n_is_not_set(tmp_path, n_not_set):
    """data-model.md, the last row; research.md, section 5; FR-027: "Until it is recorded, the
    experiment run MUST NOT be started"."""
    file = write_config(tmp_path, "harness-hybrid", "hybrid-rrf-v1")
    assert refused(file) == NO_N_REASON


def test_the_example_config_of_the_checks_is_refused_while_n_is_not_set(n_not_set):
    assert refused(CONFIGS / "harness-hybrid.json") == NO_N_REASON


# --- "dense" -----------------------------------------------------------------------------------


@pytest.mark.parametrize("state", ["n_set", "n_not_set"])
def test_dense_written_is_refused(tmp_path, state, request):
    """FR-001: "A config MUST NOT write the value `dense`"; data-model.md, the third row."""
    request.getfixturevalue(state)
    file = write_config(tmp_path, "harness-written-dense", "dense")
    assert refused(file) == DENSE_REASON


def test_the_example_config_with_dense_written_is_refused(n_set):
    """tests/data/configs/harness-method-dense.json, the config of AC-004."""
    assert refused(CONFIGS / "harness-method-dense.json") == DENSE_REASON


# --- Any other value ---------------------------------------------------------------------------

OTHER_VALUES = [
    None,
    "hybrid-rrf-v2",
    "",
    "Hybrid-RRF-v1",
    "hybrid-rrf-v1 ",
    "DENSE",
    "bm25",
    1,
    True,
    False,
    0.5,
    [],
    ["hybrid-rrf-v1"],
    {},
    {"name": "hybrid-rrf-v1"},
]


@pytest.mark.parametrize("value", OTHER_VALUES, ids=[json.dumps(value) for value in OTHER_VALUES])
@pytest.mark.parametrize("state", ["n_set", "n_not_set"])
def test_any_other_value_is_refused_with_the_value_as_json(tmp_path, value, state, request):
    """FR-001: "Any other value is refused in the same way"; data-model.md, the fourth row:
    `retrieval.method: <value as JSON> is not a method; ...`, `null` included (research.md,
    section 6: the leaf is never `null` in a sound config)."""
    request.getfixturevalue(state)
    file = write_config(tmp_path, "harness-other-method", value)
    assert refused(file) == unknown_reason(value)


def test_the_example_config_with_an_unknown_method_is_refused(n_set):
    """tests/data/configs/harness-method-unknown.json, the config of AC-004."""
    assert refused(CONFIGS / "harness-method-unknown.json") == unknown_reason("hybrid-rrf-v2")


@pytest.mark.parametrize("value", ["dense", "hybrid-rrf-v2", None, "hybrid-rrf-v1"])
def test_every_reason_names_the_setting(tmp_path, value, n_not_set):
    """FR-001 and AC-004: the reason "names `retrieval.method`"."""
    file = write_config(tmp_path, "harness-named", value)
    assert refused(file).startswith("retrieval.method: ")


# --- Only `retrieval` holds the setting --------------------------------------------------------


def test_a_method_outside_retrieval_is_still_a_further_field(tmp_path, n_set):
    """FR-001: the way of finding passages is "one config setting, `retrieval.method`, and
    nothing else"; spec 3's rule 2 holds for every other key: a field `method` at the top or
    in another object is not sound, with spec 3's reason."""
    document = harness()
    document["name"] = "harness-method-at-top"
    document["method"] = "hybrid-rrf-v1"
    file = tmp_path / "harness-method-at-top.json"
    file.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    reason = refused(file)
    assert "method" in reason and "not a field of a pipeline config" in reason

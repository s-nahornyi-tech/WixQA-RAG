"""Acceptance test of check AC-005 (specs/018-exp-embedding-large/spec.md, "Acceptance
Checks").

The records of `wixqa-003` match those of `wixqa-001` in corpus, splitting and passages; they
name the large embedding model at 3072 numbers and its price; the audit passed; the snapshot
names the release `index-wixqa-003`. Covers FR-006. Spends nothing; reads the records that
the label `acceptance:full` added.
"""

import json
from pathlib import Path

INDEXES = Path(__file__).resolve().parents[2] / "evals" / "indexes"
SAME = ("dataset", "splitting", "articles", "passages", "articles_without_passages")


def read(index: str, name: str) -> dict:
    return json.loads((INDEXES / index / f"{name}.json").read_text(encoding="utf-8"))


def test_ac_005_the_records_of_wixqa_003_match_wixqa_001_with_the_large_model():
    large, small = read("wixqa-003", "build"), read("wixqa-001", "build")
    for field in SAME:
        assert large[field] == small[field], f"AC-005: {field} differs from wixqa-001"
    embedding = large["embedding"]
    assert embedding["provider"] == "openai"
    assert embedding["model_requested"] == "text-embedding-3-large"
    assert isinstance(embedding["model_reported"], str) and embedding["model_reported"]
    assert embedding["dimensions"] == 3072
    assert large["price_usd_per_million_tokens"] == 0.13
    assert large["uncommitted_changes"] is False

    audit = read("wixqa-003", "audit")
    assert audit["outcome"] == "passed"
    assert audit["articles_in_index"] == 6221

    assert read("wixqa-003", "snapshot")["release_tag"] == "index-wixqa-003"

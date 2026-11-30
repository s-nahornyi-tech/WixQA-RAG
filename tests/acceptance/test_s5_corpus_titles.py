"""The corpus check of spec 5 (specs/005-exp-title-in-passage/research.md, section 3; tasks.md,
T014): the facts of the whole pinned corpus that FR-008, FR-009 and FR-010 require before the
paid build of `wixqa-002`, counted at no cost.

The test reads the corpus of the default data directory, `data/wixqa/<revision>/`, that the
test of spec 1's AC-001 (tests/acceptance/test_ac_001_dataset_fetch.py) fetched in the same run
of the scope `full`; it fetches nothing itself. It calls no provider and spends nothing.

It works out the rule `title-line-pack-v1` by itself from `splitting.split` of `line-pack-v1`,
which exists before spec 5, and data-model.md, "The splitting rule `title-line-pack-v1`":
passage 0 unchanged, every later passage the title, a line feed and the passage of
`line-pack-v1`, the title the first line of passage 0. So it can run before the code of spec 5
exists, and it checks that code independently later; it does not call `split_with_title`.

It **prints**, inside `with capsys.disabled():`, every number of the table of research.md,
section 3, so that the lines reach the log of the job:

- the articles; the passages under `line-pack-v1`; the later passages (`passage_no` ≥ 1);
- the longest title, in characters and in UTF-8 bytes, each with its article id;
- the longest passage under `title-line-pack-v1`, in characters and in UTF-8 bytes, each with
  its article id and number;
- *S*: the sum, over the later passages, of the UTF-8 bytes of the title plus 1;
- the titles equal to the url: first lines whose slug equals the last path segment of the
  article's url;
- the titles close to the url: first lines whose words share at least half with that segment
  (|A ∩ B| ÷ |A ∪ B| ≥ 0.5), an equal title counted among them;
- every other article, with its id, its first line and the segment.

The *slug* of a text: lower case; `'` and `’` removed; every run of characters other than `a`
to `z` and `0` to `9` replaced by one `-`; `-` removed at both ends. The *words* of a text are
the parts of its slug between hyphens, as a set. On the 509 articles seen in the baseline's
lists these definitions give 412 equal and 496 close (research.md, section 3).

It **asserts** one thing: the longest passage under `title-line-pack-v1` has at most 8,192
UTF-8 bytes, which bounds its tokens by the provider's limit of 8,192 tokens for one input
(FR-008; research.md, section 3, "Why bytes are enough"). It also asserts that the corpus can
be read: without the copy of spec 1's AC-001 the test fails, it does not skip.

Marker `real_data`, not `provider`: it needs the dataset, which only the scope `full` on
GitHub Actions fetches (owner's decision of 2026-11-24). It writes no file.
"""

import json
import re
from pathlib import Path
from urllib.parse import urlsplit

import pytest

from wixqa_rag import splitting

pytestmark = pytest.mark.real_data

PROVIDER_LIMIT_BYTES = 8192


def slug(text: str) -> str:
    text = text.lower().replace("'", "").replace("’", "")
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")


def words(text: str) -> set[str]:
    return {word for word in slug(text).split("-") if word}


def segment(url: str) -> str:
    """The last path segment of a url."""
    return urlsplit(url).path.rstrip("/").split("/")[-1]


def close(title: str, of_url: str) -> bool:
    first, second = words(title), words(of_url)
    union = first | second
    return bool(union) and len(first & second) / len(union) >= 0.5


def passages_with_title(contents: str) -> list[str]:
    """data-model.md, "The splitting rule `title-line-pack-v1`", worked out from `split`."""
    passages = splitting.split(contents)
    if not passages:
        return []
    title = passages[0].split("\n", 1)[0]
    return [passages[0], *(f"{title}\n{text}" for text in passages[1:])]


def corpus_file(repository_root: Path) -> Path:
    pinned = json.loads((repository_root / "dataset.json").read_text(encoding="utf-8"))
    (part,) = [part for part in pinned["parts"] if part["role"] == "corpus"]
    return repository_root / "data" / "wixqa" / pinned["revision"] / part["path"]


def test_the_titles_and_the_passages_of_the_whole_corpus(repository_root, capsys):
    """research.md, section 3: the numbers of the table, printed; the longest passage under
    `title-line-pack-v1` has at most 8,192 UTF-8 bytes."""
    file = corpus_file(repository_root)
    assert file.is_file(), (
        f"the corpus check reads {file.relative_to(repository_root)}, which the test of spec "
        "1's AC-001 fetches in the scope `full`; it is not there"
    )
    rows = [
        json.loads(line) for line in file.read_text(encoding="utf-8").split("\n") if line.strip()
    ]

    passages = later = added_bytes = 0
    longest_title_chars = longest_title_bytes = (0, "")
    longest_passage_chars = longest_passage_bytes = (0, "", -1)
    equal = near = 0
    others: list[tuple[str, str, str]] = []
    without_passages: list[str] = []
    for row in rows:
        plain = splitting.split(row["contents"])
        titled = passages_with_title(row["contents"])
        assert len(titled) == len(plain)
        passages += len(plain)
        if not plain:
            without_passages.append(row["id"])
            continue
        title = plain[0].split("\n", 1)[0]
        title_bytes = len(title.encode("utf-8"))
        later += len(plain) - 1
        added_bytes += (len(plain) - 1) * (title_bytes + 1)
        longest_title_chars = max(longest_title_chars, (len(title), row["id"]))
        longest_title_bytes = max(longest_title_bytes, (title_bytes, row["id"]))
        for number, text in enumerate(titled):
            longest_passage_chars = max(longest_passage_chars, (len(text), row["id"], number))
            longest_passage_bytes = max(
                longest_passage_bytes, (len(text.encode("utf-8")), row["id"], number)
            )
        of_url = segment(row["url"])
        if slug(title) == of_url:
            equal += 1
        if close(title, of_url):
            near += 1
        else:
            others.append((row["id"], title, of_url))

    with capsys.disabled():
        print()
        print("corpus check (specs/005-exp-title-in-passage/research.md, section 3)")
        print(f"corpus file: {file.relative_to(repository_root).as_posix()}")
        print(f"articles: {len(rows)}")
        print(f"articles without passages: {len(without_passages)}")
        print(f"passages under line-pack-v1: {passages}")
        print(f"later passages: {later}")
        print(f"longest title, characters: {longest_title_chars[0]} ({longest_title_chars[1]})")
        print(f"longest title, bytes (L): {longest_title_bytes[0]} ({longest_title_bytes[1]})")
        print(
            "longest passage under title-line-pack-v1, characters: "
            f"{longest_passage_chars[0]} ({longest_passage_chars[1]}, passage "
            f"{longest_passage_chars[2]})"
        )
        print(
            "longest passage under title-line-pack-v1, bytes: "
            f"{longest_passage_bytes[0]} ({longest_passage_bytes[1]}, passage "
            f"{longest_passage_bytes[2]})"
        )
        print(f"added bytes (S): {added_bytes}")
        print(f"titles equal to the url: {equal}")
        print(f"titles close to the url: {near}")
        print(f"other articles: {len(others)}")
        for article_id, title, of_url in others:
            print(f"  {article_id} | {json.dumps(title, ensure_ascii=False)} | {of_url}")

    assert longest_passage_bytes[0] <= PROVIDER_LIMIT_BYTES, (
        "FR-008: the longest passage under title-line-pack-v1 has "
        f"{longest_passage_bytes[0]} UTF-8 bytes ({longest_passage_bytes[1]}, passage "
        f"{longest_passage_bytes[2]}), more than {PROVIDER_LIMIT_BYTES}; the paid build is not "
        "started and the owner is told (research.md, section 3)"
    )

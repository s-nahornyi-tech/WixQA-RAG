"""Small example datasets written in a test, for the rule `known-labels-v2` of
specs/009-judge-and-calibration/data-model.md (`known-labels-v1` until 2026-12-01; task T077).

A `RuleWorld` is a temporary repository root with `dataset.json`, a data directory
`data/rules` (a corpus part `kb` and two question parts `pa` and `pb`, with their manifest) and
a sets directory `data/sets` holding one golden question set `rules` that takes every question
of both parts. The rows of a part are given in the order of the walk of data-model.md,
"Drawing", for one seed: the builder computes spec 2's draw keys (`sha256-order-v1:<seed>:<id>`)
by hand and puts the k-th row given at the row whose identifier is k-th in that order. So a
test says "the first question of the walk of `pa` has this answer" without knowing the keys.

Nothing here uses code of the package.
"""

import hashlib
import json
import shutil
from dataclasses import dataclass
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[2]


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def canonical(document: object) -> bytes:
    return (json.dumps(document, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def draw_key(seed: int, identifier: str) -> str:
    """Spec 2's draw key (specs/002-evaluation-harness/data-model.md)."""
    return sha256(f"sha256-order-v1:{seed}:{identifier}")


def choice_key(seed: int, question_id: str, purpose: str, candidate: object) -> str:
    """data-model.md, "Choice key": the text starts with the rule's name, `known-labels-v2`."""
    return sha256(f"known-labels-v2:{seed}:{question_id}:{purpose}:{candidate}")


def chosen(seed: int, question_id: str, purpose: str, candidates: list) -> object:
    """The candidate with the smallest choice key; equal keys by the candidate text."""
    return min(candidates, key=lambda c: (choice_key(seed, question_id, purpose, c), str(c)))


def walk(seed: int, identifiers: list[str]) -> list[str]:
    return sorted(identifiers, key=lambda i: (draw_key(seed, i), i))


@dataclass
class Row:
    """One question as a test writes it: its answer and its gold articles."""

    answer: str
    article_ids: list[str]
    question: str = ""


class RuleWorld:
    DATA_DIR = "data/rules"
    SETS_DIR = "data/sets"
    OUT_DIR = "data/cal"

    def __init__(
        self,
        root: Path,
        seed: int,
        articles: dict[str, str],
        parts: dict[str, list[Row]],
        role: str = "golden",
        take: list[str] | None = None,
    ) -> None:
        """`articles`: article id -> contents; `parts`: part name -> rows in walk order for
        `seed`. `take` names the parts that the rule of the set draws from (default: all)."""
        self.root = root
        self.seed = seed
        self.articles = articles
        self.rows: dict[str, Row] = {}
        self.walks: dict[str, list[str]] = {}
        shutil.copyfile(REPOSITORY / "dataset.json", root / "dataset.json")
        data = root / self.DATA_DIR
        data.mkdir(parents=True)
        corpus = "".join(
            json.dumps(
                {
                    "id": article,
                    "url": self.url(article),
                    "contents": contents,
                    "article_type": "article",
                },
                ensure_ascii=False,
            )
            + "\n"
            for article, contents in articles.items()
        ).encode()
        files = {"kb": corpus}
        for part, given in parts.items():
            identifiers = [f"{part}-{n:03d}" for n in range(1, len(given) + 1)]
            order = walk(seed, identifiers)
            self.walks[part] = order
            placed: dict[str, Row] = dict(zip(order, given, strict=True))
            lines = []
            for identifier in identifiers:
                row = placed[identifier]
                row.question = row.question or f"What is asked in {identifier}?"
                self.rows[identifier] = row
                lines.append(
                    json.dumps(
                        {
                            "question": row.question,
                            "answer": row.answer,
                            "article_ids": row.article_ids,
                        },
                        ensure_ascii=False,
                    )
                    + "\n"
                )
            files[part] = "".join(lines).encode()
        for name, content in files.items():
            (data / f"{name}.jsonl").write_bytes(content)
        manifest = {
            "name": "rules",
            "revision": None,
            "fetched_at": None,
            "parts": [
                {
                    "name": name,
                    "role": "corpus" if name == "kb" else "questions",
                    "path": f"{name}.jsonl",
                    "rows": content.count(b"\n"),
                    "bytes": len(content),
                    "sha256": hashlib.sha256(content).hexdigest(),
                }
                for name, content in files.items()
            ],
        }
        (data / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", "utf-8")
        taken_parts = take if take is not None else list(parts)
        record = {
            "version": "rules",
            "role": role,
            "dataset": {
                "name": "rules",
                "revision": None,
                "parts": [
                    {
                        "name": part,
                        "rows": files[part].count(b"\n"),
                        "sha256": hashlib.sha256(files[part]).hexdigest(),
                    }
                    for part in taken_parts
                ],
            },
            "rule": {
                "kind": "draw",
                "method": "sha256-order-v1",
                "seed": 1,
                "take": [{"part": part, "questions": len(parts[part])} for part in taken_parts],
            },
            "questions": [
                {"id": identifier, "article_ids": self.rows[identifier].article_ids}
                for part in taken_parts
                for identifier in (f"{part}-{n:03d}" for n in range(1, len(parts[part]) + 1))
            ],
            "count": sum(len(parts[part]) for part in taken_parts),
        }
        sets = root / self.SETS_DIR
        sets.mkdir(parents=True)
        (sets / "rules.json").write_bytes(canonical(record))

    @staticmethod
    def url(article: str) -> str:
        return f"https://help.example.com/articles/{article}"

    def first(self, part: str, position: int = 0) -> str:
        """The identifier of the question at this position of the walk of a part."""
        return self.walks[part][position]

    def context(self, article_ids: list[str]) -> str:
        blocks = [f"[{n}] {self.url(a)}\n{self.articles[a]}" for n, a in enumerate(article_ids, 1)]
        return "\n\n".join(["Passages:", *blocks])

    def build_command(self, size: int, name: str = "t", out_dir: str | None = None) -> str:
        return (
            f"python -m wixqa_rag calibration build --question-set rules --size {size}"
            f" --seed {self.seed} --name {name} --out-dir {out_dir or self.OUT_DIR}"
            f" --data-dir {self.DATA_DIR} --sets-dir {self.SETS_DIR}"
        )

    def check_command(self, name: str = "t", calibration_dir: str | None = None) -> str:
        return (
            f"python -m wixqa_rag calibration check --name {name} --calibration-dir"
            f" {calibration_dir or self.OUT_DIR} --data-dir {self.DATA_DIR}"
            f" --sets-dir {self.SETS_DIR}"
        )

    def record_file(self, name: str = "t") -> Path:
        return self.root / self.OUT_DIR / f"{name}.json"

    def record(self, name: str = "t") -> dict:
        return json.loads(self.record_file(name).read_text(encoding="utf-8"))

    def item(self, item_id: str, name: str = "t") -> dict:
        found = [item for item in self.record(name)["items"] if item["id"] == item_id]
        assert len(found) == 1, f"one item {item_id} expected; got {len(found)}"
        return found[0]

    def files(self) -> dict[str, bytes]:
        return {
            file.relative_to(self.root).as_posix(): file.read_bytes()
            for file in sorted(self.root.rglob("*"))
            if file.is_file()
        }


# Three articles that no answer of the tests quotes word for word, and a fourth and fifth for
# the questions that stand beside them.
ARTICLES = {
    "kb-001": "Publish a site\n\nOpen the editor and select Publish.",
    "kb-002": "Add a page\n\nOpen the menu of pages and select Add page.",
    "kb-003": "Change the font\n\nOpen the theme and select a font.",
    "kb-004": "Rename a page\n\nOpen the settings of the page and type its name.",
    "kb-005": "Delete a page\n\nOpen the menu of the page and select Delete.",
}

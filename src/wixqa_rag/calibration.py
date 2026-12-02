"""The calibration set: the rule `known-labels-v2`, its record, the build and the check
(specs/009-judge-and-calibration: spec.md, FR-008 to FR-011 and FR-013, with amendments C and
D; data-model.md, "The rule `known-labels-v2`", "The calibration set record" and "Refusals of
`calibration build`"; contracts/cli.md, "`calibration build`" and "`calibration check`";
contracts/records.md, "`evals/calibration/<name>.json`"; research.md, section 9).

A calibration set is made from the questions of a golden set and the dataset copy alone: no
model makes, chooses or changes an item. Every choice takes the candidate with the smallest
choice key, the SHA-256 of `known-labels-v2:<seed>:<question id>:<purpose>:<candidate>`, so
the set can be made again by hand. The record holds the hashes of the texts and what was
changed, not the texts; `make` gives the texts again whenever they are needed.

What `known-labels-v2` changes from `known-labels-v1` (data-model.md, "Why version 2"): a step
is removable only in an answer whose every list is numbered in order or alike, and a list
numbered alike is not numbered again; a web address may have no scheme; and a sentence that
`statement_added` adds is never a courtesy sentence and holds a number or a name that the
context does not hold.

The number of a step, which `fact_changed` never changes, is either the marker at the start of
a line or a marker inside a line, a list marker that begins a sentence inside a line, as the
`2` of `Open **Settings**. 2. Click **Save**.` (data-model.md, *Number*, amended on
2026-12-01). The numbers of a sentence are the numbers of the whole answer that begin within
it, so the numbers of steps, the links and the web addresses are excluded there as in the whole
answer (*Numbers of a sentence*). A gold answer that has a marker inside a line has no
removable step (*Removable step*).

Both the build and the check confirm first that the dataset copy is at the revision of the
question set or of the record (data-model.md, "The revision at the build" and "The check of a
calibration set").

The module reads files only; it imports neither the store nor a provider.
"""

import hashlib
import json
import re
from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations
from pathlib import Path

from wixqa_rag import cli, dataset, pipeline, questionsets, settings

RULE = "known-labels-v2"
CONTEXT_LAYOUT = pipeline.LAYOUT

BUILD = "calibration build"
CHECK = "calibration check"

CRITERIA = ("correct", "grounded")
CORRECT_KINDS = ("step_removed", "fact_changed", "other_answer")
GROUNDED_KINDS = ("statement_added", "other_context")
GOOD_KIND = {"correct": "gold", "grounded": "gold_with_articles"}
KINDS = {"correct": ("gold", *CORRECT_KINDS), "grounded": ("gold_with_articles", *GROUNDED_KINDS)}

# The form of a run name of spec 2: lower-case letters and digits, words joined by single
# hyphens, at most 40 characters.
_NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
_LONGEST_NAME = 40
_QUESTION_ID = re.compile(r"(.+)-([0-9]+)")

# data-model.md, "Words".
_STEP_LINE = re.compile(r"^(\d+)([.)])(\s+)")
_OPTIONAL = re.compile(r"\boptional\b", re.IGNORECASE)
_NUMBER = re.compile(r"(?<![\w.,])\d+(?:[.,]\d+)*(?!\w)")
_MARKER = re.compile(r"^\s*\d+[.)]")
# A list marker that begins a sentence inside a line; group 1 is the marker.
_MARKER_INSIDE = re.compile(r"(?<=[.?!])\s+(\d+[.)])(?=\s)")
_LINK = re.compile(r"\[[^\]]*\]\([^)]*\)")
# A web address, with or without a scheme, or a host of two or more labels followed by a path.
_ADDRESS = re.compile(r"(?:https?://|www\.)\S+|(?<![\w@.-])(?:[A-Za-z0-9-]+\.)+[A-Za-z]{2,}/\S*")
_LIST_MARKER = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
_SENTENCE_END = re.compile(r"(?<=[.?!])\s+")
_WORD = re.compile(r"[^\W_]+")
_BOLD = re.compile(r"\*\*([^*\n]+?)\*\*")

# data-model.md, "Courtesy sentence": the first words and the sequences of words of the
# greetings, thanks, questions back to the user and offers of further help. The list is fixed.
_COURTESY_FIRST_WORDS = frozenset(
    (
        "hi",
        "hello",
        "hey",
        "dear",
        "thanks",
        "thank",
        "welcome",
        "greetings",
        "cheers",
        "regards",
        "sincerely",
    )
)
_COURTESY_SEQUENCES = tuple(
    tuple(phrase.split())
    for phrase in (
        "let me know",
        "let us know",
        "feel free",
        "hesitate",
        "hope this helps",
        "hope that helps",
        "happy to help",
        "glad to help",
        "happy to assist",
        "glad to assist",
        "further help",
        "further assistance",
        "further questions",
        "any questions",
        "any other questions",
        "any more questions",
        "more help",
        "need help",
        "need assistance",
        "need any help",
        "reach out",
        "contact us",
        "good luck",
        "best regards",
        "kind regards",
    )
)

_NO_CORRECT = "no known-bad kind of correct applies"
_NO_GROUNDED = "no known-bad kind of grounded applies"


class Refused(Exception):
    """A build that the rules refuse; `reason` is the line that the command prints."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class NotCarriedOut(Exception):
    """A file that a build or a check needs cannot be read; `reason` is the line."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def is_valid_name(name: object) -> bool:
    """Whether a text has the form of a name of a calibration set (a run name of spec 2)."""
    return isinstance(name, str) and len(name) <= _LONGEST_NAME and bool(_NAME.fullmatch(name))


def sha256(text: str) -> str:
    """The SHA-256 of the UTF-8 bytes of a text, as 64 lower-case hexadecimal characters."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def choice_key(seed: int, question_id: str, purpose: str, candidate: object) -> str:
    """data-model.md, "Choice key": the SHA-256 of
    `known-labels-v2:<seed>:<question id>:<purpose>:<candidate>`, the candidate written with
    `str` (a position is its decimal number)."""
    return sha256(f"{RULE}:{seed}:{question_id}:{purpose}:{candidate}")


def _choose(seed: int, question_id: str, purpose: str, candidates: Sequence) -> object:
    """The candidate with the smallest choice key; equal keys are ordered by the candidate
    text."""
    return min(
        candidates,
        key=lambda candidate: (choice_key(seed, question_id, purpose, candidate), str(candidate)),
    )


# --- Steps ---------------------------------------------------------------------------------------


def _is_empty(line: str) -> bool:
    return line.strip() == ""


@dataclass(frozen=True)
class Step:
    """One step of a gold answer (data-model.md, "Step line", "Extent", "List")."""

    # Its position among all steps of the answer, from 1.
    position: int
    # The index of its line among the lines of the answer, from 0.
    line: int
    # Its number as written.
    number: str
    # The index of the last line of its extent.
    last: int
    # Which list of the answer it belongs to, from 0.
    of_list: int
    optional: bool


def steps(answer: str) -> list[Step]:
    """The steps of a text, in their order, each with its extent and its list."""
    lines = answer.split("\n")
    starts = [index for index, line in enumerate(lines) if _STEP_LINE.match(line)]
    found: list[Step] = []
    of_list = -1
    previous_last = None
    for position, start in enumerate(starts, start=1):
        last = start
        index = start + 1
        while index < len(lines):
            line = lines[index]
            if _STEP_LINE.match(line):
                break
            if not (line == "" or line[0].isspace()):
                break
            index += 1
        last = index - 1
        while last > start and _is_empty(lines[last]):
            last -= 1
        between = lines[previous_last + 1 : start] if previous_last is not None else None
        if between is None or not all(_is_empty(line) for line in between):
            of_list += 1
        extent = "\n".join(lines[start : last + 1])
        found.append(
            Step(
                position=position,
                line=start,
                number=_STEP_LINE.match(lines[start]).group(1),
                last=last,
                of_list=of_list,
                optional=_OPTIONAL.search(extent) is not None,
            )
        )
        previous_last = last
    return found


IN_ORDER = "in order"
ALIKE = "alike"
OTHER = "other"


def numbering(of_list: Sequence[Step]) -> str:
    """data-model.md, "Numbering of a list", from the numbers of its steps as written: *in
    order* when the k-th step is written k without a leading zero, *alike* when every step is
    written `1`, *other* otherwise. A list of one step written `1` is in order."""
    written = [step.number for step in of_list]
    if written == [str(k) for k in range(1, len(written) + 1)]:
        return IN_ORDER
    if all(number == "1" for number in written):
        return ALIKE
    return OTHER


def _lists(all_steps: Sequence[Step]) -> dict[int, list[Step]]:
    lists: dict[int, list[Step]] = {}
    for step in all_steps:
        lists.setdefault(step.of_list, []).append(step)
    return lists


def removable_steps(all_steps: Sequence[Step], answer: str) -> list[Step]:
    """data-model.md, "Removable step": the steps of `answer` that are not optional and whose
    list has at least two steps, in an answer none of whose lists is numbered *other* and that
    has no marker inside a line (*Number*); none otherwise."""
    if _markers_inside_lines(answer):
        return []
    lists = _lists(all_steps)
    if any(numbering(of_list) == OTHER for of_list in lists.values()):
        return []
    return [step for step in all_steps if not step.optional and len(lists[step.of_list]) >= 2]


def _extent(answer: str, step: Step) -> str:
    return "\n".join(answer.split("\n")[step.line : step.last + 1])


def _without_step(answer: str, chosen: Step, all_steps: list[Step]) -> str:
    """The text with the chosen step removed; when its list is numbered in order, the later
    steps of that list get their number minus 1, and when it is numbered alike, no step is
    numbered again."""
    lines = answer.split("\n")
    same = [step for step in all_steps if step.of_list == chosen.of_list]
    at = same.index(chosen)
    if at + 1 < len(same):
        removed = range(chosen.line, same[at + 1].line)
    elif at > 0:
        removed = range(same[at - 1].last + 1, chosen.last + 1)
    else:
        removed = range(chosen.line, chosen.last + 1)
    renumbered = {}
    later = same[at + 1 :] if numbering(same) == IN_ORDER else []
    for step in later:
        line = lines[step.line]
        number = _STEP_LINE.match(line).group(1)
        renumbered[step.line] = f"{int(number) - 1}{line[len(number) :]}"
    kept = []
    for index, line in enumerate(lines):
        if index in removed:
            continue
        kept.append(renumbered.get(index, line))
    return "\n".join(kept)


# --- Numbers -------------------------------------------------------------------------------------


def _markers_inside_lines(text: str) -> list[tuple[int, int]]:
    """data-model.md, *Number*, the markers inside a line: in each line taken alone, an
    integer followed by `.` or `)` that comes after `.`, `?` or `!` and white space and is
    followed by white space; each as (start, end) of the digits and the `.` or `)` in the
    whole text."""
    found: list[tuple[int, int]] = []
    offset = 0
    for line in text.split("\n"):
        found += [
            (offset + match.start(1), offset + match.end(1))
            for match in _MARKER_INSIDE.finditer(line)
        ]
        offset += len(line) + 1
    return found


def numbers(text: str) -> list[tuple[int, int, str]]:
    """data-model.md, *Number*: the numbers of a text in text order, (start, end, the number
    as written). A match that begins inside the number of a step, a Markdown link or a web
    address is none. The number of a step is either the marker at the start of a line (white
    space before it allowed) or a marker inside a line: an integer followed by `.` or `)` and
    white space at the start of a sentence as *Sentences* splits a line, as the `2` of
    `Open **Settings**. 2. Click **Save**.`. These stay numbers: the `2` of `Version 2. Then
    open it.`, the `2.5` of `It is 2.5 GB.`, the `1` and `2` of `Steps: 1) Open it 2) Click
    it`, and a marker at the very end of a line."""
    excluded: list[tuple[int, int]] = []
    offset = 0
    for line in text.split("\n"):
        found = _MARKER.match(line)
        if found:
            excluded.append((offset + found.start(), offset + found.end()))
        offset += len(line) + 1
    excluded += _markers_inside_lines(text)
    excluded += [match.span() for match in _LINK.finditer(text)]
    excluded += [match.span() for match in _ADDRESS.finditer(text)]
    return [
        (match.start(), match.end(), match.group())
        for match in _NUMBER.finditer(text)
        if not any(start <= match.start() < end for start, end in excluded)
    ]


def doubled(number: str) -> str:
    """The replacement of a number: its first digit run d becomes 2 × d, or 1 when d is 0;
    the rest of the number is kept."""
    run = re.match(r"\d+", number).group()
    value = int(run)
    return f"{2 * value if value else 1}{number[len(run) :]}"


# --- Sentences, words and places -----------------------------------------------------------------


def _pieces(text: str) -> list[tuple[str, list[tuple[int, int]]]]:
    """For each line with a sentence: its sentences and the white-space runs between them,
    the runs as positions in the whole text."""
    found = []
    offset = 0
    for line in text.split("\n"):
        start = 0
        marker = _LIST_MARKER.match(line)
        if marker:
            start = marker.end()
        rest = line[start:]
        stripped = rest.strip()
        if stripped:
            begin = start + (len(rest) - len(rest.lstrip()))
            content = line[begin : begin + len(stripped)]
            runs = [
                (offset + begin + run.start(), offset + begin + run.end())
                for run in _SENTENCE_END.finditer(content)
            ]
            parts = _SENTENCE_END.split(content)
            found.append((parts, runs))
        offset += len(line) + 1
    return found


def sentences(text: str) -> list[str]:
    """data-model.md, "Sentences": per line, without a leading list marker and without white
    space at its two ends; an empty line gives none; split after every `.`, `?` or `!` that
    is followed by white space."""
    return [sentence for parts, _ in _pieces(text) for sentence in parts]


def _sentence_spans(text: str) -> list[tuple[int, int]]:
    """Where each sentence of `sentences(text)` lies in the text: (start, end)."""
    spans = []
    offset = 0
    for line in text.split("\n"):
        start = 0
        marker = _LIST_MARKER.match(line)
        if marker:
            start = marker.end()
        rest = line[start:]
        stripped = rest.strip()
        if stripped:
            begin = offset + start + (len(rest) - len(rest.lstrip()))
            content = stripped
            at = begin
            for run in _SENTENCE_END.finditer(content):
                spans.append((at, begin + run.start()))
                at = begin + run.end()
            spans.append((at, begin + len(content)))
        offset += len(line) + 1
    return spans


def words(text: str) -> set[str]:
    """The words of a text, in lower case."""
    return {word.lower() for word in _WORD.findall(text)}


def is_courtesy(sentence: str) -> bool:
    """data-model.md, "Courtesy sentence": a sentence that ends with `?`, or whose first word
    is a greeting or a thanks, or whose words hold one of the fixed sequences of an offer of
    further help, compared in lower case."""
    if sentence.rstrip().endswith("?"):
        return True
    in_order = [word.lower() for word in _WORD.findall(sentence)]
    if in_order and in_order[0] in _COURTESY_FIRST_WORDS:
        return True
    for sequence in _COURTESY_SEQUENCES:
        size = len(sequence)
        if any(
            tuple(in_order[at : at + size]) == sequence for at in range(len(in_order) - size + 1)
        ):
            return True
    return False


def names(sentence: str) -> set[str]:
    """data-model.md, "Names" of a sentence: the words inside each Markdown bold span, and
    each word that begins with an upper-case letter and is not the first word of the
    sentence, except `I`; each in lower case."""
    found = {word.lower() for span in _BOLD.findall(sentence) for word in _WORD.findall(span)}
    for index, word in enumerate(_WORD.findall(sentence)):
        if index > 0 and word[0].isupper() and word != "I":
            found.add(word.lower())
    return found


@dataclass(frozen=True)
class _Sentence:
    """A sentence of a gold answer as `statement_added` needs it: whether it is a courtesy
    sentence, its numbers (by *Number*, as written) and its names."""

    courtesy: bool
    numbers: frozenset[str]
    names: frozenset[str]


def _analysed(answer: str) -> list[_Sentence]:
    """The sentences of a gold answer, in their order, each with its numbers and names.
    data-model.md, *Numbers of a sentence*: the numbers of the whole answer (by *Number*) that
    begin within the sentence where it lies in its line, so that the numbers of steps (the
    marker at the start of a line and the marker inside a line), the links and the web
    addresses are excluded as in the whole answer. A sentence is not searched for numbers on
    its own: a number that begins in a list marker that *Sentences* removed is a number of no
    sentence."""
    of_answer = numbers(answer)
    analysed = []
    for sentence, (start, end) in zip(sentences(answer), _sentence_spans(answer), strict=True):
        analysed.append(
            _Sentence(
                courtesy=is_courtesy(sentence),
                numbers=frozenset(text for at, _, text in of_answer if start <= at < end),
                names=frozenset(names(sentence)),
            )
        )
    return analysed


def is_eligible(sentence: _Sentence, context_numbers: set[str], context_words: set[str]) -> bool:
    """data-model.md, "Eligible sentence": not a courtesy sentence, and a number that no
    number of the context is written as, or a name that is not among the words of the
    context."""
    if sentence.courtesy:
        return False
    return bool(sentence.numbers - context_numbers) or bool(sentence.names - context_words)


@dataclass(frozen=True)
class Place:
    """Where a sentence can be put: `within` a line, replacing the white-space run
    [start, end), or at the `end` of a line, at position `start`."""

    kind: str
    start: int
    end: int


def places(text: str) -> list[Place]:
    """data-model.md, "Places", in text order: each white-space run between two sentences of
    one line, and the end of each line that is not empty and is followed by a line that is
    not empty somewhere after it."""
    lines = text.split("\n")
    runs = {start: end for _, found in _pieces(text) for start, end in found}
    result: list[Place] = []
    offset = 0
    for index, line in enumerate(lines):
        for start in sorted(
            position for position in runs if offset <= position < offset + len(line)
        ):
            result.append(Place("within", start, runs[start]))
        if not _is_empty(line) and any(not _is_empty(later) for later in lines[index + 1 :]):
            result.append(Place("end", offset + len(line), offset + len(line)))
        offset += len(line) + 1
    return result


def _put(text: str, place: Place, sentence: str) -> str:
    if place.kind == "within":
        return f"{text[: place.start]} {sentence} {text[place.end :]}"
    return f"{text[: place.start]}\n{sentence}{text[place.start :]}"


# --- The data ------------------------------------------------------------------------------------


class Data:
    """The articles and the question rows of one data directory."""

    def __init__(self, directory: Path, manifest: dataset.Manifest) -> None:
        self.directory = directory
        self.manifest = manifest
        self.articles: dict[str, dict] = {}
        self.questions: dict[str, dict] = {}
        for part in manifest.parts:
            rows = [
                json.loads(line)
                for line in (directory / part.path).read_bytes().split(b"\n")
                if line.strip()
            ]
            if part.role == "corpus":
                for row in rows:
                    self.articles[row["id"]] = row
            else:
                for number, row in enumerate(rows, start=1):
                    self.questions[questionsets.question_id(part.name, number)] = row

    def question(self, question_id: str) -> str:
        return self.questions[question_id]["question"]

    def gold_answer(self, question_id: str) -> str:
        return self.questions[question_id]["answer"]

    def context(self, article_ids: Sequence[str]) -> str:
        """The context of a list of article ids: `pipeline.compose_context` with one passage
        per article, its url and its whole contents, in the order of the list."""
        passages = []
        for article_id in article_ids:
            if article_id not in self.articles:
                raise NotCarriedOut(f"the article {article_id} is not in the corpus")
            article = self.articles[article_id]
            passages.append(
                pipeline.Passage(
                    article_id=article_id,
                    passage_no=1,
                    text=article["contents"],
                    similarity=0.0,
                    url=article["url"],
                )
            )
        return pipeline.compose_context(passages)


def read_data(data_dir: Path | None) -> Data:
    """The data directory, the pinned copy without `data_dir`, when it passes the dataset
    check. Raises `NotCarriedOut`."""
    try:
        if data_dir is None:
            pinned = dataset.read_pinned()
            directory = settings.data_dir_of_revision(pinned.revision)
            examination = dataset.examine(directory, pinned)
        else:
            directory = Path(data_dir)
            examination = dataset.examine(directory)
    except dataset.DatasetError:
        place = Path(data_dir).as_posix() if data_dir is not None else "the pinned dataset"
        raise NotCarriedOut(f"the dataset copy {place} cannot be read") from None
    if examination.differences:
        raise NotCarriedOut(f"the dataset check failed for {directory.as_posix()}")
    return Data(directory, examination.manifest)


def read_question_set(version: str, sets_dir: Path | None) -> questionsets.QuestionSet:
    """The record of a question set. Raises `NotCarriedOut`."""
    try:
        return questionsets.read(version, sets_dir)
    except questionsets.SetNotFound as error:
        raise NotCarriedOut(error.reason) from None
    except questionsets.SetError as error:
        raise NotCarriedOut(str(error)) from None


# --- The kinds -----------------------------------------------------------------------------------


@dataclass
class _Question:
    """One question of the walk, with what the rule needs of it."""

    question_id: str
    part: str
    article_ids: list[str]
    unrelated: list[str]
    answer: str
    context: str
    steps: list[Step]
    # The steps that can be removed (data-model.md, "Removable step").
    removable: list[Step]
    numbers: list[tuple[int, int, str]]
    places: list[Place]
    # The unrelated questions with an eligible sentence, each with the positions of those.
    added_from: dict[str, list[int]]


def applicable_kinds(question) -> tuple[list[str], list[str]]:
    """The known-bad kinds of *correct* and of *grounded* that apply to a question
    (data-model.md, "Which kinds apply")."""
    correct = []
    if question.removable:
        correct.append("step_removed")
    if question.numbers:
        correct.append("fact_changed")
    if question.unrelated:
        correct.append("other_answer")
    grounded = []
    if question.added_from and question.places:
        grounded.append("statement_added")
    if question.unrelated:
        grounded.append("other_context")
    return correct, grounded


def _reachable(counts: Sequence[int], applicable: Sequence[Sequence[str]]) -> bool:
    """Hall's condition: for each non-empty set T of kinds, the sum of the counts of T is at
    most the number of questions to which a kind of T applies."""
    for size in range(1, len(CORRECT_KINDS) + 1):
        for chosen in combinations(range(len(CORRECT_KINDS)), size):
            kinds = {CORRECT_KINDS[index] for index in chosen}
            needed = sum(counts[index] for index in chosen)
            able = sum(1 for of_question in applicable if kinds & set(of_question))
            if needed > able:
                return False
    return True


def correct_kinds(applicable: Sequence[Sequence[str]]) -> list[str]:
    """The kind of the known-bad item for *correct* of each question, in item order, given
    the kinds that apply to each: the counts as even as the answers allow (the smallest
    largest count, then the largest smallest count, then the most `step_removed`, then the
    most `fact_changed`), and in item order the first kind that keeps them reachable."""
    total = len(applicable)
    candidates = [
        (s, f, total - s - f)
        for s in range(total + 1)
        for f in range(total + 1 - s)
        if _reachable((s, f, total - s - f), applicable)
    ]
    if not candidates:
        raise ValueError("no assignment of the kinds of correct reaches every question")
    target = min(candidates, key=lambda c: (max(c), -min(c), -c[0], -c[1]))
    remaining = list(target)
    chosen = []
    for index, of_question in enumerate(applicable):
        for at, kind in enumerate(CORRECT_KINDS):
            if kind not in of_question or remaining[at] == 0:
                continue
            after = list(remaining)
            after[at] -= 1
            if _reachable(after, applicable[index + 1 :]):
                chosen.append(kind)
                remaining = after
                break
        else:
            raise ValueError("no kind of correct keeps the counts reachable")
    return chosen


def grounded_kinds(applicable: Sequence[Sequence[str]]) -> list[str]:
    """The kind of the known-bad item for *grounded* of each question, in item order: the
    first takes `statement_added` when it applies; each next takes the kind other than the
    previous one's when it applies, otherwise the same kind."""
    chosen: list[str] = []
    for of_question in applicable:
        if not chosen:
            wanted = "statement_added"
        else:
            wanted = "other_context" if chosen[-1] == "statement_added" else "statement_added"
        if wanted in of_question:
            chosen.append(wanted)
        else:
            other = "other_context" if wanted == "statement_added" else "statement_added"
            chosen.append(other if other in of_question else wanted)
    return chosen


# --- The items -----------------------------------------------------------------------------------


@dataclass(frozen=True)
class Made:
    """A calibration set made by the rule: its record, and for each item its answer text and
    context text (None for *correct*), and the question and the gold answer of the question
    it was made from."""

    document: dict
    texts: dict[str, tuple[str, str | None]]
    # Question id -> (question, gold answer), for the questions of the items.
    shown: dict[str, tuple[str, str]]
    # The numbers of the lines `gold articles:` and `item texts:`.
    gold_articles: tuple[int, int, int]
    item_texts: tuple[int, int, int]


def _articles_kind(article_ids: Sequence[str]) -> str:
    return "multi" if len(set(article_ids)) >= 2 else "single"


def make_items(
    taken: Sequence[_Question],
    by_id: dict[str, _Question],
    data: Data,
    seed: int,
) -> tuple[list[dict], dict[str, tuple[str, str | None]]]:
    """The items of the taken questions in item order, and their texts."""
    applicable = [applicable_kinds(question) for question in taken]
    of_correct = correct_kinds([kinds for kinds, _ in applicable])
    of_grounded = grounded_kinds([kinds for _, kinds in applicable])
    items: list[dict] = []
    texts: dict[str, tuple[str, str | None]] = {}

    def add(question, criterion, label, kind, change, answer, context):
        identifier = f"{question.question_id}/{criterion}/known-{label}"
        items.append(
            {
                "id": identifier,
                "question_id": question.question_id,
                "part": question.part,
                "articles": _articles_kind(question.article_ids),
                "criterion": criterion,
                "known_label": label,
                "kind": kind,
                "change": change,
                "answer_sha256": sha256(answer),
                "context_sha256": None if context is None else sha256(context),
            }
        )
        texts[identifier] = (answer, context)

    for question, bad_correct, bad_grounded in zip(taken, of_correct, of_grounded, strict=True):
        q, gold = question.question_id, question.answer
        add(question, "correct", "good", "gold", None, gold, None)
        if bad_correct == "step_removed":
            candidates = question.removable
            position = _choose(seed, q, "step", [step.position for step in candidates])
            step = next(step for step in candidates if step.position == position)
            change = {"step": position, "number": step.number, "removed": _extent(gold, step)}
            answer = _without_step(gold, step, question.steps)
        elif bad_correct == "fact_changed":
            occurrence = _choose(seed, q, "number", list(range(1, len(question.numbers) + 1)))
            start, end, number = question.numbers[occurrence - 1]
            replacement = doubled(number)
            change = {"occurrence": occurrence, "number": number, "replacement": replacement}
            answer = gold[:start] + replacement + gold[end:]
        else:
            other = _choose(seed, q, "other-answer", question.unrelated)
            change = {"question_id": other}
            answer = by_id[other].answer
        add(question, "correct", "bad", bad_correct, change, answer, None)

        own = question.context
        add(
            question,
            "grounded",
            "good",
            "gold_with_articles",
            {"article_ids": list(question.article_ids)},
            gold,
            own,
        )
        if bad_grounded == "statement_added":
            other = _choose(seed, q, "added-from", list(question.added_from))
            position = _choose(seed, q, "added-sentence", question.added_from[other])
            text = sentences(by_id[other].answer)[position - 1]
            place = _choose(seed, q, "added-place", list(range(1, len(question.places) + 1)))
            change = {"question_id": other, "sentence": position, "text": text, "place": place}
            add(
                question,
                "grounded",
                "bad",
                "statement_added",
                change,
                _put(gold, question.places[place - 1], text),
                own,
            )
        else:
            other = _choose(seed, q, "other-context", question.unrelated)
            article_ids = list(by_id[other].article_ids)
            change = {"question_id": other, "article_ids": article_ids}
            add(
                question,
                "grounded",
                "bad",
                "other_context",
                change,
                gold,
                data.context(article_ids),
            )
    return items, texts


def _part_of(question_id: str) -> str | None:
    found = _QUESTION_ID.fullmatch(question_id)
    return None if found is None else found.group(1)


def _two_parts(question_set: questionsets.QuestionSet) -> list[str] | None:
    """The two parts that the rule of a set draws from, in the order of its `take`, or None
    when it does not draw from exactly two parts."""
    rule = question_set.rule
    if rule.get("kind") != "draw":
        return None
    parts = list(dict.fromkeys(entry["part"] for entry in rule["take"]))
    return parts if len(parts) == 2 else None


def refusal_of_the_rule(question_set: questionsets.QuestionSet, size: object) -> str | None:
    """Rows 2 to 4 of the refusals of `calibration build`, which need the record of the
    question set only: the reason of the first that applies, or None."""
    if question_set.role != "golden":
        return (
            f"the question set {question_set.version} is a held-out set; a calibration set is "
            "made from the golden set only"
        )
    if _two_parts(question_set) is None:
        return (
            f"the question set {question_set.version} does not draw from exactly two parts; a "
            "calibration set takes Q/2 questions from each of two parts"
        )
    if not _is_whole(size) or size < 2 or size % 2:
        return f"the size {size} is not an even whole number from 2"
    return None


def make(
    question_set: questionsets.QuestionSet, data: Data, size: int, seed: int, name: str
) -> Made:
    """The calibration set of the rule for a golden question set, Q = `size`, a seed and a
    name. Raises `Refused` for rows 2 to 5 of the refusals and `NotCarriedOut` when the data
    lack a question or an article of the set."""
    refusal = refusal_of_the_rule(question_set, size)
    if refusal is not None:
        raise Refused(refusal)
    parts = _two_parts(question_set)
    half = size // 2

    article_ids = {question: list(ids) for question, ids in question_set.questions}
    order = list(article_ids)

    def unrelated(question_id: str) -> list[str]:
        part, own = _part_of(question_id), set(article_ids[question_id])
        return [
            other
            for other in order
            if other != question_id
            and _part_of(other) == part
            and not own & set(article_ids[other])
        ]

    for question_id in order:
        if _part_of(question_id) in parts and question_id not in data.questions:
            raise NotCarriedOut(f"the question {question_id} is not in the dataset copy")

    made_questions: dict[str, _Question] = {}
    # Question id -> the sentences of its gold answer, analysed once.
    analysed: dict[str, list[_Sentence]] = {}

    def question_of(question_id: str) -> _Question:
        if question_id not in made_questions:
            answer = data.gold_answer(question_id)
            context = data.context(article_ids[question_id])
            others = unrelated(question_id)
            found_steps = steps(answer)
            known = words(context)
            known_numbers = {match.group() for match in _NUMBER.finditer(context)}
            added_from = {}
            for other in others:
                if other not in analysed:
                    analysed[other] = _analysed(data.gold_answer(other))
                eligible = [
                    position
                    for position, sentence in enumerate(analysed[other], 1)
                    if is_eligible(sentence, known_numbers, known)
                ]
                if eligible:
                    added_from[other] = eligible
            made_questions[question_id] = _Question(
                question_id=question_id,
                part=_part_of(question_id),
                article_ids=article_ids[question_id],
                unrelated=others,
                answer=answer,
                context=context,
                steps=found_steps,
                removable=removable_steps(found_steps, answer),
                numbers=numbers(answer),
                places=places(answer),
                added_from=added_from,
            )
        return made_questions[question_id]

    taken: list[_Question] = []
    skipped: list[dict] = []
    for part in parts:
        walk = sorted(
            (question for question in order if _part_of(question) == part),
            key=lambda question: (questionsets.draw_key(seed, question), question),
        )
        of_part: list[_Question] = []
        for question_id in walk:
            if len(of_part) == half:
                break
            question = question_of(question_id)
            correct, grounded = applicable_kinds(question)
            if not correct or not grounded:
                reason = _NO_CORRECT if not correct else _NO_GROUNDED
                skipped.append({"question_id": question_id, "part": part, "reason": reason})
                continue
            of_part.append(question)
        if len(of_part) < half:
            raise Refused(
                f"the part {part} has {len(of_part)} questions that can be taken, and the size "
                f"{size} needs {half}"
            )
        taken.extend(of_part)

    by_id = {}
    for question in taken:
        by_id[question.question_id] = question
    for question in taken:
        for other in question.unrelated:
            by_id.setdefault(other, question_of(other))
    items, texts = make_items(taken, by_id, data, seed)

    counts = {"items": len(items)}
    for criterion in CRITERIA:
        of_criterion = [item for item in items if item["criterion"] == criterion]
        counts[criterion] = {
            "known_good": sum(1 for item in of_criterion if item["known_label"] == "good"),
            "known_bad": sum(1 for item in of_criterion if item["known_label"] == "bad"),
            "kinds": {
                kind: sum(1 for item in of_criterion if item["kind"] == kind)
                for kind in KINDS[criterion]
            },
        }
    document = {
        "name": name,
        "rule": RULE,
        "question_set": {
            "version": question_set.version,
            "role": question_set.role,
            "fingerprint": question_set.fingerprint,
        },
        "dataset": {"name": question_set.dataset_name, "revision": question_set.dataset_revision},
        "draw": {
            "method": questionsets.DRAW_METHOD,
            "seed": seed,
            "questions": size,
            "parts": [{"part": part, "questions": half} for part in parts],
        },
        "context_layout": CONTEXT_LAYOUT,
        "skipped": skipped,
        "counts": counts,
        "items": items,
    }

    gold = list(dict.fromkeys(article for question in taken for article in question.article_ids))
    sizes = [len(data.articles[article]["contents"].encode("utf-8")) for article in gold]
    mean = Fraction(sum(sizes), len(sizes)) if sizes else Fraction(0)
    contexts = [len(context.encode("utf-8")) for _, context in texts.values() if context]
    return Made(
        document=document,
        texts=texts,
        shown={
            question.question_id: (data.question(question.question_id), question.answer)
            for question in taken
        },
        gold_articles=(len(gold), int(mean + Fraction(1, 2)), max(sizes, default=0)),
        item_texts=(
            sum(len(answer.encode("utf-8")) for answer, _ in texts.values()),
            sum(contexts),
            max(contexts, default=0),
        ),
    )


def canonical(document: dict) -> bytes:
    """The canonical form of spec 2: indented by two, not ASCII-only, one final line feed."""
    return (json.dumps(document, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


# --- The record ----------------------------------------------------------------------------------


@dataclass(frozen=True)
class Record:
    """A calibration set as read from its file."""

    name: str
    file: Path
    document: dict
    # The SHA-256 of the bytes of the file.
    fingerprint: str


def _directory(calibration_dir: Path | None) -> Path:
    return settings.CALIBRATION_DIR if calibration_dir is None else Path(calibration_dir)


def read(name: str, calibration_dir: Path | None = None) -> Record:
    """Read `<calibration_dir>/<name>.json`; without `calibration_dir`, from
    `evals/calibration`. Raises `NotCarriedOut` when it does not exist or does not have the
    form of a record that can be made again."""
    directory = _directory(calibration_dir)
    file = directory / f"{name}.json"
    if not is_valid_name(name) or not file.is_file():
        raise NotCarriedOut(f"the calibration set {name} does not exist in {directory.as_posix()}")
    data = file.read_bytes()
    cannot = f"the calibration set {file.as_posix()} cannot be read"
    try:
        document = json.loads(data.decode("utf-8"))
    except ValueError:
        raise NotCarriedOut(cannot) from None
    if not (
        isinstance(document, dict)
        and isinstance(document.get("question_set"), dict)
        and isinstance(document["question_set"].get("version"), str)
        and isinstance(document.get("draw"), dict)
        and _is_whole(document["draw"].get("seed"))
        and _is_whole(document["draw"].get("questions"))
        and isinstance(document.get("items"), list)
        and all(isinstance(item, dict) for item in document["items"])
    ):
        raise NotCarriedOut(cannot)
    return Record(
        name=name, file=file, document=document, fingerprint=hashlib.sha256(data).hexdigest()
    )


def _revision(revision: str | None) -> str:
    """A revision as a reason names it: `none` for `null`."""
    return "none" if revision is None else str(revision)


def _is_whole(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _show(value: object) -> str:
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)


@dataclass(frozen=True)
class Examination:
    """The outcome of the check of one calibration set, without printing."""

    record: Record
    differences: list[str]
    # The set made again, or None when it cannot be made.
    made: Made | None


def examine(
    name: str,
    calibration_dir: Path | None = None,
    data: Data | None = None,
    sets_dir: Path | None = None,
    data_dir: Path | None = None,
) -> Examination:
    """The check of a calibration set (FR-013; data-model.md, "The check of a calibration
    set"): every item made again with the record's question set, Q, seed and name, and
    compared. Raises `NotCarriedOut` when the record, its question set or the dataset copy
    cannot be read."""
    record = read(name, calibration_dir)
    document = record.document
    question_set = read_question_set(document["question_set"]["version"], sets_dir)
    if data is None:
        data = read_data(data_dir)
    # The dataset copy is at the revision the set was made at, before anything is made again.
    recorded_dataset = document.get("dataset")
    made_at = recorded_dataset.get("revision") if isinstance(recorded_dataset, dict) else None
    if data.manifest.revision != made_at:
        raise NotCarriedOut(
            f"the dataset copy {data.directory.as_posix()} is at the revision "
            f"{_revision(data.manifest.revision)}, and the calibration set {name} was made at "
            f"the revision {_revision(made_at)}"
        )
    try:
        made = make(
            question_set,
            data,
            document["draw"]["questions"],
            document["draw"]["seed"],
            document.get("name"),
        )
    except Refused as error:
        return Examination(
            record=record,
            differences=[f"the calibration set cannot be made again: {error.reason}"],
            made=None,
        )
    again = made.document
    differences = []
    for field in again:
        if field == "items":
            continue
        if field not in document or document[field] != again[field]:
            stated = _show(document[field]) if field in document else "missing"
            differences.append(
                f"{field} is {stated} in the record and {_show(again[field])} when the set is "
                "made again"
            )
    differences.extend(
        f"{field} is in the record and is not a field of a calibration set"
        for field in document
        if field not in again
    )
    recorded, items = document["items"], again["items"]
    for index in range(max(len(recorded), len(items))):
        if index >= len(items):
            differences.append(
                f"{_show(recorded[index].get('id'))}: the item is in the record and is not made "
                "again"
            )
            continue
        if index >= len(recorded):
            differences.append(
                f"{items[index]['id']}: the item is made again and is not in the record"
            )
            continue
        stated, item = recorded[index], items[index]
        found = []
        for field in item:
            if field not in stated:
                found.append(f"{field} is missing in the record")
            elif stated[field] != item[field]:
                text = (
                    f"{field} is {_show(stated[field])} in the record and {_show(item[field])} "
                    "when the item is made again"
                )
                if field == "known_label":
                    text += f" (kind {item['kind']})"
                found.append(text)
        found.extend(f"{field} is not a field of an item" for field in stated if field not in item)
        if found:
            identifier = stated.get("id", item["id"])
            differences.append(f"{_show(identifier)}: {'; '.join(found)}")
    return Examination(record=record, differences=differences, made=made)


# --- The two commands ----------------------------------------------------------------------------


def build(
    question_set: str,
    size: int,
    seed: int,
    name: str,
    out_dir: Path | None = None,
    data_dir: Path | None = None,
    sets_dir: Path | None = None,
) -> int:
    """The command `calibration build` (contracts/cli.md): the refusals of data-model.md in
    their order, then the record written once."""

    def stop(reason: str, outcome: str) -> int:
        cli.reason(reason)
        return cli.verdict(BUILD, outcome)

    directory = _directory(out_dir)
    # Row 1: the name.
    if not is_valid_name(name):
        return stop(
            f"{name} is not a name of a calibration set: lower-case letters and digits, words "
            "joined by single hyphens, at most 40 characters",
            "refused",
        )
    try:
        the_set = read_question_set(question_set, sets_dir)
        # Rows 2 to 4 need the record of the question set only.
        refusal = refusal_of_the_rule(the_set, size)
        if refusal is not None:
            return stop(refusal, "refused")
        data = read_data(data_dir)
        # The dataset copy is at the revision the question set was drawn at, before the draw.
        if data.manifest.revision != the_set.dataset_revision:
            return stop(
                f"the dataset copy {data.directory.as_posix()} is at the revision "
                f"{_revision(data.manifest.revision)}, and the question set {question_set} was "
                f"drawn at the revision {_revision(the_set.dataset_revision)}",
                "not carried out",
            )
        made = make(the_set, data, size, seed, name)
    except Refused as error:
        return stop(error.reason, "refused")
    except NotCarriedOut as error:
        return stop(error.reason, "not carried out")

    # Row 6: a calibration set is written once.
    file = directory / f"{name}.json"
    if file.exists():
        return stop(
            f"the calibration set {name} already exists in {directory.as_posix()}; a "
            "calibration set is written once",
            "refused",
        )
    directory.mkdir(parents=True, exist_ok=True)
    try:
        with open(file, "xb") as written:
            written.write(canonical(made.document))
    except FileExistsError:
        return stop(
            f"the calibration set {name} already exists in {directory.as_posix()}; a "
            "calibration set is written once",
            "refused",
        )

    document = made.document
    cli.result("calibration set", name)
    cli.result("question set", f"{the_set.version} ({the_set.role})")
    cli.result("dataset revision", the_set.dataset_revision or "none")
    cli.result("seed", seed)
    cli.result("questions drawn", size)
    for part in document["draw"]["parts"]:
        cli.result(part["part"], part["questions"])
    cli.result("skipped", len(document["skipped"]))
    for skipped in document["skipped"]:
        print(f"  {skipped['question_id']}: {skipped['reason']}")
    _print_counts(document["counts"])
    distinct, mean, longest = made.gold_articles
    cli.result("gold articles", f"{distinct} distinct, mean {mean} bytes, longest {longest} bytes")
    answers, contexts, longest_context = made.item_texts
    cli.result(
        "item texts",
        f"answers {answers} bytes, contexts {contexts} bytes, longest context "
        f"{longest_context} bytes",
    )
    cli.result("record", file.as_posix())
    return cli.verdict(BUILD, "done")


def _print_counts(counts: dict) -> None:
    cli.result("items", counts["items"])
    for criterion in CRITERIA:
        of = counts[criterion]
        cli.result(criterion, f"known-good {of['known_good']}, known-bad {of['known_bad']}")
        cli.result(
            f"{criterion} kinds",
            ", ".join(f"{kind} {number}" for kind, number in of["kinds"].items()),
        )


def check(
    name: str,
    calibration_dir: Path | None = None,
    data_dir: Path | None = None,
    sets_dir: Path | None = None,
) -> int:
    """The command `calibration check` (contracts/cli.md)."""
    try:
        examination = examine(name, calibration_dir, None, sets_dir, data_dir)
    except NotCarriedOut as error:
        cli.reason(error.reason)
        return cli.verdict(CHECK, "not carried out")
    document = examination.record.document
    recorded = document["question_set"]
    cli.result("calibration set", document.get("name", name))
    cli.result("question set", f"{recorded['version']} ({recorded.get('role')})")
    cli.result("items", len(document["items"]))
    for text in examination.differences:
        cli.difference(text)
    return cli.verdict(CHECK, "failed" if examination.differences else "passed")

"""The command `rerank check`: the free timing check of the reranker of a config
(specs/007-exp-reranker: spec.md, FR-019 and AC-007; contracts/cli.md, "`rerank check`";
research.md, section 8).

The command makes the reranker of the config ready, reads the longest question of the
question set and the N passages of the index with the most bytes, and scores the N pairs one
by one, twice. It prints the time of each round and whether the two rounds gave the same
scores. It calls no provider and does not read `OPENAI_API_KEY`; it writes nothing.
"""

import os
import time
from pathlib import Path

from wixqa_rag import cli, making, pipelineconfig, reranking, settings, standin, store

NAME = "rerank check"


def _stop(reason: str, outcome: str) -> int:
    cli.reason(reason)
    return cli.verdict(NAME, outcome)


def _bytes(text: str) -> int:
    return len(text.encode("utf-8"))


def _round(reranker, question: str, texts: list[str]) -> tuple[float, list[float]]:
    """Score every pair once, one by one, and return the seconds it took and the scores."""
    started = time.monotonic()
    scores = [
        float(reranker.score(question, text, position=position))
        for position, text in enumerate(texts)
    ]
    return time.monotonic() - started, scores


def command(
    config_file: Path,
    set_version: str,
    models_dir: Path | None = None,
    stand_in: Path | None = None,
    data_dir: Path | None = None,
    sets_dir: Path | None = None,
) -> int:
    """The command `rerank check`: prints its lines and its verdict and returns the exit code
    0, 1 or 2 (contracts/cli.md)."""
    config_file = Path(config_file)

    # Steps 3 and 4: the config can be read, and it is sound.
    try:
        config = pipelineconfig.read(config_file)
    except pipelineconfig.ConfigError:
        return _stop(f"the config {config_file.as_posix()} cannot be read", "not carried out")
    except pipelineconfig.NotSound as error:
        return _stop(error.reason, "refused")
    cli.result("config", config.name)

    stand_ins = None
    if stand_in is not None:
        try:
            stand_ins = standin.read(stand_in)
        except standin.StandInError as error:
            return _stop(
                f"the stand-in directory {Path(stand_in).as_posix()} cannot be read: {error}",
                "not carried out",
            )

    # Step 4b: the recipe.
    if config.reranking is None:
        return _stop(
            f"the config {config_file.as_posix()} names no reranking recipe: "
            "reranking.enabled is false",
            "refused",
        )
    try:
        recipe = reranking.read_recipe(config.reranking, reranking.RERANKERS_DIR, stand_ins)
    except reranking.UnknownRecipe:
        return _stop(
            f"the config {config_file.as_posix()} has a reranking.enabled that names no "
            f"reranking recipe: {config.reranking}",
            "refused",
        )
    except reranking.NotSound as error:
        return _stop(error.reason, "refused")
    if config.top_k > recipe.candidates:
        return _stop(
            f"the config {config_file.as_posix()} has a reranking.enabled whose recipe "
            f"{recipe.name} has {recipe.candidates} candidates, fewer than k = {config.top_k}",
            "refused",
        )
    cli.result("recipe", recipe.name)

    # Step 10b: the reranker is ready.
    try:
        reranker = reranking.ready(recipe, models_dir)
    except reranking.NotReady as error:
        return _stop(error.reason, "not carried out")
    if not recipe.stand_in:
        cli.result("model files", "matched")

    # The dataset and the question set pass their checks.
    examined = making.examined_data(NAME, set_version, data_dir, sets_dir)
    if isinstance(examined, int):
        return examined
    directory, manifest, the_set = examined
    cli.result("question set", f"{the_set.version} ({the_set.role})")
    texts_of = making.question_texts(directory, manifest)
    question = ""
    for question_id, _ in the_set.questions:
        if _bytes(texts_of[question_id]) > _bytes(question):
            question = texts_of[question_id]

    # The store: the index can be read. No value of a setting is printed.
    if not os.environ.get("DATABASE_URL", ""):
        return _stop(str(settings.MissingSetting("DATABASE_URL")), "not carried out")
    with store.connect() as connection:
        state, _ = store.state_of(connection, config.index)
        if state != store.COMPLETE:
            return _stop(
                f"the index {config.index} cannot be read: it is {state}", "not carried out"
            )
        texts = store.longest_passages(connection, config.index, recipe.candidates)
        connection.rollback()
    cli.result("index", config.index)
    if not texts:
        return _stop(f"the index {config.index} holds no passage", "not carried out")

    sizes = [_bytes(text) for text in texts]
    cli.result("pairs", len(texts))
    cli.result("longest question", f"{_bytes(question)} bytes")
    cli.result("passages", f"{min(sizes)} to {max(sizes)} bytes")
    first_seconds, first = _round(reranker, question, texts)
    cli.result("round 1", f"{first_seconds:.3f} seconds")
    second_seconds, second = _round(reranker, question, texts)
    cli.result("round 2", f"{second_seconds:.3f} seconds")
    if max(first_seconds, second_seconds) > config.timeout_seconds / 2:
        cli.result("above half the time limit", "yes")

    differing = [abs(a - b) for a, b in zip(first, second, strict=True) if a != b]
    if differing:
        cli.result("scores equal", "no")
        cli.difference(
            f"{len(differing)} of {len(texts)} scores differ, the largest by {max(differing)!r}"
        )
        return cli.verdict(NAME, "failed")
    cli.result("scores equal", "yes")
    return cli.verdict(NAME, "done")

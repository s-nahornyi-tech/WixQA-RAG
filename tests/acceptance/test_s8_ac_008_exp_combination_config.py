"""Acceptance test of check AC-008 (specs/008-exp-combination/spec.md, "Acceptance Checks").

    python -c "import json, sys; L = lambda n: json.load(open('evals/configs/' + n + '.json'));
      a, c = L('baseline-001'), L('exp-combination'); k, t, h, r = L('exp-k10'),
      L('exp-title'), L('exp-hybrid'), L('exp-rerank-n50'); assert c['name'] ==
      'exp-combination'; assert c['retrieval']['top_k'] == k['retrieval']['top_k'] == 10 and
      c['index'] == t['index'] == 'wixqa-002' and c['retrieval']['method'] ==
      h['retrieval']['method'] == 'hybrid-rrf-v1' and c['reranking']['enabled'] ==
      r['reranking']['enabled'] == 'ce-minilm-l6-n50' and 'method' not in a['retrieval'];
      [d.pop(x) for d in (a, c) for x in ('name', 'index')]; [d['retrieval'].pop('top_k') for
      d in (a, c)]; c['retrieval'].pop('method'); [d['reranking'].pop('enabled') for d in (a,
      c)]; sys.exit(0 if a == c else 1)"

(one line)

→ exit code 0.

Covers US3, FR-001 and FR-002: the config of the combination run is `baseline-001` with the
name `exp-combination` and the four values of the experiment configs `exp-k10`, `exp-title`,
`exp-hybrid` and `exp-rerank-n50`, and nothing else differs.

The second test reads contracts/records.md, "`evals/configs/exp-combination.json`", and
data-model.md, "The combination config": the bytes of `baseline-001.json` with the line of the
name, the line of the index, the line of `top_k` and the line of `enabled` changed in place,
and the line `"method": "hybrid-rrf-v1"` added right after the line of `top_k` (which takes the
comma that JSON needs), "so that `diff` of the two files shows four lines changed and one
added". It compares the lines of the two files here, without `diff`, and it compares each new
line with the line of its experiment config, "byte for byte" (contracts/records.md): the index
line with that of `exp-title.json`, the `top_k` line with that of `exp-k10.json` (with the
comma), the method line with that of `exp-hybrid.json`, the `enabled` line with that of
`exp-rerank-n50.json`. It also reads "UTF-8, LF line endings, one final line feed, as the
other configs".

No marker: the test reads files of the checkout and runs in every tier. It reads and writes
nothing else.
"""

from pathlib import Path

COMMAND = (
    "python -c \"import json, sys; L = lambda n: json.load(open('evals/configs/' + n + '.json'));"
    " a, c = L('baseline-001'), L('exp-combination'); k, t, h, r = L('exp-k10'), L('exp-title'),"
    " L('exp-hybrid'), L('exp-rerank-n50'); assert c['name'] == 'exp-combination';"
    " assert c['retrieval']['top_k'] == k['retrieval']['top_k'] == 10 and"
    " c['index'] == t['index'] == 'wixqa-002' and"
    " c['retrieval']['method'] == h['retrieval']['method'] == 'hybrid-rrf-v1' and"
    " c['reranking']['enabled'] == r['reranking']['enabled'] == 'ce-minilm-l6-n50' and"
    " 'method' not in a['retrieval'];"
    " [d.pop(x) for d in (a, c) for x in ('name', 'index')];"
    " [d['retrieval'].pop('top_k') for d in (a, c)]; c['retrieval'].pop('method');"
    " [d['reranking'].pop('enabled') for d in (a, c)]; sys.exit(0 if a == c else 1)\""
)

CONFIGS = Path("evals/configs")


def test_ac_008_the_combination_config_is_baseline_001_with_the_four_values(run_command):
    """AC-008: the command ends with exit code 0."""
    result = run_command(COMMAND)
    assert result.exit_code == 0, (
        f"AC-008: exit code 0 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )


def _text(root: Path, name: str) -> str:
    path = root / CONFIGS / f"{name}.json"
    assert path.is_file(), f"FR-001: {path.relative_to(root)} exists"
    data = path.read_bytes()
    assert b"\r" not in data, f"{name}.json has LF line endings"
    text = data.decode("utf-8")
    assert text.endswith("}\n") and not text.endswith("\n\n"), (
        f"{name}.json ends with one final line feed"
    )
    return text


def _one_line(text: str, start: str, name: str) -> str:
    found = [line for line in text.split("\n") if line.startswith(start)]
    assert len(found) == 1, f"{name}.json has one line that starts with {start!r}; got {found}"
    return found[0]


def test_ac_008_the_two_files_differ_in_four_lines_and_one_added_line(repository_root: Path):
    """contracts/records.md and data-model.md, "The combination config": the name, index,
    `top_k` and `enabled` lines changed in place, the method line added right after the
    `top_k` line, and every other line the same, in the same order; each new value line byte
    for byte that of its experiment config."""
    baseline = _text(repository_root, "baseline-001")
    combination = _text(repository_root, "exp-combination")

    index_line = _one_line(_text(repository_root, "exp-title"), '  "index": ', "exp-title")
    top_k_line = _one_line(_text(repository_root, "exp-k10"), '    "top_k": ', "exp-k10")
    method_line = _one_line(_text(repository_root, "exp-hybrid"), '    "method": ', "exp-hybrid")
    enabled_line = _one_line(
        _text(repository_root, "exp-rerank-n50"), '    "enabled": ', "exp-rerank-n50"
    )
    # The values of the experiment configs as the contract writes them.
    assert index_line == '  "index": "wixqa-002",'
    assert top_k_line == '    "top_k": 10'
    assert method_line == '    "method": "hybrid-rrf-v1"'
    assert enabled_line == '    "enabled": "ce-minilm-l6-n50"'

    old = baseline.split("\n")
    replaced = {
        '  "name": "baseline-001",': ['  "name": "exp-combination",'],
        '  "index": "wixqa-001",': [index_line],
        '    "top_k": 5': [top_k_line + ",", method_line],
        '    "enabled": false': [enabled_line],
    }
    for line in replaced:
        assert old.count(line) == 1, f"baseline-001.json has the line {line!r} once"
    expected: list[str] = []
    for line in old:
        expected.extend(replaced.get(line, [line]))

    new = combination.split("\n")
    assert len(new) == len(old) + 1, (
        "data-model.md: four lines changed and one added; "
        f"baseline-001.json has {len(old)} lines and exp-combination.json {len(new)}"
    )
    differing = [
        (number, one, other)
        for number, (one, other) in enumerate(zip(expected, new, strict=True), 1)
        if one != other
    ]
    assert differing == [], (
        'data-model.md, "The combination config": the bytes of baseline-001.json with the five '
        f"differences and nothing else; lines that differ (line, expected, found): {differing}"
    )

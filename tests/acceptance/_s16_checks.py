"""Shared names of the acceptance tests of spec 016 (specs/016-baseline-fused/spec.md,
"Acceptance Checks")."""

import json
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[2]
RUNS = REPOSITORY / "evals" / "runs"
MANIFEST = REPOSITORY / "evals" / "results-manifest.json"
BASELINE_FILE = REPOSITORY / "evals" / "baseline.json"
EVALS_README = REPOSITORY / "evals" / "README.md"

FIRST_BASELINE = "20261129T223523Z-baseline"
K10_BASELINE = "20261203T154719Z-baseline-k10"
K20_BASELINE = "20261215T142345Z-baseline-k20"
FUSED_RUN = "20261215T174007Z-exp-fused-k20"
FUSED_SPEC = "specs/015-exp-fused-rerank/experiment.md"
CONFIG = "baseline-004"

# The assignment of "Acceptance Checks", first paragraph, exactly as the spec writes it: the
# fourth baseline of the file, so that the checks keep finding the run of this spec after a later
# replacement (the lesson of spec 013, FR-009).
N = "N=$(jq -r '.baselines[3].run // empty' evals/baseline.json)"

AC_001 = (
    f"python -m wixqa_rag run check --run {FUSED_RUN} && jq -e '.runs[] | select(.id == "
    f'"{FUSED_RUN}") | .role == "combination" and .decision == "adopted" and .spec == '
    f'"{FUSED_SPEC}"\' evals/results-manifest.json'
)
AC_002 = (
    "python -c \"import json, sys; L = lambda n: json.load(open('evals/configs/' + n + '.json'));"
    " a, b, c = L('exp-fused-k20'), L('baseline-004'), L('baseline-003');"
    " assert b['name'] == 'baseline-004'; [d.pop('name') for d in (a, b, c)];"
    " assert a == b; [b[k].pop(f, None) for k, f in (('retrieval', 'selection'),"
    " ('reranking', 'enabled'))]; [c[k].pop(f, None) for k, f in (('retrieval', 'selection'),"
    " ('reranking', 'enabled'))]; sys.exit(0 if b == c else 1)\""
    ' && python -c "from pathlib import Path; from wixqa_rag import pipelineconfig;'
    " c = pipelineconfig.read(Path('evals/configs/baseline-004.json'));"
    " assert c.selection == 'articles-v1' and c.top_k == 20 and c.reranking is not None\""
)
AC_003 = (
    "LABEL=run:baseline-fused BRANCH=016-baseline-fused bash .github/scripts/read-run-request.sh"
)
AC_005 = (
    f'{N}; test -n "$N" || N=$(jq -r \'.runs[] | select(.role == "candidate") | .id\' '
    'evals/results-manifest.json); test -n "$N" && jq -e \'.pipeline_config == '
    f'"{CONFIG}" and .config.experiment == null and (.config.combination == null)\' '
    '"evals/runs/$N/run.json" && jq -e --arg n "$N" \'.runs[] | select(.id == $n) | '
    '(.role | IN("candidate", "baseline", "former-baseline")) and '
    f'.compared_with == "{K20_BASELINE}" '
    "and .decision == null' evals/results-manifest.json && python -m wixqa_rag run check "
    '--run "$N" && python scripts/render_results.py --check'
)
AC_006 = (
    f'{N}; test -n "$N" && jq -e \'[.baselines[:4][].run] == ["{FIRST_BASELINE}", '
    f'"{K10_BASELINE}", "{K20_BASELINE}", "\'"$N"\'"]\' evals/baseline.json && jq -e '
    f'\'.pipeline_config == "{CONFIG}" and .config.experiment == null and '
    '.config.combination == null\' "evals/runs/$N/run.json" && python -m wixqa_rag run check '
    '--run "$N" && python -m wixqa_rag baseline check'
)
AC_007 = (
    'test -z "$(git diff --name-status 94ddabb HEAD -- evals/runs evals/golden '
    "evals/calibration dataset.json | grep -v '^A')\""
)
AC_009 = (
    f'{N}; test -n "$N" && python -m wixqa_rag run report --run "$N" && python -m wixqa_rag '
    f'run compare --first {FUSED_RUN} --second "$N" && python -m wixqa_rag run compare '
    f'--first {K20_BASELINE} --second "$N"'
)
AC_010 = (
    f'{N}; python scripts/render_results.py --check && jq -e --arg n "$N" --arg c '
    "\"$(jq -r '.baselines[] | select(.replaced == null) | .run' evals/baseline.json)\" "
    f'\'.baseline == $c and ((["{FIRST_BASELINE}", "{K10_BASELINE}", "{K20_BASELINE}"] + '
    '(if $n == $c then [] else [$n] end)) - [.runs[] | select(.role == "former-baseline") '
    "| .id] == [])' evals/results-manifest.json"
)


def failure_text(result) -> str:
    return (
        f"exit code {result.exit_code}. Standard output:\n{result.stdout}\n"
        f"Standard error:\n{result.stderr}"
    )


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def new_baseline_run() -> str | None:
    """The fourth baseline of `evals/baseline.json`, the run of this spec once the owner has
    accepted it, or None before."""
    baselines = read_json(BASELINE_FILE)["baselines"]
    return baselines[3]["run"] if len(baselines) > 3 else None

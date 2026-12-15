"""Shared names of the acceptance tests of spec 013 (specs/013-baseline-k20/spec.md,
"Acceptance Checks")."""

import json
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[2]
RUNS = REPOSITORY / "evals" / "runs"
MANIFEST = REPOSITORY / "evals" / "results-manifest.json"
EVALS_README = REPOSITORY / "evals" / "README.md"
BASELINE_FILE = REPOSITORY / "evals" / "baseline.json"

FIRST_BASELINE = "20261129T223523Z-baseline"
K10_BASELINE = "20261203T154719Z-baseline-k10"
ARGO_RUN = "20261215T113636Z-argo-retrieval-top-k-20"
SPEC = "specs/013-baseline-k20/spec.md"

# The assignment of "Acceptance Checks", first paragraph. Changed by spec 016
# (specs/016-baseline-fused/spec.md, FR-009, approved by the owner on 2026-12-15): `N` names the
# third baseline of `evals/baseline.json`, the new run of this spec, and no longer the current
# baseline, which spec 016 replaces. The day of acceptance cannot find it, since the baseline of
# spec 016 may be accepted on the same day, 2026-12-15. It was:
#     N=$(jq -r '.baselines[] | select(.replaced == null) | .run' evals/baseline.json)
N = "N=$(jq -r '.baselines[2].run // empty' evals/baseline.json)"

AC_001 = (
    f"python -m wixqa_rag run check --run {ARGO_RUN} && jq -e '.config.experiment == "
    f'{{"baseline": "{K10_BASELINE}", "parameter": "retrieval.top_k", "baseline_value": 10, '
    f'"value": 20}}\' evals/runs/{ARGO_RUN}/run.json'
)
AC_002 = (
    f'jq -e \'.runs[] | select(.id == "{ARGO_RUN}") | .role == "change" and .decision == '
    f'"adopted" and .spec == "{SPEC}"\' evals/results-manifest.json'
    " && python scripts/render_results.py --check"
)
AC_003 = (
    "python -c \"import json, sys; L = lambda n: json.load(open('evals/configs/' + n + '.json'));"
    " a, b = L('baseline-002'), L('baseline-003'); assert b['name'] == 'baseline-003' and"
    " b['retrieval']['top_k'] == 20; [d.pop('name') for d in (a, b)];"
    " [d['retrieval'].pop('top_k') for d in (a, b)]; sys.exit(0 if a == b else 1)\""
)
AC_004 = "LABEL=run:baseline-k20 BRANCH=013-baseline-k20 bash .github/scripts/read-run-request.sh"
AC_006 = (
    # Spec 016, FR-009: the first three entries (it was: `[.baselines[].run]`, all of them).
    f'{N}; test -n "$N" && test "$N" != {K10_BASELINE} && jq -e \'[.baselines[:3][].run] == '
    f'["{FIRST_BASELINE}", '
    f'"{K10_BASELINE}", "\'"$N"\'"]\' evals/baseline.json && jq -e \'.pipeline_config == '
    '"baseline-003" and .config.experiment == null and .config.combination == null\' '
    '"evals/runs/$N/run.json" && python -m wixqa_rag run check --run "$N" '
    "&& python -m wixqa_rag baseline check"
)
AC_007 = (
    'test -z "$(git diff --name-status 1a45a02 HEAD -- evals/runs evals/golden '
    "evals/calibration dataset.json | grep -v '^A')\""
)
AC_009 = (
    f'{N}; python -m wixqa_rag run report --run "$N" && python -m wixqa_rag run compare '
    f'--first {ARGO_RUN} --second "$N" && python -m wixqa_rag run compare --first '
    f'{K10_BASELINE} --second "$N"'
)
# Changed by spec 016 (FR-009, approved by the owner on 2026-12-15): the two earlier baselines
# and, once spec 016 has replaced it, the new run of this spec (`N`) are among the former
# baselines, which a later replacement extends. It was:
#     ... '.baseline == $n and ([.runs[] | select(.role == "former-baseline") | .id] | sort ==
#     ["20261129T223523Z-baseline", "20261203T154719Z-baseline-k10"])' ...
# with `$n` the current baseline of evals/baseline.json.
AC_010 = (
    f'{N}; python scripts/render_results.py --check && jq -e --arg n "$N" --arg c '
    "\"$(jq -r '.baselines[] | select(.replaced == null) | .run' evals/baseline.json)\" "
    f'\'.baseline == $c and ((["{FIRST_BASELINE}", "{K10_BASELINE}"] + '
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

"""Shared names of the acceptance tests of spec 020 (specs/020-baseline-large/spec.md,
"Acceptance Checks")."""

J_RUN = "20261216T093041Z-exp-large-k20"
J_SPEC = "specs/018-exp-embedding-large/experiment.md"

AC_001 = (
    f"python -m wixqa_rag run check --run {J_RUN} && jq -e '.runs[] | select(.id == "
    f'"{J_RUN}") | .role == "change" and .decision == "adopted" and .spec == '
    f'"{J_SPEC}"\' evals/results-manifest.json'
)
AC_002 = (
    "python -c \"import json, sys; L = lambda n: json.load(open('evals/configs/' + n + '.json'));"
    " a, b = L('exp-large-k20'), L('baseline-005');"
    " assert b['name'] == 'baseline-005'; [d.pop('name') for d in (a, b)];"
    ' sys.exit(0 if a == b else 1)"'
)
AC_003 = (
    "LABEL=run:baseline-large BRANCH=020-baseline-large bash .github/scripts/read-run-request.sh"
)


def failure_text(result) -> str:
    return (
        f"exit code {result.exit_code}. Standard output:\n{result.stdout}\n"
        f"Standard error:\n{result.stderr}"
    )

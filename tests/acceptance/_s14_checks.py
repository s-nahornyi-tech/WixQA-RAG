"""Shared names of the acceptance tests of spec 014 (specs/014-exp-article-selection/spec.md,
"Acceptance Checks")."""

AC_001 = (
    "python -c \"import json, sys; L = lambda n: json.load(open('evals/configs/' + n + '.json'));"
    " a, b = L('baseline-003'), L('exp-select-k20'); assert b['name'] == 'exp-select-k20' and"
    " b['retrieval']['selection'] == 'articles-v1'; [d.pop('name') for d in (a, b)];"
    " b['retrieval'].pop('selection'); sys.exit(0 if a == b else 1)\""
    " && python -c \"from pathlib import Path; from wixqa_rag import pipelineconfig;"
    " c = pipelineconfig.read(Path('evals/configs/exp-select-k20.json'));"
    " assert c.selection == 'articles-v1' and c.top_k == 20 and c.reranking is None\""
)
AC_002 = (
    "LABEL=run:exp-select-k20 BRANCH=014-exp-article-selection "
    "bash .github/scripts/read-run-request.sh"
)


def failure_text(result) -> str:
    return (
        f"exit code {result.exit_code}. Standard output:\n{result.stdout}\n"
        f"Standard error:\n{result.stderr}"
    )

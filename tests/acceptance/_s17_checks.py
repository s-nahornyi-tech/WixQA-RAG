"""Shared names of the acceptance tests of spec 017 (specs/017-exp-query-decomposition/spec.md,
"Acceptance Checks")."""

AC_001 = (
    "python -c \"import json, sys; L = lambda n: json.load(open('evals/configs/' + n + '.json'));"
    " a, b = L('baseline-004'), L('exp-decompose-k20'); assert b['name'] == 'exp-decompose-k20'"
    " and b['retrieval']['queries'] == 'decompose-luna-v1'; [d.pop('name') for d in (a, b)];"
    " b['retrieval'].pop('queries'); sys.exit(0 if a == b else 1)\""
    ' && python -c "from pathlib import Path; from wixqa_rag import pipelineconfig;'
    " c = pipelineconfig.read(Path('evals/configs/exp-decompose-k20.json'));"
    " assert c.queries == 'decompose-luna-v1' and c.top_k == 20 and c.max_calls == 4"
    " and c.selection == 'articles-v1' and c.reranking == 'ce-minilm-l6-int8-rrf-n50'\""
)
AC_002 = (
    "LABEL=run:exp-decompose-k20 BRANCH=017-exp-query-decomposition "
    "bash .github/scripts/read-run-request.sh"
)


def failure_text(result) -> str:
    return (
        f"exit code {result.exit_code}. Standard output:\n{result.stdout}\n"
        f"Standard error:\n{result.stderr}"
    )

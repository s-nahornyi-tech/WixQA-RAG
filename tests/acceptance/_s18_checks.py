"""Shared names of the acceptance tests of spec 018 (specs/018-exp-embedding-large/spec.md,
"Acceptance Checks")."""

AC_002 = (
    "python -c \"import json, sys; L = lambda n: json.load(open('evals/configs/' + n + '.json'));"
    " a, b = L('baseline-004'), L('exp-large-k20'); assert b['name'] == 'exp-large-k20' and"
    " b['index'] == 'wixqa-003' and b['models']['embedding'] == 'text-embedding-3-large' and"
    " b['prices'] == [{'model': 'text-embedding-3-large', 'usd_per_million_input_tokens': 0.13,"
    " 'usd_per_million_output_tokens': 0.0}] + a['prices'][1:]"
    " and a['prices'][0]['model'] == 'text-embedding-3-small';"
    " [d.pop(k) for d in (a, b) for k in ('name', 'index', 'prices')];"
    " [d['models'].pop('embedding') for d in (a, b)]; sys.exit(0 if a == b else 1)\""
    ' && python -c "from pathlib import Path; from wixqa_rag import pipelineconfig;'
    " c = pipelineconfig.read(Path('evals/configs/exp-large-k20.json'));"
    " assert c.index == 'wixqa-003' and c.embedding_model == 'text-embedding-3-large'"
    ' and c.top_k == 20"'
)
AC_003 = (
    "LABEL=run:exp-large-k20 BRANCH=018-exp-embedding-large "
    "bash .github/scripts/read-run-request.sh"
)
AC_004 = (
    "python -m wixqa_rag index build --index wixqa-003 --embedding-model text-embedding-3-large"
)


def failure_text(result) -> str:
    return (
        f"exit code {result.exit_code}. Standard output:\n{result.stdout}\n"
        f"Standard error:\n{result.stderr}"
    )

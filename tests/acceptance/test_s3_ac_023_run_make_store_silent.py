"""Acceptance test of check AC-023 (specs/003-end-to-end-skeleton/spec.md, "Acceptance
Checks").

    (python -c "import socket, time; s = socket.socket(); s.setsockopt(socket.SOL_SOCKET,
      socket.SO_REUSEADDR, 1); s.bind(('127.0.0.1', 54330)); s.listen(); time.sleep(40)" &) ;
      sleep 1; env -u OPENAI_API_KEY DATABASE_URL=postgresql://postgres@127.0.0.1:54330/wixqa
      timeout 30 python -m wixqa_rag run make --config tests/data/configs/harness.json
      --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in
      tests/data/stand-in --runs-dir data/runs --name no-store

(one line)

→ exit code 2, not 124; the output contains a `reason:` line and `run make: not carried out`.

Covers US2, FR-012, FR-022 and SC-005.

The request, the config, the settings and the example data pass steps 1 to 8 of FR-012. The
store is first reached in step 9, the audit of the index through the gate of spec 1
(data-model.md, "The steps before a run"). The listener accepts the connection and never
answers, so the audit cannot be carried out within the limit for connecting of 10 seconds
(FR-022), and the run ends as not carried out: nothing is retrieved, no model is called and no
record is written. The reason of step 9 is `the audit of the index <index> was not carried
out: <the audit's reason>`, and the audit's reason is the one that contracts/cli.md fixes for
this check: `the vector store did not answer within 10 seconds`.

The listener of the command line stands in for the store: no PostgreSQL is needed, and the
test carries no marker. It needs `timeout` of coreutils (research.md, section 16). The
listener sleeps for 40 seconds and keeps the output of the command line open for that long;
`run_command` stops reading once the shell has ended, so the test takes as long as the run,
about 10 seconds. `data/runs/` is removed before and
after the test by the fixture `made_runs`.
"""

COMMAND = (
    '(python -c "import socket, time; s = socket.socket(); s.setsockopt(socket.SOL_SOCKET,'
    " socket.SO_REUSEADDR, 1); s.bind(('127.0.0.1', 54330)); s.listen(); time.sleep(40)\" &) ;"
    " sleep 1; env -u OPENAI_API_KEY DATABASE_URL=postgresql://postgres@127.0.0.1:54330/wixqa"
    " timeout 30 python -m wixqa_rag run make --config tests/data/configs/harness.json"
    " --data-dir tests/data/harness --sets-dir tests/data/sets --set harness --stand-in"
    " tests/data/stand-in --runs-dir data/runs --name no-store"
)

OF_THE_STORE = "the vector store did not answer within 10 seconds"
REASON = f"the audit of the index harness was not carried out: {OF_THE_STORE}"


def test_ac_023_a_run_on_a_store_that_never_answers_ends_within_the_limit(run_command, made_runs):
    """AC-023: a store that accepts the connection and never answers ends the run as not
    carried out within the limit for connecting, with the reason; no record is written, and
    the command is not still waiting when `timeout` would end it after 30 seconds."""
    result = run_command(COMMAND, timeout=120)

    assert result.exit_code != 124, (
        "AC-023, SC-005: the run is still waiting for the store after 30 seconds, and "
        "`timeout` ended it (exit code 124): the wait on the store has no limit of 10 seconds"
    )
    assert result.exit_code == 2, (
        f"AC-023: exit code 2 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    assert "run make: not carried out" in result.lines, (
        f"AC-023: the output contains `run make: not carried out`; got {result.lines}"
    )
    assert result.last_line == "run make: not carried out"
    assert result.reasons, f"AC-023: the output contains a `reason:` line; got {result.lines}"
    assert [reason for reason in result.reasons if reason.endswith(OF_THE_STORE)], (
        f"FR-022 and contracts/cli.md: the reason states `{OF_THE_STORE}`; got {result.reasons}"
    )
    assert result.reasons == [REASON], (
        f'data-model.md, "The steps before a run", step 9: the reason is `{REASON}`; got '
        f"{result.reasons}"
    )
    assert made_runs.run_ids() == [], (
        f"FR-012: no record is written; `data/runs/` holds {made_runs.run_ids()}"
    )
    shown = result.stdout + result.stderr
    assert "postgresql://" not in shown and "54330" not in shown, (
        "FR-030: the connection string of the store, which the command line sets, is not printed"
    )

"""Acceptance test of check AC-022 (specs/003-end-to-end-skeleton/spec.md, "Acceptance
Checks").

    (python -c "import socket, time; s = socket.socket(); s.setsockopt(socket.SOL_SOCKET,
      socket.SO_REUSEADDR, 1); s.bind(('127.0.0.1', 54329)); s.listen(); time.sleep(40)" &) ;
      sleep 1; env DATABASE_URL=postgresql://postgres@127.0.0.1:54329/wixqa timeout 30 python -m
      wixqa_rag index audit --data-dir tests/data/example --index example

(one line)

→ exit code 2, not the 124 with which `timeout` ends a command that is still waiting; the
output contains a `reason:` line and `audit: not carried out`. The listener accepts the
connection and never answers.

Covers US2, FR-022 and SC-005.

Until this feature a store that does not answer made the audit wait for the limit of the
driver, 130 seconds, or of the operating system (item 1 of issue #10). FR-022 gives connecting
a limit of 10 seconds, which covers reaching the store and its first reply, so a store that
accepts the connection and then stays silent is bounded too. contracts/cli.md, "The checks of
the spec and this contract", fixes the reason: `the vector store did not answer within 10
seconds`.

The listener of the command line stands in for the store: no PostgreSQL is needed, and the
test carries no marker. It needs `timeout` of coreutils (research.md, section 16). The
listener sleeps for 40 seconds and keeps the output of the command line open for that long;
`run_command` stops reading once the shell has ended, so the test takes as long as the audit,
about 10 seconds. The listener outlives the test; a second listener on the same port within
its 40 seconds fails to bind, and the first still serves the check. The audit is not carried
out, so it writes no result file.
"""

COMMAND = (
    '(python -c "import socket, time; s = socket.socket(); s.setsockopt(socket.SOL_SOCKET,'
    " socket.SO_REUSEADDR, 1); s.bind(('127.0.0.1', 54329)); s.listen(); time.sleep(40)\" &) ;"
    " sleep 1; env DATABASE_URL=postgresql://postgres@127.0.0.1:54329/wixqa timeout 30 python -m"
    " wixqa_rag index audit --data-dir tests/data/example --index example"
)

REASON = "the vector store did not answer within 10 seconds"


def test_ac_022_an_audit_of_a_store_that_never_answers_ends_within_the_limit(
    run_command, repository_root
):
    """AC-022: a store that accepts the connection and never answers ends the audit as not
    carried out within the limit for connecting, with the reason; the command is not still
    waiting when `timeout` would end it after 30 seconds."""
    audits = repository_root / "data" / "audits" / "example"
    before = sorted(path.name for path in audits.iterdir()) if audits.is_dir() else []

    result = run_command(COMMAND, timeout=120)

    assert result.exit_code != 124, (
        "AC-022, SC-005: the audit is still waiting for the store after 30 seconds, and "
        "`timeout` ended it (exit code 124): the wait on the store has no limit of 10 seconds"
    )
    assert result.exit_code == 2, (
        f"AC-022: exit code 2 expected, got {result.exit_code}. Standard output:\n"
        f"{result.stdout}\nStandard error:\n{result.stderr}"
    )
    assert "audit: not carried out" in result.lines, (
        f"AC-022: the output contains `audit: not carried out`; got {result.lines}"
    )
    assert result.last_line == "audit: not carried out"
    assert result.reasons, f"AC-022: the output contains a `reason:` line; got {result.lines}"
    assert result.reasons == [REASON], (
        f"FR-022 and contracts/cli.md: the reason is `{REASON}`; got {result.reasons}"
    )
    shown = result.stdout + result.stderr
    assert "postgresql://" not in shown and "54329" not in shown, (
        "FR-030: the connection string of the store, which the command line sets, is not printed"
    )
    after = sorted(path.name for path in audits.iterdir()) if audits.is_dir() else []
    assert after == before, "an audit that is not carried out writes no result file"

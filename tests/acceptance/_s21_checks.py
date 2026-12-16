"""Shared names of the acceptance tests of spec 021 (specs/021-baseline-held-out/spec.md,
"Acceptance Checks")."""

BRANCH = "021-baseline-held-out"
SCRIPT = ".github/scripts/read-run-request.sh"


def request(label: str, branch: str = BRANCH) -> str:
    return f"LABEL={label} BRANCH={branch} bash {SCRIPT}"


AC_001 = request("run:baseline-large-held-out")
AC_002 = request("run:baseline-large-synthetic")
AC_003 = request("run:baseline-large", "020-baseline-large")


def outputs(result) -> dict[str, str]:
    """The outputs the script printed without GITHUB_OUTPUT: every line `key=value`."""
    return dict(
        line.split("=", 1)
        for line in result.lines
        if line and not line.startswith("::") and "=" in line
    )


def failure_text(result) -> str:
    return (
        f"exit code {result.exit_code}. Standard output:\n{result.stdout}\n"
        f"Standard error:\n{result.stderr}"
    )

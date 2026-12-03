"""The README Results section is generated from the run registry and must stay current."""

import importlib.util
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "render_results.py"


def load_script():
    spec = importlib.util.spec_from_file_location("render_results", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclasses look the module up by name
    spec.loader.exec_module(module)
    return module


render = load_script()


def test_shield_escapes_dashes_underscores_and_percent():
    url = render.shield("alt", "best change", "70.5%", "blue")
    assert url == "![alt](https://img.shields.io/badge/best_change-70.5%25-blue)"


def test_shield_keeps_a_literal_dash_in_the_label():
    url = render.shield("alt", "cost, best-change", "$0.065", "green")
    assert "best--change" in url


def test_section_goes_before_approach_and_is_idempotent():
    text = "# Title\n\nintro\n\n## Approach\n\nbody\n"
    once = render.update_readme(text, "TABLE")
    assert once == (
        "# Title\n\nintro\n\n<!-- results:start -->\nTABLE\n<!-- results:end -->\n\n"
        "## Approach\n\nbody\n"
    )
    assert render.update_readme(once, "TABLE") == once
    assert render.update_readme(once, "NEW") == once.replace("TABLE", "NEW")


def test_missing_anchor_is_an_error():
    with pytest.raises(SystemExit):
        render.update_readme("# no anchor here", "TABLE")


def test_readme_results_section_is_current():
    assert render.main(["--check"]) == 0

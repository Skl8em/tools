"""The sentence-break rule the template ships agrees with every case of the sentence fixture.

The fixture (docs/proposals/sentence-fixture) is the specification of the convention: a file
named `accept-*` must raise no finding, a `flag-*` one must. Any engine, this rule or a later
one, is judged by the same cases.
"""

import json
import shutil
import subprocess
from pathlib import Path
from typing import Final

import pytest

ROOT: Final = Path(__file__).resolve().parent.parent
CASES: Final = ROOT / "docs" / "proposals" / "sentence-fixture" / "cases"
RULE: Final = ROOT / "template" / "{% if use_markdown %}markdownlint-rules{% endif %}" / "sembr-sentence-end.cjs"
RULE_NAME: Final = "sembr-sentence-end"


def lint(directory: Path) -> list[tuple[str, int, int]]:
    """Run the rule alone over the Markdown files of a directory outside this repository.

    The directory carries its own configuration, so this repository's is not read.
    Returns (file name, line, column) of each finding.
    """
    if not RULE.is_file():
        pytest.fail(f"the rule is missing: {RULE}")
    config = {"customRules": [str(RULE)], "config": {"default": False, RULE_NAME: True}}
    (directory / ".markdownlint-cli2.jsonc").write_text(json.dumps(config))
    result = subprocess.run(["markdownlint-cli2", "*.md"], cwd=directory, capture_output=True, text=True, check=False)
    # Exit 0: nothing flagged; 1: findings. Anything else is a broken run, not a verdict.
    assert result.returncode in (0, 1), result.stdout + result.stderr
    findings: list[tuple[str, int, int]] = []
    for text in (result.stdout + result.stderr).splitlines():
        position = text.split(" ")[0].split(":")
        if len(position) >= 3 and position[0].endswith(".md") and position[1].isdigit() and position[2].isdigit():
            findings.append((position[0], int(position[1]), int(position[2])))
    return findings


def test_the_rule_gives_the_verdict_of_every_fixture_case(tmp_path: Path) -> None:
    cases = sorted(CASES.glob("*.md"))
    assert cases, f"no cases in {CASES}"
    for case in cases:
        shutil.copy(case, tmp_path / case.name)
    flagged = {name for name, _, _ in lint(tmp_path)}
    wrong: list[str] = []
    for case in cases:
        verdict = case.stem.split("-", 1)[0]
        assert verdict in ("accept", "flag"), f"bad case name: {case.name}"
        if (case.name in flagged) != (verdict == "flag"):
            wrong.append(f"{'false positive' if verdict == 'accept' else 'missed'}: {case.stem}")
    assert wrong == [], "\n".join(wrong)


def test_the_reported_column_is_the_break_to_make_even_after_inline_code(tmp_path: Path) -> None:
    """A tool splits the line where the finding says: the column is the space after the first sentence."""
    (tmp_path / "column.md").write_text('- Run `just check`. Then **stop**.\n- He said "stop." Then left.\n')
    # Line 1: `- Run `just check`.` is 19 characters, so the space is the 20th.
    # Line 2: `- He said "stop."` is 17 characters, so the space is the 18th.
    assert lint(tmp_path) == [("column.md", 1, 20), ("column.md", 2, 18)]

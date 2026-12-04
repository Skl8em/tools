"""rumdl agrees with every case of the sentence fixture, except the ones known to be wrong upstream.

The fixture (docs/proposals/sentence-fixture) is the specification of the convention, one sentence
per line with no break inside a sentence: a file named `accept-*` must raise no finding, a `flag-*`
one must. The seven cases rumdl gets wrong are listed in KNOWN_UPSTREAM; each is a strict expected
failure, so the day a rumdl release fixes one, this test fails and the entry goes
(docs/plans/rumdl-upstream.md says what to do with each).
"""

import shutil
import subprocess
from pathlib import Path
from typing import Final

import pytest

ROOT: Final = Path(__file__).resolve().parent.parent
FIXTURE: Final = ROOT / "docs" / "proposals" / "sentence-fixture"
CASES: Final = sorted((FIXTURE / "cases").glob("*.md"))
# Only the sentence rule, so a case's verdict is that rule's verdict.
CONFIG: Final = FIXTURE / "rumdl.toml"

# case -> why rumdl gets it wrong; all seven are false positives (rumdl 0.3.2 to 0.3.10, the two
# initial-before-number cases measured from 0.3.4).
KNOWN_UPSTREAM: Final = {
    "accept-de-abbrev": "German abbreviations (z. B., d. h.) end a sentence: item 3 of the upstream plan",
    "accept-initial": "an initial chain after a lowercase word (and R. C. Martin) ends a sentence: item 2",
    "accept-initial-before-number": "an initial followed by a year ends a sentence (J. 2012): item 5",
    "accept-parenthesis-in-list-item": "a bracketed aside on its own line is joined to a neighbour: item 1",
    "accept-parenthesis-own-line": "a bracketed aside on its own line is joined to a neighbour: item 1",
    "accept-quoted-initial-before-number": 'a quoted initial followed by a year ends a sentence ("J." 2012): item 5',
    "accept-tag-own-line": "a bracketed aside on its own line is joined to a neighbour: item 1",
}


def is_flagged(case: Path, directory: Path) -> bool:
    """Run rumdl on one case, copied outside this repository so that no configuration of its own applies."""
    copy = directory / case.name
    shutil.copy(case, copy)
    result = subprocess.run(
        ["rumdl", "check", "--no-cache", "--config", str(CONFIG), str(copy)],
        capture_output=True,
        text=True,
        check=False,
    )
    # Exit 0: nothing flagged; 1: findings. Anything else is a broken run, not a verdict.
    assert result.returncode in (0, 1), result.stdout + result.stderr
    return result.returncode == 1


def test_the_fixture_has_cases_and_every_known_failure_is_one_of_them() -> None:
    assert CASES, f"no cases in {FIXTURE / 'cases'}"
    assert set(KNOWN_UPSTREAM) <= {case.stem for case in CASES}


@pytest.mark.parametrize("case", CASES, ids=[case.stem for case in CASES])
def test_rumdl_gives_the_verdict_of_the_fixture_case(
    case: Path, tmp_path: Path, request: pytest.FixtureRequest
) -> None:
    verdict = case.stem.split("-", 1)[0]
    assert verdict in ("accept", "flag"), f"bad case name: {case.name}"
    if case.stem in KNOWN_UPSTREAM:
        request.applymarker(pytest.mark.xfail(strict=True, reason=KNOWN_UPSTREAM[case.stem]))
    assert is_flagged(case, tmp_path) == (verdict == "flag")

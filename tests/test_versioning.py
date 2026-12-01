"""The versioning rules of README ('Versioning') that a machine can check.

What counts as breaking is a judgement, but its commonest form is not: a question a project
has answered disappears, or a new one cannot be answered by default. Those changes must be
declared in the change log before the tag exists.
"""

import re
import subprocess
from pathlib import Path
from typing import Final

import pytest

ROOT: Final = Path(__file__).resolve().parent.parent
CHANGELOG: Final = ROOT / "CHANGELOG.md"
TAG: Final = re.compile(r"v(\d+)\.(\d+)\.(\d+)")
RELEASE_HEADING: Final = re.compile(r"^## \[(\d+\.\d+\.\d+)\] - \d{4}-\d{2}-\d{2}$", re.MULTILINE)
UNRELEASED_HEADING: Final = "## Unreleased"


def git(*arguments: str) -> str:
    result = subprocess.run(["git", *arguments], cwd=ROOT, capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stdout + result.stderr
    return result.stdout


def release_tags() -> list[str]:
    """The tags, oldest first; none means a shallow checkout without tags, which the checks cannot judge."""
    tags = git("tag", "--list", "--sort=v:refname").split()
    if not tags:
        pytest.fail("no git tag: check out the full history with its tags (`ci_full_history: true` in CI)")
    return tags


def questions(copier_yml: str) -> dict[str, bool]:
    """Each question a project answers (top-level key not starting with `_`), and whether it has a default."""
    blocks = re.split(r"^(?=[A-Za-z_][A-Za-z0-9_]*:)", copier_yml, flags=re.MULTILINE)
    found: dict[str, bool] = {}
    for block in blocks:
        name = block.split(":", 1)[0]
        if block and not name.startswith("_") and re.fullmatch(r"[a-z][a-z0-9_]*", name):
            found[name] = re.search(r"^  default:", block, flags=re.MULTILINE) is not None
    return found


def unreleased_section(changelog: str) -> str:
    start = changelog.index(UNRELEASED_HEADING)
    following = RELEASE_HEADING.search(changelog, start)
    return changelog[start : following.start() if following else len(changelog)]


def test_tags_are_plain_semantic_versions() -> None:
    """Copier orders tags by PEP 440 and skips pre-releases: `vX.Y.Z` is the one form both readings share."""
    malformed = [tag for tag in release_tags() if not TAG.fullmatch(tag)]
    assert malformed == [], f"tags that are not vMAJOR.MINOR.PATCH: {malformed}"


def test_the_change_log_has_one_section_per_tag_and_an_unreleased_one_first() -> None:
    changelog = CHANGELOG.read_text()
    headings = [line for line in changelog.splitlines() if line.startswith("## ")]
    assert headings[0] == UNRELEASED_HEADING, "the first '## ' heading of CHANGELOG.md is '## Unreleased'"
    documented = [f"v{heading[4 : heading.index(']')]}" for heading in headings if RELEASE_HEADING.match(heading)]
    assert documented == sorted(documented, key=lambda tag: tuple(map(int, tag[1:].split("."))), reverse=True)
    assert set(documented) == set(release_tags()), (
        "CHANGELOG.md has a '## [X.Y.Z] - date' section per tag, and no other"
    )


def test_a_question_that_disappears_or_cannot_be_defaulted_is_declared_breaking() -> None:
    latest = release_tags()[-1]
    before = questions(git("show", f"{latest}:copier.yml"))
    now = questions((ROOT / "copier.yml").read_text())
    removed = sorted(set(before) - set(now))
    undefaulted = sorted(name for name in set(now) - set(before) if not now[name])
    lost_default = sorted(name for name in set(now) & set(before) if before[name] and not now[name])
    needing_a_declaration = removed + undefaulted + lost_default
    breaking = unreleased_section(CHANGELOG.read_text())
    assert "### Breaking" in breaking or not needing_a_declaration, (
        f"since {latest}, these questions were removed, added or changed without a default, "
        f"so a project's `copier update --defaults` fails or loses an answer: {needing_a_declaration}; "
        "list them under '### Breaking' in the Unreleased section of CHANGELOG.md"
    )
    undeclared = [name for name in needing_a_declaration if f"`{name}`" not in breaking]
    assert undeclared == [], f"questions missing from the '### Breaking' list of the Unreleased section: {undeclared}"


def test_the_question_reader_sees_defaults_and_ignores_copier_settings() -> None:
    sample = (
        "_subdirectory: template\n\nproject_name:\n  type: str\n\n"
        'ci:\n  type: bool\n  default: true\n  when: "{{ x }}"\n'
        "_message_after_copy: |\n  default: not a question\n"
    )
    assert questions(sample) == {"project_name": False, "ci": True}

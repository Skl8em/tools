"""The template renders the files each language needs, and nothing it does not.

These tests run copier and nix from this repository's devShell, at the versions
a project will run them: `nix develop --command just test`.
"""

import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from collections.abc import Iterator
from pathlib import Path
from typing import Final, TypeGuard

import pytest

ROOT: Final = Path(__file__).resolve().parent.parent

Answers = dict[str, str | bool | list[str] | dict[str, bool | dict[str, bool | int]]]

BASE_ANSWERS: Final[Answers] = {
    "project_name": "example-project",
    "copyright_holder": "Jane Doe",
    "tools_flake": "github:example/tools",
}

PYTHON_TOOLS: Final = {"basedpyright", "pytest", "ruff", "ty"}

COMMON_FILES: Final = {
    ".claude/settings.json",
    ".copier-answers.yml",
    ".gitignore",
    ".vscode/settings.json",
    ".zed/settings.json",
    "REUSE.toml",
    "flake.nix",
    "justfile",
    "project.nix",
}
# A public repository's contributors lack the owner's base stack, so it recommends extensions;
# a private one (GitLab, or any other remote) has none and means the base stack.
GITHUB_FILES: Final = {".github/workflows/checks.yml", ".vscode/extensions.json"}
GITLAB_FILES: Final = {".gitlab-ci.yml"}
PYTHON_CONFIG_FILES: Final = {"ruff.toml", "pyrightconfig.json", "ty.toml"}
PYTHON_SKELETON_FILES: Final = {
    "pyproject.toml",
    "src/example_project/__init__.py",
    "src/example_project/py.typed",
    "tests/test_import.py",
}
MARKDOWN_FILES: Final = {".rumdl.toml"}

# The files this repository keeps identical to what the template renders for it,
# so that the configuration it distributes is the one its own code is checked with.
MIRRORED_FILES: Final = (
    ".github/workflows/checks.yml",
    ".gitignore",
    ".rumdl.toml",
    ".vscode/extensions.json",
    ".vscode/settings.json",
    ".zed/settings.json",
    "pyrightconfig.json",
    "ruff.toml",
    "ty.toml",
)
REPO_ANSWERS_FILE: Final = ROOT / "tests" / "repo-answers.json"


def run(command: list[str], cwd: Path, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True, check=False)


def output(result: subprocess.CompletedProcess[str]) -> str:
    return result.stdout + result.stderr


@pytest.fixture(scope="session", autouse=True)
def in_devshell() -> None:
    if os.environ.get("TOOLS_DEVSHELL") != "1" or shutil.which("copier") is None:
        pytest.fail("run the tests inside the devShell: nix develop --command just test")


@pytest.fixture(scope="session")
def template(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The template as a plain directory, so copier renders the working tree, not a git ref."""
    source = tmp_path_factory.mktemp("template")
    shutil.copy(ROOT / "copier.yml", source / "copier.yml")
    shutil.copytree(ROOT / "template", source / "template")
    return source


@pytest.fixture(scope="session")
def tools_flake(tmp_path_factory: pytest.TempPathFactory) -> str:
    """This repository's flake, outside git, so its uncommitted state is the one evaluated."""
    flake = tmp_path_factory.mktemp("tools-flake")
    shutil.copy(ROOT / "flake.nix", flake / "flake.nix")
    shutil.copy(ROOT / "flake.lock", flake / "flake.lock")
    shutil.copytree(ROOT / "nix", flake / "nix")
    return f"path:{flake}"


def render_from_file(template: Path, destination: Path, data_file: Path) -> subprocess.CompletedProcess[str]:
    return run(
        ["copier", "copy", "--defaults", "--quiet", "--data-file", str(data_file), str(template), str(destination)],
        cwd=destination.parent,
    )


def render(template: Path, destination: Path, answers: Answers) -> subprocess.CompletedProcess[str]:
    # JSON is YAML, so the answers need no YAML writer.
    data_file = destination.parent / f"{destination.name}-answers.yml"
    data_file.write_text(json.dumps(answers))
    return render_from_file(template, destination, data_file)


def rendered(template: Path, destination: Path, answers: Answers) -> Path:
    result = render(template, destination, answers)
    assert result.returncode == 0, output(result)
    return destination


def files_under(directory: Path) -> set[str]:
    return {path.relative_to(directory).as_posix() for path in directory.rglob("*") if path.is_file()}


def load_jsonc(path: Path) -> object:
    """Parse JSON with whole-line `//` comments, the only kind the template writes."""
    lines = [line for line in path.read_text().splitlines() if not line.lstrip().startswith("//")]
    parsed: object = json.loads("\n".join(lines))  # pyright: ignore[reportAny] -- json is untyped; callers narrow
    return parsed


def is_mapping(value: object) -> TypeGuard[dict[object, object]]:
    return isinstance(value, dict)


def is_list(value: object) -> TypeGuard[list[object]]:
    return isinstance(value, list)


@pytest.mark.parametrize(
    ("languages", "python_skeleton", "expected"),
    [
        pytest.param(
            ["python", "markdown"],
            True,
            COMMON_FILES | GITHUB_FILES | PYTHON_CONFIG_FILES | PYTHON_SKELETON_FILES | MARKDOWN_FILES,
            id="python+markdown, new package",
        ),
        pytest.param(
            ["python", "markdown"],
            False,
            COMMON_FILES | GITHUB_FILES | PYTHON_CONFIG_FILES | MARKDOWN_FILES,
            id="python+markdown, existing package",
        ),
        pytest.param(
            ["python"],
            True,
            COMMON_FILES | GITHUB_FILES | PYTHON_CONFIG_FILES | PYTHON_SKELETON_FILES,
            id="python only",
        ),
        pytest.param(["markdown"], True, COMMON_FILES | GITHUB_FILES | MARKDOWN_FILES, id="markdown only"),
    ],
)
def test_renders_exactly_the_files_of_the_selected_languages(
    template: Path, tmp_path: Path, languages: list[str], python_skeleton: bool, expected: set[str]
) -> None:
    answers: Answers = {**BASE_ANSWERS, "languages": languages, "python_skeleton": python_skeleton}
    project = rendered(template, tmp_path / "project", answers)
    assert files_under(project) == expected


def test_the_forge_decides_which_ci_file_is_rendered(template: Path, tmp_path: Path) -> None:
    github = rendered(template, tmp_path / "github", {**BASE_ANSWERS, "forge": "github"})
    gitlab = rendered(template, tmp_path / "gitlab", {**BASE_ANSWERS, "forge": "gitlab"})
    assert files_under(github) & (GITHUB_FILES | GITLAB_FILES) == GITHUB_FILES
    assert files_under(gitlab) & (GITHUB_FILES | GITLAB_FILES) == GITLAB_FILES


@pytest.mark.parametrize("forge", ["github", "gitlab"])
def test_a_project_without_ci_gets_no_ci_file_and_keeps_its_forge_rules(
    template: Path, tmp_path: Path, forge: str
) -> None:
    """Opting out of CI drops the CI file only; the forge still decides `extensions.json`."""
    project = rendered(template, tmp_path / "project", {**BASE_ANSWERS, "forge": forge, "ci": False})
    files = files_under(project)
    assert files & (GITHUB_FILES | GITLAB_FILES) <= {".vscode/extensions.json"}
    assert (".vscode/extensions.json" in files) == (forge == "github")
    assert "ci: false" in (project / ".copier-answers.yml").read_text()


def test_a_gitlab_project_has_no_vscode_extensions_file(template: Path, tmp_path: Path) -> None:
    """The owner's rule for a private repository: no file means the base stack."""
    gitlab = rendered(template, tmp_path / "gitlab", {**BASE_ANSWERS, "forge": "gitlab"})
    github = rendered(template, tmp_path / "github", {**BASE_ANSWERS, "forge": "github"})
    assert not (gitlab / ".vscode/extensions.json").exists()
    assert (gitlab / ".vscode/settings.json").exists()
    assert (github / ".vscode/extensions.json").exists()


def test_gitlab_ci_runs_the_same_gate_as_local_in_a_pinned_nix_image(template: Path, tmp_path: Path) -> None:
    project = rendered(template, tmp_path / "project", {**BASE_ANSWERS, "forge": "gitlab"})
    ci = (project / ".gitlab-ci.yml").read_text()
    assert "nix develop --command just" in ci
    assert "experimental-features = nix-command flakes" in ci
    # A tag can be moved: the image is pinned by digest.
    assert "image: nixos/nix@sha256:" in ci


def test_gitlab_ci_gives_the_image_the_loader_the_python_tool_wheels_ask_for(template: Path, tmp_path: Path) -> None:
    """The nixos/nix image has no /lib64/ld-linux-x86-64.so.2, which ruff's wheel names as its ELF interpreter."""
    python = rendered(template, tmp_path / "python", {**BASE_ANSWERS, "forge": "gitlab"})
    ci = (python / ".gitlab-ci.yml").read_text()
    assert "/lib64/ld-linux-x86-64.so.2" in ci
    assert ci.index("/lib64/ld-linux-x86-64.so.2") < ci.index("just --timestamp check")
    markdown_answers: Answers = {**BASE_ANSWERS, "forge": "gitlab", "languages": ["markdown"], "python_skeleton": False}
    markdown = rendered(template, tmp_path / "markdown", markdown_answers)
    assert "/lib64" not in (markdown / ".gitlab-ci.yml").read_text()


def test_an_unknown_forge_fails_the_copy(template: Path, tmp_path: Path) -> None:
    assert render(template, tmp_path / "project", {**BASE_ANSWERS, "forge": "sourcehut"}).returncode != 0


def test_rendered_json_files_parse(template: Path, tmp_path: Path) -> None:
    project = rendered(template, tmp_path / "project", {**BASE_ANSWERS, "languages": ["python", "markdown"]})
    json_files = [path for path in project.rglob("*") if path.suffix in {".json", ".jsonc"}]
    assert json_files
    for path in json_files:
        load_jsonc(path)


def with_template_syntax(directory: Path) -> list[str]:
    """Text files under `directory` that still hold `{{` or `{%`; binary files (a Finder's .DS_Store) are not text."""
    found: list[str] = []
    for path in directory.rglob("*"):
        if not path.is_file():
            continue
        try:
            text = path.read_text()
        except UnicodeDecodeError:
            continue
        if any(marker in text for marker in ("{{", "{%")):
            found.append(path.relative_to(directory).as_posix())
    return found


def test_no_template_syntax_is_left_unrendered(template: Path, tmp_path: Path) -> None:
    project = rendered(template, tmp_path / "project", {**BASE_ANSWERS, "languages": ["python", "markdown"]})
    assert with_template_syntax(project) == []


def test_editor_and_finder_litter_in_the_template_is_not_rendered(template: Path, tmp_path: Path) -> None:
    source = tmp_path / "template-with-litter"
    shutil.copytree(template, source)
    for litter in (".DS_Store", "template/.DS_Store", "template/__pycache__/x.pyc"):
        (source / litter).parent.mkdir(parents=True, exist_ok=True)
        (source / litter).write_bytes(b"\x80")
    project = rendered(source, tmp_path / "project", {**BASE_ANSWERS, "languages": ["python", "markdown"]})
    assert [name for name in files_under(project) if name.endswith((".DS_Store", ".pyc"))] == []


def test_a_rendered_project_ignores_finder_litter_without_any_global_git_ignore(template: Path, tmp_path: Path) -> None:
    """The owner's global ignore hides .DS_Store here, not for a contributor on a Mac who has none."""
    project = rendered(template, tmp_path / "project", BASE_ANSWERS)
    nothing_global = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull}
    nothing_global["XDG_CONFIG_HOME"] = str(tmp_path / "no-xdg")
    assert run(["git", "init", "--quiet"], cwd=project, env=nothing_global).returncode == 0
    for litter in (".DS_Store", "docs/.DS_Store", ".venv/lib/.DS_Store"):
        (project / litter).parent.mkdir(parents=True, exist_ok=True)
        (project / litter).write_bytes(b"\x00\x00\x00\x01Bud1")
        result = run(["git", "check-ignore", "--quiet", litter], cwd=project, env=nothing_global)
        assert result.returncode == 0, f"{litter} is not ignored"


def test_the_template_syntax_check_sees_text_and_skips_binary_files(tmp_path: Path) -> None:
    (tmp_path / "left.txt").write_text("a {{ name }} left over")
    (tmp_path / "clean.txt").write_text("nothing here")
    (tmp_path / ".DS_Store").write_bytes(b"\x00\x00\x00\x01Bud1\x80{{")
    assert with_template_syntax(tmp_path) == ["left.txt"]


@pytest.mark.parametrize(
    ("languages", "recommended", "not_recommended"),
    [
        pytest.param(
            ["python", "markdown"],
            {
                "detachhead.basedpyright",
                "astral-sh.ty",
                "charliermarsh.ruff",
                "ms-python.python",
                "rvben.rumdl",
            },
            set[str](),
            id="python+markdown",
        ),
        pytest.param(
            ["markdown"],
            {"rvben.rumdl"},
            {"detachhead.basedpyright", "astral-sh.ty", "charliermarsh.ruff", "ms-python.python"},
            id="markdown only",
        ),
    ],
)
def test_vscode_recommends_the_extensions_of_the_selected_languages(
    template: Path, tmp_path: Path, languages: list[str], recommended: set[str], not_recommended: set[str]
) -> None:
    project = rendered(template, tmp_path / "project", {**BASE_ANSWERS, "languages": languages})
    extensions = load_jsonc(project / ".vscode/extensions.json")
    assert is_mapping(extensions)
    recommendations = extensions.get("recommendations")
    assert is_list(recommendations)
    lowered = {str(item).lower() for item in recommendations}
    assert recommended <= lowered
    assert not (not_recommended & lowered)


# The owner's VS Code base stack (UPSTREAM-DECISIONS D2), Claude Code aside: a rendered project
# is often public, and contributors don't have the base stack, so it recommends from this list.
# An extension outside it needs a `//` reason in extensions.json, and an entry here.
BASE_STACK: Final = {
    "anthropic.claude-code",
    "astral-sh.ty",
    "detachhead.basedpyright",
    "charliermarsh.ruff",
    "ms-python.python",
    "ms-python.debugpy",
    "ms-python.vscode-python-envs",
    "tamasfe.even-better-toml",
    "rvben.rumdl",
}


def test_vscode_recommends_only_extensions_of_the_base_stack(template: Path, tmp_path: Path) -> None:
    project = rendered(template, tmp_path / "project", {**BASE_ANSWERS, "languages": ["python", "markdown"]})
    extensions = load_jsonc(project / ".vscode/extensions.json")
    assert is_mapping(extensions)
    recommendations = extensions.get("recommendations")
    assert is_list(recommendations)
    assert {str(item).lower() for item in recommendations} - BASE_STACK == set()


def test_vscode_runs_ty_and_basedpyright_from_the_venv_and_no_other_language_server(
    template: Path, tmp_path: Path
) -> None:
    project = rendered(template, tmp_path / "project", {**BASE_ANSWERS, "languages": ["python"]})
    settings = load_jsonc(project / ".vscode/settings.json")
    assert is_mapping(settings)
    assert settings.get("ty.path") == ["${workspaceFolder}/.venv/bin/ty"]
    assert settings.get("ruff.path") == ["${workspaceFolder}/.venv/bin/ruff"]
    assert settings.get("basedpyright.importStrategy") == "fromEnvironment"
    # ty serves completion, hover and go-to; basedpyright reports diagnostics only.
    assert settings.get("basedpyright.disableLanguageServices") is True
    assert settings.get("python.languageServer") == "None"


def test_zed_runs_ty_beside_basedpyright(template: Path, tmp_path: Path) -> None:
    project = rendered(template, tmp_path / "project", {**BASE_ANSWERS, "languages": ["python"]})
    settings = load_jsonc(project / ".zed/settings.json")
    assert is_mapping(settings)
    languages = settings.get("languages")
    assert is_mapping(languages)
    python = languages.get("Python")
    assert is_mapping(python)
    servers = python.get("language_servers")
    assert is_list(servers)
    assert {"basedpyright", "ty", "ruff"} <= set(servers)
    assert "!ty" not in servers


def python_tool_bounds(requirements: list[str]) -> dict[str, str]:
    """`name>=version` requirements, by name."""
    bounds: dict[str, str] = {}
    for requirement in requirements:
        name, _, version = requirement.partition(">=")
        bounds[name] = version
    return bounds


def test_the_python_tool_lower_bounds_are_the_same_here_and_in_the_template() -> None:
    # The `{% if python_tests %}` around pytest is a tag, not a requirement.
    justfile = re.sub(r"\{%.*?%\}", "", (ROOT / "template/justfile.jinja").read_text())
    added = [line.split() for line in justfile.splitlines() if line.strip().startswith("uv add --dev ")]
    assert len(added) == 1
    template_bounds = python_tool_bounds([word.strip('"') for word in added[0][3:]])
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text())
    groups = pyproject.get("dependency-groups")
    assert is_mapping(groups)
    dev = groups.get("dev")
    assert is_list(dev)
    assert python_tool_bounds([str(item) for item in dev]) == template_bounds
    assert set(template_bounds) == PYTHON_TOOLS


# The probe of the owner's record 0003: what ty must catch before basedpyright can go.
TY_PROBE: Final = """\
import json
from typing import Any


def untyped(x, y=1):
    return x + y


def explicit(v: Any) -> int:
    return v.whatever


def leak() -> int:
    data = json.loads("{}")
    return data["n"].oops()


def wrong() -> int:
    return "s"


def takes_int(n: int) -> int:
    return n


def passes() -> int:
    data = json.loads("{}")
    m = data["m"]
    return takes_int(m)
"""


def flagged_functions(probe: Path, lines: set[int]) -> set[str]:
    """The probe's functions that contain at least one of the flagged lines."""
    tree = ast.parse(probe.read_text())
    return {
        node.name
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and any(node.lineno <= line <= (node.end_lineno or 0) for line in lines)
    }


def concise_lines(result: subprocess.CompletedProcess[str], probe: Path) -> set[int]:
    """Line numbers of `<file>:<line>:<column>: ...` diagnostics, the concise output of ty and ruff."""
    prefix = f"{probe.name}:"
    return {
        int(line.removeprefix(prefix).split(":")[0]) for line in output(result).splitlines() if line.startswith(prefix)
    }


@pytest.mark.xfail(
    reason="ty 1.1.0 misses an implicit Any carried through a variable into an argument (`passes`):"
    " when this passes, check the other exit criteria of README's type-checking decision",
    strict=True,
)
def test_ty_with_ruff_annotations_catches_every_function_basedpyright_catches(tmp_path: Path) -> None:
    """Per function, not per line: ty reports an Any where it is returned, basedpyright where it enters."""
    probe = tmp_path / "probe.py"
    probe.write_text(TY_PROBE)
    for config in ("ty.toml", "pyrightconfig.json"):
        shutil.copy(ROOT / config, tmp_path / config)
    tools = Path(sys.executable).parent
    ty = run([str(tools / "ty"), "check", "--output-format", "concise", probe.name], cwd=tmp_path)
    ruff = run(
        [str(tools / "ruff"), "check", "--isolated", "--select", "ANN", "--output-format", "concise", probe.name],
        cwd=tmp_path,
    )
    basedpyright = run([str(tools / "basedpyright"), "--outputjson", probe.name], cwd=tmp_path)
    report: object = json.loads(basedpyright.stdout)  # pyright: ignore[reportAny] -- json is untyped; narrowed below
    assert is_mapping(report), output(basedpyright)
    diagnostics = report.get("generalDiagnostics")
    assert is_list(diagnostics)
    basedpyright_lines: set[int] = set()
    for diagnostic in diagnostics:
        assert is_mapping(diagnostic)
        where = diagnostic.get("range")
        assert is_mapping(where)
        start = where.get("start")
        assert is_mapping(start)
        line = start.get("line")
        assert isinstance(line, int)
        basedpyright_lines.add(line + 1)
    caught_by_basedpyright = flagged_functions(probe, basedpyright_lines)
    # Fail loud if a tool silently checked nothing: each catches something today.
    assert caught_by_basedpyright == {"untyped", "explicit", "leak", "wrong", "passes"}, output(basedpyright)
    caught_by_ty = flagged_functions(probe, concise_lines(ty, probe) | concise_lines(ruff, probe))
    assert caught_by_ty >= {"untyped", "explicit", "leak", "wrong"}, output(ty) + output(ruff)
    assert caught_by_basedpyright - caught_by_ty == set()


def test_existing_pyproject_is_never_overwritten(template: Path, tmp_path: Path) -> None:
    project = tmp_path / "project"
    project.mkdir()
    pyproject = project / "pyproject.toml"
    pyproject.write_text('[project]\nname = "mine"\n')
    rendered(template, project, {**BASE_ANSWERS, "languages": ["python"], "python_skeleton": True})
    assert pyproject.read_text() == '[project]\nname = "mine"\n'


def test_existing_licensing_file_is_never_overwritten(template: Path, tmp_path: Path) -> None:
    """A project's licence map (several licences by path) is its own: the template renders one only when absent."""
    project = tmp_path / "project"
    project.mkdir()
    (project / "REUSE.toml").write_text("version = 1\n# mine\n")
    rendered(template, project, {**BASE_ANSWERS, "languages": ["markdown"]})
    assert (project / "REUSE.toml").read_text() == "version = 1\n# mine\n"


def licence_map(project: Path) -> list[tuple[str | list[str], str]]:
    """REUSE.toml's annotations as (path, licence), in order: the last match wins."""
    reuse: object = tomllib.loads((project / "REUSE.toml").read_text())
    assert is_mapping(reuse)
    annotations = reuse["annotations"]
    assert is_list(annotations)
    result: list[tuple[str | list[str], str]] = []
    for annotation in annotations:
        assert is_mapping(annotation)
        path, licence = annotation["path"], annotation["SPDX-License-Identifier"]
        assert isinstance(licence, str)
        if isinstance(path, str):
            result.append((path, licence))
        else:
            assert is_list(path)
            result.append(([str(item) for item in path], licence))
    return result


PROSE_PATHS: Final = [
    # Text
    "**.md",
    "**.qmd",
    "**.Rmd",
    "**.rmd",
    "**.tex",
    "**.rst",
    "**.typ",
    "**.adoc",
    "**.org",
    # Figures
    "**.svg",
    "**.png",
    "**.PNG",
    "**.jpg",
    "**.JPG",
    "**.jpeg",
    "**.JPEG",
    "**.gif",
    "**.webp",
    "**.pdf",
    "**.PDF",
    "**.eps",
]


def test_licences_are_split_by_kind_of_file_by_default(template: Path, tmp_path: Path) -> None:
    """Code under `license`, prose under `prose_license`, the template's configuration under `config_license`."""
    project = rendered(template, tmp_path / "project", {**BASE_ANSWERS, "languages": ["python", "markdown"]})
    (default, code), (prose_path, prose), (config_paths, config) = licence_map(project)
    assert (default, code) == ("**", "GPL-3.0-or-later")
    assert (prose_path, prose) == (PROSE_PATHS, "CC-BY-SA-4.0")
    assert config == "CC0-1.0"
    assert set(config_paths) == {
        ".copier-answers.yml",
        ".gitignore",
        ".rumdl.toml",
        ".vscode/**",
        ".zed/**",
        "REUSE.toml",
        "pyrightconfig.json",
        "ruff.toml",
        "ty.toml",
    }


def test_the_configuration_licence_names_only_files_the_template_rendered(template: Path, tmp_path: Path) -> None:
    project = rendered(template, tmp_path / "project", {**BASE_ANSWERS, "languages": ["markdown"]})
    config_paths = licence_map(project)[-1][0]
    assert isinstance(config_paths, list)
    files = files_under(project)
    for path in config_paths:
        assert path in files or any(file.startswith(path.removesuffix("**")) for file in files), path


def test_one_licence_for_every_kind_renders_one_annotation(template: Path, tmp_path: Path) -> None:
    answers: Answers = {**BASE_ANSWERS, "license": "MIT", "prose_license": "MIT", "config_license": "MIT"}
    project = rendered(template, tmp_path / "project", answers)
    assert licence_map(project) == [("**", "MIT")]


def test_a_kind_under_the_code_licence_gets_no_annotation_of_its_own(template: Path, tmp_path: Path) -> None:
    answers: Answers = {**BASE_ANSWERS, "license": "MIT", "prose_license": "MIT"}
    project = rendered(template, tmp_path / "project", answers)
    assert [licence for _, licence in licence_map(project)] == ["MIT", "CC0-1.0"]


def test_python_exclusions_are_one_answer_read_by_every_python_tool(template: Path, tmp_path: Path) -> None:
    answers: Answers = {**BASE_ANSWERS, "languages": ["python"], "python_exclude": ["legacy", "scripts"]}
    project = rendered(template, tmp_path / "project", answers)
    ruff = tomllib.loads((project / "ruff.toml").read_text())
    assert ruff["extend-exclude"] == ["legacy", "scripts"]
    assert ruff["force-exclude"] is True
    pyright = load_jsonc(project / "pyrightconfig.json")
    assert is_mapping(pyright)
    assert pyright["exclude"] == ["**/node_modules", "**/__pycache__", "**/.*", "legacy", "scripts"]
    assert pyright["ignore"] == ["legacy", "scripts"]
    assert tomllib.loads((project / "ty.toml").read_text())["src"]["exclude"] == ["legacy", "scripts"]


def test_no_python_exclusion_renders_no_exclusion_key(template: Path, tmp_path: Path) -> None:
    project = rendered(template, tmp_path / "project", {**BASE_ANSWERS, "languages": ["python"]})
    assert "extend-exclude" not in (project / "ruff.toml").read_text()
    assert "src" not in tomllib.loads((project / "ty.toml").read_text())
    pyright = load_jsonc(project / "pyrightconfig.json")
    assert is_mapping(pyright)
    assert "exclude" not in pyright
    assert "ignore" not in pyright


def test_python_extra_paths_are_one_answer_read_by_the_type_checkers(template: Path, tmp_path: Path) -> None:
    answers: Answers = {**BASE_ANSWERS, "languages": ["python"], "python_extra_paths": ["scripts", "src"]}
    project = rendered(template, tmp_path / "project", answers)
    pyright = load_jsonc(project / "pyrightconfig.json")
    assert is_mapping(pyright)
    assert pyright["extraPaths"] == ["scripts", "src"]
    ty = tomllib.loads((project / "ty.toml").read_text())
    assert ty["environment"]["extra-paths"] == ["scripts", "src"]
    # ty.toml keeps its [environment] and [rules] tables whole.
    assert ty["environment"]["python-version"] == "3.12"
    assert ty["rules"]["all"] == "error"


def test_no_python_extra_paths_renders_no_extra_paths_key(template: Path, tmp_path: Path) -> None:
    project = rendered(template, tmp_path / "project", {**BASE_ANSWERS, "languages": ["python"]})
    pyright = load_jsonc(project / "pyrightconfig.json")
    assert is_mapping(pyright)
    assert "extraPaths" not in pyright
    assert "extra-paths" not in tomllib.loads((project / "ty.toml").read_text())["environment"]


def markdown_table(project: Path, name: str) -> dict[object, object]:
    """One table of the rendered `.rumdl.toml`, by name."""
    parsed: object = tomllib.loads((project / ".rumdl.toml").read_text())  # pyright: ignore[reportAny]
    assert is_mapping(parsed)
    table = parsed[name]
    assert is_mapping(table)
    return table


def test_markdown_exclusions_are_an_answer(template: Path, tmp_path: Path) -> None:
    answers: Answers = {**BASE_ANSWERS, "languages": ["markdown"], "markdown_exclude": ["theorising/**", "docsys/**"]}
    project = rendered(template, tmp_path / "project", answers)
    assert markdown_table(project, "global")["exclude"] == ["theorising/**", "docsys/**"]


def test_markdown_rules_are_an_answer_merged_over_the_templates(template: Path, tmp_path: Path) -> None:
    """False disables a rule, true enables an opt-in one, a mapping sets options over the template's."""
    rules: dict[str, bool | dict[str, bool | int]] = {"MD033": False, "MD041": True, "MD013": {"line-length": 100}}
    answers: Answers = {**BASE_ANSWERS, "languages": ["markdown"], "markdown_rules": rules}
    project = rendered(template, tmp_path / "project", answers)
    assert markdown_table(project, "global")["disable"] == ["MD033"]
    assert markdown_table(project, "global")["extend-enable"] == ["MD041"]
    assert markdown_table(project, "MD013") == {"line-length": 100, "reflow": True, "reflow-mode": "sentence-per-line"}
    assert markdown_table(project, "MD024") == {"siblings-only": True}
    assert markdown_table(project, "MD076") == {"style": "tight"}


def test_no_markdown_answer_renders_the_templates_rules_alone(template: Path, tmp_path: Path) -> None:
    project = rendered(template, tmp_path / "project", {**BASE_ANSWERS, "languages": ["markdown"]})
    assert markdown_table(project, "global") == {}
    assert markdown_table(project, "MD013") == {"line-length": 0, "reflow": True, "reflow-mode": "sentence-per-line"}
    assert markdown_table(project, "MD024") == {"siblings-only": True}
    assert markdown_table(project, "MD076") == {"style": "tight"}


def test_the_sentence_rule_is_on_by_default_and_a_project_can_turn_it_off(template: Path, tmp_path: Path) -> None:
    off: Answers = {**BASE_ANSWERS, "languages": ["markdown"], "markdown_rules": {"MD013": False}}
    assert markdown_table(rendered(template, tmp_path / "off", off), "global")["disable"] == ["MD013"]


def test_a_markdown_project_ignores_the_cache_of_its_linter(template: Path, tmp_path: Path) -> None:
    project = rendered(template, tmp_path / "project", {**BASE_ANSWERS, "languages": ["markdown"]})
    assert ".rumdl_cache/" in (project / ".gitignore").read_text().splitlines()


def test_a_python_project_ignores_the_caches_of_its_tools(template: Path, tmp_path: Path) -> None:
    project = rendered(template, tmp_path / "project", {**BASE_ANSWERS, "languages": ["python"]})
    ignored = (project / ".gitignore").read_text().splitlines()
    assert {".pytest_cache/", ".ruff_cache/", "*.py[cod]"} <= set(ignored)


def test_every_project_ignores_the_temporary_folder_of_its_root(template: Path, tmp_path: Path) -> None:
    project = rendered(template, tmp_path / "project", {**BASE_ANSWERS, "languages": ["markdown"]})
    assert ".tmp/" in (project / ".gitignore").read_text().splitlines()


def test_ci_checks_out_submodules_and_full_history_only_when_asked(template: Path, tmp_path: Path) -> None:
    default = rendered(template, tmp_path / "default", {**BASE_ANSWERS, "languages": ["markdown"]})
    workflow = (default / ".github/workflows/checks.yml").read_text()
    assert "submodules" not in workflow
    assert "fetch-depth" not in workflow
    asked: Answers = {**BASE_ANSWERS, "languages": ["markdown"], "ci_submodules": True, "ci_full_history": True}
    github = rendered(template, tmp_path / "github", asked)
    workflow = (github / ".github/workflows/checks.yml").read_text()
    assert "submodules: true" in workflow
    assert "fetch-depth: 0" in workflow
    gitlab = rendered(template, tmp_path / "gitlab", {**asked, "forge": "gitlab"})
    pipeline = (gitlab / ".gitlab-ci.yml").read_text()
    assert "GIT_SUBMODULE_STRATEGY: recursive" in pipeline
    assert 'GIT_DEPTH: "0"' in pipeline


def test_a_project_without_a_pytest_suite_gets_a_justfile_without_pytest(template: Path, tmp_path: Path) -> None:
    answers: Answers = {**BASE_ANSWERS, "languages": ["python"], "python_tests": False}
    recipes = (rendered(template, tmp_path / "project", answers) / "justfile").read_text()
    assert "pytest" not in recipes
    assert "ty check" in recipes


def test_a_project_hooks_into_the_gate_from_a_file_the_template_never_writes(template: Path, tmp_path: Path) -> None:
    project = rendered(template, tmp_path / "project", {**BASE_ANSWERS, "languages": ["markdown"]})
    (project / "README.md").write_text("# Example\n\nA project.\n")
    assert "project.just" not in files_under(project)
    plain = run(["just", "lint"], cwd=project)
    assert plain.returncode == 0, output(plain)
    (project / "project.just").write_text("project-lint:\n    @echo HOOK-RAN-AFTER-LINT\n")
    hooked = run(["just", "lint"], cwd=project)
    assert hooked.returncode == 0, output(hooked)
    assert "HOOK-RAN-AFTER-LINT" in output(hooked)


def test_a_failing_project_hook_fails_the_gate(template: Path, tmp_path: Path) -> None:
    project = rendered(template, tmp_path / "project", {**BASE_ANSWERS, "languages": ["markdown"]})
    (project / "README.md").write_text("# Example\n\nA project.\n")
    (project / "project.just").write_text("project-licensing:\n    @exit 3\n")
    result = run(["just", "licensing"], cwd=project)
    assert result.returncode != 0


FAKE_LIST_REQUESTS: Final = '#!/usr/bin/env bash\necho "list-requests $*"\n'


def fake_meta_project(root: Path, project: Path, name: str, addressed: bool) -> Path:
    """A meta-project whose script only echoes its arguments; `repos.toml` maps `name` to `project`."""
    meta = root / "meta-project"
    (meta / "scripts").mkdir(parents=True)
    script = meta / "scripts" / "list-requests.sh"
    script.write_text(FAKE_LIST_REQUESTS)
    script.chmod(0o755)
    (meta / "repos.toml").write_text(
        f'[[repo]]\nname = "other"\npath = "../elsewhere"\n\n[[repo]]\nname = "{name}"\npath = "{project}"\n'
    )
    if addressed:
        (meta / "requests" / name).mkdir(parents=True)
    return meta


def requests_project(template: Path, tmp_path: Path) -> Path:
    return rendered(template, tmp_path / "project", {**BASE_ANSWERS, "languages": ["markdown"]})


def test_the_requests_recipe_shows_both_views_under_the_name_repos_toml_gives_the_project(
    template: Path, tmp_path: Path
) -> None:
    project = requests_project(template, tmp_path)
    meta = fake_meta_project(tmp_path, project, "a-name-unlike-the-directory", addressed=True)
    result = run(["just", "requests"], cwd=project, env={**os.environ, "META_PROJECT": str(meta)})
    assert result.returncode == 0, output(result)
    assert "list-requests a-name-unlike-the-directory\n" in result.stdout
    assert "list-requests --from a-name-unlike-the-directory\n" in result.stdout


def test_the_requests_recipe_finds_a_sibling_meta_project_without_being_told(template: Path, tmp_path: Path) -> None:
    project = requests_project(template, tmp_path)
    fake_meta_project(tmp_path, project, "sibling-found", addressed=True)
    environment = {key: value for key, value in os.environ.items() if key != "META_PROJECT"}
    result = run(["just", "requests"], cwd=project, env=environment)
    assert result.returncode == 0, output(result)
    assert "list-requests --from sibling-found" in result.stdout


def test_a_project_nothing_was_addressed_to_still_shows_its_consumer_view(template: Path, tmp_path: Path) -> None:
    project = requests_project(template, tmp_path)
    meta = fake_meta_project(tmp_path, project, "never-addressed", addressed=False)
    result = run(["just", "requests"], cwd=project, env={**os.environ, "META_PROJECT": str(meta)})
    assert result.returncode == 0, output(result)
    assert "no request was ever addressed to never-addressed" in result.stdout
    assert "list-requests --from never-addressed" in result.stdout


def test_the_requests_recipe_fails_loud_without_meta_project(template: Path, tmp_path: Path) -> None:
    project = requests_project(template, tmp_path)
    result = run(["just", "requests"], cwd=project, env={**os.environ, "META_PROJECT": str(tmp_path / "absent")})
    assert result.returncode != 0
    assert "meta-project not found" in output(result)


def test_the_requests_recipe_fails_loud_for_a_project_repos_toml_does_not_list(template: Path, tmp_path: Path) -> None:
    project = requests_project(template, tmp_path)
    meta = fake_meta_project(tmp_path, tmp_path / "somewhere-else", "unrelated", addressed=True)
    result = run(["just", "requests"], cwd=project, env={**os.environ, "META_PROJECT": str(meta)})
    assert result.returncode != 0
    assert "is not in" in output(result)


def test_a_session_start_hook_runs_the_requests_recipe(template: Path, tmp_path: Path) -> None:
    project = requests_project(template, tmp_path)
    settings = load_jsonc(project / ".claude" / "settings.json")
    assert is_mapping(settings)
    hooks = settings["hooks"]
    assert is_mapping(hooks)
    entries = hooks["SessionStart"]
    assert is_list(entries)
    assert "just requests" in json.dumps(entries)


def test_a_project_owns_claude_settings_from_the_first_copy(template: Path, tmp_path: Path) -> None:
    project = tmp_path / "project"
    (project / ".claude").mkdir(parents=True)
    (project / ".claude" / "settings.json").write_text('{"model": "mine"}\n')
    rendered(template, project, {**BASE_ANSWERS, "languages": ["markdown"]})
    assert (project / ".claude" / "settings.json").read_text() == '{"model": "mine"}\n'


@pytest.mark.parametrize("missing", ["project_name", "copyright_holder", "tools_flake"])
def test_a_required_answer_without_default_fails_the_copy(template: Path, tmp_path: Path, missing: str) -> None:
    answers = {key: value for key, value in BASE_ANSWERS.items() if key != missing}
    result = render(template, tmp_path / "project", answers)
    assert result.returncode != 0
    assert not (tmp_path / "project" / "justfile").exists()


def test_a_relative_template_source_fails_the_copy(template: Path, tmp_path: Path) -> None:
    """`_src_path: .` in .copier-answers.yml is a source `copier update` cannot find again."""
    data_file = tmp_path / "answers.yml"
    data_file.write_text(json.dumps(BASE_ANSWERS))
    result = run(
        ["copier", "copy", "--defaults", "--quiet", "--data-file", str(data_file), ".", str(tmp_path / "project")],
        cwd=template,
    )
    assert result.returncode != 0
    assert "git URL or an absolute path" in output(result)
    assert not (tmp_path / "project" / "justfile").exists()


def test_justfile_refuses_to_run_outside_the_devshell(template: Path, tmp_path: Path) -> None:
    project = rendered(template, tmp_path / "project", {**BASE_ANSWERS, "languages": ["markdown"]})
    environment = {key: value for key, value in os.environ.items() if key != "TOOLS_DEVSHELL"}
    result = run(["just", "check"], cwd=project, env=environment)
    assert result.returncode != 0
    assert "nix develop" in output(result)


def test_this_repository_uses_the_configuration_it_distributes(template: Path, tmp_path: Path) -> None:
    project = tmp_path / "project"
    result = render_from_file(template, project, REPO_ANSWERS_FILE)
    assert result.returncode == 0, output(result)
    differing = [name for name in MIRRORED_FILES if (project / name).read_text() != (ROOT / name).read_text()]
    assert differing == [], "re-render them from the template: README, section 'Changing the template'"


GIT_IDENTITY: Final = {
    "GIT_AUTHOR_NAME": "test",
    "GIT_AUTHOR_EMAIL": "test@example.invalid",
    "GIT_COMMITTER_NAME": "test",
    "GIT_COMMITTER_EMAIL": "test@example.invalid",
}


def git_commit_all(repository: Path, *tag: str) -> None:
    environment = {**os.environ, **GIT_IDENTITY}
    commands = [["git", "init", "--quiet"], ["git", "add", "--all"], ["git", "commit", "--quiet", "-m", "change"]]
    for command in commands + ([["git", "tag", *tag]] if tag else []):
        result = run(command, cwd=repository, env=environment)
        assert result.returncode == 0, output(result)


def test_update_merges_a_new_template_version_into_local_edits(template: Path, tmp_path: Path) -> None:
    source = tmp_path / "template-repository"
    shutil.copytree(template, source)
    git_commit_all(source, "v0.1.0")
    answers: Answers = {
        **BASE_ANSWERS,
        "languages": ["python", "markdown"],
        "python_skeleton": True,
        "python_exclude": ["legacy"],
        "markdown_rules": {"MD033": False},
    }
    project = rendered(source, tmp_path / "project", answers)
    pyproject = (project / "pyproject.toml").read_text()
    # The project edits a template-owned file, and deletes a skeleton file it owns.
    with (project / ".gitignore").open("a") as gitignore:
        gitignore.write("local-cache/\n")
    (project / "tests/test_import.py").unlink()
    git_commit_all(project)

    # The template changes a configuration file, and the skeleton files a project owns.
    ruff = source / "template/{% if use_python %}ruff.toml{% endif %}.jinja"
    ruff.write_text(ruff.read_text().replace("line-length = 120", "line-length = 100"))
    for skeleton in (
        "template/{% if use_python and python_skeleton %}pyproject.toml{% endif %}.jinja",
        "template/{% if use_python and python_skeleton %}tests{% endif %}/test_import.py.jinja",
    ):
        with (source / skeleton).open("a") as file:
            file.write("# changed in v0.2.0\n")
    git_commit_all(source, "v0.2.0")

    result = run(["copier", "update", "--defaults", "--quiet"], cwd=project, env={**os.environ, **GIT_IDENTITY})
    assert result.returncode == 0, output(result)
    assert "line-length = 100" in (project / "ruff.toml").read_text()
    assert "local-cache/" in (project / ".gitignore").read_text()
    assert 'extend-exclude = ["legacy"]' in (project / "ruff.toml").read_text()
    assert markdown_table(project, "global")["disable"] == ["MD033"]
    assert not (project / "tests/test_import.py").exists()
    assert (project / "pyproject.toml").read_text() == pyproject
    assert "_commit: v0.2.0" in (project / ".copier-answers.yml").read_text()


def test_mkdevshell_refuses_an_unknown_language(tools_flake: str, tmp_path: Path) -> None:
    expression = (
        f'(builtins.getFlake "{tools_flake}").lib.mkDevShell'
        ' { system = builtins.currentSystem; languages = [ "cobol" ]; }'
    )
    result = run(["nix", "eval", "--impure", "--raw", "--expr", f"({expression}).drvPath"], cwd=tmp_path)
    assert result.returncode != 0
    assert "unknown language(s): cobol" in output(result)


def test_the_linux_devshell_carries_what_nix_ld_needs_to_run_a_wheels_binary(tools_flake: str, tmp_path: Path) -> None:
    """Evaluated, not built: no Linux builder is needed to read the shell's environment."""
    expression = (
        f'(builtins.getFlake "{tools_flake}").lib.mkDevShell {{ system = "x86_64-linux"; languages = [ "python" ]; }}'
    )
    for name, expected in {
        "NIX_LD": "ld-linux-x86-64.so.2",
        "NIX_LD_LIBRARY_PATH": "-gcc-",
        "TOOLS_NIX_LD": "/libexec/nix-ld",
    }.items():
        result = run(["nix", "eval", "--impure", "--raw", "--expr", f"({expression}).{name}"], cwd=tmp_path)
        assert result.returncode == 0, output(result)
        assert expected in result.stdout, f"{name}: {result.stdout}"
    # Not on macOS, where nix-ld does not exist.
    darwin = expression.replace("x86_64-linux", "x86_64-darwin")
    result = run(["nix", "eval", "--impure", "--expr", f"({darwin}) ? NIX_LD"], cwd=tmp_path)
    assert result.stdout.strip() == "false", output(result)


def test_mkdevshell_merges_a_projects_environment_under_its_own_guard(tools_flake: str, tmp_path: Path) -> None:
    """`env` adds to the languages' variables; none of it can switch off the justfile's devShell check."""
    expression = (
        f'(builtins.getFlake "{tools_flake}").lib.mkDevShell {{ system = "x86_64-linux"; languages = [ "python" ];'
        ' env = { FONTCONFIG_FILE = "/fonts.conf"; TOOLS_DEVSHELL = "0"; UV_PYTHON_DOWNLOADS = "automatic"; }; }'
    )
    for name, expected in {
        "FONTCONFIG_FILE": "/fonts.conf",
        "TOOLS_DEVSHELL": "1",
        "UV_PYTHON_DOWNLOADS": "automatic",
        "NIX_LD": "ld-linux-x86-64.so.2",
    }.items():
        result = run(["nix", "eval", "--impure", "--raw", "--expr", f"({expression}).{name}"], cwd=tmp_path)
        assert result.returncode == 0, output(result)
        assert expected in result.stdout, f"{name}: {result.stdout}"


def test_lib_exports_the_nixpkgs_a_shell_is_built_from(tools_flake: str, tmp_path: Path) -> None:
    """A project's `packages` and `env` come from the pin of its shell: Intel Macs on 26.05, the rest on 26.11."""
    lib = f'(builtins.getFlake "{tools_flake}").lib'
    for system, release in {"x86_64-darwin": "26.05", "aarch64-darwin": "26.11"}.items():
        expression = f'({lib}.pkgsFor "{system}").lib.trivial.release'
        result = run(["nix", "eval", "--impure", "--raw", "--expr", expression], cwd=tmp_path)
        assert result.returncode == 0, output(result)
        assert result.stdout.startswith(release), f"{system}: {result.stdout}"


def test_a_project_owns_project_nix_from_the_first_copy(template: Path, tmp_path: Path) -> None:
    """The devShell's extension point: the template renders it once, a project's own never gives way."""
    fresh = rendered(template, tmp_path / "fresh", BASE_ANSWERS)
    assert "packages" in (fresh / "project.nix").read_text()
    mine = tmp_path / "mine"
    mine.mkdir()
    (mine / "project.nix").write_text("# mine\n")
    rendered(template, mine, BASE_ANSWERS)
    assert (mine / "project.nix").read_text() == "# mine\n"


def test_the_rendered_flake_hands_project_nix_packages_and_env_to_the_devshell(template: Path, tmp_path: Path) -> None:
    flake = (rendered(template, tmp_path / "project", BASE_ANSWERS) / "flake.nix").read_text()
    assert "import ./project.nix" in flake
    assert "tools.lib.pkgsFor system" in flake
    assert "inherit (project) packages env;" in flake


def test_mkdevshell_no_longer_takes_a_quarto_argument(tools_flake: str, tmp_path: Path) -> None:
    """What only one project needs is that project's `project.nix`, not an argument here."""
    expression = (
        f'(builtins.getFlake "{tools_flake}").lib.mkDevShell'
        ' { system = "x86_64-linux"; languages = [ "markdown" ]; quarto = true; }'
    )
    result = run(["nix", "eval", "--impure", "--expr", expression], cwd=tmp_path)
    assert result.returncode != 0
    assert "quarto" in output(result)


@pytest.mark.integration
def test_project_nix_adds_packages_and_variables_to_the_devshell(
    template: Path, tools_flake: str, tmp_path: Path
) -> None:
    answers: Answers = {**BASE_ANSWERS, "languages": ["markdown"], "tools_flake": tools_flake}
    project = rendered(template, tmp_path / "project", answers)
    (project / "project.nix").write_text(
        "{ pkgs, system }:\n{\n  packages = [ pkgs.hello ];\n  env = { PROJECT_VARIABLE = system; };\n}\n"
    )
    committed(project)
    result = in_project_shell(project, "sh", "-c", 'hello --version | head -1; echo "$PROJECT_VARIABLE"')
    assert result.returncode == 0, output(result)
    assert "hello" in result.stdout
    assert "-" in result.stdout.splitlines()[-1]  # the system, e.g. x86_64-linux


@pytest.mark.integration
def test_the_devshell_python_is_3_14(tools_flake: str, tmp_path: Path) -> None:
    """Local development runs the newest Python; the oldest supported one (`python_min`) is for the runners."""
    expression = (
        f'(builtins.getFlake "{tools_flake}").lib.mkDevShell'
        ' { system = builtins.currentSystem; languages = [ "python" ]; }'
    )
    result = run(["nix", "eval", "--impure", "--raw", "--expr", f"({expression}).UV_PYTHON"], cwd=tmp_path)
    assert result.returncode == 0, output(result)
    assert "-python3-3.14." in result.stdout


# --- integration: a rendered project's own gate, in its own devShell ---------------------------


def in_project_shell(
    project: Path, *command: str, extra_environment: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    # This repository's own .venv, active under `uv run`, is not the project's.
    environment = {key: value for key, value in os.environ.items() if key != "VIRTUAL_ENV"}
    environment.update(extra_environment or {})
    return run(["nix", "develop", str(project), "--command", *command], cwd=project, env=environment)


def committed(project: Path) -> None:
    """Nix sees only the files git tracks, so the project is staged before each evaluation."""
    for command in (["git", "init", "--quiet"], ["git", "add", "--all"]):
        result = run(command, cwd=project)
        assert result.returncode == 0, output(result)


def locked_tool_constraints() -> str:
    """The versions of the Python tools in this repository's uv.lock, as a uv constraints file.

    A rendered project resolves its tools when `just setup` runs, and ty, ruff and basedpyright move
    weekly: tests that read their diagnostics would break on a release nobody chose. Constraining the
    resolution to this repository's lock makes a tool bump a deliberate act (`uv lock --upgrade-package`,
    then the tests) instead of a surprise.
    """
    lock = tomllib.loads((ROOT / "uv.lock").read_text())
    packages = lock.get("package")
    assert is_list(packages)
    versions: dict[str, str] = {}
    for package in packages:
        assert is_mapping(package)
        name, version = package.get("name"), package.get("version")
        if name in PYTHON_TOOLS and isinstance(version, str):
            versions[str(name)] = version
    assert set(versions) == PYTHON_TOOLS, versions
    return "".join(f"{name}=={version}\n" for name, version in sorted(versions.items()))


def test_the_tool_constraints_pin_every_python_tool_to_the_locked_version() -> None:
    constraints = locked_tool_constraints().splitlines()
    assert [line.split("==")[0] for line in constraints] == sorted(PYTHON_TOOLS)
    assert all(line.split("==")[1][0].isdigit() for line in constraints)


@pytest.fixture(scope="module")
def python_project(template: Path, tools_flake: str, tmp_path_factory: pytest.TempPathFactory) -> Path:
    answers: Answers = {**BASE_ANSWERS, "languages": ["python", "markdown"], "tools_flake": tools_flake}
    project = rendered(template, tmp_path_factory.mktemp("integration") / "project", answers)
    committed(project)
    constraints = project.parent / "tool-constraints.txt"  # outside the project: git must not track it
    constraints.write_text(locked_tool_constraints())
    setup = in_project_shell(project, "just", "setup", extra_environment={"UV_CONSTRAINT": str(constraints)})
    assert setup.returncode == 0, output(setup)
    committed(project)
    return project


@pytest.mark.integration
def test_rendered_flake_is_nixfmt_formatted(python_project: Path) -> None:
    result = run(["nixfmt", "--check", "flake.nix", "project.nix"], cwd=python_project)
    assert result.returncode == 0, output(result)


@pytest.mark.integration
def test_rendered_project_locks_the_tool_versions_this_repository_locks(python_project: Path) -> None:
    lock = tomllib.loads((python_project / "uv.lock").read_text())
    packages = lock.get("package")
    assert is_list(packages)
    locked = {
        f"{package.get('name')}=={package.get('version')}"
        for package in packages
        if is_mapping(package) and package.get("name") in PYTHON_TOOLS
    }
    assert locked == set(locked_tool_constraints().split())


@pytest.mark.integration
def test_rendered_python_project_passes_its_own_gate(python_project: Path) -> None:
    result = in_project_shell(python_project, "just", "check")
    assert result.returncode == 0, output(result)


@pytest.fixture
def planted(python_project: Path, request: pytest.FixtureRequest) -> Iterator[Path]:
    relative, content = request.param  # pyright: ignore[reportAny] -- indirect parameter, unpacked as typed below
    assert isinstance(relative, str)
    assert isinstance(content, str)
    path = python_project / relative
    path.write_text(content)
    committed(python_project)
    yield python_project
    path.unlink()
    committed(python_project)


@pytest.mark.integration
@pytest.mark.parametrize(
    ("planted", "diagnostic"),
    [
        pytest.param(("src/example_project/bad.py", "x=1\n"), "would be reformatted", id="unformatted python"),
        pytest.param(("src/example_project/bad.py", "import os\n"), "F401", id="lint error"),
        pytest.param(
            ("src/example_project/bad.py", "def double(x):\n    return x * 2\n"),
            # ruff's ANN rules, which keep this check once basedpyright goes; lint runs before typecheck.
            "ANN001",
            id="unannotated function, ruff",
        ),
        # Both checkers run even when the first fails, so each one is shown to catch it.
        pytest.param(
            ("src/example_project/bad.py", 'def wrong() -> int:\n    return "s"\n'),
            "reportReturnType",
            id="ill-typed return, basedpyright",
        ),
        pytest.param(
            ("src/example_project/bad.py", 'def wrong() -> int:\n    return "s"\n'),
            # The message, not the rule name: ty renamed `invalid-return-type` to `invalid-explicit-return`,
            # so the name changes with the locked version while the message has not.
            "Return type does not match returned value",
            id="ill-typed return, ty",
        ),
        pytest.param(
            ("src/example_project/bad.py", "from typing import Any\n\n\ndef f(v: Any) -> None:\n    pass\n"),
            "ANN401",
            id="explicit Any, ruff",
        ),
        pytest.param(
            ("tests/test_bad.py", "def test_fails() -> None:\n    assert sum([1, 1]) == 3\n"),
            "1 failed",
            id="failing test",
        ),
        pytest.param(("notes.md", "#No space\n"), "MD018", id="markdown defect"),
        pytest.param(("notes.txt", "SPDX-License-Identifier: MIT\n"), "MIT", id="licence text missing"),
    ],
    indirect=["planted"],
)
def test_rendered_gate_fails_on_a_planted_defect(planted: Path, diagnostic: str) -> None:
    result = in_project_shell(planted, "just", "check")
    assert result.returncode != 0
    assert diagnostic in output(result)


@pytest.mark.integration
def test_rendered_markdown_project_passes_its_own_gate(template: Path, tools_flake: str, tmp_path: Path) -> None:
    answers: Answers = {**BASE_ANSWERS, "languages": ["markdown"], "tools_flake": tools_flake}
    project = rendered(template, tmp_path / "project", answers)
    (project / "README.md").write_text("# Example\n\nA project with no Python.\n")
    committed(project)
    for recipe in ("setup", "check"):
        result = in_project_shell(project, "just", recipe)
        assert result.returncode == 0, output(result)

<!--
SPDX-FileCopyrightText: 2026 Benjamin Claverie

SPDX-License-Identifier: GPL-3.0-or-later
-->

# Changelog

What a project must know before it runs `copier update` to a tag, and `nix flake update tools`.
The rules that decide the version number are in the README, section "Versioning".
Each release has the sections that apply, in this order:

- **Breaking**: a project that used only the documented surface can fail or change behaviour without having edited anything; each entry says what to do.
  Every question that disappears or cannot be defaulted is listed here, by name in backticks, before the tag (a test checks it).
- **Added**: what a project can now use, and that it can ignore.
- **Changed**: behaviour that moves without breaking the contract.
- **Tools**: tool versions, which a project takes with `nix flake update tools`, not with a tag.

## Unreleased

### Changed

- Versioning rules and this change log: README "Versioning", `CHANGELOG.md`, `tests/test_versioning.py`.
  Tags stay plain `vMAJOR.MINOR.PATCH`.
  While the major version is 0, a MINOR release may be breaking and says so under **Breaking**.

### Tools

- nixpkgs follows 26.11 on Linux and Apple Silicon; `x86_64-darwin` stays on 26.05, the last release that supports it.
  The tools a project's CI runs on `x86_64-linux` can therefore be newer than the ones an Intel Mac runs: a gate that passes on one can fail on the other.
  The 26.11 devShell is checked in this repository's CI; the `aarch64` systems are not.

## [0.3.0] - 2026-12-01

### Added

- Answers that let a project extend the template instead of editing it: `python_tests`, `python_exclude`, `markdown_exclude`, `markdown_rules`, `markdown_custom_rules`, `ci_submodules`, `ci_full_history`.
  All have defaults that keep the previous rendering.
- `project.just`, a file the template never writes: `just` imports it, and runs `project-<step>` after each step of the gate when it defines one.

### Changed

- `REUSE.toml` belongs to the project from the first copy: an update no longer rewrites it.
  A project that kept the template's version keeps it unchanged.
- `.pytest_cache` and `.ruff_cache` are ignored.

### Tools

- markdownlint-cli2 0.23.2 (nixpkgs 26.05 ships 0.21.0): the release the VS Code extension bundles.
  Rules new since 0.21 can flag files that passed before.

## [0.2.0] - 2026-11-30

### Breaking

- The devShell's Python is 3.14 (it was nixpkgs' default `python3`, 3.13).
  The project must resolve and pass its tests on 3.14; `.python-version` is overridden by the devShell.

### Added

- `forge` (`github` or `gitlab`) decides the CI file rendered: `.gitlab-ci.yml` for GitLab.
  The default, `github`, keeps the previous rendering.
- `ci` (default `true`): a project whose tests cannot run on a runner answers `false` and gets no CI file.
- A source guard on the first question: a template source that `copier update` could not find again (a relative path) is refused.

### Changed

- `.DS_Store` is ignored.
- `.vscode/extensions.json` is rendered only for a GitHub project.

## [0.1.0] - 2026-11-29

First release: Python and Markdown, one devShell, and the configuration of ruff, basedpyright, ty, pytest, markdownlint-cli2 and REUSE.

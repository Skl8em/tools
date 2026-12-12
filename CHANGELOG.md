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

## [0.11.1] - 2026-12-12

### Changed

- `.tmp/` is ignored, for a project's temporary files at its root.
  A project that already ignores it gets a merge conflict on that line at worst; keep one.

## [0.11.0] - 2026-12-08

### Added

- `just requests` lists what waits for the project in the owner's meta-project, as provider and as consumer, and `.claude/settings.json` runs it when a Claude Code session starts.
  It needs meta-project (`$META_PROJECT`, else `../meta-project`) and fails when it is missing or does not list the project; a project that never uses it can ignore it, and `just check` and CI do not run it.
  `.claude/settings.json` is the project's from the first copy: a project that already has one adds the `SessionStart` hook (`just requests`) by hand.

## [0.10.0] - 2026-12-07

### Breaking

- The `quarto` answer is removed (0.9.0 added it), and `mkDevShell` no longer takes a `quarto` argument: what one project needs is that project's own.
  A project that answered *yes* has `quarto = true;` in its `flake.nix`, which now fails to evaluate: after `copier update`, delete the line and move Quarto into `project.nix` (below), then `git add project.nix`.
  `QUARTO_PYTHON` was never the template's and stays as it is.

  ```nix
  { pkgs, system }:
  let
    # Quarto 1.9 needs pandoc >= 3.8; nixpkgs 26.05 (the pin of x86_64-darwin) ships 3.7.
    pandoc =
      if system == "x86_64-darwin" then
        pkgs.stdenvNoCC.mkDerivation rec {
          pname = "pandoc";
          version = "3.8.3";
          src = pkgs.fetchurl {
            url = "https://github.com/jgm/pandoc/releases/download/${version}/pandoc-${version}-x86_64-macOS.zip";
            hash = "sha256-ki41wCENfKIO6TJ4ETYdbX8O8K3aCJ4OdMs3VsPXE/k=";
          };
          nativeBuildInputs = [ pkgs.unzip ];
          sourceRoot = ".";
          dontFixup = true;
          installPhase = ''
            install -Dm755 pandoc-${version}-x86_64/bin/pandoc $out/bin/pandoc
          '';
        }
      else
        pkgs.pandoc;
  in
  {
    packages = [
      pkgs.quarto
      pandoc
    ];
    env.QUARTO_PANDOC = "${pandoc}/bin/pandoc";
  }
  ```

  nixpkgs 26.05's pandoc (3.7) cannot run Quarto 1.9, which writes a `syntax-highlighting` option that pandoc only has from 3.8 [to verify in pandoc's changelog]; the snippet takes pandoc 3.8.3's release binary on `x86_64-darwin` and the pin's pandoc elsewhere, as 0.9.0 did.
  Built on `x86_64-darwin` with this repository's pin; the render itself was last run by the 0.9.0 test, which is removed with the answer.

### Added

- `project.nix`, rendered once at the first copy and never touched by an update: `{ pkgs, system }: { packages = [ ... ]; env = { ... }; }`, the devShell's extension point.
  `pkgs` is `tools.lib.pkgsFor system`.
  The rendered `flake.nix` passes both to `mkDevShell`.
  A project without it gets the empty stub at its next `copier update`; `git add` it, since nix sees only tracked files.

## [0.9.0] - 2026-12-07

### Added

- The `quarto` answer (boolean, default `false`): the project's devShell gets `quarto` and a pandoc it accepts, exported as `QUARTO_PANDOC`.
  `mkDevShell` takes the same `quarto` argument, so a project that wrote `packages = [ pkgs.quarto ]` by hand sets `quarto = true` and drops that line.
  nixpkgs 26.05's pandoc (3.7) cannot run Quarto 1.9, which writes a `syntax-highlighting` option that pandoc only has from 3.8 [to verify in pandoc's changelog]; on `x86_64-darwin`, which stays on 26.05, the shell takes pandoc 3.8.3's release binary instead, the other systems 26.11's pandoc.
  The project still sets `QUARTO_PYTHON` itself, to its own `.venv`.

## [0.8.1] - 2026-12-04

### Changed

- ty 1.1.0 (was 0.0.95), and the template's `just setup` asks for `ty>=1.1.0`: it had resolved 1.1.0 against `>=0.0.95` already, and 1.1.0 is what this repository now tests.
  It still misses an implicit `Any` carried through a variable into an argument, so basedpyright stays.
  A project that has `ty<1.1` locked takes it with `uv lock --upgrade-package ty`; its `all = "error"` may then raise findings it did not have, such as `truthiness-test-of-none-union`.

## [0.8.0] - 2026-12-04

### Added

- `mkDevShell` takes `env`, a set of environment variables added to the languages' own (a project's wins over theirs, except `TOOLS_DEVSHELL`, which stays `1`).
  `lib.pkgsFor system` exports the nixpkgs a system's shell is built from, so a project's `packages` and `env` come from the same pin; a project that copied `nixpkgsFor` from this flake can drop the copy.
- The `python_extra_paths` answer, a YAML list (default `[]`): directories the type checkers also resolve imports from, rendered as `extraPaths` in `pyrightconfig.json` and `[environment] extra-paths` in `ty.toml`.
  A project that edited those two files by hand moves the paths into the answer.

## [0.7.1] - 2026-12-04

### Changed

- GitLab CI: the Python tools run on the `nixos/nix` image.
  Their PyPI wheels ask for `/lib64/ld-linux-x86-64.so.2`, which the image lacks, so `uv run ruff` failed with "Failed to spawn: ruff".
  The pipeline now links nix-ld at that path, and the Python devShell sets `NIX_LD`, `NIX_LD_LIBRARY_PATH` and `TOOLS_NIX_LD` on Linux.
  A project takes it with `copier update` and `nix flake update tools`; on NixOS, the same variables let the `nix-ld` module run the wheels' binaries.

## [0.7.0] - 2026-12-03

### Added

- A licence per kind of file: `prose_license` (default CC-BY-SA-4.0) for prose and figures (by extension: Markdown, Quarto, R Markdown, LaTeX, reStructuredText, Typst, AsciiDoc, Org, and common image formats and PDF, with their usual upper-case variants), and `config_license` (default CC0-1.0) for the configuration rendered from the template, beside `license`, now the code's and the default's.
  `REUSE.toml` is rendered only on the first copy, so an existing project's licence map does not change; `copier update` only records the two answers.

## [0.6.0] - 2026-12-02

### Breaking

- MD076 (list item spacing) is on with `style = "tight"`: no blank line between the items of a list.
  A Markdown project that was green can fail `just check` on a list with blank lines between items.
  To go on: run `just fix`, which removes them (it changes how the list renders, from loose to tight, so read the diff), or keep a file as it is in `markdown_exclude`, or set `markdown_rules: {MD076: {style: consistent}}` (or `false`) in `.copier-answers.yml`.
  The reason: the default, `consistent`, gave different verdicts on rumdl 0.3.4 (the Intel Mac's devShell) and 0.3.5 (CI), so one project could be green in one place and red in the other.

## [0.5.0] - 2026-12-02

### Breaking

- The Markdown gate is rumdl, not markdownlint-cli2, and the convention is strict again: one sentence per line, no break inside a sentence.
  A Markdown project that was green can fail `just check`, with findings from rules markdownlint does not have (rumdl adds some) and from the sentence rule, which now also flags a break inside a sentence.
  To go on: run `just fix`, which runs `rumdl check --fix` and joins or splits the lines; read the diff, since the fixer rewrites text.
  A file whose text must not change (a sealed record) goes in `markdown_exclude`.
  The relaxed rule of v0.4.0, `sembr-sentence-end`, is gone; Semantic Line Breaks may return when a tool can check and fix them without false positives.
- `markdown_custom_rules` is removed, since rumdl has no custom rules.
  A project that set it keeps its own rule only by running it outside the template's gate.
- `markdown_rules` now configures rumdl: `false` disables a rule, `true` enables an opt-in one, a mapping sets its options.
  A mapping written for markdownlint (`{MD033: false}`) still works; one that sets options in markdownlint's names does not.
- `.markdownlint-cli2.jsonc` and `markdownlint-rules/` are no longer rendered, and `.rumdl.toml` replaces them.
  `copier update` removes the old files when the project has not edited them.
- The recommended VS Code extension is `rvben.rumdl`, not `DavidAnson.vscode-markdownlint`, and `.vscode/settings.json` sets `rumdl.server.path` to `rumdl`, so the editor fails when the devShell is not on the PATH instead of using a bundled binary.

### Tools

- The devShell has rumdl instead of markdownlint-cli2: 0.3.5 from nixpkgs 26.11, and 0.3.4 built from source on `x86_64-darwin`, where nixpkgs 26.05's rustc cannot build 0.3.5.
  Two versions, until that system moves to a newer release; both give the same result on the sentence fixture.

## [0.4.0] - 2026-12-01

### Breaking

- The gate checks Semantic Line Breaks: a new markdownlint rule, `sembr-sentence-end`, on by default, flags two sentences on one line and a break inside a hyphenated word.
  A Markdown project that was green can now fail `just check`, with one finding per offending line.
  To go on: split the lines (the finding gives the column of the break to make), or turn the rule off with `markdown_rules: {sembr-sentence-end: false}` in `.copier-answers.yml`, or keep your own rule and turn this one off.
  A project that sets `markdown_custom_rules` keeps its rules, which load after the template's.
  Details and the cases that decide: README, "Line breaks".

### Added

- `markdownlint-rules/sembr-sentence-end.cjs`, rendered into every Markdown project and referenced from `.markdownlint-cli2.jsonc`.
  `customRules` is now always written, with the template's rule first.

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

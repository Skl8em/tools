# Plan

Next steps, in the order they unblock each other.
Valid until the first tagged release is in use by a real project; revise it then.

## State at the first commit

- Python and Markdown are supported: template, devShell, and a test suite that renders projects and runs their own gate.
- `just check` passes locally on `x86_64-darwin`.
- Nothing is pushed, no CI run has happened, and there is no tag, so `copier copy` without `--vcs-ref HEAD` has no release to render.

## 1. First CI run

Push to `origin` and watch `.github/workflows/checks.yml` run.
It is the first time the gate runs on `x86_64-linux`, and the integration tests build two devShells from scratch there with no binary cache besides cache.nixos.org.
Expect it to be slow; a run time worth caching is a reason to look at a self-hosted cache before a vendor one.

Done when: the workflow is green on `main`.
Done: green on 2026-10-31 (run 41235110152, 1 min 34 s).
Red once since, on 2026-11-02: ruff formats the Python blocks of Markdown files too, which the type-checking probe in UPSTREAM-DECISIONS was not.

## 2. Tag `v0.1.0`

Only after CI is green, since projects receive the tag, not `main`.
Before it: the history rewrite of [UPSTREAM-DECISIONS](UPSTREAM-DECISIONS.md) D4, since an adopted project records the template version it came from; the audit of 2026-11-29 found nothing to rewrite.
The template changes it asked for (type checking with ty, editor extensions) are in.
Check that `copier copy <tools> .` without `--vcs-ref` renders it.

## 3. Adopt into one real existing project

The template has only ever been rendered into empty directories by the tests.
Adopt it into an existing Python project (`python_skeleton: no`), following the README, and note every step that needed knowledge the README does not give.
Fix the README, or the template, before a second project.

First adoption (GAS, 2026-11-30) found, and the template or README now handles: `.gitignore` and `justfile` replaced at the first copy; a relative `_src_path` recorded; the devShell's Python (3.13) below the project's (3.14); `extensions.json` kept in a private project.
GAS is a GitLab project whose only test needs data that must not reach a runner, so it cannot exercise CI; the `ci` question (answer *no*) is the template's answer to that.

Second adoption (docsys and documentality, GitHub, 2026-12-01; branch `adopt-tools` on each remote) found, and the template now handles as extension points rather than edits: `REUSE.toml` replaced (now the project's from the first copy); one exclusion list for every Python tool (`python_exclude`); markdownlint ignores, rules and custom rules (`markdown_exclude`, `markdown_rules`, `markdown_custom_rules`); submodules and full history in CI (`ci_submodules`, `ci_full_history`); a project without a pytest suite (`python_tests`); a project's own gate steps (`project.just`, `project-<step>` hooks); `.pytest_cache` and `.ruff_cache` ignored; markdownlint-cli2 pinned to the editor extension's release.
Both gates pass locally.
A `copier update` to a later template merges cleanly, tested against a scratch clone of this repository.
`ty` reports what the project's own gate did not (12 findings in docsys, fixed in its branch): a project adopting the template should expect it.

Subplan of 2026-12-01, steps 1 to 9 done (v0.3.0 tagged; the scratch clones `docsys-adopt` and `documentality` live in the session scratchpad):

1. Both `adopt-tools` branches pushed as new remote branches.
2. docsys on v0.3.0 with `tools_flake: github:Skl8em/tools`, `just check` green, pushed (ca0b627); CI green (run 46608497055).
3. documentality likewise (c41ed0f).
4. docsys CI green.
5. documentality's `docsys` submodule at ca0b627.
   Moving it changed docsys's dev dependencies, so `uv.lock` needed `uv lock` before `just check` passed again: expect that whenever the submodule moves.
   Pushed (04a3c68).
6. documentality CI green (run 46608848669).
7. `adopt-tools` merged into `ph14-adoption` in both real checkouts and pushed (docsys df61634, documentality 178b670); CI green on both (runs 46616127316, 46616137744).
8. Sentence-per-line rule checked in the editor on a documentality file: still flags (user, 2026-12-01).
9. No file in `documentation-system` (nor its `docsys` submodule) references documentality commit 092e87b; it is only an ancestor on older branches, and the submodule pointer on `ph14-adoption` is df61634.

Moved to item 4: the `copier update` check, which needs a tag later than v0.3.0 (both projects are at v0.3.0).

Done: both projects' `just check` passes locally and in their CI (2026-12-01).
The last condition, a `copier update` to a later tag merging cleanly, moved to item 4.

## 4. Decide the `x86_64-darwin` horizon

nixpkgs 26.11 is due at the end of November 2026 and drops `x86_64-darwin`, the architecture of the machine this was developed on.
Decided 2026-12-01 (owner): `x86_64-darwin` alone keeps a `nixos-26.05` input; every other system follows `nixos-26.11` (input `nixpkgs-current`; `nixpkgs` itself must stay on 26.05, or `nix develop` breaks on the Intel Mac).
It is a bridge: the owner's direction ([UPSTREAM-DECISIONS](UPSTREAM-DECISIONS.md) D5) is to migrate the Intel Mac to NixOS, and `nixpkgs-current` replaces `nixpkgs` when that is done.
Done: `9e02f1a`, CI green on `x86_64-linux` (run 46678268370) and `just check` green on the Intel Mac.
Cost: two toolchains that can drift, and CI never tests the `x86_64-darwin` one, so `just check` on the Intel Mac is its only gate.
nixpkgs supports a release for about seven months [to verify], so 26.05's tools stop receiving fixes around the end of December 2026.

Carried from item 3: done; documentality and docsys are both on v0.6.0 (item 6).

## 5. One source for the Python tool lower bounds

`basedpyright>=1.40`, `pytest>=9.1`, `ruff>=0.17`, `ty>=0.0.95` are written twice: in `template/justfile.jinja` (what `just setup` adds to a project) and in this repository's `pyproject.toml`.

Done: `test_the_python_tool_lower_bounds_are_the_same_here_and_in_the_template` fails when they differ.
Done: the integration tests resolve a rendered project's tools under a constraints file made from this repository's `uv.lock`, so a new ty, ruff or basedpyright release cannot break them unasked.
To take a tool release, run `uv lock --upgrade-package <tool>` here, then `just check`; fix what the tests report, then commit the lock.

## 6. rumdl as the Markdown engine, with the strict convention

Decided 2026-12-02 (owner; the proposal, section "Decision"): the convention is one sentence per line, no break inside a sentence, loosened to SemBr only when tools can check and fix it; the engine is rumdl for speed, run with `--fix`; its false positives are lived with and fixed upstream as a side project ([plan](docs/plans/rumdl-upstream.md), not started).
Evaluation and numbers: the proposal; speed by `docs/proposals/bench/bench.sh` (rumdl 0.07 s, markdownlint-cli2 1.7 s on 164 files).
State: released as v0.5.0 and v0.6.0 (2026-12-02): rumdl is the Markdown gate, the convention is strict, and MD076 is tight.
The pin is two versions (rumdl 0.3.4 built from source on `x86_64-darwin`, nixpkgs 26.11's 0.3.5 elsewhere), the owner's choice over a hash-pinned binary or one source-built version.

Consequences, in order:

1. Done: the fixture takes the strict verdicts (five cases renamed `flag-*`, one made a single line).
2. Done: one pin per system (above); both versions give 5 of 41 wrong on the fixture, all false positives.
3. Done: the template (devShell, `.rumdl.toml`, justfile, answers, editor settings, `.gitignore`), the README, the tests: `tests/test_sentence_rule.py` runs rumdl, and the five failures are strict expected failures that point at the side plan.
4. Done: v0.5.0 and v0.6.0 (MD076 tight, breaking) are tagged and pushed.
5. Done but not merged: documentality and docsys are on v0.6.0 (branches `adopt-tools-0.5`, CI green); the owner merges them, per documentality's phase 14 handover.
   Documentality's ADR-021 is current again, and its seventeen sealed records are in `markdown_exclude`.
6. Done: the base stack of VS Code extensions has `rvben.rumdl` (doctor and `~/.config`, 2026-12-02); [UPSTREAM-DECISIONS](UPSTREAM-DECISIONS.md) D2 still records the decision.

Open: whether the rumdl extension shows what `just check` shows (not tested: no editor in the session), and a Zed integration (Zed has no Markdown diagnostics).
Side project, not started: [rumdl upstream](docs/plans/rumdl-upstream.md).

## 7. Further languages, when a project needs them

Not before: see [candidates](README.md#candidate-tools-for-the-other-languages).
R and Rust are the likeliest first, given the projects in view.
Each follows the README's recipe: `byLanguage` entry, `copier.yml` choice, template files, rendering and integration tests.

## 8. Semantic line breaks and semantic versioning

Versioning and the first line-break convention done (2026-12-01); the convention was then made strict again on 2026-12-02, and what remains is item 6.
Item 6 (rumdl) and the line-break convention are one question: the linter's sentence rule is what enforces the convention.
First pilot results: [markdown linter proposal](docs/proposals/markdown-linter-summary.md).

- Semantic line breaks ([sembr.org](https://sembr.org/)): done 2026-12-01 (README "Line breaks"), superseded by the strict convention of 2026-12-02 (item 6); what follows describes v0.4.0.
  Enforced: SemBr rules 4 and 9, by `markdownlint-rules/sembr-sentence-end.cjs`, rendered by the template and on by default; MD013 stays off.
  The sentence fixture (`docs/proposals/sentence-fixture`, 41 cases) is the specification, run by `tests/test_sentence_rule.py`; the rule gets all 41 right.
  This repository's Markdown had 8 lines to split, now split.
  Not done: a fixer (insert-only), and the owner's confirmation of the verdicts the proposal still lists as "proposed, to confirm" (among them bracketed asides tolerated on one line); to flip one, rename its case file.
  Released as v0.4.0 (2026-12-01, tag and CI green).
  documentality (`documentation-system`) took it by `copier update` from v0.3.0, which merged cleanly and re-renders to nothing: branch `adopt-tools-0.4`, commit 26568b0, not pushed.
  Its strict rule is dropped; 29 lines in 15 open files were split, and four sealed records (ADR-023, ADR-025, `ulid-identifiers.md`, `phase-10-schema/README.md`) are excluded because a split would break their seals.
  Left to the owner there: its ADR-021 still says "one sentence per line", which the gate no longer enforces; superseding it is that project's decision, recorded as open point 7 of its phase 14 (`phases/rush-to-mvp/phase-14-adoption/open-points.md`).
- Semantic versioning: done 2026-12-01.
  The definition of "breaking", the numbering and the release steps are in README "Versioning"; the format is `CHANGELOG.md`; `tests/test_versioning.py` checks tag form, one change-log section per tag, and that a removed or default-less question is declared breaking.
  The `v0.1.0` tag follows the rules.

## 9. A licence per kind of file

Raised from meta-project (2026-12-03), not started.
The template renders one licence for every file: the `license` answer (default GPL-3.0-or-later) on `path = "**"` in `REUSE.toml`.
documentality (its ADR-043) and meta-project both replaced that by hand with a split by kind: prose CC-BY-SA-4.0, code GPL-3.0-or-later, the configuration rendered from this template CC0-1.0.
Two projects doing the same edit is the cue to decide here whether the template offers the split (for instance a prose licence and a code licence as answers, and a rendered `REUSE.toml` with one annotation per kind), or whether the README says how a project makes it.
`REUSE.toml` is the project's from the first copy (`_skip_if_exists`), so either answer reaches only new projects; existing ones keep their own map.

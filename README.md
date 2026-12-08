# tools

This repository collects the configurations and tools that align the IDEs and development ecosystems of my projects.

## Aim

Languages to support:

- markdown
- python
- R
- rust
- javascript
- quarto
- latex

Tools in use:

- Nix devShell
- just
- uv
- reuse
- ruff
- basedpyright
- ty
- rumdl
- pytest

IDEs to support:

- VS Code
- Zed

Principles:

- Only open-source tools, preferably of the GPL family when two solutions are otherwise similar.
- A strong preference for tools redesigned around a Rust core, especially when speed matters.
- Configurations are stored inside each project, so that editors with their plugins and CI in the cloud produce the same results, errors and recommendations.
- One dedicated file per IDE in each project, holding all the project-relevant configuration of that IDE.

Supported so far: Python and Markdown.
The other languages are added when a real project needs them (see [candidates](#candidate-tools-for-the-other-languages)).

## How it works

Three things must agree for the editor and CI to report the same thing, and this repository provides each one:

1. **Tool versions** come from one place.
   `flake.nix` exports `lib.mkDevShell`, which a project's own `flake.nix` calls with the languages it uses.
   The versions are those of this repository's nixpkgs pin, so `nix flake update tools` in a project is the one way they change.
   A project adds its own tools with `packages` and its own variables with `env` (`TOOLS_DEVSHELL` stays the shell's), and builds them from `tools.lib.pkgsFor system`, the nixpkgs its shell uses, rather than a second pin.
   Python tools (ruff, basedpyright, ty, pytest) are locked in the project's `uv.lock`, in a `.venv` built on the devShell's interpreter, which is Python 3.14 whatever the project's `python_min` (the oldest version it supports: `requires-python` and what the checkers target).
   Development runs on the newest Python; the older ones down to `python_min` are for the runners to test, not for the devShell.
2. **Configuration** lives in the project, rendered from [`template/`](template) by [Copier](https://copier.readthedocs.io), which records the answers in `.copier-answers.yml`.
   `copier update` merges a newer template into the project three ways, keeping the project's own edits.
   The rules live in the tools' own files (`ruff.toml`, `pyrightconfig.json`, `ty.toml`, `.rumdl.toml`); `.vscode/settings.json` and `.zed/settings.json` only point the editors at the `.venv` binaries.
3. **Invocation** is the same everywhere: `just check`, inside the devShell, locally and in CI (`.github/workflows/checks.yml`, or `.gitlab-ci.yml` when the `forge` answer is `gitlab`).
   The justfile refuses to run outside the devShell, where another version of a tool could be on the PATH.

A project gets:

| File | Owned by | Purpose |
| --- | --- | --- |
| `flake.nix` | template | devShell from `tools.lib.mkDevShell` |
| `justfile` | template | `setup`, `check`, `fix` and the steps of `check` |
| `.github/workflows/checks.yml`, or `.gitlab-ci.yml` | template | `nix develop --command just check`; which one follows the `forge` question; none when the `ci` answer is *no* |
| `REUSE.toml` | project, from the first copy | the licence of every file without its own header, by kind: code and anything unnamed under `license` (GPL-3.0-or-later), prose and figures under `prose_license` (CC-BY-SA-4.0), the configuration rendered from the template under `config_license` (CC0-1.0); answer the same licence three times for one throughout. Rendered only when absent, so a project's own licence map is never replaced, and a later answer reaches only new projects |
| `.vscode/settings.json` | template | VS Code runs the `.venv` binaries |
| `.vscode/extensions.json` | template, GitHub projects only | the extensions to recommend to contributors; a GitLab project has none, which means the owner's base stack |
| `.zed/settings.json` | template | Zed runs the same language servers |
| `ruff.toml`, `pyrightconfig.json`, `ty.toml` | template | Python rules (Python projects); the project's exclusions come from one answer |
| `.rumdl.toml` | template | Markdown rules (Markdown projects); the project's exclusions and rules come from its answers |
| `project.nix` | project, from the first copy | what the project's devShell has beyond the template's: `packages` and `env`; the template renders it once and never touches it |
| `project.just` | project | the project's own recipes and the `project-<step>` hooks of the gate; the template never writes it |
| `pyproject.toml`, `src/<package>/`, `tests/test_import.py` | project | skeleton of a new package, rendered once, never updated |

## Using it in a project

`<tools>` stands for this repository's location: a git URL once published, or the absolute path of a local clone (`/Users/me/Documents/Projects/tools`).
Never `.` or a relative path: Copier records the source as typed in `.copier-answers.yml`, and `copier update` reads it back from there, so the copy fails when the source is neither a git URL nor an absolute path.
Copier renders the latest git tag of the template; add `--vcs-ref HEAD` to render the latest commit instead, in which case `_commit` records a describe string such as `v0.1.0-1-g6b21e9b` rather than a tag.

A new project:

```sh
mkdir my-project && cd my-project
nix develop <tools> --command copier copy <tools> .
git init && git add --all          # nix sees only the files git tracks
nix develop --command just setup   # adds the Python tools to uv.lock, fetches the licence texts
nix develop --command just check
```

The `tools_flake` question asks for the flake reference of this repository, e.g. `github:<owner>/tools` or `git+file:///Users/bnc/Documents/Projects/tools`.
The `forge` question decides the CI file: `.github/workflows/checks.yml` for GitHub, `.gitlab-ci.yml` for GitLab.
The `ci` question (default yes) drops the CI file: answer *no* when the gate cannot run on a runner, typically because a test needs data that must not leave your machine, and make it runnable there (a synthetic fixture) before turning CI on.
`just check` stays the gate locally either way, and `forge` still decides `extensions.json`.
A GitLab project's runner fetches the `tools_flake` reference too, so it must be reachable from there (a `git+file:` path is not).

### An existing project

Answer *no* to the Python skeleton question, and answer `python_min` with the project's real floor.
The devShell runs Python 3.14, so the project must resolve and pass its tests on it: `.python-version`, if it has one, is overridden by the devShell.

**The template replaces `.gitignore` and `justfile` wholesale.**
They are template-owned files, and Copier has no earlier render to merge a project's own lines into at the first copy.
`git add --all`, the next step of a new project, would stage the loss: a project whose `.gitignore` kept personal data (`*.pdf`, `*.xlsx`) out of git would commit it.
So, for an existing project, first move its tool exclusions out of `pyproject.toml` and its Markdown linter's ignores and rules out of its own config into the answers of [the next section](#extending-the-template-from-a-project) (the template's files replace those tables), then, in order:

1. Commit or stash everything first, so that `git diff` shows only what the copy changed.
2. Run `copier copy`, and answer *no* when it asks to overwrite a file you want to keep as it is.
3. **Review `.gitignore` before anything else**, then `justfile`, `pyproject.toml` and `.vscode/settings.json`: `git diff` shows what the template replaced.
   Put back the ignore rules, and the recipes (`just` recipes with the same name as the template's, such as `test`, need merging by hand), that were the project's.
4. Only then `git add --all`.

From the first update on, the project's own lines in these files are kept: `copier update` merges three ways.

Move any `[tool.ruff]`, `[tool.basedpyright]` or `[tool.ty]` table out of `pyproject.toml`: `ruff.toml`, `pyrightconfig.json` and `ty.toml` take precedence and those tables would be silently ignored.

### Extending the template from a project

A project never edits what it must keep across `copier update`; it uses one of these, which the template reads back:

| To | Use | Where it lands |
| --- | --- | --- |
| skip paths in every Python tool | the `python_exclude` answer, a YAML list | `extend-exclude` in `ruff.toml`, `exclude` and `ignore` in `pyrightconfig.json`, `[src] exclude` in `ty.toml` |
| resolve imports from more directories (scripts that import each other) | the `python_extra_paths` answer, a YAML list | `extraPaths` in `pyrightconfig.json`, `[environment] extra-paths` in `ty.toml` |
| add a package or a variable to the devShell (Quarto, R, a database client, `QUARTO_PANDOC`) | `project.nix`: `{ pkgs, system }: { packages = [ ... ]; env = { ... }; }` | `pkgs` is `tools.lib.pkgsFor system`, the nixpkgs the toolchain is built from; `packages` and `env` go to `mkDevShell`, the project's variables over the languages' own, except `TOOLS_DEVSHELL` |
| skip Markdown files | the `markdown_exclude` answer, a list of globs | `exclude` in `.rumdl.toml` |
| set or override rumdl rules | the `markdown_rules` answer, a YAML mapping: `false` disables a rule (`{MD033: false}`), `true` enables an opt-in one, a mapping sets options (`{MD013: {line-length: 100}}`) | `disable`, `extend-enable` and the rule's table in `.rumdl.toml`, over the template's own options |
| check out submodules, or the full history, in CI | the `ci_submodules` and `ci_full_history` answers | the checkout step (GitHub), `GIT_SUBMODULE_STRATEGY` and `GIT_DEPTH` (GitLab) |
| run tests that are not a pytest suite | the `python_tests` answer *no*, and a `project-test` recipe | `just test` runs the project's recipe alone |
| add a step to the gate, or its own recipes | `project.just` | after each of `setup`, `fix`, `lint`, `typecheck`, `test` and `licensing`, `just` runs `project-<step>` if the file defines it; a failing hook fails the gate |
| see the requests addressed to the project, and those it filed | `just requests`, run at every Claude Code session start by `.claude/settings.json` | calls `scripts/list-requests.sh` of the owner's meta-project (`$META_PROJECT`, else `../meta-project`) for the project's `name` in its `repos.toml`, found by path; it fails when meta-project is missing or does not list the project, and is not part of `just check`; the project owns `.claude/settings.json` from the first copy, so an existing one needs the hook added by hand |

Change an answer with `copier update --data <name>=<value>` (or by editing `.copier-answers.yml` and running `copier update`), so the next update keeps it.
A file the template owns (`justfile`, `flake.nix`, the CI file) can be edited too, and `copier update` merges around the edit, but an edit that the template could take as an option is better made as an option here.

A project rendered with a wrong source (`_src_path: .`) is repaired by editing `_src_path` and `_commit` in `.copier-answers.yml` to the URL or absolute path and the tag it came from; it is the one hand edit that file accepts.

Later:

```sh
nix develop --command copier update   # newer configuration, merged with local edits
nix develop --command just setup      # when the template raised a tool's lower bound
nix flake update tools                # newer tool versions
```

## Changing the template

```sh
nix develop --command just test-fast   # renders the template, seconds
nix develop --command just check       # everything, including rendering projects and running their own gate
```

Projects receive a release through `copier update` when it is tagged: see [Versioning](#versioning).

This repository uses the configuration it distributes: a test fails when its own `ruff.toml`, `pyrightconfig.json`, `ty.toml`, `.rumdl.toml`, `.gitignore`, `.vscode/`, `.zed/` or CI workflow differ from what the template renders with [`tests/repo-answers.json`](tests/repo-answers.json).
To re-render them after a template change:

```sh
tmp=$(mktemp -d) && cp -r copier.yml template "$tmp/" \
  && copier copy --defaults --quiet --data-file tests/repo-answers.json "$tmp" "$tmp/out" \
  && for f in .github/workflows/checks.yml .gitignore .rumdl.toml .vscode/extensions.json \
      .vscode/settings.json .zed/settings.json pyrightconfig.json ruff.toml ty.toml; do cp "$tmp/out/$f" "$f"; done
```

Adding a language means an entry in `byLanguage` in [`nix/dev-shell.nix`](nix/dev-shell.nix), a choice in `copier.yml`, its files in `template/`, and the tests that render them.

## Line breaks

Markdown is written with one sentence per line and no break inside a sentence.
A line break renders as a space, so the page does not change, and a change to one sentence shows in git as a change to one line, not a reflowed paragraph.

This is the strict form of [Semantic Line Breaks](https://sembr.org/) ([specification](https://github.com/sembr/specification), SemBr), chosen on 2026-12-02 ([the decision](docs/proposals/markdown-linter-summary.md#decision)).
It satisfies SemBr rule 4 (a break after each sentence, a MUST), and it can be loosened to SemBr later, with breaks after clauses left to the author, without rewriting any text, since text with one sentence per line already follows the looser rule.

The gate is rumdl's `MD013` in `sentence-per-line` mode, which the template renders into `.rumdl.toml` (`line-length = 0`, since a line is as long as its sentence).
It also renders MD076 with `style = "tight"`: no blank line between the items of a list.
`just lint` flags a line that holds two sentences and a sentence that spans two lines, a break after a comma, a dash or a colon included.
`just fix` runs `rumdl check --fix`, which joins and splits the lines to match.
It rewrites text, so read the diff, and put a file whose text must not change (a sealed record) in the `markdown_exclude` answer.

What decides a case is the sentence fixture, [docs/proposals/sentence-fixture](docs/proposals/sentence-fixture): one file per case, and the file name is the verdict (`accept-*` raises no finding, `flag-*` raises one).
`tests/test_sentence_rule.py` runs rumdl over all of them, so a change to the convention is a change to a case first.

Where the convention goes beyond the SemBr text, on purpose:

- A bold lead-in, `**Title.** Rest`, is two sentences: break after the title.
- A sentence in brackets, `(...)` or `[Medium confidence: ...]`, goes on the line of the sentence it follows.
  On a line of its own, rumdl joins it to a neighbour and flags it (a known gap, below).
- Code blocks, tables, headings and front matter are not read.

Known gaps: rumdl gets 5 of the 41 cases wrong, all false positives, and the tests expect exactly these to fail so that a rumdl release that fixes one is noticed.
They are a bracketed aside on a line of its own (3 cases), an initial chain after a lowercase word (`and R. C. Martin`), and the German abbreviations `z. B.` and `d. h.`.
The fixes are a side project ([plan](docs/plans/rumdl-upstream.md)).

A project that does not want the rule turns it off in `.copier-answers.yml`:

```yaml
markdown_rules: {MD013: false}
```

## Versioning

Releases are annotated git tags `vMAJOR.MINOR.PATCH`, numbered after [Semantic Versioning 2.0.0](https://semver.org/), and described in [CHANGELOG.md](CHANGELOG.md).
There are no pre-release tags: Copier sorts tags as PEP 440 and skips pre-releases unless asked (`--prereleases`), and SemVer's `-rc.1` is not a PEP 440 version (checked in Copier 9.15.1's source).

### What a project can rely on

A project relies on four things, and on nothing else:

1. the **questions**: their names, meanings and accepted values;
2. the **extension points**: `project.just` and its `project-<step>` hooks, the recipe names of the rendered justfile (`setup`, `fix`, `lint`, `typecheck`, `test`, `licensing`, `check`), and the files the project owns from the first copy (`_skip_if_exists` in `copier.yml`);
3. the **flake interface**: `lib.mkDevShell` with its arguments and language names, `lib.forAllSystems`, and the systems, languages and forges supported;
4. the **runtime it builds on**: the devShell's Python, and the minimum Copier version.

The contents of the files the template owns are not part of it.
Their changes reach a project through `copier update`'s three-way merge, and a conflict on a line the project edited is the merge doing its job, not a break.
Tool versions are not either: they move with `nix flake update tools` and `uv.lock`, at the project's pace, and the change log lists them under **Tools**.

### What is breaking

A change is breaking when a project that used only what it can rely on, and whose `just check` passed, can fail to update or end up different **without having edited anything**:

- a question is removed or renamed, loses its default, gets a narrower set of accepted values, or changes meaning;
- a new question has no default, so `copier update --defaults` cannot answer it;
- an extension point or a recipe is removed, renamed, or runs differently;
- `mkDevShell` loses or renames an argument, or a system, language or forge is dropped;
- the devShell's Python moves to another minor version, or the minimum Copier version rises;
- the gate is tightened: a new check, or a rule on by default, that a green project can fail.

These are not: an addition with a default, a fix to a template-owned file, a newer version of a tool already in the gate.
A test fails when a question disappears or cannot be defaulted and the change log's **Breaking** list of the next release does not name it.
The other cases are judged when the change log is written, by whoever tags.
Copier's `_migrations` could repair a project during an update; none is used so far, so a change that would be breaking stays declared breaking until one is tested here.

### Numbers

- **Before 1.0.0**: a release with an **Added** or **Breaking** section raises MINOR, and **Breaking** is what tells a project to read the log first; PATCH is for fixes alone.
- **From 1.0.0**: MAJOR for **Breaking**, MINOR for **Added**, PATCH for the rest, as SemVer says.
- **1.0.0** is the first release a project has crossed from an earlier tag by `copier update` with no repair by hand, in two projects.
  This is a judgement call to revisit, not a measured threshold.

### Releasing

1. Rename `## Unreleased` in `CHANGELOG.md` to `## [X.Y.Z] - YYYY-MM-DD`, add a new empty `## Unreleased` above it, and list in **Breaking** every question the test names.
2. Commit, then `git tag -a vX.Y.Z -m "vX.Y.Z"`, without pushing: the change-log test wants a section per tag, so the gate fails until the tag exists.
3. `nix develop --command just check`; if it fails, fix, then move the tag to the new commit (`git tag -d vX.Y.Z` and tag again).
4. Push the commit and the tag.

## Pins

`nix/dev-shell.nix` gives the devShell **rumdl** at two versions: nixpkgs 26.11's (0.3.5) on every system but `x86_64-darwin`, and 0.3.4 built from source there.
nixpkgs 26.05, the last release with `x86_64-darwin`, ships rumdl 0.1.94, which gets 24 of the 41 fixture cases wrong, and 0.3.5 and later do not build on its rustc (1.95; they need 1.98).
Both versions give the same result on the fixture; the cost is two toolchains that can drift, and CI never tests the `x86_64-darwin` one.
To change the override, set `version`, then both hashes to `lib.fakeHash` and copy the real ones from the build errors; drop it when the Intel Mac moves to a release with a newer rustc.
The VS Code extension runs the binary on the PATH (`rumdl.server.path` is `rumdl`), so the editor and the gate run one version, and it fails visibly when the devShell is not on the PATH.

## Decisions

Decisions taken outside this repository that it must follow are in [UPSTREAM-DECISIONS.md](UPSTREAM-DECISIONS.md) until they are applied, then folded in here.

- **[ANCHOR]** Configuration is distributed as a Copier template and the toolchain as a Nix flake, both versioned together in this repository.
  A dedicated Python package with its own CLI was rejected: it would re-implement copy, update and the three-way merge.
  Runtime inheritance (`extend` pointing outside the project) was rejected: configuration must live in the project.
- **[ANCHOR]** nixpkgs follows `nixos-26.11`, except on `x86_64-darwin`, which stays on `nixos-26.05`, the last release that supports it (`nixpkgsFor` in `flake.nix` chooses between the `nixpkgs` input, on 26.05, and `nixpkgs-current`, on 26.11).
  The input named `nixpkgs` must stay on a release that supports every system: `nix develop` takes its bash from it, and on an Intel Mac a 26.11 one makes it fall back to macOS's bash 3.2, which cannot read the shell it builds.
  The cost is two toolchains that can drift: a gate green on one can fail on the other, and CI (`x86_64-linux`) never runs the Intel Mac's.
  Exit: delete `nixpkgs-current` and `nixpkgsFor`, and move `nixpkgs` to 26.11, once no project is developed on an Intel Mac (the owner's machine is being migrated to NixOS).
- **[ANCHOR]** This repository is a platform, not a catalogue (owner's decision, 2026-12-07).
  It carries what every project of a language needs (the language's tools, `just`, `reuse`, `copier`, `rumdl`) and the configuration of those tools.
  What one project needs beyond that (Quarto and the pandoc it runs on, R, a database client) is that project's `project.nix`, which the template renders once and never rewrites.
  An extra moves here only when a second project needs the same one: a request for something one project uses is answered with `project.nix`, not with an answer or an argument.
  A `quarto` answer, added in 0.9.0 for one project, was removed in 0.10.0 on this ground.
- Copier (MIT) and most current tools are permissively licensed, not GPL; no GPL alternative of similar scope was found.
- Upstream Nix in CI (`cachix/install-nix-action`), not a vendor distribution; actions are pinned by commit.
- **[ANCHOR]** Python type checking: basedpyright (strict, `reportAny`) and ty (`all = "error"`) both run and both are gates, in `just check` and side by side in the editors; ruff's `ANN` rules check annotations so that they outlive basedpyright (owner's record 0003, 2026-11-02).
  basedpyright is removed when ty has left beta, ty with ruff `ANN` catches every function of the record's probe that basedpyright catches, and no basedpyright-only finding remains unexplained on the projects running both; checked at each ty minor release.
  The probe is a strict `xfail` test (`test_ty_with_ruff_annotations_catches_every_function_basedpyright_catches`), so the gate turns red on the ty bump that closes the gap.
  It compares functions, not lines: ty reports an `Any` where it is returned, basedpyright where it enters.
  In VS Code, ty serves the language features and basedpyright only reports (`basedpyright.disableLanguageServices`); the Python extension's language server is off.
- Editor extensions (owner's decision, 2026-11-02): a public repository (GitHub forge) gets a `.vscode/extensions.json` recommending every extension it needs, base stack included, since its contributors lack that stack; a private one (GitLab) gets none, which means the base stack.
  `ms-python.python` is among them, since `python.defaultInterpreterPath` and `python.languageServer` are its settings; a test fails when a recommendation falls outside the base stack, which then needs a `//` reason in `extensions.json`.
- Editors are VS Code and Zed; VSCodium is no longer used (2026-11-02), but every recommended extension is checked to be on Open VSX for contributors who use it.
- Finder litter: a rendered `.gitignore` ignores `.DS_Store` itself, whatever the contributor's global git ignore holds, and `copier.yml` excludes it from renders; the owner's own global ignore (nix-config) is a second layer, not the one projects rely on.
- Licensing: this repository's code is GPL-3.0-or-later; what projects receive (the template and the files mirrored from it) is CC0-1.0, so it imposes nothing on a project's own licence.
- A licence per kind of file (2026-12-03): documentality (its ADR-043) and meta-project both split their `REUSE.toml` by hand into prose CC-BY-SA-4.0, code GPL-3.0-or-later and rendered configuration CC0-1.0, so the template asks for the three and renders the split.
  Prose and figures are matched by extension (`.md`, `.qmd`, `.Rmd`, `.tex`, `.rst`, `.typ`, `.adoc`, `.org`; `.svg`, `.png`, `.jpg`, `.jpeg`, `.gif`, `.webp`, `.pdf`, `.eps`) and everything else falls under the code licence.
  `reuse` matches extensions case-sensitively, so the map also lists `.rmd`, `.PNG`, `.JPG`, `.JPEG` and `.PDF`; any other case variant falls under the code licence; data and any other format are the project's to add to its own map.
  A licence that matches no file is neither fetched by `just setup` nor flagged by `reuse lint`: a project's first Markdown file needs `just setup` again before `just check` passes.

## Known gaps

- Zed has no Markdown diagnostics here: rumdl has a language server, but Zed is not set up to run it [to verify that an extension exists].
- rumdl's sentence rule has seven known false positives (see "Line breaks"), and its fixer joins lines, so `just fix` on a Markdown file can rewrite text that has its own rhythm.
  The evidence, and the other tools measured (markdownlint-cli2, mkdlint, mado, panache, PyMarkdown): [the proposal](docs/proposals/markdown-linter-summary.md).
- ty does not yet catch an implicit `Any` entering at an untyped boundary (`json.loads`) and spreading through variables and arguments; basedpyright does, which is why both run.
  Measured with ty 1.1.0 and basedpyright 1.40.2.
- `.venv` links to the devShell's interpreter in the Nix store; after `nix-collect-garbage`, re-run `just setup`.
- CI is rendered for GitHub Actions and GitLab CI only (the `forge` question); another forge needs its own file.
- The GitLab file has not run on a real runner yet: its first pipeline is its test.
  It assumes a runner that starts Docker images; a shell runner without Nix needs its own file.

## Candidate tools for the other languages

To be reviewed when a real project needs them.
Versions are those of nixpkgs 26.05; licences and activity were checked in October 2026.

| Language | Formatter | Linter | Language server | Notes |
| --- | --- | --- | --- | --- |
| Rust | rustfmt | clippy | rust-analyzer | the official toolchain, MIT/Apache-2.0; `cargo-deny` (Apache-2.0) for dependency licences and advisories |
| R | [air](https://github.com/posit-dev/air) 0.9 | [jarl](https://github.com/etiennebacher/jarl) 0.5, or lintr | air | air and jarl: Rust, MIT, young; lintr (R, MIT) is the mature fallback |
| LaTeX | [tex-fmt](https://github.com/WGUNDERWOOD/tex-fmt) 0.5 | ChkTeX (GPL) | [texlab](https://github.com/latex-lsp/texlab) 5.25 | tex-fmt: Rust, MIT; texlab: Rust, GPL-3.0 |
| JavaScript | [Biome](https://github.com/biomejs/biome) 2.4 | Biome, or [oxlint](https://github.com/oxc-project/oxc) 1.65 | Biome | both Rust; Biome (Apache-2.0) formats and lints in one tool; oxlint (MIT) covers more ESLint rules |
| Quarto | [panache](https://github.com/jolars/panache) 2.47 | panache | panache | Rust, MIT, young; `quarto` itself (1.9) renders and checks |

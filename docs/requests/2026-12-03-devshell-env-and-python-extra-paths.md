# Two template options: devShell environment, Python import paths

From: serie-fabrique-logicielle (GitLab), adopting the template at v0.7.0 on 2026-12-03, branch `adopt-tools`, commit `da2f31a`.
Both are hand edits to template-owned files today, which `copier update` will have to merge around; each would be an option instead.

## 1. `mkDevShell` takes environment variables, and gives access to its nixpkgs

**Need.**
The project ships a library, `packages/pdf2md`, whose tests run poppler, ocrmypdf and Tesseract on PDFs set in an unembedded Helvetica.
They need `FONTCONFIG_FILE` pointing at a font configuration with Liberation Sans, or poppler draws a fallback that Tesseract misreads.
`mkDevShell` accepts `packages` but no environment, and the project's flake has no nixpkgs to build the font configuration or the tools with.

**What the project does now** (`flake.nix`):

```nix
pkgs =
  (if system == "x86_64-darwin" then tools.inputs.nixpkgs else tools.inputs.nixpkgs-current)
  .legacyPackages.${system};
shell = tools.lib.mkDevShell {
  inherit system;
  languages = [ "python" "markdown" ];
  packages = import ./packages/pdf2md/tools.nix pkgs;
};
# then
default = shell.overrideAttrs (old: {
  env = old.env // {
    FONTCONFIG_FILE = "${pkgs.makeFontsConf { fontDirectories = [ pkgs.liberation_ttf ]; }}";
  };
});
```

It copies `nixpkgsFor` from tools' `flake.nix`, so it breaks silently when that choice changes (the exit planned in README "Decisions", once the Intel Mac leaves).
A second nixpkgs input in the project would avoid the copy but pin a second toolchain, which is what the template exists to prevent.

**Asked.**

- `mkDevShell` takes `env ? { }`, merged over the languages' own (`TOOLS_DEVSHELL` must stay out of reach, or win).
- `lib` exports the nixpkgs it builds each system from, e.g. `lib.pkgsFor system`, so that a project's `packages` and `env` come from the same pin.
- Whether `packages` should also accept a function of `pkgs` is a design choice for tools.

Compatibility: both are additions with defaults, so not breaking (README "What is breaking").

## 2. A `python_extra_paths` answer

**Need.**
The project's scripts (`scripts/*.py`) import each other as top-level modules, as when run (`python scripts/openalex.py`), and its tests put `scripts/` on `sys.path`.
Without `scripts/` on the checkers' import path, ty reports each such import as unresolved, and basedpyright reports every use of an imported name as of unknown type.

**What the project does now:** `"extraPaths": ["scripts"]` in `pyrightconfig.json`, and `extra-paths = ["scripts"]` under `[environment]` in `ty.toml`, both marked as project edits.

**Asked.**
A `python_extra_paths` answer, a YAML list, default `[]`, rendered into `extraPaths` (pyrightconfig.json) and `[environment] extra-paths` (ty.toml), like `python_exclude`.
Ruff needs nothing: its `src` setting only affects import sorting (first-party detection) [to verify whether the template wants it too].

## Seen in passing

`just setup` resolved ty 1.1.0 against the template's lower bound `ty>=0.0.95`, while this repository tests the template with the ty its `uv.lock` pins.
With `all = "error"`, ty 1.1.0 raised ten `truthiness-test-of-none-union` findings that the project fixed in its code (commit `63ce7d2`); the rule may be new since 0.0.95 [to verify].
README "Decisions" ties removing basedpyright to ty leaving beta: a 1.x version may meet that condition [to verify in ty's release notes].

# A `quarto` answer, and a pandoc Quarto can run with

From: sfc-abm (GitLab), template v0.8.1, branch `node-r0-kalecki-sfc`, commit `fda46b3` (a worktree of the project).
The project renders its documentation pages with Quarto and the Python engine, and cannot today.

## Need

`pkgs.quarto` from the nixpkgs pin (`nixpkgs`, 26.05, the one `nixpkgsFor` picks for `x86_64-darwin`) is 1.9.37.
Its wrapper uses `pandoc` 3.7.0.2 from the same pin.
Every render fails, on a one-line document too:

```text
Aeson exception:
Error in $: Unknown option "syntax-highlighting"
```

`syntax-highlighting` is a pandoc option that Quarto 1.9 writes into its defaults; I believe pandoc introduced it in 3.8 [to verify in pandoc's changelog].
No Quarto option removes it: `highlight-style: none` and `syntax-highlighting: none` fail the same way.
`nixpkgs-current` (26.11) would be the way out, but it no longer supports `x86_64-darwin`, and its pandoc version was not checked.

A second thing the wrapper gets wrong for a project: it sets `QUARTO_PYTHON` to its own Python environment, which has Jupyter but none of the project's dependencies.
The project overrides it in its recipe (`QUARTO_PYTHON="$PWD/.venv/bin/python"`); that part is project-owned and fine.

## What the project does now

`flake.nix`, marked `PROJECT EDIT`:

```nix
pkgs = tools.lib.pkgsFor system;
# ...
packages = [ pkgs.quarto ];
```

That gives Quarto but not a working render.

## Asked

- A `quarto` answer (boolean, default `false`), which adds Quarto to the devShell and a pandoc that Quarto accepts, exported as `QUARTO_PANDOC`.
- Where the pin has no such pandoc (today `x86_64-darwin`), a pinned release binary with its hash, per platform, rather than a second nixpkgs.
  The README "Decisions" already plans to drop that platform's special case once the Intel Mac leaves: the binary could go with it.
- A check in the template's tests that `quarto render` of a one-line document succeeds in the devShell, so that a pin whose Quarto and pandoc disagree is seen here and not in a project.

## Seen in passing

`rumdl` already lints `.qmd` files (rule MD078, executable chunks need a label): no template change needed there.

## Resolution

0.9.0 answered it with a `quarto` answer, which sfc-abm never took (it is on v0.8.1).
Revised 2026-12-07 (owner): tools is a platform, and one project's extra does not belong in it.
v0.10.0 (pushed 2026-12-07) removes the answer and gives every project `project.nix`: the project's own file, rendered once by the template and never rewritten, holding what its devShell has beyond the template's.
The pandoc Quarto needs moves into sfc-abm's own `project.nix`.

### The set-up, for any project

- `project.nix` is `{ pkgs, system }: { packages = [ ... ]; env = { ... }; }`.
  `pkgs` is `tools.lib.pkgsFor system`, the nixpkgs the toolchain is built from.
- The rendered `flake.nix` imports it and hands `packages` and `env` to `mkDevShell`.
  The project's variables win over the languages' own, except `TOOLS_DEVSHELL`.
- `copier update` renders it once if absent and leaves it alone afterwards.
  `git add` it: nix sees only tracked files.
- Tools carries what every project of a language needs.
  An extra moves into tools when a second project needs the same one, not before (README, "Decisions").

### Prompt for a session in sfc-abm

Not verified end to end: the snippet's packages were built on `x86_64-darwin` with this repository's pin, and `quarto render` has not been run with it.
That render, which failed on a one-line document before, is the check that matters.

````text
Work in sfc-abm (branch node-r0-kalecki-sfc, clean tree). Move the project to the tools template v0.10.0
and put Quarto in the project's own `project.nix`. Do not edit the tools repository.

Why: tools no longer carries Quarto (the `quarto` answer of v0.9.0 is gone); a project adds what only it
needs in `project.nix`, a file the template renders once and never rewrites. Details: CHANGELOG.md of
github:Skl8em/tools, "0.10.0, Breaking". The project is on v0.8.1 and its flake.nix has a hand edit
(`packages = [ pkgs.quarto ]`, marked PROJECT EDIT) that the update will conflict with.

1. `nix develop --command copier update --defaults --vcs-ref v0.10.0`.
   The tree must be clean before it runs. Expect a conflict in flake.nix only.
2. flake.nix: take the template's version whole. Drop the `let pkgs = ...` block and the PROJECT EDIT lines;
   the file ends up importing `./project.nix`. No other hand edit belongs in it.
3. Replace the stub `project.nix` the update rendered with this, then `git add project.nix`:

```nix
{ pkgs, system }:
let
  # Quarto renders the pages of `doc/pages/` (the communication volet of a node, `doc/PLAN.md` §3).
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

4. `nix flake update tools`, then `git add flake.lock`.
5. Check, in this order, and report each result:
   - `nix develop --command bash -c 'echo "$QUARTO_PANDOC"; pandoc --version | head -1; quarto --version'`
     (on x86_64-darwin: a pandoc 3.8.3 path, then 3.8.3, then Quarto 1.9.x);
   - the recipe of project.just that runs `quarto render doc/pages` (it sets QUARTO_PYTHON itself; leave that);
   - `nix develop --command just check`.
6. Commit the update (copier's changes, project.nix, flake.lock) as one commit; do not push.
   If the render still fails, stop and report the exact error: the fix then belongs in project.nix, or in a
   new request to tools if it is the toolchain's.
````

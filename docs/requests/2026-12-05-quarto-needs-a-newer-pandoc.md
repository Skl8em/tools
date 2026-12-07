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

0.9.0 answered it with a `quarto` answer.
Revised 2026-12-07 (owner): tools is a platform, and one project's extra does not belong in it.
0.10.0 removes the answer and gives every project `project.nix` instead; the pandoc binary moves into sfc-abm's own `project.nix` (snippet in the CHANGELOG, "Breaking").

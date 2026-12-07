# What this project's devShell has beyond the tools template's: `packages` (from `pkgs`, the nixpkgs
# the toolchain is built from) and `env` (variables, over the template's own). The template renders
# this file once and never touches it again; `git add` it, since nix sees only tracked files.
{ pkgs, system }:
{
  packages = [ ];
  env = { };
}

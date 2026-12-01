# The devShell a project gets from this repository: the tools of the languages
# it declares, at the versions this flake's nixpkgs pins (26.05 on x86_64-darwin, 26.11 elsewhere: see flake.nix). A project's flake calls
# `tools.lib.mkDevShell { inherit system; languages = [ ... ]; }`, so bumping the
# `tools` input in its flake.lock is the one way its tool versions change.
{ nixpkgsFor }:
{
  system,
  languages,
  # project-specific additions, on top of the shared toolchain
  packages ? [ ],
}:
let
  pkgs = (nixpkgsFor system).legacyPackages.${system};
  inherit (pkgs) lib;
  # The newest Python nixpkgs ships, not `python3` (whatever the release defaults to): development
  # runs on it, and CI runners can test older ones down to a project's `python_min`.
  python = pkgs.python314;

  # markdownlint-cli2 at the release the VS Code markdownlint extension bundles, which is newer
  # than nixpkgs 26.05's (0.21.0) and older than 26.11's (0.24.2): the editor and the gate must run the same engine, or a rule
  # can flag a file in one and not the other. nixpkgs builds it from a lockfile of its own, so the
  # one for this release is kept here (nix/markdownlint-cli2/package-lock.json, generated with
  # `npm install --package-lock-only` in upstream's checkout). To follow a new extension release:
  # change `version`, regenerate the lockfile, set both hashes to `lib.fakeHash` and copy the real
  # ones from the errors. Drop all of this once nixpkgs ships a release at least as new.
  markdownlint-cli2 = pkgs.markdownlint-cli2.overrideAttrs (
    old:
    let
      version = "0.23.2";
      src = pkgs.fetchFromGitHub {
        owner = "DavidAnson";
        repo = "markdownlint-cli2";
        tag = "v${version}";
        hash = "sha256-nWKkQdzwm+jLoZYs25USsdbRwXj++aS1tif2ro4FsBI=";
      };
      postPatch = ''
        rm -f .npmrc
        ln -s ${./markdownlint-cli2/package-lock.json} package-lock.json
      '';
    in
    {
      inherit version src postPatch;
      npmDeps = pkgs.fetchNpmDeps {
        inherit src postPatch;
        name = "${old.pname}-${version}-npm-deps";
        hash = "sha256-9O5DHVCcVwbrjg4RTdc/OwOzQW01ERH4A287NZsTIzI=";
      };
    }
  );

  byLanguage = {
    python = {
      # uv installs the Python tools (ruff, basedpyright, pytest) that uv.lock
      # pins, into a .venv built on this interpreter, never on one it downloads.
      packages = [
        python
        pkgs.uv
      ];
      env = {
        UV_PYTHON = "${python}/bin/python3";
        UV_PYTHON_DOWNLOADS = "never";
      };
    };
    markdown = {
      packages = [ markdownlint-cli2 ];
      env = { };
    };
  };

  unknown = builtins.filter (language: !(byLanguage ? ${language})) languages;
  selected = map (language: byLanguage.${language}) languages;
in
assert lib.assertMsg (unknown == [ ])
  "mkDevShell: unknown language(s): ${toString unknown}; known: ${toString (builtins.attrNames byLanguage)}";
pkgs.mkShell {
  packages = [
    pkgs.just # the recipes: the same gate locally and in CI
    pkgs.reuse # licensing of every file
    pkgs.copier # renders and updates the project's configuration from this repository
    pkgs.git # copier update merges through git
  ]
  ++ builtins.concatMap (language: language.packages) selected
  ++ packages;

  # The justfile refuses to run without it: a tool found elsewhere on the PATH
  # would run at another version than the one CI runs.
  env = {
    TOOLS_DEVSHELL = "1";
  }
  // lib.mergeAttrsList (map (language: language.env) selected);
}

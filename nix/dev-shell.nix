# The devShell a project gets from this repository: the tools of the languages
# it declares, at the versions this flake's nixpkgs pins (26.05 on x86_64-darwin, 26.11 elsewhere: see flake.nix). A project's flake calls
# `tools.lib.mkDevShell { inherit system; languages = [ ... ]; }`, so bumping the
# `tools` input in its flake.lock is the one way its tool versions change.
{ pkgsFor }:
{
  system,
  languages,
  # project-specific additions, on top of the shared toolchain
  packages ? [ ],
  # project-specific environment variables, over the languages' own; `TOOLS_DEVSHELL` stays the shell's
  env ? { },
  # Quarto, and a pandoc it accepts exported as QUARTO_PANDOC (see `quartoPandoc`)
  quarto ? false,
}:
let
  pkgs = pkgsFor system;
  inherit (pkgs) lib;
  # The newest Python nixpkgs ships, not `python3` (whatever the release defaults to): development
  # runs on it, and CI runners can test older ones down to a project's `python_min`.
  python = pkgs.python314;

  # rumdl, the Markdown linter and fixer (README, "Line breaks"). nixpkgs 26.11 ships 0.3.5, which
  # passes the sentence fixture as 0.3.4 does; 26.05, the last release with x86_64-darwin, ships
  # 0.1.94, which does not (24 of 41 cases wrong), and 0.3.5 and later do not build on its rustc
  # (1.95: they need 1.98). So x86_64-darwin builds 0.3.4, the newest that does, from source: two
  # versions across the systems, until the Intel Mac moves to a release with a newer rustc (then
  # drop the override). To change it: set `version`, then both hashes to `lib.fakeHash` and copy
  # the real ones from the errors. Tests are off: they need the network and take most of the build.
  rumdl =
    if system == "x86_64-darwin" then
      pkgs.rumdl.overrideAttrs (_: rec {
        version = "0.3.4";
        src = pkgs.fetchFromGitHub {
          owner = "rvben";
          repo = "rumdl";
          tag = "v${version}";
          hash = "sha256-aTBdIbo52YQKNmoVnlEP1qNbNv25WjHRQp1C+otdeX0=";
        };
        cargoDeps = pkgs.rustPlatform.fetchCargoVendor {
          inherit src;
          name = "rumdl-${version}-vendor";
          hash = "sha256-bYRL2Z2fQFJN1EloBL0ioklp3Es/2bDRZWXoLVsYtro=";
        };
        doCheck = false;
      })
    else
      pkgs.rumdl;

  # The Python tools uv installs are PyPI wheels: ELF binaries that ask for the loader
  # /lib64/ld-linux-x86-64.so.2, which a Linux without the FHS (NixOS, the nixos/nix image) does not
  # have, so `uv run ruff` fails with "No such file or directory". nix-ld is the stub that goes at
  # that path and loads the binary with NIX_LD and NIX_LD_LIBRARY_PATH; NixOS has it as a module,
  # and the CI file the template renders for GitLab links it. TOOLS_NIX_LD names the stub.
  # libstdc++ is for the Node that basedpyright's wheel carries.
  wheelLoader = lib.optionalAttrs pkgs.stdenv.hostPlatform.isLinux {
    NIX_LD = pkgs.stdenv.cc.bintools.dynamicLinker;
    NIX_LD_LIBRARY_PATH = lib.makeLibraryPath [
      pkgs.stdenv.cc.cc.lib
      pkgs.zlib
    ];
    TOOLS_NIX_LD = "${pkgs.nix-ld}/libexec/nix-ld";
  };

  # Quarto 1.9 writes a pandoc option (`syntax-highlighting`) into its defaults that pandoc 3.7, the
  # one nixpkgs 26.05 ships, rejects: every render fails, whatever the document. 26.05 is the pin of
  # x86_64-darwin, which 26.11 no longer supports, so that system gets pandoc's own release binary,
  # at the version Quarto 1.9 was built against (3.8.3); the others take the pin's, 3.11. No second
  # nixpkgs. The binary is a static Haskell executable, so it needs no patching. To change it: set
  # `version`, then `hash` to `lib.fakeHash` and copy the real one from the error. Drop this with the
  # Intel Mac (README, "Decisions").
  quartoPandoc =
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
      }
      // wheelLoader;
    };
    markdown = {
      packages = [ rumdl ];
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
  ++ lib.optionals quarto [
    pkgs.quarto
    quartoPandoc
  ]
  ++ packages;

  # `TOOLS_DEVSHELL` goes last, over the project's `env`: the justfile refuses to run without it, since
  # a tool found elsewhere on the PATH would run at another version than the one CI runs.
  env =
    lib.mergeAttrsList (map (language: language.env) selected)
    // lib.optionalAttrs quarto { QUARTO_PANDOC = "${quartoPandoc}/bin/pandoc"; }
    // env
    // {
      TOOLS_DEVSHELL = "1";
    };
}

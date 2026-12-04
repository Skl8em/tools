{
  description = "tools — shared toolchain and configuration template for my projects";

  # `nixpkgs` must stay on a release that supports every system below: `nix develop` takes its bash
  # from the input of that name, and on x86_64-darwin a 26.11 one makes it fall back to macOS's
  # bash 3.2, which cannot read the shell it builds. 26.05 is the last release with x86_64-darwin.
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-26.05";
  # Every other system follows 26.11 (see `nixpkgsFor`). Drop this input, and `nixpkgsFor`, when the
  # last Intel Mac leaves and `nixpkgs` can move to 26.11.
  inputs.nixpkgs-current.url = "github:NixOS/nixpkgs/nixos-26.11";

  outputs =
    {
      self,
      nixpkgs,
      nixpkgs-current,
    }:
    let
      nixpkgsFor = system: if system == "x86_64-darwin" then nixpkgs else nixpkgs-current;
      systems = [
        "x86_64-darwin"
        "aarch64-darwin"
        "x86_64-linux"
        "aarch64-linux"
      ];
      forAllSystems = nixpkgs.lib.genAttrs systems;
      # The package set a system's shell is built from, for a project's own `packages` and `env`.
      pkgsFor = system: (nixpkgsFor system).legacyPackages.${system};
      mkDevShell = import ./nix/dev-shell.nix { inherit pkgsFor; };
    in
    {
      lib = { inherit forAllSystems mkDevShell pkgsFor; };

      # This repository's own shell: the template's tests run copier, and render
      # projects whose devShell comes from mkDevShell above.
      devShells = forAllSystems (system: {
        default = mkDevShell {
          inherit system;
          languages = [
            "python"
            "markdown"
          ];
          packages = [ (pkgsFor system).nixfmt ];
        };
      });

      formatter = forAllSystems (system: (pkgsFor system).nixfmt);
    };
}

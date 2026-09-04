{
  description = "Morrowind English->Spanish translation: tools for editing and checking";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixpkgs-unstable";

  outputs = { self, nixpkgs }:
    let
      systems = [ "aarch64-darwin" "x86_64-darwin" "x86_64-linux" "aarch64-linux" ];
      forAll = f: nixpkgs.lib.genAttrs systems (system: f nixpkgs.legacyPackages.${system});
    in {
      devShells = forAll (pkgs: {
        default = pkgs.mkShell {
          packages = with pkgs; [
            just
            jq
            python3
            hunspell
            hunspellDicts.es-es
            hunspellDicts.en-us
            cargo
            rustc
          ];
          # hunspell finds the dictionary through DICPATH
          DICPATH = "${pkgs.hunspellDicts.es-es}/share/hunspell:${pkgs.hunspellDicts.en-us}/share/hunspell";
        };
      });
    };
}

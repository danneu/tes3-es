{
  description = "Morrowind English->Spanish translation: tools for editing and checking";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixpkgs-unstable";
  # danmw-inspect: what OpenMW's rules make of a build's plugins. Pinned by
  # commit in the URL, so `nix flake update` never moves it; a danmw change
  # reaches the checks only by editing this rev. danmw keeps its own
  # nixpkgs, the one its tests ran on.
  inputs.danmw.url = "git+ssh://git@github.com/danneu/danmw?dir=rs&rev=369d0d65d8953131e28ff468111ccea67de2fb9a";

  outputs =
    { self, nixpkgs, danmw }:
    let
      # danmw builds no x86_64-darwin package, so neither does this shell
      systems = [
        "aarch64-darwin"
        "x86_64-linux"
        "aarch64-linux"
      ];
      forAll = f: nixpkgs.lib.genAttrs systems (system: f nixpkgs.legacyPackages.${system});
    in
    {
      devShells = forAll (pkgs: {
        default =
          let
            tes3conv = pkgs.rustPlatform.buildRustPackage {
              pname = "tes3conv";
              version = "0.4.1-unstable-2026-09-11";
              src = pkgs.fetchFromGitHub {
                owner = "Greatness7";
                repo = "tes3conv";
                rev = "0d66873219607726c3bc79516a96d170ec7705d2";
                hash = "sha256-UYm3gj6kGPGxGtlynqyIAanq6u5OCWZpZH8wgRjBJ0Y=";
              };
              postPatch = ''
                cp ${./nix/tes3conv-Cargo.lock} Cargo.lock
              '';
              cargoLock = {
                lockFile = ./nix/tes3conv-Cargo.lock;
                outputHashes = {
                  "mimalloc-0.1.46" = "sha256-0MODg6hGs348zvKkRGLLu+IbROS4n/kcL3dUEqqYIyM=";
                  "tes3-0.0.1" = "sha256-cgQ5axJSmYJaMKsd6FYisdVNRg4T7F0ChHv5xyLoOJE=";
                };
              };
            };
            dream-archivetool = pkgs.rustPlatform.buildRustPackage {
              pname = "dream_archivetool";
              version = "0.1.1";
              src = pkgs.fetchFromGitHub {
                owner = "DreamWeave-MP";
                repo = "dream_archivetool";
                rev = "bb773cb3e9114b7d20e8fee656b4ac1b780da1dd";
                hash = "sha256-w2/KKa3qkOCuGGUeiFqvUHHcjBJAKuuXemrRj17UFEs=";
              };
              cargoHash = "sha256-gJ2l7SosIYU74yMV4GI/csnT92W4V89QS/D3Zy7MAUk=";
            };
          in
          pkgs.mkShell {
            packages = with pkgs; [
              just
              jq
              git
              rsync
              zip
              # ffmpeg (with libvpx and libvorbis): the videos check reads a
              # video's length, and the build mixes and encodes the Spanish
              # videos (tools/video/build.py)
              ffmpeg
              # fonttools: tools/build/font.py derives the shipped font;
              # pillow: tools/build/vanilla_font.py draws its bitmap
              (python3.withPackages (ps: [
                ps.pyyaml
                ps.fonttools
                ps.pillow
              ]))
              hunspell
              hunspellDicts.es-es
              hunspellDicts.en-us
              cargo
              rustc
              tes3conv
              dream-archivetool
              danmw.packages.${pkgs.stdenv.hostPlatform.system}.danmw-inspect
              # potrace and librsvg: tools/build/bookart.py traces and renders the maps
              potrace
              librsvg
              # imagemagick: layers/core/nexus/frame.py frames the Nexus header and screenshots
              imagemagick
              # node and pnpm: `just voice-ui` builds tools/voice/ui/web with Vite
              nodejs
              pnpm
            ];
            # hunspell finds the dictionary through DICPATH
            DICPATH = "${pkgs.hunspellDicts.es-es}/share/hunspell:${pkgs.hunspellDicts.en-us}/share/hunspell";
          };
      });
    };
}

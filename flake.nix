{
  description = "Touch keyboard for Plymouth in the NixOS systemd initrd";
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-26.11";
  outputs =
    { self, nixpkgs }:
    let
      system = "x86_64-linux";
      pkgs = nixpkgs.legacyPackages.${system};
      python = pkgs.python3.withPackages (ps: [ ps.pillow ]);
      rev = "3d8a3934572338189be7df9c2f4a1593e6fec435";
      source = pkgs.plymouth.overrideAttrs (old: {
        version = "26.134.222-unstable-3d8a393";
        src = pkgs.fetchFromGitLab {
          domain = "gitlab.freedesktop.org";
          owner = "plymouth";
          repo = "plymouth";
          inherit rev;
          hash = "sha256-B5bjPwA9SQTYJRBjU3XN078dg/4e2S7r0IhVxAP4xQo=";
        };
        postPatch = old.postPatch + ''
          fontDir=${pkgs.nerd-fonts.comic-shanns-mono}/share/fonts/opentype/NerdFonts/ComicShannsMono
          ${python}/bin/python ${./render-labels.py} "$fontDir/ComicShannsMonoNerdFontMono-Bold.otf" > src/daemon/osk-atlas.h
        '';
        doCheck = true;
        checkPhase = "meson test --print-errorlogs touch plymouthd-interaction splash-core-pixel-buffer";
        env = old.env // {
          NIX_CFLAGS_COMPILE = "-Wno-error=unused-result";
        };
        patches = old.patches ++ [
          ./patches/0001-overlay.patch
          ./patches/0002-touch.patch
          ./patches/0003-keyboard.patch
          ./patches/0004-daemon.patch
          ./patches/0005-tests.patch
          ./patches/0006-keyboard-style.patch
        ];
      });
      asset = "plymouth-touch-x86_64-linux.tar.gz";
      archive = pkgs.runCommand asset { } ''
        mkdir release
        cp -a ${source} release/package
        echo ${source} > release/prefix
        tar --sort=name --mtime=@1 --owner=0 --group=0 -C release -czf $out .
      '';
      download = pkgs.fetchurl {
        url = "https://github.com/Soziapath/plymouth-touch/releases/download/v1.1.0/${asset}";
        hash = "sha256-ObYB7x8hapGYGoWARKgrt5U2k2v4F9TWz2MO2+vO74Y=";
      };
      # Rebase self references without recompiling. Realize all external
      # store references from the same locked package set as the producer.
      unpack =
        file:
        pkgs.runCommand source.name
          {
            inherit (source) version meta;
            runtimeDeps = with pkgs; [
              glibc.out
              bashNonInteractive.out
              libevdev
              glib.out
              libpng.out
              freetype.out
              fontconfig.bin
              libxkbcommon.out
              cairo.out
              pango.out
              gtk3.out
              libdrm.out
              systemd.out
            ];
          }
          ''
            tar -xzf ${file}
            cp -a package "$out"
            chmod -R u+w "$out"
            ${pkgs.python3}/bin/python ${./relocate.py} "$(cat prefix)" "$out"
          '';
      binary = unpack download;
      vm =
        (nixpkgs.lib.nixosSystem {
          inherit system;
          modules = [
            self.nixosModules.default
            ./vm.nix
          ];
        }).config.system.build;
      command = name: text: {
        type = "app";
        meta.description = "Plymouth Touch ${name}";
        program = "${pkgs.writeShellScript name text}";
      };
      demo = command "touch-vm" ''
        export PATH="${pkgs.cryptsetup}/bin:$PATH"
        exec ${python}/bin/python ${./vm.py} ${pkgs.qemu_kvm}/bin/qemu-system-x86_64 \
          ${vm.kernel}/bzImage ${vm.initialRamdisk}/initrd "$@"
      '';
    in
    {
      nixosModules.default = import ./module.nix binary;
      packages.${system} = {
        inherit source binary archive;
        default = binary;
      };
      checks.${system}.source = source;
      apps.${system} = {
        default = demo;
        run = demo;
        test = demo;
        build = command "touch-build" "echo ${binary}";
      };
      devShells.${system}.default = pkgs.mkShell {
        packages = [
          python
          pkgs.qemu_kvm
          pkgs.patchelf
          source.dev
        ];
      };
    };
}

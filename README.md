# Plymouth Touch

Tap the screen at a Plymouth password prompt to open a US keyboard. The first tap only opens it. Use the bottom-right keyboard icon to dismiss it or keep typing on a physical keyboard.

| Stock spinner theme | Short-tap feedback |
| --- | --- |
| ![LUKS prompt in QEMU](screenshots/prompt.png) | ![Native touch keyboard over the same prompt](screenshots/feedback.png) |

## NixOS

Add this input to `flake.nix`. Keep its own nixpkgs pin so the [prebuilt Plymouth release](https://github.com/Soziapath/plymouth-touch/releases/tag/v1.1.0) finds the matching libraries.

```nix
inputs.plymouth-touch.url = "github:Soziapath/plymouth-touch/v1.1.0";
```

In a dendritic configuration, add a file under `modules/` and replace `laptop` with your host module name.

```nix
{ inputs, ... }:
{
  flake.modules.nixos.laptop = {
    imports = [ inputs.plymouth-touch.nixosModules.default ];
    boot.plymouth.touch.enable = true;
  };
}
```

The module keeps your theme and uses a hash-verified x86_64 Linux binary. Nix still builds the initrd. Keep a working boot generation and a physical keyboard available for the first boot.

## Try it in QEMU

```sh
nix run github:Soziapath/plymouth-touch/v1.1.0#test
```

The test unlocks a disposable LUKS2 volume after a wrong attempt. It runs headlessly and leaves your disks alone.

[Configuration, hardware limits and source builds](GUIDE.md) · [Upstream Plymouth](https://gitlab.freedesktop.org/plymouth/plymouth)

# Configuration and testing

## Boot integration

The flake targets x86_64 NixOS 26.11 with a systemd initrd. It selects a patched Plymouth package, includes evdev, common USB and I²C HID modules and XKB data, and leaves the theme and disk configuration to the host. A graphical Plymouth theme and working early KMS are required. If a driver or firmware loads only after unlock, include it in the initrd. Check the device's actual transport, GPU and firmware requirements first.

For other distributions, apply the six patches in order to [Plymouth 3d8a393](https://gitlab.freedesktop.org/plymouth/plymouth/-/commit/3d8a3934572338189be7df9c2f4a1593e6fec435). Before building, run `python3 render-labels.py path/to/ComicShannsMonoNerdFontMono-Bold.otf > src/daemon/osk-atlas.h` from the patched source tree using this repository’s generator and Pillow. Build with Meson, udev, DRM, libevdev and libxkbcommon. Install the matching daemon, libraries and plugins together. Regenerate the initramfs with the distribution's Plymouth hook and include the XKB rules, symbols, types, keycodes and compatibility data, udev input rules, evdev, GPU and touch drivers and firmware. Set XKB_CONFIG_ROOT for plymouthd if the data is outside libxkbcommon's search path. The keyboard uses built-in glyphs. No extra font or compositor is needed. Only NixOS has been tested.

## Appearance

The defaults work with unmodified themes. To customize them, add this NixOS setting or put the INI section directly in `plymouthd.conf`. Height is clamped to 20–70 percent. Colors use Plymouth's hexadecimal RGB notation.

```nix
boot.plymouth.extraConfig = ''
  [OnScreenKeyboard]
  HeightPercent=40
  FeedbackMs=160
  BackgroundColor=0x071116
  KeyColor=0x192832
  PressedKeyColor=0x65e8e1
  ModifierColor=0x30434e
  EnterColor=0x85f0ca
  TextColor=0xfff5dc
'';
```

A released key stays highlighted for 160 ms, or until the next touch. Set `FeedbackMs` to 0 for immediate clearing or choose up to 500 ms. A longer flash makes tapped keys easier to see for anyone nearby. Enter and Hide close the overlay immediately. A small dot indicates a latched modifier. The build renders [Comic Shanns Mono](https://github.com/ryanoasis/nerd-fonts/tree/master/patched-fonts/ComicShannsMono) Bold into 17 sizes. The keyboard selects a size from the available key space and display scale.

The keyboard occupies the bottom of the display. Reduce the height if it covers your theme's prompt. Shift and AltGr apply to one key. Caps Lock toggles. The physical keyboard keeps its own layout. Touch uses XKB US altgr-intl with US legends. Third-level labels, combining dead keys, other layouts, animation and script callbacks are not implemented.

## Scope and recovery

- The overlay appears only for password requests on graphical splashes. A new request starts hidden. Physical input, text mode and Plymouth's normal password handling remain available. Add `plymouth.no-touch` to the boot command line to disable discovery.
- One active contact is supported on direct single-touch and type-B multitouch devices. Additional contacts on the same panel cancel the gesture. The code applies the udev LIBINPUT_CALIBRATION_MATRIX and display rotation. Displays mirror the keyboard, with touch mapped to the first active output. Mixed rotations, independent seat routing and type-A-only panels are unverified.
- The display saves one software frame per visible keyboard and restores the theme pixels after presentation. Large panels can increase memory use and redraw cost. The widget runs in plymouthd and sends characters through the normal prompt handlers. It has no password buffer, helper process or virtual input device.
- QEMU exercises the unmodified spinner theme. Physical touchscreens, firmware, VT transitions, rotated panels, text fallback and other themes still need hardware testing. Keep a known-good boot entry. Test with disposable credentials before relying on touch alone.

## Development

```sh
nix develop
nix build .#source
nix flake check
nix run .#test -- --screenshots ./captures
nix run .#test -- --resolution 800x1280
nix build .#archive
```

The source build runs the touch fixtures and upstream pixel-buffer and interaction tests. The QEMU test uses a temporary encrypted disk, USB tablet and physical key events. It checks reveal, dismissal, device removal and reattachment, retry, Backspace, Shift, Caps Lock and Enter. Only the test VM enables `plymouth.touch-test`, which accepts QEMU's USB tablet as a direct display. The test stops when the mapper appears, before mounting a filesystem. KVM is recommended.

To build Plymouth locally instead of using the release, set `boot.plymouth.touch.package = inputs.plymouth-touch.packages.x86_64-linux.source;`. The locked Nix package supplies distribution patches in addition to the upstream series. The release archive contains the full runtime package. The installer rewrites its equal-length Nix store prefix and retains pinned external library paths. Do not unpack it directly into a system directory.

The changes are licensed under GPL-2.0-or-later. See [COPYING](LICENSE) and the upstream source archive included with the release for upstream notices.

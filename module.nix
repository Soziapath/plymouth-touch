binary:
{
  config,
  lib,
  pkgs,
  ...
}:
let
  cfg = config.boot.plymouth.touch;
in
{
  options.boot.plymouth.touch = {
    enable = lib.mkEnableOption "native touch input at Plymouth password prompts";
    package = lib.mkOption {
      type = lib.types.package;
      default = binary;
    };
  };
  config = lib.mkIf cfg.enable {
    assertions = [
      {
        assertion = config.nixpkgs.hostPlatform.system == "x86_64-linux";
        message = "Plymouth Touch requires x86_64 Linux and a systemd initrd.";
      }
    ];
    boot.plymouth.enable = true;
    boot.plymouth.package = cfg.package;
    boot.kernelParams = [ "splash" ];
    boot.initrd.availableKernelModules = [
      "hid_multitouch"
      "usbhid"
      "i2c_hid_acpi"
    ];
    boot.initrd.systemd.storePaths = [ pkgs.xkeyboard-config ];
    boot.initrd.systemd.services.plymouth-start.environment.XKB_CONFIG_ROOT =
      "${pkgs.xkeyboard-config}/share/X11/xkb";
    boot.initrd.kernelModules = [ "evdev" ];
  };
}

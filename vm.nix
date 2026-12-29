{
  system.stateVersion = "26.11";

  boot.plymouth.touch.enable = true;
  boot.plymouth.theme = "spinner";
  boot.plymouth.showDelay = 0;

  boot.initrd = {
    kernelModules = [
      "evdev"
      "virtio_pci"
      "virtio_blk"
      "virtio_gpu"
      "xhci_pci"
      "usbhid"
    ];
    luks.devices."test-volume" = {
      device = "/dev/vda";
      crypttabExtraOpts = [
        "tries=3"
        "timeout=90s"
      ];
    };

    systemd.services.test-observer = {
      wantedBy = [ "initrd.target" ];
      after = [ "plymouth-start.service" ];
      unitConfig.DefaultDependencies = false;
      script = ''
        exec >/dev/ttyS0
        last=
        count=0
        while [ ! -b /dev/mapper/test-volume ]; do
          for request in /run/systemd/ask-password/ask.*; do
            if [ -f "$request" ] && [ "$request" != "$last" ]; then
              last="$request"
              count=$((count + 1))
              echo "TOUCH_PROMPT_$count"
              break
            fi
          done
          sleep 0.1
        done
        echo TOUCH_UNLOCKED
      '';
    };
  };

  fileSystems."/" = {
    device = "/dev/mapper/test-volume";
    fsType = "ext4";
  };
}

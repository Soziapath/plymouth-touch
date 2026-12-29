"""Exercise touchscreen and physical keyboard input against a disposable LUKS2 disk."""
import argparse
import json
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time

from PIL import Image, ImageChops


def wait_until(check, timeout=60):
    deadline = time.monotonic() + timeout
    while not check():
        if time.monotonic() >= deadline:
            return False
        time.sleep(0.1)
    return True


def test_vm(qemu, kernel, initrd, directory, screenshots, resolution):
    width, height = map(int, resolution.split("x"))
    disk = directory / "disk.img"
    with disk.open("wb") as stream:
        stream.truncate(32 * 1024 * 1024)
    subprocess.run(
        ["cryptsetup", "luksFormat", "--type", "luks2", "--pbkdf", "pbkdf2",
         "--pbkdf-force-iterations", "10000", "--batch-mode", "--key-file", "-", str(disk)],
        input=b"Ab3!C",
        check=True,
    )
    serial = directory / "serial"
    monitor = directory / "qmp"
    command = [
        qemu, "-machine", "accel=kvm:tcg", "-m", "1024", "-display", "none",
        "-vga", "none", "-device", f"virtio-vga,xres={width},yres={height}",
        "-device", "qemu-xhci", "-device", "usb-tablet,id=tablet",
        "-drive", f"file={disk},format=raw,if=virtio",
        "-serial", f"file:{serial}", "-qmp", f"unix:{monitor},server=on,wait=off",
        "-kernel", kernel, "-initrd", initrd, "-append",
        "console=tty0 quiet splash plymouth.touch-test rd.systemd.show_status=false",
    ]

    with subprocess.Popen(command) as process, socket.socket(socket.AF_UNIX) as sock:
        try:
            def wait_for_marker(marker):
                def received():
                    return serial.exists() and marker in serial.read_bytes().splitlines()

                if not wait_until(lambda: received() or process.poll() is not None) or not received():
                    log = serial.read_text(errors="replace") if serial.exists() else ""
                    raise RuntimeError(f"Missing guest marker {marker!r}\n{log[-1000:]}")

            wait_for_marker(b"TOUCH_PROMPT_1")
            sock.settimeout(5)
            sock.connect(str(monitor))
            stream = sock.makefile("rb")
            stream.readline()

            def send(command, **params):
                request = {"execute": command, "arguments": params}
                sock.sendall(json.dumps(request).encode() + b"\n")
                while True:
                    line = stream.readline()
                    if not line:
                        raise RuntimeError("QEMU closed its monitor unexpectedly")
                    reply = json.loads(line)
                    if "event" not in reply:
                        if "return" not in reply:
                            raise RuntimeError(f"{command}: {reply}")
                        return reply["return"]

            def capture(name):
                path = directory / "screen.ppm"
                send("screendump", filename=str(path))
                with Image.open(path) as opened:
                    image = opened.convert("RGB")
                if screenshots:
                    screenshots.mkdir(parents=True, exist_ok=True)
                    image.save(screenshots / f"{name}.png")
                return image

            def tap(col, row, hold=0.15, settle=0.15):
                x = int((col + 0.5) * 32767 / 12)
                y = int((0.6 + (row + 0.5) * 0.08) * 32767)
                for down in (True, False):
                    send("input-send-event", events=[
                        {"type": "abs", "data": {"axis": "x", "value": x}},
                        {"type": "abs", "data": {"axis": "y", "value": y}},
                        {"type": "btn", "data": {"button": "left", "down": down}},
                    ])
                    time.sleep(hold if down else settle)

            def physical(*keys):
                send("send-key", keys=[{"type": "qcode", "data": key} for key in keys])
                time.sleep(0.15)

            def keyboard_corner(image):
                width, height = image.size
                return image.crop((0, int(height * 0.82), width // 6, height))

            def check_visible(hidden, visible):
                if not ImageChops.difference(keyboard_corner(hidden), keyboard_corner(visible)).getbbox():
                    raise RuntimeError("Touch did not reveal the keyboard")

            send("qmp_capabilities")
            time.sleep(1)
            prompt = capture("prompt")
            assert prompt.size == (width, height), prompt.size
            tap(0, 2)  # Reveals the keyboard over the A key.
            visible = capture("keyboard")
            check_visible(prompt, visible)
            # A brief touch must remain visible after finger-up, then clear.
            tap(7, 2, hold=0.025, settle=0.045)
            flash = capture("feedback")
            w, h = flash.size
            point = (int(w * 7.25 / 12), int(h * 0.80))
            assert flash.getpixel(point) == (101, 232, 225), "Missing short-tap flash"
            time.sleep(0.25)
            assert capture("settled").getpixel(point) == visible.getpixel(point)
            tap(11, 3)  # Remove the test key.
            tap(11, 4)
            dismissed = capture("dismissed")
            if ImageChops.difference(keyboard_corner(prompt), keyboard_corner(dismissed)).getbbox():
                raise RuntimeError("The Dismiss key did not hide the keyboard")
            send("device_del", id="tablet")
            time.sleep(0.6)
            send("device_add", driver="usb-tablet", id="replacement")
            time.sleep(1)
            tap(0, 2)
            check_visible(prompt, capture("hotplug"))
            tap(0, 2)  # The intentionally wrong password is a single touch-typed 'a'.
            tap(10, 4)
            wait_for_marker(b"TOUCH_PROMPT_2")

            time.sleep(1)
            retry = capture("retry")
            if ImageChops.difference(keyboard_corner(prompt), keyboard_corner(retry)).getbbox():
                raise RuntimeError("The retry prompt did not hide the keyboard")

            # A and 3 are physical keys. The first tap over A must only reveal the
            # keyboard, or the resulting password includes an extra character.
            physical("shift", "a")
            tap(0, 2)
            check_visible(retry, capture("revealed-retry"))
            tap(0, 2)  # Insert a character that the virtual Backspace must remove.
            tap(11, 3)
            tap(5, 3)  # B
            physical("3")
            tap(0, 3)  # Shift then 1
            tap(1, 0)
            tap(1, 4)  # Caps Lock then C
            tap(3, 3)
            capture("typing")
            tap(10, 4)
            wait_for_marker(b"TOUCH_UNLOCKED")
            print("PASS: LUKS unlocked after retry with physical and touchscreen input")
        finally:
            process.terminate()


if __name__ == "__main__":
    qemu, kernel, initrd = sys.argv[1:4]
    parser = argparse.ArgumentParser()
    parser.add_argument("--screenshots", type=Path)
    parser.add_argument("--resolution", default="1280x800", help="VM display, e.g. 1920x1080")
    args = parser.parse_args(sys.argv[4:])
    with tempfile.TemporaryDirectory() as tmp:
        test_vm(qemu, kernel, initrd, Path(tmp), args.screenshots, args.resolution)

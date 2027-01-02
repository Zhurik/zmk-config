"""Install a GitHub Actions build on the USB-connected Prospector (macOS)."""

import argparse
import json
import os
from pathlib import Path
import plistlib
import struct
import subprocess
import sys
import tempfile
import time

REPO = "Zhurik/zmk-config"
FIRMWARE = "charybdis_mini_prospector.uf2"
BOARD_IDS = {"nRF52840-SeeedXiao-v1", "nRF52840-SeeedXiaoSense-v1"}


def api(path):
    return json.loads(subprocess.check_output(["gh", "api", f"repos/{REPO}/{path}"]))


def download(pr, directory):
    if pr is None:
        sha = api("commits/main")["sha"]
    else:
        head = api(f"pulls/{pr}")["head"]
        if (head["repo"] or {}).get("full_name") != REPO:
            raise RuntimeError("Only PRs from this repository are supported.")
        sha = head["sha"]

    runs = api(f"actions/workflows/build.yml/runs?event=push&head_sha={sha}")
    if not runs["workflow_runs"] or runs["workflow_runs"][0]["conclusion"] != "success":
        raise RuntimeError(f"No successful current push build for {sha[:12]}. Check Actions.")
    run = runs["workflow_runs"][0]
    print(f"Downloading {FIRMWARE} from build {run['id']} ({sha[:12]})")
    subprocess.run(["gh", "run", "download", str(run["id"]), "-R", REPO,
                    "-n", "firmware", "-D", directory], check=True)
    image = (Path(directory) / FIRMWARE).read_bytes()
    validate(image)
    return image


def validate(image):
    # Zephyr's nRF52840 UF2 consists of numbered 512-byte blocks.
    count, remainder = divmod(len(image), 512)
    if not count or remainder:
        raise ValueError("Invalid UF2 size.")
    for i in range(count):
        block = image[i * 512:(i + 1) * 512]
        magic, flags, address, size, number, total, family = struct.unpack_from("<8s6I", block)
        if (magic != b"UF2\nWQ]\x9e" or block[-4:] != b"0o\xb1\n" or
                flags != 0x2000 or family != 0xADA52840 or size != 256 or
                number != i or total != count or address != 0x27000 + i * size or
                address + size > 0xEC000):
            raise ValueError(f"Unexpected Prospector UF2 block {i}.")


def descendants(nodes):
    for node in nodes:
        yield node
        yield from descendants(node.get("IORegistryEntryChildren", []))


def usb_devices():
    data = subprocess.check_output(["ioreg", "-a", "-r", "-c", "IOUSBHostDevice", "-l"])
    return descendants(plistlib.loads(data))


def ports():
    return {(node["locationID"], child["IOCalloutDevice"])
            for node in usb_devices()
            if node.get("USB Product Name") == "Charybdis Mini"
            and node.get("idVendor") == 0x1D50 and node.get("idProduct") == 0x615E
            for child in descendants([node]) if "IOCalloutDevice" in child}


def boot_volume(location):
    # Match the mounted filesystem to the same physical USB port across reboot.
    disks = {child["BSD Name"] for node in usb_devices() if node.get("locationID") == location
             for child in descendants([node]) if "BSD Name" in child}
    for disk in disks:
        device = Path("/dev") / disk
        if not disk.startswith("disk") or not device.exists():
            continue
        for volume in Path("/Volumes").glob("XIAO*"):
            if volume.is_symlink() or volume.stat().st_dev != device.stat().st_rdev:
                continue
            info = volume / "INFO_UF2.TXT"
            if info.is_file():
                lines = info.read_text().splitlines()
                if not any(f"Board-ID: {board}" in lines for board in BOARD_IDS):
                    raise RuntimeError("Unexpected bootloader Board-ID.")
                return volume


def wait_for(probe, seconds, error):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        result = probe()
        if result:
            return result
        time.sleep(0.5)
    raise RuntimeError(error)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pr", type=int, help="Install a trusted PR head instead of main")
    parser.add_argument("--manual", action="store_true", help="Wait for a physical double reset")
    parser.add_argument("--dry-run", action="store_true", help="Only check the build and USB port")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        image = download(args.pr, directory)
    devices = ports()
    if len(devices) != 1:
        raise RuntimeError("Connect exactly one Charybdis Mini in normal USB mode.")
    location, port = devices.pop()
    print(f"Verified {len(image)} bytes. Found Charybdis Mini on {port}.")
    if args.dry_run:
        return
    if args.manual:
        print("Double-press Reset on the Prospector now.", flush=True)
    else:
        print("Requesting bootloader mode...", flush=True)
        subprocess.run(["stty", "-f", port, "1200"], check=True)
    volume = wait_for(lambda: boot_volume(location), 60 if args.manual else 20,
                      "No matching XIAO drive. Check the USB connection or use flash-init.")
    print(f"Writing {FIRMWARE} to {volume}...", flush=True)
    with (volume / FIRMWARE).open("xb") as target:
        target.write(image)
        target.flush()
        os.fsync(target.fileno())
    wait_for(lambda: any(loc == location for loc, _ in ports()), 30,
             "Write completed, but the dongle did not reconnect in time.")
    print("Charybdis Mini reconnected.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(f"Flash failed: {error}")

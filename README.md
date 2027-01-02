# My ZMK config

What's inside:

- My custom sofle config

- Fully custom Volucris keyboard heavilly inspired by Sofle

Prefered way of configuring keymaps [here](https://nickcoutsos.github.io/keymap-editor/).

## Flash the Charybdis Mini Prospector on macOS

Use Python 3, Make and an authenticated [GitHub CLI](https://cli.github.com/)
(`gh auth login`). Connect the dongle over USB in normal keyboard mode, close
ZMK Studio and run these commands from the repository root.

```sh
make flash-check  # Download and verify the build and find the port without resetting
make flash-init   # First install: double-press the dongle's Reset button when prompted
make flash        # Subsequent installs: enter the bootloader automatically
```

By default the script requires a successful GitHub Actions push build for the
current `main` commit. To test a trusted same-repository PR before merging,
append `PR=123` to any command, including `make flash-init PR=123`.
Local edits do not affect the downloaded firmware. Installing a build without
the 1200-baud trigger means the next update requires `flash-init` again.

The script selects only `charybdis_mini_prospector.uf2`. It checks the USB
location and XIAO bootloader board ID before copying and waits for the dongle
to reconnect. Leave it plugged into the same USB port throughout. Neither
keyboard half needs to be connected. If the dongle is already in bootloader
mode, restart it normally before running the script.

With this firmware, any program that sets the Studio serial port to 1200 baud
and closes it can reboot the dongle into UF2 mode without a key press.

## Gallery

Coming soon

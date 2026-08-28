# my-lsusb

A from-scratch reimplementation of `lsusb`, written to learn how USB descriptors
actually work on the wire.

## Why

The goal is not a better `lsusb` — it is understanding the bytes. Every layer is
built by hand rather than delegated to a library:

- raw control transfers (`GET_DESCRIPTOR`) instead of pyusb's convenience helpers
- manual `struct` parsing of each descriptor, including endianness and bitfields
- walking the configuration blob as a TLV stream, where hierarchy is implied by
  position rather than stated by offsets

pyusb is used only as a thin path to libusb. It never parses anything.

## Running it

```sh
make deps      # create .venv and install pyusb
make check     # verify interpreter arch + libusb backend is reachable
make run       # python main.py
```

`make check` matters on Apple Silicon: an x86 interpreter under Rosetta will not
find the arm64 Homebrew libusb.

### With and without hardware

`main.py` currently calls `device_strings()`, which needs a device plugged in and
has its VID/PID hardcoded — edit the call in `main()` to point at your own.

`tree_output()` runs entirely from captured fixtures in `tests/fixtures/`, so it
works with nothing attached and pyusb uninstalled. Call it from `main()` instead
if you have no hardware.

Fixtures are `.bin` files of raw descriptor bytes, named `<vid>_<pid>_device.bin`
and `<vid>_<pid>_device_config.bin`. `get_config_descriptor()` re-captures them.

### macOS note

Homebrew's `lsusb` is a `system_profiler` wrapper, not the real utility, so it
cannot be used as a reference implementation. Use `ioreg` instead:

```sh
ioreg -r -c IOUSBHostDevice -l
```

Details and gotchas are in LSUSB.md, checkpoint 7.

## Implemented

- **Transport** (`myusb/transport.py`) — device enumeration, and hand-built
  `GET_DESCRIPTOR` control transfers for device, configuration and string
  descriptors. The configuration fetch does the two-step peek-then-refetch that
  a 16-bit `wTotalLength` requires.
- **Descriptors** (`myusb/descriptors.py`) — dataclasses for device,
  configuration, interface, endpoint, string and unknown descriptors, each
  parsing its own bytes. Decoded properties for BCD versions, endpoint direction
  and transfer type.
- **The walk** (`walk_device_config`) — dispatches on `bDescriptorType` through
  a parser table, guards against zero lengths and out-of-blob lengths, and keeps
  unrecognised descriptors raw rather than discarding them.
- **Tree building** (`myusb/tree.py`) — turns the flat descriptor stream into
  config → interface → endpoint nesting, attaching class-specific descriptors to
  whichever node they followed.
- **Rendering** (`myusb/render.py`) — indented output with decoded class names,
  power in mA, and inline warnings when a device's own `bNumInterfaces` or
  `bNumEndpoints` disagrees with what the blob actually contained.
- **Strings** — LANGID table negotiation, UTF-16LE decoding, the `index == 0`
  "no such string" sentinel, and stripping the NUL padding some devices append.

Verified against five devices: a USB-Ethernet adapter, a USB audio device, a
gaming mouse and two hubs. Parsing them surfaced real edge cases — USB Audio 1.0
endpoint descriptors are 9 bytes rather than the standard 7, alternate settings
mean `bNumInterfaces` is smaller than the descriptor count, and one device pads
its manufacturer string with six NULs.

## TODO

Checkpoints 0–5 are complete. Checkpoint 6 is nearly done; checkpoint 7 has not
been started.

**Checkpoint 6 — strings**

- [ ] Catch `usb.core.USBError` and print `<claimed by OS>` instead of crashing,
      so one inaccessible device does not end the run. This is the last item
      blocking the checkpoint.

**Checkpoint 7 — rendering**

- [ ] Resolve `iConfiguration` and `iInterface`, not just the three device-level
      strings. Build a `dict[int, str]` up front and pass it into
      `render_configs` so the renderer stays a pure function of its inputs and
      keeps working offline.
- [ ] Render the device descriptor itself — `main.py` currently prints either
      strings or the config tree, never a whole device the way `lsusb -v` does.
- [ ] Capture string fixtures alongside the existing binary ones and check them
      against `ioreg`.

**Known gaps**

- No test suite. `tests/` holds fixtures only, so `make test` collects nothing.
- Only configuration 0 is ever fetched. The Ethernet adapter reports
  `bNumConfigurations = 3`, so two are invisible.
- HID report descriptors are captured but not parsed.

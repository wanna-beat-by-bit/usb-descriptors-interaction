# Project 0 — `lsusb` from scratch

**Write your own `lsusb -v` in Python, decoding raw USB descriptor bytes against the
USB 2.0 spec.**

Companion to [`LOW-LEVEL.md`](LOW-LEVEL.md). This is the zero-hardware warm-up you do
while parts ship.

---

## Why this project exists

In **Project 2 (OpenBridge)** you will hand-build these exact byte arrays in C, and a
host OS will silently judge them. Nothing prepares you for *writing* a descriptor like
having taken forty of them *apart* first.

When enumeration fails and `lsusb` shows nothing, the question is always "which field in
my descriptor is wrong?" — and you can only answer that if you know what a healthy
descriptor looks like. That instinct is what you're buying here.

Secondary payoff: this is a **binary format parser**, which is the same skill as
Project 3's trace parsing, Project 4's firmware image structure, and Project 5's FAT32
work. Same muscle, four times.

**Time:** 2 days (~8–12 h). **Difficulty:** 2/5.

---

## The one rule

`pyusb` will happily hand you parsed objects — `dev.idVendor`, `cfg.interfaces()`,
`ep.bEndpointAddress`. **Do not use them.**

You use `pyusb` for exactly two things:

1. Listing what's on the bus
2. Sending a raw control transfer and getting `bytes` back

Everything after that is yours. If you find yourself reading an attribute off a `pyusb`
object, you've skipped the project.

> This is the same discipline as `LOW-LEVEL.md`'s "you never called a function you
> didn't write." Start it now, while the project is small enough that it's free.

---

## Setup

```bash
brew install libusb
brew install lsusb          # the reference implementation, for checking your work

mkdir -p ~/Documents/programming/my/pico-drivers/lsusb
cd ~/Documents/programming/my/pico-drivers/lsusb
python3 -m venv .venv
source .venv/bin/activate
pip install pyusb
```

Suggested layout — small, but start it as a real package:

```
lsusb/
├── README.md
├── myusb/
│   ├── __init__.py
│   ├── spec.py         # constants: descriptor types, class codes, transfer types
│   ├── transport.py    # the ONLY file that imports pyusb
│   ├── descriptors.py  # THE artifact — your parsers
│   └── render.py       # pretty-printing
├── main.py
└── tests/
    ├── fixtures/       # captured raw descriptor bytes (see Checkpoint 2)
    └── test_parse.py
```

Keeping `pyusb` confined to `transport.py` matters: it means your parsers take `bytes`
and return data, so they're testable offline with no hardware attached. You'll want that
in Project 2 when your firmware's descriptors are the thing under test.

---

## The algorithm, in one paragraph

Ask a device for its descriptors via a control transfer. Every descriptor, of every
type, begins with the same two bytes: `bLength` and `bDescriptorType`. So parsing is
always the same loop — read `bLength`, read `bDescriptorType`, dispatch to a parser for
that type, advance the cursor by `bLength`, repeat until you run out of buffer. That's
it. That's the whole design. Unknown descriptor types are not an error; you skip
`bLength` bytes and keep going.

---

# Checkpoints

Do these in order. Each one has a **done when** you can actually verify. Don't move on
until it's green.

---

## Checkpoint 0 — See something, anything

**Goal:** prove your Python can see the USB bus at all.

Enumerate all devices and print the vendor and product ID of each as `04b4:8613`-style
hex. Use `usb.core.find(find_all=True)`. For *this checkpoint only*, reading
`dev.idVendor` / `dev.idProduct` is allowed — you'll replace it in Checkpoint 3.

**Done when:** you get a list of several devices, and the count roughly matches what
`system_profiler SPUSBDataType` shows.

**If stuck:**
- Nothing found at all → `brew install libusb` didn't happen, or your venv isn't active.
- On Apple Silicon, confirm the Python you're running is arm64
  (`python3 -c "import platform; print(platform.machine())"` → `arm64`).
- You'll see fewer devices than you expect. Internal Apple devices are often hidden.
  Plug in a USB hub or a keyboard to have something real to look at.

---

## Checkpoint 1 — Your first raw control transfer

**Goal:** get 18 raw bytes out of a device with your own hand-built request.

This is the important moment of day one. You're constructing a USB SETUP packet by hand
— the same eight bytes your firmware will have to *parse* in Project 2.

```python
data = dev.ctrl_transfer(
    bmRequestType = 0x80,          # direction=IN, type=standard, recipient=device
    bRequest      = 0x06,          # GET_DESCRIPTOR
    wValue        = (0x01 << 8) | 0,   # descriptor type 0x01 (DEVICE), index 0
    wIndex        = 0,
    data_or_wLength = 18,
)
```

Print it as hex. Study the eight arguments until each one makes sense — you are going to
implement the other side of this exact call in C.

**Done when:** you print 18 bytes, `data[0] == 18` and `data[1] == 1`.

**If stuck:**
- `USBError: Access denied` / `Operation not permitted` → the macOS kernel has claimed
  that device (keyboards, trackpads, mass storage). **This is expected and it is the
  lesson** — see `LOW-LEVEL.md` Appendix B. Wrap it in `try/except usb.core.USBError`,
  print `<claimed by OS>`, and move to the next device. Some device on your bus will
  work; hubs usually do.
- Short read → ask for 18 and accept fewer; some devices are quirky. Handle it.

---

## Checkpoint 2 — Save fixtures, get off the hardware

**Goal:** capture real descriptor bytes to disk so you can develop without a device.

Dump the raw bytes from Checkpoint 1 for every device that answers, into
`tests/fixtures/` as hex strings or `.bin` files. Name them
`vid_pid_device.bin`.

Do the same at the end of Checkpoint 4 for config descriptors.

**Why now:** parsers you can test offline are parsers you can test *fast*. This one
habit will save you real time in Project 2, when the device under test is your own
half-working firmware and re-flashing takes 30 seconds.

**Done when:** you can run a script with all USB devices unplugged and still parse
something.

---

## Checkpoint 3 — Parse the device descriptor

**Goal:** turn those 18 bytes into named fields, by hand.

Write `parse_device_descriptor(data: bytes) -> dict` (or a `@dataclass` — nicer). Use
`struct.unpack_from` with **explicit little-endian** format strings.

### Device descriptor — type `0x01`, 18 bytes

| Offset | Size | Field | Notes |
|---|---|---|---|
| 0 | 1 | `bLength` | always 18 |
| 1 | 1 | `bDescriptorType` | always 0x01 |
| 2 | 2 | `bcdUSB` | BCD — see below |
| 4 | 1 | `bDeviceClass` | 0x00 = "see interface" |
| 5 | 1 | `bDeviceSubClass` | |
| 6 | 1 | `bDeviceProtocol` | |
| 7 | 1 | `bMaxPacketSize0` | EP0 size: 8, 16, 32 or 64 |
| 8 | 2 | `idVendor` | |
| 10 | 2 | `idProduct` | |
| 12 | 2 | `bcdDevice` | BCD |
| 14 | 1 | `iManufacturer` | *index* into string table, not a string |
| 15 | 1 | `iProduct` | |
| 16 | 1 | `iSerialNumber` | |
| 17 | 1 | `bNumConfigurations` | |

**BCD decoding.** `bcdUSB = 0x0200` means USB **2.00**, not 512. Each nibble is a
decimal digit:

```
major =  value >> 8
minor = (value >> 4) & 0x0F
sub   =  value       & 0x0F
```

So `0x0110` → `1.10`. Write a helper and use it for `bcdDevice` too. Getting this wrong
and printing "USB 512" is a rite of passage — do it once, then fix it.

**Naming discipline.** Use the spec's field names *exactly*, including the Hungarian
prefixes (`bLength`, `wTotalLength`, `bcdUSB`). They look ugly. Use them anyway: when
you're cross-referencing the spec PDF at 1 a.m., one canonical name per field is the
difference between fast and miserable. This is the same rule as `LOW-LEVEL.md`'s "one
canonical name per register."

**Done when:** your parsed `idVendor:idProduct` matches `lsusb` for a device, and
`bcdUSB` prints as a version like `2.00`.

---

## Checkpoint 4 — Fetch the configuration tree

**Goal:** get the whole descriptor tree in one buffer. Requires a two-step request.

The config descriptor itself is 9 bytes, but a `GET_DESCRIPTOR(CONFIGURATION)` returns
the config descriptor **followed by all its interface, endpoint, and class-specific
descriptors concatenated**. You don't know how big that is until you've read it. So:

1. Request **9 bytes** with `wValue = (0x02 << 8) | 0`.
2. Parse `wTotalLength` at offset 2.
3. Request again, this time asking for `wTotalLength` bytes.

Now you have the full blob.

### Configuration descriptor — type `0x02`, 9 bytes

| Offset | Size | Field | Notes |
|---|---|---|---|
| 0 | 1 | `bLength` | 9 |
| 1 | 1 | `bDescriptorType` | 0x02 |
| 2 | 2 | `wTotalLength` | **the whole tree**, not just this descriptor |
| 4 | 1 | `bNumInterfaces` | |
| 5 | 1 | `bConfigurationValue` | the value you'd pass to SET_CONFIGURATION |
| 6 | 1 | `iConfiguration` | string index |
| 7 | 1 | `bmAttributes` | bit 7 always 1; bit 6 self-powered; bit 5 remote wakeup |
| 8 | 1 | `bMaxPower` | **in 2 mA units** — multiply by 2 for mA |

`bMaxPower = 50` means 100 mA. Another classic off-by-2x.

**Done when:** `wTotalLength` is bigger than 9 (usually 30–200), and your second
transfer returns exactly that many bytes. Save it as a fixture.

---

## Checkpoint 5 — The descriptor walk

**Goal:** the core loop. This is the heart of the project.

Write a function that takes the full config blob and walks it:

```
cursor = 0
while cursor < len(blob):
    bLength         = blob[cursor]
    bDescriptorType = blob[cursor + 1]

    if bLength == 0:
        raise ValueError("zero-length descriptor")   # else: infinite loop

    chunk = blob[cursor : cursor + bLength]
    dispatch on bDescriptorType:
        0x02 -> parse_configuration(chunk)
        0x04 -> parse_interface(chunk)
        0x05 -> parse_endpoint(chunk)
        else -> record as unknown, keep the raw hex

    cursor += bLength
```

**Guard the zero-length case.** A malformed or truncated descriptor with `bLength == 0`
will spin your loop forever. Handle it explicitly. This is `LOW-LEVEL.md`'s "bounded,
defensive parsing of untrusted structures" arriving early — a USB device is untrusted
input, and one day you'll be the device sending malformed bytes.

### Interface descriptor — type `0x04`, 9 bytes

| Offset | Size | Field |
|---|---|---|
| 0 | 1 | `bLength` (9) |
| 1 | 1 | `bDescriptorType` (0x04) |
| 2 | 1 | `bInterfaceNumber` |
| 3 | 1 | `bAlternateSetting` |
| 4 | 1 | `bNumEndpoints` |
| 5 | 1 | `bInterfaceClass` |
| 6 | 1 | `bInterfaceSubClass` |
| 7 | 1 | `bInterfaceProtocol` |
| 8 | 1 | `iInterface` |

### Endpoint descriptor — type `0x05`, 7 bytes

| Offset | Size | Field |
|---|---|---|
| 0 | 1 | `bLength` (7) |
| 1 | 1 | `bDescriptorType` (0x05) |
| 2 | 1 | `bEndpointAddress` |
| 3 | 1 | `bmAttributes` |
| 4 | 2 | `wMaxPacketSize` |
| 6 | 1 | `bInterval` |

**Bitfields to decode — no magic numbers, define these as named constants in `spec.py`:**

`bEndpointAddress`:
- bits 3:0 → endpoint number
- bit 7 → direction: `0` = OUT (host→device), `1` = IN (device→host)
- render as `EP 2 IN` / `EP 1 OUT`

`bmAttributes` bits 1:0 → transfer type:

| Value | Type |
|---|---|
| 0b00 | Control |
| 0b01 | Isochronous |
| 0b10 | **Bulk** |
| 0b11 | **Interrupt** |

Bulk and Interrupt are the two you'll implement in Project 2. Note which real devices
on your bus use which.

**Done when:** for a multi-interface device (a webcam or hub is ideal), you print a
correct nested tree: config → interfaces → their endpoints. The endpoint count under
each interface should match that interface's `bNumEndpoints`.

---

## Checkpoint 6 — Strings, and learning what macOS won't let you do

**Goal:** turn `iManufacturer` / `iProduct` indices into actual text.

String descriptors are type `0x03` and need two requests:

1. **Index 0** returns the supported **language IDs**, not a string. Body is an array of
   16-bit LANGIDs. Take the first — almost always `0x0409` (US English).
2. Then request index *N* with `wIndex = <that LANGID>`.

Layout: `bLength`, `bDescriptorType (0x03)`, then `bLength - 2` bytes of **UTF-16LE**.

```python
text = chunk[2:bLength].decode('utf-16-le')
```

Index `0` in any of the `i*` fields means "no string" — don't request it.

**This is where macOS bites.** Reading strings needs an actual `open()` of the device,
and the kernel has claimed anything HID or mass-storage. Expect failures. Catch them,
print `<claimed by OS>`, continue.

That constraint is exactly why `LOW-LEVEL.md` decided your Pico must be vendor-class
`0xFF` — you're now feeling the reason firsthand rather than taking it on faith.

**Done when:** you print at least one real manufacturer string, and claimed devices
degrade gracefully instead of crashing your program.

---

## Checkpoint 7 — Render, and check against the reference

**Goal:** output that matches `lsusb -v`.

Add a class-code lookup so `0x03` prints as `Human Interface Device` rather than `3`:

| Code | Class |
|---|---|
| `0x00` | (defined at interface level) |
| `0x01` | Audio |
| `0x02` | Communications (CDC) |
| `0x03` | Human Interface Device (HID) |
| `0x07` | Printer |
| `0x08` | Mass Storage |
| `0x09` | Hub |
| `0x0B` | Smart Card |
| `0x0E` | Video |
| `0xE0` | Wireless (Bluetooth) |
| `0xEF` | Miscellaneous |
| **`0xFF`** | **Vendor-specific ← what you'll build in Project 2** |

Then diff your output against the real thing:

```bash
lsusb -v -d 05ac:8103 > /tmp/ref.txt
python main.py --device 05ac:8103 > /tmp/mine.txt
diff /tmp/ref.txt /tmp/mine.txt
```

Don't chase byte-identical formatting — that's busywork. Chase **identical field
values**.

### ⚠️ On macOS, `lsusb` is not a reference implementation

The recipe above is a Linux instruction. Homebrew's `lsusb` is a bash script that
scrapes `system_profiler`; its entire `-v` implementation is one line:

```bash
verbose () { system_profiler SPUSBDataType; }
```

It never issues a control transfer. It knows VID, PID, speed and location — and
nothing else. There is no config descriptor, no interfaces, no endpoints in its
output, so there is nothing to diff your tree against.

**Use `ioreg` instead.** It reads the IOKit registry, which the kernel populated from
the very descriptors you are parsing:

```bash
# Every interface the kernel enumerated, with the fields you decode in Checkpoint 5
ioreg -r -c IOUSBHostInterface -l | grep -E '^\+-o|bInterfaceNumber|bAlternateSetting|bNumEndpoints|bInterfaceClass|idVendor|idProduct'

# Device-level view: bcdUSB, bMaxPacketSize0, bNumConfigurations, string descriptors
ioreg -r -c IOUSBHostDevice -l

# Endpoint properties (address, transfer type, max packet size)
ioreg -r -c IOUSBHostPipe -l
```

`-r` roots the output at matching objects; without it, a query that matches nothing
dumps the whole registry and looks like it worked.

Two things to know before you trust the output:

- **`ioreg` prints decimal, your parser prints hex.** `"idVendor" = 3468` is
  `0x0D8C`. Convert before concluding you have a bug.
- **`ioreg` shows only the *active* alternate setting.** A device whose config blob
  carries six interface descriptors may show four `IOUSBHostInterface` nodes, all at
  `bAlternateSetting = 0`. That is not a mismatch — alternates you did not select are
  simply not instantiated. Your walk sees every descriptor in the blob; `ioreg` sees
  the ones currently in use. For alt settings, hand-decode the fixture against the
  spec tables instead.

For a blob of 25–70 bytes, hand-decoding against §9.6 is genuinely the fastest check
available, and it is the skill this project is actually selling.

**Done when:** every field value matches for at least one device with multiple
interfaces and at least one bulk or interrupt endpoint.

---

## 🎉 That's the project

Ship it there. Everything below is optional.

---

## Stretch goals, in order of value

1. **Add `pytest` tests over your fixtures.** Real tests, no hardware. This is the habit
   that carries into `tests/test_protocol.py` in the OpenBridge repo.
2. **Handle a malformed descriptor deliberately.** Truncate a fixture, feed it in,
   confirm you get a clean error instead of a crash or a hang.
3. **Parse class-specific descriptors** — HID (`0x21`) or CDC (`0x24`) — instead of just
   hex-dumping the unknowns. Good practice at "the spec keeps going deeper."
4. **Emit a C header.** Take a parsed device and generate the `const uint8_t
   device_descriptor[] = { ... }` array that would recreate it. You have now written a
   tool that generates Project 2's firmware code, which is a genuinely nice place to be.

---

## Cheat sheet

**Control transfer for any descriptor:**

| Param | Value |
|---|---|
| `bmRequestType` | `0x80` (IN, standard, device) |
| `bRequest` | `0x06` (GET_DESCRIPTOR) |
| `wValue` | `(type << 8) \| index` |
| `wIndex` | `0`, or LANGID for strings |
| `wLength` | how many bytes you want |

**Descriptor types:**

| Value | Type | Size |
|---|---|---|
| `0x01` | Device | 18 |
| `0x02` | Configuration | 9 (+ tree) |
| `0x03` | String | variable |
| `0x04` | Interface | 9 |
| `0x05` | Endpoint | 7 |

**Universal truth:** byte 0 is always `bLength`, byte 1 is always `bDescriptorType`.

**Everything multi-byte is little-endian.** Always `<` in `struct` format strings. Be
explicit even when the default would work — you'll be glad in Project 5, where
endianness discipline is the whole game.

---

## Traps, collected

| Trap | Symptom | Fix |
|---|---|---|
| BCD read as int | "USB version 512" | nibble-decode `bcdUSB` |
| `bMaxPower` units | device claims 50 mA, `lsusb` says 100 | multiply by 2 |
| Single-step config fetch | truncated tree, missing endpoints | fetch 9 bytes, read `wTotalLength`, refetch |
| `bLength == 0` | program hangs | explicit guard in the walk loop |
| Big-endian unpack | nonsense VID/PID | `<` in every format string |
| Strings are indices | `iProduct` prints `2` | it *is* 2 — that's an index, go fetch it |
| Claimed device | `USBError: Access denied` | expected on macOS; catch and continue |
| Index 0 string | garbage text | index 0 is the LANGID table, not a string |

---

## Reference

- **USB 2.0 specification**, chapter 9 ("USB Device Framework") — the only chapter you
  need. Descriptor layouts are in §9.6, standard requests in §9.4.
  Free at [usb.org/documents](https://www.usb.org/documents).
- `ioreg -r -c IOUSBHostInterface -l` — **the practical reference on macOS.** See the
  callout in Checkpoint 7 for why, and for the two gotchas (decimal output, active
  alternate setting only).
- `system_profiler SPUSBDataType` — macOS's own view, useful as a sanity check. May
  return nothing depending on how it's invoked; `ioreg` is the more reliable of the two.
- `lsusb -v` — the reference output you're matching *on Linux*. The Homebrew build is a
  `system_profiler` wrapper and cannot show descriptors.

Chapter 9 is the document you'll live inside during Project 2. Getting comfortable with
it now, on a task where failure is a Python traceback instead of silence, is the entire
point of this project.



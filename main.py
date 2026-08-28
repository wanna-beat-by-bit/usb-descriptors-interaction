from myusb.descriptors import USBDeviceDescriptor, walk_device_config, USBStringDescriptor
from myusb.render import render_configs
from myusb.tree import build_tree
from myusb.transport import usb_device, string_descriptor, langids, device_descriptor
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
FIXTURES_DIR = PROJECT_ROOT / "tests" / "fixtures"

    # device_strings(0x05e3, 0x0610)

def main():
    print('start')
    device_strings(0x0d8c, 0x016c)

def device_strings(idVendor: int, idProduct: int):
    device = usb_device(idVendor, idProduct) # hardcoded

    # The language table has to come first: every text request must name a
    # language, and this is the only way to learn one the device accepts.
    languages = langids(device)
    print("langids:", ", ".join(f"0x{lid:04x}" for lid in languages))

    langid = languages[0]
    descriptor = USBDeviceDescriptor.from_bytes(device_descriptor(device))
    for label, index in [
        ("iManufacturer", descriptor.iManufacturer),
        ("iProduct", descriptor.iProduct),
        ("iSerialNumber", descriptor.iSerialNumber),
    ]:
        # Index 0 is the "no such string" sentinel. Asking for it would return
        # the LANGID table, which decodes to garbage rather than failing.
        if index == 0:
            print(f"{label}: -")
            continue
        desc = USBStringDescriptor.from_bytes(string_descriptor(device, index, langid))
        # print(f"{label}: {raw[2:raw[0]].decode('utf-16-le')!r}")
        print(f"{label}: {desc.text!r}")


def tree_output():
    """Render every captured fixture as a config -> interface -> endpoint tree.

    Reads only from disk, so this runs with nothing plugged in and pyusb
    uninstalled -- transport.py is never imported.
    """
    for path in sorted(FIXTURES_DIR.glob("*_device_config.bin")):
        vid, pid, *_ = path.stem.split("_")
        print(f"=== {vid}:{pid} ===")

        config = descriptor_from_path(path)
        tree = build_tree(walk_device_config(config))
        print(render_configs(tree))
        print()

def get_config_descriptor():
    """Re-capture config fixtures from live hardware.

    transport.py is imported here rather than at module scope so that main()
    stays runnable without pyusb or libusb installed.
    """
    from myusb.transport import config_device_descriptors, usb_device

    device_ids = [
        (0x0b95, 0x1790),
        (0x0d8c, 0x016c),
        (0x04a5, 0x8004),
        (0x05e3, 0x0610),
        (0x05e3, 0x0626),
    ]
    for d_id in device_ids:
        device = usb_device(d_id[0], d_id[1])
        path = FIXTURES_DIR / f"{d_id[0]:04x}_{d_id[1]:04x}_device_config.bin"
        config = config_device_descriptors(device)
        export(path, config)

def output_descriptors():
    device_paths = [
        "0b95_1790_device.bin",
        "0d8c_016c_device.bin",
        "04a5_8004_device.bin",
        "05e3_0610_device.bin",
        "05e3_0626_device.bin",
    ]
    for dp in device_paths:
        dd = descriptor_from_path(FIXTURES_DIR / dp)
        descriptor = USBDeviceDescriptor.from_bytes(dd)
        print(f"{descriptor.idVendor:04x}:{descriptor.idProduct:04x}")

def export(fpath: Path, resp: bytes) -> Path:
    """ Exports bytes to file on specified path """
    FIXTURES_DIR.mkdir(parents=True, exist_ok=True)
    _ = fpath.write_bytes(resp)
    return fpath


def descriptor_from_path(fpath: Path) -> bytes:
    """ Imports bytes to file on specified path """
    return fpath.read_bytes()
    
if __name__=="__main__":
    main()

from myusb.transport import usb_devices,usb_device,  device_descriptor, config_device_descriptors, walk_device_config
from myusb.descriptors import USBDeviceDescriptor
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
FIXTURES_DIR = PROJECT_ROOT / "tests" / "fixtures"

def main():
    config = descriptor_from_path(FIXTURES_DIR / "0b95_1790_device_config.bin")
    all_descriptors = walk_device_config(config)
    


def get_config_descriptor():
    vid, pid = 0x0b95, 0x1790
    mouse = usb_device(vid, pid)
    path = FIXTURES_DIR / "0b95_1790_device_config.bin"
    config = config_device_descriptors(mouse)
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

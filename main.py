from myusb.transport import usb_devices, device_descriptor
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
FIXTURES_DIR = PROJECT_ROOT / "tests" / "fixtures"

def main():
    for d in usb_devices():
        info =  device_descriptor(d)
        vid = info[8] | (info[9] << 8)
        pid = info[10] | (info[11] << 8)
        fpath = FIXTURES_DIR / f"{vid:04x}_{pid:04x}_device.bin"
        _ = export(fpath, info)

def export(fpath: Path, resp: bytes) -> Path:
    """ Saves bytes to path """
    FIXTURES_DIR.mkdir(parents=True, exist_ok=True)
    _ = fpath.write_bytes(resp)
    return fpath

if __name__=="__main__":
    main()

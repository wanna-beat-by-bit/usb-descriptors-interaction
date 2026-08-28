from enum import IntEnum

def bcd_to_str(bcd: int) -> str:
    return f"{bcd >> 8:x}.{bcd & 0xFF:02x}"


class DescriptorType(IntEnum):
    Device = 0x01
    Config = 0x02
    String = 0x03
    Interface = 0x04
    Endpoint = 0x05
    # Not parsed, but common enough in real blobs to be worth naming when the
    # walk files them as unknown.
    InterfaceAssociation = 0x0B
    HID = 0x21
    CSInterface = 0x24          # class-specific interface (CDC, audio)
    CSEndpoint = 0x25           # class-specific endpoint
    SuperSpeedCompanion = 0x30


def descriptor_type_name(value: int) -> str:
    """Human name for a bDescriptorType, falling back to hex for the truly unknown."""
    try:
        return DescriptorType(value).name
    except ValueError:
        return f"0x{value:02x}"


# Device and interface class codes (USB-IF assigned).
CLASS_NAMES = {
    0x00: "(defined at interface level)",
    0x01: "Audio",
    0x02: "Communications (CDC)",
    0x03: "Human Interface Device (HID)",
    0x05: "Physical",
    0x07: "Printer",
    0x08: "Mass Storage",
    0x09: "Hub",
    0x0A: "CDC Data",
    0x0B: "Smart Card",
    0x0E: "Video",
    0xE0: "Wireless (Bluetooth)",
    0xEF: "Miscellaneous",
    0xFE: "Application Specific",
    0xFF: "Vendor-specific",
}


def class_name(code: int) -> str:
    return CLASS_NAMES.get(code, "Unknown")


TRANSFER_TYPE_MASK = 0b0000_0011

class TransferType(IntEnum):
    Control = 0x00
    Isochronous = 0x01
    Bulk = 0x02
    Interrupt = 0x03

ENDPOINT_NUMBER_MASK = 0b0000_1111
ENDPOINT_DIRECTION_MASK = 0b1000_0000

# Configuration bmAttributes: bit 7 is reserved and always 1.
CONFIG_SELF_POWERED_MASK = 0b0100_0000
CONFIG_REMOTE_WAKEUP_MASK = 0b0010_0000

# bMaxPower is expressed in 2 mA units.
MAX_POWER_UNIT_MA = 2

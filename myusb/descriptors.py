from dataclasses import dataclass
import struct
from myusb.spec import DescriptorType, ENDPOINT_DIRECTION_MASK, ENDPOINT_NUMBER_MASK, TRANSFER_TYPE_MASK, TransferType, bcd_to_str, descriptor_type_name

@dataclass(frozen=True)
class USBDeviceDescriptor:
    bLength: int
    bDescriptorType: int
    bcdUSB: int
    bDeviceClass: int
    bDeviceSubClass: int
    bDeviceProtocol: int
    bMaxPacketSize0: int
    idVendor: int
    idProduct: int
    bcdDevice: int
    iManufacturer: int
    iProduct: int
    iSerialNumber: int
    bNumConfigurations: int
    @classmethod
    def from_bytes(cls, data: bytes) -> "USBDeviceDescriptor":
        parsed = struct.unpack_from("<BBHBBBBHHHBBBB", data)
        return cls(*parsed)
    @property
    def usb_version(cls) -> str:
        return bcd_to_str(cls.bcdUSB)

@dataclass
class USBConfigurationDescriptor:
    bLength: int
    bDescriptorType: int
    wTotalLength: int
    bNumInterfaces: int
    bConfigurationValue: int
    iConfiguration: int
    bmAttributes: int
    bMaxPower: int

    @classmethod
    def from_bytes(cls, data: bytes) -> "USBConfigurationDescriptor":
        descriptor = struct.unpack_from("<BBHBBBBB", data)
        return cls(*descriptor)

@dataclass
class USBInterfaceDescriptor:
    bLength: int
    bDescriptorType: int
    bInterfaceNumber: int
    bAlternateSetting: int
    bNumEndpoints: int
    bInterfaceClass: int
    bInterfaceSubClass: int
    bInterfaceProtocol: int
    iInterface: int
    
    @classmethod
    def from_bytes(cls, data: bytes) -> "USBInterfaceDescriptor":
        return cls(*(struct.unpack_from("<BBBBBBBBB", data)))



@dataclass
class USBEndpointDescriptor:
    bLength: int
    bDescriptorType: int
    bEndpointAddress: int
    bmAttributes: int
    wMaxPacketSize: int
    bInterval: int

    @classmethod
    def from_bytes(cls, data: bytes) -> "USBEndpointDescriptor":
        # unpack_from, not unpack: bLength may exceed the standard 7 bytes when
        # a class extends the descriptor. USB Audio 1.0 endpoints are 9, adding
        # bRefresh and bSynchAddress. Parse the standard prefix, ignore the rest.
        return cls(*(struct.unpack_from("<BBBBHB", data)))

    @property
    def endpoint_address(cls) -> tuple[int, bool]:
        return cls.bEndpointAddress & ENDPOINT_NUMBER_MASK, bool(cls.bEndpointAddress & ENDPOINT_DIRECTION_MASK)

    @property
    def transfer_type(cls) -> str:
        transfer = cls.bmAttributes & TRANSFER_TYPE_MASK 
        match transfer:
            case TransferType.Control:
                return "Control"
            case TransferType.Isochronous:
                return "Isochronous"
            case TransferType.Bulk:
                return "Bulk"
            case TransferType.Interrupt:
                return "Interrupt"
            case _:
                return "Unknown"

@dataclass
class USBUnknownDescriptor:
    # Byte 0 is always bLength and byte 1 always bDescriptorType, whatever the
    # type turns out to be. Keeping them as fields means every variant of
    # Descriptor exposes the same two, so callers can label one without
    # reaching back into raw.
    bLength: int
    bDescriptorType: int
    raw: bytes

    @classmethod
    def from_bytes(cls, data: bytes) -> "USBUnknownDescriptor":
        return cls(data[0], data[1], data)

@dataclass
class USBStringDescriptor:
    bLength: int
    bDescriptorType: str
    text: str

    @classmethod
    def from_bytes(cls, data: bytes) -> "USBStringDescriptor":
        bLength, bDescriptorType = struct.unpack_from("<BB", data)
        langs = data[2:bLength].decode("utf-16-le").rstrip("\x00")
        return cls(bLength, descriptor_type_name(bDescriptorType), langs)


# A descriptor stream is a discriminated union, tagged by bDescriptorType on the
# wire. These are the variants the config walk can produce; the device descriptor
# is not among them because it never appears inside a configuration blob.
type Descriptor = (
    USBConfigurationDescriptor
    | USBInterfaceDescriptor
    | USBEndpointDescriptor
    | USBUnknownDescriptor
)

# Dispatch table for the walk. Adding a descriptor type is one entry here plus
# its dataclass, rather than a new branch in the loop.
_PARSERS = {
    DescriptorType.Config: USBConfigurationDescriptor.from_bytes,
    DescriptorType.Interface: USBInterfaceDescriptor.from_bytes,
    DescriptorType.Endpoint: USBEndpointDescriptor.from_bytes,
}


def walk_device_config(config: bytes) -> list[Descriptor]:
    """Walk a configuration blob, yielding one parsed descriptor per chunk.

    Every descriptor begins with bLength and bDescriptorType, so the loop is
    always the same: read the length, dispatch on the type, advance. Unknown
    types are not an error -- they are kept raw and skipped over.

    Takes bytes and returns data, with no pyusb involved, so it is testable
    against the fixtures with no hardware attached.
    """
    cursor = 0
    descriptors: list[Descriptor] = []
    while cursor + 2 <= len(config):
        bLength = config[cursor]
        if bLength == 0:
            raise ValueError("zero length descriptor")  # avoid infinite loop
        if cursor + bLength > len(config):
            raise ValueError("descriptor length out of blob")
        bDescriptorType = config[cursor + 1]

        chunk = config[cursor: cursor + bLength]
        parser = _PARSERS.get(bDescriptorType, USBUnknownDescriptor.from_bytes)
        descriptors.append(parser(chunk))

        cursor += bLength

    return descriptors


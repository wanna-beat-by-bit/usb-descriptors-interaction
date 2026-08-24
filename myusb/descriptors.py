from dataclasses import dataclass
import struct 
from myusb.spec import bcd_to_str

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
        parsed = struct.unpack("<BBHBBBBHHHBBBB", data)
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
        descriptor = struct.unpack("<BBHBBBBB", data)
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
        return cls(*(struct.unpack("<BBBBBBBBB", data)))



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
        return cls(*(struct.unpack("<BBBBHB", data)))

    @property
    def endpoint_address(cls) -> tuple[int, bool]:
        return cls.bEndpointAddress & 0b0000_1111, bool(cls.bEndpointAddress & 0b1000_0000)

    @property
    def transfer_type(cls) -> str:
        direction = cls.bmAttributes & 0b0000_0011
        if direction == 0x00:
            return "Control"
        elif direction == 0x01:
            return "Isochronous"
        elif direction == 0x02:
            return "Bulk"
        elif direction == 0x03:
            return "Interrupt"
        return "Unknown"

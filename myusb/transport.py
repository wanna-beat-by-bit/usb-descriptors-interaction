from typing import Iterator, cast

import usb.core


def usb_devices() -> list[usb.core.Device]:
    """ USB devices currently running on machine. """
    return list(cast(Iterator[usb.core.Device], usb.core.find(find_all=True)))

def usb_device(idVendor: int, idProduct: int) -> usb.core.Device:
    return usb.core.find(idVendor=idVendor, idProduct=idProduct)

def device_descriptor(device: usb.core.Device) -> bytes:
    """ Creats device descriptor request to usb device """
    resp = device.ctrl_transfer(
       bmRequestType= 0x80,         # direction=IN, type=standard, recipient=device
       bRequest=0x06,               # GET_DESCRIPTOR
       wValue = (0x01 << 8) | 0,    # descriptor type 0x01 (DEVICE), index 0
       wIndex= 0,
       data_or_wLength=18,
    )
    return bytes(resp)


def config_device_descriptors(device: usb.core.Device) -> bytes:
    """ Make request to get and return device descriptor """
    head = device.ctrl_transfer(
       bmRequestType= 0x80,         # direction=IN, type=standard, recipient=device
       bRequest=0x06,               # GET_DESCRIPTOR
       wValue = (0x02 << 8) | 0,    # descriptor type 0x02 (CONFIGURATION), index 0
       wIndex= 0,
       data_or_wLength=9,           # Configuration is 9 bytes
    )
    cfg_desc_len = int.from_bytes(bytes(head[2:4]), "little")
    
    full =  device.ctrl_transfer(
       bmRequestType= 0x80,         # direction=IN, type=standard, recipient=device
       bRequest=0x06,               # GET_DESCRIPTOR
       wValue = (0x02 << 8) | 0,    # descriptor type 0x02 (CONFIGURATION), index 0
       wIndex= 0,
       data_or_wLength=cfg_desc_len,           # whole length of configuration
    )
    return bytes(full)

def string_descriptor(device: usb.core.Device, index: int, langid: int = 0) -> bytes:
    """ Fetch string descriptor `index`, in language `langid`.

    Index 0 is not text: it is the table of LANGIDs the device supports, and
    it takes langid=0 because no language is known yet. Every other index is
    UTF-16LE text and needs a langid taken from that table.
    """
    resp = device.ctrl_transfer(
       bmRequestType= 0x80,         # direction=IN, type=standard, recipient=device
       bRequest=0x06,               # GET_DESCRIPTOR
       wValue = (0x03 << 8) | index,    # descriptor type 0x03 (STRING)
       wIndex= langid,
       # bLength is one byte, so no string descriptor can exceed 255 and this
       # can never under-ask. No peek-then-refetch needed, unlike the config
       # descriptor with its 16-bit wTotalLength.
       data_or_wLength= 255,
    )

    return bytes(resp)


def langids(device: usb.core.Device) -> list[int]:
    """ The languages this device offers its strings in.

    Fetched once per device: string index 0 returns bLength, bDescriptorType,
    then (bLength - 2) / 2 little-endian LANGIDs.
    """
    table = string_descriptor(device, 0)
    bLength = table[0]

    languages = []
    # Start at 2 to skip the header, step by 2 because a LANGID is 16 bits,
    # and stop at bLength rather than len(table): wLength was 255, so anything
    # past bLength is not part of this descriptor.
    for offset in range(2, bLength, 2):
        languages.append(int.from_bytes(table[offset:offset + 2], "little"))
    return languages

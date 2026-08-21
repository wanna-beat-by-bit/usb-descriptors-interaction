from typing import Iterator, cast

import usb.core


def usb_devices() -> list[usb.core.Device]:
    """ USB devices currently running on machine. """
    return list(cast(Iterator[usb.core.Device], usb.core.find(find_all=True)))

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

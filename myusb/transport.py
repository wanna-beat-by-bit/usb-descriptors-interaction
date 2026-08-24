from typing import Iterator, cast
from typing import Any

import myusb.descriptors
import usb.core



def usb_devices() -> list[usb.core.Device]:
    """ USB devices currently running on machine. """
    return list(cast(Iterator[usb.core.Device], usb.core.find(find_all=True)))

def usb_device(idVendor: int, idProduct: int) -> usb.core.Device:
    return usb.core.find(idVendor=0x0b95, idProduct=0x1790)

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
    
def walk_device_config(config: bytes) -> list[Any]:
    cursor = 0
    descriptors = []
    while cursor + 2 <= len(config):
        bLength = config[cursor]
        if bLength == 0:
            raise ValueError("zero length descriptor") # avoid infinite loop
        if cursor + bLength > len(config):
            raise ValueError("descriptor length out of blob") # avoid infinite loop
        bDescriptorType = config[cursor + 1]

        
        chunk = config[cursor: cursor + bLength]
        if bDescriptorType == 0x02: # config descriptor
            descriptors.append(myusb.descriptors.USBConfigurationDescriptor.from_bytes(chunk))
        elif bDescriptorType == 0x04: # interface
            descriptors.append(myusb.descriptors.USBInterfaceDescriptor.from_bytes(chunk))
        elif bDescriptorType == 0x05: # endpoint
            descriptors.append(myusb.descriptors.USBEndpointDescriptor.from_bytes(chunk))
        
        cursor += bLength

    return descriptors

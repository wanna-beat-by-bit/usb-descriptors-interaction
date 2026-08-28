"""Reconstruct the config -> interface -> endpoint hierarchy from a flat walk.

USB encodes the tree positionally: there is no length field spanning an
interface's subtree and no offset table. A descriptor belongs to the most
recently seen parent, and the structure exists only in the ordering. So the
tree is rebuilt in one stateful pass over the list walk_device_config returns.
"""

from dataclasses import dataclass, field

from myusb.descriptors import (
    Descriptor,
    USBConfigurationDescriptor,
    USBEndpointDescriptor,
    USBInterfaceDescriptor,
)


@dataclass
class EndpointNode:
    descriptor: USBEndpointDescriptor
    # Descriptors trailing this endpoint, e.g. the SuperSpeed companion (0x30).
    extra: list[Descriptor] = field(default_factory=list)


@dataclass
class InterfaceNode:
    descriptor: USBInterfaceDescriptor
    endpoints: list[EndpointNode] = field(default_factory=list)
    # Class-specific descriptors sitting between the interface and its first
    # endpoint, e.g. HID (0x21) or the audio class descriptors.
    extra: list[Descriptor] = field(default_factory=list)


@dataclass
class ConfigNode:
    descriptor: USBConfigurationDescriptor
    interfaces: list[InterfaceNode] = field(default_factory=list)
    extra: list[Descriptor] = field(default_factory=list)


def build_tree(descriptors: list[Descriptor]) -> list[ConfigNode]:
    """Group a flat descriptor list into configs, interfaces and endpoints.

    Anything that is not a config, interface or endpoint is attached to the
    innermost node currently open, so companions land on their endpoint and
    class-specific descriptors land on their interface.
    """
    configs: list[ConfigNode] = []
    interface: InterfaceNode | None = None
    endpoint: EndpointNode | None = None

    for descriptor in descriptors:
        if isinstance(descriptor, USBConfigurationDescriptor):
            configs.append(ConfigNode(descriptor))
            interface = None
            endpoint = None
        elif isinstance(descriptor, USBInterfaceDescriptor):
            if not configs:
                raise ValueError("interface descriptor before any configuration")
            interface = InterfaceNode(descriptor)
            configs[-1].interfaces.append(interface)
            endpoint = None
        elif isinstance(descriptor, USBEndpointDescriptor):
            if interface is None:
                raise ValueError("endpoint descriptor before any interface")
            endpoint = EndpointNode(descriptor)
            interface.endpoints.append(endpoint)
        else:
            if endpoint is not None:
                endpoint.extra.append(descriptor)
            elif interface is not None:
                interface.extra.append(descriptor)
            elif configs:
                configs[-1].extra.append(descriptor)
            else:
                raise ValueError("descriptor before any configuration")

    return configs

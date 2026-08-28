"""Turn a descriptor tree into readable text.

This module owns presentation only: indentation, decoded bitfields and unit
conversion. Structure is tree.py's job, parsing is descriptors.py's. The one
piece of judgement here is that a claim the device makes about itself
(bNumEndpoints) is checked against what the blob actually contained, and a
mismatch is shown inline rather than raised -- a malformed descriptor is
something to see, not something to crash on.
"""

from myusb.descriptors import USBUnknownDescriptor
from myusb.spec import (
    CONFIG_REMOTE_WAKEUP_MASK,
    CONFIG_SELF_POWERED_MASK,
    MAX_POWER_UNIT_MA,
    class_name,
    descriptor_type_name,
)
from myusb.tree import ConfigNode, EndpointNode, InterfaceNode

INDENT = "  "


def render_configs(configs: list[ConfigNode]) -> str:
    """Render every configuration as an indented tree."""
    lines: list[str] = []
    for config in configs:
        lines.extend(_config_lines(config))
    return "\n".join(lines)


def _config_lines(node: ConfigNode) -> list[str]:
    descriptor = node.descriptor

    attributes = []
    if descriptor.bmAttributes & CONFIG_SELF_POWERED_MASK:
        attributes.append("self-powered")
    else:
        attributes.append("bus-powered")
    if descriptor.bmAttributes & CONFIG_REMOTE_WAKEUP_MASK:
        attributes.append("remote wakeup")

    # bNumInterfaces counts distinct interfaces; alternate settings each get
    # their own descriptor, so the descriptor count is >= the claimed count.
    distinct = {i.descriptor.bInterfaceNumber for i in node.interfaces}
    interfaces = _plural(len(distinct), "interface")
    if len(node.interfaces) > len(distinct):
        interfaces += f" ({len(node.interfaces)} descriptors incl. alternates)"

    power = f"{descriptor.bMaxPower * MAX_POWER_UNIT_MA} mA"

    lines = [
        f"Configuration {descriptor.bConfigurationValue}: "
        f"{interfaces}, {power}, {', '.join(attributes)}"
    ]

    if len(distinct) != descriptor.bNumInterfaces:
        lines.append(
            f"{INDENT}!! bNumInterfaces claims {descriptor.bNumInterfaces}, "
            f"found {len(distinct)}"
        )

    lines.extend(_extra_lines(node.extra, depth=1))
    for interface in node.interfaces:
        lines.extend(_interface_lines(interface))
    return lines


def _interface_lines(node: InterfaceNode) -> list[str]:
    descriptor = node.descriptor
    found = len(node.endpoints)

    header = (
        f"{INDENT}Interface {descriptor.bInterfaceNumber}, "
        f"alt {descriptor.bAlternateSetting}: "
        f"{class_name(descriptor.bInterfaceClass)} "
        f"(class 0x{descriptor.bInterfaceClass:02x}), "
        f"{_plural(found, 'endpoint')}"
    )
    # The checkpoint's done-when: what the interface claims must match what the
    # walk actually found under it.
    if found != descriptor.bNumEndpoints:
        header += f"  !! bNumEndpoints claims {descriptor.bNumEndpoints}"

    lines = [header]
    lines.extend(_extra_lines(node.extra, depth=2))
    for endpoint in node.endpoints:
        lines.extend(_endpoint_lines(endpoint))
    return lines


def _endpoint_lines(node: EndpointNode) -> list[str]:
    descriptor = node.descriptor
    number, is_in = descriptor.endpoint_address
    direction = "IN " if is_in else "OUT"

    lines = [
        f"{INDENT * 2}EP {number} {direction}  "
        f"{descriptor.transfer_type:<12} "
        f"wMaxPacketSize={descriptor.wMaxPacketSize:<5} "
        f"bInterval={descriptor.bInterval}"
    ]
    lines.extend(_extra_lines(node.extra, depth=3))
    return lines


def _extra_lines(extra: list, depth: int) -> list[str]:
    """Render descriptors the walk did not parse, labelled by type."""
    lines = []
    for descriptor in extra:
        name = descriptor_type_name(descriptor.bDescriptorType)
        line = (
            f"{INDENT * depth}- {name} "
            f"(0x{descriptor.bDescriptorType:02x}), {descriptor.bLength} bytes"
        )
        if isinstance(descriptor, USBUnknownDescriptor):
            line += f": {descriptor.raw.hex(' ')}"
        lines.append(line)
    return lines


def _plural(count: int, noun: str) -> str:
    return f"{count} {noun}" if count == 1 else f"{count} {noun}s"

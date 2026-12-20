"""Utility functions for Qolsys Panel Integration."""

import ipaddress

from homeassistant.components import network
from homeassistant.core import HomeAssistant


async def get_local_ip(hass: HomeAssistant) -> str:
    """Get Home Assistant Local IP address."""
    local_ip = ""
    adapters = await network.async_get_adapters(hass)
    for adapter in adapters:
        if adapter["default"]:
            for ip_info in adapter["ipv4"]:
                local_ip = ip_info["address"]

    return local_ip


async def get_local_ips(hass: HomeAssistant) -> dict[str, str]:
    """Get the host's IPv4 addresses, mapped to their network interface name.

    Only adapters enabled in Home Assistant's network settings are included:
    Home Assistant's zeroconf instance, which advertises the pairing service,
    only announces on those. This also leaves out Docker's internal bridges
    (docker0, hassio) that Core sees on host-networked installs. Default
    adapters come first, so the address auto-detection picks is near the top.
    Loopback and link-local addresses are skipped since the panel can't reach
    them.
    """
    local_ips: dict[str, str] = {}
    adapters = await network.async_get_adapters(hass)
    for adapter in sorted(adapters, key=lambda adapter: not adapter["default"]):
        if not adapter["enabled"]:
            continue
        for ip_info in adapter["ipv4"]:
            address = ipaddress.IPv4Address(ip_info["address"])
            if address.is_loopback or address.is_link_local:
                continue
            local_ips.setdefault(str(address), adapter["name"])

    return local_ips

"""Tests for the Qolsys Panel utilities."""

from unittest.mock import AsyncMock, patch

from custom_components.qolsys_panel.utils import get_local_ip, get_local_ips
from homeassistant.core import HomeAssistant

ADAPTERS_PATH = "custom_components.qolsys_panel.utils.network.async_get_adapters"


async def test_get_local_ip_returns_default_adapter(hass: HomeAssistant) -> None:
    """The default adapter's IPv4 address is returned."""
    adapters = [
        {"default": False, "ipv4": [{"address": "10.0.0.1"}]},
        {"default": True, "ipv4": [{"address": "192.168.1.9"}]},
    ]
    with patch(ADAPTERS_PATH, AsyncMock(return_value=adapters)):
        assert await get_local_ip(hass) == "192.168.1.9"


async def test_get_local_ip_no_default_adapter(hass: HomeAssistant) -> None:
    """With no default adapter, an empty string is returned."""
    adapters = [{"default": False, "ipv4": [{"address": "10.0.0.1"}]}]
    with patch(ADAPTERS_PATH, AsyncMock(return_value=adapters)):
        assert await get_local_ip(hass) == ""


async def test_get_local_ips_lists_usable_addresses(hass: HomeAssistant) -> None:
    """Only enabled adapters are listed, default first, minus loopback/link-local."""
    adapters = [
        {
            "name": "lo",
            "enabled": True,
            "default": False,
            "ipv4": [{"address": "127.0.0.1"}],
        },
        {
            "name": "eth1",
            "enabled": True,
            "default": False,
            "ipv4": [{"address": "10.0.20.2"}, {"address": "169.254.3.4"}],
        },
        {
            "name": "eth0",
            "enabled": True,
            "default": True,
            "ipv4": [{"address": "192.168.1.9"}],
        },
        {
            "name": "eth2",
            "enabled": True,
            "default": False,
            "ipv4": [{"address": "192.168.1.9"}],
        },
        {
            "name": "docker0",
            "enabled": False,
            "default": False,
            "ipv4": [{"address": "172.17.0.1"}],
        },
        {
            "name": "hassio",
            "enabled": False,
            "default": False,
            "ipv4": [{"address": "172.30.32.1"}],
        },
    ]
    with patch(ADAPTERS_PATH, AsyncMock(return_value=adapters)):
        assert await get_local_ips(hass) == {
            "192.168.1.9": "eth0",
            "10.0.20.2": "eth1",
        }

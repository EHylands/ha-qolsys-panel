"""Config flow for Qolsys Panel integration."""

from __future__ import annotations

import asyncio
from collections.abc import Mapping
import ipaddress
import logging
from pathlib import Path
import random
import re
from ssl import SSLError
from typing import Any

from qolsys_controller import qolsys_controller
from qolsys_controller.errors import QolsysConfigError, QolsysMqttError, QolsysSslError
import voluptuous as vol

from homeassistant.components import zeroconf
from homeassistant.config_entries import (
    SOURCE_REAUTH,
    SOURCE_RECONFIGURE,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.const import CONF_HOST, CONF_MAC, CONF_MODEL
from homeassistant.core import callback
from homeassistant.data_entry_flow import AbortFlow, section
from homeassistant.helpers.device_registry import format_mac
from homeassistant.helpers.selector import selector
from homeassistant.helpers.service_info.dhcp import DhcpServiceInfo

from .const import (
    CONF_IMEI,
    CONF_PLUGIN_IP,
    CONF_RANDOM_MAC,
    CONFIG_DIR,
    DEFAULT_ARM_CODE_REQUIRED,
    DEFAULT_DISARM_CODE_REQUIRED,
    DEFAULT_MOTION_SENSOR_DELAY,
    DEFAULT_MOTION_SENSOR_DELAY_ENABLED,
    DEFAULT_PEEK_IN_PICTURE,
    DEFAULT_TRIGGER_AUXILLIARY,
    DEFAULT_TRIGGER_FIRE,
    DEFAULT_TRIGGER_POLICE,
    DOMAIN,
    OPTION_ARM_CODE,
    OPTION_DISARM_CODE,
    OPTION_MOTION_SENSOR_DELAY,
    OPTION_MOTION_SENSOR_DELAY_ENABLED,
    OPTION_MQTT_COMMAND_TIMEOUT,
    OPTION_MQTT_QOS,
    OPTION_MQTT_TIMEOUT,
    OPTION_PEEK_IN_PICTURE,
    OPTION_TRIGGER_AUXILLIARY,
    OPTION_TRIGGER_FIRE,
    OPTION_TRIGGER_POLICE,
    SECTION_ADVANCED,
)
from .types import QolsysPanelConfigEntry
from .utils import get_local_ip, get_local_ips

_LOGGER = logging.getLogger(__name__)

# Loggers raised to DEBUG while a user-initiated config-flow session runs, so
# pairing and connection problems are captured. __init__ records their previous
# levels, the user-initiated entry steps (user / reconfigure / reauth) raise
# them to DEBUG, and async_remove restores them when the flow ends or aborts. A
# DHCP discovery of an already-configured panel aborts before reaching any of
# those steps, so it never raises the level; and even a real pairing flow
# returns logging to the configured level once it finishes.
_CONFIG_FLOW_DEBUG_LOGGERS = ("qolsys_controller", __name__)


# Format of PKI directories is a 12-character hex string (MAC address without colons).
_MAC_DIR_NAME_RE = re.compile(r"[0-9A-Fa-f]{12}")

# _try_connect error codes that mean a failed connection/pairing attempt (as opposed
# to fixable user input such as a bad host or an incomplete PKI selection).
_CONNECTION_FAILURE_ERRORS = {
    "authentication_failed",
    "cannot_connect",
    "configuration_error",
    "unknown",
}

# The controller uses mqtt_timeout as the MQTT keepalive, a 16-bit protocol field.
_MQTT_TIMEOUT_VALIDATOR = vol.All(vol.Coerce(int), vol.Range(min=1, max=65535))


class QolsysPanelConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Qolsys Panel."""

    VERSION = 1
    MINOR_VERSION = 0

    def __init__(self) -> None:
        """Init config flow."""
        # Record the loggers' current levels so async_remove can restore them
        # after a user-initiated step has raised them to DEBUG. Captured here (not
        # in those steps) so the baseline is read before any step can change it.
        self._saved_log_levels: dict[str, int] = {
            name: logging.getLogger(name).level for name in _CONFIG_FLOW_DEBUG_LOGGERS
        }

        self._data: dict[str, Any] = {}
        self._pki_list: list[str] = []
        self._QolsysPanel = qolsys_controller()
        self._config_directory = Path()
        self._error_placeholders: dict[str, str] = {}
        self._pairing_task: asyncio.Task[dict[str, str]] | None = None
        self._plugin_ip: str = ""
        self._pairing_port: int = 0

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: QolsysPanelConfigEntry,
    ) -> QolsysPanelOptionsFlowHandler:
        return QolsysPanelOptionsFlowHandler()

    def _enable_debug_logging(self) -> None:
        """Raise the integration loggers to DEBUG for a user-initiated flow.

        Called from the user-initiated entry steps (user / reconfigure / reauth),
        not __init__, so that a DHCP discovery flow which aborts because the panel
        is already configured never changes log levels. async_remove restores the
        levels recorded in __init__ when the flow ends. Uses orig_setLevel when
        present to bypass HA's logger-override guard.
        """
        for name in _CONFIG_FLOW_DEBUG_LOGGERS:
            logger = logging.getLogger(name)
            getattr(logger, "orig_setLevel", logger.setLevel)(logging.DEBUG)

    @callback
    def async_remove(self) -> None:
        """Restore the log levels recorded in __init__ when the flow is removed.

        HA calls this when the flow completes, aborts, or is otherwise removed,
        so the DEBUG bump applied by the user-initiated steps lasts only for the
        flow's lifetime. For a flow that never raised the level (e.g. a discovery
        flow that aborted), restoring to the recorded value is a harmless no-op.
        """
        for name, level in self._saved_log_levels.items():
            logger = logging.getLogger(name)
            getattr(logger, "orig_setLevel", logger.setLevel)(level)

    async def _async_get_pki_dir(self) -> list[str]:
        """Return a list of PKI directories (MAC addresses) in the config/pki directory."""
        pki_list: list[str] = []
        path = self._config_directory.joinpath("pki")

        def _scan() -> list[str]:
            if not path.exists():
                return []
            return [p.name for p in path.iterdir() if p.is_dir()]

        directories = await self.hass.async_add_executor_job(_scan)
        for d in directories:
            if not _MAC_DIR_NAME_RE.fullmatch(d):
                _LOGGER.debug("Ignoring non-MAC PKI directory: %s", d)
                continue
            pki_list.append(":".join(d[i : i + 2] for i in range(0, len(d), 2)))

        return pki_list

    async def _async_plugin_ip_field(
        self, plugin_ip: str | None
    ) -> dict[vol.Marker, Any]:
        """Return the form field for the IP address the panel connects to.

        Lists every IPv4 address on the host, preselecting ``plugin_ip`` (the
        stored choice) or else the default network interface's address. A custom
        value is accepted for setups where the right address isn't listed.
        """
        default = plugin_ip or await get_local_ip(hass=self.hass)
        options = [
            {"value": ip, "label": f"{ip} ({interface})"}
            for ip, interface in (await get_local_ips(self.hass)).items()
        ]
        return {
            vol.Required(CONF_PLUGIN_IP, default=default or vol.UNDEFINED): selector(
                {
                    "select": {
                        "options": options,
                        "multiple": False,
                        "custom_value": True,
                        "mode": "dropdown",
                    }
                }
            ),
        }

    def _set_plugin_ip(self, plugin_ip: str) -> dict[str, str]:
        """Validate and record the plugin IP for the next connection attempt."""
        self._error_placeholders = {}
        try:
            ipaddress.IPv4Address(plugin_ip)
        except ValueError:
            _LOGGER.error("Invalid Plugin IP: %s", plugin_ip)
            self._error_placeholders = {"plugin_ip": plugin_ip}
            return {"base": "invalid_plugin_ip"}

        self._data[CONF_PLUGIN_IP] = plugin_ip
        self._plugin_ip = plugin_ip
        return {}

    async def async_step_dhcp(
        self, discovery_info: DhcpServiceInfo
    ) -> ConfigFlowResult:
        """Handle discovery of a Qolsys Panel via DHCP."""
        mac = format_mac(discovery_info.macaddress)
        _LOGGER.debug(
            "DHCP discovery: host=%s hostname=%s raw_mac=%s formatted_mac=%s",
            discovery_info.ip,
            discovery_info.hostname,
            discovery_info.macaddress,
            mac,
        )

        # IQ2+ panels report their MAC with a trailing newline that
        # format_mac() cannot strip, so a configured entry may carry a
        # "\n"-suffixed unique_id. Match on the stripped form but reuse the
        # entry's *existing* unique_id for the abort check below; never rewrite
        # it, since every entity and device id is derived from it and changing
        # it would re-create them under new ids and break automations.
        unique_id = mac
        for entry in self._async_current_entries(include_ignore=False):
            if entry.unique_id is not None and entry.unique_id.strip() == mac:
                unique_id = entry.unique_id
                break

        # Log the MAC we discovered next to each configured entry's unique_id
        # AND its CONF_MAC data field, so a mismatch (which would re-offer a
        # configured panel) is visible in the logs. The abort is decided on
        # unique_id; logging CONF_MAC too surfaces any divergence between them.
        configured = {
            entry.unique_id: {
                "conf_mac": entry.data.get(CONF_MAC),
                "host": entry.data.get(CONF_HOST),
            }
            for entry in self._async_current_entries(include_ignore=False)
        }
        _LOGGER.debug(
            "DHCP discovery: discovered_mac=%s configured_entries=%s -> %s",
            mac,
            configured,
            "match (will update host and abort)"
            if unique_id != mac or mac in configured
            else "no match (proceeding to setup menu)",
        )

        await self.async_set_unique_id(unique_id)
        # Update the stored host if the panel is already configured, then abort.
        self._abort_if_unique_id_configured(updates={CONF_HOST: discovery_info.ip})

        # Remember what discovery told us so the pairing steps can pre-fill it.
        self._data[CONF_MAC] = mac
        self._data[CONF_HOST] = discovery_info.ip
        self.context["title_placeholders"] = {"name": f"Qolsys Panel ({mac})"}

        return await self.async_step_user()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show the initial menu."""
        self._enable_debug_logging()
        return self.async_show_menu(
            step_id="user",
            menu_options=["pki_autodiscovery", "existing_pki"],
        )

    async def async_step_pki_autodiscovery(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show pairing instructions, then discover and pair the panel.

        First display is an instructions form; on submit pairing runs as a background
        task and the progress form takes over.
        """
        self._config_directory = Path(self.hass.config.config_dir) / CONFIG_DIR

        # Run pairing as a background task instead of blocking the flow's HTTP request.
        if self._pairing_task is None:
            # First display (or an invalid plugin IP): the instructions form (subnet
            # check + open the IQ Remote page) with the plugin IP to pair from.
            errors = (
                self._set_plugin_ip(user_input[CONF_PLUGIN_IP])
                if user_input is not None
                else {}
            )
            if user_input is None or errors:
                return self.async_show_form(
                    step_id="pki_autodiscovery",
                    data_schema=vol.Schema(
                        await self._async_plugin_ip_field(
                            self._data.get(CONF_PLUGIN_IP)
                        )
                    ),
                    errors=errors or None,
                    description_placeholders=self._error_placeholders,
                )

            # Pick the pairing port up front so the progress message can show where
            # the panel should connect. The pairing server binds and advertises
            # settings.pairing_port when it is set.
            self._pairing_port = random.randint(50000, 55000)
            self._QolsysPanel.settings.pairing_port = self._pairing_port
            self._pairing_task = self.hass.async_create_task(
                self._try_connect(
                    step="pki_autodiscovery",
                    host="",
                    random_mac="",
                    resume_pairing=True,
                    start_pairing=True,
                ),
                "qolsys_panel pairing",
                eager_start=False,
            )

        if not self._pairing_task.done():
            return self.async_show_progress(
                step_id="pki_autodiscovery",
                progress_action="pairing",
                progress_task=self._pairing_task,
                description_placeholders={
                    "plugin_ip": self._plugin_ip,
                    "port": str(self._pairing_port),
                },
            )

        return self.async_show_progress_done(next_step_id="pki_autodiscovery_finish")

    async def async_step_pki_autodiscovery_finish(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Finalize once the background pairing task has completed."""
        task = self._pairing_task
        self._pairing_task = None

        try:
            result = {} if task is None else task.result()
        except AbortFlow:
            raise  # HA control-flow (e.g. already_configured) - must propagate
        except (Exception, BaseExceptionGroup):
            _LOGGER.exception("Unexpected error in pairing step; aborting flow")
            await self._async_stop_controller()
            return self.async_abort(
                reason="pairing_failed",
                description_placeholders={
                    "reason": "unexpected error during pairing (see logs)"
                },
            )

        if result != {}:
            # Pairing failed: stop the controller and interrupt the flow.
            return await self._async_abort_pairing_failed(result)

        return await self._async_finish()

    async def async_step_existing_pki(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the existing_pki step."""
        self._config_directory = Path(self.hass.config.config_dir) / CONFIG_DIR
        self._pki_list = await self._async_get_pki_dir()

        host_default = self._data.get(CONF_HOST)
        data_schema = {
            (
                vol.Required(CONF_HOST, default=host_default)
                if host_default
                else vol.Required(CONF_HOST)
            ): str,
            vol.Required(CONF_RANDOM_MAC): selector(
                {
                    "select": {
                        "options": self._pki_list,
                        "multiple": False,
                        "mode": "dropdown",
                    }
                }
            ),
            **await self._async_plugin_ip_field(self._data.get(CONF_PLUGIN_IP)),
        }

        # No PKI available: nothing the user enters here can be submitted, so
        # show the error alone rather than a host/PKI form with an empty,
        # unusable dropdown.
        if not self._pki_list:
            # No PKI to select and nothing the user can enter here - end the flow.
            await self._async_stop_controller()
            return self.async_abort(reason="no_pki_found")

        if user_input is None:
            return self.async_show_form(
                step_id="existing_pki", data_schema=vol.Schema(data_schema)
            )

        # User has submitted new data, attempt to pair with new settings
        result = self._set_plugin_ip(
            user_input[CONF_PLUGIN_IP]
        ) or await self._try_connect(
            step="existing_pki",
            host=user_input[CONF_HOST],
            random_mac=user_input[CONF_RANDOM_MAC],
            resume_pairing=False,
            start_pairing=False,
        )
        if result != {}:
            if result["base"] in _CONNECTION_FAILURE_ERRORS:
                # Connection/pairing failure: interrupt the flow.
                return await self._async_abort_pairing_failed(result)
            # Fixable input error (bad host / incomplete PKI): let the user correct it.
            return self.async_show_form(
                step_id="existing_pki",
                data_schema=vol.Schema(data_schema),
                errors=result,
                description_placeholders=self._error_placeholders,
            )

        return await self._async_finish()

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle  reconfigure flow."""
        self._enable_debug_logging()
        entry = self._get_reconfigure_entry()
        self._config_directory = Path(self.hass.config.config_dir) / CONFIG_DIR
        self._pki_list = await self._async_get_pki_dir()

        data_schema = {
            vol.Required(
                CONF_HOST,
                default=entry.data.get(CONF_HOST),
            ): str,
            vol.Required(CONF_RANDOM_MAC): selector(
                {
                    "select": {
                        "options": self._pki_list,
                        "multiple": False,
                        "mode": "dropdown",
                    }
                }
            ),
            **await self._async_plugin_ip_field(entry.data.get(CONF_PLUGIN_IP)),
        }

        # No PKI available: nothing the user enters here can be submitted
        if not self._pki_list:
            # No PKI to select and nothing the user can enter here - end the flow.
            await self._async_stop_controller()
            return self.async_abort(reason="no_pki_found")

        # No user input, show form to reconfigure settings
        if user_input is None:
            return self.async_show_form(
                step_id="reconfigure",
                data_schema=vol.Schema(data_schema),
            )

        # User has submitted new data, attempt to reconfigure with new settings
        result = self._set_plugin_ip(
            user_input[CONF_PLUGIN_IP]
        ) or await self._try_connect(
            step="reconfigure",
            host=user_input[CONF_HOST],
            random_mac=user_input[CONF_RANDOM_MAC],
            resume_pairing=False,
            start_pairing=False,
        )
        if result != {}:
            return self.async_show_form(
                step_id="reconfigure",
                data_schema=vol.Schema(data_schema),
                errors=result,
                description_placeholders=self._error_placeholders,
            )

        return await self._async_finish()

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        """Handle reauthentication after the panel rejects the client certificate."""
        self._enable_debug_logging()
        # Pre-fill the host from the existing entry so the existing-PKI form is
        # populated; the pairing path ignores it.
        host = entry_data.get(CONF_HOST)
        if host:
            self._data[CONF_HOST] = host
        # Both re-auth paths offer the entry's plugin IP as the default.
        if plugin_ip := entry_data.get(CONF_PLUGIN_IP):
            self._data[CONF_PLUGIN_IP] = plugin_ip
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Let the user choose how to re-authenticate with the panel."""
        return self.async_show_menu(
            step_id="reauth_confirm",
            menu_options=["pki_autodiscovery", "existing_pki"],
        )

    async def _async_finish(self) -> ConfigFlowResult:
        """Create the entry, or update the existing one on reauth/reconfigure.

        The pairing and existing-PKI steps are shared across the initial setup,
        reconfigure, and reauth sources; the finalization differs only in how the
        result is committed, so it is centralized here and branches on the flow
        source. Reauth and reconfigure must land on the *same* physical panel, so
        they guard on a unique_id match before updating the entry in place.
        """
        mac = self._data[CONF_MAC]

        # An incomplete pairing can still "succeed" (reach CONNECTED) before the panel
        # reports its identity or writes all PKI artifacts. Creating an entry then yields
        # an empty unique_id / a half-paired entry stuck retrying setup, so refuse it and
        # interrupt the flow instead.
        incomplete_reason = ""
        if not mac:
            incomplete_reason = "the panel did not report its identity (MAC address)"
        elif not await self._QolsysPanel.is_paired():
            incomplete_reason = "pairing did not produce the required certificates"

        if incomplete_reason:
            _LOGGER.error(
                "Pairing incomplete (%s); aborting instead of creating an entry",
                incomplete_reason,
            )
            await self._async_stop_controller()
            return self.async_abort(
                reason="pairing_failed",
                description_placeholders={"reason": incomplete_reason},
            )

        if self.source in (SOURCE_REAUTH, SOURCE_RECONFIGURE):
            entry = (
                self._get_reauth_entry()
                if self.source == SOURCE_REAUTH
                else self._get_reconfigure_entry()
            )
            # IQ2+ panels can report a MAC with a trailing newline, so an entry's
            # stored unique_id may be "\n"-suffixed while a fresh connection
            # yields a clean MAC. Match on the stripped form but reuse the entry's
            # existing unique_id so the guard below does not fire on a purely
            # cosmetic difference and re-create every entity (see async_step_dhcp).
            unique_id = mac
            if entry.unique_id is not None and entry.unique_id.strip() == mac.strip():
                unique_id = entry.unique_id
            await self.async_set_unique_id(unique_id)
            self._abort_if_unique_id_mismatch()
            return self.async_update_reload_and_abort(entry, data_updates=self._data)

        await self.async_set_unique_id(mac)
        self._abort_if_unique_id_configured()
        return self.async_create_entry(
            title=f"Qolsys Panel ({mac})",
            data=self._data,
        )

    async def _async_stop_controller(self) -> None:
        """Stop the controller; never let teardown errors mask the flow result."""
        try:
            await self._QolsysPanel.stop()
        except BaseException:
            task = asyncio.current_task()
            if task is not None and task.cancelling():
                raise
            _LOGGER.exception("Error stopping controller during config-flow teardown")

    async def _async_abort_pairing_failed(
        self, result: dict[str, str]
    ) -> ConfigFlowResult:
        """Stop the controller and interrupt the flow with the specific failure reason."""
        await self._async_stop_controller()
        reason_text = self._error_placeholders.get("reason") or result["base"]
        return self.async_abort(
            reason="pairing_failed",
            description_placeholders={"reason": reason_text},
        )

    async def _try_connect(
        self,
        step: str,
        host: str,
        random_mac: str,
        resume_pairing: bool = False,
        start_pairing: bool = False,
    ) -> dict[str, str]:
        self._error_placeholders = {}
        self._QolsysPanel.settings.config_directory = str(
            self._config_directory.resolve()
        )
        self._QolsysPanel.settings.panel_ip = host
        self._QolsysPanel.settings.plugin_ip = self._plugin_ip
        self._QolsysPanel.settings.random_mac = random_mac
        self._QolsysPanel.settings.auto_discover_pki = False
        self._QolsysPanel.settings.pairing_resume = resume_pairing
        self._QolsysPanel.settings.mqtt_bridge_enabled = False
        self._QolsysPanel._pki.set_id(random_mac)

        # if start_pairing is True, set home assistant zeroconf shared instance
        if start_pairing:
            zc = await zeroconf.async_get_async_instance(self.hass)
            self._QolsysPanel.settings.shared_zeroconf_instance = zc

        # PKI files and panel IP are only relevant once pairing has produced
        # them; skip these checks while start_pairing is in progress.
        if not start_pairing:
            # Check is private key exists
            if not await self._QolsysPanel._pki.check_key_file():
                _LOGGER.error("Private key file not found for PKI: %s", random_mac)
                self._error_placeholders = {"random_mac": random_mac}
                return {"base": "private_key_not_found"}

            # Check client certificate exists
            if not await self._QolsysPanel._pki.check_secure_file():
                _LOGGER.error(
                    "Client certificate file not found for PKI: %s", random_mac
                )
                self._error_placeholders = {"random_mac": random_mac}
                return {"base": "client_certificate_not_found"}

            # Check Qolsys public certificate exists
            if not await self._QolsysPanel._pki.check_qolsys_cer_file():
                _LOGGER.error(
                    "Qolsys certificate file not found for PKI: %s", random_mac
                )
                self._error_placeholders = {"random_mac": random_mac}
                return {"base": "qolsys_certificate_not_found"}

            # Check if panel IP is valid
            if not self._QolsysPanel.settings.check_panel_ip():
                _LOGGER.error(
                    "Invalid Panel IP: %s", self._QolsysPanel.settings.panel_ip
                )
                self._error_placeholders = {
                    "panel_ip": self._QolsysPanel.settings.panel_ip
                }
                return {"base": "invalid_panel_ip"}

        # Check if plugin IP is valid
        if not self._QolsysPanel.settings.check_plugin_ip():
            _LOGGER.error("Invalid Plugin IP: %s", self._QolsysPanel.settings.plugin_ip)
            self._error_placeholders = {
                "plugin_ip": self._QolsysPanel.settings.plugin_ip
            }
            return {"base": "invalid_plugin_ip"}

        # Attempt to connect to the panel. run_forever raises a plain exception
        error = {}
        try:
            await self._QolsysPanel.run_forever(
                reconnect=False, run_once=True, start_pairing=start_pairing
            )
        except (QolsysSslError, SSLError) as err:
            _LOGGER.error("TLS error during step: %s", step)
            self._error_placeholders = {"reason": str(err) or type(err).__name__}
            error = {"base": "authentication_failed"}
        except QolsysMqttError as err:
            _LOGGER.error("Error connecting to panel during step: %s", step)
            self._error_placeholders = {"reason": str(err) or type(err).__name__}
            error = {"base": "cannot_connect"}
        except QolsysConfigError as err:
            _LOGGER.error("Configuration error during step: %s", step)
            self._error_placeholders = {"reason": str(err) or type(err).__name__}
            error = {"base": "configuration_error"}
        except Exception as err:
            _LOGGER.exception("Unexpected error during step: %s", step)
            self._error_placeholders = {"reason": str(err) or type(err).__name__}
            error = {"base": "unknown"}

        if error != {}:
            return error

        self._data[CONF_MAC] = format_mac(self._QolsysPanel.panel.MAC_ADDRESS)
        self._data[CONF_HOST] = self._QolsysPanel.settings.panel_ip
        self._data[CONF_MODEL] = self._QolsysPanel.panel.product_type
        self._data[CONF_IMEI] = self._QolsysPanel.panel.imei
        self._data[CONF_RANDOM_MAC] = format_mac(self._QolsysPanel.settings.random_mac)

        return {}


# Options Flow Handler
class QolsysPanelOptionsFlowHandler(OptionsFlowWithReload):
    """Handle Qolsys Panel options."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage the options."""
        if user_input is not None:
            # Options are stored flat; the section only groups fields in the form.
            advanced = user_input.pop(SECTION_ADVANCED)
            # The select returns a string, but the controller only accepts an int.
            advanced[OPTION_MQTT_QOS] = int(advanced[OPTION_MQTT_QOS])
            return self.async_create_entry(data={**user_input, **advanced})

        options = self.config_entry.options
        controller_defaults = qolsys_controller().settings

        data_schema = vol.Schema(
            {
                vol.Required(
                    OPTION_ARM_CODE,
                    default=options.get(OPTION_ARM_CODE, DEFAULT_ARM_CODE_REQUIRED),
                ): bool,
                vol.Required(
                    OPTION_DISARM_CODE,
                    default=options.get(
                        OPTION_DISARM_CODE, DEFAULT_DISARM_CODE_REQUIRED
                    ),
                ): bool,
                vol.Required(
                    OPTION_TRIGGER_POLICE,
                    default=options.get(OPTION_TRIGGER_POLICE, DEFAULT_TRIGGER_POLICE),
                ): bool,
                vol.Required(
                    OPTION_TRIGGER_AUXILLIARY,
                    default=options.get(
                        OPTION_TRIGGER_AUXILLIARY,
                        DEFAULT_TRIGGER_AUXILLIARY,
                    ),
                ): bool,
                vol.Required(
                    OPTION_TRIGGER_FIRE,
                    default=options.get(OPTION_TRIGGER_FIRE, DEFAULT_TRIGGER_FIRE),
                ): bool,
                vol.Required(
                    OPTION_PEEK_IN_PICTURE,
                    default=options.get(
                        OPTION_PEEK_IN_PICTURE, DEFAULT_PEEK_IN_PICTURE
                    ),
                ): bool,
                vol.Required(
                    OPTION_MOTION_SENSOR_DELAY_ENABLED,
                    default=options.get(
                        OPTION_MOTION_SENSOR_DELAY_ENABLED,
                        DEFAULT_MOTION_SENSOR_DELAY_ENABLED,
                    ),
                ): bool,
                vol.Required(
                    OPTION_MOTION_SENSOR_DELAY,
                    default=options.get(
                        OPTION_MOTION_SENSOR_DELAY,
                        DEFAULT_MOTION_SENSOR_DELAY,
                    ),
                ): int,
                vol.Required(SECTION_ADVANCED): section(
                    vol.Schema(
                        {
                            vol.Required(
                                OPTION_MQTT_QOS,
                                default=str(
                                    options.get(
                                        OPTION_MQTT_QOS, controller_defaults.mqtt_qos
                                    )
                                ),
                            ): selector(
                                {
                                    "select": {
                                        "options": ["0", "1", "2"],
                                        "multiple": False,
                                        "mode": "dropdown",
                                        "translation_key": "mqtt_qos",
                                    }
                                }
                            ),
                            vol.Required(
                                OPTION_MQTT_TIMEOUT,
                                default=options.get(
                                    OPTION_MQTT_TIMEOUT,
                                    controller_defaults.mqtt_timeout,
                                ),
                            ): _MQTT_TIMEOUT_VALIDATOR,
                            vol.Required(
                                OPTION_MQTT_COMMAND_TIMEOUT,
                                default=options.get(
                                    OPTION_MQTT_COMMAND_TIMEOUT,
                                    controller_defaults.mqtt_command_timeout,
                                ),
                            ): _MQTT_TIMEOUT_VALIDATOR,
                        }
                    ),
                    {"collapsed": True},
                ),
            },
            extra=vol.PREVENT_EXTRA,
        )

        return self.async_show_form(
            step_id="init",
            data_schema=data_schema,
        )

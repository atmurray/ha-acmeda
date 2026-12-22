"""Code to handle a Pulse Hub."""

from collections.abc import Callable

import aiopulse
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_send

from .const import (
    ACMEDA_HUB_UPDATE,
    CONF_ACK_RETRIES,
    CONF_ACK_RETRY_BACKOFF,
    CONF_ACK_TIMEOUT,
    CONF_HEALTH_INTERVAL,
    CONF_HEALTH_RESPONSE_TIMEOUT,
    CONF_HEALTH_RETRY_MAX,
    CONF_HEALTH_RETRY_MIN,
    CONF_KEEPALIVE_INTERVAL,
    HUB_OPTION_DEFAULTS,
    LOGGER,
)
from .helpers import update_devices


class PulseHub:
    """Manages a single Pulse Hub."""

    api: aiopulse.Hub | None

    def __init__(self, hass: HomeAssistant, config_entry: ConfigEntry) -> None:
        """Initialize the system."""
        self.config_entry = config_entry
        self.hass = hass
        self.cleanup_callbacks: list[Callable[[], None]] = []

    @property
    def title(self) -> str:
        """Return the title of the hub shown in the integrations list."""

        if self.api is None:
            return self.config_entry.data["host"]  # type: ignore[no-any-return]
        return f"{self.api.id} ({self.api.host})"

    @property
    def host(self) -> str:
        """Return the host of this hub."""
        return self.config_entry.data["host"]  # type: ignore[no-any-return]

    def _hub_kwargs(self):
        opts = self.config_entry.options or {}
        return {
            "ack_timeout": opts.get(
                CONF_ACK_TIMEOUT, HUB_OPTION_DEFAULTS[CONF_ACK_TIMEOUT]
            ),
            "ack_retries": int(opts.get(
                CONF_ACK_RETRIES, HUB_OPTION_DEFAULTS[CONF_ACK_RETRIES]
            )),
            "ack_retry_backoff": opts.get(
                CONF_ACK_RETRY_BACKOFF, HUB_OPTION_DEFAULTS[CONF_ACK_RETRY_BACKOFF]
            ),
            "keepalive_interval": opts.get(
                CONF_KEEPALIVE_INTERVAL, HUB_OPTION_DEFAULTS[CONF_KEEPALIVE_INTERVAL]
            ),
            "health_response_timeout": opts.get(
                CONF_HEALTH_RESPONSE_TIMEOUT,
                HUB_OPTION_DEFAULTS[CONF_HEALTH_RESPONSE_TIMEOUT],
            ),
            "health_interval": int(opts.get(
                CONF_HEALTH_INTERVAL, HUB_OPTION_DEFAULTS[CONF_HEALTH_INTERVAL]
            )),
            "health_retry_min": int(opts.get(
                CONF_HEALTH_RETRY_MIN, HUB_OPTION_DEFAULTS[CONF_HEALTH_RETRY_MIN]
            )),
            "health_retry_max": int(opts.get(
                CONF_HEALTH_RETRY_MAX, HUB_OPTION_DEFAULTS[CONF_HEALTH_RETRY_MAX]
            )),
        }

    async def async_setup(self, tries: int = 0) -> bool:
        """Set up a hub based on host parameter."""
        self.api = hub = aiopulse.Hub(self.host, **self._hub_kwargs())

        hub.callback_subscribe(self._schedule_update)

        LOGGER.debug("Hub setup complete")
        return True

    async def async_start(self) -> None:
        """Start the hub task."""
        LOGGER.debug("Hub task started")

        if self.api is None:
            return

        await self.api.run()

    async def async_reset(self) -> bool:
        """Reset this hub to default state."""
        LOGGER.debug("Resetting hub %s", self.title)

        for cleanup_callback in self.cleanup_callbacks:
            cleanup_callback()

        if self.api is None:
            return False

        self.api.callback_unsubscribe(self._schedule_update)
        await self.api.stop()
        del self.api
        self.api = None

        return True

    def _schedule_update(self, update_type: aiopulse.UpdateType) -> None:
        """Schedule update callback on the event loop from aiopulse thread."""
        self.hass.loop.call_soon_threadsafe(self._handle_update, update_type)

    @callback
    def _handle_update(self, update_type: aiopulse.UpdateType) -> None:
        """Handle hub update in the event loop."""
        self.hass.async_create_task(
            self.async_notify_update(update_type),
            f"acmeda hub update {update_type.name}",
        )

    async def async_notify_update(self, update_type: aiopulse.UpdateType) -> None:
        """Evaluate entities when hub reports that update has occurred."""
        LOGGER.debug("Hub %s updated", update_type.name)

        if self.api is None:
            return

        if update_type is aiopulse.UpdateType.rollers:
            LOGGER.debug(
                "Hub %s rollers updated, updating devices %s",
                self.title,
                self.api.rollers,
            )
            await update_devices(self.hass, self.config_entry, self.api.rollers)
            self._remove_stale_devices()
            self.hass.config_entries.async_update_entry(
                self.config_entry, title=self.title
            )

            async_dispatcher_send(
                self.hass, ACMEDA_HUB_UPDATE.format(self.config_entry.entry_id)
            )

    def _remove_stale_devices(self) -> None:
        """Remove devices for rollers that are no longer available."""
        if self.api is None:
            return

        entity_registry = er.async_get(self.hass)
        entities = er.async_entries_for_config_entry(
            entity_registry, self.config_entry.entry_id
        )

        current_roller_ids = set(self.api.rollers.keys())
        device_ids_to_remove: set[str] = set()

        for entity in entities:
            try:
                roller_id = int(entity.unique_id)
            except ValueError:
                continue

            if roller_id not in current_roller_ids and entity.device_id:
                LOGGER.debug(
                    "Marking stale roller device for removal: %s",
                    entity.unique_id,
                )
                device_ids_to_remove.add(entity.device_id)

        if device_ids_to_remove:
            device_registry = dr.async_get(self.hass)
            for device_id in device_ids_to_remove:
                device_registry.async_update_device(
                    device_id=device_id,
                    remove_config_entry_id=self.config_entry.entry_id,
                )

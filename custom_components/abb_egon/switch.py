from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator = hass.data[DOMAIN][entry.entry_id]
    elements = coordinator.data.get("elements", [])
    entities = [
        ABBSwitch(coordinator, element)
        for element in elements
        if element.get("type") == "SW"
    ]
    _LOGGER.debug("Switch setup entities=%s", len(entities))
    async_add_entities(entities)


class ABBSwitch(CoordinatorEntity, SwitchEntity):
    """ABB Egon switch entity."""

    def __init__(self, coordinator, element: dict[str, Any]) -> None:
        super().__init__(coordinator)
        self._element = element
        self._element_id = str(element["id"])
        self._attr_name = element.get("name", f"Switch {self._element_id}")
        self._attr_unique_id = f"abb_egon_switch_{self._element_id}"

        self._optimistic_is_on: bool | None = None
        self._command_sequence = 0
        self._command_pending = False

        _LOGGER.debug(
            "Switch init id=%s name=%s group=%s",
            self._element_id,
            self._attr_name,
            element.get("group"),
        )

    def _raw_value(self) -> str | None:
        value = self.coordinator.data.get("states", {}).get(self._element_id)
        if value is not None:
            value = str(value).strip().lower()
        _LOGGER.debug("Switch raw_value id=%s raw=%r", self._element_id, value)
        return value

    def _raw_is_on(self) -> bool | None:
        value = self._raw_value()
        if value in {"1", "on", "true"}:
            return True
        if value in {"0", "off", "false"}:
            return False
        # A missing or unreadable ABB state is not a confirmed OFF state.
        return None

    @property
    def available(self) -> bool:
        return self.coordinator.last_update_success

    @property
    def is_on(self) -> bool | None:
        if self._optimistic_is_on is not None:
            _LOGGER.debug(
                "Switch is_on optimistic id=%s value=%s",
                self._element_id,
                self._optimistic_is_on,
            )
            return self._optimistic_is_on

        result = self._raw_is_on()

        _LOGGER.debug(
            "Switch is_on real id=%s result=%s",
            self._element_id,
            result,
        )
        return result

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._async_set_on(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._async_set_on(False)

    async def _async_set_on(self, desired: bool) -> None:
        action = "on" if desired else "off"
        self._command_sequence += 1
        sequence = self._command_sequence
        self._command_pending = True
        self._optimistic_is_on = desired
        self.async_write_ha_state()
        try:
            await self.coordinator.api.async_send_action(self._element_id, action)
            fresh = await self.coordinator.async_refresh_element(self._element_id)
            if sequence == self._command_sequence:
                _LOGGER.debug("Switch action result id=%s action=%s fresh=%s real=%r",
                              self._element_id, action, fresh, self._raw_is_on())
        finally:
            # Never confirm a command using a cached reading or leave an
            # optimistic value stuck after a rejected command/read.
            if sequence == self._command_sequence:
                self._command_pending = False
                self._optimistic_is_on = None
                self.async_write_ha_state()

    def _handle_coordinator_update(self) -> None:
        real_is_on = self._raw_is_on()
        _LOGGER.debug(
            "Switch coordinator_update id=%s real=%r optimistic=%r",
            self._element_id,
            real_is_on,
            self._optimistic_is_on,
        )

        if self._command_pending and self.coordinator.last_update_success:
            super()._handle_coordinator_update()
            return

        if not self.coordinator.last_update_success or real_is_on is None:
            # Do not keep a speculative state after a failed or unknown read.
            self._optimistic_is_on = None
        elif real_is_on == self._optimistic_is_on:
            self._optimistic_is_on = None

        super()._handle_coordinator_update()

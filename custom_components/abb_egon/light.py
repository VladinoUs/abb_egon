from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.light import ATTR_BRIGHTNESS, ColorMode, LightEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator = hass.data[DOMAIN][entry.entry_id]
    elements = coordinator.data.get("elements", [])
    entities = [ABBLight(coordinator, element) for element in elements if element.get("type") == "DIMM"]
    _LOGGER.debug("Light setup entities=%s", len(entities))
    async_add_entities(entities)


class ABBLight(CoordinatorEntity, LightEntity):
    _attr_supported_color_modes = {ColorMode.BRIGHTNESS}
    _attr_color_mode = ColorMode.BRIGHTNESS

    def __init__(self, coordinator, element: dict[str, Any]) -> None:
        super().__init__(coordinator)
        self._element = element
        self._element_id = str(element["id"])
        self._attr_name = element.get("name", f"Light {self._element_id}")
        self._attr_unique_id = f"abb_egon_light_{self._element_id}"
        self._optimistic_brightness: int | None = None
        self._optimistic_is_on: bool | None = None
        self._command_sequence = 0
        self._command_pending = False
        _LOGGER.debug("Light init id=%s name=%s group=%s", self._element_id, self._attr_name, element.get("group"))

    def _raw_value(self) -> str | None:
        value = self.coordinator.data.get("states", {}).get(self._element_id)
        _LOGGER.debug("Light raw_value id=%s raw=%r", self._element_id, value)
        return value

    def _raw_percent(self) -> int | None:
        value = self._raw_value()
        if value is None:
            return None
        try:
            return max(0, min(100, int(float(value))))
        except (ValueError, TypeError, OverflowError):
            return None

    @property
    def is_on(self) -> bool | None:
        if self._optimistic_is_on is not None:
            _LOGGER.debug("Light is_on optimistic id=%s value=%s", self._element_id, self._optimistic_is_on)
            return self._optimistic_is_on
        percent = self._raw_percent()
        result = None if percent is None else percent > 0
        _LOGGER.debug("Light is_on real id=%s result=%s", self._element_id, result)
        return result

    @property
    def brightness(self) -> int | None:
        if self._optimistic_brightness is not None:
            _LOGGER.debug("Light brightness optimistic id=%s value=%s", self._element_id, self._optimistic_brightness)
            return self._optimistic_brightness
        percent = self._raw_percent()
        if percent is None:
            return None
        result = round(percent * 255 / 100)
        _LOGGER.debug("Light brightness real id=%s percent=%s brightness=%s", self._element_id, percent, result)
        return result

    async def async_turn_on(self, **kwargs: Any) -> None:
        brightness = kwargs.get(ATTR_BRIGHTNESS)
        if brightness is None:
            percent = 100
            optimistic_brightness = 255
        else:
            percent = max(0, min(100, round(brightness * 100 / 255)))
            optimistic_brightness = brightness
        _LOGGER.debug("Light turn_on id=%s brightness=%s mapped_percent=%s", self._element_id, brightness, percent)
        await self._async_set_percent(percent, optimistic_brightness)

    async def async_turn_off(self, **kwargs: Any) -> None:
        _LOGGER.debug("Light turn_off id=%s", self._element_id)
        await self._async_set_percent(0, 0)

    async def _async_set_percent(self, percent: int, brightness: int) -> None:
        self._command_sequence += 1
        sequence = self._command_sequence
        self._command_pending = True
        self._optimistic_is_on = percent > 0
        self._optimistic_brightness = brightness
        self.async_write_ha_state()
        try:
            await self.coordinator.api.async_send_action(self._element_id, str(percent))
            await self.coordinator.async_refresh_element(self._element_id)
        finally:
            if sequence == self._command_sequence:
                self._command_pending = False
                self._optimistic_is_on = None
                self._optimistic_brightness = None
                self.async_write_ha_state()

    def _handle_coordinator_update(self) -> None:
        _LOGGER.debug(
            "Light coordinator_update id=%s raw=%r",
            self._element_id,
            self.coordinator.data.get("states", {}).get(self._element_id),
        )
        percent = self._raw_percent()

        if self._command_pending and self.coordinator.last_update_success:
            super()._handle_coordinator_update()
            return

        if not self.coordinator.last_update_success or percent is None:
            # An unknown reading must not be masked by a speculative command.
            self._optimistic_is_on = None
            self._optimistic_brightness = None
        elif self._optimistic_is_on is None or (percent > 0) == self._optimistic_is_on:
            self._optimistic_is_on = None
            self._optimistic_brightness = None

        super()._handle_coordinator_update()

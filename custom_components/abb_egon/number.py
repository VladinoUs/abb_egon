from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.number import NumberEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator = hass.data[DOMAIN][entry.entry_id]
    elements = coordinator.data.get("elements", [])
    entities = [ABBNumber(coordinator, element) for element in elements if element.get("type") == "TMPSET"]
    _LOGGER.debug("Number setup entities=%s", len(entities))
    async_add_entities(entities)


class ABBNumber(CoordinatorEntity, NumberEntity):
    _attr_native_min_value = -27
    _attr_native_max_value = 100
    _attr_native_step = 0.5
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS

    def __init__(self, coordinator, element: dict[str, Any]) -> None:
        super().__init__(coordinator)
        self._element = element
        self._element_id = str(element["id"])
        self._attr_name = element.get("name", f"Number {self._element_id}")
        self._attr_unique_id = f"abb_egon_number_{self._element_id}"
        self._optimistic_value: float | None = None
        self._command_sequence = 0
        self._command_pending = False
        _LOGGER.debug("Number init id=%s name=%s group=%s", self._element_id, self._attr_name, element.get('group'))

    def _raw_value(self) -> float | None:
        value = self.coordinator.data.get("states", {}).get(self._element_id)
        _LOGGER.debug("Number raw_value id=%s raw=%r", self._element_id, value)
        if value is None:
            return None
        try:
            return float(value)
        except (ValueError, TypeError):
            return None

    @property
    def native_value(self) -> float | None:
        if self._optimistic_value is not None:
            _LOGGER.debug("Number native_value optimistic id=%s value=%s", self._element_id, self._optimistic_value)
            return self._optimistic_value
        value = self._raw_value()
        _LOGGER.debug("Number native_value real id=%s value=%r", self._element_id, value)
        return value

    async def async_set_native_value(self, value: float) -> None:
        _LOGGER.debug("Number set_value id=%s value=%s", self._element_id, value)
        self._command_sequence += 1
        sequence = self._command_sequence
        self._command_pending = True
        self._optimistic_value = value
        self.async_write_ha_state()
        try:
            await self.coordinator.api.async_send_action(self._element_id, str(value))
            await self.coordinator.async_refresh_element(self._element_id)
        finally:
            if sequence == self._command_sequence:
                self._command_pending = False
                self._optimistic_value = None
                self.async_write_ha_state()

    def _handle_coordinator_update(self) -> None:
        real_value = self._raw_value()
        _LOGGER.debug(
            "Number coordinator_update id=%s real=%r optimistic=%r",
            self._element_id,
            real_value,
            self._optimistic_value,
        )

        if not self.coordinator.last_update_success or real_value is None:
            self._optimistic_value = None
        elif not self._command_pending:
            if self._optimistic_value is None or abs(real_value - self._optimistic_value) < 0.01:
                self._optimistic_value = None

        super()._handle_coordinator_update()

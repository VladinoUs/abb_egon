"""Regression tests for ABB switch and dimmer state interpretation."""
import importlib
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch

PKG = Path(__file__).resolve().parents[1] / "custom_components" / "abb_egon"


def module(name, **kwargs):
    m = types.ModuleType(name)
    m.__dict__.update(kwargs)
    return m


class CoordinatorEntity:
    def __init__(self, coordinator):
        self.coordinator = coordinator

    @property
    def available(self):
        return self.coordinator.last_update_success

    def _handle_coordinator_update(self):
        pass


class SwitchEntity:
    pass


class LightEntity:
    pass


with patch.dict(sys.modules, {
    "homeassistant": module("homeassistant"),
    "homeassistant.components": module("homeassistant.components"),
    "homeassistant.components.switch": module("homeassistant.components.switch", SwitchEntity=SwitchEntity),
    "homeassistant.components.light": module(
        "homeassistant.components.light", LightEntity=LightEntity,
        ColorMode=types.SimpleNamespace(BRIGHTNESS="brightness"), ATTR_BRIGHTNESS="brightness"),
    "homeassistant.config_entries": module("homeassistant.config_entries", ConfigEntry=object),
    "homeassistant.const": module(
        "homeassistant.const", Platform=types.SimpleNamespace(**{x: x.lower() for x in
            ("SENSOR", "SWITCH", "LIGHT", "COVER", "NUMBER", "BUTTON")})),
    "homeassistant.core": module("homeassistant.core", HomeAssistant=object),
    "homeassistant.helpers": module("homeassistant.helpers"),
    "homeassistant.helpers.entity_platform": module(
        "homeassistant.helpers.entity_platform", AddEntitiesCallback=object),
    "homeassistant.helpers.update_coordinator": module(
        "homeassistant.helpers.update_coordinator", CoordinatorEntity=CoordinatorEntity),
    "_egon_state_test": module("_egon_state_test", __path__=[str(PKG)]),
}):
    switch = importlib.import_module("_egon_state_test.switch")
    light = importlib.import_module("_egon_state_test.light")


class SwitchLightStateTests(unittest.TestCase):
    def make(self, cls, value):
        coordinator = types.SimpleNamespace(data={"states": {"1": value}}, last_update_success=True)
        return cls(coordinator, {"id": 1, "name": "Test"})

    def test_switch_known_states(self):
        for raw, expected in (("on", True), (" ON ", True), ("1", True), ("true", True),
                              ("off", False), ("0", False), ("false", False)):
            with self.subTest(raw=raw):
                self.assertIs(self.make(switch.ABBSwitch, raw).is_on, expected)

    def test_switch_unknown_states(self):
        for raw in ("???", "", " ", "invalid", None):
            with self.subTest(raw=raw):
                entity = self.make(switch.ABBSwitch, raw)
                self.assertIsNone(entity.is_on)
                self.assertTrue(entity.available)
        entity.coordinator.data["states"].clear()
        self.assertIsNone(entity.is_on)

    def test_switch_recovery(self):
        entity = self.make(switch.ABBSwitch, "on")
        for raw, expected in (("???", None), ("off", False), ("on", True)):
            entity.coordinator.data["states"]["1"] = raw
            entity._handle_coordinator_update()
            self.assertIs(entity.is_on, expected)
        self.assertEqual(entity._attr_unique_id, "abb_egon_switch_1")

    def test_switch_unknown_clears_optimistic(self):
        entity = self.make(switch.ABBSwitch, "???")
        for optimistic in (True, False):
            entity._optimistic_is_on = optimistic
            entity._handle_coordinator_update()
            self.assertIsNone(entity.is_on)

    def test_dimmer_known_states(self):
        for raw, expected, brightness in (("0.000000", False, 0), ("50", True, 128), ("100", True, 255)):
            with self.subTest(raw=raw):
                entity = self.make(light.ABBLight, raw)
                self.assertIs(entity.is_on, expected)
                self.assertEqual(entity.brightness, brightness)

    def test_dimmer_unknown_states(self):
        for raw in ("???", "", " ", "invalid", None, "nan", "inf", "-inf"):
            with self.subTest(raw=raw):
                entity = self.make(light.ABBLight, raw)
                self.assertIsNone(entity.is_on)
                self.assertIsNone(entity.brightness)
        entity.coordinator.data["states"].clear()
        self.assertIsNone(entity.is_on)

    def test_dimmer_recovery(self):
        entity = self.make(light.ABBLight, "100")
        for raw, expected, brightness in (("???", None, None), ("0", False, 0), ("50", True, 128)):
            entity.coordinator.data["states"]["1"] = raw
            entity._handle_coordinator_update()
            self.assertIs(entity.is_on, expected)
            self.assertEqual(entity.brightness, brightness)
        self.assertEqual(entity._attr_unique_id, "abb_egon_light_1")

    def test_dimmer_unknown_clears_optimistic(self):
        entity = self.make(light.ABBLight, "???")
        entity._optimistic_is_on = True
        entity._optimistic_brightness = 200
        entity._handle_coordinator_update()
        self.assertIsNone(entity.is_on)
        self.assertIsNone(entity.brightness)

    def test_failed_coordinator_clears_optimistic_and_availability(self):
        for cls in (switch.ABBSwitch, light.ABBLight):
            with self.subTest(cls=cls):
                entity = self.make(cls, "0")
                entity._optimistic_is_on = True
                entity.coordinator.last_update_success = False
                entity._handle_coordinator_update()
                self.assertFalse(entity.available)
                self.assertIsNone(entity._optimistic_is_on)
                entity.coordinator.last_update_success = True
                entity._handle_coordinator_update()
                self.assertTrue(entity.available)
                self.assertIs(entity.is_on, False)

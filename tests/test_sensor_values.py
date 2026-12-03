"""Standalone sensor regression tests with minimal Home Assistant stubs."""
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


class SensorEntity:
    pass


with patch.dict(sys.modules, {
    "homeassistant": module("homeassistant"),
    "homeassistant.components": module("homeassistant.components"),
    "homeassistant.components.sensor": module(
        "homeassistant.components.sensor", SensorEntity=SensorEntity,
        SensorDeviceClass=types.SimpleNamespace(TEMPERATURE="temperature")),
    "homeassistant.config_entries": module("homeassistant.config_entries", ConfigEntry=object),
    "homeassistant.const": module(
        "homeassistant.const", LIGHT_LUX="lx",
        UnitOfTemperature=types.SimpleNamespace(CELSIUS="°C"),
        Platform=types.SimpleNamespace(**{x: x.lower() for x in
            ("SENSOR", "SWITCH", "LIGHT", "COVER", "NUMBER", "BUTTON")})),
    "homeassistant.core": module("homeassistant.core", HomeAssistant=object),
    "homeassistant.helpers": module("homeassistant.helpers"),
    "homeassistant.helpers.entity_platform": module(
        "homeassistant.helpers.entity_platform", AddEntitiesCallback=object),
    "homeassistant.helpers.update_coordinator": module(
        "homeassistant.helpers.update_coordinator", CoordinatorEntity=CoordinatorEntity),
    "_egon_sensor_test": module("_egon_sensor_test", __path__=[str(PKG)]),
}):
    sensor = importlib.import_module("_egon_sensor_test.sensor")


class SensorValueTests(unittest.TestCase):
    def make(self, kind, value, name="Test"):
        coordinator = types.SimpleNamespace(data={"states": {"1": value}})
        return sensor.ABBSensor(coordinator, {"id": 1, "type": kind, "name": name})

    def test_temperature_unknown_values(self):
        for value in ("???", "", " ", "invalid", None, "NaN", "inf", "-inf", "1e999"):
            with self.subTest(value=value):
                self.assertIsNone(self.make("TEMP", value).native_value)

    def test_temperature_valid_values(self):
        for raw, expected in (("21.500000", 21.5), ("0.000000", 0), ("-12.25", -12.25),
                              ("25", 25), ("2.5e1", 25), (22.5, 22.5), (0, 0)):
            with self.subTest(raw=raw):
                self.assertEqual(self.make("TEMP", raw).native_value, expected)

    def test_temperature_recovers_without_recreating_entity(self):
        entity = self.make("TEMP", "???")
        self.assertIsNone(entity.native_value)
        entity.coordinator.data["states"]["1"] = "28.500000"
        self.assertEqual(entity.native_value, 28.5)
        self.assertEqual(entity._attr_unique_id, "abb_egon_sensor_1")

    def test_light_numeric_values(self):
        for raw, expected in (("???", None), ("", None), ("nan", None), ("0", 0), ("150.5", 150.5)):
            with self.subTest(raw=raw):
                self.assertEqual(self.make("LIGHT", raw).native_value, expected)

    def test_name_based_temperature_classification(self):
        for name in ("Teplota zasobnika", "Outdoor temperature"):
            with self.subTest(name=name):
                self.assertIsNone(self.make("SIG", "???", name).native_value)
                self.assertEqual(self.make("SIG", "24", name).native_value, 24)

    def test_signal_values_preserved(self):
        for raw, expected in (("on", "on"), ("off", "off"), ("???", "???"),
                              ("0", 0), ("1", 1), ("1.5", 1.5), (None, None)):
            with self.subTest(raw=raw):
                self.assertEqual(self.make("SIG", raw).native_value, expected)

"""Tests for EVSE equipment-backed properties."""

import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

from aioWiserHeatAPI.devices import _WiserDeviceCollection
from aioWiserHeatAPI.evse import _WiserEVSE


class WiserEVSEDiscoveryTest(unittest.TestCase):
    """Keep equipment-only chargers separate from physical devices (#856)."""

    def _devices(self, device_data, **equipment_fields):
        """Build a minimal hub with an EVSE application instance of one."""
        return _WiserDeviceCollection(
            AsyncMock(),
            {
                "Device": device_data,
                "SmartPlug": (
                    [{"id": 1, "EquipmentId": 6}]
                    if device_data and device_data[0]["ProductType"] == "SmartPlug"
                    else []
                ),
                "Equipment": [
                    {
                        "id": 21,
                        "DeviceApplicationInstanceType": "EVSE",
                        "DeviceApplicationInstanceId": 1,
                        "EquipmentName": "SchneiderCharge",
                        "TotalActivePower": 7200,
                        **equipment_fields,
                    }
                ],
            },
            SimpleNamespace(get_by_id=lambda *_args: None),
        )

    def test_cloud_application_id_does_not_alias_smartplug(self):
        """The reported hub has EVSE instance 1 and SmartPlug device 1."""
        devices = self._devices(
            [{"id": 1, "ProductType": "SmartPlug"}], CloudManaged=True
        )
        charger = devices.evse.all[0]

        self.assertEqual(charger.name, "SchneiderCharge")
        self.assertEqual(charger.product_type, "EVSE")
        self.assertEqual(charger.instantaneous_power, 7200)
        self.assertEqual(charger.equipment_id, 21)
        self.assertFalse(charger.has_physical_device)
        self.assertIs(devices.get_by_id(charger.id), charger)
        self.assertIs(devices.get_by_id(1), devices.smartplugs.all[0])
        self.assertNotEqual(charger.id, 1)

    def test_equipment_without_device_is_discovered(self):
        """Cloud equipment does not require a Zigbee Device record."""
        devices = self._devices([], CloudManaged=True)
        self.assertEqual(devices.evse.count, 1)
        self.assertEqual(devices.evse.all[0].id, -21)

    def test_unrelated_device_is_not_used_without_cloud_flag(self):
        """A coincident ID alone never establishes a physical EVSE link."""
        devices = self._devices([{"id": 1, "ProductType": "SmartPlug"}])
        self.assertFalse(devices.evse.all[0].has_physical_device)

    def test_physical_evse_retains_existing_identity(self):
        """Local chargers retain physical IDs and firmware metadata."""
        devices = self._devices([
            {"id": 1, "ProductType": "EVSE", "ActiveFirmwareVersion": "2.10.0"}
        ])
        charger = devices.evse.all[0]
        self.assertEqual(charger.id, 1)
        self.assertTrue(charger.has_physical_device)
        self.assertEqual(charger.firmware_version, "2.10.0")


class WiserEVSEEquipmentTest(unittest.TestCase):
    """Test EVSE values sourced from its equipment record."""

    def test_available_control_states_uses_equipment_validation(self) -> None:
        """EVSE control states use the same validated equipment accessor."""
        states = ["selfManagement", "consumptionForceOff"]
        evse = _WiserEVSE(
            AsyncMock(),
            "Equipment/{}",
            {"id": 8},
            {"id": 21, "AvailableControlState": states},
        )

        result = evse.available_control_states
        result.append("invalid")

        self.assertEqual(result[:-1], states)
        self.assertEqual(states, ["selfManagement", "consumptionForceOff"])

    def test_invalid_control_states_are_not_exposed(self) -> None:
        """Malformed equipment control-state data becomes an empty list."""
        evse = _WiserEVSE(
            AsyncMock(),
            "Equipment/{}",
            {"id": 8},
            {"id": 21, "AvailableControlState": "selfManagement"},
        )

        self.assertEqual(evse.available_control_states, [])


if __name__ == "__main__":
    unittest.main()

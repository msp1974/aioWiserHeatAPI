"""Regression tests for optional Smart schedule data."""

import unittest

from aioWiserHeatAPI.schedule import _WiserScheduleCollection, _WiserSmartSchedule


class WiserSmartScheduleCollectionTest(unittest.TestCase):
    def test_smart_lookup_is_separate_from_editable_schedules(self):
        for smart in ({"Overview": [{"id": 7}]}, [{"Overview": [{"id": 7}]}]):
            schedules = _WiserScheduleCollection(None, {"Smart": smart}, {}, {})
            self.assertEqual(schedules.get_smart_by_id(7).id, 7)
            self.assertEqual(schedules.get_smart_by_id("7").id, 7)
            self.assertIsNone(schedules.get_smart_by_id(8))
            self.assertEqual(schedules.all, [])

    def test_missing_or_null_overview_is_empty(self):
        for smart in ({}, {"Overview": None}, {"Overview": []}):
            for data in (smart, [smart]):
                with self.subTest(data=data):
                    schedules = _WiserScheduleCollection(
                        None, {"Smart": data}, {}, {}
                    )
                    self.assertEqual(schedules.smart_schedules, [])

    def test_populated_overview_survives_null_overview(self):
        entry = {"id": 7, "Rolling24HView": {"currentState": "On"}}
        schedules = _WiserScheduleCollection(
            None,
            {"Smart": [{"Overview": None}, {"Overview": [entry]}]},
            {},
            {},
        )
        self.assertEqual(len(schedules.smart_schedules), 1)
        self.assertEqual(schedules.smart_schedules[0].id, 7)
        self.assertEqual(schedules.smart_schedules[0].current_state, "On")


class WiserSmartScheduleViewTest(unittest.TestCase):
    def test_diagnostic_lowercase_h_view_and_defensive_copies(self):
        data = {"id": 1, "Rolling24hView": {
            "expirationDate": "2026-12-13T01:30",
            "currentState": "consumptionForceOff",
            "commands": [{"timestamp": "2026-12-12T01:30", "state": "selfManagement"}],
        }}
        schedule = _WiserSmartSchedule(data)
        self.assertEqual(schedule.current_state, "consumptionForceOff")
        self.assertEqual(schedule.expiration_date, "2026-12-13T01:30")
        schedule.commands[0]["state"] = "changed"
        schedule.schedule_data["Rolling24hView"]["commands"].clear()
        self.assertEqual(schedule.commands[0]["state"], "selfManagement")

    def test_null_or_invalid_commands_are_empty(self):
        for commands in (None, {}, "invalid"):
            schedule = _WiserSmartSchedule({"Rolling24hView": {"commands": commands}})
            self.assertEqual(schedule.commands, [])

    def test_missing_or_null_rolling_view_is_unavailable(self):
        for data in (
            {"id": 7},
            {"id": 7, "Rolling24HView": None},
            {"id": 7, "Rolling24HView": {}},
        ):
            with self.subTest(data=data):
                schedule = _WiserSmartSchedule(data)
                self.assertEqual(schedule.rolling24h_view, {})
                self.assertIsNone(schedule.expiration_date)
                self.assertIsNone(schedule.current_state)
                self.assertEqual(schedule.commands, [])
                self.assertEqual(schedule.schedule_data, data)

    def test_populated_rolling_view_preserves_hub_values(self):
        view = {
            "expirationDate": "2026-11-24T12:00:00Z",
            "currentState": "Off",
            "commands": [{"time": "12:00", "state": "On"}],
        }
        data = {"id": 7, "Rolling24HView": view, "ExtraField": "preserved"}
        schedule = _WiserSmartSchedule(data)
        self.assertEqual(schedule.expiration_date, view["expirationDate"])
        self.assertEqual(schedule.current_state, view["currentState"])
        self.assertEqual(schedule.commands, view["commands"])
        self.assertEqual(schedule.schedule_data, data)

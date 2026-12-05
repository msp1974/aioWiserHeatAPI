"""Passive control uses Away limits only while Away owns a room's setpoint."""

from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock

from aioWiserHeatAPI.helpers.automations import _WiserHeatingChannelAutomations
from aioWiserHeatAPI.rest_controller import WiserAPIParams
from aioWiserHeatAPI.room import _WiserRoom


class PassiveAwayTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.params = WiserAPIParams(away_mode_target_temperature=10)
        self.controller = SimpleNamespace(
            _api_parameters=self.params,
            _extra_config=SimpleNamespace(
                config=lambda *_: {"passive_mode": True, "min": 16, "max": 22}
            ),
        )
        self.room = _WiserRoom(
            self.controller,
            {"id": 1, "Name": "Passive", "Mode": "Auto",
             "DisplayedSetPoint": 100, "CalculatedTemperature": 175,
             "SetpointOrigin": "Away"},
            SimpleNamespace(current_setting=20, _assignments=[]),
            [], True,
        )
        self.room.set_target_temperature = AsyncMock(return_value=True)

    def test_modulation_away_bounds_override_home_and_schedule_providers(self):
        self.params.passive_mode_lower_temp_provider = lambda _: 17
        self.params.passive_mode_upper_temp_provider = lambda _: 21
        self.assertTrue(self.room.is_passive_mode)
        self.assertEqual(self.room.passive_mode_lower_temp, 5)
        self.assertEqual(self.room.passive_mode_upper_temp, 10)
        self.room._data["SetpointOrigin"] = "FromSchedule"
        self.assertEqual(self.room.passive_mode_lower_temp, 17)
        self.assertEqual(self.room.passive_mode_upper_temp, 21)

    def test_limiter_away_lower_and_valid_upper_range(self):
        self.params.passive_mode_temperature_limiter_provider = lambda _: True
        self.params.passive_mode_lower_temp_provider = lambda _: 17
        self.params.passive_mode_upper_temp_provider = lambda _: 21
        for away in (10, 25):
            with self.subTest(away=away):
                self.params.away_mode_target_temperature = away
                self.assertEqual(self.room.passive_mode_lower_temp, away)
                self.assertEqual(self.room.passive_mode_upper_temp, max(away, 21))

    def test_disable_option_only_suspends_active_away_and_preserves_setting(self):
        self.params.passive_mode_disable_when_away = True
        for origin, active in (("Away", False), ("Away,Override", False),
                               ("FromSchedule", True), ("Manual", True)):
            with self.subTest(origin=origin):
                self.room._data["SetpointOrigin"] = origin
                self.assertEqual(self.room.is_passive_mode, active)
                self.assertTrue(self.room.passive_mode_enabled)

    def test_away_bounds_apply_in_manual_mode_without_schedule(self):
        self.room._mode = "Manual"
        self.room._schedule = None
        self.assertEqual(self.room.passive_mode_lower_temp, 5)
        self.assertEqual(self.room.passive_mode_upper_temp, 10)
        self.params.passive_mode_temperature_limiter_provider = lambda _: True
        self.assertEqual(self.room.passive_mode_lower_temp, 10)
        self.assertEqual(self.room.passive_mode_upper_temp, 22)

    def test_boost_off_and_disabled_room_still_suspend_passive(self):
        self.room._data["SetpointOrigin"] = "Away,Boost"
        self.assertFalse(self.room.is_passive_mode)
        self.room._data["SetpointOrigin"] = "Away"
        self.room._mode = "Off"
        self.assertFalse(self.room.is_passive_mode)
        self.room._mode = "Auto"
        self.room._extra_config["passive_mode"] = False
        self.assertFalse(self.room.is_passive_mode)

    async def test_automation_targets_follow_away_strategy_and_demand(self):
        for limiter in (False, True):
            self.params.passive_mode_temperature_limiter_provider = lambda _: limiter
            for demand in (0, 50):
                with self.subTest(limiter=limiter, demand=demand):
                    self.room.set_target_temperature.reset_mock()
                    self.room._data["DisplayedSetPoint"] = 180
                    channels = SimpleNamespace(
                        all=[SimpleNamespace(id=1, room_ids=[1, 2])],
                        _rooms=SimpleNamespace(all=[
                            self.room,
                            SimpleNamespace(id=2, name="Active", is_passive_mode=False,
                                            percentage_demand=demand),
                        ]),
                    )
                    await _WiserHeatingChannelAutomations(
                        self.controller, channels
                    ).run_automations()
                    expected = 10 if limiter or demand else 5
                    self.room.set_target_temperature.assert_awaited_once_with(expected)

    async def test_disabled_away_is_left_to_hub(self):
        self.params.passive_mode_disable_when_away = True
        channels = SimpleNamespace(
            all=[SimpleNamespace(id=1, room_ids=[1])],
            _rooms=SimpleNamespace(all=[self.room]),
        )
        await _WiserHeatingChannelAutomations(self.controller, channels).run_automations()
        self.room.set_target_temperature.assert_not_awaited()

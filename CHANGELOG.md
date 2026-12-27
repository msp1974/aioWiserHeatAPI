# Changelog

## v1.8.0

- Fix: Allow hub setup when the domain response omits `Room` or reports it as `null`. Treat both cases as an empty room list so device discovery can continue (asantaga/wiserHomeAssistantPlatform#812).

## v1.7.18

- Recognise the `Rolling24hView` spelling reported by Smart-enabled hubs, return detached Smart plan data and add `schedules.get_smart_by_id()` for generated plans (asantaga/wiserHomeAssistantPlatform#834).

## v1.7.16

- Expose phase B/C active power, RMS current and RMS voltage for three-phase equipment (asantaga/wiserHomeAssistantPlatform#879).

## v1.7.15

- Add verified HTTPS from the first request using either the system trust store or a trusted SHA-256 certificate fingerprint.

## v1.7.14

- Fix: Discover equipment-only EV chargers with a separate identity instead of treating their application instance ID as an unrelated physical Device ID (asantaga/wiserHomeAssistantPlatform#856). Virtual device IDs use the negative equipment ID; `has_physical_device` identifies chargers with device-level controls and radio diagnostics.

## v1.7.13

- Fix: Keep Passive Mode active during room Away Mode, using frost protection and the away temperature for modulation, or the away temperature as the temperature-limiter lower bound. Add `passive_mode_disable_when_away` to suspend Passive Mode only while Away Mode controls the room (asantaga/wiserHomeAssistantPlatform#621).

## v1.7.12

- Fix: Recognise explicit OpenTherm boiler control even before a successful connection, preserving unknown heating activity during startup outages and legacy detection when the control type is missing or unrecognised (asantaga/wiserHomeAssistantPlatform#846).
- Fix: Honour explicit relay boiler control configuration when the hub misleadingly reports OpenTherm as connected. Use room control output for heating activity, skip OpenTherm polling, and clear false remembered OpenTherm detection (asantaga/wiserHomeAssistantPlatform#845).

## v1.7.11

- Added: Energy tariff data through `tariffs`, including forecast and current-day intervals, current prices and daily averages. Use tariff data from the domain response where available, with an optional dedicated endpoint fallback.
- Added: System seasonal comfort enable/disable control and shutter seasonal comfort settings and status, including target lift, facade, temperature-source selection, derogation timestamp and covering type.
- Added: Outdoor weather readings through `system.weather`, including the current temperature and next-day 2 PM temperature, with support for temperatures below indoor heating limits.
- Added: Read-only Smart schedule overviews through `schedules.smart_schedules` and `schedules.smarts`, including rolling 24-hour commands, current state and expiration date.
- Added: System timezone identifier and energy-management properties for PCM connectivity, WEC version, WES availability and Reduce My Bill smart-follow status.
- Fix: Handle null Smart schedule collections, overviews and rolling views without breaking hub refresh.
- Fix: Initialize tariffs before the first refresh and isolate optional tariff endpoint failures from the main hub refresh.
- Changed: Replace the deprecated aiohttp `verify_ssl` connector argument with `ssl`.

## v1.7.10

- Fix: Preserve unknown OpenTherm heating activity and reject invalid room demand readings instead of reporting idle or raising comparison errors.
- Fix: Keep known OpenTherm rooms from falling back to relay output during connection loss; clients can restore this knowledge using `api_parameters.opentherm_ever_connected`.
- Fix: Poll the OpenTherm endpoint only while connected and isolate its connection/REST failures from the main hub refresh, clearing old boiler readings on failure.

## v1.7.9

- Added: Configure heating-actuator output types using `Relay` or `FilPilote` (asantaga/wiserHomeAssistantPlatform#797)
- Added: Configure dimmable-light output modes and power-on brightness, and expose manual level, scheduled percentage, and target percentage on all lights (asantaga/wiserHomeAssistantPlatform#790)
- Added: Configure smart-plug LED indicator modes and expose the next scheduled start and end dates (asantaga/wiserHomeAssistantPlatform#795)
- Fix: Use `ManualState` for PowerTag Control on/off commands because the hub accepts but ignores `RequestOutput` (asantaga/wiserHomeAssistantPlatform#805)
- Fix: Normalize smart-plug LED modes before sending commands, reject invalid modes, and route plug commands using the SmartPlug ID

## v1.7.8

- Added: Standalone equipment collection through `devices.equipments`, including equipment lookup, available control states, overview schedule IDs, and equipment/EVSE rated power values
- Added: Create, update, enable, disable, and delete native equipment under-power and over-power notifications
- Added: Enable or disable native smoke alarm notifications and configure window/door sensor notification modes
- Added: Hub automation collection through `automations`, with cached automation details (triggers, actions, and time constraints), enable/disable controls, notification controls, and deletion
- Fix: Retry requests over HTTPS when the hub redirects HTTP traffic or explicitly reports that HTTPS is required, while preserving the configured host and port mapping
- Fix: Send JSON command payloads containing `false`, `0`, or empty values instead of omitting them
- Fix: Accept successful EVSE commands with empty responses and preserve existing equipment telemetry when responses contain only changed fields
- Fix: Correct over-power notification data and preserve zero values, disabled states, and missing settings in partial notification records

## v1.7.7

- Fix: Avoid eager `aiofiles.os` imports during startup to prevent mixed-version import failures in Home Assistant (issue #763)
- Fix: Handle advancing a heating schedule when the next period is off (issue #657)

## v1.7.5

- Added: optional scheduled lower-temperature provider for Passive Mode
- Added: EVSE device support
- Added: Button panel battery status
- Added: Support for the `OffAfter2s` LED indicator mode
- Fix: Refine room heating state for OpenTherm systems

## v1.7.3

- Fix: Set min f/w version of 4.42.22 for https on gen2 hubs

## v1.7.0

- Added https support for v2 hubs -> required for some commands

## v1.6.7

- Added: provide battery level percentage is no battery voltage data

## v1.6.6

- Added: support SSL redirect on hub for future firmware

## v1.6.5

- Fix: improve status handling of hot water for hw climate mode

## v1.6.4

- Fix: fix issue of default extra config values not being provided

## v1.6.3

- Fix: fix error in temp validator from websocket schedule data that errored if a slot was set to off

## v1.6.2

- Refactor: Removed unused imports causing error in python3.13
- Fix: Add equipment data during deviuce build process

## v1.6.1

- Added: support for temperature and humidity sensors

## v1.6.0

- Refactored how devices are enumerated
- BREAKING CHANGE - threshold sensor is now a device attribute and not its own device
- Added: support for 2 gang light switches
- Added: support for threshold and UI configuration as device attributes
- Added: support for PTC devices
- Added: UUID now exists for all devices (for future use)
- Added: New attributes and stored extra config for Hot Water to support HW Climate automation in HA integration
- Added: Control of interacts with room climate for binary sensors

## v1.5.19

- Fixed error when BoilerInterface does not provide DeviceId field
- Fixed not supporting non ascii characters in schedule names
- Added ButtonPanel device support

## v1.5.18

- Better handle client response exeption and fit into retry routing

## v1.5.17

- Fixed error setting opentherm endpoint for fw above 4.32.46
- Added support for CFMT devices

## v1.5.16

- Added support for v2 opentherm endpoint for fw above 4.32.46

## v1.5.15

- Added additonal functions for v2 hub lights, equipments etc
- Added support for WindowDoor sensors
- Added support for Boiler Interface device

## v1.5.14

- Fix presets not using defined boost temp
- Set return value of energy sensors to None if not provided by hub
- Updated headers for hub query

## v1.5.13

- Updates to support v2 hub functions - @LGO44
- Add connection timeout to new retry function
- Increase http timeout from 10s to 20s

## v1.5.12

- Improve performance of hub read and retries
- Fix error is no status endpoint

## v1.5.11

- Improve error management
- Add additional debug logging

## v1.5.10

- Add retry routine to prevent hub response errors

## v1.5.9

- Force schedules endpoint to use http/1.0

## v1.5.8

- Handle chunked encoding if sent by the hub

## v1.5.7

- Fixed issue whereby lower target temp for passive mode was not being set correctly
- Added support for smoke alarm

## v1.5.6

- Added improved error handling for json decode errors

## v1.5.5

- Added addtional v2 hub attributes and switches

## v1.5.4

- Fixed issue whereby json conversion errors due to control characters in string

## v1.5.2

- Revert to aiohttp and fix errors with v3.9.x that caused move to httpx

## v1.5.1

- Fix nuances with httpx

## v1.5.0

- Move to httpx instead of aiohttp

## v1.4.0

- Add PowerTagE support
- Add new v2 hub cloud parameters
- Add new v2 hub capabilities info
- Add v2 hub equipment data to relevant devices
- Add tilt support for shutters
- Fix issue where non ASCII chars removed

## v1.3.9

- Fix for hub firmware bug whereby Away Mode Affects HotWater is turned off when cancelling overrides if no overrides exist.

## v1.3.8

- Correct relative modulation level opentherm parameter magnitude

## v1.3.7

- Amend battery to return None for voltage and percent if battery data not present

## 1.3.6

- Add new status class
- Fix error if passive mode room device offline

## v1.3.5

- Correct async error in extra_config

## v1.3.4

- Current temperature now returns none for room if TRV signal lost.

## v1.3.3

- Fixed issue in passive mode so that it works with 3 channel hub and different rooms on different channels

## v1.3.2

- Fixed issue ot maintaining some parameters after hub update
- Improved handling of extra config json errors
- Amended current_target_temp to use DisplayedSetPoint instead of CurrentSetPoint as this displays incorrectly in Eco mode

## 1.3.1

- Away mode overrides passive mode functions

## 1.3.0

- Rework passive mode functionality (may break previous code if using passive mode)

## 1.2.2

- Improve logic defining is_passive_mode property

## 1.2.1

- Code refactoring
- Added is_passive_mode property
- Corrected bug in passive mode automation to determine target temp

## 1.2.0

- Breaking Change - changes to passive mode from on or off to disabled, passive manual and passive follow schedule
- Support boost in passive mode
- Add additional opentherm parameters
- Fix not clearing overrides when enabling passive mode

## 1.1.1

- Fix issue setting on/off schedule - issue #349

## 1.1.0

- Added room passive mode automation control

## 1.0.2

- Fixed error in boost_all_rooms using old temp validation type (no longer supported)
- Fixed error in validating temps from yaml file

## 1.0.1

- Added endpoint parameter to set_opentherm_parameter

## 1.0.0

- Moved to stable build version
- Amended timeout error text
- Improved error handling for setting schedules
- Added temp sensor support for heating actuator
- Added support for network diagnostics
- Added support for non standard port
- Add boiler parameters to opentherm
- Support setting opentherm parameters

## 0.1.8

- Add url to exception messages
- Fix for unicode decode error

## 0.1.7

- Fixed error intiallising WiserUFHController class
- Made python3.9 compatible

## 0.1.6

- Remove debuggin print lines
- Remove session close on endpoint error

## 0.1.5

- Add ALL as special day option in schedule file for setting schedules from file

## 0.1.4

- Fix incorrect id used for schedule assignment in electrical devices

## 0.1.3

- Fixed issue in schedule.get_by_name

## 0.1.2

- Fixed calling wrong enpoint id for lights and shutters

## 0.1.0

- Initial asyncio release

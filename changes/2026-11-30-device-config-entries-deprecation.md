# Service device lookup without the deprecated `DeviceEntry.config_entries`

Date: 2026-11-30.

## Problem

Home Assistant 2026.11 writes a warning to the log once per run, the first time
one of the integration's services is called:

```
Detected that custom integration 'deep_cube' accesses `DeviceEntry.config_entries`,
which is deprecated because a device belongs to a single config entry; use
`DeviceEntry.config_entry_id` instead at custom_components/deep_cube/services.py,
line 39: for entry_id in device.config_entries:. This will stop working in
Home Assistant 2027.10.0
```

The warning is emitted by the core's usage reporter, which logs a given call
site only once per Home Assistant run; with an automation that starts the cube
every evening it shows up after every restart.

## Cause

`services.py` resolved the device of a `deep_cube.start_program` or
`deep_cube.stop_program` call to its config entry by walking
`device.config_entries`. Since Home Assistant 2026.11 a device belongs to a
single config entry and that attribute is deprecated in favour of
`DeviceEntry.config_entry_id`, to be removed in 2027.10.

## Solution

The replacement attribute does not exist in Home Assistant 2025.2, the oldest
version the integration supports (`hacs.json`). Instead of raising the minimum
version, the lookup no longer uses the device's list of config entries at all:

1. take the cube addresses from the device identifiers `(deep_cube, address)`
   that the integration itself registers in `entity.py`;
2. find the loaded config entry of the integration whose `address` matches
   (`hass.config_entries.async_loaded_entries(DOMAIN)`, available in both the
   oldest and the newest supported versions).

The behaviour is unchanged: a device of another integration, an unknown device
or a cube whose entry is not loaded still raises the `device_not_found`
validation error.

## Files

- `custom_components/deep_cube/services.py` — new lookup in `_coordinator`.
- `custom_components/deep_cube/manifest.json` — version 1.0.1.
- `changes/2026-11-30-device-config-entries-deprecation.md` — this file.

## Checks

- `pytest` — 40 passed (the protocol and translation tests; the services module
  has no tests, as it depends on Home Assistant).
- `py_compile` of `services.py` — OK.
- Deprecated attribute confirmed in the Home Assistant 2026.11.3 source:
  `DeviceEntry.config_entries` is a deprecated property returning
  `{self.config_entry_id}`; `DeviceEntry` of 2025.2.0 has no `config_entry_id`.
- Real installation, Home Assistant 2026.11.3, 2026-12-02: version 1.0.1
  installed into `/config/custom_components/deep_cube/` (previous copy kept in
  `/config/.backup/deep_cube-20261202-1.0.0`), `ha core check` OK, core
  restarted, the integration loaded and polled the cube. `deep_cube.stop_program`
  called through the REST API on the idle cube with the device id of the cube:
  HTTP 200 after 2.6 s, the battery sensor was re-reported at the moment of
  the call, no `homeassistant.helpers.frame` warning for `deep_cube` in the log.

## Limitations

A device must carry the `(deep_cube, address)` identifier. Devices created by
this integration always do; a device created by hand without it is not found.

## Rollback

Revert the commit: the previous lookup keeps working until Home Assistant
2027.10, only with the warning.

## 0.2.0b14
- Independent GPS and battery intervals (30–7200 seconds); defaults GPS 1200 seconds, battery 30 seconds. Explicitly configured values retained.
- Battery-only refresh requests do not explicitly request a new location. Apple can still return both values.
- Persist a security pause on recognized authentication errors and rate limits; require manual recovery and notify Home Assistant users.
- Use GPS interval for radius freshness checks.
- Live Apple testing is still pending; account lockout prevention is not guaranteed.

## 0.2.0b13
- Create, update and remove radius sensors live when options are saved; do not unload Apple devices or reauthenticate.
- Preserve sensor IDs and existing radius configurations. Apply polling interval changes without reconnecting.
- Hand an already authenticated client to setup in RAM instead of closing it and immediately attempting a second login.

## 0.2.0b12
- Explicit German settings menu labels and readable field names, even with cached translations.
- Native location selector displays and edits the radius on the map; multi-device creation retained.
- Include all three dashboard cards and automatic resource registration in legacy beta. No Apple authentication changes.

## 0.2.0b11
- Select multiple devices for a radius and create separate on/off sensors; edit existing sensors individually.

## 0.2.0b10
- Add radius sensor management directly under the account settings gear.

# Changelog

## 0.2.0b9 – Dashboard r8
- Apply the new flat dashboard to the legacy beta as well.
- Preserve existing login and polling behavior.
- Add help, settings shortcut and coordinate display; no additional geocoding service.


## 0.2.0b8 – Polling interval
- Default Apple device polling every 30 seconds; configurable from 30 to 1800 seconds.
- Preserve existing polling preferences and clamp scheduler bounds.
- Apple report cadence may differ; legacy provider dependencies unchanged.


## 0.2.0b7 – Simpler setup
- Start with Demo or all Apple devices; select discovered devices after login.
- Automatic default polling interval, optional device names on one page, no separate family setting during setup.
- Retain previous device selection on reauthentication if available.
- Existing AirTag entries remain supported; new manual AirTag imports are hidden from the simplified wizard. Automatic AirTag discovery remains unavailable.


## 0.2.0b6 – Map loading and device names
- Add individual device names during setup and accessory import.
- Register a new versioned map module and component to avoid stale offline-grid panels.
- Add explicit tile layers, timeout and reload handling. Browser validation pending.
- Apple provider dependencies and login behavior unchanged in this legacy beta.


## 0.2.0b5 – OpenStreetMap only
- OpenStreetMap loads automatically without a key or provider selection.
- Remove Google Maps integration and clear old browser-stored map preferences and keys.
- Reuse visible map tiles across updates and provide a map reload control and load-error notices.
- Preserve Beta 4 Apple password storage protections; live Home Assistant testing pending.


## 0.2.0b4 – Password storage and map settings
- Remove Apple passwords from new and migrated configuration entries, including nested account exports.
- Resume iCloud from its local session without a saved password; reauthentication when required.
- Add selectable map provider, Google road/satellite/hybrid and visible map-load errors.
- Google Maps requires a restricted browser API key; real HA and Google testing outstanding.


## 0.2.0b3 – Login diagnostics
- Do not treat every failed Apple login as a wrong password.
- Log only exception class and numeric HTTP/Apple error codes, including wrapped errors.
- Distinguish rate limiting and service errors from unconfirmed authentication failures.


## 0.2.0b2 – Apple sign-in fixes
- Handle unsuccessful 2FA delivery and explicitly request a fresh challenge.
- Separate verification and device-load errors; log sanitized exception classes.
- Preserve a stable client identity and close partially initialized sessions.
- Real Apple account verification still outstanding.


## 0.2.0b1 – First public beta
- Direct Apple login with code-based two-factor authentication.
- Authorized accessory import and Find My report polling.
- Independent sidebar map, battery sensors and supported-device sound buttons.
- German/English config flow, HACS metadata and GitHub Actions checks.
- No automatic migration from the 0.1 prototype. Real-account tests outstanding.

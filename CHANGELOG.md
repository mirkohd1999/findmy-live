# Changelog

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

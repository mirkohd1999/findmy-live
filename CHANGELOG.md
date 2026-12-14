## 0.3.0b3
- Request extended Apple sessions while keeping tokens and cookies in RAM.
- Validate an existing session before one bounded Find My context recovery; do not retry security refusals or rate limits. No automatic password login.
- Add mock tests for validation, recovery, security stop and extended login.
- The unofficial protocol remains unverified with live Apple accounts.

## 0.3.0b2
- Limit automatic Apple device reads to one per five minutes per active account session; faster battery settings read cached values. This is a conservative local policy, not a verified Apple limit.
- Serialize cache checks, requests and session closing; block further requests on recognized security failures and retain cooldown across integration reloads while the session lives.
- Keep GPS deadline tied to the last actual location request, not a cached read.
- RAM-only sessions still require manual authentication after a full Home Assistant restart. No live Apple verification.

## 0.3.0b1
- Replace the legacy Apple adapters with the project-owned native client. No third-party Apple client dependencies.
- Migrate legacy cloud and demo entries while retaining entry IDs, selected devices, aliases and options; manual Apple sign-in required. Old accessory entries require manual migration, not automatic conversion.
- Keep authentication state in RAM. Stop on recognized security failures and back off on temporary failures.
- Experimental: live Apple login and automatic AirTag retrieval remain unverified or unavailable. Do not treat this as a production-ready release.

## 0.3.0.dev22
- Independent GPS and battery intervals (30–7200 seconds); defaults GPS 1200 seconds, battery 30 seconds. Explicitly configured values retained.
- Battery-only refresh requests do not explicitly request a new location. Apple can still return both values.
- Persist a security pause on recognized authentication errors and rate limits; require manual recovery and notify Home Assistant users.
- Use GPS interval for radius freshness checks.
- Live Apple testing is still pending; account lockout prevention is not guaranteed.

## 0.3.0.dev21
- Create, update and remove radius sensors live when options are saved; do not unload Apple devices or reauthenticate.
- Preserve sensor IDs and existing radius configurations. Apply polling interval changes without reconnecting.
- Keep device selection and imported-report changes working without unconditional reloads.

## 0.3.0.dev20
- Explicit German settings menu labels and readable field names, even with cached translations.
- Native location selector displays and edits the radius on the map; multi-device creation retained.
- Retain automatic dashboard resources.

## 0.3.0.dev19
- Select multiple devices when creating a radius; each receives an independent binary sensor with the same center and radius. Existing sensors remain individually editable with stable IDs.

## 0.3.0.dev18
- Radius sensor management available directly in each account's settings gear, including creation, editing and removal. Existing sensors retain their entity IDs.
- Retain the optional separate Radius-Sensoren entry.

## 0.3.0.dev17
- Separate Radius-Sensoren configuration entry, created through Add integration / Add entry → FindMy Live → Radius-Sensoren.
- Create sensors across existing FindMy Live accounts or Demo without a new Apple login. Read existing Home Assistant tracker states every 30 seconds; no additional Apple requests.
- Existing radius sensors remain editable in their original account entry to preserve entity IDs and automations. No automatic migration or deletion.

## 0.3.0.dev16
- Configure multiple geofence binary sensors through the integration options: device, map center and radius (1–100,000 m).
- On inside, off outside; missing/stale positions or failed updates are unavailable. Freshness limit is the greater of 15 minutes or twice the polling interval.
- Edit or remove individual sensors; distance in meters and radius exposed as attributes. Works with Demo and existing authorized locations; no extra Apple requests.

## 0.3.0.dev15
- Register dashboard cards on integration setup and entry setup/reload.
- Serialize registration and update the existing resource instead of adding duplicates.
- Delayed frontend loader for read-only YAML resources or storage registration failure.

# Native development

## 0.3.0.dev14
- Six distinct fixed fictional demo device locations with model-specific icons and sample battery values.
- Retain original demo IDs; refresh timestamps only, never move demo markers.
- No real Apple calls or sound commands; add three offline fixture tests.


## 0.3.0.dev13
- Reuse the active Apple session for device additions.
- Allow adding previously discovered devices from non-credential metadata even when the session is unavailable.
- Keep existing selections and settings; new locations still require valid authentication.


## 0.3.0.dev12
- Register cards as Lovelace storage resources instead of general frontend scripts.
- Load existing resources before writing; update only the FindMy Live module, never replace unrelated resources.
- Preserve YAML resources and provide manual registration fallback; tracking setup remains independent of resource registration failures.


## 0.3.0.dev11
- Add three own Lovelace cards (map, device overview, individual device) with graphical editors.
- Register frontend module automatically; manual dashboard resource fallback documented.
- Use existing HA states and services without extra Apple polling or dependencies.
- Live Home Assistant card-picker and browser validation pending.


## 0.3.0.dev10
- Match the flat dashboard design: continuous device sidebar, full-width map, compact controls and detail footer.
- Add working help dialog and link to integration settings; show actual coordinates rather than guessed addresses.
- Versioned r8 module; no provider or authentication changes.


## 0.3.0.dev9
- Restore manual authorized AirTag report import in the Apple account options menu.
- Keep Demo/Apple as the two initial choices. Add or update imported AirTags on the existing map.
- Store only name and generated ID in options; decrypted points in RAM, unknown until reimport after restart.
- Automatic accessory discovery and worldwide network fetch remain unimplemented; no Apple client dependencies added.


## 0.3.0.dev8
- Restyle dashboard using native Home Assistant theme variables and responsive layout.
- Device cards with model icons, battery bars and report timestamps; clear selected-device detail bar.
- Floating zoom and center controls, device count, and refresh progress.
- Keep OpenStreetMap and existing location logic; new r7 module avoids stale custom elements.
- No additional libraries or geocoding service. Browser validation pending.


## 0.3.0.dev7
- Add previously skipped or newly discovered Apple devices from the options menu.
- Preserve configured devices, aliases, and polling preferences; add new device IDs without storing credentials.
- No automatic AirTag discovery; live Home Assistant validation pending.


## 0.3.0.dev6
- Default device polling every 30 seconds; configurable from 30 to 1800 seconds.
- Preserve existing polling preferences and clamp scheduler bounds.
- Apple report cadence may differ; manual AirTag imports do not become live reports.


## 0.3.0.dev5
- Simplify entry setup to Demo or Apple; discover devices after login.
- Preselect discovered devices, automatic 120-second default interval, optional names on one page.
- Preserve existing selection during reauthentication when possible.
- Existing manual AirTag imports and local GPS entries remain usable; no new entry creation for these modes in the simplified wizard. Automatic AirTag discovery remains unavailable.


## 0.3.0.dev4
- Add per-device display names during Apple and HA GPS setup.
- Use aliases in map markers and newly created devices.
- New versioned map module and custom-element name to avoid stale offline-grid panels.
- Explicit tile layers, timeout and reload handling. Live browser verification pending.


## 0.3.0.dev3
- Add independent offline encrypted AirTag report decoder and authorized GUI import/update.
- Preserve original observation time and keep keys/reports out of config entries.
- Use existing Home Assistant cryptography primitives.
- No automatic Apple accessory key export, network report retrieval, or AirTag sound. Live validation pending.


## 0.3.0.dev2
- Experimental own Apple web sign-in, SRP, trusted-device verification and Find My device requests.
- RAM-only session handoff and reauthentication after restart.
- Device selection and sound request GUI; no extra runtime packages.
- Offline protocol tests; live Apple/HA validation and cryptographic review outstanding.
- No AirTag report client or beta release.


## 0.3.0.dev1
- Standalone foundation with no additional runtime packages.
- Demo and optional HA GPS source.
- Native Apple authentication, 2FA, AirTag reports and sound are not implemented.
- No migration from previous beta; test separately.

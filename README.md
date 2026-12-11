# FindMy Live – Native Entwicklung

> **Entwicklungszweig 0.3.0.dev1. Kein offizielles Beta-Update.** Nicht auf einer bestehenden FindMy-Live-Installation installieren. Der bisherige Beta-Zweig main bleibt unverändert.

Ziel: vollständig eigenständiger Apple-Client, eigener Einrichtungsassistent und eigene Kartenoberfläche ohne fremde Apple-Client-Bibliotheken oder kopierten Integrationscode.

## Aktueller Stand

- Keine zusätzlichen Python-Pakete in der Manifest-Requirements-Liste.
- Eigene Provider-Schnittstelle, Geräte- und Akku-Entitäten, GUI-Konfiguration und OpenStreetMap-Panel.
- Demo-Modus mit fiktiven Daten.
- Optionaler, lokaler Lesezugriff auf bereits vorhandene HA-device_tracker-Entitäten (keine zusätzliche Integration wird installiert; echte Koordinaten setzen eine vorhandene GPS-Datenquelle voraus).
- Direkte Apple-Anmeldung, 2FA, AirTag-Berichte und Klingeln sind in diesem Entwicklungszweig **noch nicht implementiert**. Der Assistent nimmt keine Apple-Anmeldedaten entgegen.
- Die benötigten Home-Assistant-Core-Schnittstellen und OpenStreetMap-Kartenkacheln bleiben systembedingte Abhängigkeiten. Keine zusätzlichen JavaScript-Bibliotheken.

## Test

Nur auf einem separaten Home-Assistant-Testsystem installieren. Ordner custom_components/findmy_live nach /config/custom_components kopieren, neu starten, Integration FindMy Live (Native development) hinzufügen und Demo auswählen. OpenStreetMap lädt sichtbare Kartenkacheln über das Internet; der Anbieter erhält Anfragen zur angezeigten Region. Keine Migration von Beta 5 und kein Release auf main. Der Demo-Modus und HA-GPS-Modus sind noch nicht in einem laufenden Home Assistant getestet.

## Anforderungen an den eigenen Apple-Client

Siehe [Entwicklungsplan](docs/NATIVE_CLIENT.md). Apple veröffentlicht keine allgemeine unterstützte Schnittstelle für den hier gewünschten Abruf der Geräte und AirTags eines Apple-Accounts. Eine eigenständige, sichere und funktionsfähige Implementierung muss erst entwickelt und mit autorisierten Testgeräten validiert werden. Keine Anmeldedaten, Sitzungsdaten, Zubehörschlüssel oder echten Koordinaten auf GitHub veröffentlichen.

MIT-Lizenz.

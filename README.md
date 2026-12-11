# FindMy Live – Native Entwicklung

> **0.3.0.dev2 – experimenteller Entwicklungsstand, kein Beta-Release.** Nicht auf einer bestehenden FindMy-Live-Installation installieren. Der Hauptzweig main bleibt unverändert. Kein Live-Test mit einem echten Apple-Konto, keine bestätigte Apple-Kompatibilität und kein Sicherheitsaudit.

## Aktueller Stand

- Eigener iCloud-Webclient mit HTTP/TLS und In-Memory-CookieJar aus der Python-Standardbibliothek, ohne pyicloud, FindMy.py oder weitere installierte Pakete.
- Experimenteller SRP-Anmeldeablauf, vertrauenswürdiges Gerät mit sechsstelliger 2FA, Geräteabruf und Klingelanfrage.
- Eigene GUI für Anmeldung, Geräteauswahl und Einstellungen, Deutsch/Englisch; OpenStreetMap-Panel.
- E-Mail und Passwort nur zur Anmeldung im RAM; keine Passwort- oder Cookie-Dateien. Sitzung im RAM, erneute Anmeldung nach vollständigem HA-Neustart. Im Konfigurationseintrag bleiben eine pseudonyme SHA-256-Kennung und Geräteeinstellungen. Die Kennung ist kein Schutz gegen das Erraten bekannter E-Mail-Adressen. RAM schützt nicht gegen privilegierte Prozesse, Swap oder Speicherabbilder.
- Demo und optional vorhandene HA-GPS-Entitäten.
- AirTag-/Find-My-Netzwerk-Berichte, SMS-2FA, Hardware-Schlüssel und Passkeys sind noch nicht implementiert.
- Apple-Webprotokoll ist inoffiziell. Ein erfolgreiches Ergebnis in simulierten Tests bedeutet nicht, dass die echte Anmeldung funktioniert. Keine Sicherheitsfunktionen bei Apple abschalten.

## Installation zum Entwicklertest

Nur auf einem separaten Testsystem. Ordner custom_components/findmy_live nach /config/custom_components kopieren, neu starten, Integration FindMy Live (Native development) hinzufügen. Zuerst Demo testen. Danach kann mit einem eigenen Testaccount die experimentelle Apple-Option geprüft werden. Keine Migration von Beta 5 und kein Release auf main.

Bei Apple-Fehlern nicht wiederholt anmelden. In Home Assistant unter Einstellungen → System → Protokolle nach Native Apple client suchen; Fehlerphase und numerischer HTTP-Status reichen für die Diagnose. Niemals Passwörter, Bestätigungscodes, Sitzungsdaten oder tatsächliche Standortdaten in Issues veröffentlichen.

OpenStreetMap lädt sichtbare Kartenkacheln über das Internet. Der Anbieter erhält Anfragen zur angezeigten Region. Home Assistant und seine nativen APIs bleiben die Zielplattform. Keine zusätzliche Frontend-Bibliothek.

## Entwicklungsreferenzen

Die eigene Implementierung orientiert sich an öffentlich beschriebenen Protokollabläufen, nicht an kopiertem Integrationsquellcode:
- [RFC 5054](https://www.rfc-editor.org/rfc/rfc5054) – standardisierte SRP-Gruppe.
- [Öffentliche Beschreibung des Apple-Webprotokolls](https://github.com/Sank6/iCloud-Keychain-for-Linux/blob/main/RESEARCH.md) – Protokollbeschreibung, kein übernommener Quellcode.
- [Apple Find My](https://developer.apple.com/find-my/) – offizielle Zubehörprogramm-Informationen.

Siehe [Entwicklungsplan und Freigabekriterien](docs/NATIVE_CLIENT.md). MIT-Lizenz.

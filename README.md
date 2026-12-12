# FindMy Live – Native Entwicklung

> **0.3.0.dev12 – experimenteller Entwicklungsstand, kein Beta-Release.** Nicht auf einer bestehenden FindMy-Live-Installation installieren. Der Hauptzweig main bleibt unverändert. Kein Live-Test mit einem echten Apple-Konto, keine bestätigte Apple-Kompatibilität und kein Sicherheitsaudit.

## Aktueller Stand

- Eigener iCloud-Webclient mit HTTP/TLS und In-Memory-CookieJar aus der Python-Standardbibliothek, ohne pyicloud, FindMy.py oder weitere installierte Pakete.
- Experimenteller SRP-Anmeldeablauf, vertrauenswürdiges Gerät mit sechsstelliger 2FA, Geräteabruf und Klingelanfrage.
- Eigene GUI für Anmeldung, Geräteauswahl und Einstellungen, Deutsch/Englisch; OpenStreetMap-Panel.
- E-Mail und Passwort nur zur Anmeldung im RAM; keine Passwort- oder Cookie-Dateien. Sitzung im RAM, erneute Anmeldung nach vollständigem HA-Neustart. Im Konfigurationseintrag bleiben eine pseudonyme SHA-256-Kennung und Geräteeinstellungen. Die Kennung ist kein Schutz gegen das Erraten bekannter E-Mail-Adressen. RAM schützt nicht gegen privilegierte Prozesse, Swap oder Speicherabbilder.
- Demo; bestehende HA-GPS-Einträge bleiben unterstützt, Neueinrichtung über den vereinfachten Assistenten entfällt.
- Eigene lokale AirTag-Berichtsent­schlüsselung mit GUI-Import und Aktualisierung (experimentell); kein automatischer Abruf aus dem Find-My-Netzwerk. SMS-2FA, Hardware-Schlüssel und Passkeys sind noch nicht implementiert.
- Apple-Webprotokoll ist inoffiziell. Ein erfolgreiches Ergebnis in simulierten Tests bedeutet nicht, dass die echte Anmeldung funktioniert. Keine Sicherheitsfunktionen bei Apple abschalten.

## Installation zum Entwicklertest

Nur auf einem separaten Testsystem. Ordner custom_components/findmy_live nach /config/custom_components kopieren, neu starten, Integration FindMy Live (Native development) hinzufügen. Zuerst Demo testen. Danach kann mit einem eigenen Testaccount die experimentelle Apple-Option geprüft werden. Keine Migration von Beta 5 und kein Release auf main.

Bei Apple-Fehlern nicht wiederholt anmelden. In Home Assistant unter Einstellungen → System → Protokolle nach Native Apple client suchen; Fehlerphase und numerischer HTTP-Status reichen für die Diagnose. Niemals Passwörter, Bestätigungscodes, Sitzungsdaten oder tatsächliche Standortdaten in Issues veröffentlichen.

OpenStreetMap lädt sichtbare Kartenkacheln über das Internet. Der Anbieter erhält Anfragen zur angezeigten Region. Home Assistant und seine nativen APIs bleiben die Zielplattform. Keine zusätzliche Frontend-Bibliothek. Für die AirTag-Entschlüsselung werden etablierte kryptografische Funktionen der bereits in Home Assistant vorhandenen cryptography-Bibliothek genutzt, keine neue Apple-Client-Abhängigkeit.

Siehe [Entwicklungsplan und Freigabekriterien](docs/NATIVE_CLIENT.md). MIT-Lizenz.

## AirTag-Berichtimport (experimentell)

[Importformat und Grenzen](docs/AIRTAG_REPORTS.md). Der manuelle AirTag-Berichtimport ist nach Apple-Einrichtung unter Konfigurieren → AirTag-Bericht importieren erreichbar. Bestehende separate Import-Einträge bleiben unterstützt. Es handelt sich nicht um eine Live-Ortung: kein automatisches Schlüssel-Exportwerkzeug, keine Apple-Netzwerk-Anmeldung für Zubehör und kein automatischer Berichtabruf. Der letzte Standort bleibt im laufenden Prozess; Home Assistants Recorder kann Standortentitäten dauerhaft protokollieren. Nach vollständigem Neustart erneut importieren. Keine Schlüssel oder Berichte in Issues hochladen.

## Karte und Gerätenamen

Beim Start stehen nur Demo und Apple zur Auswahl. Nach Anmeldung und gegebenenfalls 2FA werden die verfügbaren Apple-Geräte angezeigt. Alle sind bei Neueinrichtung vorausgewählt; Namen lassen sich optional gemeinsam auf einer Seite bearbeiten. Intervall (30 Sekunden) und Anzeige werden automatisch eingerichtet. Freigegebene Familiengeräte können bei Neueinrichtung in der Auswahl erscheinen. Der Name erscheint auf der Karte und bei neu angelegten Geräten in Home Assistant. AirTag-Berichtimporte besitzen bereits ein Namensfeld.

Die neue Oberfläche zeigt im Kopf **r8**. Falls du noch ein Koordinatengitter siehst, aktualisiere das Paket, starte Home Assistant neu und lade die Seite erneut. OpenStreetMap muss im Browser erreichbar sein. Wenn Kacheln nicht geladen werden, zeigt die Karte nach spätestens 15 Sekunden einen Hinweis. Mit **Karte neu laden** kannst du es erneut versuchen. Kein anderer Kartenanbieter und keine zusätzliche Bibliothek.

Die technischen Abfrageintervalle können nach der Einrichtung unter Konfigurieren geändert werden. Nach einem Neustart genügt die erneute Anmeldung, sofern alle zuvor gewählten Geräte verfügbar sind. Automatische AirTag-Erkennung ist noch nicht implementiert.

Standortabfrage: Standard 30 Sekunden bei neuen Einträgen; unter Konfigurieren sind 30–1800 Sekunden wählbar. Bestehende Intervalle bleiben erhalten. Apple liefert nicht bei jeder Abfrage einen neuen Standort und kann häufige Anfragen begrenzen. Bei Fehlern ein längeres Intervall wählen. Manuell importierte AirTag-Berichte werden dadurch nicht automatisch erneuert.

## Weitere Geräte nachträglich hinzufügen

Einstellungen → Geräte & Dienste → FindMy Live → Konfigurieren → Weitere Geräte hinzufügen. Die Liste wird vom verbundenen Apple-Account neu abgefragt. Wähle die gewünschten bisher nicht eingebundenen Geräte und speichere. Vorhandene Geräte, Namen und Abfrageintervalle bleiben erhalten. Die Integration lädt sich neu, neue Entitäten erscheinen automatisch. Falls die RAM-Sitzung abgelaufen ist, zuerst erneut anmelden. Nur vom Apple-Client gemeldete Geräte sind verfügbar; automatische AirTag-Erkennung ist noch nicht implementiert.

## Überarbeitete Oberfläche (dev8)

Schlichte, an Home Assistant angepasste Oberfläche mit dessen Hell-/Dunkel-Theme, Gerätesymbolen, Akkuanzeige, Gerätezähler, klarer Auswahl und schwebenden Kartensteuerungen. Standortdetails zeigen ausschließlich die gemeldeten Daten (keine zusätzliche Adressabfrage). Der Kartenanbieter bleibt OpenStreetMap. Neue Modulkennung r7; Browser- und HA-Praxistest stehen noch aus.

## AirTags im Apple-Eintrag (dev9)

Unter Einstellungen → Geräte & Dienste → FindMy Live → Konfigurieren → AirTag-Bericht importieren (manuell) lassen sich autorisierte verschlüsselte Berichte hinzufügen und aktualisieren. Die zwei Startoptionen Demo/Apple bleiben unverändert. Nur Name und zufällige ID werden in den Optionen gespeichert; private Schlüssel und Berichte nicht. Nach einem vollständigen Neustart sind die Berichte erneut zu importieren; die Namen bleiben erhalten. Dies ist kein direkter Abruf aus Apples Find-My-Netzwerk. Ein gewöhnlicher Apple-Login genügt nicht zur AirTag-Ortung. Home Assistants Recorder kann Standortentitäten protokollieren.

## Dashboard r8

Kompaktes, flaches Dashboard nach der Designvorlage: durchgehende Geräteleiste, große randlose Kartenfläche im Kartenpanel, schwebende Zoomsteuerung, Geräteinformationen unten, Hilfe und Link zu den Home-Assistant-Integrationseinstellungen. Das Theme folgt Home Assistant. Standortkoordinaten statt unbestätigter Adressen; kein zusätzlicher Geocoding-Dienst. Nach Update HA neu starten und Browser neu laden. Die Kopfzeile zeigt r8. Apple- und AirTag-Funktionen bleiben unverändert.


## Eigene Dashboard-Karten (dev11)

FindMy Live registriert zusätzlich zum Seitenmenü drei eigene Lovelace-Karten:

- **FindMy Live – Standortkarte**: OpenStreetMap, alle oder ausgewählte Geräte, Kartenhöhe und optionale Details.
- **FindMy Live – Geräteübersicht**: Liste mit Gerätenamen, Modellsymbol, Akku und letztem Standortbericht; Klick öffnet die HA-Entitätsdetails.
- **FindMy Live – Einzelgerät**: Informationen und Klingeln für ein ausgewähltes unterstütztes Gerät.

Nach Aktualisierung und Home-Assistant-Neustart den Browser vollständig neu laden. Eigenes Dashboard öffnen → Bearbeiten → Karte hinzufügen → nach FindMy Live suchen. Im grafischen Editor die Geräte auswählen (leere Mehrfachauswahl = alle), Titel und bei der Standortkarte Höhe und Details einstellen. Kein YAML erforderlich. Karten lesen vorhandene HA-Entitäten; keine zusätzlichen periodischen Apple-Abfragen. Die manuelle Aktualisierung der Standortkarte nutzt den vorhandenen HA-Aktualisierungsdienst.

Die Integration registriert das JavaScript-Modul beim Start als Lovelace-Ressource im Storage-Modus. YAML-Ressourcen bleiben unangetastet. Falls die automatische Registrierung nicht möglich ist, erscheint ein Hinweis im Systemprotokoll. Falls Karten im Auswahldialog fehlen (z.B. alter Browser-/App-Cache), als Fallback in den Dashboard-Ressourcen die URL `/findmy_live_assets/cards.js?v=0.3.0.dev12` als JavaScript-Modul hinzufügen. In der HA-App gegebenenfalls das Frontend neu laden. Für Panel-Dashboards ist die explizite Ressourcendefinition zuverlässiger. Nur die Kartenbibliothek wird geladen, keine Zugangsdaten. Die Karten zeigen die dem jeweiligen HA-Benutzer zugänglichen Entitäten; Dashboard-Sichtbarkeit und Entitätszugriff entsprechend konfigurieren. Der Browser-Praxistest steht aus.


## Karten fehlen? (dev12)
Einstellungen → Dashboards → ⋮ → Ressourcen. Dort muss `/findmy_live_assets/cards.js?v=0.3.0.dev12` als JavaScript-Modul stehen. Wenn nicht, manuell hinzufügen. Bestehende FindMy-Live-Ressource aktualisieren, nicht doppelt hinzufügen. Andere Ressourcen nicht verändern. Danach Browser/App vollständig neu laden. Bei 404 bitte den installierten Zweig und die Version prüfen. Das Hauptrepository main enthält diese Karten nicht.

## Geräte ohne erneute Anmeldung hinzufügen (dev13)

Einstellungen → Geräte & Dienste → FindMy Live → Konfigurieren → Weitere Geräte hinzufügen. Eine gültige RAM-Sitzung wird wiederverwendet. Falls Apple nicht erreichbar ist oder die Sitzung fehlt, können bereits erkannte Geräte aus der gespeicherten Geräteliste ausgewählt werden. Diese Liste enthält nur Geräte-IDs, Namen und Gerätetypen, keine Apple-Zugangsdaten, Sitzungen oder Koordinaten. Bei bestehenden Installationen wird die Liste bei der nächsten erfolgreichen Anmeldung bzw. beim Speichern weiterer Geräte befüllt. Nach einem vollständigen HA-Neustart oder bei abgelaufener Sitzung ist für aktuelle Apple-Standorte weiterhin eine erneute Anmeldung erforderlich. Noch nie erkannte Geräte benötigen einen erfolgreichen Apple-Abruf. Die bestehende Auswahl und das Abfrageintervall bleiben erhalten.

## Demo mit festen Standorten (dev14)

Sechs fiktive Geräte (iPhone, AirTag, Apple Watch, iPad, MacBook, AirPods) erhalten unterschiedliche feste Beispielkoordinaten im Raum Berlin/Potsdam. Bei jeder Aktualisierung bleiben alle Koordinaten und Beispielakkustände unverändert; nur der simulierte Meldungszeitpunkt wird aktualisiert. Kein Apple-Konto, keine echten Standortdaten, keine Klingelanfrage. Bestehende Demo-Geräte bleiben erhalten; nach dem Update und Neustart erscheinen die zusätzlichen Geräte automatisch.

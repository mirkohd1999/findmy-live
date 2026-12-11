# FindMy Live

> **Experimentelle Beta – in Vorbereitung. Noch nicht zur Installation freigegeben.**

**Eigenständige Home-Assistant-Integration für Apple-Geräte und eigene Find-My-Zubehörgeräte.**

> **0.2.0b9 – öffentliche experimentelle Beta.** Nicht offiziell von Apple oder Home Assistant. Anmeldung, Installation und echte Ortung wurden noch nicht auf einer laufenden Home-Assistant-Installation getestet. Zuerst den Demo-Modus in einem Testsystem verwenden. Kein sicherheitskritisches System darauf aufbauen.

[Releases](https://github.com/mirkohd1999/findmy-live/releases) · [Fehler melden](https://github.com/mirkohd1999/findmy-live/issues) · [Automatische Prüfungen](https://github.com/mirkohd1999/findmy-live/actions)

## Funktionen

- Grafischer Einrichtungsassistent auf Deutsch und Englisch, ohne YAML.
- Direkte Apple-Anmeldung über pyicloud, mit interaktivem sechsstelligen 2FA-Code; Auswahl der verfügbaren Geräte, optional Familienfreigabe.
- Eigenes Kartenpanel in der Seitenleiste: Geräteauswahl, Zoom, Verschieben, Genauigkeitsradius, letzter Meldezeitpunkt, manuelle Aktualisierung. OpenStreetMap wird automatisch geladen; kein API-Schlüssel erforderlich. Bei Ladeproblemen gibt es eine Schaltfläche zum erneuten Laden der Karte.
- device_tracker, Akku-Sensor und Klingel-Button für iCloud-Geräte; Klingeln mit Bestätigung im Kartenpanel. Apple entscheidet über die tatsächliche Ausführung; AirTag-Klingeln wird nicht unterstützt.
- Direkte Abfrage von Find-My-Netzwerk-Berichten über findmy für autorisiert importiertes Zubehör. Separater Einrichtungsablauf mit 2FA und Import der vorhandenen Zubehör-JSON. Kein automatischer Import aller AirTags; kein Umgehen von Geräteschutz oder Anti-Stalking-Funktionen.
- Demo-Modus mit fiktiven Standorten in Berlin, ohne Apple-Zugangsdaten; keine Klingelaktionen.
- Polling: 30 Sekunden für neue Apple-Geräte, 300 Sekunden für bestehende Zubehör-Einträge ohne eigene Intervallwahl (konfigurierbar 30–1800 Sekunden). Die Karte reagiert auf HA-Entitätsänderungen, Apple liefert jedoch keine garantierte Live-GPS-Übertragung. Standortzeit bleibt die vom Anbieter gemeldete Zeit, nicht der Abfragezeitpunkt.

## Installation der Beta

1. Backup erstellen. Ein separates Testsystem wird empfohlen.
2. In HACS unter Integrationen das Menü für benutzerdefinierte Repositories öffnen (bzw. in einer unterstützten Marketplace-Version aus Link hinzufügen).
3. https://github.com/mirkohd1999/findmy-live als Integration hinzufügen. Falls nötig die Anzeige von Beta-Versionen aktivieren und 0.2.0b9 auswählen, sobald das Vorabrelease verfügbar ist.
4. Integration installieren, Home Assistant neu starten.
5. Einstellungen → Geräte & Dienste → Integration hinzufügen → **FindMy Live**.
6. Zunächst Demo wählen. Links in der Seitenleiste **FindMy Live** öffnen. Die OpenStreetMap-Straßenkarte wird automatisch geladen.
7. Für echte Apple-Geräte einen weiteren Eintrag anlegen: eigenen Apple-Account anmelden, Bestätigungscode eingeben, Geräte auswählen und speichern. Apple-Geräte und AirTags können als getrennte Einträge eingerichtet werden.

Ohne HACS/Marketplace: Ordner custom_components/findmy_live mit einem Dateimanager nach /config/custom_components/findmy_live kopieren. Neustart und Schritt 5–7. Zielversion Home Assistant ab 2026.10, noch nicht in HA verifiziert. Eine ältere 0.1.0-Installation zuerst entfernen, dann die neue Version installieren; keine automatische Migration. Eine Aufnahme in einen offiziellen Katalog ist noch nicht beantragt.

## AirTags

Apple bietet keine öffentliche Schnittstelle zum automatischen Auflisten aller AirTags im Apple-Account. FindMy Live kann vorhandene, autorisiert exportierte FindMy.py-Zubehördateien einlesen. Diese enthalten sensible Daten. Nicht an Dritte weitergeben und nicht auf GitHub hochladen. Der manuelle AirTag-Import ist für neue Einträge im vereinfachten Startassistenten nicht mehr verfügbar. Bestehende Einträge bleiben unterstützt. Die Standortabfrage benötigt keinen laufenden Mac, aber die Beschaffung einer kompatiblen Datei ist abhängig von macOS und kann auf aktuellen Geräten nicht möglich sein. Eine grafische Export-App ist nicht enthalten. Es gibt keine Unterstützung für beliebige fremde Tags oder geteilte AirTags ohne kompatiblen Export. Auch mit gültigen Daten können Berichte verspätet sein oder fehlen.

## Datenschutz und Grenzen

- Nur eigene Geräte und ausdrücklich autorisierte Geräte verbinden. Keine heimliche Ortung.
- Seit Beta 4 wird das Apple-Passwort nicht mehr im HA-Konfigurationseintrag gespeichert. Die Migration von Version 2 entfernt gespeicherte Passwortfelder, auch aus exportierten FindMy-Sitzungen. Die Apple-Account-Adresse, Sitzungstoken, Cookies und Zubehörschlüssel bleiben lokal gespeichert und sind vertraulich; keine zusätzliche Verschlüsselung. Abgelaufene Sitzungen können eine erneute Anmeldung erfordern. Alte HA-Backups können weiterhin Passwörter enthalten; diese separat schützen oder nach eigener Prüfung löschen. HA-Backups und Administratorzugänge entsprechend schützen. Bei Entfernen eines Eintrags wird sein Cloud-Sitzungsordner gelöscht. Entfernen eines Eintrags löscht nicht zwangsläufig vorhandene HA-Historie oder Apple-seitige Sitzungen.
- Das Panel ist Administratoren vorbehalten; die Entitäten unterliegen den normalen HA-Zugriffsrechten. Recorder kann Standortdaten speichern; HA-Historie bei Bedarf begrenzen. Nicht öffentlich freigeben.
- OpenStreetMap ist der einzige Kartenanbieter. Der Browser lädt sichtbare Kartenkacheln direkt von tile.openstreetmap.org; der Anbieter erhält Anfragen zur angezeigten Region und übliche Verbindungsdaten. Gerätenamen und Apple-Zugangsdaten werden nicht an den Kartenanbieter gesendet. Für umfangreiche OSM-Nutzung ist ein geeigneter eigener Kartenanbieter nötig.
- Die Bibliothek findmy nutzt einen lokalen Anisette-Provider, der benötigte Bibliotheken herunterladen kann. Hardware-/Passkey-Anmeldung ist in dieser Beta nicht unterstützt. Apple-Schutz nicht abschalten.
- Keine Apple-Personenliste, keine AirTag-Tonauslösung, keine verlorenen Modi und kein Fernlöschen. Die inoffiziellen Schnittstellen können sich ändern.
- Für mehr Geräte oder geänderte Auswahl den Apple-Eintrag neu konfigurieren (derzeit ggf. entfernen und neu hinzufügen). Unter Konfigurieren kann das Intervall geändert werden. Reauthentifizierung für abgelaufene Sitzungen ist vorgesehen.

## Apple-Anmeldung: Fehlerbehebung

Verwende das normale Apple-Account-Passwort, kein app-spezifisches Passwort. Wenn kein Code ankommt oder der Code abgelaufen ist, wähle im Bestätigungsdialog **Neuen Code anfordern** und lasse das Codefeld leer. Bei wiederholten Apple-Fehlern nicht fortlaufend neue Codes anfordern. Unter Einstellungen → System → Protokolle nach FindMy Live suchen; die Integration protokolliert Fehlerklasse, Phase und numerische HTTP-/Apple-Fehlercodes, nicht Zugangsdaten. Die Beta wurde noch nicht mit einem echten Account getestet.

## Beta testen und Fehler melden

Die GitHub-Actions-Datei führt Syntaxprüfung und lokale Modelltests aus. Diese Tests bestätigen noch keine Kompatibilität mit Home Assistant oder Apple. Bei Fehlern bitte ein Issue mit HA-Version, FindMy-Live-Version, Gerätetyp, Beschreibung und anonymisierten Fehlermeldungen anlegen. Niemals Apple-Passwörter, 2FA-Codes, Sitzungsdaten, Zubehör-JSON oder echte Koordinaten veröffentlichen.

Vor einer stabilen Veröffentlichung müssen auf einem separaten HA-Testsystem Demo, Apple-Login, 2FA, Aktualisierung, Klingeln, Neustart, Reauthentifizierung und AirTag-Import geprüft werden. Der Release-Workflow erstellt für diese erste Beta nach erfolgreichen lokalen Prüfungen ein GitHub-Prerelease, sofern GitHub Actions und Schreibberechtigungen verfügbar sind.

## Entwicklung und unabhängige Bibliotheken

Eigenständige Implementierung ohne Abhängigkeit von anderen Community-Integrationen. Python-Abhängigkeiten werden über PyPI installiert und haben eigene Lizenzen:

- [pyicloud](https://github.com/timlaing/pyicloud), [API-Dokumentation](https://pyicloud.readthedocs.io/en/latest/)
- [FindMy.py](https://github.com/malmeloo/FindMy.py), [Dokumentation](https://docs.mikealmel.ooo/FindMy.py/)
- [Home Assistant custom panels](https://contributors.home-assistant.io/frontend/custom-ui/panel/)

Lizenz: MIT. Apple, AirTag und Find My sind Marken ihrer jeweiligen Inhaber.

## OpenStreetMap (Beta 5)

Die Karte ist automatisch aktiv und benötigt keinen API-Schlüssel. Wenn keine Kartenkacheln geladen werden, den Browser-Netzwerkzugriff auf https://tile.openstreetmap.org prüfen und **Karte neu laden** wählen. Die bisherigen Google-Kartendateien wurden entfernt; beim ersten Öffnen des Panels werden alte Karteneinstellungen samt API-Schlüssel aus dem lokalen Browserspeicher entfernt. Die Kartenansicht muss noch in Home Assistant getestet werden. [OpenStreetMap Tile Usage Policy](https://operations.osmfoundation.org/policies/tiles/).

Die Beta-4-Migration entfernt Passwörter aus den aktiven Konfigurationseinträgen, nicht aus früheren Backups oder anderen Kopien. Sitzungstoken bleiben geheim. Eine vollständig speicherfreie Anmeldung über Neustarts ist in dieser Version nicht vorgesehen. Bei AirTag-Sitzungsablauf kann eine neue Anmeldung nötig sein.

## Karte und Gerätenamen

Nach der Geräteauswahl kannst du optional auf einer gemeinsamen Seite eigene Anzeigenamen vergeben. Die Anzeigenamen erscheinen auf der Karte und bei neu angelegten Geräten. Die neue Kartenoberfläche zeigt **r8** im Kopf. Aktualisiere das Paket, starte Home Assistant neu und lade den Browser erneut. Wenn OpenStreetMap nicht erreichbar ist, zeigt das Panel eine Fehlermeldung. **Karte neu laden** startet einen neuen Versuch.

## Einfacher Einrichtungsassistent (Beta 7)

Demo oder Apple wählen, bei Apple anmelden, gegebenenfalls 2FA eingeben und anschließend gewünschte Geräte auswählen. Bei der Ersteinrichtung sind die verfügbaren Geräte vorausgewählt, einschließlich freigegebener Familiengeräte, soweit Apple sie meldet. Das Standardintervall beträgt 30 Sekunden; es lässt sich später unter Konfigurieren ändern. Namen sind optional auf einer gemeinsamen Seite editierbar. Bei erneuter Anmeldung bleibt die bisherige Auswahl erhalten, wenn alle ausgewählten Geräte verfügbar sind. Der Hauptzweig verwendet weiterhin die bisherigen Apple-Bibliotheken; eine automatische AirTag-Erkennung ist nicht implementiert.

Bereits eingerichtete Abfrageintervalle bleiben erhalten. Unter Konfigurieren kann das Intervall auf 30–1800 Sekunden eingestellt werden. Apple kann häufige Anfragen begrenzen; bei Fehlern ein längeres Intervall wählen. Eine Abfrage garantiert keinen neuen Standort.

## Dashboard r8

Kompakte Oberfläche nach der Designvorlage, durchgehende Geräteleiste, große OpenStreetMap-Karte, Akkuanzeige, Standortdetails, Hilfe und Link zu den Integrationseinstellungen. Das Theme folgt Home Assistant. Die Standortdetails zeigen Koordinaten statt unbestätigter Adressen. Nach dem Update Home Assistant neu starten und Browser neu laden. Die Kopfzeile zeigt r8. Apple-Anmeldung und Standortanbieter bleiben in dieser Beta unverändert.

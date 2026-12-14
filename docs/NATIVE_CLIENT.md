# Native Apple client – Entwicklungsanforderungen

## Abhängigkeitspolitik
- Keine Übernahme oder Einbindung des Quellcodes fremder Apple-Clients, kein Fork einer fremden Integration.
- Keine zusätzlichen Apple-Client-Pakete und keine zusätzlichen Frontend-Bibliotheken.
- Home Assistant und seine nativen APIs sind die Zielplattform. Python-Standardbibliothek und vom System bereitgestellte, geprüfte kryptografische Implementierungen statt selbst erfundener Kryptografie. OpenStreetMap liefert ausschließlich Kartenkacheln.
- Kein vorgetäuschter Apple-Endpunkt und keine vorgetäuschte erfolgreiche Anmeldung.

## Schichten
1. Authentifizierung: eigener Client, nur verifizierte Apple-Endpunkte und TLS-Prüfung, nachvollziehbare Anmeldezustände, 2FA ausschließlich vom Benutzer, Schutz gegen wiederholte fehlgeschlagene Anmeldeversuche.
2. Sitzung: Apple-Adresse, Passwort, Codes und Sitzung ausschließlich im Arbeitsspeicher. Keine Passwortfelder in Konfiguration, Logs, Diagnoseexport, Browser oder Backups. Keine Cookies auf Festplatte. Eine erneute Anmeldung nach vollständigem Neustart ist erforderlich. RAM ist nicht gegen privilegierte Zugriffe, Swap oder Speicherabbilder geschützt.
3. Geräte: ausschließlich eigene bzw. ausdrücklich autorisierte Geräte, stabile IDs, Quellenzeit, Genauigkeit, Fehler und veraltete Daten.
4. Zubehör: nur kompatible und autorisierte Geräte. Keine Umgehung von Anti-Stalking- oder Schutzfunktionen. Direkte AirTag-Unterstützung bleibt eine gesonderte, unbestätigte Entwicklungsaufgabe.
5. Oberfläche: native HA-Entitäten, bestehendes eigenes OpenStreetMap-Panel, nachvollziehbare Zustände, keine irreführenden Demo-Daten im echten Betrieb.

## Freigabekriterien
- Protokoll und verwendete Apple-Endpunkte sind unabhängig nachvollziehbar und getestet.
- Anmeldung, 2FA, falsche Zugangsdaten, Sitzungslaufzeit und erneute Authentifizierung auf eigenem Testaccount geprüft.
- Prüfen, dass weder E-Mail noch Passwort, Bestätigungscodes oder Sitzungstoken im aktiven Konfigurationseintrag, Logs oder Dateisystem abgelegt werden. Eine Migration bestehender Beta-Konfigurationen ist separat zu entwickeln.
- HA-Installation, Neustart, Kartenladen, Gerätestatus, unterstützte Klingelfunktion und Entladen im Testsystem prüfen.
- Fehler werden klar angezeigt. Nicht unterstützte Funktionen sind deaktiviert.
- Erst nach diesen Tests Beta-Release aus dem nativen Zweig erwägen.

## Offene technische Voraussetzung
Apple bietet öffentlich das Find My Network Accessory Program zur Integration von Zubehör an, aber keine allgemeine dokumentierte API für den oben beschriebenen Apple-Account-Abruf. Siehe https://developer.apple.com/find-my/. Der experimentelle Web-Client implementiert den öffentlich beschriebenen Ablauf für Geräte (SRP, 2FA, accountLogin, Find-Me-Geräte). Er enthält keine eigene Find-My-Netzwerk-Berichtsanbindung für AirTags. Der Web-Client ist nicht mit einem echten Account validiert, nicht kryptografisch auditiert und unterstützt keine weiteren Anmeldeverfahren. Die Entwicklung darf daher nicht als funktionierende stabile Apple-Integration ausgegeben werden. Vor Freigabe müssen insbesondere die Apple-spezifischen SRP-Beweisformate, Fehlerantworten und aktuellen Anforderungen an die Web-Anmeldung geprüft werden.

## Zwischenstand dev3

Lokale Entschlüsselung autorisierter verschlüsselter AirTag-Berichte und manueller Import sind implementiert. Automatisches Beschaffen der passenden Schlüssel und automatische Apple-Netzwerkabfrage bleiben offen. Siehe AIRTAG_REPORTS.md. Keine Live-Freigabe.

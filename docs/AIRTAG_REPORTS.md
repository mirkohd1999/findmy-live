# AirTag-Berichtimport – experimentell

Dieser Entwicklungsstand entschlüsselt bereits vorhandene, autorisiert erhaltene Berichte lokal. Er lädt keine Berichte von Apple und exportiert keine Geräteschlüssel aus iCloud. Das direkte weltweite AirTag-Tracking ist damit nicht fertig.

## Format

Das FindMy-Live-Importformat ist JSON: ein Objekt mit einer Liste `reports` (1 bis 32 Einträge). Jeder Eintrag enthält `private_key` (Base64 des passenden 28 Byte langen privaten Berichtsschlüssels) und `payload` (Base64 eines verschlüsselten 88- oder 89-Byte-Berichts). Der Schlüssel muss zu genau diesem Bericht gehören. Kein Apple-Passwort, keine Account-Sitzung, keine Seriennummer und kein Bluetooth-MAC-Import.

Eine solche Datei setzt voraus, dass der Benutzer bereits rechtmäßig über Bericht und passende Schlüssel verfügt. FindMy Live stellt noch kein Exportwerkzeug bereit. Ein normaler iCloud-Login oder eine AirTag-Seriennummer reicht dafür nicht.

## Einrichtung

1. Separates Testsystem verwenden.
2. Nach Apple-Einrichtung: Einstellungen → Geräte & Dienste → FindMy Live → Konfigurieren → AirTag-Bericht importieren (manuell). + für neuen AirTag auswählen.
3. Gerätenamen eingeben, JSON einfügen, Berechtigung bestätigen.
4. FindMy Live öffnen. Es wird der neueste entschlüsselte Standort mit ursprünglichem Zeitstempel angezeigt.
5. Über dieselbe Option den vorhandenen AirTag auswählen und einen neueren Bericht importieren. Nach einem vollständigen Neustart erneut importieren.

Der Import akzeptiert nur passende authentifizierte AES-GCM-Nutzdaten, keine ungültigen Koordinaten und keine weit in der Zukunft liegenden Zeitstempel. Ein entschlüsselbarer Bericht ist kein Beweis der Herkunft von Apple; der äußere Zeitstempel ist nicht durch den GCM-Tag geschützt. Ein synthetischer Testbericht ist kein echter AirTag-Standort.

## Datenschutz

Schlüssel und verschlüsselte Berichte werden nicht im Konfigurationseintrag oder den Optionen gespeichert. Der entschlüsselte Standort bleibt im RAM des laufenden Providers, kann jedoch durch die normale Home-Assistant-Entitätshistorie gespeichert werden. Name und zufällige Geräte-ID werden in der Konfiguration gespeichert. Der Import wird nur vom Administrator über die Integrationseinstellungen verwendet. RAM bietet keinen absoluten Schutz gegen Speicherabbilder, Swap oder privilegierte Zugriffe.

## Technische Quellen

- Apple Platform Security: https://support.apple.com/guide/security/find-my-security-sec6cbc80fd0/web
- Heinrich et al., Who Can Find My Devices?, PoPETs 2021, Abb. 2 (Berichtsformat).
- Die eigene Implementierung verwendet geprüfte ECDH- und AES-GCM-Funktionen des in HA vorhandenen cryptography-Pakets; keine FindMy.py- oder pyicloud-Abhängigkeit.

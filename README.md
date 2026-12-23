# Betriebsprüfung

Prüft alle 10 Minuten von außen, ob die Website erreichbar ist: Startseite, Terminübersicht und Anmeldeseite. Ein Zeitgeber von außen startet die Läufe, der eigene Zeitplan von GitHub ist nur Reserve und kann sich verspäten.

- **Geprüft:** Status und Antwortzeit je Seite, Resttage des TLS-Zertifikats. Nur einfache GET-Abrufe mit einer Wiederholung nach 30 Sekunden.
- **Ziele:** `ziele.json`
- **Alarm:** Seite antwortet nicht mit 200 oder das Zertifikat gilt weniger als 7 Tage. Dann entsteht ein Issue „Betrieb: …“, das bei Entwarnung geschlossen wird.
- **Warnung:** Antwort über 5 Sekunden oder Zertifikat unter 21 Tagen.
- **Protokoll:** `protokoll/stand.json` (letzter abgelegter Stand) und `protokoll/verlauf.jsonl` (höchstens 1.000 Zeilen). Abgelegt wird bei jedem Wechsel, sonst etwa stündlich. Zeiten in UTC.

Dieses Repository ist öffentlich. Keine Zugangsdaten, keine Personendaten, keine Testseiten eintragen.

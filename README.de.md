# ABB Egon — Home Assistant Integration

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://github.com/VladinoUs/abb_egon)
[![GitHub release](https://img.shields.io/github/v/release/VladinoUs/abb_egon?label=version&color=blue)](https://github.com/VladinoUs/abb_egon/releases/latest)
![License](https://img.shields.io/badge/license-MIT-green)

Eine benutzerdefinierte Home Assistant Integration für das intelligente Elektroinstallationssystem **ABB Egon**. Die Integration kommuniziert direkt mit der lokalen HTTP/XML-API des ABB-Egon-Kommunikationsmoduls, ohne Cloud-Dienste oder Drittanbieter.

---

## Übersicht

Diese Integration ermöglicht es, ABB Egon über ein lokales Netzwerk oder über externen Zugriff mit Home Assistant zu verbinden, wenn das Gerät per Portweiterleitung erreichbar ist. Die Konfiguration erfolgt über den nativen Home-Assistant-Config-Flow, sodass keine Änderungen an `configuration.yaml` erforderlich sind.

### Hauptfunktionen

- Lokale HTTP/XML-API-Kommunikation ohne Cloud.
- Konfiguration über die Home-Assistant-Oberfläche.
- Automatische Anmeldung und Sitzungserneuerung.
- Einstellbares Abrufintervall über den Options-Flow.
- Automatische Erkennung verfügbarer Geräteelemente.
- Unterstützung mehrerer Entitätstypen.
- Mehrsprachige Benutzeroberfläche.

---

## Neuerungen in Version 0.1.4

Diese Version optimiert die Zustandsabfragen und die Sitzungserneuerung des ABB-Ego-n-Kommunikationsmoduls.

- **Automatische WEB-Gruppenauswahl:** Bei ausgewählten Entitäten verwendet die Integration die kleinste Gruppe, die alle benötigten zustandsbehafteten Elemente enthält. Die Gruppenzugehörigkeit stammt aus der ABB-Konfiguration und wird nicht aus Zustandsantworten abgeleitet.
- **Vollständige Abfrage:** Werden alle Entitäten verwendet (kein Kontrollkästchen ausgewählt), gibt es keine gemeinsame Gruppe oder fehlt eine Gruppenzugehörigkeit, verwendet die Integration `group=0`. Bei unvollständigen oder ungültigen Antworten sind weitere Gruppenabfragen als Ausweichlösung möglich.
- **Deaktivierte WEB-Gruppen:** Auch eine Gruppe mit `enabled="no"` kann verwendet werden, sofern das Kommunikationsmodul deren Abfrage erlaubt.
- **Sitzungserneuerung:** `No authorization.` wird auch bei HTTP 200 erkannt. Leseabfragen werden nach der Sitzungserneuerung höchstens einmal wiederholt; Steuerbefehle werden nicht automatisch erneut gesendet.
- **42 automatisierte Tests:** Sie decken nun auch Gruppenauswahl, alternative Abfragen und Sitzungserneuerung ab.

An realer ABB-Ego-n-Hardware wurden Gruppen mit 50, 13 und 2 Elementen, Elemente ohne Gruppenzugehörigkeit sowie die automatische Wiederherstellung nach einer Netzwerktrennung des Test-Home-Assistant ohne Neustart überprüft. Die durchschnittlichen regulären Abfragezeiten betrugen etwa 5,6 s, 1,6 s und 0,6 s (rund 71 % bzw. 89 % kürzer als die vollständige Abfrage). Die Ergebnisse hängen vom Modul, der Konfiguration und paralleler Kommunikation ab.

Die bisherige Steuerungslogik bleibt erhalten. Bei gleichzeitigen Abfragen und Steuerbefehlen können weiterhin Verzögerungen auftreten; bei sehr schnellem Umschalten kann die Bestätigung vorübergehend auf einem vorherigen Zustand beruhen. ACT-Taster haben keinen dauerhaften Zustand; ihr Wert `???` ist für sich genommen kein Fehler.

### Aktualisierung von einer früheren Version

Vor der Aktualisierung empfehlen wir ein Backup von Home Assistant. Installiere die neue Version über HACS und starte Home Assistant anschließend neu. Bei einer manuellen Installation ersetze die Integrationsdateien durch die Dateien aus Release 0.1.4 und starte Home Assistant neu. Die bestehende Integration muss nicht entfernt und erneut hinzugefügt werden.

Das globale Abrufintervall und die Entitätsauswahl bleiben unverändert. Individuelle Abrufintervalle pro Entität sind in dieser Version noch nicht enthalten.

---

## Neuerungen in Version 0.1.3

Diese Version konzentriert sich auf die Zuverlässigkeit der Kommunikation und die korrekte Verarbeitung von Gerätezuständen.

- **Automatische Wiederherstellung der Kommunikation:** Nach einem Netzwerkausfall, einer Unterbrechung der Stromversorgung des Kommunikationsmoduls oder dem Verlust einer gültigen Sitzung versucht die Integration, die Sitzung zu erneuern und die Zustandsabfragen ohne manuellen Neustart von Home Assistant fortzusetzen.
- **Sicherere Wiederholungsversuche:** Bei einer ungültigen Sitzung oder fehlenden erwarteten Zuständen werden Zustandsabfragen nach der Sitzungserneuerung nur begrenzt wiederholt. Steuerbefehle werden nicht automatisch erneut gesendet, um eine doppelte Ausführung zu vermeiden.
- **Numerische Sensoren:** Ungültige Werte (z. B. `???`) von Temperatur- und Beleuchtungsstärkesensoren werden als unbekannt (`unknown`) behandelt, statt einen Programmfehler auszulösen. Gültige Zahlenwerte einschließlich Null und negativer Temperaturen bleiben erhalten.
- **Schalter und dimmbare Leuchten:** Unbekannte Zustände werden nicht mehr fälschlicherweise als ausgeschaltet angezeigt. Sobald gültige Werte empfangen werden, aktualisieren sich die Zustände automatisch.
- **Automatisierte Tests:** 28 Tests decken die Wiederherstellung der Kommunikation, Sensorwerte sowie Schalter- und Dimmerzustände ab. GitHub Actions führt bei Pushes und Pull Requests die Tests und Python-Syntaxprüfungen zusätzlich zu den HACS- und Hassfest-Prüfungen aus.

Die Wiederherstellung der Kommunikation wurde an einem realen ABB-Ego-n-System nach dem Trennen des Ethernet-Kabels und der Unterbrechung der Stromversorgung getestet. Auch die Verarbeitung ungültiger Temperaturwerte und unbekannter Dimmerzustände wurde im realen Betrieb überprüft. Unbekannte Schalterzustände wurden durch automatisierte Tests geprüft.

> **Hinweis:** Der Wert `???` in einer ABB-Antwort bedeutet nicht zwangsläufig einen Sitzungsverlust. Er kann auf vorübergehend nicht verfügbare Daten, ein Problem in der ABB-Installation oder ein Element ohne dauerhaften Zustand hinweisen. Die Integration kann weder Hardwarefehler beheben noch die physikalische Richtigkeit eines gültigen Zahlenwerts überprüfen.


---

## Über ABB Ego-n

Das intelligente Haus-Elektroinstallationssystem **ABB Ego-n** wurde im Jahr 2007 auf den Markt gebracht und von ABB als erschwingliche Lösung für Neubauten und Renovierungen vorgestellt.

Die Entwicklung und der Vertrieb des Systems wurden im Jahr **2017** eingestellt. Laut IQinstalace übernahm dieses Unternehmen anschließend Service, technischen Support und die Ersatzteilversorgung für das System.

Ersatzteile, Service und technischer Support sind hier zu finden:
- [iqinstalace.cz/elektroinstalace](http://iqinstalace.cz/elektroinstalace/)
- [viktorstrouhal@seznam.cz](mailto:viktorstrouhal@seznam.cz)

---

## Unterstützte Plattformen

Die Integration unterstützt derzeit diese Entitäten:

- `sensor`
- `switch`
- `light`
- `cover`
- `number`
- `button`

Die genaue Anzahl der erstellten Entitäten hängt von der Konfiguration und den verfügbaren Elementen in einer bestimmten ABB-Egon-Installation ab.

---

## Installation über HACS

Wenn du HACS verwendest, kannst du die Integration als benutzerdefiniertes Repository hinzufügen:

1. Öffne **HACS**.
2. Gehe zu **Integrationen**.
3. Öffne das Drei-Punkte-Menü und wähle **Custom repositories**.
4. Füge die Repository-URL hinzu:
   `https://github.com/VladinoUs/abb_egon`
5. Wähle als Repository-Typ **Integration**.
6. Installiere die Integration.
7. Starte Home Assistant neu.

---

## Manuelle Installation

Wenn du HACS nicht verwendest, kopiere den Integrationsordner manuell:

1. Lade dieses Repository von GitHub herunter.
2. Kopiere den Ordner:

```text
custom_components/abb_egon
```

in deinen Home-Assistant-Ordner:

```text
/config/custom_components/abb_egon
```

3. Starte Home Assistant neu.

---

## Konfiguration

Nach dem Neustart von Home Assistant:

1. Öffne **Einstellungen** → **Geräte & Dienste**.
2. Klicke auf **Integration hinzufügen**.
3. Suche nach **ABB Egon**.
4. Gib die Zugangsdaten des ABB-Egon-Moduls ein.

### Lokaler Zugriff im Netzwerk

```text
Host: 192.168.1.XXX
Port: 80
```

Verwende die lokale IP-Adresse des ABB-Egon-Kommunikationsmoduls in deinem Heimnetzwerk.

### Externer Zugriff über Portweiterleitung

Wenn du ABB Egon von außen über Router und NAT/Port-Mapping erreichst, gib die öffentliche IP-Adresse oder den Hostnamen und den im Router konfigurierten externen Port ein:

```text
Host: deine-oeffentliche-ip-oder-domain.de
Port: 8888
```

### Standard-Anmeldedaten

Falls du sie im ABB-Egon-System nicht geändert hast, verwendet die Integration standardmäßig diese Werte:

```text
Benutzername: ABB
Passwort: egon
```

---

## Einstellungen

Die Integration unterstützt Benutzereinstellungen über den Options-Flow.

Folgende Einstellungen können angepasst werden:

- Abrufintervall (`scan_interval`),
- Entitätsauswahl (`selected_elements`).

Nach dem Ändern der Einstellungen wird die Integration automatisch neu geladen, damit die neuen Werte ohne manuellen Neustart von Home Assistant wirksam werden.

### Abrufintervall

Das Abrufintervall bestimmt, wie häufig Home Assistant die aktuellen Zustände vom ABB-Ego-n-Kommunikationsmodul abruft.

Ein kürzeres Intervall ermöglicht schnellere Zustandsaktualisierungen, kann jedoch die Anzahl der Kommunikationsanfragen und die Belastung des Kommunikationsmoduls erhöhen.

### Entitätsauswahl

- Wenn keine Entitäten ausgewählt sind, verwendet und aktualisiert die Integration alle verfügbaren Entitäten.
- Wenn eine oder mehrere Entitäten ausgewählt sind, werden in Home Assistant nur die ausgewählten Entitäten verwendet und aktualisiert.
- Wenn die gesamte Auswahl aufgehoben wird, stehen wieder alle verfügbaren Entitäten zur Verfügung.

### Empfohlene Konfiguration des ABB-Ego-n-Kommunikationsmoduls

Für eine effizientere Kommunikation empfehlen wir folgende Konfiguration:

1. Öffne die ABB-Ego-n-Konfigurationssoftware.
2. Wechsle zum Reiter WEB.
3. Erstelle eine separate Gruppe, zum Beispiel `HomeAssistant`.
4. Weise dieser Gruppe alle Elemente zu, die du in Home Assistant verwenden möchtest.
5. Schreibe die Konfiguration in den Speicher des Kommunikationsmoduls.
6. Wähle die gewünschten Entitäten in den Einstellungen der Home-Assistant-Integration aus.

Eine separate WEB-Gruppe ist optional. Seit Version 0.1.4 ermittelt die Integration anhand der ABB-Konfiguration automatisch die kleinste gemeinsame Gruppe. Gibt es keine gemeinsame Gruppe oder keine Gruppenzugehörigkeit, verwendet sie die vollständige Abfrage `group=0`. Fehlen benötigte Zustände, können weitere Abfragen als Ausweichlösung erfolgen.

Eine gemeinsame Gruppe mit möglichst wenigen überflüssigen Elementen kann die Abfragezeit deutlich verkürzen. Die Gruppe muss in der WEB-Konfiguration nicht aktiviert sein, sofern das Modul deren Abfrage erlaubt. Nicht ausgewählte Elemente werden aus den Antworten herausgefiltert; zustandslose ACT-Taster müssen nicht zur gemeinsamen Zustandsabfragegruppe gehören. Lade die Integration nach Änderungen der WEB-Konfiguration neu, damit sie die aktuelle Gruppenzugehörigkeit übernimmt.

> **Achtung:** Bei der Auswahl bestimmter Entitäten werden nicht ausgewählte Entitäten aus der Home-Assistant-Entitätsregistrierung entfernt. Beim erneuten Hinzufügen können ihre individuellen Einstellungen verloren gehen.

---

## Sicherheit

> ⚠️ **Wichtig:** Wenn ABB Egon direkt über HTTP im öffentlichen Internet erreichbar ist, ist die Kommunikation nicht verschlüsselt. Anmeldedaten und Datenverkehr können abgefangen werden.

Empfohlene Maßnahmen:
- ein **VPN** verwenden,
- den Zugriff durch **Firewall-Regeln** einschränken,
- nur ausgewählte IP-Adressen zulassen,
- das Gerät nicht ohne zusätzlichen Schutz direkt ins Internet exponieren.

---

## Über das Projekt

Dieses Projekt ist eine Community-Integration für ABB-Egon-Nutzer, die ihre Geräte über Home Assistant steuern und überwachen möchten. Es verwendet nur lokale Kommunikation und benötigt weder Cloud-Dienste noch externe Konten.

---

## Wichtige Hinweise

- Dies ist kein offizielles ABB-Produkt.
- Das Projekt wird nicht offiziell von ABB unterstützt.
- Nutzung auf eigene Gefahr.
- Die Funktionalität kann von der jeweiligen Version des Kommunikationsmoduls oder von der konkreten ABB-Egon-Installation abhängen.

---

## Projekt unterstützen

Dieses Projekt ist kostenlos und Open Source. Wenn es dir Zeit gespart oder dein Smart Home verbessert hat, kannst du die weitere Entwicklung mit einer kleinen Spende unterstützen:

☕ **Einen Kaffee über Revolut spendieren:**  
[https://revolut.me/sdaddy](https://revolut.me/sdaddy)

![Revolut QR](https://raw.githubusercontent.com/VladinoUs/abb_egon/main/revolut_qr.png)

---

## Lizenz

Dieses Projekt steht unter der **MIT**-Lizenz.

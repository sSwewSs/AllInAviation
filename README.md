# All In Aviation

**All In Aviation** bündelt Werkzeuge für die digitale Verwaltung des Flugbetriebs. Das Repository enthält eine lokale Flugbuch-Anwendung für den Desktop und eine eigenständige Website mit interaktiver Flugbuch-Demo.

## Bestandteile

### Digitales Flugbuch (`main.py`)

Die Python-Desktop-Anwendung unterstützt die Verwaltung von:

- Flügen mit Datum, Luftfahrzeug, Pilot, Flugplätzen, Zeiten und Landungen
- Piloten und deren Lizenzen
- Luftfahrzeugen und Kennzeichen
- Flugbuch-Einträgen mit Übersicht, Sortierung und Filtern
- CSV-Export des Flugbuchs

Die Einträge werden lokal in `flugbuch_v2.json` neben dem Programm gespeichert. Beim Speichern wird eine Sicherungskopie (`flugbuch_v2.json.bak`) angelegt. Es werden keine zusätzlichen Python-Pakete benötigt.

### Website und Demo (`index.html`)

Die statische Website stellt das Projekt, seine Module und Lizenzmodelle vor. Sie enthält eine interaktive Demo des digitalen Flugbuchs. Zum Laden der verwendeten Schriftarten und Tailwind-CSS-Ressourcen ist eine Internetverbindung erforderlich.

## Voraussetzungen

- Python 3
- Tkinter für die Desktop-Anwendung (bei manchen Linux-Distributionen separat als `python3-tk` zu installieren)
- Ein aktueller Webbrowser für die Website

## Starten

### Desktop-Anwendung

Im Repository-Verzeichnis ausführen:

```bash
python main.py
```

Falls `python` nicht auf Python 3 verweist, unter Linux/macOS `python3 main.py` oder unter Windows `py main.py` verwenden.

### Website lokal anzeigen

Im Repository-Verzeichnis einen lokalen Webserver starten:

```bash
python -m http.server 8000
```

Dann im Browser <http://localhost:8000> öffnen. Die Website liegt in `index.html`.

## Projektstruktur

```text
.
├── index.html             # Projektwebsite mit interaktiver Demo
├── main.py                # Python-Desktop-Anwendung
├── flugbuch_v2.json       # Lokale Flugbuch-Daten
└── flugbuch_v2.json.bak   # Sicherungskopie der Daten
```

Die Dateien `flugbuch_v2.json` und `flugbuch_v2.json.bak` enthalten lokale Beispieldaten und können von der Anwendung beim Speichern aktualisiert werden. Vor Änderungen oder beim Wechsel auf ein anderes Gerät sollten sie gesichert werden.

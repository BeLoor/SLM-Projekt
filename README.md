# SLM-Projekt
RAG-System basierend auf einem (Small) Language Model, ursprünglich entwickelt um Fragen zum Newcomer-Musikwettbewerb „Local Heroes“ zu beantwortet. 
  
Die Datenbasis auf der getestet wurde sind gescannte Zeitungsartikel. Sie wurden mittels OCR zu md-Dateien umgewandelt. Über eine auomatische Pipeline können neue Quellen hinzugefügt werden.

## Data
Hier können im lokalen Repo Testdaten und später auch die richtigen Daten abgelegt werden. Der Inhalt dieser Ordner wird durch .gitignore immer ausgeschlossen, damit Datenschutz und Uhrheberecht gewahrt werden können.

## Docs
Ablageort für allgemeine Planung und die ADR

## Experiments
Hier werden die unterschiedliche Optionen für einzelne Bestandteile , bevor sie in einem ADR als gewählte Option bestätigt werden

## Einrichtung
Die Host-Plattform ist in [ADR 003](docs/decisions/003-wahl-der-host-plattform.md) festgelegt: Docker Engine und NVIDIA Container Toolkit in Ubuntu unter WSL2 (oder auf einem Linux-Server). Nach dem Klonen im WSL-Dateisystem:

```bash
bash scripts/setup-host.sh                # Einrichtung, fragt nach dem sudo-Passwort
bash scripts/check-host.sh umgebung.txt   # Prüfung und Versionen für das Testprotokoll
```

`setup-host.sh` darf mehrfach laufen. Fehlt in WSL noch systemd, trägt das Skript es ein und bricht ab. Dann in PowerShell `wsl --shutdown` ausführen, Ubuntu neu öffnen und das Skript erneut starten. Eine bestimmte Version des NVIDIA Container Toolkit lässt sich so festlegen: `NVIDIA_CONTAINER_TOOLKIT_VERSION=1.20.1-1 bash scripts/setup-host.sh`.

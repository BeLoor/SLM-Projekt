# SLM-Projekt

RAG-System auf Basis eines (Small) Language Model, das lokal Fragen zum Newcomer-Musikwettbewerb „Local Heroes“ beantworten soll. Datengrundlage sind gescannte Zeitungsartikel, die per Texterkennung (OCR) in Markdown-Dateien umgewandelt werden.

## Stand (23.12.2026)

| Baustein | Entscheidung | Stand |
| --- | --- | --- |
| RAG statt Fine-Tuning | [ADR 001](docs/decisions/001-rag-statt-fine-tuning.md) | entschieden |
| Texterkennung | [ADR 002](docs/decisions/002-wahl-des-texterkennungsverfahrens.md) | noch offen, Verfahren werden auf Testseiten verglichen |
| Host: Docker Engine in WSL2 oder Linux | [ADR 003](docs/decisions/003-wahl-der-host-plattform.md) | Einrichtungsskript vorhanden |
| Basismodell: Gemma 4 12B | [ADR 004](docs/decisions/004-wahl-des-basismodells.md) | Vergleichstest abgeschlossen |
| RAG-Plattform: Open WebUI | [ADR 005](docs/decisions/005-open-webui-als-rag-plattform.md) | Compose-Datei vorhanden |

Noch nicht gebaut: das Skript, das die Markdown-Dateien in Open WebUI einliest, das Anlegen von Wissensdatenbank und Workspace-Modell per Skript und die Auswertung des Fragenkatalogs gegen Open WebUI.

## Einrichtung

Voraussetzung ist eine NVIDIA-GPU (entwickelt auf einer RTX 4080 SUPER) und Ubuntu unter WSL2 oder ein Linux-Server. Alle Befehle aus dem Repository-Ordner, unter WSL2 im WSL-Dateisystem.

### 1. Host einrichten

```bash
bash scripts/setup-host.sh                # Einrichtung, fragt nach dem sudo-Passwort
bash scripts/check-host.sh umgebung.txt   # Prüfung und Versionen für das Testprotokoll
```

`setup-host.sh` darf mehrfach laufen. Fehlt in WSL noch systemd, trägt das Skript es ein und bricht ab. Dann in PowerShell `wsl --shutdown` ausführen, Ubuntu neu öffnen und das Skript erneut starten. Eine bestimmte Version des NVIDIA Container Toolkit lässt sich so festlegen: `NVIDIA_CONTAINER_TOOLKIT_VERSION=1.20.1-1 bash scripts/setup-host.sh`.

### 2. Ollama und Open WebUI starten

```bash
cp .env.example .env     # Schlüssel, Admin-E-Mail und Passwort eintragen
docker compose up -d
docker compose exec ollama ollama pull gemma4:12b-it-q4_K_M
docker compose exec ollama ollama pull bge-m3   # Embedding-Modell (Kandidat)
```

Open WebUI ist danach unter http://localhost:3000 erreichbar, nur vom eigenen Rechner.

### 3. Texterkennung ausführen

Die PDF-Dateien nach `data/raw/` legen. Verarbeitet werden nur die Dateien und Seiten aus [`experiments/ocr/testseiten.csv`](experiments/ocr/testseiten.csv) (leere Spalte `seite`: ganzes PDF).

```bash
docker compose build ocr
docker compose run --rm ocr tesseract_docling
```

Die Ergebnisse liegen je Seite als Markdown-Datei in `data/interim/ocr/tesseract_docling/`. Weitere Verfahren: `tesseract`, `docling`, `easyOCR`.

## Aufbau

| Ordner | Inhalt |
| --- | --- |
| `data/` | lokale Daten (PDFs, OCR-Ergebnisse, Testausgaben) |
| `deploy/` | Dockerfile für die Texterkennung |
| `docs/` | [Entscheidungen (ADR)](docs/decisions/README.md) und Planung |
| `eval/` | Fragenkatalog |
| `experiments/` | Versuche, die vor einer Entscheidung Optionen vergleichen, z. B. der [Vergleichstest der Basismodelle](experiments/basemodel/README.md) |
| `scripts/` | Einrichtung und Prüfung des Hosts |
| `src/` | Quellcode, bisher die OCR-Verfahren |

## Daten

Die Zeitungsartikel sind urheberrechtlich geschützt und enthalten personenbezogene Daten. Sie gehören nicht ins Repository. Der Inhalt von `data/` wird deshalb durch `.gitignore` ausgeschlossen.

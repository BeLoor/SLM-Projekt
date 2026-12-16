Baue die Automatisierung für den Vergleichstest der Basismodelle aus ADR 004 (docs/decisions/004-wahl-des-basismodells.md, Abschnitt „Vorgehen beim Vergleichstest“). Lies das ADR und ADR 003 vorher. Repo liegt in WSL2 (Ubuntu 22.04, Python 3.10, PyYAML vorhanden), Docker Engine mit NVIDIA-GPU läuft. Keine neuen Python-Abhängigkeiten, nur Standardbibliothek + PyYAML. Nicht committen.

## Ziel
Ein Skript, das pro Aufruf **ein** Modell testet: alle Fragen aus eval/questions.jsonl mit dem OCR-Text der Quellseiten als Kontext an das Modell schicken, Antworten und Messwerte einsammeln. **Keine Bewertung** der Antworten – die passiert später getrennt.

## Dateien (alle in experiments/basemodel/)
- run_modelltest.py – Start aus dem Repo-Root: python3 -m experiments.basemodel.run_modelltest <modell-key> [--limit N] (--limit nur für einen schnellen Probelauf mit den ersten N Fragen).
- modelle.yaml – gemeinsame Einstellungen + die fünf Modelle (Key → Ollama-Name, erwartete Quantisierung, ob think: false gesetzt werden darf). Gemeinsam: temperature: 0, fester seed, num_ctx: 16384, Quantisierung Q4_K_M, Ollama-URL http://localhost:11434, OCR-Ordner data/interim/ocr/tesseract_docling, Ausgabeordner data/modeltests_output. Keine dieser Werte im Python-Code.
- prompt.md – Prompt-Vorlage (Text unten), Platzhalter {kontext} und {frage}.
- compose.yaml – Ollama-Container (ollama/ollama mit fester Versionsnummer, nicht latest), GPU-Zugriff, benanntes Volume für die Modelle, Port 11434. Liegt bewusst hier, nicht im Root – die Laufzeitumgebung bekommt noch ein eigenes ADR.

## Modelle
Qwen3.5 9B, Qwen3.5 4B, Gemma 4 12B, Ministral 3 14B (Instruct), EuroLLM-9B (Instruct). Schlage die genauen Ollama-Namen in der Ollama-Bibliothek nach, jeweils in Q4_K_M. Gibt es dort keins (vermutlich EuroLLM, evtl. Ministral), nimm das GGUF von Hugging Face als hf.co/<repo>:Q4_K_M (Quellen siehe ADR 004, [9]–[11]). Schreib die Quelle als Kommentar zu jedem Eintrag in die YAML. Ollama meldet einen Fehler, wenn think bei einem Modell ohne Thinking-Unterstützung gesetzt wird – deshalb pro Modell steuerbar.

## Änderung an eval/questions.jsonl
Ersetze bei diesen vier Fragen "quelle": "nicht im Korpus" durch eine thematisch nahe, aber unpassende Seite (sonst nichts ändern):
q061 → LH2007_002 S.5, q063 → LH2019_001 S.4, q064 → LH2003_001 S.3, q066 → LH2001_001 S.1.

## Ablauf je Lauf
1. **Vorab prüfen, bevor ein Modell geladen wird:** Ollama erreichbar; für jede Quellseite existiert eine OCR-Datei. Zuordnung: quelle ist ;-getrennt, Format LH<Jahr>_<Nr> S.<Seite>; Datei = <OCR-Ordner>/LH<Jahr><8 Ziffern>_<Nr>-[Kk]opie_S<Seite>.md (eindeutig per Glob, Groß-/Kleinschreibung bei „Kopie“ variiert). Fehlt etwas → Abbruch mit Liste aller fehlenden Seiten.
2. Modell fehlt in Ollama (/api/tags) → per /api/pull laden. Danach über /api/show die tatsächliche Quantisierung lesen; weicht sie von der YAML ab → Abbruch.
3. Je Frage /api/chat (stream: false, Optionen aus YAML). Kontext = alle Quellseiten hintereinander, jede mit Überschrift [LH2000_001 S.3].
4. Nach jeder Frage /api/ps: size und size_vram des Modells festhalten; size_vram < size heißt, Teile liegen im RAM (Auslagerung auf CPU) – markieren.
5. Am Ende Modell entladen (keep_alive: 0).

## Ausgabe
Eine Datei pro Lauf: data/modeltests_output/<modell-key>_<YYYY-MM-DD_HH-MM>.json.
- **Kopf:** Modell-Key, Ollama-Name, Digest, Quantisierung, alle Einstellungen, Prompt-Vorlage im Wortlaut, Ollama-Version, OCR-Ordner, Startzeit, Dauer, Mittelwert Token/s, maximaler VRAM, ob irgendwo ausgelagert wurde.
- **Je Frage:** id, kategorie, schwierigkeit, frage, soll_antwort, quelle, antwort, prompt_tokens (prompt_eval_count), antwort_tokens (eval_count), token_pro_s (eval_count / eval_duration), dauer_s, size_vram, ausgelagert.
- Warnung in Konsole und Datei, wenn prompt_tokens nahe an num_ctx liegt (Ollama kürzt sonst stillschweigend).
- Fehler bei einer einzelnen Frage → Fehlertext in der Antwortzeile speichern und weitermachen; die Datei wird nach jeder Frage geschrieben, damit ein Abbruch nichts verliert.
- Konsole: Fortschritt je Frage (id, Token/s).

## Prompt-Vorlage (prompt.md, wörtlich)
```
Du beantwortest Fragen zum Newcomer-Musikwettbewerb „Local Heroes“. Nutze ausschließlich die Textauszüge unten. Sie stammen aus Zeitungsartikeln, die per Texterkennung digitalisiert wurden, und können Erkennungsfehler enthalten.

- Wenn die Antwort nicht in den Texten steht, sag das ausdrücklich und rate nicht.
- Wenn sich die Texte widersprechen, nenne beide Angaben.
- Nutze kein Wissen außerhalb der Texte.
- Antworte kurz und auf Deutsch.

Textauszüge:
{kontext}

Frage: {frage}
```
Die Vorlage geht als eine User-Nachricht an das Modell, ohne separaten System-Prompt.

## Fertig, wenn
- Ein kleiner Test (assert oder pytest) die Quellen-Zuordnung prüft: mehrere Quellen, Kopie/kopie, fehlende Seite.
- docker compose -f experiments/basemodel/compose.yaml up -d den Container startet und die GPU nutzt.
- Ein Probelauf --limit 3 mit dem kleinsten Modell (Qwen3.5 4B) durchläuft und eine plausible JSON-Datei erzeugt. Zeig mir deren Inhalt.
- Kurze Anleitung (Container starten, Modell testen, nächstes Modell) als experiments/basemodel/README.md.

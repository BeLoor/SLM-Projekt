# Vergleichstest der Basismodelle (ADR 004)

Schickt alle Fragen aus `eval/questions.jsonl` mit dem OCR-Text der Quellseiten als Kontext an ein Modell und sammelt Antworten und Messwerte. Bewertet wird getrennt.

| Datei | Inhalt |
|---|---|
| `modelle.yaml` | gemeinsame Einstellungen und die fünf Modelle (Ollama-Name, `think_false`) |
| `prompt.md` | Prompt-Vorlage mit `{kontext}` und `{frage}` |
| `compose.yaml` | Ollama-Container mit GPU |
| `run_modelltest.py` | der Testlauf |
| `test_quellen.py` | Test der Zuordnung Quelle → OCR-Datei |
| `bewerten.py` | manuelle, blinde Bewertung der Antworten im Terminal |
| `bewertungsschema.md` | Bewertungsschema, im Programm mit `?` |
| `auswerten.py` | Auswertung der Bewertungen, schreibt `auswertung.md` |
| `test_auswertung.py` | Test der Bewertungs- und Auswertungslogik |

Alle Befehle aus dem Repo-Root in Ubuntu (WSL2).

## 1. Container starten

```bash
docker compose -f experiments/basemodel/compose.yaml up -d
docker exec basemodel-ollama-1 nvidia-smi   # zeigt die RTX 4080 SUPER
```

Die Modelle liegen im Volume `basemodel_ollama-modelle` und bleiben beim Neustart erhalten.

## 2. Modell testen

```bash
python3 -m experiments.basemodel.run_modelltest qwen3.5-4b --limit 3   # Probelauf, erste 3 Fragen
python3 -m experiments.basemodel.run_modelltest qwen3.5-4b             # alle Fragen
```

Der Lauf prüft zuerst, ob Ollama erreichbar ist und zu jeder Quellseite eine OCR-Datei existiert. Fehlt das Modell, lädt er es herunter und bricht ab, wenn die Quantisierung nicht `Q4_K_M` ist. Am Ende wird das Modell aus dem VRAM entladen.

Ergebnis: `data/modeltests_output/<modell-key>_<YYYY-MM-DD_HH-MM>.json`, nach jeder Frage gespeichert. `ausgelagert: true` heißt, Teile des Modells lagen im RAM statt im VRAM.

Grafikspeicher wird doppelt gemessen. `size_vram` meldet Ollama selbst. Der Wert ist zu niedrig, bei Gemma 4 sogar um mehrere GB. `gpu_modell_mib` ist der Zuwachs laut `nvidia-smi` gegenüber der Grundlast vor dem Laden des Modells (`gpu_basis_mib`). Andere Programme, die während des Laufs Grafikspeicher belegen oder freigeben, verfälschen diesen Wert. Für die Messung also Programme mit GPU-Nutzung schließen. Fragen mit Fehler haben `FEHLER: …` als Antwort und ein Feld `fehler`.

## 3. Nächstes Modell

Gleicher Befehl mit dem nächsten Key aus `modelle.yaml`: `qwen3.5-9b`, `qwen3.5-4b`, `gemma4-12b`, `ministral3-14b`, `eurollm-9b`.

Ein weiteres Modell lässt sich als neuer Eintrag in `modelle.yaml` ergänzen. `think_false: true` nur bei Modellen mit Thinking (auf ollama.com unter den Fähigkeiten als „thinking“ gelistet), sonst meldet Ollama einen Fehler.

## Bewertung

Die Antworten aller fünf Modelle werden von Hand bewertet, in zwei Teilen: Teil 1 sind die Fragen mit ungerader Nummer, Teil 2 die mit gerader. Das sind je 33 Fragen mit 5 Antworten, etwa eine Stunde pro Teil. Eine Person kann beide Teile nacheinander bewerten, oder zwei Personen teilen sie unter sich auf. Welches Modell eine Antwort geschrieben hat, wird nicht angezeigt.

**1. Vorbereitung am eigenen Rechner.** Du brauchst den aktuellen Stand dieses Repos und zwei Dinge, die nicht im Repo liegen. Wer die Modelle nicht selbst getestet hat, bekommt sie von der Person, die den Test ausgeführt hat:

- die fünf aktuellen Ergebnisdateien (`<modell-key>_<datum>.json`) nach `data/modeltests_output/`
- den OCR-Ordner nach `data/interim/ocr/tesseract_docling/` (für die Anzeige der Quellseiten)

Python 3.10 mit PyYAML genügt, Netz und GPU werden nicht gebraucht.

**2. Starten** aus dem Repo-Root, mit deinem Vornamen (klein geschrieben) und dem Teil. Wer allein bewertet, führt den Befehl nacheinander mit `--teil 1` und `--teil 2` und demselben Namen aus:

```bash
python3 -m experiments.basemodel.bewerten --name anna --teil 2
```

Je Antwort eine Zeile eingeben und mit Enter bestätigen, z. B. `rn` (richtig, keine Halluzination) oder `tj 1600 Bands erfunden` (teilweise, Halluzination, Anmerkung). Mit `?` erscheint das Bewertungsschema, bitte vor der ersten Antwort einmal lesen. `q` zeigt die Quellseiten, `z` geht eine Antwort zurück, `x` beendet. Schema und Quellseiten schließt man mit `q`.

**3. Pausieren und Fortsetzen.** Jede Bewertung wird sofort gespeichert. Mit `x` (oder durch Schließen des Fensters) aufhören, mit demselben Befehl geht es bei der ersten unbewerteten Antwort weiter.

**4. Abgeben** (nur bei zwei Personen). Am Ende meldet das Programm, dass der Teil fertig ist. Dann die eigene Datei `data/modeltests_output/bewertungen/<name>.jsonl` an die auswertende Person schicken. Die legt sie bei sich in denselben Ordner.

**5. Auswerten** (auswertende Person), wenn beide Teile bewertet sind und die Bewertungsdateien in `data/modeltests_output/bewertungen/` liegen:

```bash
python3 -m experiments.basemodel.auswerten
```

Das Ergebnis steht im Terminal und in `data/modeltests_output/auswertung.md`. Fehlen noch Bewertungen, steht oben „UNVOLLSTÄNDIG“ mit den offenen Fragen.

## Test

```bash
python3 -m experiments.basemodel.test_quellen
python3 -m experiments.basemodel.test_auswertung
```

## Container stoppen

```bash
docker compose -f experiments/basemodel/compose.yaml down
```

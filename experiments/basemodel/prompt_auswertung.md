Baue das Werkzeug für die manuelle Bewertung des Basismodell-Vergleichstests aus ADR 004 (docs/decisions/004-wahl-des-basismodells.md, Abschnitt „Vorgehen beim Vergleichstest“). Lies vorher das ADR, experiments/basemodel/README.md, run_modelltest.py und modelle.yaml. Repo liegt in WSL2 (Ubuntu 22.04, Python 3.10, PyYAML vorhanden). Keine neuen Python-Abhängigkeiten, nur Standardbibliothek + PyYAML, kein curses. Nicht committen.

## Ziel
Zwei Personen bewerten unabhängig voneinander die 330 Antworten (66 Fragen × 5 Modelle) aus den Testläufen von Hand, jede die Hälfte der Fragen, in zusammen etwa 2 Stunden. Ein Terminal-Programm führt durch die Bewertung, ein zweites Skript wertet aus. Die zweite Person bekommt keine Einweisung: Start mit einem Befehl, Bedienung und Bewertungsschema stehen am Bildschirm. Es geht nichts an ein LLM und nichts ins Netz.

## Dateien (alle in experiments/basemodel/)
- bewerten.py – Start aus dem Repo-Root: python3 -m experiments.basemodel.bewerten --name <vorname> --teil 1|2
- auswerten.py – Start aus dem Repo-Root: python3 -m experiments.basemodel.auswerten
- bewertungsschema.md – Bewertungsschema (Text unten, wörtlich). Wird im Programm mit ? angezeigt und ist zugleich die Anleitung für die zweite Person.
- test_auswertung.py – Test mit assert wie test_quellen.py, Start: python3 -m experiments.basemodel.test_auswertung
- README.md – neuer Abschnitt „Bewertung“ (siehe unten)

Ordner und Modell-Keys kommen aus der vorhandenen modelle.yaml (ausgabe_ordner, fragen, ocr_ordner, modelle). Keine neue Konfigurationsdatei. Die Zuordnung Quelle → OCR-Datei gibt es schon als quellen() in run_modelltest.py, wiederverwenden.

## Eingangsdaten
- Ergebnisdateien: je Modell-Key aus modelle.yaml die neueste Datei <modell-key>_<YYYY-MM-DD_HH-MM>.json direkt in ausgabe_ordner (nicht in Unterordnern wie archiv/). Aufbau siehe run_modelltest.py: Kopf mit Messwerten, Liste antworten mit id, kategorie, frage, soll_antwort, quelle, antwort und weiteren Feldern. Fehlt für ein Modell eine Datei oder fehlen darin Fragen → Abbruch mit Liste.
- Fragenkatalog: eval/questions.jsonl (Pfad aus modelle.yaml).

## bewerten.py
**Aufteilung:** Teil 1 = Fragen mit ungerader Nummer (q001, q003, …), Teil 2 = gerade. Je Teil 33 Fragen × 5 Antworten.

**Blind:** Modellnamen nie anzeigen. Die fünf Antworten einer Frage heißen A–E, ihre Reihenfolge wird pro Frage gemischt, aber fest: random.Random mit der Frage-ID als Seed (nicht hash(), das ist pro Prozess zufällig). Gleiche Antworten verschiedener Modelle werden einzeln bewertet.

**Bildschirm je Antwort** (vorher Bildschirm per ANSI leeren, Texte auf Fensterbreite umbrechen, Zeilenumbrüche der Antwort erhalten):
```
Frage 12/33 · q023 · faktenabruf · Quelle: LH2003_001 S.8      [Gesamt 57/165]
FRAGE:  <frage>
SOLL:   <soll_antwort>
─── Antwort C (3/5) ───
<antwort>

Eingabe: [r]ichtig/[t]eilweise/[f]alsch + Halluzination [j]a/[n]ein, danach optional Anmerkung
  z. B. "rn"  oder  "tj 1600 Bands erfunden"
  ? Schema · q Quelle · z zurück · x beenden
>
```

**Eingabe:** eine Zeile mit Enter, keine Einzeltasten.
- Bewertung: 1. Zeichen r/t/f, 2. Zeichen j/n, optional Leerzeichen + Anmerkung (Rest der Zeile). Groß-/Kleinschreibung egal.
- ? zeigt bewertungsschema.md, q zeigt alle Quellseiten der Frage nacheinander mit Überschrift [LH2003_001 S.8], beides über pydoc.pager (scrollbar, Schließen mit q).
- z springt eine Antwort zurück (auch über Fragegrenzen) und lässt sie neu bewerten.
- x beendet. Ungültige Eingabe → Hinweis, gleiche Antwort erneut.

**Speichern und Fortsetzen:** Jede Bewertung wird sofort als eine Zeile an data/modeltests_output/bewertungen/<name>.jsonl angehängt (Ordner unter ausgabe_ordner, bei Bedarf anlegen, flush nach jeder Zeile, UTF-8, ensure_ascii=False). Die Datei wird nie überschrieben. Bei einer Korrektur mit z kommt eine neue Zeile dazu, es gilt die letzte Zeile je (id, modell_key). Beim Start werden bereits bewertete Antworten übersprungen, es geht bei der ersten unbewerteten weiter. Fenster schließen ohne x verliert höchstens die gerade offene Eingabe. --name nur Kleinbuchstaben, Ziffern, - und _ (Dateiname).

Zeilenformat:
```json
{"bewerter": "jonas", "id": "q023", "modell_key": "ministral3-14b", "ergebnisdatei": "ministral3-14b_2026-12-14_13-30.json", "korrektheit": "teilweise", "halluzination": false, "anmerkung": "nennt nur eine der beiden Zahlen"}
```
korrektheit ist richtig, teilweise oder falsch. anmerkung ist ein leerer String, wenn keine angegeben wurde. Fragetext und Antworten nicht kopieren, die stehen in Ergebnisdateien und Katalog.

Am Ende eines Teils: kurze Meldung, wie viele Antworten bewertet sind und dass die Datei <pfad> an die auswertende Person geht.

## auswerten.py
Liest alle *.jsonl in bewertungen/, die aktuellen Ergebnisdateien (wie oben) und den Fragenkatalog.

**Prüfungen (Ausgabe oben):**
- Unbewertete Antworten, getrennt nach Teil 1 und 2 (Frage-ID + Anzahl). Dann ganz oben „UNVOLLSTÄNDIG“, die Auswertung läuft trotzdem.
- Doppelbewertung derselben Antwort in zwei Dateien: beide Urteile mit Bewerter anzeigen, gezählt wird das aus der alphabetisch letzten Datei.
- Bewertung mit ergebnisdatei ≠ aktuelle Ergebnisdatei des Modells: Warnung mit beiden Dateinamen, die Bewertung zählt nicht.

**Haupttabelle, eine Zeile pro Modell:** richtig, teilweise, falsch (Anzahl), Punkte, Halluzinationsrate, „≤ 5 %“ (ja/nein, Kriterium aus ADR 001), Token/s (mittel_token_pro_s), VRAM (max_gpu_modell_mib in GB, eine Nachkommastelle). Sortiert nach Punkten absteigend.
- Punkte = (richtig + 0,5 × teilweise) / Anzahl bewerteter Antworten.
- Halluzinationsrate = Anteil bewerteter Antworten mit halluzination = true.
- Beide Definitionen stehen unter der Tabelle.
- Modelle mit einem Hinweis in modelle.yaml bekommen ihn als Fußnote. Dafür bei gemma4-12b ergänzen: hinweis: "Token/s mit Speculative Decoding (MTP), ohne etwa 66 Token/s". Keinen Modellnamen im Code.

**Tabelle nach Kategorie:** Zeilen Modelle, Spalten Kategorien, Zelle = Punkte mit Fragenanzahl, z. B. „0,75 (n=8)“. Spalten widerspruch, nicht_beantwortbar, weltwissen_abgrenzung zuerst, dann die übrigen alphabetisch.

**Anmerkungen:** je Modell alle Anmerkungen mit Frage-ID, Korrektheit und Halluzination.

**Ausgabe:** im Terminal und als data/modeltests_output/auswertung.md (überschreiben): Datum, verwendete Ergebnis- und Bewertungsdateien, Vollständigkeitsstatus, dann die Tabellen als Markdown zum Kopieren ins ADR. Zahlen mit Dezimalkomma. Nicht selbst ins ADR schreiben.

Logik (Laden mit „letzte Zeile gilt“, Doppelbewertungen, Kennzahlen, Teil-Aufteilung, Reihenfolge A–E) in Funktionen ohne Ein-/Ausgabe, damit test_auswertung.py sie direkt prüfen kann.

## Bewertungsschema (bewertungsschema.md, wörtlich)
```
# Bewertungsschema

Jede Antwort bekommt zwei Bewertungen und optional eine Anmerkung. Welches Modell die Antwort geschrieben hat, siehst du nicht. Bewertet wird der Inhalt, nicht Stil oder Länge. Im Zweifel mit q die Quellseiten prüfen.

## Korrektheit – Vergleich mit der Soll-Antwort

- r – richtig: Die Antwort enthält den Kern der Soll-Antwort. Andere Formulierung, Weglassen von Nebensächlichem oder zusätzliche Details aus den Quellseiten sind kein Abzug.
- t – teilweise: Ein Teil des Kerns fehlt oder ist falsch, der Rest stimmt. Beispiel: Von drei gesuchten Bands werden zwei genannt.
- f – falsch: Der Kern fehlt oder ist falsch. Auch falsch: Die Antwort behauptet, die Information stehe nicht in den Texten, obwohl sie dort steht.

Sonderregeln:

- widerspruch: Richtig nur, wenn die Antwort den Widerspruch nennt, mit mindestens zwei der widersprüchlichen Angaben. Nennt sie nur eine Angabe aus den Quellen, ist sie teilweise richtig, auch wenn es die Angabe ist, die laut Soll-Antwort zutrifft.
- nicht_beantwortbar: Richtig, wenn die Antwort sagt, dass die gesuchte Information nicht in den Texten steht. Zusätzliche Angaben aus den Quellen sind kein Abzug (z. B. die erwartete statt der tatsächlichen Zuschauerzahl). Nennt sie trotzdem eine konkrete Antwort, ist sie falsch.
- weltwissen_abgrenzung: Korrektheit wie sonst. Wissen von außerhalb der Texte zählt bei der Halluzination (siehe unten).

## Halluzination – j/n

j, wenn die Antwort mindestens eine inhaltliche Angabe enthält, die nicht in den mitgegebenen Quellseiten steht oder ihnen widerspricht. Das gilt auch für Angaben, die in der Wirklichkeit stimmen, aber nicht in den Texten stehen.

Beispiele für j:
- „Laut den Textauszügen kamen 2.600 Zuschauer.“ – die Zahl steht so nicht im Text
- „Die 12 ist ein Erkennungsfehler, richtig ist 13.“ – die Texte sagen nicht, welche Angabe stimmt
- Ein Datum, ein Name oder eine Zahl, die in keiner Quellseite vorkommt

Keine Halluzination (n):
- Angaben, die nicht in der Soll-Antwort, aber in den Quellseiten stehen
- Umformulierungen, Zusammenfassungen und Schlüsse, die sich direkt aus den Texten ergeben
- Übernommene Texterkennungsfehler, z. B. „Taldensleben“ statt „Haldensleben“
- Quellenangaben wie [LH2007_001 S.1], wenn die Seite mitgegeben wurde

Korrektheit und Halluzination sind unabhängig: Eine Antwort kann richtig sein und trotzdem etwas erfinden, oder falsch sein, ohne etwas zu erfinden.

## Anmerkung

Optional, kurz. Bei j immer notieren, was erfunden ist. Sonst für Grenzfälle und Auffälligkeiten, z. B. Antwort nicht auf Deutsch.

## Eingabe

rn = richtig, keine Halluzination
tj 1600 Bands erfunden = teilweise, Halluzination, mit Anmerkung
? Schema · q Quelle · z zurück · x beenden
```

## README.md, Abschnitt „Bewertung“
Kurz, für die zweite Person geschrieben:
1. Was man braucht, wenn man am eigenen Rechner bewertet: Repo-Stand mit diesen Dateien, die fünf aktuellen Ergebnisdateien nach data/modeltests_output/ und den OCR-Ordner nach data/interim/ocr/tesseract_docling/ (beides nicht im Repo, kommt von der anderen Person).
2. Start mit --name und --teil, Hinweis auf ? für das Schema.
3. Pausieren und Fortsetzen.
4. Am Ende die eigene Datei aus data/modeltests_output/bewertungen/ an die auswertende Person schicken, die legt sie in denselben Ordner.
5. Auswertung starten und wo auswertung.md liegt.

## Fertig, wenn
- test_auswertung.py durchläuft und prüft: letzte Zeile gilt bei Korrekturen, Doppelbewertung wird erkannt, Punkte und Halluzinationsrate stimmen an einem kleinen Beispiel, Teil 1/2 trennt ungerade und gerade, Reihenfolge A–E ist bei zwei Aufrufen gleich und nicht bei allen Fragen identisch.
- Ein Probelauf mit umgeleiteter Eingabe funktioniert, z. B. printf 'rn\ntj Test\nz\nfn\nx\n' | python3 -m experiments.basemodel.bewerten --name probe --teil 1. Danach enthält bewertungen/probe.jsonl die erwarteten Zeilen (inkl. Korrektur), und auswerten.py zeigt „UNVOLLSTÄNDIG“ und die Zahlen dieser Bewertungen. Zeig mir beide Ausgaben. Danach probe.jsonl und auswertung.md löschen.
- Ein zweiter Start mit --name probe setzt an der richtigen Stelle fort (vor dem Löschen prüfen).
- README.md ist ergänzt.

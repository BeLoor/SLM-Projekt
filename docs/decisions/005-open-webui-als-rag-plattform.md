---
status: accepted
date: 2026-12-23
decision-makers: BeLoor, Mystery676767
consulted: BeLoor, Mystery676767, Dirk
informed: BeLoor, Mystery676767
---
# Open WebUI als RAG-Plattform

## Kontext und Problemstellung

Mit [ADR 001](001-rag-statt-fine-tuning.md) ist RAG gewählt und mit [ADR 004](004-wahl-des-basismodells.md) das Basismodell Gemma 4 12B in Ollama. Die Texterkennung aus [ADR 002](002-wahl-des-texterkennungsverfahrens.md) läuft als Stapellauf im Container und schreibt je Seite eine Markdown-Datei. Alles danach fehlt noch: Chunking, Embedding, Vektor-Datenbank, Retrieval, Prompt, Schnittstelle, Oberfläche und Zugangsbeschränkung (siehe [Architekturentwurf](../planning/architekturentwurf.md)).

Mit Version 0.1.0 soll ein lauffähiges System stehen, das sich mit dem Fragenkatalog (`eval/questions.jsonl`, 66 Fragen) auswerten lässt.

Werden die fehlenden Bausteine selbst gebaut oder übernimmt sie eine bestehende Plattform, und wie kommen die Dokumente dort hinein?

Dieses ADR fasst die ursprünglich einzeln geplanten Entscheidungen zu Vektor-Datenbank, Chunking, Schnittstelle, Oberfläche und Zugangsbeschränkung zusammen. Das Embedding-Modell wird nach einem Test in einem eigenen ADR festgelegt.

## Entscheidungstreiber

* Die Lösung muss:
    * zu v0.1.0 lauffähig und mit dem Fragenkatalog auswertbar sein
    * die Daten lokal verarbeiten (Urheberrecht und personenbezogene Daten, siehe ADR 002)
    * nach dem Klonen mit Setup-Skript und `docker compose up` laufen (ADR 003). Die Konfiguration liegt dafür als Datei im Repository ([docker-compose.yml](../../docker-compose.yml))
    * zu jeder Antwort die Quelle mit Dokument und Seite nennen (ADR 001)
    * alle Dokumente über die eigene Aufbereitung (Texterkennung) aufnehmen. Ein direkter Upload einzelner PDFs ist nicht vorgesehen
    * frei verfügbar und nutzbar mit entsprechender Lizenz sein
* Die Lösung sollte:
    * wenig eigenen Code enthalten, der dauerhaft gewartet werden muss (Leitfrage des Projekts)
    * Entscheidungen zu Chunking und Embedding durch Messungen auf dem Fragenkatalog begründbar machen
    * den Weg bis v0.1.0 nicht von der Weiterentwicklung der Texterkennung abhängig machen
    * Metadaten wie Datum und Artikelgrenzen im Retrieval nutzen können


* Ein kompletter Eigenbau ist durch das ausführliche Dokumentieren und Abwägen sehr zeitintensiv und wird voraussichtlich bis zum Abgabetermin nicht fertig. Aus diesem Grund werden in diesem ADR die alternativen abgewogen.

## Betrachtete Optionen

* Open WebUI mit eingebautem RAG, Texterkennung als Stapellauf
* Open WebUI mit eingebautem RAG, Texterkennung als HTTP-Dienst
* Open WebUI mit eingebautem RAG, Vorzerlegung je Artikel im Ingest-Skript
* Open WebUI mit eigener Qdrant-Collection als externe Wissensquelle
* Open WebUI als Oberfläche, eigene RAG-Pipeline dahinter
* Andere fertige RAG-Plattform
* Vollständiger Eigenbau

## Entscheidung

Gewählte Option: "Open WebUI mit eingebautem RAG, Texterkennung als Stapellauf", weil sie als einzige Option bis zum Ende des Jahres voraussichtlich ein auswertbares System liefert und dabei keinen Baustein enthält, der später wieder ausgebaut wird. Die Markdown-Dateien je Seite liegen für die Testseiten bereits vor. Sie sind die feste Schnittstelle zwischen Texterkennung und Wissensdatenbank.

Im Dauerbetrieb laufen zwei Container: Ollama und Open WebUI. Der OCR-Container läuft nur beim Einlesen. Ein Ingest-Skript lädt die Markdown-Dateien über die API in eine Wissensdatenbank von Open WebUI. Neue Dokumente kommen über einen Ordner und einen Befehl ins System.

Für den Abruf der Dokumente wird zuerst der Standardmodus "Native" gemessen. Dabei bekommt Gemma 4 12B Suchwerkzeuge und entscheidet selbst, ob und wonach es sucht [29, 30]. Danach läuft dieselbe Auswertung im Modus "Legacy", in dem Open WebUI vor jeder Antwort sucht [29]. Native ist der Ausgangspunkt, weil der Hersteller Legacy nicht mehr weiterentwickelt [29]. Der Vergleich zeigt, ob Gemma 4 12B zuverlässig genug sucht (siehe [Native und Legacy](#native-und-legacy-im-vergleich)).

Ob eine Verbesserungsrunde zu v0.2.0 nötig ist, zeigt die Auswertung der Baseline. Falls ja, werden die folgenden Verbesserungen nacheinander umgesetzt, beginnend mit dem geringsten Aufwand. Nach jeder wird die Auswertung wiederholt, um ihre Wirkung zu messen. Die Markdown-Dateien aus der Texterkennung bleiben dabei unverändert:

1. Hybride Suche, weil sie nur eine Einstellung ist (siehe Offene Punkte)
2. "Vorzerlegung je Artikel im Ingest-Skript", weil sie nur das Ingest-Skript erweitert
3. "Eigene Qdrant-Collection als externe Wissensquelle", erst wenn die Messung zeigt, dass zerteilte lange Artikel das Problem sind

Jonas hat sich am 17.12.2026 für diese Option entschieden. Bei der Rücksprache am 18.12.2026 hatte Dirk keinen Einwand gegen Open WebUI. Funktionalität ist ihm wichtiger als ein hoher eigener Implementierungsanteil.

### Konsequenzen

* Gut, weil Chunking, Embedding, Vektor-Datenbank, Retrieval, Schnittstelle, Oberfläche und Anmeldung nicht selbst gebaut und gewartet werden müssen
* Gut, weil die Quelle Dokument und Seite enthält. Jede Seite ist eine eigene Datei, und der Dateiname trägt beides.
* Gut, weil sich das Retrieval ohne Handbewertung messen lässt. Der Fragenkatalog nennt zu den Fragen die Quellseiten (Ausnahmen siehe Anmerkung m), und die Schnittstelle liefert die gefundenen Quellen mit [5].
* Gut, weil die vorhandene Texterkennung unverändert bleibt und kein zusätzlicher Dienst dauerhaft Grafikspeicher belegt
* Gut, weil die bereits erkannten Testseiten für den Durchstich genügen
* Schlecht, weil das eingebaute Chunking keine Metadaten wie das Datum kennt. Fragen mit Zeitbezug könnten darunter leiden. Das misst die Baseline.
* Schlecht, weil im Modus Native das Sprachmodell entscheidet, ob es sucht [30]. Antwortet es ohne Suche, fehlt die Quelle und das Risiko einer Halluzination steigt. Das misst die Baseline.
* Schlecht, weil Open WebUI eigenen Zustand mitbringt (Nutzer, Chats, Wissensdatenbank, Vektoren). Das Volume gehört in Backup und Wiederherstellung.
* Schlecht, weil Open WebUI häufig neue Versionen veröffentlicht [9]. Das Image wird auf eine Version festgeschrieben und im CHANGELOG geführt.
* Schlecht, weil ein PDF, das jemand direkt im Chat hochlädt, nicht durch die eigene Texterkennung läuft. Dieser Weg wird in der Dokumentation ausgeschlossen.
* Neutral, weil die Lizenz von Open WebUI seit v0.6.6 eine Branding-Klausel enthält (bis v0.6.5 BSD-3-Clause). Die Nutzung ist frei. Bei mehr als 50 Nutzern in 30 Tagen darf das Branding nur mit Enterprise-Lizenz verändert werden. Laut Hersteller ist die Lizenz nicht von der OSI anerkannt [7]. Das Projekt verändert das Branding nicht.
* Neutral, weil der geplante Endpunkt `POST /ask` entfällt. An seine Stelle tritt `POST /api/chat/completions` von Open WebUI [5].

### Bestätigung

* Durchstich: Eine Frage aus dem Fragenkatalog wird über Open WebUI beantwortet, und die Quelle nennt die richtige Seite.
* Ein frisch geklontes Repository läuft nach Setup-Skript und `docker compose up`, ohne dass in der Oberfläche etwas eingestellt werden muss.
* Ein Eval-Lauf über alle 66 Fragen läuft gegen die Schnittstelle von Open WebUI. Er liefert die Halluzinationsrate (Kriterium aus ADR 001) und die Trefferquote des Retrievals, je einmal für Native und Legacy. Für Native wird zusätzlich gezählt, wie oft das Modell ohne Suche antwortet.
* Gemma 4 12B und das Embedding-Modell liegen gleichzeitig vollständig im Grafikspeicher (Kriterium aus ADR 004).

## Vor- und Nachteile der Optionen

Legende:

* ✓ erfüllt
* (✓) grundsätzlich erfüllt, mit Einschränkung (siehe Anmerkung)
* X nicht erfüllt
* ? erst mit Test oder weiterer Klärung beurteilbar

| Entscheidungstreiber                                 | Stapellauf  | OCR als Dienst | Vorzerlegung je Artikel | Externe Qdrant-Collection | Eigene Pipeline hinter Open WebUI | Andere Plattform    | Eigenbau |
| ---------------------------------------------------- | ----------- | -------------- | ----------------------- | ------------------------- | --------------------------------- | ------------------- | -------- |
| Muss: zu v0.1.0 lauffähig und auswertbar             | (✓) (a)     | ? (a)          | ? (q)                   | X (a)                     | X (a)                             | ? (x)               | X (a)    |
| Muss: lokale Datenverarbeitung                       | (✓) (b)     | (✓) (b)        | (✓) (b)                 | (✓) (b)                   | (✓) (b)                           | (✓) (y) [19]        | ✓        |
| Muss: Aufsetzen per Skript, Konfiguration als Datei  | (✓) (c) [3] | (✓) (c) [3]    | (✓) (c) [3]             | ? (d) [2, 3]              | ? (u) [3, 11, 15]                 | ? (z) [20, 21, 22]  | ✓        |
| Muss: Quelle mit Dokument und Seite                  | (✓) (e) [5] | ? (f) [6]      | (✓) (r) [5]             | ? (g) [2]                 | ? (v) [13, 15]                    | ? (z) [19, 21]      | ✓        |
| Muss: Dokumente nur über die eigene Aufbereitung     | (✓) (h)     | ✓ [6]          | (✓) (h)                 | ✓                         | ✓                                 | (✓) (z) [19, 21]    | ✓        |
| Muss: frei verfügbar und nutzbar                     | ✓ (i) [7]   | ✓ (i) [7]      | ✓ (i) [7]               | ✓ (i) [7]                 | ✓ (i) [7, 16, 17]                 | ✓ [19]              | ✓        |
| Soll: wenig eigener Code zu warten                   | ✓           | (✓) (j)        | (✓) (s)                 | X (k)                     | X (w)                             | ✓                   | X (l)    |
| Soll: Entscheidungen durch Messung begründbar        | ✓ (m)       | (✓) (f)        | ✓ (m)                   | ✓                         | ✓                                 | ? (z)               | ✓        |
| Soll: unabhängig von der Weiterentwicklung der OCR   | ✓           | X (n)          | (✓) (q)                 | ✓                         | ✓                                 | ✓                   | ✓        |
| Soll: Metadaten und Artikelgrenzen im Retrieval      | X (o) [2]   | (✓) (p) [6]    | (✓) (t) [2, 10]         | ✓                         | ✓                                 | ? (z) [21]          | ✓        |
| Soll: Oberfläche und Anmeldung                       | ✓           | ✓              | ✓                       | ✓                         | ✓                                 | ✓ [19]              | X (l)    |

Anmerkungen. Was nur eine Option betrifft, steht ausführlicher in deren Abschnitt.

* (a) Einschätzung vom 17.12.2026. Hinter der Texterkennung ist noch nichts gebaut. Nur für den Stapellauf liegen die Markdown-Dateien der Testseiten schon vor.
* (b) Alle Container laufen lokal. Verbindungen zu Cloud-Modellen sind abgeschaltet, in Open WebUI mit `ENABLE_OPENAI_API=False` [3] und in Ollama mit `OLLAMA_NO_CLOUD=1` [28]. Open WebUI sendet laut Dokumentation standardmäßig keine Chat- oder Nutzerdaten nach außen. Es baut von sich aus aber zwei Arten von Verbindungen auf: eine Prüfung auf neue Versionen und Modell-Downloads von Hugging Face [26]. `OFFLINE_MODE=True` schaltet beides ab, `ENABLE_VERSION_UPDATE_CHECK=False` nur die Versionsprüfung [3]. Gesetzt ist `OFFLINE_MODE=True`. Ohne diese Einstellung fragt die Versionsprüfung in v0.14.3 `update.openwebui.com` ab und übermittelt dabei die eigene Versionsnummer [27]. Das Teilen mit der Open WebUI Community ist mit `ENABLE_COMMUNITY_SHARING=False` ebenfalls abgeschaltet [3]. Der Export über OpenTelemetry ist standardmäßig aus (`ENABLE_OTEL`) [3]. Der Netzwerkverkehr wurde nicht gemessen.
* (c) Die Einstellungen gibt es als Umgebungsvariablen. Mit `ENABLE_PERSISTENT_CONFIG=False` gelten immer die Variablen und nicht die Werte aus der Datenbank [3]. Wissensdatenbank und Workspace-Modell sind Daten und werden per Skript über die API angelegt [4]. Für das Anlegen eines Workspace-Modells ist kein Request-Format dokumentiert. Dokumentiert sind Export und Import [8]. Das Modell wird deshalb einmal angelegt, exportiert und als Datei im Repository per Skript importiert.
* (d) Die Verbindung wird in der Oberfläche angelegt (Settings > Integrations). Umgebungsvariablen dafür nennt die Dokumentation nicht [2, 3]. Ob sie sich per Skript anlegen lässt und mit `ENABLE_PERSISTENT_CONFIG=False` einen Neustart übersteht, ist offen.
* (e) Der Dateiname jeder Seite enthält Dokument und Seite, und die Schnittstelle liefert die Quellen mit Datei und Metadaten [5]. Ob die Oberfläche den Dateinamen als Quelle anzeigt, zeigt der Durchstich.
* (f) Der Dienst kann je Seite ein eigenes Dokument mit Metadaten zurückgeben [6]. Ob die Seite dann in der Quelle erscheint, ist nicht geprüft.
* (g) Welches Feld bei einer externen Quelle als Quellenname erscheint, ist nicht dokumentiert [2].
* (h) Nur das Ingest-Skript befüllt die Wissensdatenbank. Ein im Chat hochgeladenes PDF würde die eigene Texterkennung umgehen.
* (i) Kostenlos nutzbar, Lizenz mit Branding-Klausel [7] (siehe Konsequenzen).
* (j) Zusätzlich entsteht ein HTTP-Dienst mit einem Web-Framework als neuer Abhängigkeit.
* (k) Chunking, Embedding und die Befüllung von Qdrant sind eigener Code. Dazu kommt ein weiterer Container.
* (l) Wie (k), dazu Retrieval, Prompt, Schnittstelle, Oberfläche und Anmeldung.
* (m) Der Fragenkatalog nennt zu jeder Frage mindestens eine Seite. Weil jede Seite eine eigene Datei ist, lässt sich automatisch zählen, ob die richtige Seite gefunden wurde. Vier nicht beantwortbare Fragen (q061, q063, q064, q066) haben keine passende Seite im Korpus (ADR 004) und zählen dabei nicht mit. 26 Fragen nennen mehrere Seiten.
* (n) Nach der Umstellung auf den eigenen Dienst hängt jedes Einlesen an diesem Dienst.
* (o) Das eingebaute Chunking trennt Markdown zuerst an Überschriften und danach nach Zeichenzahl [2, 3]. Weil Docling Artikelüberschriften als Überschriften ausgibt, könnten die Chunks grob den Artikeln folgen. Das ist eine Vermutung. Ein Datum je Chunk gibt es nicht.
* (p) Der Dienst kann Metadaten je Dokument mitgeben [6]. Das Chunking bleibt das eingebaute.
* (q) Das Schneiden an Artikelüberschriften ist nicht gebaut. Es hängt an der Überschriftenerkennung von Docling (siehe o), die auf den Testseiten nicht geprüft ist. Ändert sie sich später, ändern sich auch die Schnitte.
* (r) Wie (e), mit einer Datei je Artikel und dessen laufender Nummer im Dateinamen. Geschnitten wird innerhalb einer Seite.
* (s) Das Schneiden und die Kopfzeile sind eigener Code im Ingest-Skript.
* (t) Das Datum wirkt nur über den Text der Kopfzeile. Einen Filter nach Metadaten nennt die Dokumentation nicht [2]. Woher das Datum je Artikel kommt, ist offen.
* (u) Nur der Tool-Server ist mit `TOOL_SERVER_CONNECTIONS` als Variable dokumentiert [3]. Eigener Dienst und Pipe-Funktion sind nur über die Oberfläche beschrieben [11, 12, 15]. Ob für den eigenen Dienst `OPENAI_API_BASE_URLS` [3] genügt, ist nicht geprüft.
* (v) Ob die Quellen beim eigenen Dienst im Feld `sources` der Schnittstelle ankommen, ist nicht geprüft (siehe Abschnitt der Option).
* (w) Wie (k), dazu Retrieval und Prompt, beim eigenen Dienst außerdem ein Container und ein Framework.
* (x) Keine der anderen Plattformen wurde getestet. Bewertet ist AnythingLLM anhand der Dokumentation.
* (y) Die Telemetrie von AnythingLLM lässt sich abschalten. Weitere Verbindungen nach außen bleiben [19].
* (z) Nur anhand der Dokumentation bewertet. Ob die Metadaten im Retrieval wirken, ist nicht geprüft.

### Open WebUI mit eingebautem RAG, Texterkennung als Stapellauf

Der vorhandene OCR-Container schreibt je Seite eine Markdown-Datei nach `data/interim/ocr/tesseract_docling/`. Ein Ingest-Skript lädt diese Dateien über die API in eine Wissensdatenbank. Open WebUI übernimmt Chunking, Embedding, Vektorsuche, Prompt, Schnittstelle, Oberfläche und Anmeldung. Vor- und Nachteile über die Konsequenzen hinaus:

* Gut, weil die Texterkennung beliebig lange laufen kann, ohne dass eine Anfrage in eine Zeitüberschreitung läuft
* Gut, weil das Standard-Image die Vektor-Datenbank (Chroma) eingebaut mitbringt [2]. Das Slim-Image nutzt dagegen pgvector und bräuchte einen weiteren Container [1, 2].
* Schlecht, weil Einlesen und Abfragen zwei getrennte Wege sind. Wer ein Dokument aufnehmen will, braucht Zugriff auf den Rechner.

### Open WebUI mit eingebautem RAG, Texterkennung als HTTP-Dienst

Der OCR-Code wird als HTTP-Dienst verpackt. Open WebUI schickt jede hochgeladene Datei per `PUT` an `{URL}/process` und erwartet ein JSON-Objekt oder eine Liste von Objekten mit `page_content` und `metadata` [6]. Für den Durchstich würde vorübergehend `docling-serve` die Extraktion übernehmen.

* Gut, weil auch ein in der Oberfläche hochgeladenes PDF durch die eigene Texterkennung läuft
* Schlecht, weil `docling-serve` nach dem Durchstich wieder entfällt. Reines Docling verarbeitet quer liegende Seiten außerdem schlecht (ADR 002, Anmerkung c).
* Schlecht, weil das OCR-Image (12,2 GB, mit GPU) dauerhaft läuft und sich den Grafikspeicher mit dem Sprachmodell teilt. Der Bedarf ist nicht gemessen.
* Schlecht, weil die Texterkennung je PDF Minuten dauert. Ob Open WebUI so lange auf die Antwort wartet, ist nicht dokumentiert [6].
* Schlecht, weil Open WebUI ohne hinterlegten API-Schlüssel stillschweigend die eingebauten Loader nutzt [6]. Ein Konfigurationsfehler würde die eigene Texterkennung unbemerkt umgehen.

### Open WebUI mit eingebautem RAG, Vorzerlegung je Artikel im Ingest-Skript

Wie der Stapellauf. Zusätzlich schneidet das Ingest-Skript die Markdown-Seiten an den Artikelüberschriften und lädt je Artikel eine Datei hoch. Jede Datei beginnt mit einer Kopfzeile aus Quelle, Datum und Seite. Chunking, Embedding und Suche bleiben eingebaut.

* Gut, weil die Kopfzeile im Text des Chunks steht und mit eingebettet wird. In einer Untersuchung an US-Geschäftsberichten (SEC 10-K) schnitten vorangestellte Metadaten durchgehend besser ab als reiner Text [10]. Für Zeitungsartikel ist das nicht geprüft.
* Gut, weil weder ein weiterer Container noch eine als experimentell gekennzeichnete Funktion nötig ist
* Neutral, weil das eingebaute Chunking Markdown ohnehin zuerst an Überschriften trennt [2]. Neu sind die Kopfzeile und die Dateigrenze je Artikel.
* Schlecht, weil ein Hochladen "eine Datei gleich ein Chunk" nicht dokumentiert ist [2, 4]. Artikel über `CHUNK_SIZE` werden weiter geteilt, und die Kopfzeile steht dann nur im ersten Teil. Eine größere `CHUNK_SIZE` verringert das, belegt aber mehr vom Kontextfenster.
* Schlecht, weil das Schneiden an der Überschriftenerkennung hängt und ein Filter nach Datum weiterhin fehlt (Anmerkungen q und t)

### Open WebUI mit eigener Qdrant-Collection als externe Wissensquelle

Chunking, Embedding und die Befüllung einer Qdrant-Collection sind eigener Code. Open WebUI bettet nur die Frage ein und sucht zur Chat-Zeit in dieser Collection. Die Dokumentation führt das unter "Use an existing vector database as a knowledge base" [2].

* Gut, weil eigenes Chunking Artikelgrenzen und Metadaten wie Datum, Quelle und Seite berücksichtigen kann
* Gut, weil der eigene Implementierungsanteil steigt und Oberfläche, Schnittstelle und Anmeldung trotzdem nicht selbst gebaut werden
* Neutral, weil die Collection Vorgaben erfüllen muss: Chunk-Text unter `payload.text` und Metadaten unter `payload.metadata` (Zuordnung einstellbar), Vektoren aus demselben Embedding-Modell mit derselben Dimension wie in Open WebUI [2], Qdrant-Server der Versionen 1.19 bis 1.21 [3]
* Schlecht, weil die Funktion als experimentell gekennzeichnet ist und sich ihre Konfiguration zwischen Versionen ändern kann [2]. Die Qdrant-Anbindung wird außerdem nicht vom Kernteam von Open WebUI gepflegt [3].

### Open WebUI als Oberfläche, eigene RAG-Pipeline dahinter

Open WebUI liefert Oberfläche, Anmeldung und Chat. Chunking, Embedding, Vektor-Datenbank, Retrieval und Prompt sind eigener Code. Dafür gibt es drei Wege:

* ein eigener Dienst mit OpenAI-kompatibler Schnittstelle, der in Open WebUI als Modell erscheint, zum Beispiel eine Haystack-Pipeline über Hayhooks (beide Apache 2.0) [15, 16, 17]
* eine Pipe-Funktion, die innerhalb von Open WebUI läuft und ein Modell zur Auswahl hinzufügt [11, 12]
* ein OpenAPI-Tool-Server, den das Sprachmodell als Werkzeug aufruft [14]

Vor- und Nachteile:

* Gut, weil Chunking, Metadaten, Filter (zum Beispiel nach Datum) und Prompt vollständig in eigener Hand liegen. Der eigene Implementierungsanteil steigt, und Oberfläche und Anmeldung werden trotzdem nicht selbst gebaut.
* Gut, weil sie nicht auf die als experimentell gekennzeichnete Anbindung einer externen Wissensquelle angewiesen ist [2]
* Schlecht (eigener Dienst), weil Hayhooks die Anbindung nur über die Oberfläche beschreibt: empfohlen als "Direct Connection", alternativ als OpenAI-Verbindung in den Admin-Einstellungen [15]. Die OpenAI-Verbindung braucht außerdem `ENABLE_OPENAI_API` [3], das in `docker-compose.yml` abgeschaltet ist.
* Schlecht (eigener Dienst), weil das dokumentierte Beispiel die Quellen als Text an die Antwort anhängt [15] und das RAG-Beispiel von Hayhooks nur den Antworttext zurückgibt [18]. Open WebUI kennt ein Ereignis `source`, das eine Quellenangabe ergänzt [13]. Ob die Auswertung die Quellen damit über das Feld `sources` [5] bekommt, ist offen.
* Schlecht (eigener Dienst), weil Open WebUI die Pipeline auch für Titel, Tags und Folgefragen aufruft. Hayhooks empfiehlt, das in der Oberfläche abzuschalten [15].
* Schlecht (Pipe-Funktion), weil nur Admins Funktionen unter Settings > Functions anlegen und der Lader den Quelltext aus der Datenbank liest [11, 12]. Ein Anlegen per Datei nennen die gelesenen Seiten nicht.
* Schlecht (Pipe-Funktion), weil Funktionen ohne Sandbox im Serverprozess laufen und sich interne Schnittstellen unter `open_webui.*` mit jeder Version ändern können [11]
* Schlecht (Tool-Server), weil Tools vom Sprachmodell aufgerufen werden [14]. Ob und mit welchen Argumenten gesucht wird, entscheidet damit das Modell. Das gilt auch für die gewählte Option im Modus Native, dort gibt es aber Legacy als Ausweg.

### Andere fertige RAG-Plattform

Statt Open WebUI übernimmt eine andere Plattform Chunking, Embedding, Vektor-Datenbank, Retrieval, Oberfläche und Anmeldung. Näher betrachtet ist AnythingLLM, weil es wie Open WebUI mit einem Container und eingebauter Vektor-Datenbank auskommt [19, 20]. Getestet wurde keine der Plattformen.

AnythingLLM:

* Gut, weil es unter der MIT-Lizenz steht und keine Branding-Klausel hat [19]
* Gut, weil Ollama für Sprachmodell und Embedding unterstützt wird und die Vektor-Datenbank LanceDB eingebaut ist. Alle drei lassen sich als Umgebungsvariablen setzen [19, 20].
* Gut, weil die Schnittstelle Dokumente mit Metadaten annimmt [21] und die Oberfläche Quellen anzeigt [19]
* Neutral, weil die Chat-Schnittstelle laut OpenAPI-Beschreibung Quellen mit Titel und Textabschnitt mitliefert [21]. Ob daraus die Seite hervorgeht, ist nicht geprüft. Daran hängt die automatische Auswertung.
* Schlecht, weil standardmäßig anonyme Nutzungsdaten über PostHog gesendet werden. `DISABLE_TELEMETRY` schaltet das ab. Verbindungen zu `cdn.anythingllm.com` und zu GitHub bleiben laut Dokumentation bestehen [19].
* Schlecht, weil Mehrbenutzerbetrieb, Chunk-Größe und Überlappung in der Oberfläche eingestellt werden [21, 22]. Ob das auch per Skript geht, ist nicht geprüft.
* Schlecht, weil alle für Open WebUI bereits geklärten Punkte neu geprüft werden müssten, ohne dass ein Vorteil über die Lizenz hinaus belegt ist

Weitere Plattformen, nicht weiter verfolgt:

* RAGFlow (Apache 2.0) empfiehlt 4 CPU-Kerne, 16 GB Arbeitsspeicher und 50 GB Plattenplatz. Neben dem Server starten Elasticsearch, MySQL, MinIO, Kvrocks, NATS und ClickHouse [23]. Die WSL2-VM hat standardmäßig 16 GB (ADR 003). RAGFlow bringt außerdem eine eigene Texterkennung und Layout-Analyse mit [23], die ADR 002 doppelt.
* Kotaemon (Apache 2.0) bietet hybride Suche und Quellen im PDF-Betrachter. Der letzte Commit im Hauptzweig stammt vom 30.05.2026 [24].
* LibreChat braucht für RAG einen eigenen Dienst, standardmäßig mit PostgreSQL und pgvector (alternativ MongoDB Atlas), dazu MongoDB für die Anwendung selbst. Die Dokumentation beschreibt die Suche in hochgeladenen Dateien. Eine gemeinsame Wissensdatenbank nennt die Seite nicht [25].

### Vollständiger Eigenbau

Der ursprüngliche Plan: eigene Pipeline aus Chunking, Embedding, Vektor-Datenbank und Retrieval, dazu `POST /ask` und eine einfache Oberfläche.

* Gut, weil jede Stufe vollständig kontrollierbar ist und keine Plattform mit eigener Lizenz und eigenem Zustand dazukommt
* Gut, weil der eigene Implementierungsanteil am höchsten ist
* Schlecht, weil der gesamte Code dauerhaft selbst gewartet werden muss. Das widerspricht dem Schwerpunkt auf zuverlässigem Betrieb.
* Schlecht, weil bis v0.1.0 keine Vergleichsbasis entsteht, gegen die sich der Eigenbau begründen ließe

## Weitere Informationen

### Ausgangslage am 17.12.2026

* Die Texterkennung liegt im Branch `ocr-tesseract-docling`: Tesseract mit Drehkorrektur und Docling für das Layout (`tesseract_docling.py`), gestartet über `docker compose run ocr`. Für 52 Testseiten liegen Markdown-Dateien vor. ADR 002 hat noch den Status `proposed`, der Abschnitt "Entscheidung" ist dort nicht ausgefüllt.
* ADR 004 und der Fragenkatalog liegen im Branch `adr-004-basismodell`. Der Vergleichstest dort gibt dem Modell die Quellseite direkt mit. Ein Retrieval misst er nicht.
* Die MoSCoW-Liste (Entwurf, noch nicht im Repository) ändert sich durch diese Entscheidung: `POST /ask` (M4) wird durch die Schnittstelle von Open WebUI ersetzt, die Oberfläche (S1) ist enthalten, und die ADRs zu Vektor-Datenbank und Embedding (M6) werden zu diesem ADR und einem ADR zum Embedding-Modell.

### Schnittstellen für Einlesen und Evaluation

* Datei hochladen: `POST /api/v1/files/`. Ein Formularfeld `metadata` mit `{"knowledge_id": "..."}` ordnet die Datei direkt einer Wissensdatenbank zu. Die Verarbeitung läuft im Hintergrund, der Stand ist über `GET /api/v1/files/{id}/process/status` abfragbar. Text, der in der Wissensdatenbank schon vorhanden ist, lehnt `POST /api/v1/knowledge/{id}/file/add` mit Status 400 ab. Für den Upload mit `knowledge_id` ist das nicht beschrieben [4].
* Frage stellen im Modus Native: `POST /api/chat/completions` mit `"stream": true`, `"parent_id": null`, einer selbst gewählten `id`, `user_message` und `session_id`. Die Wissensdatenbank ist am Workspace-Modell hinterlegt und steht nicht in `files`. Die Antwort kommt nicht in der HTTP-Antwort, sondern steht im gespeicherten Chat (`GET /api/v1/chats/{id}`), mit `content`, `output` (Werkzeugaufrufe) und `sources` [31].
* Frage stellen im Modus Legacy: `POST /api/chat/completions` mit `"params": {"function_calling": "legacy"}`. Open WebUI durchsucht dann das am Workspace-Modell hinterlegte Wissen. Die Antwort enthält neben `choices` das Feld `sources` mit Quelle, Textabschnitten und Metadaten. Das Feld fehlt, wenn nichts gefunden wurde [5].
* Ein einfacher Aufruf mit der Wissensdatenbank in `files` sucht immer, solange am Modell "Preload files" nicht abgeschaltet ist [5]. Er misst deshalb nicht den Modus Native.

### Native und Legacy im Vergleich

* Formulierung der Suchanfrage: In beiden Modi formuliert sie standardmäßig Gemma 4 12B, denn ein eigenes Systemmodell (`SYSTEM_MODEL`) ist nicht gesetzt [3]. In Native geschieht das im Werkzeugaufruf. In Legacy erzeugt Open WebUI die Suchanfragen vorab aus dem Gesprächsverlauf (`ENABLE_RETRIEVAL_QUERY_GENERATION`, standardmäßig an) [3].
* Die Einstellung bleibt an, weil das System einen Chat ermöglichen soll. Ohne sie wird eine Rückfrage wie "Und wer wurde Zweiter?" nur mit diesen Worten gesucht [32]. Die Qualität der Suchanfragen gehört damit zur gemessenen Leistung des Basismodells.
* Dieselbe Frage kann zwischen zwei Läufen andere Quellen liefern [32]. Die Läufe verwenden deshalb wie der Vergleichstest (ADR 004) Temperatur 0 und einen festen Seed, für Legacy auch in `SYSTEM_MODEL_PARAMS` [3].
* Die Zahl der Treffer unterscheidet sich: Das Suchwerkzeug in Native liefert standardmäßig 5 Abschnitte, das Modell kann die Zahl ändern [30]. Legacy nutzt `RAG_TOP_K` (10) je Suchanfrage [3]. Das ist beim Vergleich zu berücksichtigen.
* Eignung des Modells: Die Dokumentation zählt Gemma 4 12B zu den Modellen, die gut mit Werkzeugen arbeiten. Sie warnt aber, dass lokale Modelle unter etwa 30 Mrd. Parametern dabei oft Fehler machen [29].

### Offene Punkte

* Wahl des Embedding-Modells. Kandidat ist `bge-m3`. Ob es unter diesem Namen in Ollama 0.40.22 läuft und wie es auf deutschen Texten mit Erkennungsfehlern abschneidet, zeigt ein Test.
* Grafikspeicher: Gemma 4 12B belegte im Vergleichstest 9,2 GiB (ADR 004). Ob Sprachmodell und Embedding-Modell zusammen in 16 GB passen, ist nicht gemessen.
* Zielrechner für den Betrieb: Er ist unbekannt (Stand 18.12.2026). Sicher ist nur, dass es kein High-Performance-Rechner ist, im Zweifel Dirks eigener. Gemma 4 12B belegte im Vergleichstest 9,2 GiB VRAM (ADR 004). Wie sich das System auf schwächerer Hardware verhält, ist nicht gemessen.
* Zugriff von mehreren Geräten: Ungeklärt ist, ob mehrere Geräte auf das System zugreifen sollen. Für den Anfang rechnet Dirk mit höchstens 5 Personen. `docker-compose.yml` bindet den Port an `127.0.0.1`, Open WebUI ist damit nur vom eigenen Rechner erreichbar. Sollen andere Geräte zugreifen, muss das geändert werden.
* Import des Workspace-Modells per Skript (siehe Anmerkung c): Eine neu angelegte Wissensdatenbank bekommt jedes Mal eine neue ID. Das Skript muss sie vor dem Import in die Modelldatei eintragen. Getestet ist das noch nicht.
* Vor einem Wechsel zur externen Qdrant-Collection klärt ein kurzer Machbarkeitstest die Anmerkungen (d) und (g).
* Hybride Suche: Open WebUI kann die Vektorsuche mit einer Stichwortsuche (BM25) verbinden. Die Einstellung `ENABLE_HYBRID_SEARCH` ist standardmäßig aus [2, 3]. Ob sie bei Fragen nach Namen und Orten hilft, kann eine Messung nach der Baseline zeigen. Bei einem Fehler fällt die hybride Suche ohne Hinweis auf die reine Vektorsuche zurück [2].

Zeigt die Baseline, dass das eingebaute Chunking nicht reicht, wird diese Entscheidung durch ein neues ADR abgelöst (siehe [ADR 000](000-adrs-verwenden.md)).

### Quellen

1. Open WebUI (o. J.): Quick Start. Online-Dokumentation. URL: https://docs.openwebui.com/getting-started/quick-start (Abruf: 20.12.2026)
2. Open WebUI (o. J.): Document Settings (Admin). Online-Dokumentation. URL: https://docs.openwebui.com/features/knowledge/document-settings (Abruf: 20.12.2026)
3. Open WebUI (o. J.): Environment Variable Configuration. Online-Dokumentation. URL: https://docs.openwebui.com/reference/env-configuration (Abruf: 20.12.2026)
4. Open WebUI (o. J.): API Reference, Files & Knowledge. Online-Dokumentation. URL: https://docs.openwebui.com/reference/api/files-and-knowledge (Abruf: 20.12.2026)
5. Open WebUI (o. J.): API Reference, Completions. Online-Dokumentation. URL: https://docs.openwebui.com/reference/api/completions (Abruf: 20.12.2026)
6. Open WebUI (o. J.): External Extraction API. Online-Dokumentation. URL: https://docs.openwebui.com/features/knowledge/external-extraction (Abruf: 20.12.2026)
7. Open WebUI (o. J.): Open WebUI License. Online-Dokumentation. URL: https://docs.openwebui.com/license (Abruf: 20.12.2026)
8. Open WebUI (o. J.): API Reference, Models. Online-Dokumentation. URL: https://docs.openwebui.com/reference/api/models (Abruf: 20.12.2026)
9. Open WebUI (o. J.): Releases. GitHub-Repository. URL: https://github.com/open-webui/open-webui/releases (Abruf: 20.12.2026)
10. Yousuf, R. B.; Xu, S.; Sharma, M.; Neeser, A.; Latimer, C.; Ramakrishnan, N. (2026): Utilizing Metadata for Better Retrieval-Augmented Generation. In: 48th European Conference on Information Retrieval (ECIR 2026). arXiv-Preprint. DOI: 10.48550/arXiv.2601.11863
11. Open WebUI (o. J.): Plugin Development. Online-Dokumentation. URL: https://docs.openwebui.com/reference/plugins/ (Abruf: 20.12.2026)
12. Open WebUI (o. J.): Functions. Online-Dokumentation. URL: https://docs.openwebui.com/reference/plugins/functions (Abruf: 20.12.2026)
13. Open WebUI (o. J.): Events & Rich UI. Online-Dokumentation. URL: https://docs.openwebui.com/reference/plugins/events-and-ui (Abruf: 20.12.2026)
14. Open WebUI (o. J.): Tools. Online-Dokumentation. URL: https://docs.openwebui.com/features/tools/ (Abruf: 20.12.2026)
15. deepset (o. J.): Hayhooks, Open WebUI Integration. Online-Dokumentation. URL: https://deepset-ai.github.io/hayhooks/features/openwebui-integration (Abruf: 20.12.2026)
16. deepset (o. J.): Hayhooks, License. Online-Dokumentation, Lizenz Apache 2.0. URL: https://deepset-ai.github.io/hayhooks/about/license/ (Abruf: 20.12.2026)
17. deepset (o. J.): haystack. GitHub-Repository, Lizenz Apache 2.0. URL: https://github.com/deepset-ai/haystack (Abruf: 20.12.2026)
18. deepset (o. J.): hayhooks, Beispiel `rag_indexing_query`, Datei `query_pipeline/pipeline_wrapper.py`. GitHub-Repository. URL: https://github.com/deepset-ai/hayhooks/tree/main/examples/rag_indexing_query (Abruf: 20.12.2026)
19. Mintplex Labs (o. J.): anything-llm. GitHub-Repository, README, Lizenz MIT. URL: https://github.com/Mintplex-Labs/anything-llm (Abruf: 20.12.2026)
20. Mintplex Labs (o. J.): How to use Dockerized AnythingLLM. GitHub-Repository. URL: https://github.com/Mintplex-Labs/anything-llm/blob/master/docker/HOW_TO_USE_DOCKER.md (Abruf: 20.12.2026)
21. Mintplex Labs (o. J.): AnythingLLM Developer API, OpenAPI-Beschreibung. GitHub-Repository. URL: https://github.com/Mintplex-Labs/anything-llm/blob/master/server/swagger/openapi.json (Abruf: 20.12.2026)
22. Mintplex Labs (o. J.): Text Splitting & Chunking. Online-Dokumentation. URL: https://docs.anythingllm.com/setup/embedder-configuration/text-splitting (Abruf: 20.12.2026)
23. InfiniFlow (o. J.): ragflow. GitHub-Repository, README und `docker/README.md`, Lizenz Apache 2.0. URL: https://github.com/infiniflow/ragflow (Abruf: 20.12.2026)
24. Cinnamon (o. J.): kotaemon. GitHub-Repository, README und Commit-Verlauf, Lizenz Apache 2.0. URL: https://github.com/Cinnamon/kotaemon (Abruf: 20.12.2026)
25. LibreChat (o. J.): RAG API. Online-Dokumentation. URL: https://www.librechat.ai/docs/configuration/rag_api (Abruf: 20.12.2026)
26. Open WebUI (o. J.): FAQ, Abschnitt "Can I use Open WebUI offline, in air-gapped networks, or in extreme environments like outer space?". Online-Dokumentation. URL: https://docs.openwebui.com/faq#q-can-i-use-open-webui-offline-in-air-gapped-networks-or-in-extreme-environments-like-outer-space (Abruf: 23.12.2026)
27. Open WebUI (2026): open-webui, Version 0.14.3, Datei `backend/open_webui/main.py`, Zeile 2836. GitHub-Repository. URL: https://github.com/open-webui/open-webui/blob/v0.14.3/backend/open_webui/main.py#L2836 (Abruf: 23.12.2026)
28. Ollama (o. J.): FAQ, Abschnitt "How do I disable Ollama's cloud features?". Online-Dokumentation. URL: https://docs.ollama.com/faq#how-do-i-disable-ollama-cloud-features (Abruf: 23.12.2026)
29. Open WebUI (o. J.): Tools, Abschnitt "Native or Legacy tool calling?". Online-Dokumentation. URL: https://docs.openwebui.com/features/tools/#tool-calling-modes-default-vs-native (Abruf: 23.12.2026)
30. Open WebUI (o. J.): Built-in Tools, Abschnitt "Knowledge". Online-Dokumentation. URL: https://docs.openwebui.com/features/tools/built-in-tools#knowledge (Abruf: 23.12.2026)
31. Open WebUI (o. J.): API Reference, Tools & Runs. Online-Dokumentation. URL: https://docs.openwebui.com/reference/api/tools-and-runs (Abruf: 23.12.2026)
32. Open WebUI (o. J.): Feature Not Working, Abschnitt "The same question retrieves different sources each time". Online-Dokumentation. URL: https://docs.openwebui.com/troubleshooting/feature-not-working#the-same-question-retrieves-different-sources-each-time (Abruf: 23.12.2026)

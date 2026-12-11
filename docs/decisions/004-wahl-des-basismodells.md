---
status: proposed
date: 2026-12-10
decision-makers: BeLoor, Mystery676767
consulted: BeLoor, Mystery676767
informed: BeLoor, Mystery676767
---
# Wahl des Basismodells

## Kontext und Problemstellung

Mit [ADR 001](001-rag-statt-fine-tuning.md) ist entschieden, dass das Fachwissen per RAG bereitgestellt wird. Offen ist, welches generative Sprachmodell die Antworten aus den gefundenen Textabschnitten formuliert. Diese Frage ist auch im [Architekturentwurf](../planning/architekturentwurf.md) offen ("Hier ist zu entscheiden, welches und welche Größe").

Das Modell muss lokal auf einer RTX 4080 SUPER (16 GB VRAM) laufen, siehe [Problemverständnis](../planning/problemverstaendnis.md). Im Grafikspeicher müssen das Modell, der Kontext mit den eingefügten Textabschnitten und gegebenenfalls das Embedding-Modell gleichzeitig Platz finden.

Welches offene Sprachmodell erfüllt diese Bedingungen und beantwortet Fragen zu Local Heroes am zuverlässigsten auf Basis der Zeitungsartikel?

## Entscheidungstreiber

* Das Modell läuft quantisiert auf einer RTX 4080 SUPER (16 GB VRAM) und lässt genug Speicher für Kontext und Embedding-Modell
* Gutes Textverständnis auf Deutsch, auch wenn der Kontext OCR-Fehler enthält
* Das Modell hält sich an den Kontext. Es benennt fehlende Informationen, statt zu raten und nennt bei widersprüchlichen Quellen beide Varianten.
* Das Kontextfenster reicht für mehrere eingefügte Textabschnitte
* Das Modell läuft unter einer Lizenz, die die Nutzung im Projekt erlaubt
* Betrieb über eine verbreitete lokale Laufzeitumgebung (z. B. Ollama), damit das System langfristig wartbar bleibt
* Das Projekt untersucht ein Small Language Model. Lu et al. setzen die Obergrenze für SLMs bei 5 Mrd. Parametern [1]. Innerhalb des Projektes (ursprüngliche Aufgabestellung von Dirk) ist diese Grenze aber nicht verpflichtend

## Betrachtete Optionen

* Qwen3.5 9B
* Qwen3.5 4B
* Gemma 4 12B
* Ministral 3 14B
* EuroLLM-9B

Wie diese fünf Modelle ausgewählt wurden, steht unter [Auswahl der Optionen](#auswahl-der-optionen).

## Entscheidung

Gewählte Option: noch offen. Die Entscheidung wird nach dem Vergleichstest getroffen, der unter "Weitere Informationen" beschrieben ist.

### Konsequenzen

* Gut, weil die Wahl auf Messungen mit den eigenen Testdaten beruht und nicht nur auf allgemeinen Benchmarks
* Gut, weil der Vergleichstest gleichzeitig die Messgrundlage für die Halluzinationsrate aus ADR 001 liefert
* Gut, weil das Modell über die Laufzeitumgebung austauschbar bleibt, falls später ein besseres Modell erscheint
* Schlecht, weil der Vergleichstest vor der Entscheidung Zeit kostet
* Schlecht, weil ein späterer Modellwechsel eine erneute Evaluation erfordert

### Bestätigung

* Das gewählte Modell läuft mit der festgelegten Quantisierung und Kontextlänge vollständig im VRAM der RTX 4080 SUPER, ohne Auslagerung auf die CPU.
* Auf dem Testfragenkatalog liegt die Halluzinationsrate bei höchstens 5 % (siehe ADR 001).

## Vor- und Nachteile der Optionen

### Qwen3.5 9B

Größtes Modell der Qwen3.5-Small-Reihe, veröffentlicht im März 2026 [2].

* Gut, weil es im Intelligence Index von Artificial Analysis rund doppelt so hoch abschneidet wie die nächstbesten Modelle unter 10 Mrd. Parametern [2]
* Gut, weil es quantisiert deutlich unter 16 GB bleibt und damit viel Platz für den Kontext lässt
* Neutral, weil es multimodal ist. Bild- und Videoeingabe wird für das Projekt nicht benötigt.
* Neutral, weil die Werte aus [2] mit Thinking gemessen wurden. Der Vergleichstest läuft ohne.
* Schlecht, weil es über der SLM-Grenze von 5 Mrd. Parametern nach Lu et al. liegt [1]

### Qwen3.5 4B

Kleinere Variante derselben Modellreihe [2].

* Gut, weil es innerhalb der SLM-Definition nach Lu et al. liegt [1]
* Gut, weil es laut Artificial Analysis Modelle mit etwa doppelt so vielen Parametern übertrifft [2]
* Gut, weil es am wenigsten VRAM braucht und schnell antwortet
* Neutral, weil auch diese Werte mit Thinking gemessen wurden [2]
* Schlecht, weil kleinere Modelle mehr Kapazität verlieren. Ob es Widersprüche und fehlende Informationen zuverlässig erkennt, muss der Test zeigen.

### Gemma 4 12B

Mittelgroßes Modell der Gemma-4-Familie von Google, veröffentlicht im Juni 2026 [3].

* Gut, weil es unter Apache 2.0 lizenziert ist [3]
* Gut, weil es ein Kontextfenster von 256.000 Token hat [3]
* Gut, weil es laut Google nahe an das größere Gemma 4 26B herankommt und dabei weniger als die Hälfte des Speichers braucht [3]
* Neutral, weil die multimodalen Fähigkeiten (Bild, Audio) für das Projekt nicht benötigt werden
* Schlecht, weil es mehr VRAM als die 9B-Modelle belegt und weniger Platz für den Kontext bleibt

### Ministral 3 14B

Größtes Modell der Ministral-3-Reihe von Mistral AI. Die Reihe gibt es in den Größen 3B, 8B und 14B, jeweils als Base-, Instruct- und Reasoning-Variante [4]. Getestet wird die Instruct-Variante.

* Gut, weil das Modell unter Apache 2.0 lizenziert ist und ein Kontextfenster von 256.000 Token hat [4, 9]
* Gut, weil die Modellkarte Deutsch ausdrücklich als unterstützte Sprache nennt [9]
* Gut, weil die Instruct-Variante in den Benchmarks des Herstellers (Arena Hard, WildBench, MATH) vor Qwen3 14B und Gemma 3 12B liegt [4]
* Neutral, weil die Vergleiche des Herstellers gegen die Vorgängergenerationen von Qwen und Gemma laufen
* Schlecht, weil die Gewichte in Q4_K_M 8,24 GB groß sind [10]. Für Kontext und Embedding-Modell bleibt weniger Platz als bei den kleineren Optionen.

### EuroLLM-9B

Vollständig offenes Modell eines europäischen Forschungskonsortiums, trainiert für alle 24 Amtssprachen der EU. Im Februar 2026 wurde eine verbesserte Version veröffentlicht [5].

* Gut, weil Deutsch zu den Schwerpunktsprachen gehört [5]
* Gut, weil neben den Gewichten auch Trainingsdaten und Code offen sind [5]. Das passt zu einem wissenschaftlichen Projekt.
* Neutral, weil die Verfügbarkeit in Ollama noch geprüft werden muss
* Schlecht, weil es nicht auf allgemeine Leistungsfähigkeit optimiert ist. Wie es im Vergleich zu Qwen3.5 und Gemma 4 abschneidet, muss der Test zeigen.

## Weitere Informationen

### Auswahl der Optionen

Die fünf Optionen sind eine Vorauswahl. Den ganzen Markt haben wir nicht verglichen. Welches Modell gewählt wird, entscheidet der Vergleichstest.

Für alle fünf Modelle gelten dieselben Bedingungen aus den Entscheidungstreibern:

* Die Lizenz erlaubt die Nutzung im Projekt. Alle fünf stehen unter Apache 2.0 [4, 6, 7, 8, 11].
* Laut Modellkarte kann das Modell mehrere Sprachen. Ministral 3 und EuroLLM-9B nennen Deutsch ausdrücklich [9, 11]. Qwen3.5 und Gemma 4 nennen nur Zahlen. Qwen3.5 unterstützt 201 Sprachen und Dialekte [6, 7]. Gemma 4 unterstützt über 35 Sprachen und wurde mit über 140 trainiert [8]. Wie gut ihr Deutsch ist, zeigt erst der Test.
* Die quantisierten Gewichte belegen höchstens gut die Hälfte des VRAM. Beim größten Modell, Ministral 3 14B, sind sie in Q4_K_M 8,24 GB groß [10]. Die anderen Modelle haben weniger Parameter [6, 7, 8, 11]. Ob der Rest für Kontext und Embedding-Modell reicht, misst der Test.

Von jeder Modellreihe wird die neueste Generation getestet, die es mit höchstens 14 Mrd. Parametern gibt (Stand 10.12.2026). Davon kommt jeweils die größte Variante in den Test. Aus der Qwen3.5-Reihe kommt zusätzlich die 4B-Variante dazu. Kleinere Größen der anderen Reihen wurden nicht aufgenommen, damit der Test bei fünf Modellen bleibt.

Jedes Modell ist aus einem eigenen Grund dabei:

* Qwen3.5 9B hatte im März 2026 im Intelligence Index von Artificial Analysis den höchsten Wert unter den Modellen mit weniger als 10 Mrd. Parametern [2].
* Qwen3.5 4B liegt als einzige der fünf Optionen unter der SLM-Grenze von 5 Mrd. Parametern nach Lu et al. [1]. Unter den Modellen dieser Größe hatte es im März 2026 im selben Index den höchsten Wert [2].
* Gemma 4 12B kommt laut Google nahe an das mehr als doppelt so große Gemma 4 26B heran und braucht weniger als die Hälfte des Speichers [3].
* Ministral 3 14B nennt Deutsch ausdrücklich als unterstützte Sprache [9]. In den Benchmarks des Herstellers liegt die Instruct-Variante vor Qwen3 14B und Gemma 3 12B [4].
* EuroLLM-9B wurde für die 24 Amtssprachen der EU trainiert [5].

Die Modelle haben zwischen 4 und 14 Mrd. Parameter. So zeigt der Test auch, ob ein kleineres Modell reicht.

Nicht dabei sind:

* gpt-oss-20b, weil es ein Reasoning-Modell ist. Modellkarte und Ollama-Dokumentation nennen nur die Stufen low, medium und high [12, 14]. Mit 21 Mrd. Parametern ist es außerdem deutlich größer als die fünf Optionen [12].
* K2 Horizon 7B, weil es ebenfalls ein Reasoning-Modell ist. Die Modellkarte rät von den niedrigen Stufen ab und gibt als Sprache nur Englisch an [13].

Ein Modell außerhalb dieser Auswahl kann besser sein, deshalb lässt sich der Vergleichstest lässt sich  mit diesem Modell wiederholen.

### Vorgehen beim Vergleichstest

Die Modelle werden getestet, bevor das Retrieval existiert. Zu jeder Frage aus dem Testfragenkatalog wird die im Feld `quelle` angegebene Seite direkt in den Prompt gegeben. So wird nur die Fähigkeit des Modells gemessen, nicht die Qualität des Retrievals.

* Alle Modelle laufen mit derselben Quantisierung, demselben Prompt und derselben Laufzeitumgebung
* Alle Modelle laufen ohne Thinking. Bei Qwen3.5 ist Thinking standardmäßig an und wird abgeschaltet [6, 7].
* Auswertung getrennt nach Kategorien des Fragenkatalogs, besonders `widerspruch`, `nicht_beantwortbar` und `weltwissen_abgrenzung`
* Zusätzlich gemessen werden VRAM-Bedarf und Antwortgeschwindigkeit (Token pro Sekunde)

Nach dem Test werden die Ergebnisse hier ergänzt, die Option gewählt und der Status auf `accepted` gesetzt.

Die Wahl der Laufzeitumgebung (z. B. Ollama) wird in einem eigenen ADR festgehalten.

### Quellen

1. Lu, Z.; Li, X.; Cai, D.; Yi, R.; Liu, F.; Zhang, X.; Lane, N. D.; Xu, M. (2024): Small Language Models: Survey, Measurements, and Insights. arXiv-Preprint. DOI: 10.48550/arXiv.2409.15790
2. Artificial Analysis (2026): Qwen3.5 small models: Everything you need to know. https://artificialanalysis.ai/articles/qwen3-5-small-models (18.11.2026)
3. Google (2026): Introducing Gemma 4 12B: a unified, encoder-free multimodal model. https://blog.google/innovation-and-ai/technology/developers-tools/introducing-gemma-4-12B/ (18.11.2026)
4. Mistral AI (2026): Ministral 3. arXiv-Preprint. DOI: 10.48550/arXiv.2601.08584
5. Moura Ramos, M.; Alves, D. M.; Gisserot-Boukhlef, H.; Alves, J.; Martins, P. H.; Fernandes, P.; Pombal, J.; Guerreiro, N. M.; Rei, R.; Boizard, N.; Farajian, A.; Klimaszewski, M.; de Souza, J. G. C.; Haddow, B.; Yvon, F.; Colombo, P.; Birch, A.; Martins, A. F. T. (2026): EuroLLM-22B: Technical Report. arXiv-Preprint. DOI: 10.48550/arXiv.2602.05879
6. Qwen Team, Alibaba Cloud (o. J.): Qwen3.5-9B. Modellkarte. https://huggingface.co/Qwen/Qwen3.5-9B (10.12.2026)
7. Qwen Team, Alibaba Cloud (o. J.): Qwen3.5-4B. Modellkarte. https://huggingface.co/Qwen/Qwen3.5-4B (10.12.2026)
8. Google DeepMind (o. J.): gemma-4-12B-it. Modellkarte. https://huggingface.co/google/gemma-4-12B-it (10.12.2026)
9. Mistral AI (o. J.): Ministral 3 14B Instruct 2512. Modellkarte. https://huggingface.co/mistralai/Ministral-3-14B-Instruct-2512 (10.12.2026)
10. Mistral AI (o. J.): Ministral-3-14B-Instruct-2512-GGUF. Modell-Repository. https://huggingface.co/mistralai/Ministral-3-14B-Instruct-2512-GGUF (10.12.2026)
11. UTTER Project (o. J.): EuroLLM-9B-Instruct-2512. Modellkarte. https://huggingface.co/utter-project/EuroLLM-9B-Instruct-2512 (10.12.2026)
12. OpenAI (o. J.): gpt-oss-20b. Modellkarte. https://huggingface.co/openai/gpt-oss-20b (10.12.2026)
13. Institute of Foundation Models (o. J.): K2-Horizon-7B. Modellkarte. https://huggingface.co/IFM/K2-Horizon-7B (10.12.2026)
14. Ollama (o. J.): Thinking. Online-Dokumentation. https://docs.ollama.com/capabilities/thinking (10.12.2026)

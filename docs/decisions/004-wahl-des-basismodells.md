---
status: accepted
date: 2026-12-16
decision-makers: BeLoor, Mystery676767
consulted: BeLoor, Mystery676767
informed: BeLoor, Mystery676767
---
# Wahl des Basismodells

## Kontext und Problemstellung

Mit [ADR 001](001-rag-statt-fine-tuning.md) ist entschieden, dass das Fachwissen per RAG bereitgestellt wird. Offen ist, welches generative Sprachmodell die Antworten aus den gefundenen Textabschnitten formuliert.

Das Modell muss lokal auf einer RTX 4080 SUPER (16 GB VRAM) laufen, siehe [Problemverständnis](../planning/problemverstaendnis.md). Im Grafikspeicher müssen das Modell, der Kontext mit den eingefügten Textabschnitten und gegebenenfalls das Embedding-Modell gleichzeitig Platz finden.

Welches offene Sprachmodell erfüllt diese Bedingungen und beantwortet Fragen zu Local Heroes am zuverlässigsten auf Basis der Zeitungsartikel?

## Entscheidungstreiber

* Das Modell läuft quantisiert auf einer RTX 4080 SUPER (16 GB VRAM) und lässt genug Speicher für Kontext und Embedding-Modell
* Gutes Textverständnis auf Deutsch, auch wenn der Kontext OCR-Fehler enthält
* Das Modell hält sich an den Kontext. Es benennt fehlende Informationen, anstatt zu raten, und nennt bei widersprüchlichen Quellen beide Varianten.
* Das Kontextfenster reicht für mehrere eingefügte Textabschnitte
* Das Modell läuft unter einer Lizenz, die die Nutzung im Projekt erlaubt
* Betrieb über eine verbreitete lokale Laufzeitumgebung (z. B. Ollama), damit das System langfristig wartbar bleibt
* Das Projekt untersucht ein Small Language Model. Lu et al. setzen die Obergrenze für SLMs bei 5 Mrd. Parametern [1]. Innerhalb des Projektes (ursprüngliche Aufgabenstellung von Dirk) ist diese Grenze aber nicht verpflichtend.

## Betrachtete Optionen

* Qwen3.5 9B
* Qwen3.5 4B
* Gemma 4 12B
* Ministral 3 14B
* EuroLLM-9B

Wie diese fünf Modelle ausgewählt wurden, steht unter [Auswahl der Optionen](#auswahl-der-optionen).

## Entscheidung

Gewählte Option: Gemma 4 12B, weil es im [Vergleichstest](#ergebnis-des-vergleichstests-16122026) als einziges Modell unter 5 % Halluzinationen bleibt (3,0 %) und bei den Punkten fast gleichauf mit dem besten Modell liegt (0,90 zu 0,92).

### Konsequenzen

* Gut, weil die Wahl auf Messungen mit den eigenen Testdaten beruht und nicht nur auf allgemeinen Benchmarks
* Gut, weil der Vergleichstest gleichzeitig die Messgrundlage für die Halluzinationsrate aus ADR 001 liefert
* Gut, weil das Modell über die Laufzeitumgebung austauschbar bleibt, falls später ein besseres Modell erscheint
* Schlecht, weil Gemma 4 12B mehr VRAM belegt als die kleineren Optionen und damit weniger Platz für Kontext und Embedding-Modell bleibt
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
* Schlecht, weil seine Halluzinationsrate im Vergleichstest mit 15,2 % deutlich über der Grenze von 5 % liegt

### Gemma 4 12B

Mittelgroßes Modell der Gemma-4-Familie von Google, veröffentlicht im Juni 2026 [3].

* Gut, weil es unter Apache 2.0 lizenziert ist [3]
* Gut, weil es ein Kontextfenster von 256.000 Token hat [8]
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
* Schlecht, weil es im Vergleichstest die niedrigste Punktzahl (0,81) und die höchste Halluzinationsrate (19,7 %) hat

## Weitere Informationen

### Auswahl der Optionen

Die fünf Optionen sind eine Vorauswahl. Den ganzen Markt haben wir nicht verglichen, und welches Modell gewählt wird, entscheidet der Vergleichstest.

Für alle fünf Modelle gelten dieselben Bedingungen aus den Entscheidungstreibern:

* Die Lizenz erlaubt die Nutzung im Projekt. Alle fünf stehen unter Apache 2.0 [4, 6, 7, 8, 11].
* Laut Modellkarte kann das Modell mehrere Sprachen. Ministral 3 und EuroLLM-9B nennen Deutsch ausdrücklich [9, 11]. Qwen3.5 und Gemma 4 nennen nur Zahlen. Qwen3.5 unterstützt 201 Sprachen und Dialekte [6, 7]. Gemma 4 unterstützt über 35 Sprachen und wurde mit über 140 trainiert [8].
* Die quantisierten Gewichte belegen höchstens gut die Hälfte des VRAM. Beim größten Modell, Ministral 3 14B, sind sie in Q4_K_M 8,24 GB groß [10]. Die anderen Modelle haben weniger Parameter [6, 7, 8, 11].

Von jeder Modellreihe wird die neueste Generation getestet, die es mit höchstens 14 Mrd. Parametern gibt (Stand 10.12.2026). Davon kommt jeweils die größte Variante in den Test. Aus der Qwen3.5-Reihe kommt zusätzlich die 4B-Variante dazu. Kleinere Größen der anderen Reihen wurden nicht aufgenommen, damit der Test bei fünf Modellen bleibt.

Jedes Modell ist aus einem eigenen Grund dabei:

* Qwen3.5 9B hatte im März 2026 im Intelligence Index von Artificial Analysis den höchsten Wert unter den Modellen mit weniger als 10 Mrd. Parametern [2].
* Qwen3.5 4B liegt als einzige der fünf Optionen unter der SLM-Grenze von 5 Mrd. Parametern nach Lu et al. [1]. Unter den Modellen dieser Größe hatte es im März 2026 im selben Index den höchsten Wert [2].
* Gemma 4 12B kommt laut Google nahe an das mehr als doppelt so große Gemma 4 26B heran und braucht weniger als die Hälfte des Speichers [3].
* Ministral 3 14B nennt Deutsch ausdrücklich als unterstützte Sprache [9]. In den Benchmarks des Herstellers liegt die Instruct-Variante vor Qwen3 14B und Gemma 3 12B [4].
* EuroLLM-9B wurde für die 24 Amtssprachen der EU trainiert [5].

Die Modelle haben zwischen 4 und 14 Mrd. Parameter. Auf diese Weise zeigt der Test auch, ob ein kleineres Modell reicht.

Ein Modell außerhalb dieser Auswahl kann besser sein, deshalb lässt sich der Vergleichstest mit anderen Modellen wiederholen.

### Vorgehen beim Vergleichstest

Die Modelle werden getestet, bevor das Retrieval final existiert. Zu jeder Frage aus dem Testfragenkatalog werden die im Feld "quelle" angegebenen Seiten in den Prompt gegeben, so wie die Texterkennung sie vorläufig erfasst hat. Die Texte werden nicht perfekt erfasst sein, aber damit muss das Modell im laufenden Betrieb auch fertig werden.

* Alle Modelle laufen mit derselben Quantisierung, demselben Prompt und derselben Laufzeitumgebung
* Alle Modelle laufen ohne Thinking. Bei Qwen3.5 ist Thinking standardmäßig an [6, 7]. Bei Qwen3.5 und Gemma 4 wird es mit der Einstellung "think: false" abgeschaltet [12]. Ministral 3 Instruct und EuroLLM-9B haben kein Thinking.
* Zusätzlich gemessen werden VRAM-Bedarf und Antwortgeschwindigkeit (Token pro Sekunde)

Testbedingungen:

* Laufzeitumgebung ist Ollama 0.40.22 im Container. Alle Modelle laufen in Q4_K_M mit Temperatur 0, festem Seed, 16.384 Token Kontextlänge und höchstens 1.024 Token je Antwort. Skripte, Prompt und Einstellungen liegen in experiments/basemodel/.
* Vier der fünf nicht beantwortbaren Fragen (q061, q063, q064, q066) haben keine passende Seite im Korpus. Dort geht eine thematisch nahe, aber unpassende Seite als Kontext mit.
* EuroLLM-9B gibt es nicht in der Ollama-Bibliothek. Getestet wurde deshalb die Community-Quantisierung von mradermacher auf Hugging Face.
* Ministral 3 antwortet trotz Temperatur 0 und festem Seed nicht reproduzierbar. Zwischen den Läufen vom 13.12.2026 und 14.12.2026 wichen 19 von 66 Antworten ab. Bewertet wurde der Lauf vom 14.12.2026. Die anderen vier Modelle antworteten in beiden Läufen wortgleich.
* Die 330 Antworten wurden blind nach dem Bewertungsschema in experiments/basemodel/bewertungsschema.md bewertet
* Ergebnisdateien und Bewertungen liegen lokal unter data/modeltests_output/ und sind nicht Teil des Repositorys.

Die Wahl der Laufzeitumgebung (z. B. Ollama) kann in einem eigenen ADR festgehalten werden.

### Ergebnis des Vergleichstests (16.12.2026)

Gemma 4 12B gewinnt den Vergleichstest. Als einziges Modell bleibt es mit seiner Halluzinationsrate unter 5 %. Bei der Punktzahl liegt es gemeinsam mit Ministral 3 14B auf dem zweiten Platz, knapp hinter Qwen3.5 9B. Qwen3.5 4B, das einzige Modell unter 5 Mrd. Parametern, beantwortet ähnlich viele Fragen richtig. Seine Halluzinationsrate ist mit 15,2 % aber fünfmal so hoch. EuroLLM-9B schneidet am schlechtesten ab, mit der niedrigsten Punktzahl und der höchsten Halluzinationsrate.

Die Ergebnisse sind mit Einschränkungen zu lesen. Die 3,0 % entsprechen 2 von 66 Antworten und der Abstand zu Ministral 3 14B (5 von 66) kann deshalb auch Zufall sein. Bei widersprüchlichen Quellen schneidet Gemma 4 12B mit 0,75 Punkten schwächer ab als Qwen3.5 9B mit 0,88 (8 Fragen). Außerdem bekamen die Modelle die passenden Seiten vorgegeben, daher sollte die Halluzinationsrate mit dem fertigen Retrieval erneut gemessen werden.

| Modell         | richtig | teilweise | falsch | Punkte | Halluzinationsrate | ≤ 5 % | Token/s | VRAM     |
|----------------|---------|-----------|--------|--------|--------------------|-------|---------|----------|
| qwen3.5-9b     | 58      | 6         | 2      | 0,92   | 12,1 %             | nein  | 99,6    | 6,9 GiB  |
| gemma4-12b ¹   | 54      | 11        | 1      | 0,90   | 3,0 %              | ja    | 145,9   | 9,2 GiB  |
| ministral3-14b | 54      | 11        | 1      | 0,90   | 7,6 %              | nein  | 70,1    | 11,3 GiB |
| qwen3.5-4b     | 52      | 13        | 1      | 0,89   | 15,2 %             | nein  | 152,6   | 4,4 GiB  |
| eurollm-9b     | 45      | 17        | 4      | 0,81   | 19,7 %             | nein  | 101,1   | 8,1 GiB  |

- Punkte = (richtig + 0,5 × teilweise) / Anzahl bewerteter Antworten
- Halluzinationsrate = Anteil der bewerteten Antworten mit Halluzination; ≤ 5 % ist das Kriterium aus ADR 001
- Token/s im Mittel über alle Fragen, VRAM = Zuwachs laut nvidia-smi (max_gpu_modell_mib)
- ¹ Token/s mit Speculative Decoding (MTP), ohne etwa 66 Token/s

### Nachtrag: Rücksprache mit Dirk vom 18.12.2026

Ergänzt am 22.12.2026.

Dirk hat per Mail bestätigt, dass "Small Language Model" im Projekt funktional gemeint ist: ein Modell, das auf die Dokumente zum Wettbewerb spezialisiert ist. Die Grenze von 5 Mrd. Parametern nach Lu et al. [1] ist für das Projekt nicht bindend. Gemma 4 12B bleibt das gewählte Modell.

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
12. Ollama (o. J.): Thinking. Online-Dokumentation. https://docs.ollama.com/capabilities/thinking (10.12.2026)
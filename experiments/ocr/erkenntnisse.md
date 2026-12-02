# Erkenntnisse aus den OCR Tests

# Depedencies die beim Aufsetzen noch direkt mit installiert werden sollten

- die gewählte OCR-Engine (bspw. Tesseract)
- python3
- poppler-utils

# Erster Testrun

- Bearbeitungszeit war relativ lang
- Ausgabe erkennt das meiste vom Text schon gut aber hat Probleme mit dem Layout
- Ursache:
    - PNG Konvertierung nimmt sehr viel Zeit
    - Keine Layouterkennung und nur reines Tesseract

# Nächste Schritte

- Test mit Tesseract + Docling
- (optional) Konvertierung optimieren für schnellere Laufzeit
"""Prüft die Zuordnung Quelle -> OCR-Datei. Start: python3 -m experiments.basemodel.test_quellen"""
import tempfile
from pathlib import Path

from experiments.basemodel.run_modelltest import quellen


def test_quellen():
    with tempfile.TemporaryDirectory() as d:
        ordner = Path(d)
        for name in ("LH200020261023_001-Kopie_S1.md", "LH200020261023_001-Kopie_S11.md",
                     "LH200720261022_002-kopie_S5.md"):
            (ordner / name).write_text("x")

        # mehrere Quellen, Kopie/kopie, S1 darf nicht S11 treffen
        assert quellen("LH2000_001 S.1; LH2007_002 S.5", ordner) == [
            ("LH2000_001 S.1", ordner / "LH200020261023_001-Kopie_S1.md"),
            ("LH2007_002 S.5", ordner / "LH200720261022_002-kopie_S5.md"),
        ]
        # fehlende Seite und Freitext statt Quelle
        assert quellen("LH2000_001 S.11;LH2000_001 S.2", ordner) == [
            ("LH2000_001 S.11", ordner / "LH200020261023_001-Kopie_S11.md"),
            ("LH2000_001 S.2", None),
        ]
        assert quellen("nicht im Korpus", ordner) == [("nicht im Korpus", None)]

        # nicht eindeutig (zwei Dateien zur selben Seite) zählt als fehlend
        (ordner / "LH200020261024_001-kopie_S1.md").write_text("x")
        assert quellen("LH2000_001 S.1", ordner) == [("LH2000_001 S.1", None)]


if __name__ == "__main__":
    test_quellen()
    print("ok")

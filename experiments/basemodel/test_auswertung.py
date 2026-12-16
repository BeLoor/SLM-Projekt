"""Prüft die Logik von Bewertung und Auswertung. Start: python3 -m experiments.basemodel.test_auswertung"""
import tempfile
from pathlib import Path

from experiments.basemodel.auswerten import kategorien_sortiert, kennzahlen, unbewertet, zusammenfuehren
from experiments.basemodel.bewerten import (letzte_zeilen, neueste_ergebnisdateien, parse_eingabe,
                                            reihenfolge, teil_von)


def zeile(bewerter, id, modell, korrektheit="richtig", hall=False, datei=None):
    return {"bewerter": bewerter, "id": id, "modell_key": modell,
            "ergebnisdatei": datei or f"{modell}_2026-12-14_13-30.json",
            "korrektheit": korrektheit, "halluzination": hall, "anmerkung": ""}


def test_letzte_zeile_gilt():
    zeilen = [zeile("jonas", "q001", "a", "richtig"), zeile("jonas", "q001", "b", "falsch"),
              zeile("jonas", "q001", "a", "teilweise")]
    letzte = letzte_zeilen(zeilen)
    assert len(letzte) == 2
    assert letzte[("q001", "a")]["korrektheit"] == "teilweise"


def test_doppelbewertung_und_veraltet():
    aktuell = {"a": "a_2026-12-14_13-30.json", "b": "b_2026-12-14_13-30.json"}
    je_datei = {
        "jonas.jsonl": [zeile("jonas", "q001", "a", "richtig"),
                        zeile("jonas", "q002", "b", datei="b_2026-12-13_22-17.json")],
        "anna.jsonl": [zeile("anna", "q001", "a", "falsch"),
                       zeile("anna", "q003", "b")],
    }
    gueltig, doppelt, veraltet = zusammenfuehren(je_datei, aktuell)
    assert gueltig[("q001", "a")]["bewerter"] == "jonas"  # alphabetisch letzte Datei zählt
    assert len(doppelt) == 1 and [z["bewerter"] for z in doppelt[0]] == ["anna", "jonas"]
    assert [z["id"] for z in veraltet] == ["q002"]
    assert set(gueltig) == {("q001", "a"), ("q003", "b")}


def test_kennzahlen():
    urteile = [zeile("j", "q001", "a", "richtig"), zeile("j", "q002", "a", "teilweise", hall=True),
               zeile("j", "q003", "a", "falsch"), zeile("j", "q004", "a", "richtig")]
    k = kennzahlen(urteile)
    assert (k["richtig"], k["teilweise"], k["falsch"], k["n"]) == (2, 1, 1, 4)
    assert k["punkte"] == 2.5 / 4
    assert k["halluzinationsrate"] == 0.25
    assert kennzahlen([])["punkte"] is None


def test_teil():
    assert [teil_von(i) for i in ("q001", "q002", "q023", "q066")] == [1, 2, 1, 2]


def test_reihenfolge():
    keys = ["e", "a", "c", "b", "d"]
    ids = [f"q{n:03d}" for n in range(1, 67)]
    erste = [reihenfolge(i, keys) for i in ids]
    assert erste == [reihenfolge(i, list(reversed(keys))) for i in ids]  # fest, unabhängig von Eingabereihenfolge
    assert all(sorted(r) == sorted(keys) for r in erste)
    assert len({tuple(r) for r in erste}) > 1


def test_unbewertet():
    gueltig = {("q001", "a"): {}, ("q002", "a"): {}, ("q002", "b"): {}}
    assert unbewertet(["q001", "q002", "q003", "q004"], ["a", "b"], gueltig) == {
        1: [("q001", 1), ("q003", 2)], 2: [("q004", 2)]}


def test_kategorien_sortiert():
    assert kategorien_sortiert({"temporal", "widerspruch", "aggregation", "weltwissen_abgrenzung",
                                "nicht_beantwortbar"}) == [
        "widerspruch", "nicht_beantwortbar", "weltwissen_abgrenzung", "aggregation", "temporal"]


def test_parse_eingabe():
    assert parse_eingabe("rn") == ("richtig", False, "")
    assert parse_eingabe(" TJ 1600 Bands erfunden ") == ("teilweise", True, "1600 Bands erfunden")
    assert parse_eingabe("fn") == ("falsch", False, "")
    for falsch in ("", "r", "rx", "xn", "rnx", "richtig"):
        assert parse_eingabe(falsch) is None, falsch


def test_neueste_ergebnisdateien():
    with tempfile.TemporaryDirectory() as d:
        ordner = Path(d)
        (ordner / "archiv").mkdir()
        for name in ("qwen3.5-4b_2026-12-13_22-15.json", "qwen3.5-4b_2026-12-14_13-26.json",
                     "archiv/qwen3.5-4b_2026-12-15_09-00.json", "qwen3.5-9b_2026-12-14_13-27.json",
                     "qwen3.5-4b_2026-12-14_13-26.json.bak"):
            (ordner / name).write_text("{}")
        assert neueste_ergebnisdateien(ordner, ["qwen3.5-4b", "qwen3.5-9b", "eurollm-9b"]) == {
            "qwen3.5-4b": ordner / "qwen3.5-4b_2026-12-14_13-26.json",
            "qwen3.5-9b": ordner / "qwen3.5-9b_2026-12-14_13-27.json",
            "eurollm-9b": None,
        }


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
    print("ok")

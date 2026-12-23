"""Auswertung der manuellen Bewertungen aus dem Vergleichstest (ADR 004).

Start aus dem Repo-Root:
    python3 -m experiments.basemodel.auswerten
"""
from datetime import datetime
from pathlib import Path

import yaml

from experiments.basemodel.bewerten import HIER, lade_daten, lade_jsonl, letzte_zeilen, teil_von

KATEGORIEN_ZUERST = ["widerspruch", "nicht_beantwortbar", "weltwissen_abgrenzung"]
HOCH = "¹²³⁴⁵⁶⁷⁸⁹"
GRENZE_HALLUZINATION = 0.05  # ADR 001: höchstens 5 % Halluzinationen


def zusammenfuehren(je_datei: dict[str, list[dict]], aktuell: dict[str, str]):
    """Führt die Bewertungsdateien zusammen.

    Je Datei gilt die letzte Zeile je (id, modell_key). Bewertungen zu einer anderen als der aktuellen
    Ergebnisdatei zählen nicht (veraltet). Bewerten mehrere Dateien dieselbe Antwort, zählt die aus der
    alphabetisch letzten Datei.
    Rückgabe: (gültig je (id, modell_key), Liste der Doppelbewertungen in Dateireihenfolge, veraltete Zeilen).
    """
    alle, veraltet = {}, []
    for name in sorted(je_datei):
        for s, z in letzte_zeilen(je_datei[name]).items():
            if z["ergebnisdatei"] == aktuell.get(z["modell_key"]):
                alle.setdefault(s, []).append(z)
            else:
                veraltet.append(z)
    return {s: zs[-1] for s, zs in alle.items()}, [zs for zs in alle.values() if len(zs) > 1], veraltet


def kennzahlen(urteile: list[dict]) -> dict:
    n = len(urteile)
    k = {w: sum(z["korrektheit"] == w for z in urteile) for w in ("richtig", "teilweise", "falsch")}
    k["n"] = n
    k["punkte"] = (k["richtig"] + 0.5 * k["teilweise"]) / n if n else None
    k["halluzinationsrate"] = sum(z["halluzination"] for z in urteile) / n if n else None
    return k


def unbewertet(frage_ids: list[str], modell_keys: list[str], gueltig: dict) -> dict[int, list[tuple[str, int]]]:
    """Je Teil die Fragen mit unbewerteten Antworten und deren Anzahl."""
    offen = {1: [], 2: []}
    for i in frage_ids:
        n = sum((i, k) not in gueltig for k in modell_keys)
        if n:
            offen[teil_von(i)].append((i, n))
    return offen


def kategorien_sortiert(kategorien) -> list[str]:
    return [k for k in KATEGORIEN_ZUERST if k in kategorien] + sorted(set(kategorien) - set(KATEGORIEN_ZUERST))


def zahl(x, stellen: int = 2) -> str:
    return "–" if x is None else f"{x:.{stellen}f}".replace(".", ",")


def tabelle(kopf: list[str], zeilen: list[list[str]]) -> list[str]:
    breiten = [max(len(z[i]) for z in [kopf] + zeilen) for i in range(len(kopf))]
    def fmt(z):
        return "| " + " | ".join(t.ljust(b) for t, b in zip(z, breiten)) + " |"
    return [fmt(kopf), "|" + "|".join("-" * (b + 2) for b in breiten) + "|"] + [fmt(z) for z in zeilen]


def ja_nein(b: bool) -> str:
    return "ja" if b else "nein"


def main():
    cfg = yaml.safe_load((HIER / "modelle.yaml").read_text(encoding="utf-8"))
    fragen, dateien, ergebnisse = lade_daten(cfg)
    keys = list(cfg["modelle"])
    aktuell = {k: p.name for k, p in dateien.items()}
    kategorie = {f["id"]: f["kategorie"] for f in fragen}
    bew_dateien = sorted((Path(cfg["ausgabe_ordner"]) / "bewertungen").glob("*.jsonl"))
    gueltig, doppelt, veraltet = zusammenfuehren({p.name: lade_jsonl(p) for p in bew_dateien}, aktuell)
    offen = unbewertet([f["id"] for f in fragen], keys, gueltig)
    urteile = {k: [gueltig[(f["id"], k)] for f in fragen if (f["id"], k) in gueltig] for k in keys}
    gesamt = len(fragen) * len(keys)
    n_bewertet = sum(len(u) for u in urteile.values())
    vollstaendig = n_bewertet == gesamt

    z = []
    if not vollstaendig:
        z += [f"**UNVOLLSTÄNDIG**: {n_bewertet} von {gesamt} Antworten bewertet", ""]
    z += ["# Auswertung Vergleichstest Basismodelle (ADR 004)", "",
          f"- Erstellt: {datetime.now():%d.%m.%Y %H:%M}",
          f"- Ergebnisdateien: {', '.join(p.name for p in dateien.values())}",
          f"- Bewertungsdateien: {', '.join(p.name for p in bew_dateien) or 'keine'}",
          f"- Stand: {'vollständig' if vollstaendig else 'UNVOLLSTÄNDIG'}, {n_bewertet} von {gesamt} Antworten bewertet",
          "", "## Prüfungen", ""]
    for teil in (1, 2):
        liste = ", ".join(f"{i} ({n})" for i, n in offen[teil]) or "keine"
        z.append(f"- Unbewertet Teil {teil} ({'ungerade' if teil == 1 else 'gerade'}), Frage (Anzahl Antworten): {liste}")
    z.append(f"- Doppelt bewertet: {'keine' if not doppelt else str(len(doppelt)) + ', gezählt wird die aus der alphabetisch letzten Datei'}")
    for zs in doppelt:
        z.append(f"    - {zs[0]['id']} / {zs[0]['modell_key']}: " + " | ".join(
            f"{b['bewerter']}: {b['korrektheit']}, Halluzination {ja_nein(b['halluzination'])}" for b in zs)
            + f" → gezählt: {zs[-1]['bewerter']}")
    z.append(f"- Bewertungen zu nicht aktuellen Ergebnisdateien (zählen nicht): {len(veraltet) or 'keine'}")
    for b in veraltet:
        z.append(f"    - WARNUNG {b['bewerter']}, {b['id']} / {b['modell_key']}: bewertet {b['ergebnisdatei']},"
                 f" aktuell {aktuell.get(b['modell_key'], 'kein Modell in modelle.yaml')}")

    m = {k: kennzahlen(urteile[k]) for k in keys}
    reihe = sorted(keys, key=lambda k: (m[k]["punkte"] is None, -(m[k]["punkte"] or 0)))
    fussnoten, namen = [], {}
    for k in reihe:
        namen[k] = k
        if cfg["modelle"][k].get("hinweis"):
            namen[k] += " " + HOCH[len(fussnoten)]
            fussnoten.append(f"{HOCH[len(fussnoten)]} {cfg['modelle'][k]['hinweis']}")
    zeilen = []
    for k in reihe:
        rate = m[k]["halluzinationsrate"]
        mib = ergebnisse[k].get("max_gpu_modell_mib")
        zeilen.append([namen[k], str(m[k]["richtig"]), str(m[k]["teilweise"]), str(m[k]["falsch"]),
                       zahl(m[k]["punkte"]), "–" if rate is None else zahl(100 * rate, 1) + " %",
                       "–" if rate is None else ja_nein(rate <= GRENZE_HALLUZINATION),
                       zahl(ergebnisse[k].get("mittel_token_pro_s"), 1), "–" if mib is None else zahl(mib / 1024, 1) + " GiB"])
    z += ["", "## Ergebnis je Modell", ""]
    z += tabelle(["Modell", "richtig", "teilweise", "falsch", "Punkte", "Halluzinationsrate", "≤ 5 %", "Token/s", "VRAM"],
                 zeilen)
    z += ["", "- Punkte = (richtig + 0,5 × teilweise) / Anzahl bewerteter Antworten",
          "- Halluzinationsrate = Anteil der bewerteten Antworten mit Halluzination; ≤ 5 % ist das Kriterium aus ADR 001",
          "- Token/s im Mittel über alle Fragen, VRAM = Zuwachs laut nvidia-smi (max_gpu_modell_mib)"]
    z += [f"- {f}" for f in fussnoten]

    kats = kategorien_sortiert(set(kategorie.values()))
    zeilen = []
    for k in reihe:
        zelle = []
        for kat in kats:
            km = kennzahlen([u for u in urteile[k] if kategorie[u["id"]] == kat])
            zelle.append("–" if km["n"] == 0 else f"{zahl(km['punkte'])} (n={km['n']})")
        zeilen.append([namen[k]] + zelle)
    z += ["", "## Punkte nach Kategorie", ""] + tabelle(["Modell"] + kats, zeilen)

    z += ["", "## Anmerkungen"]
    for k in reihe:
        mit = [u for u in urteile[k] if u["anmerkung"]]
        z += ["", f"### {k}", ""] + ([f"- {u['id']} ({u['korrektheit']}, Halluzination {ja_nein(u['halluzination'])}):"
                                      f" {u['anmerkung']}" for u in mit] or ["keine"])

    text = "\n".join(z) + "\n"
    print(text)
    ziel = Path(cfg["ausgabe_ordner"]) / "auswertung.md"
    ziel.write_text(text, encoding="utf-8")
    print(f"Gespeichert: {ziel}")


if __name__ == "__main__":
    main()

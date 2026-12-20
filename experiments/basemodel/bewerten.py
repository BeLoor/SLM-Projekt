"""Manuelle, blinde Bewertung der Antworten aus dem Vergleichstest (ADR 004).

Start aus dem Repo-Root:
    python3 -m experiments.basemodel.bewerten --name <vorname> --teil 1|2
"""
import argparse
import json
import pydoc
import random
import re
import shutil
import sys
import textwrap
from pathlib import Path

import yaml

from experiments.basemodel.run_modelltest import abbruch, quellen

HIER = Path(__file__).parent
KORREKTHEIT = {"r": "richtig", "t": "teilweise", "f": "falsch"}


def teil_von(frage_id: str) -> int:
    """Teil 1 = ungerade Fragenummer, Teil 2 = gerade."""
    return 1 if int(frage_id[1:]) % 2 else 2


def reihenfolge(frage_id: str, modell_keys: list[str]) -> list[str]:
    """Feste, je Frage gemischte Reihenfolge der Modelle (A–E). Seed ist die Frage-ID, nicht hash()."""
    keys = sorted(modell_keys)
    random.Random(frage_id).shuffle(keys)
    return keys


def parse_eingabe(text: str) -> tuple[str, bool, str] | None:
    """'tj Anmerkung' -> ('teilweise', True, 'Anmerkung'); ungültig -> None."""
    s = text.strip()
    if len(s) < 2 or s[0].lower() not in KORREKTHEIT or s[1].lower() not in "jn" or (len(s) > 2 and s[2] != " "):
        return None
    return KORREKTHEIT[s[0].lower()], s[1].lower() == "j", s[3:].strip()


def letzte_zeilen(zeilen: list[dict]) -> dict[tuple[str, str], dict]:
    """Je (id, modell_key) gilt die letzte Zeile (Korrekturen werden angehängt)."""
    return {(z["id"], z["modell_key"]): z for z in zeilen}


def neueste_ergebnisdateien(ordner: Path, modell_keys: list[str]) -> dict[str, Path | None]:
    """Je Modell die neueste <key>_<YYYY-MM-DD_HH-MM>.json direkt im Ordner (None = keine)."""
    ergebnis = {}
    for k in modell_keys:
        muster = re.compile(re.escape(k) + r"_\d{4}-\d{2}-\d{2}_\d{2}-\d{2}\.json")
        treffer = sorted(p for p in ordner.glob(f"{k}_*.json") if muster.fullmatch(p.name))
        ergebnis[k] = treffer[-1] if treffer else None
    return ergebnis


def lade_jsonl(pfad: Path) -> list[dict]:
    if not pfad.exists():
        return []
    return [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines() if z.strip()]


def lade_daten(cfg: dict) -> tuple[list[dict], dict[str, Path], dict[str, dict]]:
    """Fragenkatalog, aktuelle Ergebnisdateien und deren Inhalt (antworten als dict je id). Bricht bei Lücken ab."""
    fragen = lade_jsonl(Path(cfg["fragen"]))
    dateien = neueste_ergebnisdateien(Path(cfg["ausgabe_ordner"]), list(cfg["modelle"]))
    fehler = [f"{k}: keine Ergebnisdatei in {cfg['ausgabe_ordner']}" for k, p in dateien.items() if p is None]
    ergebnisse = {}
    for k, p in dateien.items():
        if p is None:
            continue
        d = json.loads(p.read_text(encoding="utf-8"))
        d["antworten"] = {a["id"]: a for a in d["antworten"]}
        fehlend = [f["id"] for f in fragen if f["id"] not in d["antworten"]]
        if fehlend:
            fehler.append(f"{p.name}: es fehlen {', '.join(fehlend)}")
        ergebnisse[k] = d
    if fehler:
        abbruch("Ergebnisdateien unvollständig:\n  " + "\n  ".join(fehler))
    return fragen, dateien, ergebnisse


def umbrechen(text: str, breite: int, vorne: str = "") -> str:
    """Bricht auf Fensterbreite um und erhält vorhandene Zeilenumbrüche."""
    einzug = " " * len(vorne)
    zeilen = []
    for i, z in enumerate(text.splitlines() or [""]):
        anfang = vorne if i == 0 else einzug
        zeilen += textwrap.wrap(z, breite, initial_indent=anfang, subsequent_indent=einzug) or [anfang.rstrip()]
    return "\n".join(zeilen)


def quelltext(f: dict, ocr_ordner: Path) -> str:
    teile = []
    for teil, p in quellen(f["quelle"], ocr_ordner):
        inhalt = p.read_text(encoding="utf-8").strip() if p else "(keine OCR-Datei gefunden)"
        teile.append(f"[{teil}]\n\n{inhalt}")
    return "\n\n\n".join(teile)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--name", required=True, help="Vorname, nur a-z, 0-9, - und _ (wird Dateiname)")
    parser.add_argument("--teil", type=int, choices=(1, 2), required=True,
                        help="1 = Fragen mit ungerader Nummer, 2 = gerade")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z0-9_-]+", args.name):
        parser.error("--name darf nur Kleinbuchstaben, Ziffern, - und _ enthalten")

    cfg = yaml.safe_load((HIER / "modelle.yaml").read_text(encoding="utf-8"))
    fragen, dateien, ergebnisse = lade_daten(cfg)
    aktuell = {k: p.name for k, p in dateien.items()}
    schema = (HIER / "bewertungsschema.md").read_text(encoding="utf-8")
    ocr_ordner = Path(cfg["ocr_ordner"])

    fragen = [f for f in fragen if teil_von(f["id"]) == args.teil]
    posten = [(fi, f, k) for fi, f in enumerate(fragen) for k in reihenfolge(f["id"], list(cfg["modelle"]))]
    ordner = Path(cfg["ausgabe_ordner"]) / "bewertungen"
    ordner.mkdir(parents=True, exist_ok=True)
    pfad = ordner / f"{args.name}.jsonl"
    # Bewertungen zu einer älteren Ergebnisdatei gelten als offen
    bewertet = {s: z for s, z in letzte_zeilen(lade_jsonl(pfad)).items() if z["ergebnisdatei"] == aktuell.get(z["modell_key"])}

    def offen_ab(start: int) -> int:
        return next((j for j in range(start, len(posten)) if (posten[j][1]["id"], posten[j][2]) not in bewertet),
                    len(posten))

    def anzahl_bewertet() -> int:
        return sum((f["id"], k) in bewertet for _, f, k in posten)

    i = offen_ab(0)
    hinweis = ""
    with pfad.open("a", encoding="utf-8") as aus:
        while i < len(posten):
            fi, f, k = posten[i]
            nr = i % 5
            breite = max(40, shutil.get_terminal_size().columns - 1)
            links = f"Frage {fi + 1}/{len(fragen)} · {f['id']} · {f['kategorie']} · Quelle: {f['quelle']}"
            rechts = f"[Gesamt {anzahl_bewertet()}/{len(posten)}]"
            if sys.stdout.isatty():
                print("\033[2J\033[H", end="")
            print(links.ljust(breite - len(rechts)) + rechts if len(links) + len(rechts) < breite else f"{links}  {rechts}")
            print(umbrechen(f["frage"], breite, "FRAGE:  "))
            print(umbrechen(f["soll_antwort"], breite, "SOLL:   "))
            print(f"─── Antwort {'ABCDE'[nr]} ({nr + 1}/5) ───")
            print(umbrechen(ergebnisse[k]["antworten"][f["id"]]["antwort"], breite))
            print()
            if (f["id"], k) in bewertet:
                alt = bewertet[(f["id"], k)]
                print(f"Bisher: {alt['korrektheit']}, Halluzination {'ja' if alt['halluzination'] else 'nein'}"
                      + (f" – {alt['anmerkung']}" if alt["anmerkung"] else ""))
            print("Eingabe: [r]ichtig/[t]eilweise/[f]alsch + Halluzination [j]a/[n]ein, danach optional Anmerkung")
            print('  z. B. "rn"  oder  "tj 1600 Bands erfunden"')
            print("  ? Schema · q Quelle · z zurück · x beenden")
            if hinweis:
                print(hinweis)
            hinweis = ""
            try:
                eingabe = input("> ")
            except (EOFError, KeyboardInterrupt):
                eingabe = "x"
            befehl = eingabe.strip().lower()
            if befehl == "x":
                break
            if befehl == "?":
                pydoc.pager(schema)
            elif befehl == "q":
                pydoc.pager(quelltext(f, ocr_ordner))
            elif befehl == "z":
                if i == 0:
                    hinweis = "Das ist schon die erste Antwort."
                else:
                    i -= 1
            elif (urteil := parse_eingabe(eingabe)) is None:
                hinweis = f'Ungültige Eingabe "{eingabe.strip()}". Beispiel: rn  oder  tj Anmerkung'
            else:
                zeile = {"bewerter": args.name, "id": f["id"], "modell_key": k, "ergebnisdatei": aktuell[k],
                         "korrektheit": urteil[0], "halluzination": urteil[1], "anmerkung": urteil[2]}
                aus.write(json.dumps(zeile, ensure_ascii=False) + "\n")
                aus.flush()
                bewertet[(f["id"], k)] = zeile
                i = offen_ab(i + 1)

    n = anzahl_bewertet()
    print()
    if n == len(posten):
        print(f"Teil {args.teil} fertig: {n} von {len(posten)} Antworten bewertet.")
        print(f"Bitte die Datei {pfad} an die auswertende Person schicken.")
    else:
        print(f"Unterbrochen: {n} von {len(posten)} Antworten in Teil {args.teil} bewertet, gespeichert in {pfad}.")
        print("Fortsetzen mit demselben Befehl. Wenn alles bewertet ist, geht die Datei an die auswertende Person.")


if __name__ == "__main__":
    main()

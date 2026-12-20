"""Vergleichstest der Basismodelle (ADR 004): ein Modell pro Aufruf, ohne Bewertung.

Start aus dem Repo-Root:
    python3 -m experiments.basemodel.run_modelltest <modell-key> [--limit N]
"""
import argparse
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

import yaml

HIER = Path(__file__).parent
QUELLE = re.compile(r"LH(\d{4})_(\d+) S\.(\d+)")


def quellen(quelle: str, ocr_ordner: Path) -> list[tuple[str, Path | None]]:
    """Ordnet jeder ;-getrennten Quelle ihre OCR-Datei zu (None = fehlt oder nicht eindeutig)."""
    ergebnis = []
    for teil in (t.strip() for t in quelle.split(";")):
        m = QUELLE.fullmatch(teil)
        treffer = []
        if m:
            jahr, nr, seite = m.groups()
            treffer = list(ocr_ordner.glob(f"LH{jahr}{'[0-9]' * 8}_{nr}-[Kk]opie_S{seite}.md"))
        ergebnis.append((teil, treffer[0] if len(treffer) == 1 else None))
    return ergebnis


def api(url: str, pfad: str, daten: dict | None = None, timeout: float | None = None) -> dict:
    anfrage = urllib.request.Request(
        url + pfad,
        data=None if daten is None else json.dumps(daten).encode(),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(anfrage, timeout=timeout) as antwort:
            return json.load(antwort)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{pfad}: HTTP {e.code}: {e.read().decode(errors='replace')}") from e


def gpu_belegt_mib() -> int:
    """Belegter Grafikspeicher laut nvidia-smi, inklusive aller anderen Programme."""
    aus = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                         capture_output=True, text=True, check=True).stdout
    return int(aus.split()[0])  # shortcut: nur die erste GPU, bei mehreren GPUs erweitern


def abbruch(text: str):
    sys.exit(f"ABBRUCH: {text}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("modell_key")
    parser.add_argument("--limit", type=int, help="nur die ersten N Fragen (Probelauf)")
    args = parser.parse_args()

    cfg = yaml.safe_load((HIER / "modelle.yaml").read_text(encoding="utf-8"))
    if args.modell_key not in cfg["modelle"]:
        abbruch(f"unbekannter Modell-Key '{args.modell_key}', vorhanden: {', '.join(cfg['modelle'])}")
    modell = cfg["modelle"][args.modell_key]
    name, url = modell["ollama_name"], cfg["ollama_url"]
    vorlage = (HIER / "prompt.md").read_text(encoding="utf-8").rstrip("\n")
    ocr_ordner = Path(cfg["ocr_ordner"])
    num_ctx = cfg["optionen"]["num_ctx"]

    fragen = [json.loads(z) for z in Path(cfg["fragen"]).read_text(encoding="utf-8").splitlines() if z.strip()]
    fragen = fragen[: args.limit]

    # 1. Vorab prüfen, bevor ein Modell geladen wird
    try:
        ollama_version = api(url, "/api/version", timeout=10)["version"]
    except (OSError, RuntimeError) as e:
        abbruch(f"Ollama unter {url} nicht erreichbar ({e}). Container gestartet?")
    fehlend = sorted({f"{f['id']}: {teil}" for f in fragen for teil, p in quellen(f["quelle"], ocr_ordner) if p is None})
    if fehlend:
        abbruch(f"keine (eindeutige) OCR-Datei in {ocr_ordner} für:\n  " + "\n  ".join(fehlend))

    # 2. Modell laden falls nötig, Quantisierung prüfen
    if not any(m["name"] == name for m in api(url, "/api/tags")["models"]):
        print(f"Lade {name} herunter (kann dauern) ...", flush=True)
        api(url, "/api/pull", {"model": name, "stream": False})
    digest = next(m["digest"] for m in api(url, "/api/tags")["models"] if m["name"] == name)
    quant = api(url, "/api/show", {"model": name})["details"].get("quantization_level")
    if quant != cfg["quantisierung"]:
        abbruch(f"{name} hat Quantisierung {quant}, erwartet {cfg['quantisierung']}")

    # Grundlast des Grafikspeichers ohne geladenes Modell. /api/ps unterschätzt den Bedarf
    # (bei Gemma 4 mit Draft-Modell um mehrere GB), daher zusätzlich nvidia-smi.
    for m in api(url, "/api/ps")["models"]:
        api(url, "/api/generate", {"model": m["name"], "keep_alive": 0}, timeout=60)
    for _ in range(30):
        if not api(url, "/api/ps")["models"]:
            break
        time.sleep(1)
    try:
        gpu_basis = gpu_belegt_mib()
    except (OSError, subprocess.CalledProcessError) as e:
        abbruch(f"nvidia-smi nicht nutzbar ({e})")

    start = datetime.now()
    ausgabe = Path(cfg["ausgabe_ordner"]) / f"{args.modell_key}_{start:%Y-%m-%d_%H-%M}.json"
    ausgabe.parent.mkdir(parents=True, exist_ok=True)
    ergebnis = {
        "modell_key": args.modell_key,
        "ollama_name": name,
        "digest": digest,
        "quantisierung": quant,
        "einstellungen": {k: v for k, v in cfg.items() if k != "modelle"} | {"think_false": modell["think_false"]},
        "prompt_vorlage": vorlage,
        "ollama_version": ollama_version,
        "ocr_ordner": str(ocr_ordner),
        "startzeit": start.isoformat(timespec="seconds"),
        "dauer_s": None,
        "mittel_token_pro_s": None,
        "max_vram": None,
        "gpu_basis_mib": gpu_basis,
        "max_gpu_modell_mib": None,
        "ausgelagert": False,
        "warnungen": [],
        "antworten": [],
    }
    print(f"{args.modell_key} ({name}, {quant}), Ollama {ollama_version}, {len(fragen)} Fragen -> {ausgabe}")

    try:
        for f in fragen:
            zeile = {k: f[k] for k in ("id", "kategorie", "schwierigkeit", "frage", "soll_antwort", "quelle")}
            kontext = "\n\n".join(f"[{teil}]\n{p.read_text(encoding='utf-8').strip()}"
                                  for teil, p in quellen(f["quelle"], ocr_ordner))
            body = {
                "model": name,
                "messages": [{"role": "user", "content": vorlage.format(kontext=kontext, frage=f["frage"])}],
                "stream": False,
                "options": cfg["optionen"],
            }
            if modell["think_false"]:
                body["think"] = False
            t0 = time.monotonic()
            try:
                r = api(url, "/api/chat", body, timeout=cfg["timeout_s"])
                zeile |= {
                    "antwort": r["message"]["content"],
                    "prompt_tokens": r["prompt_eval_count"],
                    "antwort_tokens": r["eval_count"],
                    "token_pro_s": round(r["eval_count"] / (r["eval_duration"] / 1e9), 2),
                    "dauer_s": round(time.monotonic() - t0, 2),
                    "done_reason": r.get("done_reason"),
                }
                laufend = next(m for m in api(url, "/api/ps")["models"] if m["name"] == name)
                zeile |= {
                    "size": laufend["size"],
                    "size_vram": laufend["size_vram"],
                    "ausgelagert": laufend["size_vram"] < laufend["size"],
                }
                belegt = gpu_belegt_mib()
                zeile |= {"gpu_belegt_mib": belegt, "gpu_modell_mib": belegt - gpu_basis}
                if r["prompt_eval_count"] >= cfg["kontext_warnung_anteil"] * num_ctx:
                    w = f"{f['id']}: prompt_tokens {r['prompt_eval_count']} nahe num_ctx {num_ctx}, Kontext evtl. gekürzt"
                    zeile["warnung"] = w
                    ergebnis["warnungen"].append(w)
                    print(f"  WARNUNG {w}")
            except Exception as e:  # einzelne Frage scheitert -> festhalten, weitermachen
                zeile.setdefault("antwort", f"FEHLER: {e}")  # Antwort behalten, falls erst /api/ps scheitert
                zeile.setdefault("dauer_s", round(time.monotonic() - t0, 2))
                zeile["fehler"] = str(e)
            ergebnis["antworten"].append(zeile)

            ok = [z for z in ergebnis["antworten"] if "token_pro_s" in z]
            ergebnis["dauer_s"] = round((datetime.now() - start).total_seconds(), 1)
            ergebnis["mittel_token_pro_s"] = round(sum(z["token_pro_s"] for z in ok) / len(ok), 2) if ok else None
            ergebnis["max_vram"] = max((z["size_vram"] for z in ok if "size_vram" in z), default=None)
            ergebnis["max_gpu_modell_mib"] = max((z["gpu_modell_mib"] for z in ok if "gpu_modell_mib" in z), default=None)
            ergebnis["ausgelagert"] = any(z.get("ausgelagert") for z in ok)
            ausgabe.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
            status = f"FEHLER: {zeile['fehler'][:120]}" if "fehler" in zeile else f"{zeile['token_pro_s']} Token/s"
            print(f"  {zeile['id']}: {status}" + (" [AUSGELAGERT]" if zeile.get("ausgelagert") else ""), flush=True)
    finally:
        # 5. Modell entladen
        try:
            api(url, "/api/generate", {"model": name, "keep_alive": 0}, timeout=60)
        except (OSError, RuntimeError) as e:
            print(f"Entladen fehlgeschlagen: {e}")

    print(f"Fertig: {ausgabe} | {ergebnis['mittel_token_pro_s']} Token/s im Mittel, "
          f"max. VRAM {ergebnis['max_vram']} Byte (laut nvidia-smi {ergebnis['max_gpu_modell_mib']} MiB), "
          f"ausgelagert: {ergebnis['ausgelagert']}")


if __name__ == "__main__":
    main()

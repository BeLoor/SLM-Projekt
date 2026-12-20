import csv
import json
import sys
from dataclasses import asdict
from pathlib import Path

from src.domain_slm.ingestion.ocr.tesseract import TesseractEngine
from src.domain_slm.ingestion.ocr.docling import DoclingEngine
from src.domain_slm.ingestion.ocr.tesseract_docling import TesseractDoclingEngine
from src.domain_slm.ingestion.ocr.easyOCR import EasyOcrEngine


ENGINES = {
    "tesseract": TesseractEngine,
    "docling": DoclingEngine,
    "tesseract_docling": TesseractDoclingEngine,
    "easyOCR" : EasyOcrEngine,
}

INPUT = Path("data/raw")
OUT = Path("data/interim/ocr")


def main(engine_name: str):
    engine = ENGINES[engine_name]()
    target_dir = OUT / engine_name

    target_dir.mkdir(parents=True, exist_ok=True)

    # pages per PDF from the CSV; an empty "seite" means the whole PDF (None)
    pages_per_pdf: dict[str, set[int] | None] = {}
    with open("experiments/ocr/testseiten.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            name, seite = row["datei"], row["seite"].strip()
            if not seite or pages_per_pdf.get(name, set()) is None:
                pages_per_pdf[name] = None
            else:
                pages_per_pdf.setdefault(name, set()).add(int(seite))

    for name, pages in sorted(pages_per_pdf.items()):
        result = engine.run(INPUT / name, pages=sorted(pages) if pages else None)
        stem = Path(name).stem
        for page in result.pages:
            (target_dir / f"{stem}_S{page.page}.md").write_text(
                page.markdown, encoding="utf-8")
        (target_dir / f"{stem}.json").write_text(
            json.dumps(asdict(result), default=str, ensure_ascii=False, indent=2),
            encoding="utf-8")
        print(f"{name}: {len(result.pages)} Seiten, {result.seconds:.0f} s")

if __name__ == "__main__":
    main(sys.argv[1])
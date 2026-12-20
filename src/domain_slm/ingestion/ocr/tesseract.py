import subprocess
import tempfile
import time
from pathlib import Path

from .base import OcrEngine, OcrResult, PageResult, validate_pages


class TesseractEngine(OcrEngine):
    name = "Tesseract"

    def __init__(self, dpi: int = 400, lang: str = "deu"):
        self.dpi = dpi
        self.lang = lang

    def run(self, pdf: Path, pages: list[int] | None = None) -> OcrResult:
        start = time.perf_counter()
        results = []
        with tempfile.TemporaryDirectory() as tmp:
            if pages:
                validate_pages(pdf, pages)  # pdftoppm would turn page 0 into page 1 silently
                for page in pages:
                    image = self._render(pdf, page, Path(tmp))
                    results.append(PageResult(page=page, markdown=self._ocr(image)))
            else:
                subprocess.run(
                    ["pdftoppm", "-r", str(self.dpi), "-gray", "-png",
                     str(pdf), str(Path(tmp) / "p")],
                    check=True,
                )

                for image in sorted(Path(tmp).glob("p-*.png")):
                    page = int(image.stem.split("-")[1])
                    results.append(PageResult(page=page, markdown=self._ocr(image)))

        return OcrResult(
            source=pdf,
            engine=self.name,
            pages=results,
            seconds=time.perf_counter() - start,
            meta={"dpi": self.dpi, "lang": self.lang},
        )

    def _render(self, pdf: Path, page: int, tmp: Path) -> Path:
        prefix = tmp / f"p{page}"
        subprocess.run(
            ["pdftoppm", "-f", str(page), "-l", str(page),
             "-r", str(self.dpi), "-gray", "-png", "-singlefile",
             str(pdf), str(prefix)],
            check=True,
        )
        return prefix.with_suffix(".png")

    def _ocr(self, image: Path) -> str:
        done = subprocess.run(
            ["tesseract", str(image), "stdout", "-l", self.lang, "--psm", "1"],
            check=True, capture_output=True, text=True,
        )
        return done.stdout
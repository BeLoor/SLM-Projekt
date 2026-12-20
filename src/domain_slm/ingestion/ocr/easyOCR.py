import tempfile
import time
from pathlib import Path

import easyocr
import numpy as np
import pypdfium2 as pdfium
import pytesseract
from PIL import Image

from .base import OcrEngine, OcrResult, PageResult, validate_pages


class EasyOcrEngine(OcrEngine):
    name = "EasyOCR"

    def __init__(
        self,
        lang: str = "de",
        scale: float = 2.5,
        #gpu: bool = False,
        detail: int = 0,
        reader: easyocr.Reader | None = None,
    ):
        self.lang = lang
        self.scale = scale
        #self.gpu = gpu
        self.detail = detail

        if reader is None:
            reader = easyocr.Reader([self.lang])
        self.reader = reader

    def _orient_image_with_osd(self, image_path: Path) -> tuple[Image.Image, int]:
        img = Image.open(image_path)
        try:
            osd = pytesseract.image_to_osd(img)
            for zeile in osd.splitlines():
                if "Rotate:" in zeile:
                    winkel = int(zeile.split(":", 1)[1].strip())
                    if winkel != 0:
                        gedreht = img.rotate(-winkel, expand=True)
                        gedreht.save(image_path)
                        img.close()
                        return gedreht, winkel
        except Exception:
            pass
        return img, 0

    def _read_page_text(self, img: Image.Image) -> str:
        np_img = np.array(img.convert("RGB"))
        lines = self.reader.readtext(np_img, detail=self.detail)
        if self.detail == 0:
            return "\n".join(str(line) for line in lines if str(line).strip())
        return "\n".join(
            str(entry[1])
            for entry in lines
            if isinstance(entry, (list, tuple)) and len(entry) >= 2 and str(entry[1]).strip()
        )

    def run(self, pdf: Path, pages: list[int] | None = None) -> OcrResult:
        start = time.perf_counter()
        results: list[PageResult] = []
        rotations_applied: dict[int, int] = {}

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            doc = pdfium.PdfDocument(str(pdf))

            try:
                # check first: doc[-1] would silently return the last page for page 0
                if pages:
                    validate_pages(pdf, pages)
                for page_no in pages or range(1, len(doc) + 1):
                    page = doc[page_no - 1]
                    bitmap = page.render(scale=self.scale)
                    pil_img = bitmap.to_pil().convert("RGB")
                    bitmap.close()
                    page.close()

                    page_png = tmp_dir / f"page_{page_no:04d}.png"
                    pil_img.save(page_png)
                    pil_img.close()

                    oriented_img, winkel = self._orient_image_with_osd(page_png)
                    if winkel != 0:
                        rotations_applied[page_no] = winkel

                    page_text = self._read_page_text(oriented_img)
                    oriented_img.close()

                    results.append(PageResult(page=page_no, markdown=page_text))
            finally:
                doc.close()

        return OcrResult(
            source=pdf,
            engine=self.name,
            pages=results,
            seconds=time.perf_counter() - start,
            meta={
                "lang": self.lang,
                "scale": self.scale,
                #"gpu": self.gpu,
                "rotations_applied": rotations_applied,
            },
        )
import tempfile
import time
from pathlib import Path

import pypdfium2 as pdfium
import pytesseract
from docling.datamodel.accelerator_options import AcceleratorDevice, AcceleratorOptions
from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import (
    PdfPipelineOptions,
    TesseractCliOcrOptions,
)
from docling.document_converter import DocumentConverter, PdfFormatOption
from PIL import Image

from .base import OcrEngine, OcrResult, PageResult


class TesseractDoclingEngine(OcrEngine):
    name = "TesseractDocling"

    def __init__(
        self,
        lang: str = "deu",
        scale: float = 2.5,
        use_cpu: bool = False,
        converter: DocumentConverter | None = None,
    ):
        self.lang = lang
        self.scale = scale
        self.use_cpu = use_cpu

        if converter is None:
            pipeline_options = PdfPipelineOptions()
            pipeline_options.do_ocr = True
            pipeline_options.ocr_options = TesseractCliOcrOptions(lang=[self.lang])
            if self.use_cpu:
                pipeline_options.accelerator_options = AcceleratorOptions(
                    device=AcceleratorDevice.CPU
                )
            converter = DocumentConverter(
                format_options={
                    InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)
                }
            )
        self.converter = converter

    def run(self, pdf: Path) -> OcrResult:
        start = time.perf_counter()

        with tempfile.TemporaryDirectory() as tmp:
            source_for_docling, rotation_map = self._prepare_oriented_pdf(
                pdf, Path(tmp)
            )
            conv_res = self.converter.convert(source_for_docling)
            doc = conv_res.document

            pages: list[PageResult] = []
            page_numbers = sorted(doc.pages.keys())

            if page_numbers:
                for page_no in page_numbers:
                    page_md = doc.export_to_markdown(page_no=page_no)
                    pages.append(PageResult(page=page_no, markdown=page_md))
            else:
                pages.append(PageResult(page=1, markdown=doc.export_to_markdown()))

        return OcrResult(
            source=pdf,
            engine=self.name,
            pages=pages,
            seconds=time.perf_counter() - start,
            meta={
                "lang": self.lang,
                "scale": self.scale,
                "rotations_applied": rotation_map,
                "converter": type(self.converter).__name__,
            },
        )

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

    def _prepare_oriented_pdf(
        self, pdf: Path, tmp_dir: Path
    ) -> tuple[Path, dict[int, int]]:
        doc = pdfium.PdfDocument(str(pdf))
        oriented_images: list[Image.Image] = []
        rotations_applied: dict[int, int] = {}

        for idx in range(len(doc)):
            page_no = idx + 1
            page = doc[idx]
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
            oriented_images.append(oriented_img.convert("RGB"))
            if oriented_img is not oriented_images[-1]:
                oriented_img.close()
        doc.close()

        if not rotations_applied:
            for img in oriented_images:
                img.close()
            return pdf, {}

        out_pdf = tmp_dir / "oriented_input.pdf"
        oriented_images[0].save(
            out_pdf, save_all=True, append_images=oriented_images[1:]
        )
        for img in oriented_images:
            img.close()

        return out_pdf, rotations_applied
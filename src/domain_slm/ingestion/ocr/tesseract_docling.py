import logging
import tempfile
import time
from pathlib import Path

import pypdfium2 as pdfium
import pytesseract
from docling.datamodel.accelerator_options import AcceleratorDevice, AcceleratorOptions
from docling.datamodel.base_models import ConversionStatus, InputFormat
from docling.datamodel.pipeline_options import (
    PdfPipelineOptions,
    TesseractCliOcrOptions,
)
from docling.document_converter import DocumentConverter, PdfFormatOption
from docling_core.types.doc import ContentLayer
from PIL import Image

from .base import OcrEngine, OcrResult, PageResult, subset_pdf

_log = logging.getLogger(__name__)

# Docling's per-box OSD always fails on tiny boxes; OCR still runs (lang is fixed), so the message is noise.
logging.getLogger("docling.models.stages.ocr.tesseract_ocr_cli_model").addFilter(
    lambda record: not record.getMessage().startswith("OSD failed")
)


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
            # Default mode, not FULL_PAGE: Docling only gets image-only PDFs here
            # (_prepare_oriented_pdf), and FULL_PAGE loses the text of landscape pages
            # mixed with portrait ones (docling 2.152).
            # psm 11 (sparse text): Tesseract's own page segmentation (psm 3) drops whole
            # columns on grey newsprint with photos; Docling's layout model does the ordering.
            pipeline_options.ocr_options = TesseractCliOcrOptions(lang=[self.lang], psm=11)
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

    def run(self, pdf: Path, pages: list[int] | None = None) -> OcrResult:
        start = time.perf_counter()

        def real_page(n: int) -> int:  # page n of the subset -> page number in pdf
            return pages[n - 1] if pages else n

        with tempfile.TemporaryDirectory() as tmp:
            source = subset_pdf(pdf, pages, Path(tmp) / "subset.pdf") if pages else pdf
            source_for_docling, rotation_map = self._prepare_oriented_pdf(
                source, Path(tmp)
            )
            conv_res = self.converter.convert(source_for_docling)
            # convert() raises on FAILURE itself, but PARTIAL_SUCCESS would pass silently
            if conv_res.status is not ConversionStatus.SUCCESS:
                raise RuntimeError(f"{pdf}: Docling status {conv_res.status.value}")
            doc = conv_res.document

            results: list[PageResult] = []
            page_numbers = sorted(doc.pages.keys())

            if page_numbers:
                for page_no in page_numbers:
                    # furniture = page headers/footers (date, place); needed as source info for the RAG
                    page_md = doc.export_to_markdown(
                        page_no=page_no,
                        included_content_layers={ContentLayer.BODY, ContentLayer.FURNITURE},
                    )
                    results.append(PageResult(page=real_page(page_no), markdown=page_md))
            else:
                results.append(PageResult(page=real_page(1), markdown=doc.export_to_markdown()))

        return OcrResult(
            source=pdf,
            engine=self.name,
            pages=results,
            seconds=time.perf_counter() - start,
            meta={
                "lang": self.lang,
                "scale": self.scale,
                "rotations_applied": {real_page(n): w for n, w in rotation_map.items()},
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
        except Exception as exc:
            _log.warning("OSD failed for %s, page left as is: %s", image_path.name, exc)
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

        # Always image-only, even without rotations: the scans' own text layer mixes up
        # columns (ADR 002), and an image PDF has none for Docling to fall back on.
        out_pdf = tmp_dir / "oriented_input.pdf"
        oriented_images[0].save(
            out_pdf,
            save_all=True,
            append_images=oriented_images[1:],
            resolution=72 * self.scale,  # keep the original page size; PIL defaults to 72 dpi
        )
        for img in oriented_images:
            img.close()

        return out_pdf, rotations_applied
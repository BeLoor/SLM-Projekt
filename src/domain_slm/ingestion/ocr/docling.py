import tempfile
import time
from pathlib import Path

from docling.datamodel.accelerator_options import AcceleratorDevice, AcceleratorOptions
from docling.datamodel.base_models import ConversionStatus, InputFormat
from docling.datamodel.pipeline_options import OcrMode, PdfPipelineOptions
from docling.document_converter import DocumentConverter, PdfFormatOption
from docling_core.types.doc import ContentLayer

from .base import OcrEngine, OcrResult, PageResult, subset_pdf


class DoclingEngine(OcrEngine):
    name = "Docling"

    def __init__(self, converter: DocumentConverter | None = None):
        if converter is None:
            pipeline_options = PdfPipelineOptions(
                accelerator_options=AcceleratorOptions(
                    device=AcceleratorDevice.CPU
                )
            )
            # FULL_PAGE: ignore the scans' existing text layer, it mixes up columns (ADR 002)
            pipeline_options.ocr_options.mode = OcrMode.FULL_PAGE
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
            # the converted document lives in memory, so tmp may go away afterwards
            conv_res = self.converter.convert(source)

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
                "converter": type(self.converter).__name__,
                "device": "cpu",
                "page_count": len(results),
            },
        )
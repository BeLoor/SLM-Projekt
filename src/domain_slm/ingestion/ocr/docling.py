import time
from pathlib import Path

from docling.datamodel.accelerator_options import AcceleratorDevice, AcceleratorOptions
from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions
from docling.document_converter import DocumentConverter, PdfFormatOption

from .base import OcrEngine, OcrResult, PageResult


class DoclingEngine(OcrEngine):
    name = "Docling"

    def __init__(self, converter: DocumentConverter | None = None):
        if converter is None:
            pipeline_options = PdfPipelineOptions(
                accelerator_options=AcceleratorOptions(
                    device=AcceleratorDevice.CPU
                )
            )
            converter = DocumentConverter(
                format_options={
                    InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)
                }
            )
        self.converter = converter

    def run(self, pdf: Path) -> OcrResult:
        start = time.perf_counter()
        conv_res = self.converter.convert(pdf)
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
                "converter": type(self.converter).__name__,
                "device": "cpu",
                "page_count": len(pages),
            },
        )
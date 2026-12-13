from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path

import pypdfium2 as pdfium


@dataclass
class PageResult:
    page: int
    markdown: str
    rotation: int = 0


@dataclass
class OcrResult:
    source: Path
    engine: str 
    pages: list[PageResult]
    seconds: float = 0.0
    meta: dict = field(default_factory=dict)


class OcrEngine(ABC):
    name: str

    @abstractmethod
    def run(self, pdf: Path, pages: list[int] | None = None) -> OcrResult:
        """pages: 1-based page numbers to process, None = all pages."""


def validate_pages(pdf: Path, pages: list[int]) -> None:
    """Raise ValueError if a 1-based page number does not exist in pdf."""
    doc = pdfium.PdfDocument(str(pdf))
    count = len(doc)
    doc.close()
    invalid = [p for p in pages if not 1 <= p <= count]
    if invalid:
        raise ValueError(f"{pdf.name}: pages {invalid} outside 1..{count}")


def subset_pdf(pdf: Path, pages: list[int], out: Path) -> Path:
    """Copy the given 1-based pages of pdf into a new PDF at out, in the given order."""
    validate_pages(pdf, pages)
    src = pdfium.PdfDocument(str(pdf))
    try:
        sub = pdfium.PdfDocument.new()
        sub.import_pages(src, [p - 1 for p in pages])
        sub.save(str(out))
        sub.close()
    finally:
        src.close()
    return out
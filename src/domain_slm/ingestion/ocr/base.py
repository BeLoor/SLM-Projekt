from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path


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
    def run(self, pdf: Path) -> OcrResult:
        pass
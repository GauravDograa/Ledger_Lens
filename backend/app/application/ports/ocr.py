"""OCR port — turns PDF bytes into a list of OCR pages with confidence."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable


@dataclass
class OCRBlock:
    """A single text block (typically one line or one cell) with reading-order index."""

    text: str
    bbox: tuple[float, float, float, float]  # x0, y0, x1, y1 in image coords
    confidence: float
    order: int
    block_type: str = "text"  # 'text' | 'header' | 'cell' | 'footer'
    region_name: str | None = None  # e.g. 'Table', 'Header', 'Footer'


@dataclass
class OCRRegion:
    """A layout region detected by Surya (used for GOT-OCR2 fallback)."""

    name: str  # 'Table' | 'Figure' | 'Header' | ...
    bbox: tuple[float, float, float, float]
    confidence: float


@dataclass
class OCRPage:
    page_no: int
    width: int
    height: int
    blocks: list[OCRBlock] = field(default_factory=list)
    regions: list[OCRRegion] = field(default_factory=list)
    confidence: float = 0.0  # average over blocks


@runtime_checkable
class OCRPipeline(Protocol):
    """Orchestrates Surya + GOT-OCR2 fallback to produce OCRPages."""

    def run(self, pdf_path: str) -> list[OCRPage]:
        ...

    def warmup(self) -> None:
        """Pre-load models into memory. Idempotent."""
        ...

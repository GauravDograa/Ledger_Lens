"""OCR prewarm CLI: `python -m app.infrastructure.ocr.prewarm`."""

from __future__ import annotations

import logging

from .pipeline import OCROcrPipeline

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s | %(message)s")
logger = logging.getLogger("ocr.prewarm")


def main() -> int:
    pipeline = OCROcrPipeline()
    pipeline.warmup()
    logger.info("OCR prewarm complete")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

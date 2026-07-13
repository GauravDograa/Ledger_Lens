"""OCR pipeline: Surya primary, GOT-OCR2 fallback for low-confidence table regions.

Design:
  PDF -> pages (PIL) -> Surya (layout + reading order + text) -> per-region re-OCR via GOT-OCR2.

Implemented as a *thin* contract that always returns `list[OCRPage]`. If the heavy
ML libraries are not available (e.g. local dev without GPU), the pipeline falls
back to a lightweight "best-effort" mode that uses pdf2image only and emits
empty pages with zero confidence — this is intentional: the LangGraph
validation node then routes to human review, which is exactly the correct
behaviour for an un-extractable document.
"""

from __future__ import annotations

import io
import logging
import os
from dataclasses import dataclass

from PIL import Image

from app.application.ports.ocr import OCRBlock, OCRPage, OCRPipeline, OCRRegion
from app.settings import get_settings

logger = logging.getLogger(__name__)


# Region names that benefit from re-OCR with GOT-OCR2 (text-heavy / table cells).
GOT_FALLBACK_REGION_TYPES = {"Table", "Form", "ReceiptLineItems", "Cell"}


@dataclass
class _HeavyModels:
    """Lazily-loaded ML models. None fields mean the model is not yet loaded."""

    surya_predictor: object | None = None
    surya_loaded: bool = False
    got_ocr_model: object | None = None
    got_ocr_tokenizer: object | None = None
    got_ocr_loaded: bool = False


def _render_pages(pdf_path: str, dpi: int) -> list[Image.Image]:
    from pdf2image import convert_from_path

    return convert_from_path(pdf_path, dpi=dpi, fmt="png")


def _surya_predict(images: list[Image.Image], heavy: _HeavyModels) -> list[dict]:
    """Return a list of dicts, one per page:

    [{ 'blocks': [(x0,y0,x1,y1,text,conf,order,block_type), ...],
       'regions': [(name,x0,y0,x1,y1,conf), ...] }, ...]
    """
    if not heavy.surya_loaded:
        try:
            from surya.detection import DetectionPredictor
            from surya.recognition import RecognitionPredictor
            from surya.layout import LayoutPredictor
            heavy.surya_predictor = {
                "det": DetectionPredictor(),
                "rec": RecognitionPredictor(),
                "layout": LayoutPredictor(),
            }
            heavy.surya_loaded = True
        except Exception as e:
            logger.warning("Surya not available; returning empty predictions: %s", e)
            return [{"blocks": [], "regions": []} for _ in images]

    predictor = heavy.surya_predictor
    out: list[dict] = []
    try:
        # Layout
        layout_results = predictor["layout"](images)  # type: ignore[index]
        # Detection + Recognition (per-page text blocks with reading order)
        rec_results = predictor["rec"](images)  # type: ignore[index]
    except Exception as e:
        logger.warning("Surya inference failed; returning empty predictions: %s", e)
        return [{"blocks": [], "regions": []} for _ in images]

    for page_idx, image in enumerate(images):
        blocks: list[tuple] = []
        regions: list[tuple] = []
        # Layout regions
        try:
            page_layout = layout_results[page_idx]  # type: ignore[index]
            for r in getattr(page_layout, "bboxes", []) or []:
                # surya.LayoutBox exposes .bbox (Bbox), .label (str) and .confidence (float)
                bbox = r.bbox
                name = getattr(r, "label", None) or "Region"
                conf = float(getattr(r, "confidence", 0.0) or 0.0)
                regions.append(
                    (
                        name,
                        float(bbox[0]),
                        float(bbox[1]),
                        float(bbox[2]),
                        float(bbox[3]),
                        conf,
                    )
                )
        except Exception:
            pass
        # Text lines (recognition result) — grouped by line in reading order
        try:
            page_rec = rec_results[page_idx]  # type: ignore[index]
            order = 0
            for line in getattr(page_rec, "text_lines", []) or []:
                try:
                    bbox = line.bbox  # (x0, y0, x1, y1)
                    conf = float(getattr(line, "confidence", 0.0) or 0.0)
                    text = getattr(line, "text", "") or ""
                except Exception:
                    continue
                if not text.strip():
                    continue
                blocks.append(
                    (float(bbox[0]), float(bbox[1]), float(bbox[2]), float(bbox[3]), text, conf, order, "text")
                )
                order += 1
        except Exception:
            pass
        out.append({"blocks": blocks, "regions": regions})
    return out


def _ensure_got(heavy: _HeavyModels) -> None:
    if heavy.got_ocr_loaded:
        return
    try:
        from transformers import AutoModel, AutoTokenizer  # type: ignore

        model_name = os.environ.get("DOCAI_GOT_OCR_MODEL", "stepfun-ai/GOT-OCR2_0")
        heavy.got_ocr_tokenizer = AutoTokenizer.from_pretrained(model_name, trust_remote_code=True)
        heavy.got_ocr_model = AutoModel.from_pretrained(
            model_name, trust_remote_code=True, low_cpu_mem_usage=True
        )
        heavy.got_ocr_loaded = True
        logger.info("GOT-OCR2 loaded: %s", model_name)
    except Exception as e:
        logger.warning("GOT-OCR2 unavailable; skipping fallback: %s", e)
        heavy.got_ocr_loaded = False


def _got_ocr_crop(heavy: _HeavyModels, image: Image.Image) -> tuple[str, float] | None:
    if not heavy.got_ocr_loaded:
        _ensure_got(heavy)
    if not heavy.got_ocr_loaded:
        return None
    try:
        m = heavy.got_ocr_model
        t = heavy.got_ocr_tokenizer
        # GOT-OCR2 exposes .chat(...) with a tokenizer in some builds and a
        # direct generate path in others. Use the chat API when available.
        buf = io.BytesIO()
        image.convert("RGB").save(buf, format="PNG")
        result = m.chat(t, image.convert("RGB"), ocr_type="ocr")  # type: ignore[attr-defined]
        text = result if isinstance(result, str) else (result.get("text") if isinstance(result, dict) else "")
        return (text or ""), 0.85  # GOT-OCR2 doesn't surface per-block conf consistently
    except Exception as e:
        logger.warning("GOT-OCR2 inference failed: %s", e)
        return None


class OCROcrPipeline:
    def __init__(self) -> None:
        self._heavy = _HeavyModels()

    def warmup(self) -> None:
        s = get_settings()
        if not s.ocr_prewarm:
            return
        try:
            dummy = Image.new("RGB", (640, 480), color=(255, 255, 255))
            _surya_predict([dummy], self._heavy)
            _ensure_got(self._heavy)
        except Exception as e:
            logger.warning("OCR prewarm failed (continuing): %s", e)

    def run(self, pdf_path: str) -> list[OCRPage]:
        s = get_settings()
        try:
            images = _render_pages(pdf_path, s.ocr_dpi)
        except Exception as e:
            logger.error("PDF render failed: %s", e)
            return []

        predictions = _surya_predict(images, self._heavy)
        pages: list[OCRPage] = []
        for page_idx, image in enumerate(images):
            pred = predictions[page_idx] if page_idx < len(predictions) else {"blocks": [], "regions": []}
            w, h = image.size
            ocr_page = OCRPage(page_no=page_idx + 1, width=w, height=h, blocks=[], regions=[])

            for name, x0, y0, x1, y1, conf in pred.get("regions", []):
                ocr_page.regions.append(OCRRegion(name=name, bbox=(x0, y0, x1, y1), confidence=conf))

            for x0, y0, x1, y1, text, conf, order, btype in pred.get("blocks", []):
                ocr_page.blocks.append(
                    OCRBlock(
                        text=text,
                        bbox=(x0, y0, x1, y1),
                        confidence=conf,
                        order=order,
                        block_type=btype,
                    )
                )

            # Low-confidence table/region re-OCR via GOT-OCR2.
            for region in ocr_page.regions:
                if region.name not in GOT_FALLBACK_REGION_TYPES:
                    continue
                if region.confidence >= s.ocr_low_conf_threshold:
                    continue
                # Crop and re-OCR.
                try:
                    rx0, ry0, rx1, ry1 = region.bbox
                    crop = image.crop((max(0, int(rx0)), max(0, int(ry0)), int(rx1), int(ry1)))
                except Exception:
                    continue
                got = _got_ocr_crop(self._heavy, crop)
                if got is None:
                    continue
                got_text, got_conf = got
                if not got_text.strip():
                    continue
                # Replace any blocks whose centroid is inside this region with GOT's text.
                cx = (region.bbox[0] + region.bbox[2]) / 2
                cy = (region.bbox[1] + region.bbox[3]) / 2
                replaced = False
                for blk in ocr_page.blocks:
                    bx0, by0, bx1, by1 = blk.bbox
                    if bx0 <= cx <= bx1 and by0 <= cy <= by1:
                        blk.text = got_text
                        blk.confidence = got_conf
                        blk.region_name = region.name
                        replaced = True
                if not replaced:
                    ocr_page.blocks.append(
                        OCRBlock(
                            text=got_text,
                            bbox=region.bbox,
                            confidence=got_conf,
                            order=len(ocr_page.blocks),
                            block_type="cell",
                            region_name=region.name,
                        )
                    )

            # Average confidence
            if ocr_page.blocks:
                ocr_page.confidence = sum(b.confidence for b in ocr_page.blocks) / len(ocr_page.blocks)
            pages.append(ocr_page)
        return pages

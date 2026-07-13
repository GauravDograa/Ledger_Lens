"""Pure helpers for building human-readable audit strings and progress summaries."""

from __future__ import annotations

from typing import Any


def summarize_state(state: dict[str, Any]) -> str:
    parts: list[str] = []
    if state.get("doc_type"):
        parts.append(f"doc_type={state['doc_type']}")
    if state.get("classifier_confidence") is not None:
        parts.append(f"clf_conf={state['classifier_confidence']:.2f}")
    if state.get("ocr_confidence") is not None:
        parts.append(f"ocr_conf={state['ocr_confidence']:.2f}")
    if state.get("layout_confidence") is not None:
        parts.append(f"layout_conf={state['layout_confidence']:.2f}")
    if state.get("extraction_confidence") is not None:
        parts.append(f"ext_conf={state['extraction_confidence']:.2f}")
    if state.get("validation_confidence") is not None:
        parts.append(f"val_conf={state['validation_confidence']:.2f}")
    if state.get("overall_confidence") is not None:
        parts.append(f"overall={state['overall_confidence']:.2f}")
    if state.get("auto_approved") is not None:
        parts.append(f"auto_approved={state['auto_approved']}")
    if state.get("requires_human_review"):
        parts.append(f"human_review={state.get('human_review_reason')}")
    return " | ".join(parts)

"""Compiled LangGraph state machine."""

from __future__ import annotations

import logging
import threading
from typing import Any

from langgraph.graph import END, START, StateGraph

from .edges import route_after_validation
from .nodes import (
    classifier_node,
    extraction_node,
    human_review_node,
    json_formatter_node,
    layout_node,
    ocr_node,
    supervisor_node,
    validation_node,
)
from .state import DocumentProcessingState

logger = logging.getLogger(__name__)

# Optional Redis checkpointer (falls back to in-memory if Redis is unavailable).
try:
    from langgraph.checkpoint.memory import MemorySaver

    _MEMORY_SAVER = MemorySaver()
    logger.info("using in-memory checkpointer (Redis checkpointer optional in Phase 1)")
except Exception:  # pragma: no cover
    _MEMORY_SAVER = None


def build_graph(checkpointer: Any | None = None) -> Any:
    """Construct the compiled LangGraph with optional checkpointer.

    If checkpointer is None, the graph uses an in-memory MemorySaver.
    The `interrupt_before=["human_review"]` argument makes the graph pause before
    the human_review node until `graph.update_state(...)` + `graph.invoke(None)`
    is called to resume.
    """
    builder = StateGraph(DocumentProcessingState)
    builder.add_node("classifier", classifier_node)
    builder.add_node("ocr", ocr_node)
    builder.add_node("supervisor", supervisor_node)
    builder.add_node("layout", layout_node)
    builder.add_node("extraction", extraction_node)
    builder.add_node("validation", validation_node)
    builder.add_node("human_review", human_review_node)
    builder.add_node("json_formatter", json_formatter_node)

    builder.add_edge(START, "classifier")
    builder.add_edge("classifier", "supervisor")
    builder.add_edge("supervisor", "ocr")
    builder.add_edge("ocr", "layout")
    builder.add_edge("layout", "extraction")
    builder.add_edge("extraction", "validation")

    # Conditional: human_review OR json_formatter
    builder.add_conditional_edges(
        "validation",
        route_after_validation,
        {"human_review": "human_review", "json_formatter": "json_formatter"},
    )

    builder.add_edge("human_review", "json_formatter")
    builder.add_edge("json_formatter", END)

    cp = checkpointer or _MEMORY_SAVER
    return builder.compile(checkpointer=cp, interrupt_before=["human_review"])


# ---------------------------------------------------------------- singleton --

_LOCK = threading.Lock()
_GRAPH = None


def get_graph_singleton() -> Any:
    global _GRAPH
    if _GRAPH is None:
        with _LOCK:
            if _GRAPH is None:
                _GRAPH = build_graph()
                logger.info("compiled LangGraph singleton")
    return _GRAPH


# Re-export under a shorter name used by other modules.
GRAPH_SINGLETON = None  # populated on first call to get_graph_singleton()


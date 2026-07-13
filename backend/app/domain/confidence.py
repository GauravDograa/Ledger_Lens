"""Confidence value object — clamps 0..1, supports hybrid `min` aggregation."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Confidence:
    """A normalized 0..1 confidence score.

    `min` of self-rated and structural gives a conservative hybrid estimate.
    """

    value: float

    def __post_init__(self) -> None:
        if not 0.0 <= self.value <= 1.0:
            raise ValueError(f"Confidence must be in [0, 1], got {self.value}")

    @classmethod
    def cap(cls, value: float, floor: float = 0.0, ceiling: float = 1.0) -> "Confidence":
        return cls(max(floor, min(ceiling, value)))

    @classmethod
    def hybrid(cls, self_rated: float, structural: float) -> "Confidence":
        """Conservative: take the minimum so a high self-rating can't mask a structural failure."""
        return cls(min(self_rated, structural))

    def __float__(self) -> float:
        return self.value

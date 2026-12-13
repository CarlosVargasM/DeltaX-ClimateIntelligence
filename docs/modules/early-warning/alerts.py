"""Evaluación de alertas para observaciones numéricas."""

from collections.abc import Mapping
from dataclasses import dataclass
from math import isfinite
from typing import Literal


def _validate_number(value: float, label: str) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{label} debe ser un número finito")
    if isinstance(value, float) and not isfinite(value):
        raise ValueError(f"{label} debe ser un número finito")


@dataclass(frozen=True)
class Threshold:
    metric: str
    limit: float
    direction: Literal["at_least", "at_most"]

    def __post_init__(self) -> None:
        if not isinstance(self.metric, str) or not self.metric.strip():
            raise ValueError("La métrica debe tener un nombre")
        _validate_number(self.limit, "El umbral")
        if self.direction not in ("at_least", "at_most"):
            raise ValueError("La dirección debe ser at_least o at_most")


@dataclass(frozen=True)
class AlertEvaluation:
    threshold: Threshold
    value: float | None
    status: Literal["triggered", "clear", "missing"]


def evaluate_alert(
    threshold: Threshold, observations: Mapping[str, float | None]
) -> AlertEvaluation:
    """Evalúa un umbral contra la observación de su métrica."""
    value = observations.get(threshold.metric)
    if value is None:
        return AlertEvaluation(threshold, None, "missing")

    _validate_number(value, f"La observación de {threshold.metric}")
    if threshold.direction == "at_least":
        triggered = value >= threshold.limit
    else:
        triggered = value <= threshold.limit
    return AlertEvaluation(threshold, value, "triggered" if triggered else "clear")

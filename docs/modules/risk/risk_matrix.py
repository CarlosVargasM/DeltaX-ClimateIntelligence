"""Clasificación de riesgos por probabilidad e impacto."""

from collections.abc import Sequence


class RiskMatrix:
    """Matriz con filas de probabilidad y columnas de impacto, desde 1."""

    def __init__(self, levels: Sequence[Sequence[str]]) -> None:
        if isinstance(levels, str):
            raise ValueError("La matriz debe contener filas de niveles.")
        rows = []
        for row in levels:
            if isinstance(row, str):
                raise ValueError("Cada fila debe ser una secuencia de niveles.")
            rows.append(tuple(row))
        if not rows or not rows[0]:
            raise ValueError("La matriz debe tener al menos una fila y una columna.")

        width = len(rows[0])
        if any(len(row) != width for row in rows):
            raise ValueError("Todas las filas deben tener la misma longitud.")
        if any(not isinstance(level, str) or not level.strip()
               for row in rows for level in row):
            raise ValueError("Cada celda debe tener un nivel de riesgo no vacío.")

        self._levels = tuple(rows)

    def classify(self, probability: int, impact: int) -> str:
        """Devuelve el nivel de la celda indicada por los dos puntajes."""
        for score, limit, name in (
            (probability, len(self._levels), "probabilidad"),
            (impact, len(self._levels[0]), "impacto"),
        ):
            if type(score) is not int or not 1 <= score <= limit:
                raise ValueError(f"El puntaje de {name} debe ser un entero entre 1 y {limit}.")
        return self._levels[probability - 1][impact - 1]

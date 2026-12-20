# DeltaX-Climate
Motor de inteligencia climática que integra observaciones satelitales, estaciones meteorológicas, registros históricos y modelos predictivos. Compara independientemente SatWeave, PARDIG y otros modelos para evaluar impactos agrícolas, económicos y territoriales.

## Series climáticas sintéticas mensuales

El generador local entrega un registro por mes, en orden cronológico, con
temperatura media en °C, precipitación acumulada en mm y origen `synthetic`.
Usa un perfil estacional ilustrativo de una ubicación ficticia del hemisferio
sur para pruebas de desarrollo. Funciona con Python 3.9+ y su biblioteca estándar.

```python
from datetime import date

from synthetic_climate import generate_monthly_series

series = generate_monthly_series(date(2024, 1, 1), date(2024, 12, 31), seed=42)
print(series[0])
```

El rango incluye ambos meses extremos y toma solo el año y el mes de cada fecha.
Un rango invertido por mes produce `ValueError`. Una misma semilla conserva los
valores de los meses compartidos entre consultas con rangos distintos.

Para ejecutar las pruebas locales, usa `python3 -m unittest discover -v`.

## Code for Earth · evaluación y cribado experimental
[Metodología, pruebas y limitaciones](docs/code-for-earth-2019-2026.md).

## ClimateSET / Code for Earth
[Motor de cribado y evidencia numérica compartida](docs/hazard-screening.md) · [Interfaz](docs/hazard-screening.html). No modifica motores existentes.

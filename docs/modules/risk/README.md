# DeltaX-Risk
Inteligencia territorial para identificar, monitorear y predecir riesgos climáticos, sequías, inundaciones, incendios, deslizamientos y eventos extremos. Evalúa exposición agrícola, pérdidas económicas, población afectada y vulnerabilidad comunitaria.

## Clasificación inicial de riesgos

Con Python 3.9 o superior, configura una matriz rectangular. Las filas
representan la probabilidad y las columnas, el impacto. Cada eje usa puntajes
enteros consecutivos desde 1. El nivel devuelto es la etiqueta configurada
en la celda correspondiente.

```python
from risk_matrix import RiskMatrix

# Escala ilustrativa de tres puntajes por eje.
matrix = RiskMatrix([
    ["bajo",  "bajo",  "medio"],
    ["bajo",  "medio", "alto"],
    ["medio", "alto",  "crítico"],
])

print(matrix.classify(probability=2, impact=3))  # alto
```

Define las dimensiones y etiquetas según el criterio territorial o tipo de
amenaza. Por ejemplo, el impacto puede representar una valoración de la
exposición agrícola o de la población afectada. El módulo recibe los puntajes
ya valorados y devuelve el nivel. Una matriz vacía, irregular o con etiquetas
vacías, y los puntajes inválidos, generan `ValueError`.

Ejecuta las pruebas locales desde la raíz del repositorio.

```sh
python3 -m unittest discover -v
```

## Metodologías institucionales
[Registro de fuentes y alcance](methodology.md). La entrada principal usa PARM, WMO 2015 e INFORM (agregación); context.html conserva la terminal previa.

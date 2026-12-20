# Code for Earth: primera etapa con datos territoriales existentes · 20 diciembre 2026

## Evidencia de datos y control de acceso

- EarthEngine [ejecución 50378367573](https://github.com/CarlosVargasM/DeltaX-EarthEngine/actions/runs/50378367573), intervalo 1–18 diciembre de 2026, resultado global failure. Se examinaron los artefactos numéricos más recientes por país/fuente dentro de esa misma ejecución: 58 SQLite (29 SV, 29 PA; no ATL08, ajeno a estas metodologías). Las 58 huellas SHA-256 y verificaciones rápidas de integridad SQLite resultaron correctas. Se conservaron sólo grupos con estado done, coincidencia de conteos esperados/válidos, máscara válida, valor finito y cuadrícula única en la ventana. Las 58 bases contienen registro nominal de los 25 territorios SV o los 3 PA respectivamente.
- Se encontraron ocho adquisiciones SV dentro del periodo pero ninguna observación utilizable, y 633 filas de progreso con error. PA: 64 adquisiciones, 9/29 fuentes con alguna observación válida, 3/3 sitios con algún valor, ocho fechas distintas, 468 grupos válidos, 821 grupos completamente enmascarados, 1.896.626 registros de celdas por banda y territorio dentro del intervalo, 1.016.486 válidos (no representan puntos independientes ni cobertura espacial completa), 88 filas de error. No se contabiliza la ausencia como cero. Fuentes con algún valor: ERA5-Land, GPM, Landsat 9, Sentinel-1, Sentinel-2 cloud probability/L1/L2, S5P aerosol index, NOAA OISST. No se interpreta la máscara nativa por sí sola como cielo despejado.
- Perú y República Dominicana: no aparecen en el alcance de esa ejecución; no se identificaron series comparables en las rutas y artefactos recientes de los cuatro repositorios revisados ni en las búsquedas de Drive. No se afirma que no existan datos en otros lugares.
- SV-05: [artefacto MRV de contexto meteorológico 17146742819](https://github.com/CarlosVargasM/DeltaX-MRV/actions/runs/50120935237/artifacts/17146742819), SHA-256 07778c6b7ab0e7e0211979afa5d239b6e9b4cc7d9af1e64c8b5b9b9edb480dde, dos celdas regionales (una referencia y otra candidata). Sólo últimos 90 días del archivo hasta 30 abril 2026; nunca se sustituye diciembre con ese periodo ni se extrapolan a toda SV-05.
- No se llamó a los proveedores ambientales ni se descargaron imágenes o series nuevas; sólo se leyeron ZIP archivados previamente y no se modificó MRV.

## Resultados calculados en datos existentes

| Diagnóstico | Resultado | Límite |
|---|---|---|
| CausaLCEI, cribado propio | 60 días de referencia (31 ene–31 mar) y 30 posteriores (1–30 abr) por cada una de dos celdas SV-05; percentiles de rango más próximo p90 de máxima diaria 34,32 y 36,92 °C, p10 de humedad radicular 0,38 y 0,43; 0/30 y 0/30 coocurrencias con ambos umbrales, sin faltantes | No SOM/CEI/causalidad, no umbral agronómico oficial, no prueba de que no hubiera estrés, referencia corta y estacional, celdas regionales, no parcelas. |
| Landsat 9, 8 dic | PNM: 1.619/2.522 celdas intersectadas despejadas terrestres conforme QA_PIXEL sin bits 0–5/7, QA_RADSAT=0; NDVI mediano 0,873469, LST mediana 34,651209 °C. Ancón 0/868, Biomuseo 0/170: nulo | No VCI sin referencia fenológica previa, no validación ML4Land sin referencia temporal/espacial independiente. Píxeles intersectados no ponderados por área de intersección. |
| ERA5-Land, 10 y 14 dic | Dos pares únicos del mismo píxel que intersecta Ancón y PNM: aire 26,974 y 30,665 °C; piel 27,170 y 31,529 °C (diferencias 0,197 y 0,864 K) | No comparación ML4Land con Landsat, fecha/hora distinta; no duplicar por territorio ni contar como referencia independiente. |
| GPM, 15 dic | Cuatro intervalos de 30 min por sitio (01:00–02:30 UTC), todos de intensidad 0 mm/h; 4/48, 8,33% de cobertura diaria | Total diario no evaluable, no concluir día sin precipitación. |
| NOAA OISST, 13 dic | Un píxel oceánico compartido por los tres sitios: SST 29,69 °C y anomalía nativa +1,98 °C respecto a su referencia implícita 27,71 °C | Anomalía ya provista por NOAA, no una climatología Sketchbook calculada, no temperatura de los parques ni tres observaciones independientes. |

Escalas y unidades verificadas en el catálogo oficial: [Landsat 9 C2 L2](https://developers.google.com/earth-engine/datasets/catalog/LANDSAT_LC09_C02_T1_L2), [GPM](https://developers.google.com/earth-engine/datasets/catalog/NASA_GPM_L3_IMERG_V07), [OISST](https://developers.google.com/earth-engine/datasets/catalog/NOAA_CDR_OISST_V2_1). No se calculó NDVI sobre píxeles con nube/agua/sombra o reflectancia fuera de rango; sin autocalibración contra el mismo dato para estimar exactitud.

## Estado de los 20 seleccionados

| Grupo | Proyecto(s) | Puerta territorial |
|---|---|---|
| Catálogo | GeoBridge | Metadatos ya verificados, no es modelo territorial; fuentes ya existentes. |
| Eventos compuestos | CausaLCEI | Cribado propio sobre datos archivados de dos celdas SV-05, sin validación independiente. |
| Vegetación/temperatura | ML Drought, ML4Land | NDVI/LST de PNM y pares ERA5 reales, pero falta referencia fenológica y pares coincidentes respectivamente. |
| Anomalías | Sketchbook Earth, Atmospheric Explorer | OISST nativo y otras instantáneas disponibles; falta climatología comparable y muestra temporal suficiente. No inferir IC sobre píxeles duplicados. |
| Atmósfera | AtmoLens, AIr-wise, AI4AirQuality, vAirify | S5P aerosol sólo una fecha válida, NO₂ sin celdas aptas en diciembre; falta serie regional de referencia y estaciones/pares válidos. S5P columna no equivale a concentración superficial. |
| Hidrología | TriHydrA, ML Flood, Atlantis, CW4Floods | GPM incompleto no es caudal ni inundación observada; faltan series de validación de caudal, ordinales o mapas numéricos de inundación independientes. |
| Calibración y extremos | Ibicus, ecPoint-Calibrate, UNSEEN-Open | Faltan series comparables modelo–observación y/o ensemble independiente suficiente. |
| Incendios | Pyroscope, Fire Front Radar, Wildfire Emission Explorer | Sin detecciones térmicas/FRP/GFAS y probabilidades-observaciones suficientes en el lote; MCD64A1 no equivale a detecciones activas. |

La evaluación de 20 candidatos permanece 12 originales/8 diagnósticos propios en pruebas ficticias. **Ninguno todavía aprobado para operación en los cuatro países**. Se ha ejecutado una prueba propia con datos reales archivados para eventos compuestos y diagnósticos de disponibilidad/calidad del resto; no se proclama un modelo calibrado.

## Reproducción

Scripts en `validation/territorial_archive_audit.py` y `validation/territorial_actual_diagnostics.py`. Copiar el manifiesto `validation/earthengine-dec01-18-manifest.json` a `manifest.json` en un directorio temporal privado, colocar allí los ZIP históricos de los IDs exactos indicados con los nombres del manifiesto y el ZIP SV05-weather.zip del artefacto indicado. Ejecutar `python validation/territorial_archive_audit.py DIRECTORIO` y `python validation/territorial_actual_diagnostics.py DIRECTORIO`. Se guardan salidas locales audit.json y actual-diagnostics.json; las bases y registros crudos no se incorporan a Git. El resumen agregado de esta ejecución está en `validation/territorial-2026-12-20-results.json`.

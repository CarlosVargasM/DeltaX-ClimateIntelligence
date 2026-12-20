# DeltaX · ClimateSET y Code for Earth — cribado transversal

Un motor en docs/hazard-screening.mjs y una interfaz en docs/hazard-screening.html. Los proyectos eligen métodos por contexto; no se duplican modelos ni fuentes, y se conservan los indicadores existentes. Cálculo y archivos JSON locales; no hay adquisición de imágenes, cambios MRV ni nuevas descargas históricas. Países SV, PE, DO y PA.

## ClimateSET

Fuente original [C3S/ECMWF/EIB](https://climateset.climate.copernicus.eu/) y [guía](https://climateset.climate.copernicus.eu/user-guide). Global: CMIP6 (~100 km) y ERA5 (~31 km); referencia 1991–2020, horizontes de décadas. Atribución Copernicus. Cálculo DeltaX independiente, aplica umbrales públicos de 66% de modelos que superan variabilidad interna y 80% de acuerdo direccional; no reproduce ajuste de sesgo ni significación original. Mínimo de tres modelos es regla de DeltaX, no requisito anunciado por ClimateSET. Sensibilidad sectorial debe aportarse de la fuente; no se infiere probabilidad, vulnerabilidad, pérdida o cumplimiento. Ningún voto se infiere de históricos cortos. La ausencia de señal no implica ausencia de riesgo. No se ha validado equivalencia con el visor ni conectado una API oficial: entrada numérica autorizada por JSON.

## Code for Earth

- GeoBridge 0.1.16 (MIT) y TriHydrA 0.5.2 Layer 1 (Apache-2.0) ya ejecutados con evidencia en [evaluación histórica](code-for-earth-2019-2026.md). Se reutilizan los resultados, sin instalar copias.
- Pyroscope/Tabula Caloris [repositorio GPL-3.0](https://github.com/filippi/pyroscope), licencias de datos separadas. Enlace independiente, sin copiar código. Agrupamiento numérico DeltaX previo no confirma incendio ni pronostica propagación.
- [Atlantis](https://github.com/opageo/atlantis): código Apache-2.0, dataset [CC BY 4.0](https://huggingface.co/datasets/opageo/atlantis), atribuir VIIRS/NOAA, MODIS/NASA, GFM/Copernicus y demás orígenes de la ficha. Requiere GDAL y algunos backends requieren credenciales; el adaptador [EarthEngine](https://github.com/CarlosVargasM/DeltaX-EarthEngine/blob/main/docs/code-for-earth.md) ejecuta la función upstream original de agregación numérica, versión 0.1.0rc2, sin pipeline de adquisición ni raster. Solo se permite calcular hectáreas a partir de fracción espacial explícita ya recortada a una única fecha. GFM puede proporcionar frecuencia de observaciones válidas: no representa hectáreas inundadas. Tampoco la media temporal. No sumar sensores y fechas. Cobertura territorial no demostrada.
- AtmoLens, AIr-wise y CausaLCEI: consumo de resultados de métodos independientes existentes en ClimateIntelligence, no código upstream ni pesos. PowerClimate Vision, Weather to Grid y VAE toolbox permanecen en evaluación; no bases europeas ni pesos activados fuera del dominio.

## Contratos

Input: method, country (SV/PE/DO/PA), territory (ID), kind (synthetic, projected, observed o mixed según método), source (URL HTTPS), as_of (YYYY-MM-DD). Los campos no comprueban autenticidad. ClimateSET requiere sector, scenario, horizon, reference_period, resolution_km y hazards; cada amenaza: hazard, group, indicator, unit, sensitive, models (model ID único, direction increase/decrease/unchanged, exceeds_variability boolean). Flood: sensor, date, fraction_basis (`spatial_area_fraction`, `observation_frequency` o `temporal_mean_spatial_fraction`), window_start/window_end si corresponde, cells (id, area_ha intersección no solapada, flood_fraction 0–1 o null, valid_observations opcional). Para bases temporales las hectáreas inundadas son siempre null y se informa media ponderada por área, no una probabilidad. No inventar áreas.

Ejecutar los motores existentes en su repositorio y envolver salida JSON en output, con contexto y method: verification, compound, grid o fire (python codeforearth_screening.py MÉTODO input.json), streamflow (python trihydra_adapter.py input.json --station-id ID), catalogue (python -m engine.copernicus_discovery ...). La interfaz prepara plantillas, importa resultados, evalúa estructura y exporta informe con su entrada, reutilizable en otros proyectos por importación. No mezcla métricas de riesgo, seguro, café, alimento o finanzas sin calibración.

Prueba: node --test tests/hazard-screening.test.mjs. Ejemplos sintéticos; no representan mediciones de territorios.

## Estado de la fuente ClimateSET

[Anuncio y respuesta oficial ECMWF (10 diciembre de 2026)](https://forum.ecmwf.int/t/climateset-a-new-c3s-tool-for-climate-hazard-screening/15738): ingestión de datos y documentación técnica aún pendientes en CDS según esa comunicación. Visor y generación de informes disponibles mediante aceptación de condiciones de uso. Consulta de catálogo exclusivamente por identificador oficial cuando se publique; no se utiliza una API privada ni se presume equivalencia de otras proyecciones. Los resultados del visor requieren atribución C3S/ECMWF/EIB, indicación de modificaciones y cumplimiento de la licencia; no se vuelcan informes privados o ubicaciones no autorizadas.

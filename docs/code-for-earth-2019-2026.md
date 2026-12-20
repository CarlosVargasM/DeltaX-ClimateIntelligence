# Code for Earth · evaluación 2018–2026 (20-12-2026)

Ámbito: SV, PE, DO, PA. No se crean repositorios; no se descargan imágenes ni se cambia MRV. Mantener máximo 90 días en las nuevas consultas/series. Los proyectos son experimentales; no se declara validación territorial ni equivalencia con código upstream. Las pruebas sintéticas sólo validan la lógica de software.

| Año | Proyecto y evidencia primaria | Destino consolidado | Decisión |
|---|---|---|---|
| 2026 | [GeoBridge](https://github.com/ECMWFCode4Earth/GeoBridge) (MIT, PyPI 0.1.16 alfa) | EarthEngine | Adaptador opcional de descubrimiento, sólo metadatos; dependencia fijada; rueda original verificada e instalada en GitHub Actions; 44 datasets C3S para consulta temperature. |
| 2026 | [TriHydrA](https://codeforearth.ecmwf.int/project/trihydra/) | NaturalResources | QC diario propio inicial y adaptador de [TriHydrA upstream 0.5.2, Apache-2.0, commit fijo](https://github.com/tara-nnum/TriHydrA/tree/5742ea09bdc457c51930a01e674a2cfec7be9382) para Layer 1; Layer 2/3 y validación de cuenca pendientes. |
| 2026 | [Atlantis](https://codeforearth.ecmwf.int/project/project-atlantis/) | EarthEngine / NaturalResources / ClimateIntelligence | Pendiente revisar código, licencia, datos numéricos y cobertura; no descargar rasters. |
| 2026 | [Tabula Caloris / Pyroscope](https://codeforearth.ecmwf.int/project/tabula-caloris/) | ClimateIntelligence Risk / EarlyWarning, Satellite | Agrupamiento espaciotemporal independiente de puntos térmicos; no reemplaza motor upstream, ni pronostica la propagación. |
| 2026 | [AtmoLens](https://atmosphere.copernicus.eu/code-earth-2026-developing-new-tools-air-quality-and-wildfire-monitoring) | ClimateIntelligence / Meteorology / Territory3D | Cribado de celdas conectadas inicial, umbral proporcionado; falta seguimiento de penachos y validación. |
| 2026 | [AIr-wise](https://github.com/ECMWFCode4Earth/AIr-wise) (Apache-2.0) | ClimateIntelligence Forecast | Error, sesgo y RMSE de pares. El modelo original usa CAMS Europa y reportes de Alemania; no activar sus pesos para SV/PE/DO/PA. Reentrenamiento y datos locales pendientes. No descargar históricos sin autorización. |
| 2026 | [CausaLCEI](https://codeforearth.ecmwf.int/project/causalcei/) | ClimateIntelligence Risk | Cribado de co-ocurrencia multivariable; no CEI entrenado ni causalidad; adaptar y calibrar a agricultura. |
| 2026 | [PowerClimate Vision](https://climate.copernicus.eu/code-earth-2026-exploring-innovative-solutions-through-climate-data) | ClimateIntelligence | Excluir base PECD europea, considerar método de escenarios; no incorporar fuente fuera de alcance. |
| 2026 | [CLAM](https://github.com/ECMWFCode4Earth/clam-ewc) | Meteorology / ClimateIntelligence | Evaluar WRF/WPS local; no duplicar CFD ni reemplazar fuentes NOAA/IMHPA. |
| 2026 | [Mvula](https://github.com/ECMWFCode4Earth/Challenges_2026) | ClimateIntelligence Forecast | Evaluar compresión de AIFS para dispositivos; pendiente código, licencia, error y recursos. |
| 2026 | [Weather to Grid](https://github.com/ECMWFCode4Earth/Challenges_2026) | ClimateIntelligence | Pronóstico subseasonal relacionado con energía; excluir entrenamiento no transferible. |
| 2026 | [VAE toolbox](https://codeforearth.ecmwf.int/projects/) | ClimateIntelligence | Revisión técnica pendiente; no incorporar por nombre solamente. |
| 2026 | [GIK-IceChain](https://github.com/ECMWFCode4Earth/Challenges_2026) | NaturalResources / Risk | Flujo de soporte retrospectivo para inundaciones en África Oriental; no importar datos africanos. |
| 2026 | [MUST](https://github.com/ECMWFCode4Earth/Challenges_2026) | Risk | Proyecto presentado, finalidad concreta y código pendientes de verificación; no integrado. |
| 2025 | [Fire Front Radar](https://eu-space.europa.eu/news/observer-how-code-earth-turns-open-source-collaboration-tools-earth-system-science) | ClimateIntelligence | Candidato complementario a Tabula Caloris: riesgo predictivo vs observación; no duplicar fuente ni afirmar disponibilidad. |
| 2025 | [AI4AirQuality](https://codeforearth.ecmwf.int/project/ai4airquality-high-resolution-air-pollution-downscaling/) | ClimateIntelligence / Meteorology | Evaluar transferencia fuera de Europa; no usar pesos europeos sin validación. |
| 2025 | [WEAVE](https://eu-space.europa.eu/news/observer-how-code-earth-turns-open-source-collaboration-tools-earth-system-science) | ClimateIntelligence | Método de eventos compuestos; no importar PECD europeo ni duplicar CausaLCEI. |
| 2024 | [vAirify](https://codeforearth.ecmwf.int/project/vairify/) | ClimateIntelligence | Reutilizar verificación de pares; validar estaciones y unidades antes de operar. |
| 2024 | [SunVizor](https://eu-space.europa.eu/news/observer-how-code-earth-turns-open-source-collaboration-tools-earth-system-science) | ClimateIntelligence | Comparar metodología con radiación existente; no añadir fuente duplicada. |
| 2023 | [Sketchbook Earth](https://codeforearth.ecmwf.int/project/sketchbook-earth-illustrated-climate-chronicles-2023/) | ClimateIntelligence | Anomalías, evaluar contra motor actual y periodo de referencia; no descargar nuevos históricos. |
| 2023 | [Atmospheric Explorer](https://github.com/ECMWFCode4Earth/atmospheric-explorer) | MRV / EarthEngine | Candidato de exploración de flujos CAMS; no sustituye MRV ni estima captura por finca. |
| 2022 | [Ibicus](https://github.com/ecmwf-projects/ibicus) (Apache-2.0) | ClimateIntelligence | Prioridad alta: corrección de sesgo de modelos climáticos y evaluación multivariable. Calibración independiente con series de referencia suficientes; no ajustar con sólo 90 días ni activar sin evidencia. |
| 2022 | [CW4Floods](https://www.ecmwf.int/en/about/media-centre/science-blog/2022/ecmwf-summer-weather-code-2022) | NaturalResources | Validación hidrológica con observaciones ciudadanas CrowdWater. No fuente nueva hasta verificar cobertura y calidad. |
| 2022 | [Wildfire emission explorer](https://www.ecmwf.int/en/about/media-centre/science-blog/2022/ecmwf-summer-weather-code-2022) | ClimateIntelligence / MRV | Evaluación de emisiones de incendios; reutilizar CAMS si está disponible, no contabilizar emisiones como captura evitada directamente. |
| 2021 | [ML4Land](https://www.ecmwf.int/en/about/media-centre/science-blog/2021/ecmwf-summer-weather-code-2021) | EarthEngine / ClimateIntelligence | Predicción regional de temperatura superficial; evaluar contra datos Landsat existentes. |
| 2021 | [AQ bias correction](https://www.ecmwf.int/en/about/media-centre/science-blog/2021/ecmwf-summer-weather-code-2021) | ClimateIntelligence | Antecedente de AIr-wise: no duplicar correctores de sesgo. |
| 2020 | [DeepGEFF](https://www.ecmwf.int/en/about/media-centre/science-blog/2020/ecmwf-summer-weather-code-driver-innovation) | ClimateIntelligence | Aprendizaje profundo para peligro de incendio; comparar con Fire Front Radar antes de incorporar. |
| 2020 | [UNSEEN-Open](https://www.ecmwf.int/en/about/media-centre/science-blog/2020/ecmwf-summer-weather-code-driver-innovation) | ClimateIntelligence / Risk | Evaluar extremos infrecuentes con ensembles; no descargar históricos adicionales sin autorización. |
| 2018 | [ecPoint-PyCal](https://www.ecmwf.int/en/newsletter/157/news/ecmwfs-summer-weather-code) | Meteorology / ClimateIntelligence | Calibración de lluvia a escala puntual; contrastar con estaciones NOAA/IMHPA y métodos actuales antes de cambiar el motor. |
| 2019 | [ML Flood](https://github.com/ECMWFCode4Earth/ml_flood) (MIT) | ClimateIntelligence / NaturalResources | Evaluar modelo frente a Atlantis, no reusar pesos sin validación. |
| 2019 | [ML Drought](https://github.com/ECMWFCode4Earth/ml_drought) | ClimateIntelligence / FoodSecurity | Proyecto migrado; verificar mantenimiento y licencia antes de importar. |

Revisión selectiva histórica, no inventario exhaustivo de todas las ediciones 2018–2026. El catálogo del programa contiene desafíos y proyectos: un desafío no equivale a software entregado. Fuentes existentes (p. ej. ERA5) no se añaden de nuevo. Verificar licencias, versiones, validez en los cuatro países, referencia local independiente, resolución y disponibilidad antes de promover una metodología científica a producción.

## Ejecución preliminar

En ClimateIntelligence: `python -m unittest test_codeforearth_screening -v` y `python codeforearth_screening.py {verification,compound,grid,fire} input.json`. Entradas numéricas ya alineadas, sin fuentes nuevas. Los umbrales son parámetros de cribado, no valores calibrados.
En NaturalResources: `python -m unittest test_streamflow_qc -v` y `python streamflow_qc.py input.json`. Caudal en m³/s, lluvia en mm, fecha diaria. No se imputan faltantes.
En EarthEngine: `python -m unittest test_copernicus_discovery -v`; instalar opcionalmente `requirements-geobridge.txt`, después `python -m engine.copernicus_discovery temperature --service c3s`. Catálogo local de GeoBridge, no descarga ni autenticación. El catálogo no comprueba disponibilidad de datos.

## Evidencia de cambios iniciales
- NaturalResources: 3 pruebas unitarias de cribado, [CI exitosa](https://github.com/CarlosVargasM/DeltaX-NaturalResources/actions/runs/50645329481).
- ClimateIntelligence: 4 pruebas unitarias de cribado, [CI exitosa](https://github.com/CarlosVargasM/DeltaX-ClimateIntelligence/actions/runs/50645326025).
- EarthEngine: 2 pruebas del adaptador con doble, [CI exitosa](https://github.com/CarlosVargasM/DeltaX-EarthEngine/actions/runs/50645323843). La instalación local no encontró el paquete, pero [CI con paquete real](https://github.com/CarlosVargasM/DeltaX-EarthEngine/actions/runs/50645475138) instaló por hash la rueda GeoBridge 0.1.16 y retornó 44 resultados de catálogo C3S para temperature.

- [TriHydrA original 0.5.2 / Layer 1](https://github.com/CarlosVargasM/DeltaX-NaturalResources/actions/runs/50645688492): instalación y ejecución real con datos sintéticos; 45 días, 44 no faltantes, 1 día faltante y 1 caudal negativo detectados; 7/9 comprobaciones evaluables, 77,78% cobertura de evidencia. No validación territorial. Seis pruebas unitarias de NaturalResources pasaron. GeoBridge y TriHydrA originales son los dos componentes externos ejecutados; el resto del software es cribado propio o evaluación pendiente.

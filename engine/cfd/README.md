# Motor CFD compartido DeltaX
Motor original local trasladado sin alteraciones a ClimateIntelligence. Acopla aire tridimensional incompresible, agua somera, topografía, arrastre vegetal, cierre turbulento, temperatura, vapor, condensación, lluvia, aerosoles e intercambio sensible/latente. No se descarga información meteorológica ni se escribe en MRV.

## Ejecución del servidor
Python 3.13. Instalar requirements.txt y ejecutar desde engine/cfd:

    python runtime.py --seconds 30 --frames 5 --out results --db results.sqlite

Para un escenario suministrado por otro motor, añadir --scenario scenario.json.
Contrato: scenario_id, kind (controlled o territorial_input), bed y depth en matrices y,x, dx/dz en metros, nz, periodic [y,x], wind [u,v] en m/s. Campos opcionales: temperature (K), vapor/cloud/rain/aerosol (kg/kg), surface_temperature (K), vegetation_lad (m²/m³), land_drag, smagorinsky, manning. El consumidor debe proporcionar las geometrías y condiciones reales; ninguna ubicación se infiere.

Salida: manifest.json, frames NPZ con campos SI, pathlines.npz, y SQLite opcional con cfd_runs y cfd_run_assets. SQL separado, sin migrar bases centrales. Exportación científica original mediante run_cfd.py --output escena.vtm. Los motores consumidores comparten el mismo código.

## Límites
Malla cartesiana de altura única, agua promediada en profundidad, interfaz atmosférica fija, límites periódicos o impermeables; microfísica y turbulencia simplificadas. Verificación numérica no equivale a validación física experimental ni pronóstico operativo para Panamá. No se publica una nueva interfaz ni se da por implementada la realidad aumentada.

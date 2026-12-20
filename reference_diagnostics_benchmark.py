"""Code for Earth acceptance diagnostics; synthetic inputs only, no operational feeds.

Original vAirify adapter executed from a verified temporary source tree.
Sketchbook Earth: independent implementation of published monthly anomalies.
ML4Land: independent linear-regression diagnostic, not its trained model.
VCI: independent FAO formula, not code copied from ML Drought.
"""
from pathlib import Path
import json
import math
import sys
import numpy as np
import pandas as pd
import xarray as xr
from sklearn.linear_model import LinearRegression


def vairify(root):
    sys.path.insert(0, str(Path(root).resolve()))
    from etl.src.in_situ.openaq_adapter import enrich_with_forecast_data
    from etl.src.forecast.forecast_data import ForecastDataType

    class SyntheticForecast:
        def enrich_in_situ_measurements(self, measurements, requested):
            assert set(requested) == {ForecastDataType.SURFACE_PRESSURE,
                                      ForecastDataType.TEMPERATURE}
            return [(m, {ForecastDataType.SURFACE_PRESSURE: 101300.,
                         ForecastDataType.TEMPERATURE: 273.}) for m in measurements]

    original = [(0.01, "ppm"), (10., "ppb"), (20.5, "µg/m³")]
    records = [{"metadata": {}, "no2": {"value": v, "unit": u,
                "original_value": v, "original_unit": u}} for v, u in original]
    results = enrich_with_forecast_data(records, SyntheticForecast())
    outputs = [r["no2"]["value"] for r in results]
    ideal = 0.01 * 46.01 * 101300 / (8.314462618 * 273)
    assert all(r["no2"]["unit"] == "µg/m³" for r in results)
    assert all((r["no2"]["original_value"], r["no2"]["original_unit"]) == item
               for r, item in zip(results, original))
    assert all(r["metadata"]["estimated_surface_pressure_pa"] == 101300
               and r["metadata"]["estimated_temperature_k"] == 273 for r in results)
    assert math.isclose(outputs[0], outputs[1], rel_tol=1e-12)
    assert math.isclose(outputs[0], ideal, rel_tol=0.002)
    assert outputs[2] == 20.5
    return {"kind": "original adapter with synthetic forecast double",
            "input_no2": original, "output_ug_m3": outputs,
            "ideal_gas_reference_ug_m3": ideal,
            "original_values_and_units_preserved": True}


def sketchbook():
    # Input values and already-computed baseline (not actual ERA5 observations).
    current = xr.DataArray([[[282.], [294.]], [[283.], [292.]]],
        dims=("time", "lat", "lon"),
        coords={"time": pd.to_datetime(["2026-01-01", "2026-02-01"]),
                "lat": [0., 60.], "lon": [0.]})
    reference = xr.DataArray([[[280.], [290.]], [[np.nan], [291.]]],
        dims=("month", "lat", "lon"),
        coords={"month": [1, 2], "lat": [0., 60.], "lon": [0.]})
    anomalies = current.groupby("time.month") - reference
    weights = np.cos(np.deg2rad(current.lat))
    weighted = anomalies.weighted(weights).mean(("lat", "lon"))
    full_weights = weights.broadcast_like(anomalies)
    coverage = full_weights.where(anomalies.notnull()).sum(("lat", "lon")) / full_weights.sum(("lat", "lon"))
    assert np.allclose(weighted.values, [8 / 3, 1.])
    assert np.allclose(coverage.values, [1., 1 / 3])
    assert np.isnan(anomalies.values[1, 0, 0])
    return {"kind": "independent published method with supplied synthetic monthly reference",
            "weighted_observed_anomaly_K": weighted.values.tolist(),
            "area_coverage_fraction": coverage.values.tolist(),
            "missing_preserved": True}


def ml4land():
    # Chronological train/holdout separation; outputs are skin temperatures.
    xtrain = np.array([290, 292, 294, 296, 298, 300]).reshape(-1, 1)
    ytrain = xtrain[:, 0] + 3.
    xtest = np.array([291, 293, 295, 297]).reshape(-1, 1)
    ytest = xtest[:, 0] + 4.  # Deliberate regime shift in fictional holdout.
    model = LinearRegression().fit(xtrain, ytrain)
    prediction = model.predict(xtest)
    rmse = lambda x: float(np.sqrt(np.mean((x - ytest) ** 2)))
    baseline, model_rmse = rmse(xtest[:, 0]), rmse(prediction)
    assert np.isclose(baseline, 4.) and np.isclose(model_rmse, 1.)
    return {"kind": "independent synthetic linear-regression diagnostic, not upstream trained model",
            "train_samples": len(xtrain), "later_holdout_samples": len(xtest),
            "naive_air_temperature_baseline_rmse_K": baseline,
            "synthetic_skin_temperature_model_rmse_K": model_rmse,
            "prediction_target": "surface skin temperature, not air temperature"}


def vci(ndvi, low, high):
    if any(v is None or not math.isfinite(v) or not -1 <= v <= 1
           for v in (ndvi, low, high)):
        return None
    if not low < high or not low <= ndvi <= high:
        return None  # Outside supplied reference: no inference, not clipped.
    return 100. * (ndvi - low) / (high - low)


def drought():
    valid = [vci(v, .2, .6) for v in [.3, .5, .2]]
    invalid = [vci(None, .2, .6), vci(.3, .3, .3), vci(.7, .2, .6),
               vci(.3, .6, .2), vci(float("nan"), .2, .6)]
    assert np.allclose(valid, [25, 75, 0])
    assert invalid == [None] * 5
    return {"kind": "independent FAO VCI formula, not ML Drought original",
            "synthetic_vci_pct": valid, "invalid_or_outside_reference": invalid,
            "classification": None, "reference": "supplied same phenological period"}


if __name__ == "__main__":
    print(json.dumps({"input": "synthetic", "operational": False,
                      "vairify": vairify(sys.argv[1]), "sketchbook": sketchbook(),
                      "ml4land": ml4land(), "drought": drought()},
                     indent=2, ensure_ascii=False, allow_nan=False))

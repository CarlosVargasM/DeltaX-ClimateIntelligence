"""Synthetic numerical checks of pinned upstream files (not production forecasts)."""
import argparse
import importlib.util
import json
import math
from pathlib import Path
import sys

import numpy as np


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def verify_discharge(module, predicted, observed):
    """Require aligned, finite, nonnegative, one-dimensional discharge pairs."""
    p, o = np.asarray(predicted, dtype=float), np.asarray(observed, dtype=float)
    if p.ndim != 1 or o.ndim != 1 or p.shape != o.shape or len(o) < 2:
        raise ValueError("Require at least two aligned discharge pairs")
    valid = np.isfinite(p) & np.isfinite(o) & (p >= 0) & (o >= 0)
    count = int(valid.sum())
    if count < 2:
        raise ValueError("Insufficient valid discharge pairs")
    p, o = p[valid], o[valid]
    return dict(pairs=count, excluded=int(len(valid)-count),
                rmse_m3_s=module.RMSE(p, o), bias_m3_s=module.ME(p, o),
                nse=module.NSE(p, o) if np.var(o) > 0 else None)


def benchmark(root):
    ml = load_module("original_ml_flood", root / "ml_flood/verification.py")
    flood = verify_discharge(ml, [1, 3, 3, 3, -1, np.nan], [1, 2, 3, 4, 5, 6])
    assert flood["pairs"] == 4 and flood["excluded"] == 2
    assert math.isclose(flood["rmse_m3_s"], math.sqrt(.5))
    assert math.isclose(flood["bias_m3_s"], 0)
    assert math.isclose(flood["nse"], .6)
    assert verify_discharge(ml, [1, 2, 3, 4], [1, 2, 3, 4])["nse"] == 1
    assert verify_discharge(ml, [1, 2], [1, 1])["nse"] is None
    try:
        verify_discharge(ml, [1, 2], [1])
    except ValueError:
        pass
    else:
        raise AssertionError("Misaligned series accepted")
    sys.path.insert(0, str(root / "vairify"))
    converter = load_module("original_vairify", root / "vairify/etl/src/common/unit_converter.py")
    original = converter.convert_ppm_to_mgm3(
        1.0, converter.PollutantType.NITROGEN_DIOXIDE, 101300.0, 273.0)
    # Independent ideal gas mass concentration: ppm * g/mol * mol/m3 * 1e-3.
    reference_mg_m3 = 1.0 * 46.01 * 101300 / (8.314462618 * 273) * 1e-3
    assert math.isclose(original / 1000, reference_mg_m3, rel_tol=.002)
    assert 998 < original / reference_mg_m3 < 1002
    return {"input": "synthetic", "operational": False,
            "ml_flood_original_verification": flood,
            "vairify_original_unit_audit": {
                "pollutant": "NO2", "ppm": 1.0, "pressure_pa": 101300,
                "temperature_k": 273, "original_return": original,
                "original_return_interpretation": "ug/m3",
                "reference_mg_m3": reference_mg_m3,
                "original_to_reference_ratio": original / reference_mg_m3,
                "adopted": False}}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("source_dir", type=Path)
    print(json.dumps(benchmark(ap.parse_args().source_dir), indent=2, allow_nan=False))

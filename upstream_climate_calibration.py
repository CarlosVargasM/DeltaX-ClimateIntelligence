"""Pure numerical verification of original ecPoint and UNSEEN utilities."""
import argparse
import importlib
import importlib.util
import json
import math
import os
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import xarray as xr


def source_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def verify_ecpoint(root):
    ks = source_module("ecpoint_original_ks", root / "ecpoint_ks.py")
    # Two disjoint synthetic error distributions, one candidate breakpoint.
    data = pd.DataFrame({"rain_mm": [10.0]*10+[20.0]*10,
                         "error_mm": [-2.0]*10+[2.0]*10})
    result, n = ks.ks_test_engine(data, "rain_mm", "error_mm", 1)
    row = result.iloc[0]
    expected_p = 2 / math.comb(20, 10)
    assert n == 20 and len(result) == 1 and row["breakpoint"] == 20.0
    assert math.isclose(row["dStatValue"], 1.0)
    # The field named pValue contains negative natural log(p), not p itself.
    p = math.exp(-row["pValue"])
    assert math.isclose(p, expected_p, rel_tol=1e-10)
    return {"pairs": n, "breakpoint_mm": float(row["breakpoint"]),
            "KS_D": float(row["dStatValue"]), "neg_log_p": float(row["pValue"]),
            "p_value": p, "calibration_applied": False}


def verify_unseen(root):
    # Legacy module constructs a CDS client at import time. Give it a dummy
    # loopback URL and key in this benchmark process; no retrieve is invoked.
    os.environ["CDSAPI_URL"] = "http://127.0.0.1:9"
    os.environ["CDSAPI_KEY"] = "synthetic:synthetic"
    sys.path.insert(0, str(root))
    prep = importlib.import_module("unseen_original.preprocess")
    times = pd.to_datetime(["2024-02-01", "2024-03-01", "2024-04-01"])
    monthly = xr.DataArray([[10., 10.], [20., np.nan], [30., 30.]],
                           coords={"time": times, "member": [0, 1]}, dims=("time", "member"))
    result = prep.season_mean(monthly, 1)
    expected = (29*10 + 31*20 + 30*30)/90
    actual = float(result.sel(year=2024, member=0))
    assert math.isclose(actual, expected)
    assert np.isnan(result.sel(year=2024, member=1))
    return {"months": 3, "days_weighted": 90, "members": 2,
            "valid_members": 1, "incomplete_members": 1,
            "weighted_mean": actual, "incomplete_mean": None,
            "extreme_return_period_estimated": False}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("source_dir", type=Path)
    root = ap.parse_args().source_dir.resolve()
    print(json.dumps({"input": "synthetic", "operational": False,
                     "ecpoint_original_ks": verify_ecpoint(root),
                     "unseen_original_season_mean": verify_unseen(root)},
                     indent=2, allow_nan=False))

"""Numerical acceptance checks of original atmospheric/fire utilities.
Only synthetic numeric fixtures; no data retrieval, trained weights, or maps.
"""
import argparse
import importlib.util
import json
import math
import os
from pathlib import Path
import sys
import warnings

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy import stats
import xarray as xr


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def safe_interpolate(module, means, sigmas, hours, leads):
    means, sigmas = np.asarray(means, float), np.asarray(sigmas, float)
    hours, leads = np.asarray(hours), np.asarray(leads)
    if (means.shape != sigmas.shape or means.ndim == 0 or
            len(leads) != means.shape[0] or not len(leads) or
            not np.isfinite(means).all() or not np.isfinite(sigmas).all() or
            (sigmas <= 0).any() or not np.isfinite(leads).all() or
            not np.isfinite(hours).all() or (np.diff(leads) <= 0).any() or
            (hours < leads[0]).any() or (hours > leads[-1]).any() or
            not np.equal(leads, leads.astype(int)).all() or
            not np.equal(hours, hours.astype(int)).all()):
        raise ValueError("Invalid uncertainty/lead data or extrapolation requested")
    return module.interpolate_mu_sigma(means, sigmas, hours, leads.tolist())


def airwise(root):
    dist = load_module("airwise_original_distributions", root / "airwise_distributions.py")
    interp = load_module("airwise_original_interpolation", root / "airwise_interpolation.py")
    bins = [(0, 8), (8, 12), (12, np.inf)]
    p = [float(dist.gaussian_aqi_bin_probability(np.array(10.), 2., lo, hi, transform="physical"))
         for lo, hi in bins]
    np.testing.assert_allclose(p, [stats.norm.cdf(-1), stats.norm.cdf(1)-stats.norm.cdf(-1), 1-stats.norm.cdf(1)])
    assert math.isclose(sum(p), 1)
    mix = np.log1p(np.array([9., 19.]))
    median = float(dist.mixture_physical_quantile(.5, mix, .15))
    assert math.isclose(median, math.sqrt(200)-1, abs_tol=1e-7)
    crps = float(dist.gaussian_mixture_crps(np.array([1.]), .2, np.array(1.)))
    assert math.isclose(crps, .2*(math.sqrt(2)-1)/math.sqrt(math.pi), abs_tol=1e-12)
    mu, sigma = safe_interpolate(interp, [1,4], [1,8], [0,1,2,3], [0,3])
    np.testing.assert_allclose(mu, [1,2,3,4])
    np.testing.assert_allclose(sigma, [1,2,4,8])
    # The original clamps beyond the last native step. Our guard refuses
    # extrapolation and nonphysical uncertainty before passing the inputs.
    cm, cs = interp.interpolate_mu_sigma(np.array([1.,4.]), np.array([1.,8.]), [4], [0,3])
    assert float(cm[0]) == 4 and float(cs[0]) == 8
    for sigmas, hours in [([1,0], [0,3]), ([1,8], [4]), ([1,8], [-1])]:
        try:
            safe_interpolate(interp, [1,4], sigmas, hours, [0,3])
        except ValueError:
            pass
        else:
            raise AssertionError("Invalid uncertainty inputs accepted")
    return {"arbitrary_concentration_bin_probabilities": p,
            "probability_sum": sum(p), "mixture_median": median,
            "crps_log_space": crps, "interpolated_means": mu.tolist(),
            "interpolated_sigma": sigma.tolist(), "invalid_guard_cases": 3,
            "original_clamps_beyond_native_lead": True, "country_thresholds_applied": False}


def interval(module, samples):
    # Avoid reporting confidence intervals for absent/nonfinite or singleton
    # samples; no independence is asserted beyond these synthetic fixtures.
    a = np.asarray(samples, float)
    a = a[np.isfinite(a)]
    if a.size < 2:
        return None
    return module.confidence_interval(a).tolist()


def atmosphere(root):
    home = root / "isolated-home"
    home.mkdir(exist_ok=True)
    os.environ["HOME"] = str(home)
    sys.path.insert(0, str(root))
    dt = load_module("atmospheric_original_transformations",
                     root / "atmospheric_explorer/api/data_interface/data_transformations.py")
    ci = interval(dt, [-1, 0, 1, np.nan])
    expected = float(stats.t.ppf(.975, 2) / math.sqrt(3))
    np.testing.assert_allclose(ci, [-expected, 0, expected])
    assert interval(dt, [np.nan]) is None
    assert interval(dt, [4, np.inf]) is None
    data = xr.Dataset({"test": ("longitude", [0,1,2,3,4])},
                      coords={"longitude": [0,90,180,270,359]})
    shifted = dt.shifting_long(data)
    assert shifted.longitude.values.tolist() == [-180,-90,-1,0,90]
    assert shifted.test.values.tolist() == [2,3,4,0,1]
    duplicate = dt.shifting_long(xr.Dataset(coords={"longitude": [-180,180]}))
    assert len(np.unique(duplicate.longitude)) == 1 and duplicate.longitude.size == 2
    # Retain diagnostic on the original's cyclic-coordinate collision.
    return {"valid_samples": 3, "discarded_samples": 1, "ci95": ci,
            "missing_or_singleton_interval": None,
            "shifted_longitudes": shifted.longitude.values.tolist(),
            "values_reordered": shifted.test.values.tolist(),
            "duplicate_longitude_detected": True, "flux_or_mrv_estimate": False}


def wildfire(root):
    mod = load_module("wildfire_original_reader", root / "gfas_reader.py")
    # Synthetic amounts per point (kg), not GFAS native rates or actual fire
    # records. Explicitly avoid calling the class constructor (PostGIS).
    data = gpd.GeoDataFrame({"amount_kg": [2.,3.,7.,np.nan]},
                           geometry=gpd.points_from_xy([.01,.02,.11,.21], [.01]*4),
                           crs="EPSG:4326")
    grouped = mod.GfasActivityReader.aggregate_by_cluster(
        None, data=data.copy(), res=.1, functions=["sum","count"], columns_to_group=[])
    sums = grouped["amount_kg_sum"].tolist()
    counts = grouped["amount_kg_count"].tolist()
    assert sums == [5.,7.,0.] and counts == [2,1,0]
    guarded = [float(v) if c else None for v,c in zip(sums,counts)]
    assert guarded == [5.,7.,None]
    assert math.isclose(sum(v for v in guarded if v is not None), 12.)
    return {"synthetic_points": 4, "valid_points": 3, "grid_degrees": .1,
            "cells": len(grouped), "cell_amounts_kg": guarded, "valid_counts": counts,
            "input_sum_kg": float(data.amount_kg.sum()), "aggregated_sum_kg": 12.,
            "original_empty_cell_sum": 0., "unknown_cell_after_guard": None,
            "database_connected": False, "gfas_rate_conversion_performed": False}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("source_dir", type=Path)
    root = ap.parse_args().source_dir.resolve()
    print(json.dumps({"input": "synthetic", "operational": False,
                     "airwise": airwise(root), "atmospheric_explorer": atmosphere(root),
                     "wildfire_emission_explorer": wildfire(root)},
                     indent=2, allow_nan=False))

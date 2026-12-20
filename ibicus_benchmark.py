"""Benchmark offline, synthetic only, for original Ibicus 1.3.1.
Temperature additive bias correction; not a calibrated territorial model.
"""
import json
from importlib.metadata import version
from math import sin, pi

def synthetic_series():
    """60-day calibration + 30-day independent validation; no external data."""
    reference=[295+2*sin(2*pi*i/30) for i in range(90)]
    return reference[:60], [x+3 for x in reference[:60]], reference[60:]

def run_benchmark():
    if version("ibicus")!="1.3.1":raise RuntimeError("Unvalidated Ibicus version")
    import numpy as np
    from ibicus.debias import LinearScaling
    reference, model, holdout=synthetic_series()
    r=np.asarray(reference,dtype=float).reshape(-1,1,1)
    h=np.asarray(model,dtype=float).reshape(-1,1,1)
    obs=np.asarray(holdout,dtype=float).reshape(-1,1,1)
    method=LinearScaling.from_variable("tas",running_window_mode=False)
    rows=[]
    for label, offset in (("stationary_bias",3),("changed_bias",5)):
        raw=obs+offset
        corrected=method.apply(r,h,raw,progressbar=False,parallel=False,failsafe=False)
        def scores(v):
            errors=v-obs
            return {"bias_K":float(np.mean(errors)),"mae_K":float(np.mean(np.abs(errors))),
                    "rmse_K":float(np.sqrt(np.mean(errors**2)))}
        rows.append({"scenario":label,"raw":scores(raw),"corrected":scores(corrected)})
    return {"method":"Ibicus 1.3.1 LinearScaling tas","input":"synthetic","operational":False,
            "calibration_days":60,"validation_days":30,"results":rows}
if __name__=="__main__":print(json.dumps(run_benchmark(),indent=2,allow_nan=False))

"""Independent acceptance diagnostics inspired by published project DESCRIPTIONS.
All examples are fictional. No upstream algorithms/weights, external observations,
operational thresholds, or forecasts are implied. Standard library only.
"""
from datetime import date, datetime, timedelta
from collections import defaultdict
from statistics import median
from math import isclose, sqrt
import json
from codeforearth_screening import finite, grid_events, compound_screen


def adaptive_events(grid, reference, factor, min_cells):
    if len(reference) < 5 or not all(finite(v) for v in reference):
        raise ValueError("valid supplied reference required")
    if not finite(factor) or factor <= 0 or type(min_cells) is not int or min_cells < 2:
        raise ValueError("invalid screening controls")
    center = median(reference)
    mad = median(abs(v - center) for v in reference)
    if mad <= 0:
        return {"status": "insufficient_reference_variability", "threshold": None, "events": []}
    threshold = center + factor * mad
    result = grid_events(grid, threshold)
    events = []
    for event in result["events"]:
        if event["cell_count"] < min_cells:
            continue
        cells = event["cells"]
        height = max(i for i, _ in cells) - min(i for i, _ in cells) + 1
        width = max(j for _, j in cells) - min(j for _, j in cells) + 1
        events.append({**event, "bbox_aspect_ratio": max(height, width) / min(height, width),
                       "centroid_cell": [sum(x[k] for x in cells)/len(cells) for k in (0,1)]})
    return {"status": "experimental", "threshold": threshold,
            "missing_cells": result["missing_cells"], "events": events,
            "rejected_small_components": len(result["events"]) - len(events)}


def overlap_candidates(before, after, minimum_iou):
    if not finite(minimum_iou) or not 0 < minimum_iou <= 1:
        raise ValueError("invalid overlap")
    pairs = []
    for i, a in enumerate(before):
        sa = set(a["cells"])
        for j, b in enumerate(after):
            sb = set(b["cells"])
            if not sa or not sb:
                raise ValueError("empty component")
            iou = len(sa & sb) / len(sa | sb)
            if iou >= minimum_iou:
                pairs.append({"previous": i, "next": j, "iou": iou,
                    "shift_in_grid_cells": [b["centroid_cell"][k] - a["centroid_cell"][k]
                                            for k in (0,1)]})
    # Candidate links only; splits, mergers and disjoint motion are unresolved.
    return pairs


def regime_screen(records, regimes):
    dates = [date.fromisoformat(r["date"]) for r in records]
    if len(dates) != len(set(dates)) or dates != sorted(dates):
        raise ValueError("ordered unique days required")
    if dates and (dates[-1] - dates[0]).days >= 90:
        raise ValueError("maximum 90 calendar days")
    summary = defaultdict(lambda: {"days_supplied":0, "complete":0, "compound":0,
                                  "episode_lengths_days":[]})
    last_day = last_regime = None
    prior_compound = False
    for item, day in zip(records, dates):
        regime = item["regime"]
        rules = regimes.get(regime)
        if not rules or len(rules) < 2:
            raise ValueError("unknown regime or insufficient rules")
        status = compound_screen(item["values"], rules)["status"]
        s = summary[regime]
        s["days_supplied"] += 1
        if status != "incomplete":
            s["complete"] += 1
        if status == "compound":
            s["compound"] += 1
            if prior_compound and last_regime == regime and day-last_day == timedelta(days=1):
                s["episode_lengths_days"][-1] += 1
            else:
                s["episode_lengths_days"].append(1)
        prior_compound = status == "compound"
        last_day, last_regime = day, regime
    for s in summary.values():
        s["observed_compound_fraction"] = s["compound"] / s["complete"] if s["complete"] else None
        s["incomplete_days"] = s["days_supplied"] - s["complete"]
    return {"regimes": dict(summary), "causal_attribution": False,
            "regimes_supplied_not_inferred": True}


def utc(value):
    t = datetime.fromisoformat(value.replace("Z","+00:00"))
    if t.utcoffset() != timedelta(0):
        raise ValueError("UTC required")
    return t


def fire_probability_verification(records):
    """Only explicitly provided probabilities of identical binary events; never FOPI indices."""
    leads = defaultdict(lambda: {"matched":0, "missing":0, "sum_sq":0.})
    keys = set()
    for r in records:
        if r.get("product") != "PoF" or not r.get("event_definition") or not r.get("cell"):
            raise ValueError("explicit PoF, event and cell required")
        t0, t = utc(r["initialization"]), utc(r["valid_time"])
        lead = (t-t0).total_seconds()/3600
        if not 0 < lead <= 240:
            raise ValueError("invalid lead for 10-day diagnostic")
        k = (r["cell"], t, lead, r["event_definition"])
        if k in keys:
            raise ValueError("duplicate verification key")
        keys.add(k)
        p, o = r.get("probability"), r.get("observed_event")
        if p is not None and (not finite(p) or not 0 <= p <= 1):
            raise ValueError("invalid probability")
        if o is not None and (type(o) is not int or o not in (0,1)):
            raise ValueError("observation must be binary or unavailable")
        group = leads[lead]
        if p is None or o is None:
            group["missing"] += 1
        else:
            group["matched"] += 1
            group["sum_sq"] += (p-o)**2
    if records:
        valid_times = [utc(r["valid_time"]) for r in records]
        if max(valid_times)-min(valid_times) > timedelta(days=90):
            raise ValueError("maximum 90 days")
    return [{"lead_hours": lead, "pairs": s["matched"], "missing":s["missing"],
             "brier_score":s["sum_sq"]/s["matched"] if s["matched"] else None}
            for lead, s in sorted(leads.items())]


def downscale_diagnostic(coarse, ancillary, areas):
    """Hypothetical fine-cell contrasts, not an atmospheric or ML model."""
    if not finite(coarse) or coarse < 0 or not ancillary or len(ancillary)!=len(areas):
        raise ValueError("invalid inputs")
    if not all(finite(a) and a>0 for a in areas):
        raise ValueError("positive areas required")
    if not all(finite(v) for v in ancillary):
        return None
    center = sum(a*v for a,v in zip(areas,ancillary))/sum(areas)
    fine = [coarse + v - center for v in ancillary]
    if min(fine)<0:
        return None
    assert isclose(sum(a*v for a,v in zip(areas,fine))/sum(areas),coarse)
    return fine


def run():
    g1=[[1,1,1,1,1,None],[1,10,11,10,1,1],[1,1,1,1,1,1],[20,1,1,1,1,1]]
    g2=[[2,2,2,2,2,None],[2,2,11,12,11,2],[2,2,2,2,2,2],[20,2,2,2,2,2]]
    a=adaptive_events(g1,[4,5,5,6,6,7,4,5],3,3)
    b=adaptive_events(g2,[5,6,6,7,7,8,5,6],3,3)
    links=overlap_candidates(a["events"],b["events"],.5)
    assert a["threshold"]==8 and b["threshold"]==9
    assert all(x["events"][0]["cell_count"]==3 and x["events"][0]["bbox_aspect_ratio"]==3
               and x["missing_cells"]==1 and x["rejected_small_components"]==1 for x in (a,b))
    assert links==[{"previous":0,"next":0,"iou":.5,"shift_in_grid_cells":[0.,1.]}]
    assert adaptive_events(g1,[5]*5,3,3)["threshold"] is None
    regs={"A":{"heat":("ge",30),"moisture":("le",.2)},
          "B":{"heat":("ge",28),"moisture":("le",.3)}}
    vals=[("A",32,.1),("A",31,.15),("A",33,None),("A",34,.1),
          ("B",29,.4),("B",29,.2),("B",30,.3),("B",None,.2)]
    daily=[{"date":f"2026-12-{i:02d}","regime":r,"values":{"heat":h,"moisture":m}}
           for i,(r,h,m) in enumerate(vals,1)]
    compound=regime_screen(daily,regs)
    assert compound["regimes"]["A"]["episode_lengths_days"]==[2,1]
    assert compound["regimes"]["A"]["complete"]==3 and compound["regimes"]["A"]["compound"]==3
    assert compound["regimes"]["B"]["episode_lengths_days"]==[2]
    assert compound["regimes"]["B"]["complete"]==3 and compound["regimes"]["B"]["compound"]==2
    def row(cell, day, p, obs):
        return {"cell":cell,"product":"PoF","event_definition":"fictional binary ignition event",
                "initialization":"2026-12-01T00:00:00Z","valid_time":f"2026-12-{day:02d}T00:00:00Z",
                "probability":p,"observed_event":obs}
    forecast=[row("a",2,.8,1),row("b",2,.2,0),row("c",2,.5,None),
              row("a",3,.7,0),row("b",3,.3,1)]
    verification=fire_probability_verification(forecast)
    assert verification[0]["pairs"]==2 and verification[0]["missing"]==1 and isclose(verification[0]["brier_score"],.04)
    assert verification[1]["pairs"]==2 and isclose(verification[1]["brier_score"],.49)
    for invalid in ([{**forecast[0],"probability":1.2}],
                    [forecast[0],forecast[0]],[{**forecast[0],"product":"FOPI"}]):
        try:
            fire_probability_verification(invalid)
        except ValueError: pass
        else: raise AssertionError("invalid forecast accepted")
    areas=[1,1,2,2]
    fine=downscale_diagnostic(20,[0,4,6,4],areas)
    assert fine==[16,20,22,20]
    target=[15,20,23,20]  # Independently specified fictional fine reference.
    rmse=lambda x:sqrt(sum(a*(p-o)**2 for a,p,o in zip(areas,x,target))/sum(areas))
    assert isclose(rmse(fine),sqrt(.5))
    assert downscale_diagnostic(20,[None,4,6,4],areas) is None
    assert downscale_diagnostic(1,[0,4,6,4],areas) is None
    return {"input":"synthetic","operational":False,
            "atmolens_inspired":{"step1":a,"step2":b,"candidate_links":links},
            "causalcei_inspired":compound,"fire_front_radar_inspired":verification,
            "ai4airquality_inspired":{"fine_values":fine,"area_weighted_mean":20,
                "coarse_baseline_rmse":rmse([20]*4),"fine_diagnostic_rmse":rmse(fine),
                "units":"fictional concentration units","invalid_or_missing_returns_null":True}}
if __name__ == "__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))

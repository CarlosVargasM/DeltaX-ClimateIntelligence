"""Independent numeric screening inspired by Code for Earth projects.
No upstream model weights; not an operational forecast or causal attribution.
"""
import argparse
import json
import math
from datetime import datetime, timedelta
from collections import defaultdict

def finite(x): return type(x) in (int,float) and math.isfinite(x)

def forecast_verification(pairs):
    """Pairs must already be matched by location, UTC time, pollutant and unit."""
    valid=[(r["forecast"],r["observed"]) for r in pairs if finite(r.get("forecast")) and finite(r.get("observed"))]
    n=len(valid)
    errors=[p-o for p,o in valid]
    return {"matched":n,"missing":len(pairs)-n,"bias":sum(errors)/n if n else None,
            "mae":sum(map(abs,errors))/n if n else None,
            "rmse":math.sqrt(sum(e*e for e in errors)/n) if n else None}

def compound_screen(observations, rules):
    """Transparent co-occurrence, not a fitted CEI or cause-trigger algorithm."""
    if not rules: raise ValueError("at least one rule required")
    triggered=[]; missing=[]
    for k,(direction,threshold) in rules.items():
        if direction not in ("ge","le") or not finite(threshold): raise ValueError("invalid rule")
        x=observations.get(k)
        if not finite(x): missing.append(k)
        elif (direction=="ge" and x>=threshold) or (direction=="le" and x<=threshold): triggered.append(k)
    return {"triggered":triggered,"missing":missing,"status":"incomplete" if missing else "compound" if len(triggered)>=2 else "not_compound",
            "causal_attribution":False}

def grid_events(grid, threshold):
    """Four-neighbour clusters above a supplied threshold, missing stays unknown."""
    if not finite(threshold) or not grid or any(len(row)!=len(grid[0]) for row in grid):
        raise ValueError("invalid rectangular grid/threshold")
    cells={(i,j) for i,row in enumerate(grid) for j,x in enumerate(row) if finite(x) and x>=threshold}
    result=[]
    while cells:
        seed=min(cells); cells.remove(seed); stack=[seed]; component=[]
        while stack:
            i,j=stack.pop(); component.append((i,j))
            for n in ((i+1,j),(i-1,j),(i,j+1),(i,j-1)):
                if n in cells: cells.remove(n);stack.append(n)
        result.append({"cells":sorted(component),"cell_count":len(component),
            "peak":max(grid[i][j] for i,j in component)})
    return {"events":result,"missing_cells":sum(not finite(x) for row in grid for x in row)}

def distance_km(a,b):
    x,y=map(math.radians,(a["lat"],b["lat"]))
    dlat=y-x; dlon=math.radians(b["lon"]-a["lon"])
    h=math.sin(dlat/2)**2+math.cos(x)*math.cos(y)*math.sin(dlon/2)**2
    return 6371*2*math.asin(math.sqrt(min(1,max(0,h))))

def fire_clusters(rows, radius_km, hours):
    """Connected components of numeric hotspot detections; no confirmed fire or perimeter."""
    if not finite(radius_km) or radius_km<=0 or not finite(hours) or hours<=0:raise ValueError("invalid thresholds")
    rows=list(rows); ids=set(); times=[]
    for r in rows:
        if not isinstance(r.get("id"),str) or not r["id"] or r["id"] in ids:raise ValueError("unique detection id required")
        ids.add(r["id"])
        if not finite(r.get("lat")) or not -90<=r["lat"]<=90 or not finite(r.get("lon")) or not -180<=r["lon"]<=180:raise ValueError("invalid coordinates")
        t=datetime.fromisoformat(r["time"].replace("Z","+00:00"))
        if t.tzinfo is None: raise ValueError("timezone required")
        times.append(t)
    if times and max(times)-min(times)>timedelta(days=90): raise ValueError("maximum 90 days")
    parent=list(range(len(rows)))
    def root(i):
        while parent[i]!=i:
            parent[i]=parent[parent[i]];i=parent[i]
        return i
    order=sorted(range(len(rows)),key=lambda i:times[i])
    for pos,i in enumerate(order):
        for k in range(pos-1,-1,-1):
            j=order[k]
            if (times[i]-times[j]).total_seconds()>hours*3600:break
            if distance_km(rows[i],rows[j])<=radius_km:parent[root(i)]=root(j)
    groups=defaultdict(list)
    for i in order:groups[root(i)].append(i)
    return [{"detection_ids":[rows[i]["id"] for i in g],"first":times[g[0]].isoformat(),
            "last":times[g[-1]].isoformat(),"detections":len(g),
            "max_frp_mw":max((rows[i]["frp_mw"] for i in g if finite(rows[i].get("frp_mw")) and rows[i]["frp_mw"]>=0),default=None)}
            for g in groups.values()]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("method",choices=["verification","compound","grid","fire"])
    p.add_argument("input")
    a=p.parse_args()
    with open(a.input,encoding="utf-8") as f: d=json.load(f)
    fn={"verification":forecast_verification,"compound":compound_screen,"grid":grid_events,"fire":fire_clusters}[a.method]
    result=fn(d) if a.method=="verification" else fn(**d)
    print(json.dumps({"method":"DeltaX screening (not upstream)","result":result},indent=2,allow_nan=False))
if __name__=="__main__": main()

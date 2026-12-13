import json
from gaez import catalog,sample
layers=catalog("RES05-SIX","HP0120","AGERA5","HIST")
# AVOC is an explicitly selected published crop code for this connectivity test.
# This does not assert the maize code or change crop selection in DeltaX.
rows=[]
for water in ["HRLM","HILM"]:
    matches=[r for r in layers if r["crop"]=="AVOC" and r["water"]==water]
    assert len(matches)==1
    for country,lon,lat in [("SLV",-88.79,13.64),("PER",-79.84,-6.77),("DOM",-71.23,18.81),("PAN",-80.43,7.96)]:
        rows.append({"country":country,"crop":"AVOC","water":water,"result":sample(matches[0]["url"],lon,lat)})
with open("gaez-live.json","w") as f:json.dump({"published_layers":layers,"connectivity_test":rows},f,indent=2,allow_nan=False)
print(json.dumps(rows,indent=2))
assert all(any(r["country"]==c and r["result"]["value"] is not None for r in rows) for c in ["SLV","PER","DOM","PAN"])

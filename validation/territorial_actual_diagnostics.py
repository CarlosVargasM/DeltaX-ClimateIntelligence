"""Read-only diagnostics of already archived actual measurements and reanalysis.
No complete climate/ML validation, no new feed, no model calibration.
"""
from pathlib import Path
from collections import defaultdict
from datetime import date, timedelta, datetime, timezone
import sqlite3, zipfile, csv, io, json, math, hashlib, statistics, sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from project_diagnostics_benchmark import regime_screen

P=Path(sys.argv[1]).resolve()
a=json.loads((P/'audit.json').read_text())
accepted={(r['country'],r['source'],r['territory'],r['asset'],r['band']):r for r in a['records']}
def native_cells(country,source,bands):
    db=sqlite3.connect(f'file:{P}/{country}-{source}.sqlite?mode=ro',uri=True)
    q='SELECT territory,asset,band,grid,col,row,value,valid FROM observation WHERE band IN ('+','.join('?' for _ in bands)+')'
    out=defaultdict(dict)
    for t,asset,b,g,c,r,v,valid in db.execute(q,bands):
        if (country,source,t,asset,b) not in accepted:continue
        # Keep masked cells for denominators; never use stored sentinel.
        out[t,asset,g,c,r][b]=float(v) if valid==1 and v is not None and math.isfinite(v) else None
    db.close()
    return out

def quantile_nearest(x,p):
    return sorted(x)[max(0,math.ceil(p*len(x))-1)]
def weather():
    path=P/'SV05-weather.zip'
    assert hashlib.file_digest(path.open('rb'),'sha256').hexdigest()=='07778c6b7ab0e7e0211979afa5d239b6e9b4cc7d9af1e64c8b5b9b9edb480dde'
    with zipfile.ZipFile(path) as z:
        p=json.loads(z.read('sv05-weather-provenance.json'))
        results=[]
        for sc in p['scenarios']:
            raw=z.read(sc['daily_file'])
            assert hashlib.sha256(raw).hexdigest()==sc['daily_sha256']
            end=date.fromisoformat(p['period'][1]); begin=end-timedelta(days=89)
            rows=[]
            for r in csv.DictReader(io.StringIO(raw.decode())):
                day=date.fromisoformat(r['date'])
                if not begin<=day<=end:continue
                def valid(v,lo,hi):
                    try: x=float(v)
                    except (ValueError,TypeError):return None
                    return x if math.isfinite(x) and lo<=x<=hi else None
                rows.append({'date':day.isoformat(),'regime':'supplied_reference_cell',
                             'values':{'heat':valid(r['T2M_MAX'],-50,60),'moisture':valid(r['GWETROOT'],0,1)}})
            assert len(rows)==90 and [r['date'] for r in rows]==[(begin+timedelta(days=i)).isoformat() for i in range(90)]
            train,hold=rows[:60],rows[60:]
            ref=[r['values'] for r in train if None not in r['values'].values()]
            assert len(ref)==60
            heat=quantile_nearest([r['heat'] for r in ref],.9)
            moisture=quantile_nearest([r['moisture'] for r in ref],.1)
            out=regime_screen(hold,{'supplied_reference_cell':{'heat':('ge',heat),'moisture':('le',moisture)}})
            result=out['regimes']['supplied_reference_cell']
            results.append({'source':'archived gridded NASA POWER context, not station nor parcel observations',
                            'cell':sc['cell'],'role':sc['roles'],'reference_dates':[train[0]['date'],train[-1]['date']],
                            'holdout_dates':[hold[0]['date'],hold[-1]['date']],
                            'reference_count':len(ref),'heat_p90_C':heat,'root_zone_wetness_p10':moisture,
                            'result':result,'max_heat_holdout_C':max(r['values']['heat'] for r in hold if r['values']['heat'] is not None),
                            'min_root_zone_wetness_holdout':min(r['values']['moisture'] for r in hold if r['values']['moisture'] is not None)})
        return results

def landsat():
    cells=native_cells('PA','landsat9',['SR_B4','SR_B5','ST_B10','QA_PIXEL','QA_RADSAT'])
    groups=defaultdict(lambda:{'raw_cells':0,'clear_land_cells':0,'ndvi':[],'lst_C':[]})
    for (t,asset,g,x,y),b in cells.items():
        row=groups[t,asset];row['raw_cells']+=1
        q=b.get('QA_PIXEL');sat=b.get('QA_RADSAT')
        if q is None or sat is None or q!=int(q) or sat!=int(sat) or int(q)&(0b10111111) or int(sat)!=0:continue
        row['clear_land_cells']+=1
        if b.get('SR_B4') is not None and b.get('SR_B5') is not None:
            red=b['SR_B4']*.0000275-.2; nir=b['SR_B5']*.0000275-.2
            if 0<=red<=1 and 0<=nir<=1 and nir+red>0:row['ndvi'].append((nir-red)/(nir+red))
        if b.get('ST_B10') is not None and b['ST_B10']>0:
            kelvin=b['ST_B10']*.00341802+149
            if 200<=kelvin<=370:row['lst_C'].append(kelvin-273.15)
    return [{'territory':t,'asset':asset,'raw_cells':r['raw_cells'],'clear_land_cells':r['clear_land_cells'],
             'ndvi_cells':len(r['ndvi']),'ndvi_median':statistics.median(r['ndvi']) if r['ndvi'] else None,
             'lst_cells':len(r['lst_C']),'lst_median_C':statistics.median(r['lst_C']) if r['lst_C'] else None,
             'clear_cells_fraction':r['clear_land_cells']/r['raw_cells']}
            for (t,asset),r in sorted(groups.items())]

def era5():
    cells=native_cells('PA','era5_land',['temperature_2m','skin_temperature'])
    dedup={}
    for (t,asset,g,x,y),b in cells.items():
        if b.get('temperature_2m') is None or b.get('skin_temperature') is None:continue
        k=(asset,g,x,y)
        v=(b['temperature_2m'],b['skin_temperature'])
        if k in dedup:assert dedup[k]['v']==v
        else:dedup[k]={'v':v,'territories':set()}
        dedup[k]['territories'].add(t)
    return [{'asset':a,'native_cell':f'{g[:8]}:{x}:{y}','territories':sorted(r['territories']),
             'air_C':r['v'][0]-273.15,'skin_C':r['v'][1]-273.15,'skin_minus_air_K':r['v'][1]-r['v'][0]}
            for (a,g,x,y),r in sorted(dedup.items())]

def sea():
    cells=native_cells('PA','sea_temp',['sst','anom'])
    result={}
    for (t,asset,g,x,y),b in cells.items():
        if b.get('sst') is None or b.get('anom') is None:continue
        k=(asset,g,x,y);v=(b['sst'],b['anom'])
        if k not in result:result[k]={'v':v,'territories':set()}
        else:assert result[k]['v']==v
        result[k]['territories'].add(t)
    return [{'asset':a,'territories':sorted(r['territories']),'sst_C':r['v'][0]*.01,'source_anomaly_C':r['v'][1]*.01,
             'reference_implied_C':(r['v'][0]-r['v'][1])*.01} for (a,g,x,y),r in sorted(result.items())]

def gpm():
    r=defaultdict(list)
    for x in a['records']:
        if x['country']=='PA' and x['source']=='gpm' and x['band']=='precipitation' and x['valid_cells']==x['total_cells']:
            r[x['territory'],x['day']].append(x)
    return [{'territory':t,'day':d,'complete_snapshots':len({x['stamp_ms'] for x in s}),
             'expected_30min_snapshots_per_day':48,'first_utc':datetime.fromtimestamp(min(x['stamp_ms'] for x in s)/1000,timezone.utc).isoformat(),
             'last_utc':datetime.fromtimestamp(max(x['stamp_ms'] for x in s)/1000,timezone.utc).isoformat(),
             'sum_over_available_intervals_mm':sum(x['mean_native']*.5 for x in s),
             'daily_total_mm':sum(x['mean_native']*.5 for x in s) if {x['stamp_ms'] for x in s}=={int(datetime.fromisoformat(d+'T00:00:00+00:00').timestamp()*1000)+i*1800000 for i in range(48)} and len(s)==48 else None}
            for (t,d),s in sorted(r.items())]

res={'weather_sv05':weather(),'landsat9_pa':landsat(),'era5_native_pairs_pa':era5(),'oisst_unique_cells_pa':sea(),'gpm_pa':gpm(),
     'status':'real archived input diagnostics only; no independent ground-truth validation'}
(P/'actual-diagnostics.json').write_text(json.dumps(res,indent=2,allow_nan=False))
print(json.dumps(res,indent=2,allow_nan=False))

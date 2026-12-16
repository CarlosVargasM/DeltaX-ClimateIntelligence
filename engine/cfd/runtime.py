"""Shared CFD batch runtime. No network, no MRV database dependency."""
import argparse, datetime, hashlib, json, os, sqlite3, uuid
from pathlib import Path
import numpy as np
from engine import Grid
from atmosphere import Atmosphere
from flow_diagnostics import diagnostics
from pathlines import Pathlines

ROOT=Path(__file__).resolve().parent

def default_scenario():
    y,x=np.indices((18,24));bed=7*np.exp(-((x-15)**2+(y-9)**2)/7.)
    bed[3:6,12:15]=12.
    depth=np.maximum(0,1.5-bed)
    temperature=np.full((10,18,24),293.);temperature[1:4,6:10,7:11]=298.
    lad=np.zeros_like(temperature);lad[:2,10:14,8:12]=.8
    return dict(scenario_id='controlled',kind='controlled',bed=bed.tolist(),depth=depth.tolist(),dx=10.,dz=5.,nz=10,periodic=[True,True],wind=[5.,1.],temperature=temperature.tolist(),vapor=.017,cloud=.002,surface_temperature=np.where(depth>0,298.,305.).tolist(),vegetation_lad=lad.tolist())

def model_from_config(c):
    if c.get('kind') not in ('controlled','territorial_input') or not isinstance(c.get('scenario_id'),str) or not c['scenario_id'].strip():
        raise ValueError('scenario_id and valid kind required')
    bed=np.asarray(c['bed'],float);depth=np.asarray(c['depth'],float)
    nz=c['nz']; dx=float(c['dx']);dz=float(c['dz'])
    large=os.environ.get('CFD_PRESSURE_SOLVER')=='amg'
    if type(nz) is not int or not np.isfinite([dx,dz]).all() or min(dx,dz)<=0 or bed.ndim!=2 or nz<3 or (not large and nz>64) or (not large and bed.size*nz>100000):
        raise ValueError('grid invalid or exceeds batch resource limit')
    wind=np.asarray(c.get('wind',[0,0]),float)
    if wind.shape!=(2,) or not np.isfinite(wind).all(): raise ValueError('invalid wind')
    g=Grid(bed,dx,dz,nz,tuple(c.get('periodic',[False,False])))
    optional=('temperature','vapor','cloud','rain','aerosol','surface_temperature','vegetation_lad','land_drag','smagorinsky','manning','rain_fall_speed')
    model=Atmosphere(g,depth,wind=wind,**{k:c[k] for k in optional if k in c})
    if 'soil_column' in c:
        from soil_column import SoilColumn
        model.soil=SoilColumn(**c['soil_column'])
    return model

def seeds(m,count=100):
    d=m.grid.dx;dz=m.grid.dz
    if count is not None and (type(count) is not int or count<1):raise ValueError('trajectory seed count must be positive or None for all')
    def indices(n):
        return np.arange(n) if count is None or count>=n else np.linspace(0,n-1,count,dtype=int)
    z,y,x=np.where(m.mask); picks=indices(len(x))
    air=np.column_stack(((x[picks]+.5)*d,(y[picks]+.5)*d,(z[picks]+.5)*dz))
    y,x=np.where(m.h>1e-5); picks=indices(len(x))
    water=np.column_stack(((x[picks]+.5)*d,(y[picks]+.5)*d,(m.grid.bed+m.h)[y[picks],x[picks]]+.05))
    return Pathlines(m,air,'air'),Pathlines(m,water,'water')

def snapshot(m,path):
    wet=m.h>1e-5
    water_u=np.divide((m.qx+np.roll(m.qx,1,1))/2,m.h,out=np.zeros_like(m.h),where=wet)
    water_v=np.divide((m.qy+np.roll(m.qy,1,0))/2,m.h,out=np.zeros_like(m.h),where=wet)
    soil_fields={} if m.soil is None else dict(soil_water_fraction=m.soil.water_content(),soil_layer_thickness_m=m.soil.dz,soil_active=m.soil.active,soil_infiltration_m_s=m.soil.infiltration_m_s,soil_cumulative_infiltration_m=m.soil.cumulative_infiltration_m)
    np.savez_compressed(path,time_s=m.time,dx_m=m.grid.dx,dz_m=m.grid.dz,bed_m=m.grid.bed,air_mask=m.mask,wind_velocity_m_s=np.stack(m.cell_velocity()),water_depth_m=m.h,water_velocity_m_s=np.stack((water_u,water_v)),pressure_perturbation_pa=m.pressure,temperature_K=m.temperature,vapor_kg_kg=m.vapor,cloud_kg_kg=m.cloud,rain_kg_kg=m.rain,rain_terminal_velocity_m_s=m.terminal_rain_velocity(),aerosol_kg_kg=m.aerosol,precipitation_mm_h=m.precipitation*3600,model_precipitation_mm_h=m.model_precipitation*3600,external_water_exchange_kg=m.external_water_exchange_kg,reference_surface_pressure_pa=m.reference_surface_pressure_pa,evaporation_kg_m2_s=m.evaporation,eddy_viscosity_m2_s=m.viscosity()-m.air_viscosity*m.mask,**diagnostics(m),**soil_fields)

def execute(c,seconds,out,db=None,frames=5):
    if not np.isfinite(seconds) or seconds<=0: raise ValueError('duration must be finite and positive')
    if type(frames) is not int or frames<2: raise ValueError('at least two output frames required')
    m=model_from_config(c); initial=m.total_water_mass();air,water=seeds(m,c.get('trajectory_seed_count',100))
    near_weather=None
    if 'near_surface_weather' in c:
        from weather_forcing import NearSurfaceWeather
        near_weather=NearSurfaceWeather(m,c['near_surface_weather'],seconds)
    forcing=c.get('surface_weather_forcing')
    forcing_index=0
    if forcing is not None:
        if not forcing or forcing[0]['start_s']!=0 or forcing[-1]['end_s']<seconds:raise ValueError('archived weather does not cover requested duration')
        for i,row in enumerate(forcing):
            if not np.isfinite([row['start_s'],row['end_s'],row['precipitation_kg_m2_s']]).all() or row['end_s']<=row['start_s'] or row['precipitation_kg_m2_s']<0 or (i and row['start_s']!=forcing[i-1]['end_s']):raise ValueError('invalid or discontinuous weather forcing')
        observed_mask=np.asarray(c['surface_precipitation_mask'],bool)
        if observed_mask.shape!=m.h.shape:raise ValueError('weather forcing mask does not match grid')
    run_id=str(uuid.uuid4());out=Path(out)/run_id;out.mkdir(parents=True,exist_ok=False)
    steps=0; snapshot(m,out/f'frame_{0:0{max(3,len(str(frames-1)))}d}.npz')
    for i,target in enumerate(np.linspace(0,seconds,frames)[1:],1):
        while target-m.time>1e-9:
            dt=min(.8*m.stable_dt(),target-m.time)
            if os.environ.get('CFD_PRESSURE_SOLVER')!='amg':dt=min(.2,dt)
            if forcing is not None:
                while forcing_index+1<len(forcing) and m.time>=forcing[forcing_index]['end_s']-1e-9:forcing_index+=1
                row=forcing[forcing_index]
                dt=min(dt,row['end_s']-m.time)
                m.prescribed_surface_precipitation=(row['precipitation_kg_m2_s'],observed_mask)
            if not np.isfinite(dt) or dt<=0 or m.time+dt<=m.time:raise RuntimeError('time integration cannot advance')
            m.step(dt)
            if near_weather is not None:near_weather.advance(m.time,dt)
            air.advance(m);water.advance(m);steps+=1
        snapshot(m,out/f'frame_{i:0{max(3,len(str(frames-1)))}d}.npz')
    np.savez_compressed(out/'pathlines.npz',time_s=np.array([v[0] for v in air.history]),air_xyz_m=np.array([v[1] for v in air.history]),water_xyz_m=np.array([v[1] for v in water.history]))
    fields=(m.u,m.v,m.w,m.h,m.pressure,m.temperature,m.vapor,m.cloud,m.rain,m.aerosol)
    report=dict(steps=steps,simulated_seconds=m.time,external_water_exchange_kg=m.external_water_exchange_kg,water_mass_relative_error=abs(m.total_water_mass()-initial-m.external_water_exchange_kg)/max(initial,abs(m.external_water_exchange_kg),1.),max_divergence_s_inv=float(np.max(np.abs(m.divergence()))),min_depth_m=float(m.h.min()),all_fields_finite=all(np.isfinite(f).all() for f in fields))
    report['numerical_acceptance']=bool(report['all_fields_finite'] and report['min_depth_m']>=-1e-12 and report['water_mass_relative_error']<1e-10 and report['max_divergence_s_inv']<1e-8)
    files=[{'relative_path':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size} for p in sorted(out.glob('*.npz'))]
    manifest=dict(schema='deltax.cfd.run.v1',run_id=run_id,created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),scenario_id=c['scenario_id'],scenario_kind=c['kind'],source_revision=os.environ.get('CFD_REVISION','local'),physical_validation='controlled numerical model; not operationally validated',axes='air arrays z,y,x; velocity components x,y,z; water arrays y,x; coordinates local Cartesian metres',diagnostics=report,assets=files)
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2,allow_nan=False))
    if db is not None:
        with sqlite3.connect(db) as con:
            con.executescript((ROOT/'sql/001_cfd_runs.sql').read_text())
            con.execute('INSERT INTO cfd_runs VALUES(?,?,?,?,?,?,?,?,?)',(run_id,manifest['created_utc'],c['scenario_id'],c['kind'],manifest['source_revision'],m.time,int(report['numerical_acceptance']),json.dumps(c,allow_nan=False),json.dumps(report,allow_nan=False)))
            con.executemany('INSERT INTO cfd_run_assets VALUES(?,?,?,?)',[(run_id,f['relative_path'],f['sha256'],f['bytes']) for f in files])
            if con.execute('PRAGMA integrity_check').fetchone()[0]!='ok': raise RuntimeError('SQLite integrity failed')
    return manifest

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--scenario',type=Path);p.add_argument('--seconds',type=float,default=30.);p.add_argument('--frames',type=int,default=5);p.add_argument('--out',type=Path,required=True);p.add_argument('--db',type=Path);a=p.parse_args()
    c=json.loads(a.scenario.read_text()) if a.scenario else default_scenario()
    r=execute(c,a.seconds,a.out,a.db,a.frames);print(json.dumps(r,indent=2));raise SystemExit(0 if r['diagnostics']['numerical_acceptance'] else 1)

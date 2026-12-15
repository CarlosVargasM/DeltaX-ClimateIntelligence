"""Execute a reproducible, coupled physical scenario without external inputs.
Use --output to export the final common physical fields in VTK (optional).
"""
import argparse,json
from pathlib import Path
import numpy as np
from engine import Grid
from atmosphere import Atmosphere


def execute(seconds=30.,output=None):
    y,x=np.indices((18,24));bed=7*np.exp(-((x-15)**2+(y-9)**2)/7.)
    bed[3:6,12:15]=12. # idealized obstacle, not a real building
    depth=np.maximum(0,1.5-bed)
    grid=Grid(bed,10.,5.,10,(True,True))
    temperature=np.full((10,18,24),293.);temperature[1:4,6:10,7:11]=298.
    lad=np.zeros_like(temperature);lad[:2,10:14,8:12]=.8
    model=Atmosphere(grid,depth,wind=(5.,1.),temperature=temperature,vapor=.017,
                     cloud=.002,surface_temperature=np.where(depth>0,298.,305.),vegetation_lad=lad)
    initial=model.total_water_mass();n=0
    while seconds-model.time>1e-9:
        last=model.step(min(.2,.8*model.stable_dt(),seconds-model.time));n+=1
    fields=[model.u,model.v,model.w,model.h,model.pressure,model.temperature,model.vapor,model.cloud,model.rain]
    report={'scenario':'controlled, not geographically referenced','steps':n,'simulated_seconds':model.time,
            'total_water_mass_relative_error':abs(model.total_water_mass()-initial)/initial,
            'max_divergence_s_inv':float(np.max(np.abs(model.divergence()))),
            'minimum_depth_m':float(model.h.min()),'all_fields_finite':all(np.isfinite(a).all() for a in fields),
            'max_air_speed_m_s':float(np.max(np.linalg.norm(model.cell_velocity(),axis=0))),
            'max_eddy_viscosity_m2_s':last['eddy_viscosity_max_m2_s'],
            'max_evaporation_kg_m2_s':last['evaporation_kg_m2_s'],
            'max_precipitation_kg_m2_s':last['precipitation_kg_m2_s']}
    report['numerical_acceptance']=bool(report['all_fields_finite'] and report['minimum_depth_m']>=-1e-12 and report['total_water_mass_relative_error']<1e-10 and report['max_divergence_s_inv']<1e-8)
    if output:
        output=Path(output);output.parent.mkdir(parents=True,exist_ok=True);model.export_vtk(output)
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--seconds',type=float,default=30.);p.add_argument('--output');a=p.parse_args()
    if not np.isfinite(a.seconds) or a.seconds<=0: p.error('seconds must be positive')
    r=execute(a.seconds,a.output);print(json.dumps(r,indent=2));raise SystemExit(0 if r['numerical_acceptance'] else 1)

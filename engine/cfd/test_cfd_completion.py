import numpy as np
from engine import Coupled, Grid
from atmosphere import Atmosphere
from turbulence import diffuse


def test_manufactured_periodic_diffusion():
    # Exact discrete eigenmode of viscous diffusion, a transverse shear.
    b=np.zeros((12,8)); g=Grid(b,1,1,5)
    nu=.05; dt=.05; count=40
    m=Coupled(g,b,smagorinsky=0,air_viscosity=nu,land_drag=0)
    mode=np.sin(2*np.pi*np.arange(12)/12)
    m.u[:]=mode[None,:,None]
    for i in range(count): m.step(dt)
    factor=(1-4*nu*dt*np.sin(np.pi/12)**2)**count
    assert np.allclose(m.u,factor*mode[None,:,None],atol=1e-10)
    assert abs(m.divergence()).max()<1e-10


def test_turbulent_closure_dissipates_shear():
    b=np.zeros((12,8)); g=Grid(b,1,1,5)
    m=Coupled(g,b,smagorinsky=.17,air_viscosity=0,land_drag=0)
    m.u[:]=np.sin(2*np.pi*np.arange(12)/12)[None,:,None]
    before=np.sum(m.u**2);assert m.viscosity().max()>0
    m.step(.05)
    assert np.sum(m.u**2)<before
    m.u[:]=1
    assert m.viscosity().max()<1e-12


def test_conservative_diffusion_and_no_wall_leak():
    a=np.zeros((3,4,5));a[1,2,0]=1.;mask=np.ones(a.shape,bool)
    b=diffuse(a,np.ones_like(a)*.1,mask,(1,1,1),.1,(False,False,False))
    assert abs(b.sum()-1)<1e-12
    assert b.min()>=0 and b[1,2,-1]==0


def test_evaporation_mass_and_latent_energy():
    b=np.zeros((6,8));g=Grid(b,10,10,5)
    m=Atmosphere(g,np.ones_like(b),wind=(5.,0.),vapor=.001,surface_temperature=305.)
    mass=m.total_water_mass();heat=np.sum(m.surface_temperature*m.surface_heat_capacity)
    m.exchange_surface_moisture(30.)
    evaporated=m.evaporation.sum()*30.
    assert evaporated>0
    assert abs(m.total_water_mass()-mass)<1e-7
    assert abs(heat-np.sum(m.surface_temperature*m.surface_heat_capacity)-evaporated*2.5e6)<1e-4


def test_closed_boundaries_conserve_and_do_not_wrap():
    b=np.zeros((7,9));h=np.zeros_like(b);h[2:5,0:3]=.5
    m=Coupled(Grid(b,10,5,5,(False,False)),h,wind=(2.,1.))
    for i in range(12): m.step(min(.1,m.stable_dt()*.8))
    assert not m.qx[:,-1].any() and not m.qy[-1,:].any()
    assert not m.u[:,:,-1].any() and not m.v[:,-1,:].any()
    assert abs(m.h.sum()-h.sum())<1e-10
    assert m.h.min()>=-1e-12 and abs(m.divergence()).max()<1e-9


def test_coupled_longer_scenario():
    y,x=np.indices((14,18));b=6*np.exp(-((x-10)**2+(y-8)**2)/5.)
    h=np.maximum(0,1-b);g=Grid(b,10,5,9)
    T=np.full((9,14,18),291.);T[1:4,4:8,6:10]=297.
    m=Atmosphere(g,h,wind=(5.,1.),temperature=T,vapor=.016,cloud=.002,
                 surface_temperature=np.where(h>0,298.,305.))
    mass=m.total_water_mass(); initial=m.aerosol.sum()
    m.aerosol[4,4,4]=.001; initial=m.aerosol.sum()
    for i in range(100): report=m.step(min(.2,.8*m.stable_dt()))
    assert m.time>10
    assert abs(m.total_water_mass()-mass)/mass<1e-10
    assert abs(m.aerosol.sum()-initial)<1e-12
    assert abs(m.divergence()).max()<1e-8 and m.h.min()>=-1e-12
    assert report['eddy_viscosity_max_m2_s']>0
    assert report['precipitation_kg_m2_s']>0
    assert report['evaporation_kg_m2_s']>0
    assert all(np.isfinite(v).all() for v in (m.u,m.v,m.w,m.pressure,m.temperature,m.h))


def test_canopy_drag_reduces_air_energy():
    b=np.zeros((6,8));g=Grid(b,10,5,5)
    lad=np.zeros((5,6,8));lad[:2,1:5,2:6]=1.5
    m=Coupled(g,b,wind=(5.,0.),land_drag=0,vegetation_lad=lad)
    c=Coupled(g,b,wind=(5.,0.),land_drag=0)
    for i in range(10):
        r=m.step(.1);c.step(.1)
    assert r['canopy_drag_rate_max_s_inv']>0
    assert sum(np.sum(a*a) for a in (m.u,m.v,m.w))<sum(np.sum(a*a) for a in (c.u,c.v,c.w))
    assert abs(m.divergence()).max()<1e-8


def test_state_dependent_rain_sedimentation_conserves_mass():
    b=np.zeros((4,5)); rain=np.full((5,4,5),.001);rain[:, :, 2:]=.004
    m=Atmosphere(Grid(b,10,5,5),b,rain=rain,rain_fall_speed=None)
    speed=m.terminal_rain_velocity()
    assert np.all(speed[:,:,2:]>speed[:,:,:2].max())
    assert np.isfinite(speed).all()
    initial=m.ra*m.rain.sum()*m.grid.dz
    deposit=m.sediment_rain(8.)
    assert m.rain.min()>=0 and deposit.min()>=0
    assert np.isclose(initial,m.ra*m.rain.sum()*m.grid.dz+deposit.sum(),rtol=1e-12,atol=1e-12)


def test_prescribed_surface_rain_mass_accounting():
    b=np.zeros((4,5))
    m=Atmosphere(Grid(b,10,5,5),b,rain=.001,rain_fall_speed=None)
    initial=m.total_water_mass()
    rate=.002
    mask=np.ones_like(b,dtype=bool)
    m.prescribed_surface_precipitation=(rate,mask)
    dt=min(.1,.8*m.stable_dt())
    m.step(dt)
    assert np.allclose(m.precipitation,rate)
    assert np.isclose(m.total_water_mass()-initial,m.external_water_exchange_kg,rtol=1e-9,atol=1e-9)


def test_soil_column_conserves_surface_and_pore_water():
    from soil_column import SoilColumn
    shape=(3,4);layer=(2,*shape)
    soil=SoilColumn([.05,.1],np.full(layer,.4),np.full(layer,.2),np.full(layer,1300.),np.full(layer,.2),np.ones(shape,bool))
    h=np.full(shape,.01)
    total=h.sum()+soil.storage.sum()
    for _ in range(10):soil.exchange(h,.1)
    assert soil.cumulative_infiltration_m.sum()>0
    assert np.isclose(h.sum()+soil.storage.sum(),total,rtol=1e-12)
    assert (h>=0).all() and (soil.storage>=0).all() and (soil.storage<=soil.capacity+1e-12).all()


def test_coupled_soil_infiltration_mass_budget():
    from soil_column import SoilColumn
    b=np.zeros((4,5));layer=(2,*b.shape)
    m=Atmosphere(Grid(b,10,5,5),np.full(b.shape,.01),rain_fall_speed=None)
    m.soil=SoilColumn([.05,.1],np.full(layer,.4),np.full(layer,.2),np.full(layer,1300.),np.full(layer,.2),np.ones(b.shape,bool))
    initial=m.total_water_mass()
    m.step(min(.1,.8*m.stable_dt()))
    assert m.soil.cumulative_infiltration_m.sum()>0
    assert np.isclose(m.total_water_mass(),initial,rtol=1e-12)


def test_temporal_near_surface_weather_preserves_perturbations_and_mass():
    from weather_forcing import NearSurfaceWeather
    b=np.zeros((4,5))
    m=Atmosphere(Grid(b,10,5,5),b,wind=(2.,1.),temperature=293.,vapor=.01,surface_temperature=294.)
    rows=[dict(time_s=0.,u10=2.,v10=1.,t2=293.,vapor2=.01,pressure=101000.,skin_temperature=294.),
          dict(time_s=3600.,u10=4.,v10=2.,t2=295.,vapor2=.012,pressure=100800.,skin_temperature=296.)]
    forcing=NearSurfaceWeather(m,rows,3600.)
    initial=m.total_water_mass()
    forcing.advance(1800.,1800.)
    assert np.allclose(m.temperature[forcing.scalar_index],294.)
    assert np.allclose(m.vapor[forcing.scalar_index],.011)
    assert np.allclose(m.temperature[-1],293.)
    assert np.allclose(m.surface_temperature,295.)
    assert m.reference_surface_pressure_pa==100900.
    assert np.isclose(m.total_water_mass()-initial,m.external_water_exchange_kg,rtol=1e-11)
    assert abs(m.divergence()).max()<1e-8
    forcing.advance(3600.,1800.)
    assert np.allclose(m.temperature[forcing.scalar_index],295.)
    assert np.allclose(m.vapor[forcing.scalar_index],.012)
    assert np.isclose(m.total_water_mass()-initial,m.external_water_exchange_kg,rtol=1e-11)


def test_temporal_weather_rejects_extrapolation():
    from weather_forcing import NearSurfaceWeather
    import pytest
    b=np.zeros((4,5));m=Atmosphere(Grid(b,10,5,5),b)
    row=dict(time_s=0.,u10=1.,v10=1.,t2=293.,vapor2=.01,pressure=101000.,skin_temperature=294.)
    with pytest.raises(ValueError,match='cover requested duration'):
        NearSurfaceWeather(m,[row,dict(row,time_s=3600.)],7200.)

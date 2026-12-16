"""Private extension of the coupled kernel: conservative scalar transport, buoyancy,
phase change and precipitation transfer. Idealized Boussinesq / warm-cloud model.
No external inputs, network or publication. Not operational weather prediction.
"""
import numpy as np
from engine import Coupled

class Atmosphere(Coupled):
    def __init__(self, grid, depth, wind=(0.,0.), temperature=298., vapor=.012,
                 cloud=0., aerosol=0., surface_temperature=None, heat_transfer=.0012, rain=0., rain_fall_speed=5., evaporation_transfer=.0012, **kwargs):
        super().__init__(grid,depth,wind,**kwargs)
        def field(value):
            a=np.broadcast_to(np.asarray(value,float),self.mask.shape).copy()
            if not np.isfinite(a).all(): raise ValueError('nonfinite scalar')
            return np.where(self.mask,a,0.)
        self.temperature=field(temperature); self.vapor=field(vapor)
        self.cloud=field(cloud); self.aerosol=field(aerosol); self.rain=field(rain)
        # None selects the state-dependent Kessler bulk terminal velocity.
        self.rain_fall_speed=None if rain_fall_speed is None else float(rain_fall_speed)
        if self.rain_fall_speed is not None and (not np.isfinite(self.rain_fall_speed) or self.rain_fall_speed<0): raise ValueError("invalid rain fall speed")
        if any(np.any(a<0) for a in (self.vapor,self.cloud,self.aerosol,self.rain)): raise ValueError('negative mixing ratio')
        if np.any(self.temperature[self.mask]<180) or np.any(self.temperature[self.mask]>350): raise ValueError('temperature out of warm-cloud model range')
        self.precipitation=np.zeros_like(self.h)
        self.model_precipitation=np.zeros_like(self.h)
        self.prescribed_surface_precipitation=None
        self.external_water_exchange_kg=0.
        self.soil=None
        self.reference_surface_pressure_pa=101325.
        self.tref=float(np.mean(self.temperature[self.mask]))
        # Optional finite-capacity surface thermal reservoir (J m^-2 K^-1).
        self.surface_temperature=None if surface_temperature is None else np.broadcast_to(np.asarray(surface_temperature,float),self.h.shape).copy()
        self.heat_transfer=float(heat_transfer)
        if not np.isfinite(self.heat_transfer) or self.heat_transfer<0: raise ValueError('invalid heat transfer')
        if self.surface_temperature is not None and (not np.isfinite(self.surface_temperature).all() or np.any(self.surface_temperature<180) or np.any(self.surface_temperature>350)): raise ValueError('surface temperature out of range')
        self.surface_heat_capacity=np.where(self.h>1e-5, self.rw*4180.*np.maximum(self.h,.1),2.e5)
        self.sensible_heat_flux=np.zeros_like(self.h)
        self.evaporation_transfer=float(evaporation_transfer)
        if not np.isfinite(self.evaporation_transfer) or self.evaporation_transfer<0: raise ValueError('invalid evaporation transfer')
        self.evaporation=np.zeros_like(self.h)
    def exchange_surface_heat(self,dt):
        if self.surface_temperature is None: return
        yy,xx=np.indices(self.h.shape); ix=(self.first,yy,xx)
        vx,vy,_=self.cell_velocity(); speed=np.hypot(vx[ix],vy[ix])
        ca=self.ra*1004.*self.grid.dz; cs=self.surface_heat_capacity
        conductance=self.ra*1004.*self.heat_transfer*np.maximum(speed,.1)
        # Exact two-reservoir relaxation: no overshoot; heat lost by one equals heat gained by other.
        delta=self.surface_temperature-self.temperature[ix]
        energy=delta*(-np.expm1(-dt*conductance*(1/ca+1/cs)))/(1/ca+1/cs)
        self.temperature[ix]+=energy/ca; self.surface_temperature-=energy/cs
        self.sensible_heat_flux=energy/dt
    def exchange_surface_moisture(self,dt):
        self.evaporation.fill(0.)
        if self.surface_temperature is None: return
        yy,xx=np.indices(self.h.shape); ix=(self.first,yy,xx)
        t=self.surface_temperature
        e=611.2*np.exp(17.67*(t-273.15)/(t-29.65))
        p=self.reference_surface_pressure_pa*np.exp(-(self.first+.5)*self.grid.dz/8400.)
        qs=.622*e/np.maximum(p-e,1.)
        vx,vy,_=self.cell_velocity(); speed=np.maximum(np.hypot(vx[ix],vy[ix]),.1)
        ca=self.ra*self.grid.dz; cs=self.surface_heat_capacity; latent=2.5e6
        # Evaporation only over wet cells; bounded by available water and surface heat.
        mass=np.maximum(0,qs-self.vapor[ix])*ca*(-np.expm1(-dt*self.evaporation_transfer*speed/self.grid.dz))
        mass=np.minimum(mass,np.minimum(self.h*self.rw,np.maximum(0,t-180.)*cs/latent))
        self.h-=mass/self.rw; self.vapor[ix]+=mass/ca; self.surface_temperature-=mass*latent/cs
        self.evaporation=mass/dt
    def _transport(self,a,dt,nu):
        out=a.copy(); g=self.grid
        for vel,face,axis,dx in ((self.u,self.mx,2,g.dx),(self.v,self.my,1,g.dx),(self.w,self.mz,0,g.dz)):
            flux=vel*np.where(vel>=0,a,np.roll(a,-1,axis))*face
            out-=dt/dx*(flux-np.roll(flux,1,axis))
        from turbulence import diffuse
        return diffuse(out,nu,self.mask,(g.dz,g.dx,g.dx),dt,(False,*g.periodic))
    def _saturation(self):
        # Hydrostatic background pressure, Tetens saturation vapor pressure.
        z=(np.arange(self.grid.nz)+.5)*self.grid.dz
        p=self.reference_surface_pressure_pa*np.exp(-z[:,None,None]/8400.)
        t=np.where(self.mask,self.temperature,273.15)
        e=611.2*np.exp(17.67*(t-273.15)/(t-29.65))
        return .622*e/np.maximum(p-e,1.)
    def total_water_mass(self):
        g=self.grid
        soil_mass=0. if self.soil is None else self.rw*self.soil.storage.sum()*g.dx**2
        return float(self.rw*self.h.sum()*g.dx**2+self.ra*(self.vapor+self.cloud+self.rain).sum()*g.dx**2*g.dz+soil_mass)
    def terminal_rain_velocity(self):
        # Klemp & Wilhelmson (1978), SI form documented in ERF/WRF Kessler.
        # https://erf.readthedocs.io/en/latest/theory/Microphysics.html
        if self.rain_fall_speed is not None:return np.full_like(self.rain,self.rain_fall_speed)*self.mask
        return 36.34*(.001*self.ra*np.maximum(self.rain,0.))**.1364*(self.ra/1.16)**(-.5)*self.mask
    def sediment_rain(self,dt):
        # Explicit downward finite-volume flux, subcycled for positivity. A solid
        # interface intercepts droplets; no periodic wrapping through the top.
        dz=self.grid.dz; remaining=dt; mass=np.zeros_like(self.h)
        if self.rain_fall_speed==0: return mass
        below=np.roll(self.mask,1,axis=0); below[0]=False
        interior=self.mask & below; bottom=self.mask & ~below
        while remaining>1e-12:
            velocity=self.terminal_rain_velocity(); fastest=float(velocity.max())
            if fastest==0:break
            sub=min(remaining,.8*dz/fastest)
            out=self.rain*(sub*velocity/dz)*self.mask
            incoming=np.roll(out*interior,-1,axis=0); incoming[-1]=0
            self.rain+=incoming-out
            mass+=self.ra*dz*(out*bottom).sum(axis=0)
            remaining-=sub
        return mass
    def step(self,dt):
        if not 0<dt<=self.stable_dt(): raise ValueError('unstable step')
        # Warm-cloud relaxation with latent heat. Condensation is reversible;
        # cloud conversion creates rainwater that falls through the grid and deposits at the ground.
        nu=self.viscosity()/.7
        for name in ('temperature','vapor','cloud','aerosol','rain'):
            setattr(self,name,self._transport(getattr(self,name),dt,nu))
        self.exchange_surface_heat(dt)
        self.exchange_surface_moisture(dt)
        qs=self._saturation()
        transfer=np.where(self.mask,np.maximum(-self.cloud,self.vapor-qs),0.)*min(1.,dt/30.)
        self.vapor-=transfer; self.cloud+=transfer
        self.temperature+=transfer*2.5e6/1004.
        fallout=np.maximum(self.cloud-.001,0.)*min(1.,dt/90.)
        self.cloud-=fallout; self.rain+=fallout
        mass=self.sediment_rain(dt)
        # Base solver has a fixed air mask. Limit scenarios to small surface perturbations.
        self.model_precipitation=mass/dt
        # Optional observed/reanalysis ground precipitation boundary. Do not add
        # the observed rate on top of the model's deposition at those cells.
        # The difference is an explicitly accounted external water exchange,
        # not an inferred observation of the atmospheric rain column.
        surface_mass=mass
        if self.prescribed_surface_precipitation is not None:
            rate,observed_mask=self.prescribed_surface_precipitation
            surface_mass=np.where(observed_mask,rate*dt,mass)
            self.external_water_exchange_kg+=float((surface_mass-mass).sum()*self.grid.dx**2)
        self.h+=surface_mass/self.rw
        self.precipitation=surface_mass/dt # kg m^-2 s^-1
        if self.soil is not None:self.soil.exchange(self.h,dt)
        virtual=self.temperature*(1+.61*self.vapor-self.cloud-self.rain)
        b=np.where(self.mask,9.81*(virtual-self.tref)/self.tref,0.)
        self.w+=dt*.5*(b+np.roll(b,-1,axis=0))*self.mz
        self.project(dt)
        # Projection may change CFL after the force. Split the hydrodynamic step if needed.
        remaining=dt
        while remaining>1e-12:
            sub=min(remaining,self.stable_dt())
            if sub<=0: raise RuntimeError('invalid substep')
            result=super().step(sub); remaining-=sub
        result.update(total_water_kg=self.total_water_mass(), precipitation_kg_m2_s=float(self.precipitation.max()), evaporation_kg_m2_s=float(self.evaporation.max()))
        return result

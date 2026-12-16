"""Time-dependent near-surface reference forcing; not a measured vertical profile.

Apply increments of piecewise-linear archived ERA5-Land reference values to the
fluid cell/face nearest each reported observation height. Preserve local CFD
perturbations, do not overwrite the full atmospheric column. The reference
pressure/skin temperature are prescribed; external vapor exchange is budgeted.
This does not implement open lateral boundaries or assimilate upper-air data.
"""
import numpy as np

class NearSurfaceWeather:
    keys=('u10','v10','t2','vapor2','pressure','skin_temperature')
    def __init__(self,model,rows,seconds):
        self.model=model
        self.times=np.array([r['time_s'] for r in rows],float)
        self.values=np.array([[r[k] for k in self.keys] for r in rows],float)
        if len(rows)<2 or not np.isfinite(self.times).all() or not np.isfinite(self.values).all() or self.times[0]!=0 or self.times[-1]<seconds or not np.all(np.diff(self.times)>0):
            raise ValueError('instantaneous meteorological references do not cover requested duration')
        if np.any(self.values[:,3]<0) or np.any(self.values[:,4]<=0):
            raise ValueError('invalid reference vapor or pressure')
        self.scalar_index=self.nearest_level(model.mask,model.grid.bed,2.)
        self.u_index=self.nearest_level(model.mx,.5*(model.grid.bed+np.roll(model.grid.bed,-1,axis=1)),10.)
        self.v_index=self.nearest_level(model.my,.5*(model.grid.bed+np.roll(model.grid.bed,-1,axis=0)),10.)
        self.last=self.at(0.)
        model.reference_surface_pressure_pa=self.last[4]
    def nearest_level(self,mask,bed,height):
        m=self.model
        z=(np.arange(m.grid.nz)[:,None,None]+.5)*m.grid.dz
        distance=np.where(mask,np.abs(z-bed[None,:,:]-height),np.inf)
        k=np.argmin(distance,axis=0)
        y,x=np.where(mask.any(axis=0))
        return k[y,x],y,x
    def at(self,t):
        if t<self.times[0] or t>self.times[-1]+1e-9:raise ValueError('meteorological extrapolation prohibited')
        return np.array([np.interp(t,self.times,self.values[:,i]) for i in range(len(self.keys))])
    def advance(self,t,dt):
        m=self.model;new=self.at(t);delta=new-self.last
        m.u[self.u_index]+=delta[0];m.v[self.v_index]+=delta[1]
        m.temperature[self.scalar_index]+=delta[2]
        old=m.vapor[self.scalar_index].copy()
        # Relative reference change preserves positivity without clipping an
        # independently evolved local vapor field.
        if self.last[3]>0:m.vapor[self.scalar_index]*=new[3]/self.last[3]
        else:m.vapor[self.scalar_index]+=new[3]
        m.external_water_exchange_kg+=float((m.vapor[self.scalar_index]-old).sum()*m.ra*m.grid.dx**2*m.grid.dz)
        m.reference_surface_pressure_pa=new[4]
        if m.surface_temperature is not None:m.surface_temperature[:]=new[5]
        if delta[0]!=0 or delta[1]!=0:m.project(dt)
        self.last=new

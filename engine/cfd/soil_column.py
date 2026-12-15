"""Conservative vertical mineral-soil water exchange (SI units).

Cosby et al. (1984) texture pedotransfer, as documented in NCAR CTSM:
https://escomp.github.io/CTSM/tech_note/Urban/CLMU_Tech_Note.html
SoilGrids inputs are predictions, not site hydraulic measurements.
No aquifer, groundwater level, or lower-boundary drainage is assumed.
"""
import numpy as np

class SoilColumn:
    def __init__(self, thickness_m, sand_fraction, clay_fraction, bulk_density_kg_m3,
                 initial_water_fraction, active):
        self.dz=np.asarray(thickness_m,float)
        self.sand=np.asarray(sand_fraction,float)
        self.clay=np.asarray(clay_fraction,float)
        self.density=np.asarray(bulk_density_kg_m3,float)
        self.theta=np.asarray(initial_water_fraction,float).copy()
        self.active=np.asarray(active,bool)
        shape=(len(self.dz),*self.active.shape)
        if self.dz.ndim!=1 or len(self.dz)<1 or not np.isfinite(self.dz).all() or np.any(self.dz<=0):
            raise ValueError('invalid soil layer thickness')
        if any(a.shape!=shape for a in (self.sand,self.clay,self.density,self.theta)):
            raise ValueError('soil layer shape mismatch')
        for a in (self.sand,self.clay,self.density,self.theta):
            if not np.isfinite(a[:,self.active]).all():raise ValueError('missing active soil parameters')
        if np.any(self.sand[:,self.active]<0) or np.any(self.clay[:,self.active]<0) or np.any((self.sand+self.clay)[:,self.active]>1):
            raise ValueError('invalid texture fractions')
        # Mineral particle density convention; not a measurement of local density.
        self.porosity=1-self.density/2650.
        if np.any(self.porosity[:,self.active]<=0) or np.any(self.porosity[:,self.active]>=1):
            raise ValueError('invalid mineral soil porosity')
        if np.any(self.theta[:,self.active]<0) or np.any((self.theta-self.porosity)[:,self.active]>0):
            raise ValueError('initial soil water exceeds soil capacity; reconcile inputs, do not clip')
        self.ksat=7.0556e-6*10**(-.884+1.53*self.sand)
        self.psi_sat=-.01*10**(1.88-1.31*self.sand)
        self.b=2.91+15.9*self.clay
        self.storage=np.where(self.active[None,:,:],self.theta*self.dz[:,None,None],0.)
        self.capacity=np.where(self.active[None,:,:],self.porosity*self.dz[:,None,None],0.)
        self.infiltration_m_s=np.zeros(self.active.shape)
        self.cumulative_infiltration_m=np.zeros(self.active.shape)
    def head_and_conductivity(self):
        saturation=np.divide(self.storage,self.capacity,out=np.zeros_like(self.storage),where=self.capacity>0)
        # At exact zero water content the unsaturated conductivity is zero.
        # Log-space avoids overflow at the dry limit; the dry-cell head is
        # not used directly in fluxes with zero interface conductivity.
        with np.errstate(divide='ignore',over='ignore',invalid='ignore'):
            log_s=np.log(saturation)
            psi=self.psi_sat*np.exp(np.minimum(-self.b*log_s,np.log(np.finfo(float).max)-4))
            conductivity=self.ksat*np.exp((2*self.b+3)*log_s)
        return np.where(self.active,psi,0.),np.where(self.active,conductivity,0.)
    def exchange(self,h,dt):
        if not np.isfinite(dt) or dt<=0:raise ValueError('invalid soil step')
        head,k=self.head_and_conductivity()
        # Ponded surface to first layer: Darcy gradient across half-layer,
        # bounded by actual ponded water and pore volume.
        z=self.dz[0]/2
        potential=np.where(self.active,self.ksat[0]*np.maximum(0.,1+(h-head[0])/z),0.)
        intake=np.minimum(np.maximum(h,0.),np.minimum(np.maximum(self.capacity[0]-self.storage[0],0.),potential*dt))
        h-=intake;self.storage[0]+=intake
        self.infiltration_m_s=intake/dt;self.cumulative_infiltration_m+=intake
        # Sequential internal Darcy flux, conservative and limited by donor
        # water and receiver capacity. Closed bottom: no invented aquifer.
        for i in range(len(self.dz)-1):
            head,k=self.head_and_conductivity()
            dist=(self.dz[i]+self.dz[i+1])/2
            denom=k[i]+k[i+1]
            ki=np.divide(2*k[i]*k[i+1],denom,out=np.zeros_like(denom),where=denom>0)
            with np.errstate(invalid='ignore',over='ignore'):
                q=np.where(ki>0,ki*(1+(head[i]-head[i+1])/dist)*dt,0.)
            down=np.minimum(np.maximum(q,0.),np.minimum(self.storage[i],np.maximum(self.capacity[i+1]-self.storage[i+1],0.)))
            up=np.minimum(np.maximum(-q,0.),np.minimum(self.storage[i+1],np.maximum(self.capacity[i]-self.storage[i],0.)))
            net=down-up;self.storage[i]-=net;self.storage[i+1]+=net
        return intake
    def water_content(self):
        return self.storage/self.dz[:,None,None]

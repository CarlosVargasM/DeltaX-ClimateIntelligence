"""DeltaX: local coupled air/water/terrain kernel. SI units. No network.
Air: masked staggered finite-volume pressure projection, first-order advection.
Water: depth-averaged conservative local-inertial flux, wind stress coupling.
Horizontal boundary: configurable periodic or impermeable; solid top/bottom. This is NOT validated operational CFD.
"""
from dataclasses import dataclass
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import factorized, cg
import os

@dataclass
class Grid:
    bed: np.ndarray
    dx: float
    dz: float
    nz: int
    periodic: tuple = (True, True)  # (y,x); False gives impermeable lateral boundary
    def __post_init__(self):
        self.bed=np.asarray(self.bed,float)
        if len(self.periodic)!=2 or not all(isinstance(x,(bool,np.bool_)) for x in self.periodic): raise ValueError("invalid lateral boundary")
        self.periodic=tuple(self.periodic)
        if self.bed.ndim!=2 or min(self.bed.shape)<3 or not np.isfinite(self.bed).all(): raise ValueError('bed must be a finite 2D array')
        if min(self.dx,self.dz)<=0 or self.nz<3: raise ValueError('invalid spacing')
        if np.max(self.bed)>=(self.nz-.5)*self.dz: raise ValueError('bed reaches top of atmosphere')

class Coupled:
    def __init__(self,grid,depth,wind=(0.,0.),rho_air=1.225,rho_water=1025.,drag=.0013,land_drag=.003,smagorinsky=.17,air_viscosity=1.5e-5,manning=.025,vegetation_lad=0.,vegetation_cd=.2):
        self.grid=grid; self.h=np.array(depth,dtype=float,copy=True)
        if self.h.shape!=grid.bed.shape or np.any(self.h<0) or not np.isfinite(self.h).all(): raise ValueError('invalid depth')
        self.ra,self.rw,self.cd=rho_air,rho_water,drag
        if not np.isfinite(land_drag) or land_drag<0: raise ValueError("invalid land drag")
        self.land_drag=float(land_drag)
        self.smagorinsky=float(smagorinsky); self.air_viscosity=float(air_viscosity); self.manning=float(manning)
        if not all(np.isfinite(v) and v>=0 for v in (self.smagorinsky,self.air_viscosity,self.manning)): raise ValueError('invalid transport coefficient')
        if not all(np.isfinite(v) and v>0 for v in (self.ra,self.rw)) or not np.isfinite(self.cd) or self.cd<0: raise ValueError('invalid density or drag')
        self.qx=np.zeros_like(self.h); self.qy=np.zeros_like(self.h)
        z=(np.arange(grid.nz)+.5)*grid.dz
        # Air mask is fixed to initial surface: small-amplitude water waves only.
        self.mask=z[:,None,None]>=(grid.bed+self.h)[None,:,:]
        if not self.mask[-1].all(): raise ValueError('surface reaches top')
        self.mx=self.mask & np.roll(self.mask,-1,axis=2); self.my=self.mask & np.roll(self.mask,-1,axis=1)
        self.mz=self.mask & np.roll(self.mask,-1,axis=0); self.mz[-1]=False
        if not grid.periodic[1]: self.mx[:,:,-1]=False
        if not grid.periodic[0]: self.my[:,-1,:]=False
        self.u=self.mx.astype(float)*wind[0]; self.v=self.my.astype(float)*wind[1]; self.w=np.zeros_like(self.u)
        self.first=np.argmax(self.mask,axis=0); self.pressure=np.zeros_like(self.u); self.time=0.
        # Leaf area density in m²/m³; canopy momentum sink distributed in fluid.
        self.vegetation_lad=np.broadcast_to(np.asarray(vegetation_lad,float),self.mask.shape).copy()
        self.vegetation_cd=float(vegetation_cd)
        if not np.isfinite(self.vegetation_lad).all() or np.any(self.vegetation_lad<0) or not np.isfinite(self.vegetation_cd) or self.vegetation_cd<0: raise ValueError('invalid canopy parameters')
        self.vegetation_lad*=self.mask
        ids=np.full(self.mask.shape,-1,int); ids[self.mask]=np.arange(self.mask.sum()); self.ids=ids
        rows=[]; cols=[]; vals=[]; diag=np.zeros(self.mask.sum());
        for axis,face,ds in [(2,self.mx,grid.dx),(1,self.my,grid.dx),(0,self.mz,grid.dz)]:
            a=ids[face]; b=np.roll(ids,-1,axis=axis)[face]; k=1/ds**2
            rows.extend(a); cols.extend(b); vals.extend(np.full(a.size,-k)); rows.extend(b); cols.extend(a); vals.extend(np.full(a.size,-k)); np.add.at(diag,a,k); np.add.at(diag,b,k)
        n=len(diag); rows.extend(range(n)); cols.extend(range(n)); vals.extend(diag)
        A=coo_matrix((vals,(rows,cols)),shape=(n,n)).tocsr()
        del rows,cols,vals,diag
        if os.environ.get('CFD_PRESSURE_SOLVER')=='amg':
            import pyamg
            A=A[1:,1:].tocsr()
            hierarchy=pyamg.smoothed_aggregation_solver(A,max_coarse=100)
            preconditioner=hierarchy.aspreconditioner(cycle='V')
            def solve(rhs):
                # No fixed total iteration ceiling. SciPy's internal batch may
                # stop before convergence; continue from the last iterate.
                x=None
                while True:
                    previous=x
                    x,info=cg(A,rhs,x0=previous,M=preconditioner,rtol=1e-12,atol=1e-12)
                    if info<0 or not np.isfinite(x).all():
                        raise RuntimeError(f'pressure solver numerical breakdown: {info}')
                    if info==0:return x
                    if previous is not None and np.array_equal(previous,x):
                        raise RuntimeError('pressure solver stagnated without convergence')
            self.solve=solve
        else:
            self.solve=factorized(A[1:,1:].tocsc())
        self.project(1.)
    def _neighbor(self,a,shift,axis):
        b=np.roll(a,shift,axis)
        if not (False,*self.grid.periodic)[axis]:
            sl=[slice(None)]*a.ndim;sl[axis]=0 if shift>0 else -1
            b[tuple(sl)]=a[tuple(sl)]
        return b
    def divergence(self):
        d=self.grid.dx; dz=self.grid.dz
        return ((self.u-np.roll(self.u,1,2))/d+(self.v-np.roll(self.v,1,1))/d+(self.w-np.roll(self.w,1,0))/dz)*self.mask
    def project(self,dt):
        rhs=-self.divergence()[self.mask]/dt; p=np.zeros_like(rhs); p[1:]=self.solve(rhs[1:]); self.pressure.fill(0); self.pressure[self.mask]=p*self.ra
        P=self.pressure/self.ra; d=self.grid.dx; dz=self.grid.dz
        self.u=(self.u-dt*(np.roll(P,-1,2)-P)/d)*self.mx; self.v=(self.v-dt*(np.roll(P,-1,1)-P)/d)*self.my; self.w=(self.w-dt*(np.roll(P,-1,0)-P)/dz)*self.mz
    def cell_velocity(self):
        return tuple((a+np.roll(a,1,axis))/2*self.mask for a,axis in [(self.u,2),(self.v,1),(self.w,0)])
    def viscosity(self):
        from turbulence import eddy_viscosity
        return eddy_viscosity(self)+self.air_viscosity*self.mask
    def stable_dt(self):
        d=self.grid.dx; dz=self.grid.dz; g=9.81
        rate=np.max(abs(self.u))/d+np.max(abs(self.v))/d+np.max(abs(self.w))/dz
        eta=self.grid.bed+self.h
        speeds=[]
        for q,axis in ((self.qx,1),(self.qy,0)):
            hf=np.maximum(0,np.maximum(eta,np.roll(eta,-1,axis))-np.maximum(self.grid.bed,np.roll(self.grid.bed,-1,axis)))
            if not self.grid.periodic[axis]:
                sl=[slice(None)]*2;sl[axis]=-1;hf[tuple(sl)]=0
            speeds.append(np.max(np.divide(abs(q),np.maximum(hf,1e-4),out=np.zeros_like(q),where=hf>1e-7)+np.sqrt(g*hf)))
        water=sum(speeds)
        nu=float(self.viscosity().max())
        # Sum of advective and diffusive CFL contributions; also safe for scalar diffusion.
        air=.3/max(rate+2*nu/.7*(2/d**2+1/dz**2),1e-6)
        return min(air,.24*d/max(water,1e-6))
    def step(self,dt):
        if not 0<dt<=self.stable_dt(): raise ValueError('time step exceeds stability bound')
        d=self.grid.dx; dz=self.grid.dz; bed=self.grid.bed; wet=self.h>1e-5
        vx,vy,vz=self.cell_velocity(); yy,xx=np.indices(self.h.shape); ix=(self.first,yy,xx)
        # Relative velocity at water surface; equal/opposite force per unit area.
        wx=np.divide((self.qx+np.roll(self.qx,1,1))/2,self.h,out=np.zeros_like(self.h),where=wet)
        wy=np.divide((self.qy+np.roll(self.qy,1,0))/2,self.h,out=np.zeros_like(self.h),where=wet)
        rx=vx[ix]-wx; ry=vy[ix]-wy; speed=np.hypot(rx,ry)
        tx=self.ra*self.cd*speed*rx*wet; ty=self.ra*self.cd*speed*ry*wet
        # Fixed land transfers momentum out of the air, not into water.
        land_speed=np.hypot(vx[ix],vy[ix]); land_tx=self.ra*self.land_drag*land_speed*vx[ix]*(~wet); land_ty=self.ra*self.land_drag*land_speed*vy[ix]*(~wet)
        # Advect face velocities with interpolated upwind transport; mask solids.
        def adv(a,face):
            result=a.copy()
            for advect,axis,ds in [(vx,2,d),(vy,1,d),(vz,0,dz)]:
                back=self._neighbor(a,1,axis); front=self._neighbor(a,-1,axis)
                result-=dt*advect*np.where(advect>=0,a-back,front-a)/ds
            return result*face
        nu=self.viscosity()
        from turbulence import diffuse
        for name,face,axis in [('u',self.mx,2),('v',self.my,1),('w',self.mz,0)]:
            a=adv(getattr(self,name),face)
            nf=.5*(nu+np.roll(nu,-1,axis))
            setattr(self,name,diffuse(a,nf,face,(dz,d,d),dt,(False,*self.grid.periodic)))
        fx=np.zeros_like(self.u); fy=np.zeros_like(self.v); fx[ix]=-(tx+land_tx)/(self.ra*dz); fy[ix]=-(ty+land_ty)/(self.ra*dz)
        self.u+=dt*(fx+np.roll(fx,-1,2))/2*self.mx; self.v+=dt*(fy+np.roll(fy,-1,1))/2*self.my
        canopy=self.vegetation_cd*self.vegetation_lad*np.sqrt(vx*vx+vy*vy+vz*vz)
        for name,axis in [('u',2),('v',1),('w',0)]:
            a=getattr(self,name); a/=1+dt*.5*(canopy+np.roll(canopy,-1,axis))
        self.project(dt)
        # Local-inertial shallow-water update with bed-aware face depths.
        eta=bed+self.h
        def discharge(q,axis,tau):
            eta2=np.roll(eta,-1,axis); b2=np.roll(bed,-1,axis)
            hf=np.maximum(0,np.maximum(eta,eta2)-np.maximum(bed,b2)); tau_face=(tau+np.roll(tau,-1,axis))/2
            # Local-inertial update with semi-implicit Manning friction.
            ps=self.pressure[ix]
            dp=(np.roll(ps,-1,axis)-ps)/d
            trial=q+dt*(-9.81*hf*(eta2-eta)/d+tau_face/self.rw-hf*dp/self.rw)
            friction=1+dt*9.81*self.manning**2*abs(q)/np.maximum(hf,1e-4)**(7/3)
            out=np.where(hf>1e-7,trial/friction,0)
            if not self.grid.periodic[axis]:
                sl=[slice(None)]*2;sl[axis]=-1;out[tuple(sl)]=0
            return out
        qx=discharge(self.qx,1,tx); qy=discharge(self.qy,0,ty)
        # Limit outgoing water volume to ensure positivity and conserve mass.
        outgoing=np.maximum(qx,0)+np.maximum(-np.roll(qx,1,1),0)+np.maximum(qy,0)+np.maximum(-np.roll(qy,1,0),0)
        fac=np.minimum(1,np.divide(self.h*d,dt*outgoing,out=np.ones_like(self.h),where=outgoing>0))
        self.qx=qx*np.where(qx>=0,fac,np.roll(fac,-1,1)); self.qy=qy*np.where(qy>=0,fac,np.roll(fac,-1,0))
        self.h-=dt/d*(self.qx-np.roll(self.qx,1,1)+self.qy-np.roll(self.qy,1,0)); self.time+=dt
        return {'time_s':self.time,'water_volume_m3':float(self.h.sum()*d*d),'max_divergence_s_inv':float(abs(self.divergence()).max()),'wind_stress_max_pa':float(np.hypot(tx,ty).max()),'land_stress_max_pa':float(np.hypot(land_tx,land_ty).max()),'eddy_viscosity_max_m2_s':float(np.max(nu-self.air_viscosity*self.mask)),'canopy_drag_rate_max_s_inv':float(canopy.max())}
    def export_vtk(self,path):
        """Write linked air volume and water/terrain surface as VTK multiblock."""
        import vtk
        from vtk.util.numpy_support import numpy_to_vtk
        g=self.grid; nz,ny,nx=self.mask.shape; d=g.dx; dz=g.dz
        air=vtk.vtkImageData(); air.SetDimensions(nx,ny,nz); air.SetOrigin(d/2,d/2,dz/2); air.SetSpacing(d,d,dz)
        v=np.stack(self.cell_velocity(),axis=-1); v[~self.mask]=np.nan
        def add(obj,name,a):
            a=np.asarray(a); data=numpy_to_vtk(np.ascontiguousarray(a),deep=True); data.SetName(name); obj.GetPointData().AddArray(data)
        add(air,'wind_velocity_m_s',v.reshape(-1,3)); air.GetPointData().SetActiveVectors('wind_velocity_m_s'); add(air,'wind_speed_m_s',np.linalg.norm(v,axis=-1).ravel()); add(air,'pressure_perturbation_pa',np.where(self.mask,self.pressure,np.nan).ravel()); add(air,'air_mask',self.mask.astype(np.uint8).ravel())
        from flow_diagnostics import diagnostics
        for name,field in diagnostics(self).items(): add(air,name,field.ravel())
        add(air,'eddy_viscosity_m2_s',np.where(self.mask,self.viscosity()-self.air_viscosity,np.nan).ravel())
        add(air,'vegetation_lad_m2_m3',self.vegetation_lad.ravel())
        surfaces=[]
        for name,z in [('terrain',g.bed),('water',g.bed+self.h)]:
            surf=vtk.vtkStructuredGrid(); surf.SetDimensions(nx,ny,1); yy,xx=np.indices(g.bed.shape); pts=vtk.vtkPoints(); pts.SetData(numpy_to_vtk(np.column_stack(((xx.ravel()+.5)*d,(yy.ravel()+.5)*d,z.ravel())),deep=True)); surf.SetPoints(pts)
            if name=='water':
                add(surf,'water_depth_m',self.h.ravel()); u=np.divide((self.qx+np.roll(self.qx,1,1))/2,self.h,out=np.zeros_like(self.h),where=self.h>1e-5); v=np.divide((self.qy+np.roll(self.qy,1,0))/2,self.h,out=np.zeros_like(self.h),where=self.h>1e-5); add(surf,'water_velocity_m_s',np.column_stack((u.ravel(),v.ravel(),np.zeros(nx*ny))))
            surfaces.append(surf)
        block=vtk.vtkMultiBlockDataSet(); block.SetNumberOfBlocks(3)
        for i,(name,obj) in enumerate(zip(['atmosphere','terrain','water'],[air,*surfaces])): block.SetBlock(i,obj); block.GetMetaData(i).Set(vtk.vtkCompositeDataSet.NAME(),name)
        writer=vtk.vtkXMLMultiBlockDataWriter(); writer.SetFileName(str(path)); writer.SetInputData(block)
        if writer.Write()!=1: raise IOError('VTK export failed')

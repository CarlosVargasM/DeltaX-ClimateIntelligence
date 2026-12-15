"""Time-dependent particle trajectories through the shared computed fluid state.
Coordinates and times are SI. No invented velocities or external data.
"""
import numpy as np
from scipy.ndimage import map_coordinates

class Pathlines:
    def __init__(self, model, seeds, medium='air'):
        if medium not in ('air','water'): raise ValueError('unknown medium')
        self.medium=medium; self.g=model.grid
        self.p=np.asarray(seeds,float).copy()
        if self.p.ndim!=2 or self.p.shape[1]!=3 or not np.isfinite(self.p).all(): raise ValueError('expected finite Nx3 seeds')
        self.alive=np.ones(len(self.p),bool)
        self.t=float(model.time); self.field=self.snapshot(model)
        self.alive &= self.sample(self.field,self.p)[1]
        self.history=[(self.t,self.visible())]

    def snapshot(self,m):
        if self.medium=='air': return np.array(m.cell_velocity()),m.mask.copy(),None
        wet=m.h>1e-5
        u=np.divide((m.qx+np.roll(m.qx,1,1))/2,m.h,out=np.zeros_like(m.h),where=wet)
        v=np.divide((m.qy+np.roll(m.qy,1,0))/2,m.h,out=np.zeros_like(m.h),where=wet)
        return np.stack((u,v,np.zeros_like(u))),wet,m.grid.bed+m.h

    def sample(self,f,p):
        field,mask,surface=f; g=self.g
        q=np.where(np.isfinite(p),p,0.)
        coords=[q[:,1]/g.dx-.5,q[:,0]/g.dx-.5]
        if self.medium=='air': coords.insert(0,q[:,2]/g.dz-.5)
        coords=np.array(coords); valid=np.isfinite(p).all(axis=1)
        # Require all contributing interpolation cells to be in the fluid.
        weight=map_coordinates(mask.astype(float),coords,order=1,mode='constant',cval=0.)
        valid &= weight>1-1e-7
        vel=np.stack([map_coordinates(a,coords,order=1,mode='constant',cval=0.) for a in field],axis=1)
        return vel,valid

    def visible(self): return np.where(self.alive[:,None],self.p,np.nan).copy()

    def advance(self,model):
        if model.grid is not self.g or model.time<=self.t: raise ValueError('expected later state on the same grid')
        new=self.snapshot(model); dt=model.time-self.t
        speed=max(np.max(np.linalg.norm(f[0],axis=0)) for f in (self.field,new))
        n=max(1,int(np.ceil(dt*speed/(.2*min(self.g.dx,self.g.dz)))))
        sub=dt/n
        def at(p,a):
            v0,ok0=self.sample(self.field,p);v1,ok1=self.sample(new,p)
            return (1-a)*v0+a*v1,ok0&ok1
        for i in range(n):
            a=i/n; v,ok=at(self.p,a); mid=self.p+.5*sub*v
            w,ok2=at(mid,(i+.5)/n); target=self.p+sub*w
            _,ok3=at(target,(i+1)/n); self.alive &= ok&ok2&ok3
            if self.medium=='water':
                c=[target[:,1]/self.g.dx-.5,target[:,0]/self.g.dx-.5]
                z0=map_coordinates(self.field[2],c,order=1,mode='nearest')
                z1=map_coordinates(new[2],c,order=1,mode='nearest')
                b=(i+1)/n;target[:,2]=(1-b)*z0+b*z1+.05
            self.p[self.alive]=target[self.alive]
        self.t=float(model.time);self.field=new;self.history.append((self.t,self.visible()))
        return self.visible()

    def polydata(self):
        import vtk
        from vtk.util.numpy_support import numpy_to_vtk
        points=vtk.vtkPoints();lines=vtk.vtkCellArray(); times=[]; speeds=[]
        t=np.array([h[0] for h in self.history]); p=np.array([h[1] for h in self.history])
        for j in range(len(self.p)):
            valid=np.isfinite(p[:,j]).all(axis=1); q=p[valid,j]; tt=t[valid]
            if len(q)<2: continue
            s=np.linalg.norm(np.diff(q,axis=0),axis=1)/np.diff(tt);s=np.r_[s[0],s]
            lines.InsertNextCell(len(q))
            for r,ti,si in zip(q,tt,s): lines.InsertCellPoint(points.InsertNextPoint(*r));times.append(ti);speeds.append(si)
        mesh=vtk.vtkPolyData();mesh.SetPoints(points);mesh.SetLines(lines)
        for name,a in [('trajectory_time_s',times),('trajectory_speed_m_s',speeds)]:
            arr=numpy_to_vtk(np.asarray(a,float),deep=True);arr.SetName(name);mesh.GetPointData().AddArray(arr)
        mesh.GetPointData().SetActiveScalars('trajectory_speed_m_s');return mesh

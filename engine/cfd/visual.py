"""VTK visual layer for the coupled kernel. No synthetic animation or network.
Call scene() for each simulation step; streamlines reflect the instantaneous field.
"""
import numpy as np
import vtk
from vtk.util.numpy_support import numpy_to_vtk
from scipy.ndimage import map_coordinates

def sample(v,p,grid):
    q=np.array([p[2]/grid.dz-.5,p[1]/grid.dx-.5,p[0]/grid.dx-.5])[:,None]
    return np.array([map_coordinates(a,q,order=1,mode='constant',cval=np.nan)[0] for a in v])

def traces(model,seed_spacing=3,steps=100):
    g=model.grid; v=list(model.cell_velocity()); v=[np.where(model.mask,a,np.nan) for a in v]; nz,ny,nx=model.mask.shape
    points=vtk.vtkPoints(); lines=vtk.vtkCellArray(); speed=[]
    def tangent(p):
        f=sample(v,p,g); s=np.linalg.norm(f); return f/s if np.isfinite(s) and s>1e-5 else None
    for y in range(1,ny-1,seed_spacing):
        for z in range(1,nz-1,2):
            for x in range(1,nx-1,max(3,nx//3)):
                p=np.array([(x+.5)*g.dx,(y+.5)*g.dx,(z+.5)*g.dz]); path=[]; ds=min(g.dx,g.dz)*.35
                for _ in range(steps):
                    a=tangent(p)
                    if a is None: break
                    path.append((p.copy(),np.linalg.norm(sample(v,p,g))))
                    b=tangent(p+a*ds/2)
                    if b is None: break
                    c=tangent(p+b*ds/2)
                    if c is None: break
                    d=tangent(p+c*ds)
                    if d is None: break
                    p=p+ds*(a+2*b+2*c+d)/6
                if len(path)>2:
                    lines.InsertNextCell(len(path))
                    for p,s in path: lines.InsertCellPoint(points.InsertNextPoint(*p)); speed.append(s)
    poly=vtk.vtkPolyData(); poly.SetPoints(points); poly.SetLines(lines); s=numpy_to_vtk(np.asarray(speed,dtype=float),deep=True); s.SetName('wind_speed_m_s'); poly.GetPointData().SetScalars(s)
    return poly

def surface(model,water=False):
    g=model.grid; ny,nx=g.bed.shape; y,x=np.indices(g.bed.shape); z=g.bed+(model.h if water else 0)
    pts=vtk.vtkPoints(); pts.SetData(numpy_to_vtk(np.column_stack(((x.ravel()+.5)*g.dx,(y.ravel()+.5)*g.dx,z.ravel())),deep=True)); mesh=vtk.vtkPolyData(); mesh.SetPoints(pts); cells=vtk.vtkCellArray()
    for j in range(ny-1):
        for i in range(nx-1):
            if water and np.min(model.h[j:j+2,i:i+2])<1e-5: continue
            cells.InsertNextCell(4)
            for k in (j*nx+i,j*nx+i+1,(j+1)*nx+i+1,(j+1)*nx+i): cells.InsertCellPoint(k)
    mesh.SetPolys(cells)
    if water:
        u=np.divide((model.qx+np.roll(model.qx,1,1))/2,model.h,out=np.zeros_like(model.h),where=model.h>1e-5); v=np.divide((model.qy+np.roll(model.qy,1,0))/2,model.h,out=np.zeros_like(model.h),where=model.h>1e-5)
        arr=numpy_to_vtk(np.hypot(u,v).ravel(),deep=True); arr.SetName('current_speed_m_s'); mesh.GetPointData().SetScalars(arr)
    return mesh

def actor(poly,color=None,opacity=1.):
    m=vtk.vtkPolyDataMapper(); m.SetInputData(poly); a=vtk.vtkActor(); a.SetMapper(m); a.GetProperty().SetOpacity(opacity)
    if color: m.ScalarVisibilityOff(); a.GetProperty().SetColor(*color)
    else:
        m.SetScalarRange(poly.GetScalarRange()); lut=vtk.vtkLookupTable(); lut.SetHueRange(.65,0); lut.Build(); m.SetLookupTable(lut)
    return a

def scene(model):
    render=vtk.vtkRenderer(); render.SetBackground(.025,.045,.075); render.AddActor(actor(surface(model),(.29,.40,.31)))
    wa=actor(surface(model,True),opacity=.74); render.AddActor(wa)
    lines=traces(model); tube=vtk.vtkTubeFilter(); tube.SetInputData(lines); tube.SetRadius(model.grid.dx*.018); tube.SetNumberOfSides(6); tube.Update(); la=actor(tube.GetOutput()); render.AddActor(la)
    # Individual scales: distinct physical variables, no shared misleading legend.
    for a,title,x in [(la,'Wind (m/s)',.81),(wa,'Water (m/s)',.03)]:
        bar=vtk.vtkScalarBarActor(); bar.SetLookupTable(a.GetMapper().GetLookupTable()); bar.SetTitle(title); bar.SetPosition(x,.1); bar.SetWidth(.14); bar.SetHeight(.33); bar.SetNumberOfLabels(4); render.AddActor2D(bar)
    render.ResetCamera(); cam=render.GetActiveCamera(); cam.Azimuth(38); cam.Elevation(30); cam.Zoom(1.15); render.ResetCameraClippingRange()
    return render,lines.GetNumberOfLines()

"""Visual primitives for the computed atmospheric and hydrological fields.
No external data, images, networking or rendered demo. SI units throughout.
Cloud isosurface represents a computed liquid-water mixing ratio, not radar.
"""
import numpy as np
import vtk
from vtk.util.numpy_support import numpy_to_vtk
from visual import surface, traces, actor


def volume_field(model, field, units, scale=1., offset=0.):
    g=model.grid
    a=np.asarray(field,dtype=float)
    if a.shape!=model.mask.shape:
        raise ValueError('Atmospheric field shape does not match grid')
    nz,ny,nx=a.shape
    image=vtk.vtkImageData(); image.SetDimensions(nx,ny,nz)
    image.SetOrigin(g.dx/2,g.dx/2,g.dz/2); image.SetSpacing(g.dx,g.dx,g.dz)
    # Mask below terrain explicitly rather than allowing an artificial field there.
    b=np.where(model.mask,a*scale+offset,np.nan)
    scalars=numpy_to_vtk(np.ascontiguousarray(b.ravel()),deep=True)
    scalars.SetName(units); image.GetPointData().SetScalars(scalars)
    mask=numpy_to_vtk(model.mask.astype(np.uint8).ravel(),deep=True); mask.SetName('air_mask')
    image.GetPointData().AddArray(mask)
    # Hide cells touching the solid boundary from interpolated scalar surfaces.
    ghost=np.zeros((nz-1,ny-1,nx-1),np.uint8)
    good=np.ones_like(ghost,dtype=bool)
    for k in (0,1):
        for j in (0,1):
            for i in (0,1):
                good &= model.mask[k:k+nz-1,j:j+ny-1,i:i+nx-1]
    ghost[~good]=vtk.vtkDataSetAttributes.HIDDENCELL
    q=numpy_to_vtk(ghost.ravel(),deep=True);q.SetName(vtk.vtkDataSetAttributes.GhostArrayName())
    image.GetCellData().AddArray(q)
    return image


def isosurface(model, field, level, units):
    image=volume_field(model,field,units)
    # Extract only fluid cells before contouring (prevents terrain artifacts).
    threshold=vtk.vtkThreshold(); threshold.SetInputData(image)
    threshold.SetInputArrayToProcess(0,0,0,vtk.vtkDataObject.FIELD_ASSOCIATION_POINTS,'air_mask')
    threshold.SetLowerThreshold(1); threshold.SetUpperThreshold(1)
    threshold.SetThresholdFunction(vtk.vtkThreshold.THRESHOLD_BETWEEN); threshold.AllScalarsOn()
    contour=vtk.vtkContourFilter(); contour.SetInputConnection(threshold.GetOutputPort()); contour.SetValue(0,level); contour.Update()
    poly=vtk.vtkPolyData(); poly.DeepCopy(contour.GetOutput()); return poly


def precipitation_surface(model):
    mesh=surface(model)
    # 1 kg/m² liquid water = 1 mm water equivalent; convert seconds to hours.
    data=numpy_to_vtk(np.asarray(model.precipitation*3600.,float).ravel(),deep=True)
    data.SetName('precipitation_mm_h'); mesh.GetPointData().SetScalars(data)
    return mesh


def atmospheric_layers(model, cloud_threshold=.001, aerosol_threshold=None):
    """Independent computed layers, compatible with a common VTK renderer.
    Cloud and aerosol surfaces are optional; absence is not replaced by fake geometry.
    """
    result={}
    c=isosurface(model,model.cloud,cloud_threshold,'cloud_kg_kg')
    if c.GetNumberOfCells(): result['cloud']=actor(c,(.83,.90,.96),opacity=.45)
    falling=isosurface(model,model.rain,1e-6,"rain_kg_kg")
    if falling.GetNumberOfCells(): result["rain_volume"]=actor(falling,(.25,.75,.95),opacity=.28)
    rain=precipitation_surface(model)
    if np.max(model.precipitation)>0:
        result['precipitation']=actor(rain,opacity=.8)
        result['precipitation'].SetPosition(0,0,model.grid.dz*.015)
    if aerosol_threshold is not None:
        a=isosurface(model,model.aerosol,aerosol_threshold,'aerosol_kg_kg')
        if a.GetNumberOfCells(): result['aerosol']=actor(a,(.85,.58,.25),opacity=.3)
    return result


def combined_scene(model, cloud_threshold=.001, aerosol_threshold=None, vortex_threshold=None):
    """One scene sharing the same grid, time step and physical state."""
    from visual import scene
    renderer,n=scene(model)
    layers=atmospheric_layers(model,cloud_threshold,aerosol_threshold)
    if vortex_threshold is not None:
        if vortex_threshold <= 0: raise ValueError("Q threshold must be positive")
        from flow_diagnostics import diagnostics
        q=diagnostics(model)["q_s_inv2"]
        vortex=isosurface(model,q,vortex_threshold,"q_s_inv2")
        if vortex.GetNumberOfCells(): layers["vortex"]=actor(vortex,(.30,.85,.95),opacity=.65)
    for layer in layers.values(): renderer.AddActor(layer)
    renderer.ResetCameraClippingRange()
    return renderer,n,tuple(layers)

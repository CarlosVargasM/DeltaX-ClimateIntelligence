"""Smagorinsky subgrid closure and conservative variable-diffusivity fluxes.
This is a simplified eddy-viscosity model, not a wall-resolved LES solver.
"""
import numpy as np
from flow_diagnostics import gradient


def eddy_viscosity(model):
    g=model.grid
    A=gradient(model.cell_velocity(),(g.dx,g.dx,g.dz),model.mask,g.periodic)
    A=np.nan_to_num(A,nan=0.)
    S=.5*(A+A.swapaxes(0,1))
    strain=np.sqrt(2*np.sum(S*S,axis=(0,1)))
    delta=(g.dx*g.dx*g.dz)**(1/3)
    # Limit mixing length near the lower solid interface (wall model).
    z=(np.arange(g.nz)[:,None,None]-model.first[None,:,:]+.5)*g.dz
    length=np.minimum(model.smagorinsky*delta,.41*np.maximum(z,0.))
    return np.where(model.mask,length**2*strain,0.)


def diffuse(a,coef,mask,spacings,dt,periodic=(False,True,True)):
    """Conservative flux between active neighbors, zero normal diffusive flux at solids."""
    result=a.copy()
    for axis,h in enumerate(spacings):
        valid=mask & np.roll(mask,-1,axis)
        if not periodic[axis]:
            sl=[slice(None)]*a.ndim;sl[axis]=-1;valid[tuple(sl)]=False
        k=.5*(coef+np.roll(coef,-1,axis))
        flux=np.where(valid,k*(np.roll(a,-1,axis)-a)/h,0.)
        result+=dt/h*(flux-np.roll(flux,1,axis))
    return np.where(mask,result,0.)

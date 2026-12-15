"""Physical velocity-gradient diagnostics. No external data or network.
Q criterion (s^-2), curl (s^-1), strain (s^-1); do not infer unresolved turbulence.
"""
import numpy as np


def gradient(velocity, spacing, mask, periodic=(True,True)):
    """Gradient du_i/dx_j on cell centers, respecting solid and vertical boundaries.
    Horizontal directions follow the existing kernel's periodic domain.
    Use one-sided derivatives near solids; invalid derivatives remain NaN.
    """
    v=np.asarray(velocity,float); mask=np.asarray(mask,bool)
    if v.shape != (3,*mask.shape): raise ValueError('velocity shape')
    d=np.full((3,3,*mask.shape),np.nan)
    for j,axis in enumerate((2,1,0)):
        h=spacing[j]; plus=np.roll(mask,-1,axis); minus=np.roll(mask,1,axis)
        if not (False,*periodic)[axis]:
            sl=[slice(None)]*mask.ndim;sl[axis]=-1;plus[tuple(sl)]=False
            sl[axis]=0;minus[tuple(sl)]=False
        for i in range(3):
            a=v[i]; p=np.roll(a,-1,axis); m=np.roll(a,1,axis)
            d[i,j]=np.where(mask & plus & minus,(p-m)/(2*h),np.where(mask & plus,(p-a)/h,np.where(mask & minus,(a-m)/h,np.nan)))
    return d


def diagnostics(model):
    g=model.grid; A=gradient(model.cell_velocity(),(g.dx,g.dx,g.dz),model.mask,getattr(g,"periodic",(True,True)))
    S=.5*(A+A.swapaxes(0,1)); O=.5*(A-A.swapaxes(0,1))
    curl=np.array([A[2,1]-A[1,2],A[0,2]-A[2,0],A[1,0]-A[0,1]])
    q=.5*(np.sum(O*O,axis=(0,1))-np.sum(S*S,axis=(0,1)))
    return {'vorticity_s_inv':np.sqrt(np.sum(curl*curl,axis=0)), 'q_s_inv2':q,'strain_s_inv':np.sqrt(2*np.sum(S*S,axis=(0,1)))}

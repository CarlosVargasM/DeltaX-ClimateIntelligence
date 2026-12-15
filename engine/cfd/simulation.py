"""Shared simulation session for embedding in the DeltaX visual clients.
Physical state and pathlines advance together; never substitutes decorative animation.
"""
import numpy as np
from pathlines import Pathlines
from atmospheric_visual import combined_scene
from visual import actor

class SimulationSession:
    def __init__(self, model, air_seeds, water_seeds):
        self.model=model
        self.air=Pathlines(model,air_seeds,'air')
        self.water=Pathlines(model,water_seeds,'water')
    def advance_to(self, seconds):
        target=float(seconds)
        if not np.isfinite(target) or target<self.model.time: raise ValueError('time must advance')
        while target-self.model.time>1e-9:
            self.model.step(min(target-self.model.time,self.model.stable_dt()*.9))
            self.air.advance(self.model);self.water.advance(self.model)
        return self.model.time
    def renderer(self, cloud_threshold=.001, aerosol_threshold=None, vortex_threshold=None):
        import vtk
        r,_,layers=combined_scene(self.model,cloud_threshold,aerosol_threshold,vortex_threshold)
        for name,p,colour in [('air_pathlines',self.air,(.45,.83,1)),('water_pathlines',self.water,(.25,1,.86))]:
            mesh=p.polydata()
            if not mesh.GetNumberOfLines(): continue
            tube=vtk.vtkTubeFilter();tube.SetInputData(mesh);tube.SetRadius(self.model.grid.dx*.025);tube.SetNumberOfSides(8);tube.Update()
            a=actor(tube.GetOutput(),colour);r.AddActor(a);layers=(*layers,name)
        r.ResetCameraClippingRange();return r,layers

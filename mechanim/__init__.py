"""mechanim: engineering mechanics objects for Manim.

`from mechanim import *` gives the drawing classes and TrussModel. The solver
functions are imported from their own files, e.g.
`from mechanim.truss_joints_solver import solve`.
"""
from .supports import Support, PinSupport, RollerSupport, FixedSupport
from .loads import PointLoadArrow, UniformLoad
from .beam import Beam
from .diagrams import BeamDiagram
from .truss_model import TrussModel
from .truss import Truss

__all__ = ["Support", "PinSupport", "RollerSupport", "FixedSupport", "PointLoadArrow", "UniformLoad", "Beam", "BeamDiagram", "TrussModel", "Truss"]

__version__ = "0.1.0"
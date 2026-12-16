"""The truss: its model, the maths, the drawing and the animations.

    model.py        TrussModel: nodes, members, supports, loads.
    maths/          numbers only, no Manim: the solvers and the stability.
    drawing/        what is on screen: the Truss, its labels, equations as text.
    animations/     what moves: the play_ functions.
"""

from .model import TrussModel
from .drawing.truss import Truss

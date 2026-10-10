"""Beam: a drawable object that also stores its supports and loads
so reactions and internal forces can be computed."""
# TODO: Beam(VGroup)
#       - arguments: length (physical units), start, angle, unit (scene units
#         per metre), thickness, color
#       - geometry helpers: point_at(x), top_at(x), bottom_at(x), normal()
#       - builders: add_support(SupportClass, x), add_point_load(x, F, label),
#         add_uniform_load(x1, x2, w, label)  -> each returns the new mobject
#       - statics: reactions(), shear(x), moment(x)  (delegate to analysis.py)
# TODO: a small helper for the unit normal of the beam direction
#       (perpendicular vector, used for top_at / bottom_at and load arrows)

from manim import *
from .loads import *

class Beam(VGroup):

    def __init__(self, length = 10, unit=0.8, thickness=0.2, color=WHITE, **kwargs):
        super().__init__(**kwargs)

        # remember the settings, other methods need them
        self.length = length
        self.unit = unit
        self.thickness = thickness
        self.supports = []
        self.load_info = []

        # the beam itself: a thin rectangle, centered at ORIGIN

        self.body = Rectangle(width=length*unit, height=thickness, color=color)
        self.add(self.body)

    def point_at(self, position):
        """Screen point on the beam's centre line, x metres from the left end."""
        return self.body.get_left() + RIGHT * position *self.unit

    def top_at(self, position):
        """Screen point on the beam's top edge, x metres from the left end."""
        return self.point_at(position) + UP * self.thickness/2

    def bottom_at(self, position):
        """Screen point on the beam's bottom edge, x metres from the left end."""
        return self.point_at(position) + DOWN * self.thickness/2

    def add_support(self, support_class, position):

        # Creating support under the beam at x metres and return it

        support = support_class(point = self.bottom_at(position))
        self.add(support)
        self.supports.append((support, position))
        return support

    def add_point_load(self, position, load, label):
        point_load = PointLoadArrow(point = self.top_at(position), label = label)
        load_info = {"type": "point", "load": load, "position": position, "representation": point_load}
        self.load_info.append(load_info)    
        self.add(point_load)
        return point_load

    def add_uniform_load(self, start, end, w, label):
        uniform_load = UniformLoad(start = self.top_at(start) ,end = self.top_at(end), label = label)
        load_info = {"type":"uniform", "w": w, "start": start, "end" : end, "representation": uniform_load}
        self.load_info.append(load_info)
        self.add(uniform_load)
        return uniform_load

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
from .analysis import *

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

    def add_support(self, support_class, position = 0):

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



    def reactions_simply_supported(self):
        """Support reactions (RA, RB) of a simply supported beam, in N.

        Supported for now: one pin and one roller at the two ends of the
        beam (0 and length), carrying any number of
          - point loads anywhere on the beam, and
          - uniform loads over the whole beam.
        The reactions of all loads are added up (superposition).

        Returns:
            (RA, RB): vertical reactions at the support at 0 (A) and at the
            support at length (B), positive upwards (N).

        Raises:
            ValueError: the supports are not exactly one pin and one roller.
            NotImplementedError: the supports are not at both ends, a uniform
                load does not cover the whole beam, a point load lies outside
                the beam, or a load has an unknown type.
        """
        kinds = []
        positions = []

        # collects the kind and position of every support
        for support, position in self.supports:
            kinds.append(support.kind)
            positions.append(position)

        # checks the combination: exactly one pin and one roller
        if sorted(kinds) != ["pin", "roller"]:
            raise ValueError(
                f"reactions() needs exactly one pin and one roller, "
                f"but the beam has these supports: {kinds}"
            )

        # checks the supports are at both ends of the beam
        if min(positions) != 0 or max(positions) != self.length:
            raise NotImplementedError(
                f"supports must be at 0 and {self.length} (the beam ends), "
                f"but they are at {positions}"
            )

        # add up the reactions of all loads
        RA_total = 0
        RB_total = 0
        span = abs(positions[0] - positions[1])
        for load in self.load_info:

            if load["type"] == "uniform":
                if load["start"] != 0 or load["end"] != self.length:
                    raise NotImplementedError(
                        f"uniform loads must cover the whole beam (0 to {self.length}), "
                        f"but this one goes from {load['start']} to {load['end']}"
                    )
                RA, RB = simply_supported_uniform_load_reaction(w=load["w"], span=span)
                RA_total += RA
                RB_total += RB

            elif load["type"] == "point":
                    if not(load["position"] <= self.length) or not(load["position"] >= 0):
                        raise NotImplementedError(
                            f"point loads must located within the beam length (0 to {self.length}), but the position of the load is {load['position']} "
                            )
                    RA,RB = simply_supported_point_load_reaction(load["load"], load["position"], span)
                    RA_total += RA
                    RB_total += RB 

            else:
                
                raise NotImplementedError("Unexpected load type. Check if it is (point or uniform)")

        return RA_total, RB_total

    def reactions_fixed(self):
        """Support reactions (RA, MA) of a cantilever, in N and N·m.

        Supported for now: one fixed support at the left end of the beam
        (position 0), with the right end free, carrying any number of
          - point loads anywhere on the beam, and
          - uniform loads over the whole beam.
        The reactions of all loads are added up (superposition).

        Returns:
            (RA, MA): RA is the vertical reaction at the wall, positive
            upwards (N). MA is the bending moment at the wall (N·m); it is
            negative because a cantilever hogs (bends like a frown).

        Raises:
            ValueError: the beam does not have exactly one support, or that
                support is not fixed.
            NotImplementedError: the fixed support is not at 0, a point load
                lies outside the beam, a uniform load does not cover the
                whole beam, or a load has an unknown type.
        """

        support_count = 0
        kind = None
        position_cantilever = None        

        for support, position in self.supports:
            kind = support.kind
            position_cantilever = position
            support_count += 1

        if support_count !=1:
            raise ValueError("No fixed or more than one fixed support") 

        if kind !="fixed":
            raise ValueError(
                            f"reactions() needs exactly one fixed support"
                        )

        if position_cantilever != 0:
            raise NotImplementedError(f"supports must be at 0")
        
        RA_total = 0
        MA_total = 0
        for load in self.load_info:
            if load["type"] == "point":
                if not(load["position"]>=0) or not(load["position"]<=self.length): 
                    raise NotImplementedError("Point Force lies outside of the beam") 
                    
                RA, MA = cantilever_point_load_reaction(load["load"], load["position"])
                RA_total += RA
                MA_total += MA

            elif load["type"] == "uniform":
                if load["start"] != 0 or load["end"] != self.length:
                    raise NotImplementedError("uniform loads must cover the whole beam (0 to {self.length})") 

                RA, MA = cantilever_uniform_load_reaction(load["w"], self.length)
                RA_total += RA
                MA_total += MA
            
            else:
                raise NotImplementedError("Unexpected load type. Check if it is (fixed)")

        return RA_total, MA_total 
"""Beam: draws itself, its supports and loads, and computes reactions, V(x), M(x).

The numbers come from analysis.py; this file only collects the loads and
adds their results up (superposition).
"""
# TODO: tests in test_beam.py that call reactions() directly
# TODO: mirror for a wall on the right in one place (left/right branches are
#       near-copies in reactions_fixed, shear and moment)
# TODO: sloped beams: `start` and `angle` arguments, and a normal() helper
#       (unit vector perpendicular to the beam, for top_at / bottom_at and loads)
# TODO: supports not at the beam ends (overhangs) and partial uniform loads

from manim import *
from .loads import *
from .analysis import *
from .supports import *

class Beam(VGroup):
    """A horizontal beam that draws itself, its supports and its loads.

    Positions along the beam are given in metres from the left end; the beam
    converts them to screen points with `unit`. Supports and loads are also
    stored, so the beam can compute its reactions, shear and moment.

    Args:
        length: length of the beam (m).
        unit: screen units per metre.
        thickness: drawn thickness of the beam (screen units).
        color: colour of the beam.

    Attributes:
        supports: list of (support, position) tuples, one per support.
        load: list of dictionaries, one per load:
            {"type": "point", "load": N, "position": m, "representation": arrow}
            {"type": "uniform", "w": N/m, "start": m, "end": m, "representation": drawing}
    """

    def __init__(self, length = 10, unit=0.8, thickness=0.2, color=WHITE, **kwargs):
        super().__init__(**kwargs)

        self.length = length
        self.unit = unit
        self.thickness = thickness
        self.supports = []
        self.load = []

        self.body = Rectangle(width=length*unit, height=thickness, color=color)
        self.add(self.body)

    def point_at(self, position):
        """Screen point on the beam's centre line, `position` metres from the left end."""
        return self.body.get_left() + RIGHT * position *self.unit

    def top_at(self, position):
        """Screen point on the beam's top edge, `position` metres from the left end."""
        return self.point_at(position) + UP * self.thickness/2

    def bottom_at(self, position):
        """Screen point on the beam's bottom edge, `position` metres from the left end."""
        return self.point_at(position) + DOWN * self.thickness/2

    def support_type(self, support_class):
        """The kind of a support class: "pin", "roller" or "fixed"."""
        return  support_class.kind

    def add_support(self, support_class, position = 0):
        """Create a support at `position` metres, add it to the beam and return it.

        Pins and rollers hang under the beam (their pin on the bottom edge).
        A fixed support is a wall centred on the beam's end, taller than the
        beam, with its hatching facing away from the beam.

        Args:
            support_class: the class to create, e.g. PinSupport (not an instance).
            position: where the support goes, in metres from the left end.
        """
        support_kind = self.support_type(support_class)
        
        if support_kind == "pin" or support_kind == "roller":

            support = support_class(point = self.bottom_at(position))
            self.add(support)

        # fixed: a wall centred on the beam's end, sized from the beam's thickness
        elif support_kind == "fixed":
            wall_factor = 2.5 # wall height is 2.5 x beam thickness
            wall_min_height = 0.8 #but never smaller than this
            wall_height = max(wall_factor * self.thickness, wall_min_height)

            # turn the wall half a turn so the hatching faces away from the beam
            if position == 0:
                angle = PI
            else:
                angle = 0

            support = support_class(point = self.point_at(position), size = wall_height, angle = angle)
            self.add(support)

        self.supports.append((support, position))
        return support

    def add_point_load(self, position, load, label):
        """Add a downward point load and return its arrow.

        Args:
            position: where the load acts, in metres from the left end.
            load: size of the load (N), stored for the calculations.
            label: LaTeX text shown above the arrow, e.g. "F".
        """
        # the load must lie on the beam
        if not(position <= self.length) or not(position >= 0):
            raise NotImplementedError(
                f"point loads must be located within the beam length (0 to {self.length}), but the position of the load is {position} "
                )
        
        point_load = PointLoadArrow(point = self.top_at(position), label = label)
        load_info = {"type": "point", "load": load, "position": position, "representation": point_load}
        self.load.append(load_info)    
        self.add(point_load)

        return point_load
       
    def add_uniform_load(self, start, end, w, label):
        """Add a downward uniform load and return its drawing.

        For now the load must cover the whole beam (start = 0, end = length).

        Args:
            start: where the load starts, in metres from the left end.
            end: where the load ends, in metres from the left end.
            w: load per metre (N/m), stored for the calculations.
            label: LaTeX text shown above the load, e.g. "w".
        """
        # the load must cover the whole beam (partial loads: see TODO in analysis.py)
        if start != 0 or end != self.length:
            raise NotImplementedError(
                f"uniform loads must cover the whole beam (0 to {self.length}), "
                f"but this one goes from {start} to {end}"
            )

        uniform_load = UniformLoad(start = self.top_at(start) ,end = self.top_at(end), label = label)
        load_info = {"type":"uniform", "w": w, "start": start, "end" : end, "representation": uniform_load}
        self.load.append(load_info)
        self.add(uniform_load)
        
        return uniform_load

    def reactions_simply_supported(self):
        """Reactions (RA, RB) in N of a simply supported beam, upwards positive.

        A is the support at 0, B the one at length. The reactions of all loads
        are added up. Raises NotImplementedError if the beam is not pin + roller.
        """
        # add up the reactions of all loads
        RA_total = 0
        RB_total = 0
        # span = distance between the supports; equal to the length while
        # the supports must be at both ends (change this for overhangs)
        span = self.length

        if self.beam_type() == "simple_beam":
            for load in self.load:

                if load["type"] == "uniform":
                    
                    RA, RB = simply_supported_uniform_load_reaction(w=load["w"], span=span)
                    RA_total += RA
                    RB_total += RB

                elif load["type"] == "point":
                        
                    RA,RB = simply_supported_point_load_reaction(load["load"], load["position"], span)
                    RA_total += RA
                    RB_total += RB 

                else:
                    
                    raise NotImplementedError("Unexpected load type. Check if it is (point or uniform)")

        else:
            raise NotImplementedError("Check if this beam is simply supported with the combination of one pinned and one roller supports at each ends or not")
        return RA_total, RB_total

    def reactions_fixed(self):
        """Reactions (RA, MA) of a cantilever: force (N) and moment (N·m) at the wall.

        The wall can be at either end; MA is negative because a cantilever hogs.
        Raises NotImplementedError if the beam is not a cantilever.
        """
        if self.beam_type() == "fixed_left":
            RA_total = 0
            MA_total = 0
            for load in self.load:
                if load["type"] == "point":
                        
                    RA, MA = cantilever_point_load_reaction(load["load"], load["position"])
                    RA_total += RA
                    MA_total += MA

                elif load["type"] == "uniform":
                    
                    RA, MA = cantilever_uniform_load_reaction(load["w"], self.length)
                    RA_total += RA
                    MA_total += MA
                
                else:
                    raise NotImplementedError("Unexpected load type. Check if it is (fixed)")

        
        # wall on the right: mirror, measure the load position from the wall
        elif self.beam_type() == "fixed_right":
            RA_total = 0
            MA_total = 0
            for load in self.load:
                if load["type"] == "point":
                    
                    RA, MA = cantilever_point_load_reaction(load["load"], self.length - load["position"])
                    RA_total += RA
                    MA_total += MA

                elif load["type"] == "uniform":
            
                    RA, MA =  cantilever_uniform_load_reaction(load["w"], self.length)
                    RA_total += RA
                    MA_total += MA
                
                else:
                    raise NotImplementedError("Unexpected load type. Check if it is (fixed)")

        else:
            raise NotImplementedError(f"Check if this beam is simply supported with a fixed supports at one of its ends")

        return RA_total, MA_total 

    def reactions(self):
        """Support reactions for any beam type; use this instead of the two above.

        Returns (RA, RB) in N for a simply supported beam, and (RA, MA) in N
        and N·m for a cantilever. Careful: the second value is a force for one
        beam type and a moment for the other.
        """
        beam_kind = self.beam_type()
        
        if beam_kind == "simple_beam":
            RA, RB = self.reactions_simply_supported()

            return RA, RB

        elif beam_kind =="fixed_left" or beam_kind == "fixed_right":
            RA, MA = self.reactions_fixed()

            return RA, MA

        else:
            raise NotImplementedError("Unexpected support type, check if its (pin + roller) or fixed")

    def beam_type(self):
        """Kind of beam from its supports: "simple_beam", "fixed_left" or "fixed_right".

        All rules about valid support combinations live here; every calculation
        asks this method first. Raises NotImplementedError for supports not at
        the ends, ValueError for any other combination (e.g. two rollers).
        """
        kinds = []
        positions = []
        beam_type_info = None
        
        for support, position in self.supports:
            kinds.append(support.kind)
            positions.append(position)

        if sorted(kinds) == ["pin", "roller"] :
            if max(positions)== self.length and min(positions)==0:
                beam_type_info = "simple_beam"

            else:
                raise NotImplementedError(f"a simply supported beam needs its supports at both end (0 and {self.length}, but they are at {positions})")

        elif kinds == ["fixed"]:

            if positions == [0]:
                beam_type_info = "fixed_left"

            elif positions == [self.length]:
                beam_type_info = "fixed_right"

            else:
                raise NotImplementedError(f"a fixed / cantilever's support must be at 0 (the left end) or {self.length} on the right end, but it is at {positions[0]}")

        else:
            raise ValueError("Unexpected support type, check if its (pin + roll) or fixed")
        
        return beam_type_info

    def shear(self, position_cut):
        """Shear force V at `position_cut` metres from the left end, in N.

        Adds up the shear of every load (superposition), using the formulas
        that match beam_type(). Sign convention: upward forces on the piece
        left of the cut are positive (see analysis.py).
        For a wall on the right, positions are measured from the wall and the
        sign of V is flipped, because the left piece is now the free end.
        """
        V = 0
        
        beam_type = self.beam_type()
        
        for load in self.load:
            if beam_type == "simple_beam" and load["type"] == "point":
                V += simply_supported_point_load_shear(load["load"], load["position"], span=self.length, position_cut= position_cut)

            elif beam_type == "fixed_left" and load["type"] == "point":
                    
                V += cantilever_point_load_shear(load["load"], load["position"], position_cut= position_cut)

            elif beam_type == "fixed_right" and load["type"] == "point":
                V += -cantilever_point_load_shear(load["load"], self.length - load["position"] ,self.length -  position_cut)


            elif beam_type== "simple_beam" and load["type"] == "uniform":
                V += simply_supported_uniform_load_shear(load["w"], self.length, position_cut)

            elif beam_type == "fixed_left" and load ["type"] == "uniform":
                
                V += cantilever_uniform_load_shear(load["w"], self.length, position_cut)
                
            elif beam_type == "fixed_right" and load["type"] == "uniform":

                V +=  - cantilever_uniform_load_shear(load["w"], self.length, self.length - position_cut)
            else:
                raise NotImplementedError(f"shear() only handles point load, but this load is of type {load['type']}")    

        return V

    def moment(self, position_cut):
        """Bending moment M at `position_cut` metres from the left end, in N·m.

        Adds up the moment of every load (superposition), using the formulas
        that match beam_type(). Positive M means sagging (see analysis.py).
        For a wall on the right, positions are measured from the wall; the
        moment keeps its sign (a cantilever always hogs).
        """
        M = 0
        beam_type = self.beam_type()

        for load in self.load:
            if beam_type == "simple_beam" and load["type"] == "point":
                M += simply_supported_point_load_moment(load["load"], load["position"], self.length, position_cut)

            elif beam_type == "fixed_left" and load["type"] == "point":
                M += cantilever_point_load_moment(load["load"], load["position"], position_cut)

            elif beam_type == "fixed_right" and load["type"] == "point":
                M +=cantilever_point_load_moment(load["load"], self.length - load["position"] , self.length - position_cut)

            elif beam_type == "simple_beam" and load["type"] == "uniform":
                M += simply_supported_uniform_load_moment(load["w"], self.length, position_cut)

            elif beam_type == "fixed_left" and load["type"] == "uniform":
                M += cantilever_uniform_load_moment(load["w"], self.length, position_cut)

            elif beam_type == "fixed_right" and load["type"] == "uniform":
                M += cantilever_uniform_load_moment(load["w"], self.length , self.length - position_cut)
            else:
                raise NotImplementedError(f"moment() only handles point load, but this load is of type {load['type']}")    
                            
        return M


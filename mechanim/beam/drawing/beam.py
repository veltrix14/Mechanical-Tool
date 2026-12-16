"""Beam: draws itself, its supports and loads, and computes reactions, V(x), M(x).

The numbers come from maths/analysis.py; this file only collects the loads and
adds their results up (superposition).
"""

# TODO: handle a wall on the right in one place (now copied in three methods)
# TODO: sloped beams
# TODO: supports away from the beam ends (overhangs) and loads over part of the beam


from manim import *
from ...loads import *
from ..maths.analysis import *
from ...supports import *


class Beam(VGroup):
    """A horizontal beam that draws itself, its supports and its loads.

    Positions along the beam are in metres from the left end.

    Parameters
    ----------
    length
        Length of the beam (m).
    scale
        Screen units per metre.
    thickness
        Drawn thickness of the beam (screen units).
    color
        Colour of the beam.

    Attributes
    ----------
    supports
        List of (support, position) tuples, one per support.
    loads
        List of dicts, one per load:

        {"kind": "point", "load": N, "position": m, "representation": arrow}
        {"kind": "uniform", "w": N/m, "start": m, "end": m, "representation": drawing}
    """

    def __init__(self, length=10, scale=0.8, thickness=0.2, color=WHITE, **kwargs):
        super().__init__(**kwargs)

        self.length = length
        self.scale = scale
        self.thickness = thickness
        self.supports = []
        self.loads = []

        self.body = Rectangle(width=length*scale, height=thickness, color=color)
        self.add(self.body)

    # Geometry: from metres along the beam to points on the screen

    def point_at(self, position):
        """Return the screen point on the beam's centre line at position.

        Parameters
        ----------
        position
            Distance from the left end (m).

        Returns
        -------
        The screen point [x, y, 0].
        """
        return self.body.get_left() + RIGHT * position *self.scale

    def top_at(self, position):
        """Return the screen point on the beam's top edge at position.

        Parameters
        ----------
        position
            Distance from the left end (m).

        Returns
        -------
        The screen point [x, y, 0].
        """
        return self.point_at(position) + UP * self.thickness/2

    def bottom_at(self, position):
        """Return the screen point on the beam's bottom edge at position.

        Parameters
        ----------
        position
            Distance from the left end (m).

        Returns
        -------
        The screen point [x, y, 0].
        """
        return self.point_at(position) + DOWN * self.thickness/2

    def add_support(self, kind, position=0):
        """Create a support at position, add it to the beam and return it.

        Parameters
        ----------
        kind
            "pin", "roller" or "fixed" (the same words as TrussModel.add_support).
        position
            Where the support goes, in metres from the left end.

        Returns
        -------
        The new support symbol.

        Raises
        ------
        ValueError
            For any other kind.

        Examples
        --------
        beam.add_support("pin", position=0)
        beam.add_support("roller", position=10)
        """
        support_classes = {"pin": PinSupport, "roller": RollerSupport, "fixed": FixedSupport}

        if kind not in support_classes:
            raise ValueError(f"support kind '{kind}' is not supported, expected 'pin', 'roller' or 'fixed'")

        support_class = support_classes[kind]
        support_kind = kind

        if support_kind == "pin" or support_kind == "roller":

            support = support_class(point = self.bottom_at(position))
            self.add(support)

        # fixed support: a wall at the beam's end, sized to the beam
        elif support_kind == "fixed":
            wall_factor = 2.5 # the wall is 2.5 times as tall as the beam is thick
            wall_min_height = 0.8 # but never shorter than this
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

        Parameters
        ----------
        position
            Where the load acts, in metres from the left end.
        load
            Size of the load (N), stored for the calculations.
        label
            LaTeX text shown above the arrow, e.g. "F".

        Returns
        -------
        The arrow on the beam's top edge.

        Raises
        ------
        NotImplementedError
            If position is not on the beam.
        """
        # the load must lie on the beam
        if not(position <= self.length) or not(position >= 0):
            raise NotImplementedError(
                f"point loads must be located within the beam length (0 to {self.length}), but the position of the load is {position} "
                )

        point_load = PointLoadArrow(point = self.top_at(position), label = label)
        load_info = {"kind": "point", "load": load, "position": position, "representation": point_load}
        self.loads.append(load_info)
        self.add(point_load)

        return point_load

    def add_uniform_load(self, start, end, w, label):
        """Add a downward uniform load and return its drawing.

        For now the load must cover the whole beam (start=0, end=length).

        Parameters
        ----------
        start
            Where the load starts, in metres from the left end.
        end
            Where the load ends, in metres from the left end.
        w
            Load per metre (N/m), stored for the calculations.
        label
            LaTeX text shown above the load, e.g. "w".

        Returns
        -------
        The drawing on the beam's top edge.

        Raises
        ------
        NotImplementedError
            If the load does not cover the whole beam.
        """
        # the load must cover the whole beam (loads over part of it: see the TODO in
        # analysis.py)
        if start != 0 or end != self.length:
            raise NotImplementedError(
                f"uniform loads must cover the whole beam (0 to {self.length}), "
                f"but this one goes from {start} to {end}"
            )

        uniform_load = UniformLoad(start = self.top_at(start) ,end = self.top_at(end), label = label)
        load_info = {"kind":"uniform", "w": w, "start": start, "end" : end, "representation": uniform_load}
        self.loads.append(load_info)
        self.add(uniform_load)

        return uniform_load

    # Statics: reactions, shear, moment

    def _reactions_simply_supported(self):
        """Return the reactions of a simply supported beam; all loads are added up.

        A is the support at 0, B the one at length.

        Returns
        -------
        (RA, RB) in N, upwards positive.

        Raises
        ------
        NotImplementedError
            If the beam is not pin + roller, or a load has an
            unknown type.
        """
        # add up the reactions of all loads
        RA_total = 0
        RB_total = 0

        # the span is the distance between the supports; for now they sit at both ends
        span = self.length

        if self._beam_type() == "simple_beam":
            for load in self.loads:

                if load["kind"] == "uniform":

                    RA, RB = simply_supported_uniform_load_reaction(w=load["w"], span=span)
                    RA_total += RA
                    RB_total += RB

                elif load["kind"] == "point":

                    RA,RB = simply_supported_point_load_reaction(load["load"], load["position"], span)
                    RA_total += RA
                    RB_total += RB

                else:

                    raise NotImplementedError("Unexpected load type. Check if it is (point or uniform)")

        else:
            raise NotImplementedError("Check if this beam is simply supported with the combination of one pinned and one roller supports at each ends or not")

        return RA_total, RB_total

    def _reactions_fixed(self):
        """Return the reactions of a cantilever at its wall; all loads are added up.

        The wall can be at either end.

        Returns
        -------
        (RA, MA): force (N, upwards) and moment (N·m) at the wall; MA is negative
        because a cantilever hogs.

        Raises
        ------
        NotImplementedError
            If the beam is not a cantilever, or a load has an
            unknown type.
        """
        if self._beam_type() == "fixed_left":
            RA_total = 0
            MA_total = 0
            for load in self.loads:
                if load["kind"] == "point":

                    RA, MA = cantilever_point_load_reaction(load["load"], load["position"])
                    RA_total += RA
                    MA_total += MA

                elif load["kind"] == "uniform":

                    RA, MA = cantilever_uniform_load_reaction(load["w"], self.length)
                    RA_total += RA
                    MA_total += MA

                else:
                    raise NotImplementedError("Unexpected load type. Check if it is (fixed)")


        # wall on the right: mirror the beam and measure from the wall
        elif self._beam_type() == "fixed_right":
            RA_total = 0
            MA_total = 0
            for load in self.loads:
                if load["kind"] == "point":

                    RA, MA = cantilever_point_load_reaction(load["load"], self.length - load["position"])
                    RA_total += RA
                    MA_total += MA

                elif load["kind"] == "uniform":

                    RA, MA =  cantilever_uniform_load_reaction(load["w"], self.length)
                    RA_total += RA
                    MA_total += MA

                else:
                    raise NotImplementedError("Unexpected load type. Check if it is (fixed)")

        else:
            raise NotImplementedError(f"Check if this beam is simply supported with a fixed supports at one of its ends")

        return RA_total, MA_total

    def reactions(self):
        """Return the support reactions for any beam type.

        Picks the right calculation from the supports (pin + roller, or a
        wall at one end).

        Returns
        -------
        (RA, RB) in N for a simply supported beam, (RA, MA) in N and N·m for a
        cantilever. Careful: the second value is a force for one beam type and a
        moment for the other.

        Raises
        ------
        NotImplementedError
            For any other support combination.
        """
        beam_kind = self._beam_type()

        if beam_kind == "simple_beam":
            RA, RB = self._reactions_simply_supported()
            return RA, RB

        elif beam_kind =="fixed_left" or beam_kind == "fixed_right":
            RA, MA = self._reactions_fixed()
            return RA, MA

        else:
            raise NotImplementedError("Unexpected support type, check if its (pin + roller) or fixed")

    def _beam_type(self):
        """Return the kind of beam, from its supports.

        All rules about valid support combinations live here; every
        calculation asks this method first.

        Returns
        -------
        "simple_beam", "fixed_left" or "fixed_right".

        Raises
        ------
        NotImplementedError
            If the supports are not at the beam ends.
        ValueError
            For any other combination (e.g. two rollers).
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
        """Return the shear force V at position_cut; all loads are added up.

        Upward forces on the left piece are positive (see analysis.py).

        Parameters
        ----------
        position_cut
            Distance of the cut from the left end (m).

        Returns
        -------
        Shear V (N).

        Raises
        ------
        NotImplementedError
            If a load has an unknown type.
        """
        V = 0

        beam_type = self._beam_type()

        for load in self.loads:
            if beam_type == "simple_beam" and load["kind"] == "point":
                V += simply_supported_point_load_shear(load["load"], load["position"], span=self.length, position_cut= position_cut)

            elif beam_type == "fixed_left" and load["kind"] == "point":

                V += cantilever_point_load_shear(load["load"], load["position"], position_cut= position_cut)

            elif beam_type == "fixed_right" and load["kind"] == "point":
                V += -cantilever_point_load_shear(load["load"], self.length - load["position"] ,self.length -  position_cut)


            elif beam_type== "simple_beam" and load["kind"] == "uniform":
                V += simply_supported_uniform_load_shear(load["w"], self.length, position_cut)

            elif beam_type == "fixed_left" and load ["kind"] == "uniform":

                V += cantilever_uniform_load_shear(load["w"], self.length, position_cut)

            elif beam_type == "fixed_right" and load["kind"] == "uniform":

                V +=  - cantilever_uniform_load_shear(load["w"], self.length, self.length - position_cut)
            else:
                raise NotImplementedError(f"shear() only handles point load, but this load is of type {load['kind']}")

        return V

    def moment(self, position_cut):
        """Return the bending moment M at position_cut; all loads are added up.

        Positive M means sagging (see analysis.py).

        Parameters
        ----------
        position_cut
            Distance of the cut from the left end (m).

        Returns
        -------
        Moment M (N·m).

        Raises
        ------
        NotImplementedError
            If a load has an unknown type.
        """
        M = 0
        beam_type = self._beam_type()

        for load in self.loads:
            if beam_type == "simple_beam" and load["kind"] == "point":
                M += simply_supported_point_load_moment(load["load"], load["position"], self.length, position_cut)

            elif beam_type == "fixed_left" and load["kind"] == "point":
                M += cantilever_point_load_moment(load["load"], load["position"], position_cut)

            elif beam_type == "fixed_right" and load["kind"] == "point":
                M +=cantilever_point_load_moment(load["load"], self.length - load["position"] , self.length - position_cut)

            elif beam_type == "simple_beam" and load["kind"] == "uniform":
                M += simply_supported_uniform_load_moment(load["w"], self.length, position_cut)

            elif beam_type == "fixed_left" and load["kind"] == "uniform":
                M += cantilever_uniform_load_moment(load["w"], self.length, position_cut)

            elif beam_type == "fixed_right" and load["kind"] == "uniform":
                M += cantilever_uniform_load_moment(load["w"], self.length , self.length - position_cut)
            else:
                raise NotImplementedError(f"moment() only handles point load, but this load is of type {load['kind']}")

        return M

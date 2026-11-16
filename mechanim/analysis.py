"""Beam statics for single-load cases: reactions, shear V(x) and moment M(x).

No Manim, only numbers. Units: N, m, N·m. Sign conventions:
    x          measured from the left support / wall A, positive to the right
    loads      positive downwards (pass the size of the load)
    reactions  positive upwards
    V(x)       sum of the vertical forces LEFT of the cut, upward positive
    M(x)       positive = sagging (beam bends like a smile)

Simply supported beam: pin A at x = 0, roller B at x = span.
Cantilever: wall A at x = 0, free end at x = length.
"""

# TODO: partial uniform loads (from `start` to `end`, not over the whole beam)
#       - reactions: replace the load by its resultant w * (end - start)
#         acting at its middle (start + end) / 2, then use the point-load
#         reaction formulas
#       - shear / moment: new formulas for three regions of the cut:
#         before the load, inside the load, after the load
#         (the resultant trick is NOT enough here)
#       - add tests, then relax the "whole beam" check in beam.py


# Simply supported beam, point load

def simply_supported_point_load_reaction(load,load_position,span):
    """Reactions (RA, RB) in N of a simply supported beam with one point load.

    Args:
        load: size of the downward load (N).
        load_position: distance of the load from A (m).
        span: distance between A and B (m).
    """

    RB = load * load_position /span
    RA = load - RB

    return RA, RB

def simply_supported_point_load_shear(load,load_position,span,position_cut):
    """Shear V (N) at the cut x = position_cut (m).

    Jumps down by `load` at the load.
    """
    RA, RB = simply_supported_point_load_reaction(load,load_position,span)

    if position_cut > load_position:

        V = -load + RA
    else:

        V = RA

    return V

def simply_supported_point_load_moment(load, load_position, span, position_cut):
    """Moment M (N·m) at the cut x = position_cut (m).

    Zero at A and B, largest under the load.
    """
    RA, RB = simply_supported_point_load_reaction(load,load_position,span)

    if position_cut > load_position:
        M = RA *position_cut - load *(position_cut -load_position)

    else:
        M = RA * position_cut

    return M

# Simply supported beam, uniform load over the whole span

def simply_supported_uniform_load_reaction(w, span):
    """Reactions (RA, RB) in N of a simply supported beam, uniform load w (N/m)."""
    # the load is symmetric, so each support takes half of w * span
    RA = RB = w * span /2

    return RA, RB

def simply_supported_uniform_load_shear(w, span, position_cut):
    """Shear V (N) at the cut x = position_cut (m); linear, zero at midspan."""

    RA, RB = simply_supported_uniform_load_reaction(w, span)

    V = RA - w*position_cut

    return V

def simply_supported_uniform_load_moment(w, span, position_cut):
    """Moment M (N·m) at the cut x = position_cut (m).

    Parabola, largest at midspan: w * span**2 / 8.
    """

    RA =  simply_supported_uniform_load_reaction(w, span)[0]

    # the load left of the cut, w * x, acts at its middle: x / 2 from the cut
    M = RA*position_cut - w*position_cut**2/2

    return M


# Cantilever, point load

def cantilever_point_load_reaction(load, load_position):
    """Reactions (RA, MA) of a cantilever with one point load.

    Args:
        load: size of the downward load (N).
        load_position: distance of the load from the wall A (m).

    Returns:
        RA: vertical reaction at the wall, upwards (N).
        MA: moment at the wall, M(0) (N·m); negative, because a cantilever hogs.
    """
    RA = load
    # the load turns the beam about A with arm load_position; hogging is negative
    MA = -load * load_position

    return RA, MA

def cantilever_point_load_shear(load, load_position, position_cut):
    """Shear V (N) at the cut x = position_cut (m).

    RA between the wall and the load, zero beyond the load.
    """
    RA, _ = cantilever_point_load_reaction(load, load_position)

    if position_cut > load_position:
        V = RA - load
    else:
        V = RA

    return V

def cantilever_point_load_moment(load, load_position, position_cut):
    """Moment M (N·m) at the cut x = position_cut (m).

    MA at the wall, rises linearly to zero under the load, zero beyond it.
    """
    if position_cut > load_position:
        M = 0       # nothing on the beam to the right of the cut
    else:
        # taken from the RIGHT piece: the load at arm (load_position - x),
        # hogging so negative. Same result as MA + RA * x from the left.
        M = -load * (load_position - position_cut)

    return M

# Cantilever, uniform load over the whole length

def cantilever_uniform_load_reaction(w, length):
    """Reactions (RA, MA) of a cantilever with a uniform load.

    Args:
        w: load per metre, downwards (N/m).
        length: length of the cantilever (m).

    Returns:
        RA: vertical reaction at the wall, upwards (N).
        MA: moment at the wall, M(0) (N·m); negative, because a cantilever hogs.
    """
    RA = w * length
    # the total load acts at the middle of the beam, length / 2 from A
    MA = -w * length**2 / 2

    return RA, MA

def cantilever_uniform_load_shear(w, length, position_cut):
    """Shear V (N) at the cut x = position_cut (m).

    Falls linearly from RA at the wall to zero at the free end.
    """
    RA, _ = cantilever_uniform_load_reaction(w, length)

    V = RA - w * position_cut

    return V

def cantilever_uniform_load_moment(w, length, position_cut):
    """Moment M (N·m) at the cut x = position_cut (m).

    Parabola from MA at the wall to zero at the free end.
    """
    # taken from the RIGHT piece: load w * (length - x) acting at its middle,
    # (length - x) / 2 from the cut, hogging so negative.
    # Same result as MA + RA * x - w * x**2 / 2 from the left.
    M = -w * (length - position_cut)**2 / 2

    return M

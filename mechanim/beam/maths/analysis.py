"""Beam statics for single-load cases: reactions, shear V(x) and moment M(x).

No Manim, only numbers (N, m, N·m). x from the left support / wall A, loads
positive downwards, reactions positive upwards, V upward positive on the left
piece, M positive = sagging.
"""

# TODO: loads over only part of the beam
#       - reactions: replace the load by one force at its middle
#       - shear and moment: new formulas before, inside and after the load
#       - add tests, then allow it in beam.py


# Simply supported beam, point load

def simply_supported_point_load_reaction(load, load_position, span):
    """Return the reactions of a simply supported beam with one point load.

    Parameters
    ----------
    load
        Size of the downward load (N).
    load_position
        Distance of the load from A (m).
    span
        Distance between A and B (m).

    Returns
    -------
    (RA, RB) in N, upwards positive.

    Examples
    --------
    >>> simply_supported_point_load_reaction(load=12, load_position=1, span=4)
    (9.0, 3.0)
    """

    RB = load * load_position /span
    RA = load - RB

    return RA, RB

def simply_supported_point_load_shear(load, load_position, span, position_cut):
    """Return the shear V at the cut of a simply supported beam with one point load.

    V jumps down by load at the load.

    Parameters
    ----------
    load
        Size of the downward load (N).
    load_position
        Distance of the load from A (m).
    span
        Distance between A and B (m).
    position_cut
        Distance of the cut from A (m).

    Returns
    -------
    Shear V (N), see the module's sign conventions.
    """
    RA, RB = simply_supported_point_load_reaction(load,load_position,span)

    if position_cut > load_position:

        V = -load + RA
    else:

        V = RA

    return V

def simply_supported_point_load_moment(load, load_position, span, position_cut):
    """Return the moment M at the cut of a simply supported beam with one point load.

    Zero at A and B, largest under the load.

    Parameters
    ----------
    load
        Size of the downward load (N).
    load_position
        Distance of the load from A (m).
    span
        Distance between A and B (m).
    position_cut
        Distance of the cut from A (m).

    Returns
    -------
    Moment M (N·m), sagging positive.
    """
    RA, RB = simply_supported_point_load_reaction(load,load_position,span)

    if position_cut > load_position:
        M = RA *position_cut - load *(position_cut -load_position)

    else:
        M = RA * position_cut

    return M

# Simply supported beam, uniform load over the whole span

def simply_supported_uniform_load_reaction(w, span):
    """Return the reactions of a simply supported beam with a uniform load.

    Parameters
    ----------
    w
        Load per metre, downwards (N/m).
    span
        Distance between A and B (m).

    Returns
    -------
    (RA, RB) in N, upwards positive; both are w * span / 2.
    """
    # the load is symmetric, so each support carries half of it
    RA = RB = w * span /2

    return RA, RB

def simply_supported_uniform_load_shear(w, span, position_cut):
    """Return the shear V at the cut of a simply supported beam with a uniform load.

    Linear, zero at midspan.

    Parameters
    ----------
    w
        Load per metre, downwards (N/m).
    span
        Distance between A and B (m).
    position_cut
        Distance of the cut from A (m).

    Returns
    -------
    Shear V (N).
    """

    RA, RB = simply_supported_uniform_load_reaction(w, span)

    V = RA - w*position_cut

    return V

def simply_supported_uniform_load_moment(w, span, position_cut):
    """Return the moment M at the cut of a simply supported beam with a uniform load.

    A parabola, largest at midspan: w * span**2 / 8.

    Parameters
    ----------
    w
        Load per metre, downwards (N/m).
    span
        Distance between A and B (m).
    position_cut
        Distance of the cut from A (m).

    Returns
    -------
    Moment M (N·m), sagging positive.
    """

    RA =  simply_supported_uniform_load_reaction(w, span)[0]

    # the load left of the cut acts at its middle, halfway to the cut
    M = RA*position_cut - w*position_cut**2/2

    return M


# Cantilever, point load

def cantilever_point_load_reaction(load, load_position):
    """Return the reactions of a cantilever with one point load.

    Parameters
    ----------
    load
        Size of the downward load (N).
    load_position
        Distance of the load from the wall A (m).

    Returns
    -------
    (RA, MA): the vertical reaction at the wall, upwards (N), and the moment at the
    wall, M(0) (N·m); MA is negative because a cantilever hogs.
    """
    RA = load

    # the load turns the beam about the wall; hogging counts as negative
    MA = -load * load_position

    return RA, MA

def cantilever_point_load_shear(load, load_position, position_cut):
    """Return the shear V at the cut of a cantilever with one point load.

    RA between the wall and the load, zero beyond the load.

    Parameters
    ----------
    load
        Size of the downward load (N).
    load_position
        Distance of the load from the wall A (m).
    position_cut
        Distance of the cut from the wall A (m).

    Returns
    -------
    Shear V (N).
    """
    RA, _ = cantilever_point_load_reaction(load, load_position)

    if position_cut > load_position:
        V = RA - load
    else:
        V = RA

    return V

def cantilever_point_load_moment(load, load_position, position_cut):
    """Return the moment M at the cut of a cantilever with one point load.

    MA at the wall, rises linearly to zero under the load, zero beyond it.

    Parameters
    ----------
    load
        Size of the downward load (N).
    load_position
        Distance of the load from the wall A (m).
    position_cut
        Distance of the cut from the wall A (m).

    Returns
    -------
    Moment M (N·m), never positive (a cantilever hogs).
    """
    if position_cut > load_position:
        M = 0       # nothing on the beam to the right of the cut
    else:
        # taken from the right piece, where only the load is; hogging counts as negative
        M = -load * (load_position - position_cut)

    return M

# Cantilever, uniform load over the whole length

def cantilever_uniform_load_reaction(w, length):
    """Return the reactions of a cantilever with a uniform load.

    Parameters
    ----------
    w
        Load per metre, downwards (N/m).
    length
        Length of the cantilever (m).

    Returns
    -------
    (RA, MA): the vertical reaction at the wall, upwards (N), and the moment at the
    wall, M(0) (N·m); MA is negative because a cantilever hogs.
    """
    RA = w * length

    # the whole load acts at the middle of the beam
    MA = -w * length**2 / 2

    return RA, MA

def cantilever_uniform_load_shear(w, length, position_cut):
    """Return the shear V at the cut of a cantilever with a uniform load.

    Falls linearly from RA at the wall to zero at the free end.

    Parameters
    ----------
    w
        Load per metre, downwards (N/m).
    length
        Length of the cantilever (m).
    position_cut
        Distance of the cut from the wall A (m).

    Returns
    -------
    Shear V (N).
    """
    RA, _ = cantilever_uniform_load_reaction(w, length)

    V = RA - w * position_cut

    return V

def cantilever_uniform_load_moment(w, length, position_cut):
    """Return the moment M at the cut of a cantilever with a uniform load.

    A parabola from MA at the wall to zero at the free end.

    Parameters
    ----------
    w
        Load per metre, downwards (N/m).
    length
        Length of the cantilever (m).
    position_cut
        Distance of the cut from the wall A (m).

    Returns
    -------
    Moment M (N·m), never positive (a cantilever hogs).
    """
    # taken from the right piece: only the load right of the cut, acting at its middle;
    # hogging counts as negative
    M = -w * (length - position_cut)**2 / 2

    return M

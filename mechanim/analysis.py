
# Units: N, m, N·m
# Sign conventions:
#   x         measured from the left support A, positive to the right
#   loads     positive downwards
#   reactions positive upwards
#   V(x)      upward minus downward forces left of the cut
#   M(x)      sum of (force × distance to the cut) left of the cut, up positive;
#             positive M = sagging

def simply_supported_point_load_reaction(load,load_position,span):
    """Support reactions for a simply supported beam with one point load.

    Pin support A at x = 0 (left), roller support B at x = span (right).

    Args:
        load: size of the downward point load (N).
        load_position: distance of the load from support A (m).
        span: distance between supports A and B (m).

    Returns:
        (RA, RB): the vertical reactions at A and B, positive upwards (N).

    """

    RB = load * load_position /span
    RA = load - RB

    return RA, RB

def simply_supported_point_load_shear(load,load_position,span,x):
    """Shear force V(x) for a simply supported beam with one point load.

    Same beam as simply_supported_point_load_reaction. V(x) is the sum of
    the vertical forces to the LEFT of a cut at x, upward forces positive.
    The shear jumps down by `load` at x = load_position.

    Args:
        load: size of the downward point load (N).
        load_position: distance of the load from support A (m).
        span: distance between supports A and B (m).
        x: position of the cut, measured from support A (m), 0 <= x <= span.

    Returns:
        V: the shear force at x (N).

    """
    RA, RB = simply_supported_point_load_reaction(load,load_position,span)

    if x > load_position:

        V = -load + RA
    else:
        
        V = RA

    return V

def simply_supported_point_load_moment(load, load_position, span, x):
    """Bending moment M(x) for a simply supported beam with one point load.

    Same beam as simply_supported_point_load_reaction. M(x) is the sum of
    (force × distance to the cut) for every force to the LEFT of a cut at x,
    upward forces positive. Positive M means the beam sags. M is zero at
    both supports and largest under the load.

    Args:
        load: size of the downward point load (N).
        load_position: distance of the load from support A (m).
        span: distance between supports A and B (m).
        x: position of the cut, measured from support A (m), 0 <= x <= span.

    Returns:
        M: the bending moment at x (N·m).

    """
    RA, RB = simply_supported_point_load_reaction(load,load_position,span)

    if x > load_position:
        M = RA *x - load *(x -load_position)

    else:
        M = RA * x

    return M
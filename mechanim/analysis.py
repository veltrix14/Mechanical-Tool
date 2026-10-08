
# Units: N, m, N·m
# Sign conventions:
#   x         measured from the left support A, positive to the right
#   loads     positive downwards
#   reactions positive upwards
#   V(x)      upward minus downward forces left of the cut
#   M(x)      sum of (force × distance to the cut) left of the cut, up positive;
#             positive M = sagging


# Point Load forces and moment calculation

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

# Uniform load forces and moment calculation

def simply_supported_uniform_load_reaction(w, span):
    """Support reactions for a simply supported beam with a uniform load.

    Pin support A at x = 0 (left), roller support B at x = span (right).
    The load w acts downwards along the whole span.

    Args:
        w: uniform load per metre, downwards (N/m).
        span: distance between supports A and B (m).

    Returns:
        (RA, RB): the vertical reactions at A and B, positive upwards (N).
    """
    # total load w * span, shared equally because the load is symmetric
    RA = RB = w * span /2

    return RA, RB

def simply_supported_uniform_load_shear(w, span, x):
    """Shear force V(x) for a simply supported beam with a uniform load.

    Same beam as simply_supported_uniform_load_reaction. V(x) is the sum of
    the vertical forces to the LEFT of a cut at x, upward forces positive.
    V falls linearly from RA at A to -RB at B and is zero at midspan.

    Args:
        w: uniform load per metre, downwards (N/m).
        span: distance between supports A and B (m).
        x: position of the cut, measured from support A (m), 0 <= x <= span.

    Returns:
        V: the shear force at x (N).
    """

    RA, RB = simply_supported_uniform_load_reaction(w, span)
    
    V = RA - w*x

    return V

def simply_supported_uniform_load_moment(w, span, x):
    """Bending moment M(x) for a simply supported beam with a uniform load.

    Same beam as simply_supported_uniform_load_reaction. M(x) is the sum of
    (force × distance to the cut) for every force to the LEFT of a cut at x,
    upward forces positive. The load left of the cut (w * x) acts at its
    middle, x / 2 from the cut. M is a parabola: zero at both supports and
    largest at midspan, where M = w * span**2 / 8.

    Args:
        w: uniform load per metre, downwards (N/m).
        span: distance between supports A and B (m).
        x: position of the cut, measured from support A (m), 0 <= x <= span.

    Returns:
        M: the bending moment at x (N·m).
    """

    RA =  simply_supported_uniform_load_reaction(w, span)[0]

    M = RA*x - w*x**2/2

    return M


# cantilever point load

def cantilever_point_load_reaction(load, load_position, length):
    """Support reactions for a cantilever with one point load.

    Fixed support (wall) A at x = 0, free end at x = length.
    The wall pushes up AND stops the beam rotating, so it has two reactions.

    Args:
        load: size of the downward point load (N).
        load_position: distance of the load from the wall A (m).
        length: length of the cantilever (m).

    Returns:
        (RA, MA): RA is the vertical reaction at A, positive upwards (N).
        MA is the bending moment at the wall, M(0) (N·m). It is negative
        because a cantilever hogs (bends like a frown).

    Example:
        >>> cantilever_point_load_reaction(load=20, load_position=4, length=6)
        (20, -80)
    """
    # vertical forces: the wall carries the whole load
    RA = load
    # the load turns the beam about A with arm load_position; hogging is negative
    MA = -load * load_position

    return RA, MA

def cantilever_point_load_shear(load, load_position, length, x):
    """Shear force V(x) for a cantilever with one point load.

    Same beam as cantilever_point_load_reaction. V(x) is the sum of the
    vertical forces to the LEFT of a cut at x, upward forces positive.
    V = RA between the wall and the load, and zero beyond the load.

    Args:
        load: size of the downward point load (N).
        load_position: distance of the load from the wall A (m).
        length: length of the cantilever (m).
        x: position of the cut, measured from the wall A (m), 0 <= x <= length.

    Returns:
        V: the shear force at x (N).

    Example:
        >>> cantilever_point_load_shear(load=20, load_position=4, length=6, x=2)
        20
        >>> cantilever_point_load_shear(load=20, load_position=4, length=6, x=5)
        0
    """
    RA, _ = cantilever_point_load_reaction(load, load_position, length)

    if x > load_position:
        V = RA - load       # RA up, load down: they cancel
    else:
        V = RA

    return V

def cantilever_point_load_moment(load, load_position, length, x):
    """Bending moment M(x) for a cantilever with one point load.

    Same beam as cantilever_point_load_reaction. Positive M means sagging,
    so the hogging cantilever has M <= 0. M is largest at the wall
    (M(0) = MA), rises linearly to zero under the load, and is zero
    beyond the load.

    Args:
        load: size of the downward point load (N).
        load_position: distance of the load from the wall A (m).
        length: length of the cantilever (m).
        x: position of the cut, measured from the wall A (m), 0 <= x <= length.

    Returns:
        M: the bending moment at x (N·m).

    Example:
        >>> cantilever_point_load_moment(load=20, load_position=4, length=6, x=0)
        -80
        >>> cantilever_point_load_moment(load=20, load_position=4, length=6, x=2)
        -40
    """
    if x > load_position:
        M = 0       # nothing on the beam to the right of the cut
    else:
        # taken from the RIGHT piece: the load at arm (load_position - x),
        # hogging so negative. Same result as MA + RA * x from the left.
        M = -load * (load_position - x)

    return M

# cantilever uniform load

def cantilever_uniform_load_reaction(w, length):
    """Support reactions for a cantilever with a uniform load.

    Fixed support (wall) A at x = 0, free end at x = length.
    The load w acts downwards along the whole length.

    Args:
        w: uniform load per metre, downwards (N/m).
        length: length of the cantilever (m).

    Returns:
        (RA, MA): RA is the vertical reaction at A, positive upwards (N).
        MA is the bending moment at the wall, M(0) (N·m). It is negative
        because a cantilever hogs (bends like a frown).

    Example:
        >>> cantilever_uniform_load_reaction(w=4, length=6)
        (24, -72.0)
    """
    # vertical forces: the wall carries the whole load w * length
    RA = w * length
    # the total load acts at the middle of the beam, length / 2 from A
    MA = -w * length**2 / 2

    return RA, MA

def cantilever_uniform_load_shear(w, length, x):
    """Shear force V(x) for a cantilever with a uniform load.

    Same beam as cantilever_uniform_load_reaction. V(x) is the sum of the
    vertical forces to the LEFT of a cut at x, upward forces positive.
    V falls linearly from RA at the wall to zero at the free end.

    Args:
        w: uniform load per metre, downwards (N/m).
        length: length of the cantilever (m).
        x: position of the cut, measured from the wall A (m), 0 <= x <= length.

    Returns:
        V: the shear force at x (N).

    Example:
        >>> cantilever_uniform_load_shear(w=4, length=6, x=0)
        24
        >>> cantilever_uniform_load_shear(w=4, length=6, x=3)
        12
    """
    RA, _ = cantilever_uniform_load_reaction(w, length)

    # RA up, load w * x down on the left piece
    V = RA - w * x

    return V

def cantilever_uniform_load_moment(w, length, x):
    """Bending moment M(x) for a cantilever with a uniform load.

    Same beam as cantilever_uniform_load_reaction. Positive M means sagging,
    so the hogging cantilever has M <= 0. M is a parabola: largest at the
    wall (M(0) = MA) and zero at the free end.

    Args:
        w: uniform load per metre, downwards (N/m).
        length: length of the cantilever (m).
        x: position of the cut, measured from the wall A (m), 0 <= x <= length.

    Returns:
        M: the bending moment at x (N·m).

    Example:
        >>> cantilever_uniform_load_moment(w=4, length=6, x=0)
        -72.0
        >>> cantilever_uniform_load_moment(w=4, length=6, x=3)
        -18.0
    """
    # taken from the RIGHT piece: load w * (length - x) acting at its middle,
    # (length - x) / 2 from the cut, hogging so negative.
    # Same result as MA + RA * x - w * x**2 / 2 from the left.
    M = -w * (length - x)**2 / 2

    return M

"""Pure statics, no Manim. Works in physical units so it can be unit-tested.

Decide and document your sign conventions here, e.g.
    loads positive downwards, reactions positive upwards, sagging M positive.
"""
# TODO: simple data classes for supports and loads (point, uniform)
# TODO: a BeamModel holding length, supports and loads
#       - reactions()  (start with pin + roller, then cantilever)
#       - shear(x)
#       - moment(x)

# pin + roller

def simply_supported_reaction(F,a,L):
    # Reaction force calculated for beam supported with pinned (left) and roller support (right) and a force F at point x = a from the left point.
    
    # RA :- Reaction force at point A in y direction
    # RB :- Reaction force at point B in y direction

    RB = F * a /L
    RA = F - RB

    return RA, RB

def simply_supported_shear(F,a,L,x):

    if x > a:

        V = -F + simply_supported_reaction(F,a,L)[0]
    else:
        
        V = simply_supported_reaction(F,a,L)[0]

    return V

def simply_supported_moment(F, a, L, x):
    if x > a:
        M = simply_supported_reaction(F,a,L)[0]*x - F *(x -a)

    else:
        M = simply_supported_reaction(F,a,L)[0] * x

    return M
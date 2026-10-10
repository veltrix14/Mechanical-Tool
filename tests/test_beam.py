from manim import *
from mechanim import *
from mechanim.analysis import *

def test_simply_supported_uniform_load_reactions_beam():

    start = 0
    end = 10
    w = 2
    beam = Beam(length=10)
    beam.add_support(PinSupport, position = start)
    beam.add_support(RollerSupport, position = end)
    beam.add_uniform_load(start, end, w, label ="w")
    RA, RB = beam.reactions()
    assert RA == 10
    assert RB == 10

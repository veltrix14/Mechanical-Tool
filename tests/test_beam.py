from mechanim import *

def test_simply_supported_uniform_load_reactions_beam():

    start = 0
    end = 10
    w = 2
    beam = Beam(length=10)
    beam.add_support(PinSupport, position = start)
    beam.add_support(RollerSupport, position = end)
    beam.add_uniform_load(start, end, w, label ="w")
    RA, RB = beam.reactions_simply_supported()
    assert RA == 10
    assert RB == 10

def test_simply_supported_point_load_reaction_beam():

    start = 0
    end = 10
    load = 20 #N

    beam = Beam(length=10)
    beam.add_support(PinSupport, position = start)
    beam.add_support(RollerSupport, position = end)
    beam.add_point_load(position=2, load = load, label = "F")
    RA, RB = beam.reactions_simply_supported()
    assert RA == 16
    assert RB == 4

def test_cantilever_point_load_reaction_beam():

    load = 20 #N

    beam = Beam(length = 6)
    beam.add_support(FixedSupport, position = 0)
    beam.add_point_load(position = 4, load = load, label = "F")
    RA, MA = beam.reactions_fixed()
    assert RA == 20
    assert MA == -80     # -load * position = -20 * 4

def test_cantilever_uniform_load_reaction_beam():

    w = 4 #N/m

    beam = Beam(length = 6)
    beam.add_support(FixedSupport, position = 0)
    beam.add_uniform_load(0, 6, w, label = "w")
    RA, MA = beam.reactions_fixed()
    assert RA == 24      # w * length = 4 * 6
    assert MA == -72     # -w * length**2 / 2 = -4 * 36 / 2

def test_cantilever_point_and_uniform_load_reaction_beam():

    beam = Beam(length = 6)
    beam.add_support(FixedSupport, position = 0)
    beam.add_point_load(position = 4, load = 20, label = "F")
    beam.add_uniform_load(0, 6, 4, label = "w")
    RA, MA = beam.reactions_fixed()
    assert RA == 44      # 20 + 24 (superposition)
    assert MA == -152    # -80 + (-72)

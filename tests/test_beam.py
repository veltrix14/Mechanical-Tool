import pytest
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

def test_cantilever_point_load_reaction_right_beam():

    beam = Beam(length = 10)
    beam.add_support(FixedSupport, position = 10)
    beam.add_point_load(position = 6, load = 20, label = "F")
    RA, MA = beam.reactions_fixed()
    assert RA == 20      # the wall still pushes up
    assert MA == -80     # -load * distance from the wall = -20 * (10 - 6)

def test_cantilever_uniform_load_reaction_right_beam():

    beam = Beam(length = 6)
    beam.add_support(FixedSupport, position = 6)
    beam.add_uniform_load(0, 6, 4, label = "w")
    RA, MA = beam.reactions_fixed()
    assert RA == 24      # same as a wall on the left: w * length
    assert MA == -72     # -w * length**2 / 2

# invalid loads: the beam must refuse them when they are added

def test_partial_uniform_load_raises_beam():

    beam = Beam(length = 10)
    beam.add_support(FixedSupport, position = 10)
    with pytest.raises(NotImplementedError):
        beam.add_uniform_load(0, 5, 4, label = "w")
    assert beam.load == []   # the refused load is not stored

def test_point_load_outside_beam_raises_beam():

    beam = Beam(length = 10)
    beam.add_support(PinSupport, position = 0)
    beam.add_support(RollerSupport, position = 10)
    with pytest.raises(NotImplementedError):
        beam.add_point_load(position = 12, load = 20, label = "F")
    assert beam.load == []

# shear and moment
# simply supported (pin at 0, roller at 10)

def test_simply_supported_point_load_shear_beam():

    beam = Beam(length = 10)
    beam.add_support(PinSupport, position = 0)
    beam.add_support(RollerSupport, position = 10)
    beam.add_point_load(position = 2, load = 20, label = "F")
    assert beam.shear(1) == 16       # before the load: RA
    assert beam.shear(5) == -4       # after the load: RA - load

def test_simply_supported_point_load_moment_beam():

    beam = Beam(length = 10)
    beam.add_support(PinSupport, position = 0)
    beam.add_support(RollerSupport, position = 10)
    beam.add_point_load(position = 2, load = 20, label = "F")
    assert beam.moment(2) == 32      # under the load: RA * 2
    assert beam.moment(5) == 20      # 16 * 5 - 20 * 3
    assert beam.moment(10) == 0      # zero at the roller

def test_simply_supported_uniform_load_shear_beam():

    beam = Beam(length = 10)
    beam.add_support(PinSupport, position = 0)
    beam.add_support(RollerSupport, position = 10)
    beam.add_uniform_load(0, 10, 4, label = "w")
    assert beam.shear(0) == 20       # RA = w * span / 2
    assert beam.shear(5) == 0        # zero at midspan
    assert beam.shear(10) == -20

def test_simply_supported_uniform_load_moment_beam():

    beam = Beam(length = 10)
    beam.add_support(PinSupport, position = 0)
    beam.add_support(RollerSupport, position = 10)
    beam.add_uniform_load(0, 10, 4, label = "w")
    assert beam.moment(5) == 50      # w * span**2 / 8
    assert beam.moment(10) == 0

def test_simply_supported_point_and_uniform_load_shear_and_moment_beam():

    beam = Beam(length = 10)
    beam.add_support(PinSupport, position = 0)
    beam.add_support(RollerSupport, position = 10)
    beam.add_point_load(position = 2, load = 20, label = "F")
    beam.add_uniform_load(0, 10, 4, label = "w")
    assert beam.shear(1) == 32       # 16 + 16 (superposition)
    assert beam.shear(5) == -4       # -4 + 0
    assert beam.moment(5) == 70      # 20 + 50

def test_simply_supported_no_load_shear_and_moment_beam():

    beam = Beam(length = 10)
    beam.add_support(PinSupport, position = 0)
    beam.add_support(RollerSupport, position = 10)
    assert beam.shear(5) == 0
    assert beam.moment(5) == 0

# cantilever, wall on the left (fixed at 0)

def test_cantilever_left_point_load_shear_beam():

    beam = Beam(length = 6)
    beam.add_support(FixedSupport, position = 0)
    beam.add_point_load(position = 4, load = 20, label = "F")
    assert beam.shear(2) == 20       # between wall and load
    assert beam.shear(5) == 0        # beyond the load

def test_cantilever_left_point_load_moment_beam():

    beam = Beam(length = 6)
    beam.add_support(FixedSupport, position = 0)
    beam.add_point_load(position = 4, load = 20, label = "F")
    assert beam.moment(0) == -80     # at the wall: -load * 4
    assert beam.moment(2) == -40
    assert beam.moment(5) == 0       # beyond the load

def test_cantilever_left_uniform_load_shear_beam():

    beam = Beam(length = 6)
    beam.add_support(FixedSupport, position = 0)
    beam.add_uniform_load(0, 6, 4, label = "w")
    assert beam.shear(0) == 24       # at the wall: w * length
    assert beam.shear(3) == 12
    assert beam.shear(6) == 0        # free end

def test_cantilever_left_uniform_load_moment_beam():

    beam = Beam(length = 6)
    beam.add_support(FixedSupport, position = 0)
    beam.add_uniform_load(0, 6, 4, label = "w")
    assert beam.moment(0) == -72     # at the wall: -w * length**2 / 2
    assert beam.moment(3) == -18
    assert beam.moment(6) == 0       # free end

# cantilever, wall on the right (fixed at length) - the mirror image

def test_cantilever_right_point_load_shear_beam():

    beam = Beam(length = 10)
    beam.add_support(FixedSupport, position = 10)
    beam.add_point_load(position = 6, load = 20, label = "F")
    assert beam.shear(7) == -20      # between load and wall: sign flipped
    assert beam.shear(5) == 0        # free end side of the load

def test_cantilever_right_point_load_moment_beam():

    beam = Beam(length = 10)
    beam.add_support(FixedSupport, position = 10)
    beam.add_point_load(position = 6, load = 20, label = "F")
    assert beam.moment(10) == -80    # at the wall: -load * (10 - 6)
    assert beam.moment(8) == -40
    assert beam.moment(5) == 0       # free end side of the load

def test_cantilever_right_uniform_load_shear_beam():

    beam = Beam(length = 6)
    beam.add_support(FixedSupport, position = 6)
    beam.add_uniform_load(0, 6, 4, label = "w")
    assert beam.shear(0) == 0        # free end
    assert beam.shear(3) == -12
    assert beam.shear(6) == -24      # at the wall

def test_cantilever_right_uniform_load_moment_beam():

    beam = Beam(length = 6)
    beam.add_support(FixedSupport, position = 6)
    beam.add_uniform_load(0, 6, 4, label = "w")
    assert beam.moment(0) == 0       # free end
    assert beam.moment(3) == -18
    assert beam.moment(6) == -72     # at the wall



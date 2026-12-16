"""Tests for mechanim/beam/maths/analysis.py using hand-calculated textbook cases."""
# TODO: cantilever with end load -> check fixed-end moment = -P*L

from mechanim.beam.maths.analysis import *

def test_point_load_reactions_load_in_middle():
    RA, RB = simply_supported_point_load_reaction(load=20, load_position = 5, span = 10)
    assert RA == 10
    assert RB == 10

def test_point_load_reactions_load_near_A():
    RA,RB = simply_supported_point_load_reaction(load = 20, load_position = 2, span = 10)
    assert RA == 16
    assert RB == 4

def test_point_load_shear_before_load():
    V = simply_supported_point_load_shear(load = 20, load_position= 2,span = 10, position_cut = 1)
    assert V == 16

def test_point_load_shear_after_load():
    V = simply_supported_point_load_shear(load=20, load_position=2, span=10, position_cut=5)
    assert V == -4

def test_point_load_moment_under_load():
    M = simply_supported_point_load_moment(load = 20, load_position = 2, span = 10, position_cut = 2)
    assert M == 32

def test_point_load_moment_after_load():
    M = simply_supported_point_load_moment(load=20, load_position=2, span=10, position_cut=5)
    assert M == 20

def test_point_load_moment_at_B():
    M = simply_supported_point_load_moment(load=20, load_position=2, span=10, position_cut=10)
    assert M == 0

def test_uniform_load_reactions():
    RA, RB = simply_supported_uniform_load_reaction(w=4, span=10)
    assert RA == 20
    assert RB == 20

def test_uniform_load_shear_at_A():
    V = simply_supported_uniform_load_shear(w=4, span=10, position_cut=0)
    assert V == 20

def test_uniform_load_shear_at_midspan():
    V = simply_supported_uniform_load_shear(w=4, span=10, position_cut=5)
    assert V == 0

def test_uniform_load_shear_at_B():
    V = simply_supported_uniform_load_shear(w=4, span=10, position_cut=10)
    assert V == -20

def test_uniform_load_moment_at_midspan():
    # textbook result: M_max = w * span**2 / 8 = 4 * 100 / 8 = 50
    M = simply_supported_uniform_load_moment(w=4, span=10, position_cut=5)
    assert M == 50

def test_uniform_load_moment_at_B():
    M = simply_supported_uniform_load_moment(w=4, span=10, position_cut=10)
    assert M == 0

def test_cantilever_point_load_reactions():
    RA, MA = cantilever_point_load_reaction(load=20, load_position=4)
    assert RA == 20
    assert MA == -80

def test_cantilever_point_load_shear_before_load():
    V = cantilever_point_load_shear(load=20, load_position=4, position_cut=2)
    assert V == 20

def test_cantilever_point_load_shear_after_load():
    V = cantilever_point_load_shear(load=20, load_position=4, position_cut=5)
    assert V == 0

def test_cantilever_point_load_moment_at_wall():
    # fixed-end moment = -load * load_position
    M = cantilever_point_load_moment(load=20, load_position=4, position_cut=0)
    assert M == -80

def test_cantilever_point_load_moment_between_wall_and_load():
    M = cantilever_point_load_moment(load=20, load_position=4, position_cut=2)
    assert M == -40

def test_cantilever_point_load_moment_after_load():
    M = cantilever_point_load_moment(load=20, load_position=4, position_cut=5)
    assert M == 0

def test_cantilever_uniform_load_reactions():
    RA, MA = cantilever_uniform_load_reaction(w=4, length=6)
    assert RA == 24
    assert MA == -72     # -w * length**2 / 2

def test_cantilever_uniform_load_shear_at_wall():
    V = cantilever_uniform_load_shear(w=4, length=6, position_cut=0)
    assert V == 24

def test_cantilever_uniform_load_shear_at_middle():
    V = cantilever_uniform_load_shear(w=4, length=6, position_cut=3)
    assert V == 12

def test_cantilever_uniform_load_shear_at_free_end():
    V = cantilever_uniform_load_shear(w=4, length=6, position_cut=6)
    assert V == 0

def test_cantilever_uniform_load_moment_at_wall():
    M = cantilever_uniform_load_moment(w=4, length=6, position_cut=0)
    assert M == -72

def test_cantilever_uniform_load_moment_at_middle():
    M = cantilever_uniform_load_moment(w=4, length=6, position_cut=3)
    assert M == -18

def test_cantilever_uniform_load_moment_at_free_end():
    M = cantilever_uniform_load_moment(w=4, length=6, position_cut=6)
    assert M == 0

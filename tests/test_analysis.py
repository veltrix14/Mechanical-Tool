"""Tests for mechanim/analysis.py using hand-calculated textbook cases."""
# TODO: simply supported beam, point load -> check both reactions
# TODO: full-span uniform load -> check M at midspan = wL^2/8
# TODO: cantilever with end load -> check fixed-end moment = -P*L

from mechanim.analysis import *

def test_point_load_reactions_load_in_middle():
    RA, RB = simply_supported_point_load_reaction(load=20, load_position = 5, span = 10)
    assert RA == 10
    assert RB == 10

def test_point_load_reactions_load_near_A():
    RA,RB = simply_supported_point_load_reaction(load = 20, load_position = 2, span = 10)
    assert RA == 16
    assert RB == 4

def test_point_load_shear_before_load():
    V = simply_supported_point_load_shear(load = 20, load_position= 2,span = 10, x = 1)
    assert V == 16

def test_point_load_shear_after_load():
    V = simply_supported_point_load_shear(load=20, load_position=2, span=10, x=5)
    assert V == -4

def test_point_load_moment_under_load():
    M = simply_supported_point_load_moment(load = 20, load_position = 2, span = 10, x = 2)
    assert M == 32

def test_point_load_moment_after_load():
    M = simply_supported_point_load_moment(load=20, load_position=2, span=10, x=5)
    assert M == 20

def test_point_load_moment_at_B():
    M = simply_supported_point_load_moment(load=20, load_position=2, span=10, x=10)
    assert M == 0
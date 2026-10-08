"""Tests for mechanim/analysis.py using hand-calculated textbook cases."""
# TODO: simply supported beam, point load -> check both reactions
# TODO: full-span uniform load -> check M at midspan = wL^2/8
# TODO: cantilever with end load -> check fixed-end moment = -P*L

from mechanim.analysis import *

def test_load_in_middel_case1():
    RA, RB = simply_supported_reaction(F=20, a = 5, L = 10)
    assert RA == 10
    assert RB == 10

def test_load_in_middel_case2():
    RA,RB = simply_supported_reaction(F = 20, a = 2, L = 10)
    assert RA == 16
    assert RB == 4

def test_shear_before_load():
    V = simply_supported_shear(F = 20, a= 2,L = 10, x = 1)
    assert V == 16

def test_shear_after_load():
    V = simply_supported_shear(F=20, a=2, L=10, x=5)
    assert V == -4

def test_moment_before_load():
    M = simply_supported_moment(F = 20, a = 2, L = 10, x = 2)
    assert M == 32
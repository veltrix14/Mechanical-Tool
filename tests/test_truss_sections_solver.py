"""Tests for mechanim/truss/maths/sections.py."""

import pytest
from mechanim.truss.maths.sections import *
from mechanim.truss.model import TrussModel

# the joints solver, under a clearer name (its function is just called solve)
from mechanim.truss.maths.joints import solve_method_of_joints as joints_solve
from mechanim.truss.maths.common import support_reactions

# the Pratt truss from the joints solver tests
from test_truss_joints_solver import make_pratt


# Pratt cut through panel 2: members 1 (L1-L2), 4 (U1-U2), 11 (U1-L2)
CUT = [1, 4, 11]
LEFT = ["L0", "L1", "U1"]
RIGHT = ["U2", "U3", "L2", "L3", "L4"]


def make_roof():
    # roof truss with a sloped top chord: the cut members do not share a node
    truss = TrussModel()
    truss.add_node("A", 0, 0)
    truss.add_node("B", 3, 0)
    truss.add_node("C", 6, 0)
    truss.add_node("D", 9, 0)
    truss.add_node("E", 12, 0)
    truss.add_node("F", 3, 1.5)
    truss.add_node("G", 6, 3)
    truss.add_node("H", 9, 1.5)
    truss.add_member("A", "B")   # 0
    truss.add_member("B", "C")   # 1  bottom, cut
    truss.add_member("C", "D")   # 2
    truss.add_member("D", "E")   # 3
    truss.add_member("A", "F")   # 4
    truss.add_member("F", "G")   # 5  sloped top, cut
    truss.add_member("G", "H")   # 6
    truss.add_member("H", "E")   # 7
    truss.add_member("B", "F")   # 8
    truss.add_member("C", "G")   # 9
    truss.add_member("D", "H")   # 10
    truss.add_member("F", "C")   # 11 diagonal, cut
    truss.add_member("H", "C")   # 12
    truss.add_support("A", "pin")
    truss.add_support("E", "roller")
    truss.add_load("F", Fx=2000, Fy=-5000)
    truss.add_load("G", Fy=-10000)
    truss.add_load("H", Fy=-5000)
    return truss


# Checking the cut

def test_check_cut_valid():
    check_cut(make_pratt(), CUT, LEFT)   # no error

def test_check_cut_member_missing_raises():
    # member 1 is cut but not in the list (and only 2 members)
    with pytest.raises(ValueError):
        check_cut(make_pratt(), [4, 11], LEFT)

def test_check_cut_too_many_members_raises():
    with pytest.raises(ValueError):
        check_cut(make_pratt(), [1, 4, 11, 8], LEFT)

def test_check_cut_member_not_cut_raises():
    # member 8 (L1-U1) lies inside the left piece, member 1 is missing
    with pytest.raises(ValueError):
        check_cut(make_pratt(), [4, 11, 8], LEFT)


# Ritter point

def test_ritter_point_shared_start_node():
    # members 4 and 11 both start at U1
    assert ritter_point(make_pratt(), 4, 11) == pytest.approx((3, 3))

def test_ritter_point_order_does_not_matter():
    assert ritter_point(make_pratt(), 11, 4) == pytest.approx((3, 3))

def test_ritter_point_shared_end_node():
    # members 1 and 11 both end at L2
    assert ritter_point(make_pratt(), 1, 11) == pytest.approx((6, 0))

def test_ritter_point_parallel_is_none():
    # members 4 and 1 are both horizontal
    assert ritter_point(make_pratt(), 4, 1) is None

def test_ritter_point_members_do_not_touch():
    # sloped top chord F-G and bottom chord B-C: their lines cross at A (0, 0)
    assert ritter_point(make_roof(), 5, 1) == pytest.approx((0, 0))


# One member

def test_member_force_from_moment():
    truss = make_pratt()
    N = member_force_from_moment(truss, 1, (3, 3), LEFT, support_reactions(truss))
    assert N == pytest.approx(18000)

def test_member_force_from_force_sum():
    truss = make_pratt()
    N = member_force_from_force_sum(truss, 11, 4, LEFT, support_reactions(truss))
    assert N == pytest.approx(5656.854, abs=1e-3)


# Whole cut

def test_solve_pratt_left_piece():
    N = solve_method_of_sections(make_pratt(), CUT, LEFT)["member_forces"]
    assert N[1] == pytest.approx(18000)
    assert N[4] == pytest.approx(-18000)
    assert N[11] == pytest.approx(5656.854, abs=1e-3)

def test_solve_left_and_right_piece_give_the_same():
    left = solve_method_of_sections(make_pratt(), CUT, LEFT)["member_forces"]
    right = solve_method_of_sections(make_pratt(), CUT, RIGHT)["member_forces"]
    for member in CUT:
        assert left[member] == pytest.approx(right[member])

def test_solve_steps():
    steps = solve_method_of_sections(make_pratt(), CUT, LEFT)["steps"]
    assert [step["member"] for step in steps] == [1, 4, 11]
    assert steps[0]["ritter_point"] == pytest.approx((3, 3))
    assert steps[0]["equation"] == "moment"
    assert steps[2]["ritter_point"] is None
    assert steps[2]["equation"] == "force sum"

def test_solve_wrong_cut_raises():
    with pytest.raises(ValueError):
        solve_method_of_sections(make_pratt(), [1, 4], LEFT)


# Same result as the joints solver

@pytest.mark.parametrize("make_truss, cut, piece", [
    (make_pratt, CUT, LEFT),
    (make_pratt, CUT, RIGHT),
    (make_roof, [1, 5, 11], ["A", "B", "F"]),
    (make_roof, [1, 5, 11], ["C", "D", "E", "G", "H"]),
])
def test_same_as_joints_solver(make_truss, cut, piece):
    sections = solve_method_of_sections(make_truss(), cut, piece)["member_forces"]
    joints = joints_solve(make_truss())["member_forces"]
    for member in cut:
        assert sections[member] == pytest.approx(joints[member], abs=1e-6)

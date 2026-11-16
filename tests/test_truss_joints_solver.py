"""Tests for mechanim/truss_joints_solver.py."""

import numpy as np
import pytest
from mechanim.truss_joints_solver import *
from mechanim.truss_model import TrussModel


# Helper trusses

def make_triangle(support_B="roller"):
    # A(0,0), B(4,0), C(4,3); members 0: A-B, 1: B-C, 2: A-C; load 12 N down at C
    truss = TrussModel()
    truss.add_node("A", 0, 0)
    truss.add_node("B", 4, 0)
    truss.add_node("C", 4, 3)
    truss.add_member("A", "B")
    truss.add_member("B", "C")
    truss.add_member("A", "C")
    truss.add_support("A", "pin")
    truss.add_support("B", support_B)
    truss.add_load("C", Fy=-12)
    return truss

def make_warren():
    # 5 nodes, 7 members, a sloped load at D and a load at B
    truss = TrussModel()
    truss.add_node("A", 0, 0)
    truss.add_node("B", 3, 0)
    truss.add_node("C", 6, 0)
    truss.add_node("D", 1.5, 2)
    truss.add_node("E", 4.5, 2)
    truss.add_member("A", "B")
    truss.add_member("B", "C")
    truss.add_member("A", "D")
    truss.add_member("D", "B")
    truss.add_member("B", "E")
    truss.add_member("E", "C")
    truss.add_member("D", "E")
    truss.add_support("A", "pin")
    truss.add_support("C", "roller")
    truss.add_load("D", Fx=3, Fy=-10)
    truss.add_load("B", Fy=-6)
    return truss

def make_pratt():
    # 8 nodes, 13 members, nodes added in mixed order
    truss = TrussModel()
    truss.add_node("U2", 6, 3)
    truss.add_node("L0", 0, 0)
    truss.add_node("U1", 3, 3)
    truss.add_node("L4", 12, 0)
    truss.add_node("L2", 6, 0)
    truss.add_node("U3", 9, 3)
    truss.add_node("L1", 3, 0)
    truss.add_node("L3", 9, 0)
    for start, end in [("L0", "L1"), ("L1", "L2"), ("L2", "L3"), ("L3", "L4"),
                       ("U1", "U2"), ("U2", "U3"), ("L0", "U1"), ("U3", "L4"),
                       ("L1", "U1"), ("L2", "U2"), ("L3", "U3"), ("U1", "L2"),
                       ("L2", "U3")]:
        truss.add_member(start, end)
    truss.add_support("L0", "pin")
    truss.add_support("L4", "roller")
    truss.add_load("L1", Fy=-10000)
    truss.add_load("L2", Fy=-15000)
    truss.add_load("U3", Fx=4000)
    return truss


# Statically determinate check

def test_determinate_pin_and_roller():
    assert check_statically_determinate(make_triangle()) == True

def test_not_determinate_two_pins():
    # 3 + 4 = 7, but 2 * 3 = 6
    assert check_statically_determinate(make_triangle(support_B="pin")) == False

def test_not_determinate_member_missing():
    truss = make_triangle()
    truss.members.pop()   # remove member A-C
    assert check_statically_determinate(truss) == False


# Support reactions

def test_reactions_triangle():
    reactions = support_reactions(make_triangle())
    assert reactions["A"]["Rx"] == pytest.approx(0)
    assert reactions["A"]["Ry"] == pytest.approx(0)
    assert reactions["B"]["Rx"] == pytest.approx(0)
    assert reactions["B"]["Ry"] == pytest.approx(12)

def test_reactions_with_horizontal_load():
    # extra 5 N to the right at C: the pin takes it, and the truss wants to tip
    truss = make_triangle()
    truss.loads["C"]["Fx"] = 5
    reactions = support_reactions(truss)
    assert reactions["A"]["Rx"] == pytest.approx(-5)
    assert reactions["A"]["Ry"] == pytest.approx(-3.75)
    assert reactions["B"]["Ry"] == pytest.approx(15.75)

def test_reactions_two_pins_raises():
    with pytest.raises(ValueError):
        support_reactions(make_triangle(support_B="pin"))

def test_reactions_roller_above_pin_raises():
    truss = TrussModel()
    truss.add_node("A", 0, 0)
    truss.add_node("B", 0, 4)   # right above A
    truss.add_support("A", "pin")
    truss.add_support("B", "roller")
    with pytest.raises(ValueError):
        support_reactions(truss)


# Members at a node

def test_members_attached_to_a_node():
    truss = make_triangle()
    assert members_attached_to_a_node(truss, "A") == [0, 2]
    assert members_attached_to_a_node(truss, "B") == [0, 1]
    assert members_attached_to_a_node(truss, "C") == [1, 2]

def test_members_attached_unknown_node_raises():
    with pytest.raises(ValueError):
        members_attached_to_a_node(make_triangle(), "X")


# Direction seen from a node

def test_direction_from_start_node():
    assert direction_member_node(make_triangle(), 2, "A") == pytest.approx((0.8, 0.6))

def test_direction_from_end_node_is_reversed():
    assert direction_member_node(make_triangle(), 2, "C") == pytest.approx((-0.8, -0.6))

def test_direction_node_not_on_member_raises():
    # member 1 is B-C, A is not on it
    with pytest.raises(ValueError):
        direction_member_node(make_triangle(), 1, "A")


# One joint

def test_solve_joint_two_unknowns():
    truss = make_triangle()
    new_N = solve_joint(truss, "A", {}, support_reactions(truss))
    assert new_N[0] == pytest.approx(0)
    assert new_N[2] == pytest.approx(0)

def test_solve_joint_one_unknown():
    # joint A already solved, so only B-C is unknown at B
    truss = make_triangle()
    new_N = solve_joint(truss, "B", {0: 0, 2: 0}, support_reactions(truss))
    assert new_N == {1: pytest.approx(-12)}

def test_solve_joint_no_unknowns_raises():
    truss = make_triangle()
    with pytest.raises(ValueError):
        solve_joint(truss, "C", {0: 0, 1: -12, 2: 0}, support_reactions(truss))


# Next joint

def test_find_next_joint_start():
    assert find_next_joint(make_triangle(), {}) == "A"

def test_find_next_joint_after_A():
    assert find_next_joint(make_triangle(), {0: 0, 2: 0}) == "B"

def test_find_next_joint_all_known():
    assert find_next_joint(make_triangle(), {0: 0, 1: -12, 2: 0}) is None


# Whole solve

def test_solve_triangle():
    result = solve(make_triangle())
    assert result["N"] == pytest.approx([0, -12, 0])

def test_solve_triangle_steps():
    steps = solve(make_triangle())["steps"]
    assert [step["node"] for step in steps] == ["A", "B"]
    assert steps[1]["found"] == {1: pytest.approx(-12)}

def test_solve_not_determinate_raises():
    with pytest.raises(ValueError):
        solve(make_triangle(support_B="pin"))


# Bigger trusses (expected values checked against the old stiffness solver)

def test_solve_warren():
    result = solve(make_warren())
    assert result["N"] == pytest.approx([10.125, 4.875, -11.875, -0.625, 8.125, -8.125, -9.75])
    assert result["reactions"]["A"]["Rx"] == pytest.approx(-3)
    assert result["reactions"]["A"]["Ry"] == pytest.approx(9.5)
    assert result["reactions"]["C"]["Ry"] == pytest.approx(6.5)

def test_solve_pratt():
    result = solve(make_pratt())
    expected_N = [18000, 18000, 11000, 11000, -18000, -18000, -19798.9899,
                  -15556.3492, 10000, 0, 0, 5656.8542, 15556.3492]
    assert result["N"] == pytest.approx(expected_N, abs=1e-3)
    assert result["reactions"]["L0"]["Rx"] == pytest.approx(-4000)
    assert result["reactions"]["L0"]["Ry"] == pytest.approx(14000)
    assert result["reactions"]["L4"]["Ry"] == pytest.approx(11000)

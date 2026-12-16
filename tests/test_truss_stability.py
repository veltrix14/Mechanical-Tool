"""Tests for mechanim/truss/maths/stability.py and forces.py, with a square panel of 0, 1 or 2 diagonals."""

import numpy as np
import pytest
from mechanim.truss.model import TrussModel
from mechanim.truss.maths.stability import *
from mechanim.truss.maths.forces import *
from mechanim.truss.maths.joints import solve_method_of_joints

# the Pratt bridge (statically determinate) from the joints solver tests
from test_truss_joints_solver import make_pratt, make_triangle, make_warren, make_corner
from test_truss_sections_solver import make_roof
from mechanim.truss.maths.common import support_reactions


# ---- two checks of the physics, used by the tests below ----

def residuals(model, unknown_values):
    """Return what is left of each joint equation for given member forces and reactions.

    All zero means: every node is in equilibrium.

    Args:
        model: the truss.
        unknown_values: one value per column of equilibrium_matrix.

    Returns:
        {node name: (sum F_x, sum F_y)}.
    """
    A, _ = equilibrium_matrix(model)
    rest = A @ np.asarray(unknown_values, dtype=float) + load_vector(model)
    return {name: (rest[2 * i], rest[2 * i + 1]) for i, name in enumerate(model.nodes)}


def cut_gap(model, values, cut):
    """Return how far the two faces of a cut member open.

    The nodes move apart along the member (node_displacements with the member
    cut) more than the member itself gets longer: that is the gap. For the
    force method: gap = -(delta10 + X * delta11), zero for the real X.

    Args:
        model: the truss.
        values: one value per column of equilibrium_matrix, the cut member's X included.
        cut: index of the cut member.

    Returns:
        The gap (> 0: the faces move apart, < 0: they would overlap).
    """
    A, _ = equilibrium_matrix(model)
    moves = node_displacements(model, values, cut)
    u = np.array([value for name in model.nodes for value in moves[name]])
    apart = -A[:, cut] @ u
    return float(apart - values[cut] * model.member_length(cut) / model.member_stiffness(cut))


def square_panel(diagonals):
    """Return a 3 m square panel: pin at A, roller at B, 10 kN to the right at D.

    Args:
        diagonals: 0 (only the 4 sides, a mechanism), 1 (A-C, determinate) or
            2 (A-C and B-D, indeterminate).

    Returns:
        The TrussModel; members 0-3 are the sides A-B, B-C, C-D, D-A, then the
        diagonals A-C and B-D.
    """
    model = TrussModel()
    for name, x, y in [("A", 0, 0), ("B", 3, 0), ("C", 3, 3), ("D", 0, 3)]:
        model.add_node(name, x, y)
    sides = [("A", "B"), ("B", "C"), ("C", "D"), ("D", "A")]
    for start, end in sides + [("A", "C"), ("B", "D")][:diagonals]:
        model.add_member(start, end)
    model.add_support("A", "pin")
    model.add_support("B", "roller")
    model.add_load("D", Fx=10)
    return model


# What kind of truss it is

def test_square_without_diagonal_is_a_mechanism():
    result = classify(square_panel(0))
    assert (result["equations"], result["unknowns"]) == (8, 7)
    assert result["mechanisms"] == 1 and result["kind"] == "mechanism"

def test_square_with_one_diagonal_is_determinate():
    assert classify(square_panel(1))["kind"] == "determinate"

def test_square_with_two_diagonals_is_indeterminate():
    result = classify(square_panel(2))
    assert result["self_stress_states"] == 1 and result["kind"] == "indeterminate"

def test_pratt_bridge_is_determinate():
    assert classify(make_pratt())["kind"] == "determinate"


# The equilibrium matrix gives the same forces as the method of joints

def test_matrix_solution_matches_method_of_joints():
    model = make_pratt()
    A, unknowns = equilibrium_matrix(model)
    solution = np.linalg.solve(A, -load_vector(model))
    joints = solve_method_of_joints(model)["member_forces"]
    for index, N in joints.items():
        assert solution[index] == pytest.approx(N, abs=1e-6)


# Self-balancing forces

def test_self_stress_of_the_square():
    # both diagonals in tension, all four sides in compression, no reactions
    state = self_stress_states(square_panel(2))[0]
    state = state / state[5]
    assert state[:4] == pytest.approx([-1 / np.sqrt(2)] * 4)
    assert state[4:6] == pytest.approx([1, 1])
    assert state[6:] == pytest.approx([0, 0, 0], abs=1e-12)

def test_any_amount_of_self_stress_keeps_equilibrium():
    model = square_panel(2)
    A, _ = equilibrium_matrix(model)
    one_solution = np.linalg.lstsq(A, -load_vector(model), rcond=None)[0]
    state = self_stress_states(model)[0]
    for amount in [-10, 0, 3.7]:
        for sums in residuals(model, one_solution + amount * state).values():
            assert sums == pytest.approx((0, 0), abs=1e-9)


# The motion of a mechanism

def triangle(members, pin_b=False, Fx=10, Fy=0):
    """Return the triangle A(0,0), B(1,0), C(0.5,0.5) with the given members, pin at A, load at C."""
    model = TrussModel()
    for name, x, y in [("A", 0, 0), ("B", 1, 0), ("C", 0.5, 0.5)]:
        model.add_node(name, x, y)
    for start, end in members:
        model.add_member(start, end)
    model.add_support("A", "pin")
    model.add_support("B", "pin" if pin_b else "roller")
    model.add_load("C", Fx=Fx, Fy=Fy)
    return model

def lengths(model, points):
    return [np.hypot(points[m["end"]][0] - points[m["start"]][0], points[m["end"]][1] - points[m["start"]][1])
            for m in model.members]

def test_members_keep_their_length_while_it_moves():
    model = square_panel(0)
    motion = move_mechanism(model)
    assert motion["kind"] == "mechanism" and len(motion["positions"]) > 10
    start = lengths(model, motion["positions"][0])
    for points in motion["positions"]:
        assert lengths(model, points) == pytest.approx(start, abs=1e-9)

def test_supports_hold_while_it_moves():
    # the pin stays, the roller stays on its ground (y = 0)
    for points in move_mechanism(square_panel(0))["positions"]:
        assert points["A"] == pytest.approx((0, 0), abs=1e-9)
        assert points["B"][1] == pytest.approx(0, abs=1e-9)

def test_the_load_decides_the_direction():
    # 10 kN to the right at D: the top moves right
    motion = move_mechanism(square_panel(0))
    assert motion["load_drives"]
    assert motion["positions"][-1]["D"][0] > 0

def test_a_load_that_does_not_drive_it_still_shows_the_motion():
    model = square_panel(0)
    model.loads["D"] = {"Fx": 0, "Fy": -10}
    motion = move_mechanism(model)
    assert not motion["load_drives"] and motion["kind"] == "mechanism"

def test_triangle_without_bottom_member_rolls_and_drops():
    motion = move_mechanism(triangle([("A", "C"), ("C", "B")]))
    last = motion["positions"][-1]
    assert motion["degrees_of_freedom"] == 1
    assert last["B"][0] > 1 and last["C"][1] < 0.5

def test_it_stops_at_the_ground():
    motion = move_mechanism(square_panel(0), distance=10)
    assert motion["stopped_because"] == "ground"
    assert min(points["D"][1] for points in motion["positions"]) >= -1e-9

def test_determinate_and_indeterminate_trusses_do_not_move():
    full = [("A", "C"), ("C", "B"), ("A", "B")]
    assert move_mechanism(triangle(full))["kind"] == "rigid"
    assert move_mechanism(triangle(full, pin_b=True))["kind"] == "rigid"

def test_mechanism_modes_of_a_rigid_triangle_are_none():
    assert mechanism_modes(triangle([("A", "C"), ("C", "B"), ("A", "B")])) == []

def test_mechanism_modes_of_a_square_without_diagonal_sway_the_top():
    # one degree of freedom left: C and D move sideways together, A and B stay
    modes = mechanism_modes(square_panel(0))
    assert len(modes) == 1
    mode = modes[0]
    assert mode["A"] == pytest.approx((0, 0), abs=1e-9)
    assert mode["B"] == pytest.approx((0, 0), abs=1e-9)
    assert abs(mode["C"][0]) == pytest.approx(1) and mode["C"] == pytest.approx(mode["D"], abs=1e-9)

def test_joints_in_one_line_move_only_infinitely_little():
    model = TrussModel()
    for name, x in [("A", 0), ("B", 1), ("C", 2)]:
        model.add_node(name, x, 0)
    model.add_member("A", "B")
    model.add_member("B", "C")
    model.add_support("A", "pin")
    model.add_support("C", "pin")
    model.add_load("B", Fy=-10)
    motion = move_mechanism(model)
    assert motion["kind"] == "infinitesimal" and len(motion["positions"]) == 1
    dx, dy = motion["start_direction"]["B"]
    assert (dx, abs(dy)) == pytest.approx((0, 1), abs=1e-9)

# The real forces of an indeterminate truss (force method)

def test_force_method_square_diagonals_share_the_load():
    # hand calculation: X = N_BD = -P/sqrt(2), sides +-P/2
    result = force_method(square_panel(2))
    assert result["redundant"] == 5
    N = result["N0"] + result["X"] * result["N1"]
    s = 10 / np.sqrt(2)
    assert N[:6] == pytest.approx([5, -5, -5, 5, s, -s])
    assert residuals(square_panel(2), N)["D"] == pytest.approx((0, 0), abs=1e-9)

def test_stiffer_diagonal_takes_more():
    model = square_panel(2)
    model.members[5]["EA"] = 2.0
    assert abs(force_method(model)["X"]) > 10 / np.sqrt(2)

def test_the_gap_closes_at_the_real_X():
    model = square_panel(2)
    result = force_method(model)
    for X in [0.0, 3.0]:
        values = result["N0"] + X * result["N1"]
        assert cut_gap(model, values, 5) == pytest.approx(-(result["delta10"] + X * result["delta11"]))
    real = result["N0"] + result["X"] * result["N1"]
    assert cut_gap(model, real, 5) == pytest.approx(0, abs=1e-9)

def test_member_between_two_pins_carries_nothing():
    # A-B cannot get longer: both ends are pins
    result = force_method(triangle([("A", "C"), ("C", "B"), ("A", "B")], pin_b=True))
    assert result["redundant"] == 2 and result["X"] == pytest.approx(0, abs=1e-9)

def test_force_method_needs_degree_one():
    with pytest.raises(ValueError):
        force_method(square_panel(1))

def test_supports_hold_and_members_fit_their_stretch():
    model = square_panel(2)
    result = force_method(model)
    real = result["N0"] + result["X"] * result["N1"]
    moves = node_displacements(model, real)
    assert moves["A"] == pytest.approx((0, 0), abs=1e-12)
    assert moves["B"][1] == pytest.approx(0, abs=1e-12)
    # side A-B (3 m, EA 1) gets longer by N L / EA
    assert moves["B"][0] - moves["A"][0] == pytest.approx(real[0] * 3)

def test_EA_must_be_positive():
    model = square_panel(1)
    with pytest.raises(ValueError):
        model.add_member("B", "D", EA=0)
    model.add_member("B", "D", EA=5)
    assert model.member_stiffness(5) == 5 and model.member_stiffness(0) == 1


# The forces of any truss that can carry its load, and taking a member away

def test_member_forces_of_a_determinate_truss_match_the_joints_solver():
    model = triangle([("A", "C"), ("C", "B"), ("A", "B")])
    expected = solve_method_of_joints(model)["member_forces"]
    assert member_forces(model)[:3] == pytest.approx([expected[0], expected[1], expected[2]])

def test_member_forces_with_other_loads():
    # 10 kN down at C instead of the model's load: both diagonals push, A-B pulls
    model = triangle([("A", "C"), ("C", "B"), ("A", "B")])
    N = member_forces(model, {"C": (0, -10)})
    assert N[:3] == pytest.approx([-10 / np.sqrt(2), -10 / np.sqrt(2), 5])

def test_member_forces_of_an_indeterminate_truss_use_the_force_method():
    s = 10 / np.sqrt(2)
    assert member_forces(square_panel(2))[:6] == pytest.approx([5, -5, -5, 5, s, -s])

def test_member_forces_refuse_a_mechanism():
    with pytest.raises(ValueError):
        member_forces(square_panel(0))

def test_without_a_diagonal_the_square_becomes_a_mechanism():
    reduced = without_member(square_panel(1), 4)
    assert len(reduced.members) == 4 and classify(reduced)["kind"] == "mechanism"
    # the model itself is not changed
    assert len(square_panel(1).members) == 5

def test_without_one_diagonal_the_braced_square_is_determinate():
    reduced = without_member(square_panel(2), 5)
    assert classify(reduced)["kind"] == "determinate"


# The two ways to the support reactions agree: by hand (support_reactions, for the
# equations on screen) and all joint equations at once (member_forces)

def reactions_from_member_forces(model):
    """Return member_forces' reactions as {node name: (Rx, Ry)}."""
    A, unknowns = equilibrium_matrix(model)
    values = member_forces(model)
    names = list(model.nodes)
    reactions = {name: np.zeros(2) for name in model.supports}
    for column, (what, *about) in enumerate(unknowns):
        if what == "reaction":
            row = 2 * names.index(about[0])
            reactions[about[0]] += values[column] * A[row:row + 2, column]
    return reactions

def sloped_roller_triangle():
    # a roller on a 30 degree slope and a sloped load: every reaction has x and y parts
    model = triangle([("A", "C"), ("C", "B"), ("A", "B")], Fx=4, Fy=-10)
    model.supports["B"]["angle"] = 30
    return model

@pytest.mark.parametrize("make", [make_triangle, make_warren, make_pratt, make_corner, make_roof,
                                  sloped_roller_triangle])
def test_both_ways_give_the_same_reactions(make):
    model = make()
    by_hand = support_reactions(model)
    at_once = reactions_from_member_forces(model)
    for name, reaction in by_hand.items():
        assert (reaction["Rx"], reaction["Ry"]) == pytest.approx(tuple(at_once[name]), abs=1e-9)



# A motion you prescribe: the others follow, every member keeps its length

def member_lengths(model, points):
    return [np.hypot(*np.subtract(points[m["end"]], points[m["start"]])) for m in model.members]

def test_prescribed_node_motion_keeps_every_member_length():
    model = triangle([("A", "C"), ("C", "B")])                 # no A-B: it can move
    path = prescribed_motion(model, [("C", (0, 1), -0.1)])     # C 0.1 down
    end = path[-1]
    assert end["C"][1] == pytest.approx(0.4)
    assert end["A"] == pytest.approx((0, 0)) and end["B"][1] == pytest.approx(0)   # pin stays, roller on the ground
    assert end["B"][0] > 1                                     # the roller rolled out by itself
    assert member_lengths(model, end) == pytest.approx(member_lengths(model, path[0]))

def test_prescribed_roll_of_the_roller_lowers_the_top():
    model = triangle([("A", "C"), ("C", "B")])
    end = prescribed_motion(model, [("B", (1, 0), 0.1)])[-1]   # B rolls 0.1 to the right
    assert end["B"] == pytest.approx((1.1, 0))
    assert end["C"][1] < 0.5
    assert member_lengths(model, end) == pytest.approx(member_lengths(triangle([("A", "C"), ("C", "B")]),
                                                                       {n: (p["x"], p["y"]) for n, p in model.nodes.items()}))

def test_a_rigid_truss_cannot_be_moved():
    with pytest.raises(ValueError, match="cannot move"):
        prescribed_motion(triangle([("A", "C"), ("C", "B"), ("A", "B")]), [("C", (0, 1), -0.1)])

def test_prescribing_more_than_it_can_do_is_refused():
    # one degree of freedom: C cannot go both 0.1 down and 0.1 left as it likes
    with pytest.raises(ValueError, match="cannot move that way"):
        prescribed_motion(triangle([("A", "C"), ("C", "B")]), [("C", (0, 1), -0.1), ("C", (1, 0), -0.1)])

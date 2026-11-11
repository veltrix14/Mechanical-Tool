"""Tests for mechanim/truss_solver.py."""

import numpy as np
import pytest
from mechanim.truss_solver import *
from mechanim.truss_model import TrussModel

# Helper function that builds a triangle (nodes only are needed for the DOFs)
def make_triangle():
    truss = TrussModel()
    truss.add_node(name="A", x=0, y=0)
    truss.add_node(name="B", x=4, y=0)
    truss.add_node(name="C", x=4, y=3)
    return truss

# DOF numbering

def test_number_of_dofs_triangle():
    triangle = make_triangle()
    assert number_of_dofs(triangle) == 6

def test_number_of_dofs_empty_model():
    assert number_of_dofs(TrussModel()) == 0

def test_node_dof_indices_first_node():
    triangle = make_triangle()
    assert node_dof_indices(triangle, "A") == (0, 1)

def test_node_dof_indices_second_node():
    triangle = make_triangle()
    assert node_dof_indices(triangle, "B") == (2, 3)

def test_node_dof_indices_third_node():
    triangle = make_triangle()
    assert node_dof_indices(triangle, "C") == (4, 5)

def test_node_dof_indices_follow_order_added_not_name():
    # the order the nodes were added decides the numbers, not the alphabet
    truss = TrussModel()
    truss.add_node("C", 4, 3)
    truss.add_node("A", 0, 0)
    assert node_dof_indices(truss, "C") == (0, 1)
    assert node_dof_indices(truss, "A") == (2, 3)

def test_node_dof_indices_similar_names():
    # "A" must not be mixed up with "A1", which contains the letter A
    truss = TrussModel()
    truss.add_node("A", 0, 0)
    truss.add_node("A1", 4, 0)
    assert node_dof_indices(truss, "A") == (0, 1)
    assert node_dof_indices(truss, "A1") == (2, 3)

def test_node_dof_indices_unknown_node_raises():
    triangle = make_triangle()
    with pytest.raises(ValueError):
        node_dof_indices(triangle, "D")

# Member stiffness (E = 1 and A = 1, so EA/L = 1/L)

def make_bars():
    truss = TrussModel()
    truss.add_node("A", 0, 0)
    truss.add_node("B", 4, 0)
    truss.add_node("C", 4, 3)
    truss.add_member("A", "B", E=1, A=1)   # index 0, horizontal, L = 4
    truss.add_member("B", "C", E=1, A=1)   # index 1, vertical, L = 3
    truss.add_member("A", "C", E=1, A=1)   # index 2, diagonal, L = 5
    return truss

def test_member_stiffness_horizontal():
    k = member_stiffness(make_bars(), 0)
    expected = 1/4 * np.array([[ 1, 0, -1, 0],
                               [ 0, 0,  0, 0],
                               [-1, 0,  1, 0],
                               [ 0, 0,  0, 0]])
    assert np.allclose(k, expected)

def test_member_stiffness_vertical():
    k = member_stiffness(make_bars(), 1)
    expected = 1/3 * np.array([[0,  0, 0,  0],
                               [0,  1, 0, -1],
                               [0,  0, 0,  0],
                               [0, -1, 0,  1]])
    assert np.allclose(k, expected)

def test_member_stiffness_diagonal():
    # c = 0.8, s = 0.6, L = 5
    k = member_stiffness(make_bars(), 2)
    c2, cs, s2 = 0.64, 0.48, 0.36
    expected = 1/5 * np.array([[ c2,  cs, -c2, -cs],
                               [ cs,  s2, -cs, -s2],
                               [-c2, -cs,  c2,  cs],
                               [-cs, -s2,  cs,  s2]])
    assert np.allclose(k, expected)

def test_member_stiffness_uses_E_and_A():
    # doubling E doubles the stiffness
    truss = TrussModel()
    truss.add_node("A", 0, 0)
    truss.add_node("B", 4, 0)
    truss.add_member("A", "B", E=2, A=1)
    assert member_stiffness(truss, 0)[0, 0] == pytest.approx(2/4)

def test_member_stiffness_shape():
    assert member_stiffness(make_bars(), 2).shape == (4, 4)

def test_member_stiffness_symmetric():
    k = member_stiffness(make_bars(), 2)
    assert np.allclose(k, k.T)

def test_member_stiffness_rows_sum_to_zero():
    # moving the whole bar without stretching it gives no force
    k = member_stiffness(make_bars(), 2)
    assert np.allclose(k.sum(axis=1), 0)

# Assembly of the global stiffness matrix K (E = 1 and A = 1)

def test_assemble_stiffness_shape():
    # 3 nodes -> 6 DOFs -> K is 6 x 6
    assert assemble_stiffness(make_bars()).shape == (6, 6)

def test_assemble_stiffness_triangle():
    # bars A-B (L = 4), B-C (L = 3) and A-C (L = 5, c = 0.8, s = 0.6)
    K = assemble_stiffness(make_bars())
    expected = np.array([
        [ 1/4 + 0.128,  0.096, -1/4,  0,    -0.128, -0.096       ],
        [ 0.096,        0.072,  0,    0,    -0.096, -0.072       ],
        [-1/4,          0,      1/4,  0,     0,      0           ],
        [ 0,            0,      0,    1/3,   0,     -1/3         ],
        [-0.128,       -0.096,  0,    0,     0.128,  0.096       ],
        [-0.096,       -0.072,  0,   -1/3,   0.096,  1/3 + 0.072 ],
    ])
    assert np.allclose(K, expected)

def test_assemble_stiffness_shared_node_adds_up():
    # A x is resisted by A-B (1/4) and by A-C (0.128) together
    K = assemble_stiffness(make_bars())
    assert K[0, 0] == pytest.approx(1/4 + 0.128)

def test_assemble_stiffness_unconnected_dofs_are_zero():
    # B x and C x: the only bar between B and C is vertical
    K = assemble_stiffness(make_bars())
    assert K[2, 4] == pytest.approx(0)

def test_assemble_stiffness_symmetric():
    K = assemble_stiffness(make_bars())
    assert np.allclose(K, K.T)

def test_assemble_stiffness_rows_sum_to_zero():
    # moving the whole truss without stretching any bar gives no force
    K = assemble_stiffness(make_bars())
    assert np.allclose(K.sum(axis=1), 0)

def test_assemble_stiffness_single_bar_equals_member_stiffness():
    # with only two nodes the DOFs are [0, 1, 2, 3], so K must be exactly k
    truss = TrussModel()
    truss.add_node("A", 0, 0)
    truss.add_node("C", 4, 3)
    truss.add_member("A", "C", E=1, A=1)
    assert np.allclose(assemble_stiffness(truss), member_stiffness(truss, 0))

def test_assemble_stiffness_no_members_is_zero():
    # nodes without any bar have no stiffness
    triangle = make_triangle()
    assert np.allclose(assemble_stiffness(triangle), 0)

# Supported triangle: pin at A, roller at B (E = 1 and A = 1)

def make_supported():
    truss = make_bars()
    truss.add_support("A", "pin")
    truss.add_support("B", "roller")
    return truss

# Load vector F

def test_assemble_load_no_loads_is_zero():
    F = assemble_load(make_triangle())
    assert F.shape == (6,)
    assert np.allclose(F, 0)

def test_assemble_load_vertical_load():
    truss = make_triangle()
    truss.add_load("C", Fy=-10000)
    assert np.allclose(assemble_load(truss), [0, 0, 0, 0, 0, -10000])

def test_assemble_load_slanted_load():
    # Fx goes to the x DOF, Fy to the y DOF of the same node
    truss = make_triangle()
    truss.add_load("C", Fx=5000, Fy=-10000)
    assert np.allclose(assemble_load(truss), [0, 0, 0, 0, 5000, -10000])

def test_assemble_load_two_nodes():
    truss = make_triangle()
    truss.add_load("B", Fx=3000)
    truss.add_load("C", Fy=-10000)
    assert np.allclose(assemble_load(truss), [0, 0, 3000, 0, 0, -10000])

# Free DOFs

def test_free_dofs_pin_and_roller():
    # A blocked, B y blocked, B x free, C free
    assert free_dofs(make_supported()) == [2, 4, 5]

def test_free_dofs_two_pins():
    truss = make_triangle()
    truss.add_support("A", "pin")
    truss.add_support("B", "pin")
    assert free_dofs(truss) == [4, 5]

def test_free_dofs_no_supports():
    assert free_dofs(make_triangle()) == [0, 1, 2, 3, 4, 5]

def test_free_dofs_supports_not_on_first_nodes():
    truss = make_triangle()
    truss.add_support("B", "roller")
    truss.add_support("C", "pin")
    assert free_dofs(truss) == [0, 1, 2]

# Displacements

def test_solve_displacement_vertical_load():
    # B-C shortens by 12 * 3 = 36, A-C keeps its length -> C moves 27 right
    truss = make_supported()
    truss.add_load("C", Fy=-12)
    assert np.allclose(solve_displacement(truss), [0, 0, 0, 0, 27, -36])

def test_solve_displacement_horizontal_load():
    # B-C shortens by 6 * 3 = 18, A-C lengthens by 10 * 5 = 50
    truss = make_supported()
    truss.add_load("C", Fx=8)
    assert np.allclose(solve_displacement(truss), [0, 0, 0, 0, 76, -18])

def test_solve_displacement_no_load_is_zero():
    assert np.allclose(solve_displacement(make_supported()), 0)

def test_solve_displacement_blocked_dofs_stay_zero():
    truss = make_supported()
    truss.add_load("C", Fx=8, Fy=-12)
    u = solve_displacement(truss)
    assert u[0] == 0 and u[1] == 0 and u[3] == 0

def test_solve_displacement_is_linear():
    # double the load -> double the displacement (used for the load ramp)
    single = make_supported()
    single.add_load("C", Fy=-12)
    double = make_supported()
    double.add_load("C", Fy=-24)
    assert np.allclose(solve_displacement(double), 2 * solve_displacement(single))

def test_solve_displacement_unstable_raises():
    # without supports the truss can move as a whole
    truss = make_bars()
    truss.add_load("C", Fy=-12)
    with pytest.raises(np.linalg.LinAlgError):
        solve_displacement(truss)

# Member forces (order A-B, B-C, A-C)

def test_member_forces_vertical_load():
    # only B-C carries the load, in compression
    truss = make_supported()
    truss.add_load("C", Fy=-12)
    N = member_forces(truss, solve_displacement(truss))
    assert np.allclose(N, [0, -12, 0])

def test_member_forces_horizontal_load():
    # A-C in tension, B-C in compression
    truss = make_supported()
    truss.add_load("C", Fx=8)
    N = member_forces(truss, solve_displacement(truss))
    assert np.allclose(N, [0, -6, 10])

def test_member_forces_one_value_per_member():
    truss = make_supported()
    truss.add_load("C", Fy=-12)
    assert member_forces(truss, solve_displacement(truss)).shape == (3,)

def test_member_forces_independent_of_member_direction():
    # A-C added as C-A gives the same force
    truss = TrussModel()
    truss.add_node("A", 0, 0)
    truss.add_node("B", 4, 0)
    truss.add_node("C", 4, 3)
    truss.add_member("A", "B", E=1, A=1)
    truss.add_member("B", "C", E=1, A=1)
    truss.add_member("C", "A", E=1, A=1)
    truss.add_support("A", "pin")
    truss.add_support("B", "roller")
    truss.add_load("C", Fx=8)
    N = member_forces(truss, solve_displacement(truss))
    assert np.allclose(N, [0, -6, 10])

# Reactions

def test_reactions_vertical_load():
    truss = make_supported()
    truss.add_load("C", Fy=-12)
    R = reactions(truss, solve_displacement(truss))
    assert R["A"]["Rx"] == pytest.approx(0, abs=1e-9)
    assert R["A"]["Ry"] == pytest.approx(0, abs=1e-9)
    assert R["B"]["Rx"] == pytest.approx(0, abs=1e-9)
    assert R["B"]["Ry"] == pytest.approx(12)

def test_reactions_horizontal_load():
    # A holds the 8 back; B pushes up and A pulls down (moment 8 * 3 = 6 * 4)
    truss = make_supported()
    truss.add_load("C", Fx=8)
    R = reactions(truss, solve_displacement(truss))
    assert R["A"]["Rx"] == pytest.approx(-8)
    assert R["A"]["Ry"] == pytest.approx(-6)
    assert R["B"]["Rx"] == pytest.approx(0, abs=1e-9)
    assert R["B"]["Ry"] == pytest.approx(6)

def test_reactions_only_supported_nodes():
    truss = make_supported()
    truss.add_load("C", Fy=-12)
    R = reactions(truss, solve_displacement(truss))
    assert list(R) == ["A", "B"]

def test_reactions_in_equilibrium_with_loads():
    # sum of reactions + loads = 0 in x and in y
    truss = make_supported()
    truss.add_load("C", Fx=8, Fy=-12)
    R = reactions(truss, solve_displacement(truss))
    sum_x = sum(r["Rx"] for r in R.values()) + 8
    sum_y = sum(r["Ry"] for r in R.values()) - 12
    assert sum_x == pytest.approx(0, abs=1e-9)
    assert sum_y == pytest.approx(0, abs=1e-9)

def test_reactions_load_on_supported_node():
    # a load straight onto the roller goes directly into the ground
    truss = make_supported()
    truss.add_load("B", Fy=-5)
    R = reactions(truss, solve_displacement(truss))
    assert R["B"]["Ry"] == pytest.approx(5)
    assert R["A"]["Ry"] == pytest.approx(0, abs=1e-9)

# solve: everything in one go

def test_solve_returns_all_results():
    truss = make_supported()
    truss.add_load("C", Fx=8)
    result = solve(truss)
    assert np.allclose(result["u"], [0, 0, 0, 0, 76, -18])
    assert np.allclose(result["N"], [0, -6, 10])
    assert result["reactions"]["B"]["Ry"] == pytest.approx(6)

# Reference truss solved by hand (method of joints), real steel values
#
#             C (4, 3)
#            / \
#           /   \
#          A-----B
#    (0, 0) pin   (8, 0) roller,   10 kN down at C
#
# Symmetry: Ay = By = 5 kN.
# Joint C: 2 * 0.6 * N_diag = -10 kN  ->  N_AC = N_BC = -25/3 kN (compression)
# Joint A: N_AB + 0.8 * N_AC = 0      ->  N_AB = +20/3 kN (tension)

def make_roof():
    truss = TrussModel()
    truss.add_node("A", 0, 0)
    truss.add_node("B", 8, 0)
    truss.add_node("C", 4, 3)
    truss.add_member("A", "B")   # steel defaults
    truss.add_member("A", "C")
    truss.add_member("B", "C")
    truss.add_support("A", "pin")
    truss.add_support("B", "roller")
    truss.add_load("C", Fy=-10000)
    return truss

def test_reference_truss_member_forces():
    N = solve(make_roof())["N"]
    assert np.allclose(N, [20000/3, -25000/3, -25000/3])

def test_reference_truss_reactions():
    R = solve(make_roof())["reactions"]
    assert R["A"]["Rx"] == pytest.approx(0, abs=1e-6)
    assert R["A"]["Ry"] == pytest.approx(5000)
    assert R["B"]["Ry"] == pytest.approx(5000)

def test_reference_truss_displacements():
    u = solve(make_roof())["u"]
    # the apex C moves down
    assert u[5] < 0
    # A-B stretches by N L / EA, so the roller B moves right by that much
    assert u[2] == pytest.approx((20000/3) * 8 / (210e9 * 1e-3))

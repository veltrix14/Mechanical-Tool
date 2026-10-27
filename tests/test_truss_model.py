"""Tests for mechanim/truss_model.py using a small triangle truss."""

import math
import pytest
from mechanim.truss_model import TrussModel

# Helper function that builds a triangle

def make_triangle():
    truss = TrussModel()
    truss.add_node(name="A", x=0, y=0)
    truss.add_support(name="A", kind="pin")

    truss.add_node(name="B", x=0, y=5)
    truss.add_support(name="B", kind="pin")

    truss.add_node(name="C", x=2.5, y=5)

    truss.add_member("A", "B")   # index 0, vertical
    truss.add_member("B", "C")   # index 1, horizontal
    truss.add_member("A", "C")   # index 2, diagonal

    return truss

# Test for correct values

def test_right_coordinates():
    triangle = make_triangle()

    node_A = triangle.get_node("A")

    assert node_A["x"] == 0
    assert node_A["y"] == 0

    node_B = triangle.get_node("B")

    assert node_B["x"] == 0
    assert node_B["y"] == 5

    node_C = triangle.get_node("C")

    assert node_C["x"] == 2.5
    assert node_C["y"] == 5

def test_nodes_kept_in_order_added():
    triangle = make_triangle()
    assert list(triangle.nodes) == ["A", "B", "C"]

def test_default_joint_type_is_pinned():
    triangle = make_triangle()
    assert triangle.get_node("C")["type"] == "pinned"

def test_add_member_returns_index():
    truss = TrussModel()
    truss.add_node("A", 0, 0)
    truss.add_node("B", 4, 0)
    truss.add_node("C", 4, 3)
    assert truss.add_member("A", "B") == 0
    assert truss.add_member("B", "C") == 1
    assert truss.add_member("A", "C") == 2

def test_member_default_steel_values():
    triangle = make_triangle()
    member = triangle.members[0]
    assert member["E"] == 210e9
    assert member["A"] == 1e-3

def test_member_length_vertical():
    triangle = make_triangle()
    assert triangle.get_member_length(0) == pytest.approx(5)

def test_member_length_horizontal():
    triangle = make_triangle()
    assert triangle.get_member_length(1) == pytest.approx(2.5)

def test_member_length_diagonal():
    triangle = make_triangle()
    assert triangle.get_member_length(2) == pytest.approx(math.sqrt(2.5**2 + 5**2))

def test_member_direction_vertical():
    triangle = make_triangle()
    cos, sin = triangle.member_direction(0)
    assert cos == pytest.approx(0)
    assert sin == pytest.approx(1)

def test_member_direction_horizontal():
    triangle = make_triangle()
    cos, sin = triangle.member_direction(1)
    assert cos == pytest.approx(1)
    assert sin == pytest.approx(0)

def test_member_direction_diagonal():
    triangle = make_triangle()
    length = math.sqrt(2.5**2 + 5**2)
    cos, sin = triangle.member_direction(2)
    assert cos == pytest.approx(2.5 / length)
    assert sin == pytest.approx(5 / length)

def test_member_direction_reversed():
    # a member from C to A points the other way than one from A to C
    truss = TrussModel()
    truss.add_node("A", 0, 0)
    truss.add_node("C", 4, 3)
    index = truss.add_member("C", "A")
    cos, sin = truss.member_direction(index)
    assert cos == pytest.approx(-0.8)
    assert sin == pytest.approx(-0.6)

def test_pin_blocks_x_and_y():
    triangle = make_triangle()
    support = triangle.supports["A"]
    assert support["kind"] == "pin"
    assert support["fix_x"] == True
    assert support["fix_y"] == True

def test_roller_blocks_only_y():
    truss = TrussModel()
    truss.add_node("A", 0, 0)
    truss.add_node("B", 4, 0)
    truss.add_support("A", "pin")
    truss.add_support("B", "roller")
    support = truss.supports["B"]
    assert support["kind"] == "roller"
    assert support["fix_x"] == False
    assert support["fix_y"] == True

def test_free_node_has_no_support():
    triangle = make_triangle()
    assert "C" not in triangle.supports

def test_load_stored():
    triangle = make_triangle()
    triangle.add_load("C", Fy=-10000)
    assert triangle.loads["C"] == {"Fx": 0, "Fy": -10000}

# Tests for errors: nodes

def test_duplicate_node_raises():
    triangle = make_triangle()
    with pytest.raises(ValueError):
        triangle.add_node("A", 1, 1)

def test_rigid_joint_raises():
    truss = TrussModel()
    with pytest.raises(ValueError):
        truss.add_node("A", 0, 0, joint_type="rigid")

def test_get_unknown_node_raises():
    triangle = make_triangle()
    with pytest.raises(ValueError):
        triangle.get_node("D")

# Tests for errors: members

def test_member_to_unknown_node_raises():
    triangle = make_triangle()
    with pytest.raises(ValueError):
        triangle.add_member("A", "D")

def test_member_to_same_node_raises():
    triangle = make_triangle()
    with pytest.raises(ValueError):
        triangle.add_member("A", "A")

def test_duplicate_member_raises():
    triangle = make_triangle()
    with pytest.raises(ValueError):
        triangle.add_member("A", "B")

def test_duplicate_member_swapped_raises():
    triangle = make_triangle()
    with pytest.raises(ValueError):
        triangle.add_member("C", "A")

# Tests for errors: supports

def test_support_at_unknown_node_raises():
    truss = TrussModel()
    with pytest.raises(ValueError):
        truss.add_support("D", "pin")

def test_second_support_at_same_node_raises():
    truss = TrussModel()
    truss.add_node("A", 0, 0)
    truss.add_support("A", "pin")
    with pytest.raises(ValueError):
        truss.add_support("A", "roller")

def test_third_support_raises():
    triangle = make_triangle()
    with pytest.raises(ValueError):
        triangle.add_support("C", "roller")

def test_fixed_support_raises():
    truss = TrussModel()
    truss.add_node("A", 0, 0)
    with pytest.raises(ValueError):
        truss.add_support("A", "fixed")

def test_two_rollers_raise():
    truss = TrussModel()
    truss.add_node("A", 0, 0)
    truss.add_node("B", 4, 0)
    truss.add_support("A", "roller")
    with pytest.raises(ValueError):
        truss.add_support("B", "roller")

# Tests for errors: loads

def test_load_at_unknown_node_raises():
    triangle = make_triangle()
    with pytest.raises(ValueError):
        triangle.add_load("D", Fy=-10000)

def test_second_load_at_same_node_raises():
    triangle = make_triangle()
    triangle.add_load("C", Fy=-10000)
    with pytest.raises(ValueError):
        triangle.add_load("C", Fx=5000)

def test_zero_load_raises():
    triangle = make_triangle()
    with pytest.raises(ValueError):
        triangle.add_load("C")

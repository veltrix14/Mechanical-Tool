"""Tests for mechanim/truss/model.py using a small triangle truss."""

import math
import pytest
from mechanim.truss.model import TrussModel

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

def test_default_kind_is_pin():
    triangle = make_triangle()
    assert triangle.get_node("C")["kind"] == "pin"

def test_add_member_returns_index():
    truss = TrussModel()
    truss.add_node("A", 0, 0)
    truss.add_node("B", 4, 0)
    truss.add_node("C", 4, 3)
    assert truss.add_member("A", "B") == 0
    assert truss.add_member("B", "C") == 1
    assert truss.add_member("A", "C") == 2

def test_member_index_from_node_names():
    triangle = make_triangle()
    assert triangle.member_index("B", "C") == 1
    assert triangle.member_index("C", "B") == 1   # either direction

def test_member_index_of_missing_member_raises():
    truss = TrussModel()
    truss.add_node("A", 0, 0)
    truss.add_node("B", 4, 0)
    with pytest.raises(ValueError):
        truss.member_index("A", "B")

def test_member_has_only_start_and_end():
    triangle = make_triangle()
    member = triangle.members[0]
    assert member == {"start": "A", "end": "B"}

def test_member_length_vertical():
    triangle = make_triangle()
    assert triangle.member_length(0) == pytest.approx(5)

def test_member_length_horizontal():
    triangle = make_triangle()
    assert triangle.member_length(1) == pytest.approx(2.5)

def test_member_length_diagonal():
    triangle = make_triangle()
    assert triangle.member_length(2) == pytest.approx(math.sqrt(2.5**2 + 5**2))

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
        truss.add_node("A", 0, 0, kind="rigid")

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


# Nodes from lengths and angles

def test_node_from_length_and_angle():
    model = TrussModel()
    model.add_node("A", 0, 0)
    model.add_node_from("B", "A", length=4, angle=0)
    model.add_node_from("C", "A", length=2, angle=90)
    assert (model.get_node("B")["x"], model.get_node("B")["y"]) == (4, 0)
    # exactly 0, not 1e-16
    assert (model.get_node("C")["x"], model.get_node("C")["y"]) == (0, 2)

def test_node_from_angle_relative_to_two_nodes():
    model = TrussModel()
    model.add_node("A", 0, 0)
    model.add_node("B", 4, 0)
    # 60 deg clockwise from the direction B -> A: up and to the left, 120 deg from the horizontal
    model.add_node_from("C", "B", length=2, angle=-60, relative_to=("B", "A"))
    assert model.get_node("C")["x"] == pytest.approx(3)
    assert model.get_node("C")["y"] == pytest.approx(math.sqrt(3))

def test_node_at_intersection_of_two_angles():
    # base 4 m, 30 deg at A, 60 deg at B: a right angle at C
    model = TrussModel()
    model.add_node("A", 0, 0)
    model.add_node_from("B", "A", length=4, angle=0)
    # the angles inside the triangle: 30 deg between AB and AC, 60 deg between BA and BC
    model.add_node_at_intersection("C", ("A", 30), ("B", 60))
    assert model.get_node("C")["x"] == pytest.approx(3)
    assert model.get_node("C")["y"] == pytest.approx(math.sqrt(3))
    # negative angles: the same triangle below the base
    model.add_node_at_intersection("D", ("A", -30), ("B", -60))
    assert (model.get_node("D")["x"], model.get_node("D")["y"]) == pytest.approx((3, -math.sqrt(3)))

def test_node_at_intersection_on_a_sloped_base():
    # the angles are measured from the base, also when it is not horizontal
    model = TrussModel()
    model.add_node("A", 0, 0)
    model.add_node("B", 3, 3)
    model.add_node_at_intersection("C", ("A", 45), ("B", 45))
    # a right angle at C, on the left of A -> B
    assert (model.get_node("C")["x"], model.get_node("C")["y"]) == pytest.approx((0, 3))

def test_node_from_errors():
    model = TrussModel()
    model.add_node("A", 0, 0)
    with pytest.raises(ValueError):
        model.add_node_from("B", "X", length=1, angle=0)      # no node X
    with pytest.raises(ValueError):
        model.add_node_from("B", "A", length=0, angle=0)      # no length
    with pytest.raises(ValueError):
        model.add_node_from("A", "A", length=1, angle=0)      # name taken

def test_angles_that_give_no_triangle():
    model = TrussModel()
    model.add_node("A", 0, 0)
    model.add_node("B", 4, 0)
    with pytest.raises(ValueError):
        model.add_node_at_intersection("C", ("A", 100), ("B", 80))     # 180 deg together: parallel
    with pytest.raises(ValueError):
        model.add_node_at_intersection("C", ("A", 30), ("B", -40))     # one above, one below
    with pytest.raises(ValueError):
        model.add_node_at_intersection("C", ("A", 0), ("B", 40))       # on the base itself


# Taking a member out

def test_remove_member_by_its_nodes_in_either_order():
    model = make_triangle()
    model.remove_member("C", "B")                       # was index 1
    assert len(model.members) == 2
    assert model.member_index("A", "C") == 1            # the one after it moved down
    with pytest.raises(ValueError):
        model.member_index("B", "C")

def test_remove_member_takes_its_marked_angle_and_keeps_the_others():
    model = make_triangle()
    model.add_angle("A", ("A", "B"), ("A", "C"))        # members 0 and 2: stays, 2 becomes 1
    model.add_angle("C", ("B", "C"), ("A", "C"))        # at member 1: goes with it
    model.remove_member("B", "C")
    assert [angle["members"] for angle in model.angles] == [(0, 1)]

def test_remove_a_member_that_is_not_there():
    with pytest.raises(ValueError, match="no member between 'A' and 'D'"):
        make_triangle().remove_member("A", "D")


# Moving a node

def test_move_node_moves_only_that_node():
    model = make_triangle()
    model.move_node("C", dx=0.5, dy=-1)
    assert (model.get_node("C")["x"], model.get_node("C")["y"]) == pytest.approx((3.0, 4.0))
    assert (model.get_node("A")["x"], model.get_node("A")["y"]) == (0, 0)

def test_move_a_node_that_is_not_there():
    with pytest.raises(ValueError):
        make_triangle().move_node("D", dy=1)


# Taking a load or a support out

def test_remove_load_and_support():
    model = make_triangle()
    model.add_load("C", Fy=-10)
    model.remove_load("C")
    model.remove_support("B")
    assert "C" not in model.loads and "B" not in model.supports and "B" in model.nodes

def test_remove_a_load_or_support_that_is_not_there():
    with pytest.raises(ValueError, match="no load at node 'C'"):
        make_triangle().remove_load("C")
    with pytest.raises(ValueError, match="no support at node 'C'"):
        make_triangle().remove_support("C")

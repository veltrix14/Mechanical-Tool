"""Tests for show_member_forces in mechanim/truss/drawing/truss.py (needs LaTeX for the labels)."""

import numpy as np
import pytest
from manim import RED, BLUE, GREY, ManimColor
from mechanim.style import ZERO_FORCE_COLOR
from mechanim import Truss, TrussModel

# the Pratt truss from the joints solver tests
from test_truss_joints_solver import make_pratt


# Method of joints: every member

def test_joints_labels_every_member():
    truss = Truss(make_pratt())
    truss.show_member_forces("method_of_joints")
    assert len(truss.member_labels) == 13

def test_joints_colours():
    truss = Truss(make_pratt())
    truss.show_member_forces("method_of_joints")
    assert truss.member_lines[0].get_color() == RED    # L0-L1: +18000, tension
    assert truss.member_lines[4].get_color() == BLUE   # U1-U2: -18000, compression
    assert truss.member_lines[9].get_color() == ManimColor(ZERO_FORCE_COLOR)   # L2-U2: 0, zero-force member


# Method of sections: only the 3 cut members

def test_section_labels_only_cut_members():
    truss = Truss(make_pratt())
    truss.show_member_forces("method_of_sections", [1, 4, 11], ["L0", "L1", "U1"])
    assert len(truss.member_labels) == 3

def test_section_colours_the_right_members():
    truss = Truss(make_pratt())
    truss.show_member_forces("method_of_sections", [1, 4, 11], ["L0", "L1", "U1"])
    assert truss.member_lines[1].get_color() == RED    # cut, +18000
    assert truss.member_lines[4].get_color() == BLUE   # cut, -18000
    assert truss.member_lines[11].get_color() == RED   # cut, +5657
    assert truss.member_lines[0].get_color() == GREY   # not cut, stays grey

def test_section_labels_sit_next_to_the_cut_members():
    # labels are moved a little sideways (or along the member, where the middle is not
    # free for the label's size), so only "close to the middle" is checked
    truss = Truss(make_pratt())
    truss.show_member_forces("method_of_sections", [1, 4, 11], ["L0", "L1", "U1"])
    assert sorted(truss.member_labels) == [1, 4, 11]   # keyed by member index
    for index, label in truss.member_labels.items():
        distance = np.linalg.norm(label.get_center() - truss.member_lines[index].get_center())
        assert distance < 1.5


def test_section_cut_members_as_node_pairs():
    # the same cut as above, but the members named by their two nodes
    model = make_pratt()
    pairs = [(model.members[i]["start"], model.members[i]["end"]) for i in [1, 4, 11]]
    truss = Truss(model)
    truss.show_member_forces("method_of_sections", pairs, ["L0", "L1", "U1"])
    assert sorted(truss.member_labels) == [1, 4, 11]


# Real look (bars) and model (lines)

def test_starts_with_bars_over_the_lines():
    truss = Truss(make_pratt())
    assert all(bar in truss.submobjects for bar in truss.member_bars)

def test_show_as_model_and_back():
    truss = Truss(make_pratt())
    truss.show_as_model()
    assert not any(bar in truss.submobjects for bar in truss.member_bars)
    truss.show_as_bars()
    assert all(bar in truss.submobjects for bar in truss.member_bars)

def test_reactions_and_supports_switch():
    truss = Truss(make_pratt())
    truss.show_reactions()
    assert len(truss.all_reaction_arrows()) == 3          # L0_x, L0_y, L4_y
    assert not any(s in truss.submobjects for s in truss.support_symbols.values())
    truss.show_supports()
    assert all(s in truss.submobjects for s in truss.support_symbols.values())

def test_zero_reaction_shows_label_without_arrow():
    # only a vertical load: A_x = 0 is still shown (r = 3 reactions on screen), the
    # roller gets no x reaction at all
    model = TrussModel()
    model.add_node("A", 0, 0)
    model.add_node("B", 4, 0)
    model.add_node("C", 2, 2)
    for start, end in [("A", "B"), ("A", "C"), ("B", "C")]:
        model.add_member(start, end)
    model.add_support("A", "pin")
    model.add_support("B", "roller")
    model.add_load("C", Fy=-10)

    truss = Truss(model)
    truss.show_reactions()
    assert set(truss.reaction_arrows["A"]) == {"Rx", "Ry"}
    assert set(truss.reaction_arrows["B"]) == {"Ry"}
    assert not truss.reaction_arrows["A"]["Rx"].shows_arrow
    assert truss.reaction_arrows["A"]["Rx"].shaft.get_stroke_width() == 0
    assert truss.reaction_arrows["A"]["Ry"].shows_arrow


# Calling it wrong

def test_wrong_method_name_raises():
    truss = Truss(make_pratt())
    with pytest.raises(ValueError):
        truss.show_member_forces("method_of_joint")   # missing "s"

def test_second_call_does_nothing():
    truss = Truss(make_pratt())
    truss.show_member_forces("method_of_joints")
    truss.show_member_forces("method_of_joints")
    assert len(truss.member_labels) == 13


# The joint equations as text

from mechanim.truss.drawing.equations import format_equation

def test_format_equation_signs_and_factor_one():
    assert format_equation([(1.0, "N_{0}"), (0.7071, "N_{2}"), (-500, None)]) == r"N_{0} + 0.71\,N_{2} - 500 = 0"

def test_format_equation_leaves_out_zero_terms():
    assert format_equation([(-1.0, "N_{0}"), (-0.0, "N_{1}"), (0, None)]) == "-N_{0} = 0"

def test_format_equation_without_any_term():
    # e.g. sum of Fy at a joint with only horizontal members and no load
    assert format_equation([(0.0, "N_{8}"), (0.0, "N_{11}")]) == "0 = 0"


# Sloped known forces in the joint equations: size times cos / sin of the angle

from mechanim.truss.drawing.equations import format_angle

def test_sloped_member_written_with_cos_and_sin():
    from mechanim.truss.drawing.equations import angle_terms
    assert angle_terms(0.8660, -0.5, "N_{1}") == ((1, r"N_{1}\cdot\cos 30^\circ"), (-1, r"N_{1}\cdot\sin 30^\circ"))
    assert angle_terms(0, 1, "N_{3}") is None   # a vertical member stays N_3

def test_format_angle():
    assert format_angle(30.0000001) == r"30^\circ"
    assert format_angle(26.565) == r"26.6^\circ"


# Angles marked on the drawing

def test_angle_mark_shows_name_and_size():
    model = TrussModel()
    model.add_node("A", 0, 0)
    model.add_node("B", 4, 0)
    model.add_node("C", 2, 2)
    for start, end in [("A", "B"), ("A", "C"), ("B", "C")]:
        model.add_member(start, end)
    model.add_support("A", "pin")
    model.add_support("B", "roller")
    model.add_load("C", Fy=-10)
    model.add_angle("A", ("A", "B"), ("A", "C"), r"\alpha")

    truss = Truss(model)
    assert len(truss.angle_marks) == 1
    assert truss.angle_marks[0][1].tex_string == r"\alpha = 45^\circ"

def test_angle_with_member_not_at_node_raises():
    model = TrussModel()
    model.add_node("A", 0, 0)
    model.add_node("B", 4, 0)
    model.add_node("C", 2, 2)
    model.add_member("A", "B")
    model.add_member("B", "C")
    with pytest.raises(ValueError):
        model.add_angle("A", ("A", "B"), ("B", "C"))


# Symbols to draw yourself: section cut, forces at the cut, Ritter point, joint, angle

PRATT_CUT = [("L1", "L2"), ("U1", "L2"), ("U1", "U2")]
PRATT_PART = ["L0", "L1", "U1"]

def test_section_cut_goes_through_the_member_middles():
    truss = Truss(make_pratt())
    cut = truss.section_cut(PRATT_CUT)
    assert cut.members == [1, 11, 4]
    middle = (truss.node_position("L1") + truss.node_position("L2")) / 2
    assert cut.cut_points[1] == pytest.approx(middle)
    assert cut not in truss.submobjects   # only returned, not added

def test_section_cut_needs_a_member():
    with pytest.raises(ValueError):
        Truss(make_pratt()).section_cut([])

def test_cut_forces_point_away_from_the_kept_piece():
    truss = Truss(make_pratt())
    forces = truss.cut_forces(truss.section_cut(PRATT_CUT), PRATT_PART)
    arrow = forces.arrows[1]   # L1-L2: from L1 (kept) towards L2, i.e. right
    assert arrow.get_end()[0] > arrow.get_start()[0]
    assert forces.names[1].tex_string == "N_{2}"   # index 1 = the second member added

def test_cut_forces_need_one_node_in_the_piece():
    truss = Truss(make_pratt())
    with pytest.raises(ValueError):
        truss.cut_forces(truss.section_cut(PRATT_CUT), ["L0", "L1", "U1", "L2"])   # L1-L2 not cut

def test_ritter_point_where_the_lines_cross():
    truss = Truss(make_pratt())
    ritter = truss.ritter_point(("L1", "L2"), ("U1", "L2"))
    assert ritter.model_point == pytest.approx((6.0, 0.0))
    assert ritter.dot.get_center() == pytest.approx(truss.node_position("L2"))
    assert len(ritter.helper_lines) == 2

def test_ritter_point_of_parallel_members_raises():
    with pytest.raises(ValueError):
        Truss(make_pratt()).ritter_point(("L1", "L2"), ("U1", "U2"))

def test_highlight_joint_is_around_the_node():
    truss = Truss(make_pratt())
    assert truss.highlight_joint("U2").get_center() == pytest.approx(truss.node_position("U2"))

def test_angle_mark_on_its_own():
    truss = Truss(make_pratt())
    mark = truss.angle_mark("L0", ("L0", "L1"), ("L0", "U1"), r"\alpha")
    assert mark[1].tex_string == r"\alpha = 45^\circ"
    assert truss.angle_marks == []   # not added to the truss
    with pytest.raises(ValueError):
        truss.angle_mark("L0", ("L1", "L2"), ("L0", "U1"))


# The two looks: real truss and abstract model

def test_show_view_abstract_and_back_to_real():
    truss = Truss(make_pratt())
    assert truss.view == "real"
    truss.show_view("abstract")
    assert truss.view == "abstract"
    assert not any(bar in truss.submobjects for bar in truss.member_bars)
    assert not any(support in truss.submobjects for support in truss.support_symbols.values())
    assert all(arrow in truss.submobjects for arrow in truss.all_reaction_arrows())

    truss.show_view("real")
    assert all(bar in truss.submobjects for bar in truss.member_bars)
    assert all(support in truss.submobjects for support in truss.support_symbols.values())
    assert not any(arrow in truss.submobjects for arrow in truss.all_reaction_arrows())
    # the load arrows stay on top of the bars
    assert truss.submobjects.index(truss.load_arrows["L1"]["F"]) > truss.submobjects.index(truss.member_bars[-1])

def test_unknown_view_raises():
    with pytest.raises(ValueError):
        Truss(make_pratt()).show_view("model")


# Member numbers: counted from 1 in the order the members were added

def test_members_counted_from_one_by_default():
    truss = Truss(make_pratt())
    assert [truss.member_number(i) for i in range(3)] == [1, 2, 3]
    assert Truss(make_pratt(), first_member_number=0).member_number(0) == 0


# The support reactions, calculated on screen

from mechanim.truss.drawing.equations import reaction_equations

def test_reaction_equations_moment_then_force_sums():
    # pin A, roller B, a horizontal load at C, 0.5 m high
    model = TrussModel()
    model.add_node("A", 0, 0)
    model.add_node("B", 1, 0)
    model.add_node("C", 0.5, 0.5)
    model.add_member("A", "C")
    model.add_member("C", "B")
    model.add_member("A", "B")
    model.add_support("A", "pin")
    model.add_support("B", "roller")
    model.add_load("C", Fx=10)
    equations = reaction_equations(Truss(model))
    # first with the symbols, then with the values put in
    assert [equation[:4] for equation in equations] == [
        (r"\sum M_{A}", r"-F_{C}\cdot a_{F_{C}} + B_y\cdot a_{B_y} = 0",
         r"-10\,\mathrm{N}\cdot 0.5\,\mathrm{m} + B_y\cdot 1\,\mathrm{m} = 0", "B_y"),
        (r"\sum F_x", "A_x + F_{C} = 0", r"A_x + 10\,\mathrm{N} = 0", "A_x"),
        (r"\sum F_y", "A_y + B_y = 0", r"A_y + 5\,\mathrm{N} = 0", "A_y")]
    assert [value for *_, value in equations] == pytest.approx([5, -10, -5])


def test_known_values_are_put_in_with_parentheses():
    # a known negative member force: "- N_8" becomes "- (-15556.35)", never "- -15556.35"
    from mechanim.truss.animations.joints import joint_equation_terms
    from mechanim.truss.drawing.equations import format_equation, value_text
    assert value_text(-7.071) == "(-7.07)" and value_text(5) == "5"
    truss = Truss(make_pratt())
    truss.solve("method_of_joints")
    x_terms, _ = joint_equation_terms(truss, "U3")
    assert r"F_{U3}" in format_equation(x_terms)
    assert r"(-15556.35\,\mathrm{N})\cdot\cos 45^\circ" in format_equation(x_terms, values=True)

def test_reaction_equations_match_the_solver():
    from mechanim.truss.maths.common import support_reactions
    model = make_pratt()
    equations = {name: value for *_, name, value in reaction_equations(Truss(model))}
    reactions = support_reactions(model)
    assert equations["L4_y"] == pytest.approx(reactions["L4"]["Ry"])
    assert equations["L0_x"] == pytest.approx(reactions["L0"]["Rx"])
    assert equations["L0_y"] == pytest.approx(reactions["L0"]["Ry"])


# The parts of the truss by name (members, nodes, supports, loads), for own animations

def test_members_gives_every_bar_then_every_line():
    truss = Truss(make_pratt())
    assert list(truss.members()) == truss.member_bars        # real view: the bars only
    truss.show_as_model()
    assert list(truss.members()) == truss.member_lines       # model view: the lines

def test_member_by_its_two_nodes_in_either_order():
    truss = Truss(make_pratt())
    index = truss.model.member_index("U1", "L2")
    assert truss.member("U1", "L2") is truss.member_bars[index]
    assert truss.member("L2", "U1") is truss.member_bars[index]
    truss.show_as_model()
    assert truss.member("U1", "L2") is truss.member_lines[index]

def test_nodes_and_node_follow_the_view():
    truss = Truss(make_pratt())
    assert len(truss.nodes()) == 8
    assert truss.node("U2") is truss.node_rings["U2"]
    truss.show_as_model()
    assert truss.node("U2") is truss.node_dots["U2"]

def test_supports_and_loads():
    truss = Truss(make_pratt())
    assert len(truss.supports()) == 2
    assert truss.support("L0") is truss.support_symbols["L0"]
    assert len(truss.loads()) == 3                           # L1, L2 down, U3 sideways
    assert list(truss.load("U3")) == list(truss.load_arrows["U3"].values())

@pytest.mark.parametrize("call, message", [
    (lambda truss: truss.node("X"), "no node 'X'"),
    (lambda truss: truss.support("L1"), "no support at node 'L1'"),
    (lambda truss: truss.load("U1"), "no load at node 'U1'"),
    (lambda truss: truss.member("L0", "L2"), "no member between 'L0' and 'L2'"),
])
def test_a_wrong_name_gives_a_clear_message(call, message):
    with pytest.raises(ValueError, match=message):
        call(Truss(make_pratt()))

def test_remove_member_takes_it_out_and_keeps_it_drawn_for_play_system():
    truss = Truss(make_pratt())
    index = truss.model.member_index("U1", "L2")
    bar = truss.member_bars[index]
    truss.remove_member("U1", "L2")
    assert len(truss.model.members) == 12
    assert len(truss.members()) == 12 and len(truss.member_lines) == 12
    # still on screen, until the next play_system fades it out
    assert bar in truss.removed_parts and bar in truss.submobjects
    with pytest.raises(ValueError):
        truss.member("U1", "L2")


# Moving a support: only a roller rolls

def test_move_support_refuses_a_pin_and_a_node_without_support():
    from manim import Scene
    from mechanim import play_move_support
    truss = Truss(make_pratt())
    with pytest.raises(ValueError, match="is a pin"):
        play_move_support(Scene(), truss, "L0", 0.2)
    with pytest.raises(ValueError, match="no support at node 'L1'"):
        play_move_support(Scene(), truss, "L1", 0.2)

def test_remove_load_and_support_fade_at_the_next_play_system():
    truss = Truss(make_pratt())
    truss.show_reactions()
    arrow = truss.load_arrows["U3"]["F"] if "F" in truss.load_arrows["U3"] else list(truss.load_arrows["U3"].values())[0]
    truss.remove_load("U3")
    assert "U3" not in truss.model.loads and len(truss.loads()) == 2
    assert arrow in truss.removed_parts
    assert truss.reaction_arrows == {}                      # they were for the loads as they were
    truss = Truss(make_pratt())                             # supports shown (no reaction arrows)
    symbol = truss.support("L4")
    truss.remove_support("L4")
    assert "L4" not in truss.model.supports
    assert len(truss.supports()) == 1 and symbol in truss.removed_parts


# Adding to a truss that is drawn: into the model and the drawing, shown at the next play_system

def test_add_member_support_and_load_go_into_model_and_drawing():
    truss = Truss(make_pratt())
    truss.remove_member("L0", "L1")
    index = truss.add_member("L0", "L1")
    assert truss.model.member_index("L0", "L1") == index
    assert len(truss.members()) == 13 and truss.member_bars[index] in truss.added_parts

    truss.remove_load("U3")
    truss.add_load("U3", Fy=-5)
    assert truss.model.loads["U3"] == {"Fx": 0, "Fy": -5}
    assert all(arrow in truss.added_parts for arrow in truss.load("U3"))

    truss.remove_support("L4")
    truss.add_support("L4", "roller")
    assert truss.model.supports["L4"]["kind"] == "roller"
    assert truss.support("L4") in truss.added_parts and truss.support("L4") in truss.submobjects

def test_add_node_goes_into_model_and_drawing():
    model = TrussModel()
    model.add_node("A", 0, 0)
    model.add_node("B", 2, 0)
    model.add_node("C", 1, 1.5)
    for start, end in [("A", "B"), ("B", "C"), ("A", "C")]:
        model.add_member(start, end)
    model.add_support("A", "pin")
    model.add_support("B", "roller")
    truss = Truss(model)

    truss.add_node("D", 3, 1.5)
    assert model.nodes["D"]["x"] == 3 and model.nodes["D"]["y"] == 1.5
    assert len(truss.nodes()) == 4
    assert truss.node("D") in truss.added_parts and truss.node_names["D"] in truss.added_parts

    # the name is placed again when a member is added at D, and only the new one waits
    first_name = truss.node_names["D"]
    truss.add_member("B", "D")
    assert truss.node_names["D"] is not first_name
    assert first_name not in truss.added_parts and first_name not in truss.submobjects
    assert truss.node_names["D"] in truss.added_parts

    with pytest.raises(ValueError, match="already"):
        truss.add_node("D", 0, 1)

def test_add_gives_the_models_clear_messages():
    truss = Truss(make_pratt())
    with pytest.raises(ValueError, match="already has a load"):
        truss.add_load("L1", Fy=-1)
    with pytest.raises(ValueError, match="already exists"):
        truss.add_member("L0", "L1")

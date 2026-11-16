"""Tests for show_member_forces in mechanim/truss.py (needs LaTeX for the labels)."""

import pytest
from manim import RED, BLUE, GREY
from mechanim import Truss

# the Pratt truss from the joints solver tests
from test_truss_joints_solver import make_pratt


# Method of joints: every member

def test_joints_labels_every_member():
    truss = Truss(make_pratt())
    truss.show_member_forces("method_of_joints")
    assert len(truss.members_label) == 13

def test_joints_colours():
    truss = Truss(make_pratt())
    truss.show_member_forces("method_of_joints")
    assert truss.members[0].get_color() == RED    # L0-L1: +18000, tension
    assert truss.members[4].get_color() == BLUE   # U1-U2: -18000, compression
    assert truss.members[9].get_color() == GREY   # L2-U2: 0, zero-force member


# Method of sections: only the 3 cut members

def test_section_labels_only_cut_members():
    truss = Truss(make_pratt())
    truss.show_member_forces("method_of_section", [1, 4, 11], ["L0", "L1", "U1"])
    assert len(truss.members_label) == 3

def test_section_colours_the_right_members():
    truss = Truss(make_pratt())
    truss.show_member_forces("method_of_section", [1, 4, 11], ["L0", "L1", "U1"])
    assert truss.members[1].get_color() == RED    # cut, +18000
    assert truss.members[4].get_color() == BLUE   # cut, -18000
    assert truss.members[11].get_color() == RED   # cut, +5657
    assert truss.members[0].get_color() == GREY   # not cut, stays grey

def test_section_labels_sit_on_the_cut_members():
    truss = Truss(make_pratt())
    truss.show_member_forces("method_of_section", [1, 4, 11], ["L0", "L1", "U1"])
    for label, index in zip(truss.members_label, [1, 4, 11]):
        assert label.get_center() == pytest.approx(truss.members[index].get_center())


# Calling it wrong

def test_wrong_method_name_raises():
    truss = Truss(make_pratt())
    with pytest.raises(ValueError):
        truss.show_member_forces("method_of_joint")   # missing "s"

def test_second_call_does_nothing():
    truss = Truss(make_pratt())
    truss.show_member_forces("method_of_joints")
    truss.show_member_forces("method_of_joints")
    assert len(truss.members_label) == 13

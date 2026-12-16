"""Tests for mechanim/truss/animations/sections.py: the equations on screen and the order checks."""

import math
import re

import pytest
from manim import Scene
from mechanim import Truss, play_cut, play_section_step, play_uncut
from mechanim.truss.animations.sections import play_method_of_sections
from mechanim.truss.animations.sections import section_equation_terms, section_equation

# the trusses from the solver tests
from test_truss_joints_solver import make_pratt
from test_truss_sections_solver import make_roof, CUT, LEFT, RIGHT


def solved_truss(make_model, cut, part):
    truss = Truss(make_model(), first_member_number=1)
    truss.solve("method_of_sections", cut, part)
    return truss


def text_value(text, N=None):
    # r"5.39\cdot\sin 68.2^\circ" -> 5.39 * sin(68.2 deg), r"N_{12}\cdot\sin 45^\circ" ->
    # N * sin(45 deg), "(-7.07)" -> -7.07: the number the text stands for (units dropped)
    text = re.sub(r"\\,\\mathrm\{[^}]*\}", "", text)
    match = re.fullmatch(r"(.+?)\\cdot\\(cos|sin) ([\d.]+)\^\\circ", text)
    if match is None:
        return float(text.strip("()"))
    size = N if match[1].startswith("N_") else float(match[1])
    degrees = math.radians(float(match[3]))
    return size * (math.cos(degrees) if match[2] == "cos" else math.sin(degrees))


def equation_sum(truss, member_index):
    # the left side of the equation with the solver's N put in: must be 0; the written
    # cos / sin texts are read back, so they are checked too
    kind, title, terms = section_equation_terms(truss, member_index)
    N = truss.solution["member_forces"][member_index]
    total = 0
    if kind == "moment":
        for sign, symbol, value, arm, _ in terms:
            total += sign * arm * (N if value is None else text_value(value))
    else:
        for term in terms:
            factor, name = term[0], term[1]
            value = term[2] if len(term) > 2 else None
            if name is None:
                total += factor
            elif value is not None:
                total += factor * text_value(value)
            elif "\\cdot" in name:
                total += factor * text_value(name, N)
            else:
                total += factor * N
    return total


# The terms (Pratt, cut [1, 4, 11], left piece)

def test_moment_terms_pratt_member_1():
    # R = U1 (3, 3): L0_x (4000 to the left) and L0_y (14000 up) turn clockwise, N_2
    # counter-clockwise; the load at L1 lies under R (lever arm 0) and is left out
    kind, title, terms = section_equation_terms(solved_truss(make_pratt, CUT, LEFT), 1)
    assert kind == "moment"
    assert title == r"\sum M_R"
    assert terms == [(-1, "L0_x", r"4000\,\mathrm{N}", pytest.approx(3), "L0_x"),
                     (-1, "L0_y", r"14000\,\mathrm{N}", pytest.approx(3), "L0_y"),
                     (1, "N_{2}", None, pytest.approx(3), "N_{2}")]

def test_load_with_two_parts_written_as_its_parts():
    # roof truss, left piece A, B, F: the load at F (2000, -5000) has an x and a y part:
    # written as F_{F,x} = 2000 and F_{F,y} = 5000 (as drawn), without cos / sin
    truss = solved_truss(make_roof, [1, 5, 11], ["A", "B", "F"])
    terms = [term for member in [1, 5, 11]
             for term in section_equation_terms(truss, member)[2]
             if section_equation_terms(truss, member)[0] == "moment" and term[1].startswith("F_{F")]
    assert terms
    assert {term[1] for term in terms} <= {"F_{F,x}", "F_{F,y}"}
    assert all(term[2] == {"F_{F,x}": r"2000\,\mathrm{N}", "F_{F,y}": r"5000\,\mathrm{N}"}[term[1]] for term in terms)

def test_force_sum_terms_pratt_member_11():
    # members 1 and 4 are horizontal -> sum of Fy: 14000 - 10000 - N_12 sin 45° = 0
    kind, title, terms = section_equation_terms(solved_truss(make_pratt, CUT, LEFT), 11)
    assert kind == "force sum"
    assert title == r"\sum F_y"
    known = [term for term in terms if len(term) > 2 and term[0] != 0]   # a factor 0 is left out
    assert [term[1] for term in known] == ["L0_y", "F_{L1}"]
    assert sum(factor * text_value(value) for factor, _, value in known) == pytest.approx(4000)
    assert terms[-1] == (-1, r"N_{12}\cdot\sin 45^\circ")


# Every equation is right: with the solver's N it adds up to 0

@pytest.mark.parametrize("make_model, cut, part", [
    (make_pratt, CUT, LEFT),
    (make_pratt, CUT, RIGHT),
    (make_roof, [1, 5, 11], ["A", "B", "F"]),
    (make_roof, [1, 5, 11], ["C", "D", "E", "G", "H"]),
])
def test_equations_add_up_to_zero(make_model, cut, part):
    truss = solved_truss(make_model, cut, part)
    for member_index in cut:
        # a sloped force is read back from its text, whose numbers are rounded (2 decimals,
        # 0.1 degree): with forces of some 10 000 N that leaves well below 1 N
        assert equation_sum(truss, member_index) == pytest.approx(0, abs=1)


# The LaTeX text

def test_moment_equation_text_symbols_then_values():
    truss = solved_truss(make_pratt, CUT, LEFT)
    # first the lever arms as symbols too, named after their force
    assert section_equation(truss, 1) == (r"\textstyle\sum M_R:\quad "
                                          r"-L0_x\cdot a_{L0_x} - L0_y\cdot a_{L0_y} + N_{2}\cdot a_{N_{2}} = 0")
    assert section_equation(truss, 1, values=True) == (
        r"\textstyle\sum M_R:\quad -4000\,\mathrm{N}\cdot 3\,\mathrm{m} - 14000\,\mathrm{N}\cdot 3\,\mathrm{m}"
        r" + N_{2}\cdot 3\,\mathrm{m} = 0")

def test_force_sum_equation_text_has_title_and_unknown():
    text = section_equation(solved_truss(make_pratt, CUT, LEFT), 11)
    assert text.startswith(r"\textstyle\sum F_y:")
    assert "N_{12}" in text and text.endswith("= 0")


# Wrong order -> clear errors

def test_play_cut_before_system_raises():
    truss = solved_truss(make_pratt, CUT, LEFT)
    with pytest.raises(RuntimeError, match="play_system"):
        play_cut(Scene(), truss)

def test_section_step_before_cut_raises():
    truss = solved_truss(make_pratt, CUT, LEFT)
    with pytest.raises(RuntimeError, match="play_cut"):
        play_section_step(Scene(), truss, 1)

def test_uncut_before_cut_raises():
    truss = solved_truss(make_pratt, CUT, LEFT)
    with pytest.raises(RuntimeError, match="play_cut"):
        play_uncut(Scene(), truss)

def test_section_step_member_not_cut_raises():
    truss = solved_truss(make_pratt, CUT, LEFT)
    truss.cut_parts = {}   # as if cut: the check for the member comes first
    with pytest.raises(ValueError, match="not a cut member"):
        play_section_step(Scene(), truss, 0)

def test_sections_animation_needs_truss_off_screen():
    truss = Truss(make_pratt())
    scene = Scene()
    scene.add(truss)
    with pytest.raises(RuntimeError, match="already on screen"):
        play_method_of_sections(scene, truss, CUT, LEFT)

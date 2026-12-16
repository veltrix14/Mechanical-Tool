"""Method of sections (Ritterschnitt), animated step by step for a solved Truss.

play_method_of_sections solves the truss and plays it all. Order: system ->
determinacy -> reactions -> cut -> one step per cut member -> summary. The cut itself
is drawn in drawing/sections.py.
"""

import numpy as np

from manim import *
from ..maths.common import is_zero, member_direction_from_node
from ..drawing.equations import (angle_terms, external_force_terms, format_equation, format_moment_equation,
                                 moment_terms, load_terms)
from .helpers import (require, is_on_screen, show_changes, place_equations, equation_backdrop, play_room_on_right,
                      play_room_for_list, play_make_room_for_equations, play_full_screen)
from .basics import play_system, play_reaction, play_determinacy, play_summary
from ...style import *


def play_method_of_sections(scene, truss, cut_members, part_nodes):
    """Solve the truss with the method of sections and play the whole solution, step by step.

    Do not add the truss to the scene before: it appears piece by piece.

    Parameters
    ----------
    scene
        The scene to play in (self inside construct).
    truss
        The truss, not yet on screen.
    cut_members
        The 3 cut members, each as its index or as its two nodes, e.g. ("L1", "L2").
    part_nodes
        The nodes of the piece we keep.

    Raises
    ------
    RuntimeError
        If the truss is already on screen (e.g. after play_system).

    Examples
    --------
    play_method_of_sections(self, truss, cut_members=[("L1", "L2"), ("U1", "L2"), ("U1", "U2")],
                            part_nodes=["L0", "L1", "U1"])
    """
    # checked first, so the user gets a clear message instead of an error deep inside
    require(not is_on_screen(scene, truss),
            "the truss is already on screen: play_method_of_sections lets it appear itself, so do not "
            "call play_system before (or fade the truss out first: self.play(FadeOut(truss)))")
    truss.solve("method_of_sections", cut_members, part_nodes)

    # a Ritter point can lie far outside the truss, so make room for it on screen
    ritter_points = [step["ritter_point"] for step in truss.solution["steps"] if step["ritter_point"] is not None]
    truss.make_room_for_points(ritter_points)

    # the same start as the method of joints, with room for the lists once for all steps
    play_system(scene, truss)
    play_make_room_for_equations(scene, truss)
    play_determinacy(scene, truss)
    play_reaction(scene, truss, show_steps=True)

    # the cut, then one equation per cut member
    play_cut(scene, truss)
    for step in truss.solution["steps"]:
        play_section_step(scene, truss, step["member"])

    play_uncut(scene, truss)

    # the same summary as the method of joints, with the 3 cut members
    play_room_on_right(scene, truss)
    play_summary(scene, truss)


def _solved_by_sections(truss):
    """Check whether the truss is solved with the method of sections.

    Parameters
    ----------
    truss
        The truss.

    Returns
    -------
    True if truss.solution comes from the method of sections.
    """
    return truss.solution is not None and truss.solution["method"] == "method_of_sections"


# ---- the cut ----

def play_cut(scene, truss):
    """Cut the truss: the cut line, the other piece fades, the forces at the cut appear.

    Parameters
    ----------
    scene
        The scene to play in.
    truss
        The solved truss, on screen with its reaction arrows (after play_reaction).

    Raises
    ------
    RuntimeError
        If the truss is not on screen, not solved with the method of
        sections, or its reactions are not shown.
    """
    show_changes(scene, truss)
    require(_solved_by_sections(truss),
             "solve the truss first: truss.solve('method_of_sections', cut_members, part_nodes)")
    require(truss.reaction_arrows, "call play_reaction first: the equations use the support reactions")

    part_nodes = set(truss.solution["part_nodes"])

    # if the force list of step 4 would lie on the truss, the truss moves left now, before
    # the cut is drawn (a list of the same size stands in for it)
    numbers = [truss.member_number(index) for index in truss.solution["member_forces"]]
    stand_in = VGroup(MathTex(r"\text{Cut through }" + ",\\ ".join(f"N_{{{number}}}" for number in numbers)),
                      *[MathTex(fr"N_{{{number}}} = ?") for number in numbers])
    moved = play_room_for_list(scene, truss, stand_in.arrange(DOWN, aligned_edge=LEFT).scale(EQUATION_SCALE))

    # ---- 1. the cut line ----
    cut_line = truss.section_cut(truss.solution["cut_members"])

    # keep the unbroken line for checking labels, as the dashes are separate pieces
    cut_path = cut_line.path
    cuts = truss._cut_geometry(cut_line.members, part_nodes)
    scene.play(Create(cut_line))

    # ---- 2. the other piece fades; the cut members are shown up to the cut ----
    away = []
    for index, line in enumerate(truss.member_lines):
        member = truss.model.members[index]
        outside = member["start"] not in part_nodes and member["end"] not in part_nodes
        if index in cuts or outside:
            away.append(line)

    away += [dot for name, dot in truss.node_dots.items() if name not in part_nodes]
    away += [label for name, label in truss.node_names.items() if name not in part_nodes]
    away += [arrow for name, parts in truss.load_arrows.items() if name not in part_nodes for arrow in parts.values()]
    for name, arrows_at_node in truss.reaction_arrows.items():
        if name not in part_nodes:
            away += list(arrows_at_node.values())

    halves = {index: Line(cut["inside_point"], cut["cut_point"], color=truss.member_lines[index].get_color())
              for index, cut in cuts.items()}
    scene.play(*[mobject.animate.set_opacity(CUT_AWAY_OPACITY) for mobject in away],
               *[FadeIn(half) for half in halves.values()])

    # ---- 3. the forces at the cut, pointing away from our piece (tension assumed) ----
    forces = truss.cut_forces(cut_line, part_nodes)
    arrows, names = forces.arrows, forces.names

    # labels in the way of the new arrows and names step aside
    label_moves = truss.label_moves_at_joint(None, list(arrows.values()), list(names.values()))
    scene.play(*[GrowArrow(arrow) for arrow in arrows.values()],
               *[Write(name) for name in names.values()],
               *[part.animate.shift(shift) for part, shift in label_moves])

    # ---- 4. the list of the three unknown forces, top right ----
    numbers = [truss.member_number(index) for index in cuts]
    title = MathTex(r"\text{Cut through }" + ",\\ ".join(f"N_{{{number}}}" for number in numbers))
    rows = {index: MathTex(fr"N_{{{truss.member_number(index)}}} = ?") for index in cuts}
    force_list = VGroup(title, *rows.values()).arrange(DOWN, aligned_edge=LEFT)

    # the size of every equation
    list_scale = EQUATION_SCALE
    force_list.scale(list_scale)
    place_equations(truss, force_list)
    backdrop = equation_backdrop(force_list)

    scene.play(FadeIn(backdrop), FadeIn(force_list))

    # kept on the truss for the next steps and for play_uncut ("moved": play_uncut moves the
    # truss back, as the list stays until then)
    truss.cut_parts = {"cuts": cuts, "cut_line": cut_line, "cut_path": cut_path, "away": away, "halves": halves,
                       "arrows": arrows, "names": names, "label_moves": label_moves,
                       "force_list": force_list, "rows": rows, "list_scale": list_scale, "backdrop": backdrop,
                       "moved": moved}


def play_uncut(scene, truss):
    """Undo the cut: the other piece comes back, the cut line, forces and list go.

    Parameters
    ----------
    scene
        The scene to play in.
    truss
        The truss, after play_cut.

    Raises
    ------
    RuntimeError
        If the truss was not cut (play_cut).
    """
    parts = getattr(truss, "cut_parts", None)
    require(parts is not None, "call play_cut first: there is no cut to undo")

    # move the labels back first, then bring back the other piece; doing both at once would
    # keep the labels faded
    scene.play(FadeOut(parts["cut_line"], *parts["halves"].values(), *parts["arrows"].values(),
                       *parts["names"].values(), parts["force_list"], parts["backdrop"]),
               *[part.animate.shift(-shift) for part, shift in parts["label_moves"]])
    if parts["away"]:
        scene.play(*[mobject.animate.set_opacity(1) for mobject in parts["away"]])

    truss.cut_parts = None

    # the truss goes back to where it was, if it moved for the cut's list
    if parts["moved"]:
        play_full_screen(scene, truss)


# ---- one cut member ----

def play_section_step(scene, truss, member_index):
    """Find the force of one cut member on screen, with its Ritter point or a force sum.

    Parameters
    ----------
    scene
        The scene to play in.
    truss
        The cut truss (after play_cut).
    member_index
        The cut member to find.

    Raises
    ------
    RuntimeError
        If the truss was not cut (play_cut).
    ValueError
        If member_index is not one of the cut members.

    Examples
    --------
    play_section_step(self, truss, 4)
    """
    parts = getattr(truss, "cut_parts", None)
    require(parts is not None, "call play_cut first: the step needs the cut")

    steps = {step["member"]: step for step in truss.solution["steps"]}
    if member_index not in steps:
        raise ValueError(f"member {member_index} is not a cut member; the cut members are {list(steps)}")

    step = steps[member_index]
    others = [index for index in truss.solution["cut_members"] if index != member_index]

    arrows, names = parts["arrows"], parts["names"]

    # ---- 1. the force we look for lights up ----
    scene.play(Indicate(arrows[member_index]), Indicate(names[member_index]))

    # ---- 2. why the other two drop out: they pass through R, or they are parallel ----
    helpers = []
    label_moves = []
    if step["equation"] == "moment":
        # the other two members, extended to R as dashed lines: their forces pass through R
        ritter = truss.ritter_point(*others, avoid_lines=[*arrows.values(), parts["cut_path"]],
                                    avoid_texts=[*names.values()])
        helpers = [ritter]

        # a label on the way to R steps aside
        label_moves = truss.label_moves_at_joint(None, [*ritter.helper_paths, *arrows.values(), parts["cut_path"]],
                                                 [ritter.dot, ritter.label, *names.values()])
        scene.play(*[Create(line) for line in ritter.helper_lines], FadeIn(ritter.dot), Write(ritter.label),
                   *[part.animate.shift(shift) for part, shift in label_moves])
    else:
        scene.play(*[Indicate(arrows[index], color=RITTER_COLOR) for index in others])

    scene.play(*[arrows[index].animate.set_opacity(0.3) for index in others],
               *[names[index].animate.set_opacity(0.3) for index in others])

    # ---- 3. the equation below the force list: first with symbols, then with numbers ----
    # on one line; a long one moves left onto a dark panel
    equation = MathTex(section_equation(truss, member_index)).scale(parts["list_scale"])
    values = MathTex(section_equation(truss, member_index, values=True)).scale(parts["list_scale"])
    both = VGroup(equation, values)
    wider = max(equation, values, key=lambda mobject: mobject.width)
    place_equations(truss, wider, below=parts["force_list"])
    equation.move_to(wider, aligned_edge=LEFT)
    values.move_to(wider, aligned_edge=LEFT)
    equation_panel = equation_backdrop(both)

    # a label under the equation steps aside while it is shown; step 5 brings it back
    equation_moves = truss.label_moves_at_joint(None, [], [wider])
    label_moves = label_moves + equation_moves
    scene.play(FadeIn(equation_panel), FadeIn(equation), *[part.animate.shift(shift) for part, shift in equation_moves])
    if equation.tex_string != values.tex_string:
        scene.wait(EQUATION_SYMBOLS_PAUSE)
        scene.play(Transform(equation, values), run_time=EQUATION_VALUES_RUN_TIME)

    # ---- 4. the result: the "?" turns into the value, the member is known ----
    row = parts["rows"][member_index]
    N = truss.solution["member_forces"][member_index]
    new_row = MathTex(fr"N_{{{truss.member_number(member_index)}}} = " + truss.format_force(N))
    new_row.scale(parts["list_scale"]).move_to(row, aligned_edge=LEFT)
    scene.play(Transform(row, new_row), parts["halves"][member_index].animate.set_color(SOLVED_MEMBER_COLOR))
    scene.wait()

    # ---- 5. clean up for the next member ----
    scene.play(FadeOut(equation_panel), FadeOut(equation, *helpers),
               *[arrows[index].animate.set_opacity(1) for index in others],
               *[names[index].animate.set_opacity(1) for index in others],
               *[part.animate.shift(-shift) for part, shift in label_moves])


# ---- the equations ----

def section_equation_terms(truss, member_index):
    r"""Collect the terms of the equation that gives one cut member's force.

    Moment terms are (sign, symbol, value, arm, arm_name); force-sum terms are
    (factor, symbol, value). The unknown N has value None.

    Parameters
    ----------
    truss
        The truss solved with the method of sections.
    member_index
        The cut member.

    Returns
    -------
    (kind, title, terms): kind is "moment" or "force sum", title the LaTeX of the
    sum, e.g. r"\sum M_R" or r"\sum F_y".

    Examples
    --------
    Pratt bridge, member 1 (R at (3, 3)):
        ("moment", r"\sum M_R", [(-1, "L0_x", "4.00", 3.0, "L0_x"),
                                  (-1, "L0_y", "14.00", 3.0, "L0_y"),
                                  (1, "N_{2}", None, 3.0, "N_{2}")])
    """
    model = truss.model
    solution = truss.solution
    step = {s["member"]: s for s in solution["steps"]}[member_index]
    part_nodes = solution["part_nodes"]
    reactions = solution["reactions"]

    # the known forces on our piece (loads and reactions) at their nodes, with their names
    known = []
    for node_name in part_nodes:
        node = model.get_node(node_name)
        if node_name in model.loads:
            Fx, Fy = model.loads[node_name]["Fx"], model.loads[node_name]["Fy"]
            known.append((node["x"], node["y"], Fx, Fy, *load_terms(Fx, Fy, node_name, truss.force_unit)))
        if node_name in reactions:
            support = model.supports[node_name]
            Rx, Ry = reactions[node_name]["Rx"], reactions[node_name]["Ry"]
            if support["kind"] == "roller" and support.get("angle", 0) % 360 != 0:
                known.append((node["x"], node["y"], Rx, Ry, *external_force_terms(Rx, Ry, node_name, truss.force_unit)))
            else:
                known.append((node["x"], node["y"], Rx, 0, *external_force_terms(Rx, 0, f"{node_name}_x", truss.force_unit)))
                known.append((node["x"], node["y"], 0, Ry, *external_force_terms(0, Ry, f"{node_name}_y", truss.force_unit)))

    # the unknown force: at its node in our piece, pointing outwards (tension)
    member = model.members[member_index]
    inside = member["start"] if member["start"] in part_nodes else member["end"]
    cos_u, sin_u = member_direction_from_node(model, member_index, inside)
    x_in, y_in = model.get_node(inside)["x"], model.get_node(inside)["y"]
    name = f"N_{{{truss.member_number(member_index)}}}"

    if step["equation"] == "moment":
        x_r, y_r = step["ritter_point"]
        terms = moment_terms(known, (x_r, y_r))
        # the lever arm of the unknown force
        lever = (x_in - x_r) * sin_u - (y_in - y_r) * cos_u
        terms.append((1 if lever > 0 else -1, name, None, abs(lever), name))
        return "moment", r"\sum M_R", terms

    # a force sum across the two parallel members
    other = [index for index in solution["cut_members"] if index != member_index][0]
    cos_p, sin_p = model.member_direction(other)
    perp_x, perp_y = -sin_p, cos_p

    # turned so the sum reads like a normal sum in y (or x)
    if perp_y < -1e-9 or (is_zero(perp_y) and perp_x < 0):
        perp_x, perp_y = -perp_x, -perp_y

    terms = []
    for x, y, Fx, Fy, x_term, y_term in known:
        # a sum along y (or x) takes each force's y (or x) part
        if is_zero(perp_x):
            terms.append(y_term)
        elif is_zero(perp_y):
            terms.append(x_term)
        else:
            terms.append((Fx * perp_x + Fy * perp_y, None))

    # a sloped unknown member gets its cos or sin, as in the joint equations
    sloped_member = angle_terms(cos_u, sin_u, name)
    if sloped_member and is_zero(perp_x):
        terms.append(sloped_member[1])
    elif sloped_member and is_zero(perp_y):
        terms.append(sloped_member[0])
    else:
        terms.append((cos_u * perp_x + sin_u * perp_y, name))

    if is_zero(perp_x):
        title = r"\sum F_y"
    elif is_zero(perp_y):
        title = r"\sum F_x"
    else:
        title = r"\sum F_\perp"

    return "force sum", title, terms


def section_equation(truss, member_index, values=False):
    r"""Write the equation for one cut member as LaTeX, e.g. r"\sum M_R: -L0_y\cdot 3.00 + ... = 0".

    Terms with a force or lever arm of about 0 are left out.

    Parameters
    ----------
    truss
        The truss solved with the method of sections.
    member_index
        The cut member.
    values
        False writes the symbols of the known forces, True their values.

    Returns
    -------
    The equation as a LaTeX string for MathTex, with its title.
    """
    kind, title, terms = section_equation_terms(truss, member_index)
    prefix = r"\textstyle" + title + r":\quad "

    if kind == "force sum":
        return prefix + format_equation(terms, values)

    return prefix + format_moment_equation(terms, values, units=values)

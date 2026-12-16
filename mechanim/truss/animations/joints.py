"""Method of joints, animated step by step for a solved Truss.

play_method_of_joints solves the truss and plays it all. Order: system ->
determinacy -> reactions -> zero-force members -> joints -> summary.
"""

import numpy as np

from manim import *
from ..maths.common import member_direction_from_node, members_at_node
from ..drawing.equations import direction_terms, format_equation, known_external_terms, value_text
from .helpers import (require, is_on_screen, show_changes, place_equations, equation_backdrop, play_room_on_right,
                      play_room_for_list, play_make_room_for_equations, play_full_screen, list_room, fitting_equation, zero_force_list, removed_members)
from .basics import play_system, play_reaction, play_determinacy, play_summary
from ...style import *


def play_method_of_joints(scene, truss):
    """Solve the truss with the method of joints and play the whole solution, step by step.

    Do not add the truss to the scene before: it appears piece by piece.

    Parameters
    ----------
    scene
        The scene to play in (self inside construct).
    truss
        The truss, not yet on screen.

    Raises
    ------
    RuntimeError
        If the truss is already on screen (e.g. after play_system).

    Examples
    --------
    play_method_of_joints(self, truss)
    """
    # checked first, so the user gets a clear message instead of an error deep inside
    require(not is_on_screen(scene, truss),
            "the truss is already on screen: play_method_of_joints lets it appear itself, so do not "
            "call play_system before (or fade the truss out first: self.play(FadeOut(truss)))")
    truss.solve("method_of_joints")

    # the real truss appears (bars, joints, supports, loads)
    play_system(scene, truss)

    # room for the lists once, for all steps: each step then leaves the truss there, so it
    # does not move back and forth between them
    play_make_room_for_equations(scene, truss)

    # determinacy check on screen (m + r = 2k): first, as it says whether the method works
    play_determinacy(scene, truss)

    # free-body diagram: bars become lines, supports become reaction arrows
    play_reaction(scene, truss, show_steps=True)

    # zero-force members
    play_zero_force_members(scene, truss)

    # joint by joint, in the order the solver solved them
    play_joints(scene, truss)

    # the summary table needs the right side; a truss below the lists moves left now
    play_room_on_right(scene, truss)

    # all member forces in a table, with a legend and the zero-force members
    play_summary(scene, truss)


# ---- checks: each play_ function first checks that what it needs is there ----

def _require_ready_for_joints(scene, truss):
    """The checks of play_joint / play_joints: on screen, solved, reactions shown.

    Parameters
    ----------
    scene
        The scene.
    truss
        The truss.

    Raises
    ------
    RuntimeError
        If one of them is missing.
    """
    show_changes(scene, truss)
    require(truss.solution is not None and truss.solution["method"] == "method_of_joints",
             "solve the truss first: truss.solve('method_of_joints')")
    require(truss.reaction_arrows, "call play_reaction first: the joint equations use the support reactions")


# ---- zero-force members ----

# why a rule makes a member zero, as shown on screen (on the line of its joint)
ZERO_FORCE_REASONS = {
    "two members": "Unloaded, only two members",
    "third member": "Unloaded, two members in line",
    "last member": "Unloaded, only this member left",
    "force along member": "Two members, the force acts along one",
}


def play_zero_force_members(scene, truss, take_out=True):
    """Find the zero-force members on screen and take them out of the calculation.

    They are listed top right, then fade out. Plays nothing if there are none.

    Parameters
    ----------
    scene
        The scene to play in.
    truss
        The truss on screen (solved or not: only its support reactions are calculated).
    take_out
        True fades the members and the list out at the end (before the
        joints); False keeps both on screen, e.g. when the zero-force members are
        the whole question.

    Raises
    ------
    RuntimeError
        If the truss is not on screen or still shows its bars.
    """
    show_changes(scene, truss)
    require(not truss.shows_bars(), "call play_view(..., 'abstract') (or play_reaction) first: the zero-force members "
                                     "are marked on the lines of the model, the bars would hide them")

    zero_force_members = zero_force_list(truss)
    if not zero_force_members:
        return

    # one row per joint and rule, in the order they were found; a joint can come back later
    # with another rule
    members_at_joint = {}
    for zero in zero_force_members:
        members_at_joint.setdefault((zero["node"], zero["rule"]), []).append(zero)

    # laid out like the support reactions: a plain title, then one line per joint with the
    # reason and its result behind it; without room beside it, the result goes under the
    # reason (and the reason under the joint), so the text keeps its size
    title = Tex("Zero-force members")
    width = list_room(truss)[0] / EQUATION_SCALE
    rows = []
    row_lines = []
    for (node_name, rule), zeros in members_at_joint.items():
        names = " = ".join(f"N_{{{truss.member_number(zero['member'])}}}" for zero in zeros)
        reason_text = ZERO_FORCE_REASONS[rule].lower()
        reason = MathTex(fr"\text{{Joint {node_name}:}}\quad \text{{{reason_text}}}")
        if reason.width > width:
            reason = VGroup(MathTex(fr"\text{{Joint {node_name}:}}"), MathTex(fr"\text{{{reason_text}}}"))
            reason.arrange(DOWN, buff=0.15, aligned_edge=LEFT)

        result = MathTex(r"\Rightarrow\ " + names + " = 0")
        if reason.width + 0.5 + result.width <= width:
            row_lines.append(VGroup(reason, result).arrange(RIGHT, buff=0.5))
        else:
            row_lines.append(VGroup(reason, result).arrange(DOWN, buff=0.15, aligned_edge=LEFT))
            result.shift(RIGHT * 0.5)

        lines = [truss.member_lines[zero["member"]] for zero in zeros]
        rows.append((reason, result, lines))

    # the same place and size as the force list of the joints
    zero_list = VGroup(title, *row_lines).arrange(DOWN, aligned_edge=LEFT).scale(EQUATION_SCALE)
    moved = play_room_for_list(scene, truss, zero_list)
    backdrop = equation_backdrop(zero_list)

    scene.play(FadeIn(backdrop), FadeIn(title))

    # in the order the rules found them: the reason, then the members turn pink with the result
    for reason, result, lines in rows:
        scene.play(FadeIn(reason))
        scene.play(*[line.animate.set_color(ZERO_FORCE_COLOR) for line in lines], FadeIn(result))
        scene.play(*[Indicate(line, color=ZERO_FORCE_COLOR) for line in lines])

    scene.wait()

    if not take_out:
        return

    # taken out: faded, not deleted, so the truss still looks complete
    removed_lines = [truss.member_lines[index] for index in removed_members(truss)]
    scene.play(*[line.animate.set_opacity(REMOVED_MEMBER_OPACITY) for line in removed_lines],
               FadeOut(backdrop), FadeOut(zero_list))

    # the truss goes back to where it was, if it moved for the list (with take_out=False the
    # list stays, and the truss beside it)
    if moved:
        play_full_screen(scene, truss)


# ---- joints ----

def joint_equation_terms(truss, node_name):
    r"""Collect the terms of sum F_x = 0 and sum F_y = 0 at one joint.

    Members are assumed in tension; zero-force members are left out.

    Parameters
    ----------
    truss
        A truss solved with the method of joints.
    node_name
        The joint.

    Returns
    -------
    (x_terms, y_terms); each term is (factor, symbol, value) for
    format_equation: the first row of the equation shows the symbol, the
    second the value put in (None for a force that is still unknown).
    factor is +1, -1 or 0 (the direction). A member is N_i (tension
    assumed), a load F_C, a reaction A_x / A_y as drawn (its size, the
    sign gives its direction). A sloped force is written with the cos /
    sin of its angle, so the students see what it is multiplied by.

    Examples
    --------
    Joint B of a triangle, N_3 known from joint A, load F_B = 500 to the left:
        >>> x_terms, y_terms = joint_equation_terms(truss, "B")
        >>> x_terms
        [(-1, 'N_{2}\\cdot\\cos 45^\\circ', None), (-1, 'N_{3}', '5.00'),
         (-1, 'F_{B}', '500.00')]
    """
    x_terms = []
    y_terms = []

    # each member's force times its direction, seen from this joint; members solved at an
    # earlier joint are known, so their value is put in
    steps = {step["node"]: step for step in truss.solution["steps"]}
    solved_here = steps[node_name]["solved_forces"] if node_name in steps else {}
    removed = removed_members(truss)
    for member_index in members_at_node(truss.model, node_name):
        if member_index in removed:
            continue
        cos, sin = member_direction_from_node(truss.model, member_index, node_name)
        name = f"N_{{{truss.member_number(member_index)}}}"
        known = None if member_index in solved_here else value_text(truss.solution["member_forces"][member_index], truss.force_unit)
        x_term, y_term = direction_terms(cos, sin, name, known)
        x_terms.append(x_term)
        y_terms.append(y_term)

    # the load and the support reaction at this joint, if there are any
    load_x, load_y = known_external_terms(truss.model, truss.solution["reactions"], node_name, truss.force_unit)
    return x_terms + load_x, y_terms + load_y


def play_joints(scene, truss):
    """Go through all joints in solver order and solve each one on screen (play_joint).

    Parameters
    ----------
    scene
        The scene to play in.
    truss
        The solved truss, already on screen with its reaction arrows (after
        play_reaction).

    Raises
    ------
    RuntimeError
        If the truss is not on screen, not solved, or its reactions are
        not shown.
    """
    _require_ready_for_joints(scene, truss)

    # one joint at a time, in the order the solver solved them
    for step in truss.solution["steps"]:
        play_joint(scene, truss, step["node"])


def play_joint(scene, truss, node_name):
    """Solve one joint on screen, e.g. only the joints a lecture needs.

    The joints can be shown in any choice and order.

    Parameters
    ----------
    scene
        The scene to play in.
    truss
        The solved truss, already on screen with its reaction arrows (after
        play_reaction).
    node_name
        The joint, e.g. "A"; one of the joints in truss.solution["steps"].

    Raises
    ------
    RuntimeError
        If the truss is not on screen, not solved, or its reactions are
        not shown.
    ValueError
        If the joint is not one the method of joints solves.

    Examples
    --------
    play_joint(self, truss, "A")   # only joint A, then the lecturer explains
    play_joint(self, truss, "C")
    """
    _require_ready_for_joints(scene, truss)

    # the step of this joint: which members are solved here
    steps = {step["node"]: step for step in truss.solution["steps"]}
    if node_name not in steps:
        raise ValueError(f"joint '{node_name}' is not solved on its own; the joints in solving "
                         f"order are {list(steps)}")

    # the members solved at this joint, unknown until now
    solved_forces = steps[node_name]["solved_forces"]
    # the members meeting here (solved here or earlier); the zero-force members are out of
    # the calculation (play_zero_force_members)
    attached_members = [index for index in members_at_node(truss.model, node_name)
                        if index not in removed_members(truss)]

    # the force list of step 4 (not shown yet); if it would lie on the truss, the truss
    # moves left now, before anything is drawn on it
    joint_forces, force_labels, equations, equation_values, results = _force_list(
        truss, node_name, attached_members, solved_forces)
    moved = play_room_for_list(scene, truss, VGroup(joint_forces, equation_values, *results.values()))

    # ---- 1. highlight the joint ----
    circle = truss.highlight_joint(node_name)
    scene.play(Create(circle))

    # ---- 2. cut the joint free: everything not at this joint goes pale ----
    # step 6 uses the same list to undo it
    mobjects_to_dim = _everything_but_joint(truss, node_name, attached_members)

    # only play if there is something to dim, as playing nothing is an error
    if mobjects_to_dim:
        scene.play(*[mobject.animate.set_opacity(0.3) for mobject in mobjects_to_dim])

    # ---- 3. force arrows at the joint, each with its short name ----
    force_arrows, force_names = _force_arrows(truss, node_name, attached_members)

    # the dark panel behind the list, as big as the list gets
    backdrop = equation_backdrop(VGroup(joint_forces, equation_values, *results.values()))

    # the labels at this joint step aside if an arrow, a name or the panel lies on them;
    # they come back in step 6
    label_moves = truss.label_moves_at_joint(node_name, force_arrows, [*force_names, backdrop])

    scene.play(*[GrowArrow(arrow) for arrow in force_arrows],
               *[Write(name_label) for name_label in force_names],
               *[part.animate.shift(shift) for part, shift in label_moves])

    # ---- 4. force list (top right): which forces are known, which are unknown ----
    # written step by step, like on paper: what is known, the equations with symbols, then
    # with numbers
    scene.play(FadeIn(backdrop), FadeIn(VGroup(joint_forces[0], *force_labels.values())))
    scene.play(FadeIn(equations))
    changes = [Transform(symbols, values) for symbols, values in zip(equations, equation_values)
               if symbols.tex_string != values.tex_string]
    if changes:
        scene.wait(EQUATION_SYMBOLS_PAUSE)
        scene.play(*changes, run_time=EQUATION_VALUES_RUN_TIME)

    # ---- 5. result: mark each member as known, and turn its "?" into the value ----
    # the value is only shown in the list, not on the truss, to avoid crowding; tension and
    # compression colours come in the summary
    for member_index, N in solved_forces.items():
        line = truss.member_lines[member_index]
        color = SOLVED_MEMBER_COLOR

        # the "?" row is reshaped into its result and stays in the list, so step 6 still
        # removes it
        scene.play(line.animate.set_color(color), Transform(force_labels[member_index], results[member_index]))

    # give the viewer time to look at the result
    scene.wait()

    # ---- 6. clean up: undo the dimming and remove the joint's helpers ----
    # only the "known" mark on the members stays; all in one smooth step, so the list does
    # not vanish first and the truss light up after it. A dimmed part that also moves back
    # would get two animations at once, so it lights up afterwards
    labels_back = [part.animate.shift(-shift) for part, shift in label_moves]
    moving = {id(sub) for part, _ in label_moves for sub in part.get_family()}
    light_now = [mobject for mobject in mobjects_to_dim
                 if not any(id(sub) in moving for sub in mobject.get_family())]
    light_later = [mobject for mobject in mobjects_to_dim if mobject not in light_now]
    scene.play(*labels_back, *[mobject.animate.set_opacity(1) for mobject in light_now],
               FadeOut(circle), FadeOut(*force_arrows),
               FadeOut(*force_names), FadeOut(backdrop), FadeOut(joint_forces))
    if light_later:
        scene.play(*[mobject.animate.set_opacity(1) for mobject in light_later])

    # the truss goes back to where it was, if it moved for the list
    if moved:
        play_full_screen(scene, truss)


def _everything_but_joint(truss, node_name, attached_members):
    """Return everything that does not belong to the joint, to dim it (step 2).

    Parameters
    ----------
    truss
        The truss on screen.
    node_name
        The joint that is cut free.
    attached_members
        The indices of the members at that joint.

    Returns
    -------
    The list of mobjects: other members, other node dots, and the load and
    reaction arrows at other nodes.
    """
    mobjects_to_dim = []

    # members that do not meet at this joint, except the zero-force members, which must stay
    # faded
    removed = removed_members(truss)
    for index, line in enumerate(truss.member_lines):
        if index not in attached_members and index not in removed:
            mobjects_to_dim.append(line)

    # dots of the other nodes
    for name, dot in truss.node_dots.items():
        if name != node_name:
            mobjects_to_dim.append(dot)
            if name in truss.node_names:
                mobjects_to_dim.append(truss.node_names[name])

    # load arrows at other nodes
    for name, parts in truss.load_arrows.items():
        if name != node_name:
            mobjects_to_dim.extend(parts.values())

    # reaction arrows at other nodes
    for name, arrows_at_node in truss.reaction_arrows.items():
        if name != node_name:
            mobjects_to_dim.extend(arrows_at_node.values())

    return mobjects_to_dim


def _force_arrows(truss, node_name, attached_members):
    """Return a force arrow and a name label for each member at the joint (step 3).

    The arrows point away from the joint = tension assumed (a negative
    result then means compression).

    Parameters
    ----------
    truss
        The truss on screen.
    node_name
        The joint.
    attached_members
        The indices of the members at that joint.

    Returns
    -------
    (force_arrows, force_names): two lists, not added to anything.
    """
    joint_point = truss.node_dots[node_name].get_center()

    direction_of_member = {}
    for member_index in attached_members:
        cos, sin = member_direction_from_node(truss.model, member_index, node_name)
        direction_of_member[member_index] = np.array([cos, sin, 0])

    force_arrows = []
    for member_index in attached_members:
        direction = direction_of_member[member_index]

        # start at the circle's edge, so the arrow does not cover the dot
        start = joint_point + 0.3 * direction
        end = start + 0.8 * direction

        # no gap: otherwise the arrow is shortened at both ends
        force_arrows.append(Arrow(start, end, buff=0, color=WHITE))

    # a name must not touch any arrow or the names placed before it; the load and reaction
    # labels step aside for it later
    truss_arrows = [*truss.all_load_arrows(), *truss.all_reaction_arrows()]
    truss_labels = []

    force_names = []
    for member_index, arrow in zip(attached_members, force_arrows):
        direction = direction_of_member[member_index]

        # only the name here, as there is no room for values around a joint (they go in the
        # force list)
        name_label = MathTex(fr"N_{{{truss.member_number(member_index)}}}").scale(TRUSS_LABEL_SCALE)

        # first choice: beside the arrow's middle, on the side away from the joint's other
        # arrows, so two names never meet
        side = rotate_vector(direction, PI / 2)
        # start from zero, as a joint can have only this one member left
        other_arrows = sum((direction_of_member[index] for index in attached_members if index != member_index),
                           np.zeros(3))
        if np.dot(side, other_arrows) > 0:
            side = -side

        # then the other side, then beside the tip, then beyond it; the first free spot
        # wins, else the least crowded one
        spots = [(arrow.get_center(), side), (arrow.get_center(), -side),
                 (arrow.get_end(), side), (arrow.get_end(), -side), (arrow.get_end(), direction)]
        truss.place_on_best_spot(name_label, spots, [*force_arrows, *truss_arrows], [*truss_labels, *force_names])
        force_names.append(name_label)

    return force_arrows, force_names


def _force_list(truss, node_name, attached_members, solved_forces):
    """Build the force list of one joint, top right (step 4); nothing is played.

    Parameters
    ----------
    truss
        The solved truss.
    node_name
        The joint.
    attached_members
        The indices of the members at that joint.
    solved_forces
        {member index: N} of the members solved at this joint.

    Returns
    -------
    (joint_forces, force_labels, equations, equation_values, results):
    joint_forces is the whole list (title first), force_labels is
    {member index: its row}; equations are the two equations with the
    symbols of the known forces, equation_values the same with their values
    put in (not in the list: the symbols turn into them), and results is
    {member index: its row with the value}, in the place of its "?" row
    (step 5 turns the one into the other).
    """
    joint_title = Tex(f"Joint {node_name}")

    force_labels = {}
    for member_index in attached_members:
        if member_index in solved_forces:
            # solved here, so still unknown at this moment
            label_force = MathTex(fr"N_{{{truss.member_number(member_index)}}} = ?")
        else:
            # solved at an earlier joint, so already known here
            known_N = truss.solution["member_forces"][member_index]
            label_force = MathTex(fr"N_{{{truss.member_number(member_index)}}} = " + truss.format_force(known_N),
                                  r"\quad \text{(known)}")
        force_labels[member_index] = label_force

    # the two equilibrium equations below the forces: first with symbols, then with numbers;
    # in the small sum sign of running text
    x_terms, y_terms = joint_equation_terms(truss, node_name)
    titles_and_terms = [(r"\textstyle\sum F_x:\quad ", x_terms), (r"\textstyle\sum F_y:\quad ", y_terms)]
    width = list_room(truss)[0]
    pairs = [fitting_equation(title, format_equation(terms), format_equation(terms, values=True), width)
             for title, terms in titles_and_terms]
    equations = VGroup(*[symbols for symbols, _ in pairs])
    equation_values = VGroup(*[values for _, values in pairs])

    # arranged together, so the equations line up with the forces; each equation gets room
    # for its wider form
    wider = VGroup(*[max(pair, key=lambda mobject: mobject.width) for pair in zip(equations, equation_values)])
    wider.arrange(DOWN, aligned_edge=LEFT)
    VGroup(joint_title, *force_labels.values(), wider).arrange(DOWN, aligned_edge=LEFT)
    for symbols, values, wide in zip(equations, equation_values, wider):
        symbols.move_to(wide, aligned_edge=LEFT)
        values.move_to(wide, aligned_edge=LEFT)

    # the rows with the values, each in the place of its "?" row
    results = {}
    for member_index, N in solved_forces.items():
        result = MathTex(fr"N_{{{truss.member_number(member_index)}}} = " + truss.format_force(N))
        results[member_index] = result.move_to(force_labels[member_index], aligned_edge=LEFT)

    joint_forces = VGroup(joint_title, *force_labels.values(), equations)

    # moved and scaled together with the values and results
    layout = VGroup(joint_forces, equation_values, *results.values())
    layout.scale(EQUATION_SCALE)

    # keep the left edge fixed, as a "?" turns into a wider value that grows to the right; a
    # list too wide moves left
    place_equations(truss, layout)

    return joint_forces, force_labels, equations, equation_values, results

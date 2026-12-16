"""Stability, animated for any truss: its degrees of freedom, and how a mechanism moves.

The maths is in maths/stability.py; this file only draws.
"""

import numpy as np

from manim import *
from ..maths.stability import count_determinacy, move_mechanism, mechanism_modes, prescribed_motion
from .helpers import (require, show_changes, is_on_screen, place_at_top, play_room_on_right, play_full_screen,
                      moving_copy, names_off_reactions, play_mechanism_motion, play_room_for_motion)
from ...style import *


# ---- degrees of freedom ----

def play_degrees_of_freedom(scene, truss):
    """Show where the degrees of freedom of a truss go: nodes, then supports, then members.

    Call it instead of play_system or after it. No text: add your own in the scene.

    Parameters
    ----------
    scene
        The scene to play in.
    truss
        The truss, not yet on screen or on screen (after play_system).

    Examples
    --------
    play_degrees_of_freedom(self, truss)
    play_determinacy(self, truss)
    """
    model = truss.model

    # already on screen: first show what was added or removed
    if is_on_screen(scene, truss):
        show_changes(scene, truss)

    # hidden for step 1: the members, the supports and the loads
    members = [part for part in [*truss.member_bars, *truss.member_lines] if part in truss.submobjects]
    supports = [symbol for symbol in truss.support_symbols.values() if symbol in truss.submobjects]
    loads = [arrow for arrow in truss.all_load_arrows() if arrow in truss.submobjects]
    hidden = [*members, *supports, *loads]
    for mobject in hidden:
        mobject.save_state()

    # two arrows per node, x and y (along and across the ground at a roller); the supports
    # take theirs in step 2
    # each arrow is dashed and starts just outside the node's ring: a way the node can move
    arrows, taken_by_supports = {}, []
    length = 0.9 * truss.symbol_scale
    for name in model.nodes:
        point = truss.node_position(name)
        support = model.supports.get(name)
        angle = np.radians(support.get("angle", 0)) if support and support["kind"] == "roller" else 0
        for along, direction in [(True, rotate_vector(RIGHT, angle)), (False, rotate_vector(UP, angle))]:
            arrow = DashedLine(point + 2 * TRUSS_RING_RADIUS * direction, point + length * direction,
                               color=FREEDOM_COLOR, dash_length=0.08, stroke_width=4)
            arrow.add_tip(tip_length=0.18, tip_width=0.18)
            arrows[(name, along)] = (arrow, direction)
            if support and (support["kind"] == "pin" or not along):
                taken_by_supports.append(arrow)

    # an arrow stays only if its node can still move that way after the members are in
    modes = mechanism_modes(model)
    free, locked = [], []
    for (name, _), (arrow, direction) in arrows.items():
        if arrow not in taken_by_supports:
            moves = any(abs(np.dot(mode[name], direction[:2])) > 1e-6 for mode in modes)
            (free if moves else locked).append(arrow)

    # what each support takes, written beside it
    taken = VGroup(*[MathTex("-2" if model.supports[name]["kind"] == "pin" else "-1", color=BLOCKED_COLOR)
                     .scale(TRUSS_LABEL_SCALE).next_to(symbol, DOWN, buff=0.1)
                     for name, symbol in truss.support_symbols.items() if symbol in supports])

    # ---- 1. only the nodes; their names step off the arrows (back at the end) ----
    if is_on_screen(scene, truss):
        scene.play(*[mobject.animate.set_opacity(0) for mobject in hidden])
    else:
        # not on screen yet: the truss starts as its nodes alone
        for mobject in hidden:
            mobject.set_opacity(0)
        nodes = [*truss.node_rings.values(), *truss.node_dots.values(), *truss.node_names.values()]
        for mobject in nodes:
            mobject.save_state()
            mobject.set_opacity(0)
        scene.add(truss)
        scene.play(*[Restore(mobject) for mobject in nodes])

    names_back = {name: label.get_center() for name, label in truss.node_names.items()}

    # also off the support's side, as the supports come in step 2
    name_moves = names_off_reactions(truss, [(arrow, arrow) for arrow, _ in arrows.values()], support_shown=True)
    if name_moves:
        scene.play(*name_moves)

    scene.play(LaggedStart(*[Create(arrow) for arrow, _ in arrows.values()], lag_ratio=0.05))
    scene.wait()

    # ---- 2. the supports take their arrows: red, crossed out, gone ----
    scene.play(*[Restore(symbol) for symbol in supports])
    if taken_by_supports:
        # a red cross over the middle of each arrow a support takes away
        crosses = []
        for arrow in taken_by_supports:
            middle = (arrow.get_start() + arrow.get_end()) / 2
            size = 0.14
            crosses.append(VGroup(Line(middle + size * UL, middle + size * DR, color=BLOCKED_COLOR, stroke_width=5),
                                  Line(middle + size * UR, middle + size * DL, color=BLOCKED_COLOR, stroke_width=5)))
        scene.play(*[arrow.animate.set_color(BLOCKED_COLOR) for arrow in taken_by_supports],
                   *[Create(cross) for cross in crosses], FadeIn(taken))
        scene.play(FadeOut(*taken_by_supports, *crosses))

    scene.wait()

    # ---- 3. the members take the rest: red, locked, gone; what is left can still move ----
    scene.play(*[Restore(member) for member in members], FadeOut(taken))
    if locked:
        # a small padlock (shackle on a body) on the middle of each arrow a member takes away
        locks = []
        for arrow in locked:
            body = RoundedRectangle(width=0.22, height=0.17, corner_radius=0.03, color=BLOCKED_COLOR,
                                    fill_color=BLOCKED_COLOR, fill_opacity=1, stroke_width=0)
            shackle = Arc(radius=0.07, start_angle=0, angle=PI, color=BLOCKED_COLOR, stroke_width=4)
            shackle.next_to(body, UP, buff=-0.01)
            locks.append(VGroup(shackle, body).move_to((arrow.get_start() + arrow.get_end()) / 2))
        scene.play(*[arrow.animate.set_color(BLOCKED_COLOR) for arrow in locked], *[FadeIn(lock) for lock in locks])
        scene.wait(0.5)
        scene.play(FadeOut(*locked, *locks))

    if free:
        scene.play(*[Indicate(arrow, color=FREEDOM_COLOR) for arrow in free])

    scene.wait(2)

    # ---- the truss as after play_system: loads back, names where they were ----
    scene.play(*([FadeOut(*free)] if free else []), *[Restore(arrow) for arrow in loads],
               *[label.animate.move_to(names_back[name]) for name, label in truss.node_names.items()])


# ---- mechanism ----

def play_move_node(scene, truss, node, dx=None, dy=None, run_time=1):
    """Move one node the way you prescribe; the rest of the truss follows, keeping every member's length.

    Only a mechanism can be moved. The move stays: the model gets the new positions.

    Parameters
    ----------
    scene
        The scene to play in.
    truss
        The truss, on screen (after play_system).
    node
        The node's name, e.g. "C".
    dx, dy
        How far it moves in x and in y, in metres (y up); None = it follows freely.
    run_time
        Seconds for the motion.

    Returns
    -------
    How far each node moved: {node name: (dx, dy)}, e.g. to show how far a roller rolled.

    Raises
    ------
    RuntimeError
        If the truss is not on screen.
    ValueError
        If the node does not exist, or the truss cannot move that way
        (it is rigid, or more is prescribed than it can do).

    Examples
    --------
    moves = play_move_node(self, truss, "C", dy=-0.1)
    moves["B"]      # how far the roller B rolled
    """
    drives = [(node, direction, amount) for direction, amount in [((1, 0), dx), ((0, 1), dy)] if amount is not None]
    require(drives, "say how far the node moves: dx, dy or both")
    return _play_prescribed_motion(scene, truss, drives, run_time)


def play_move_support(scene, truss, node, distance, run_time=1):
    """Roll a roller support along its ground; the rest of the truss follows, keeping every member's length.

    Only a roller can move; on a sloped ground it rolls along the slope.

    Parameters
    ----------
    scene
        The scene to play in.
    truss
        The truss, on screen (after play_system).
    node
        The node with the roller, e.g. "B".
    distance
        How far it rolls, in metres: positive to the right (along its ground),
        negative to the left.
    run_time
        Seconds for the motion.

    Returns
    -------
    How far each node moved: {node name: (dx, dy)}.

    Raises
    ------
    RuntimeError
        If the truss is not on screen.
    ValueError
        If there is no support at the node, it is a pin, or the truss
        cannot move that way (it is rigid).

    Examples
    --------
    play_move_support(self, truss, "B", 0.2)     # B 0.2 m to the right, C follows
    """
    support = truss.model.supports.get(node)
    if support is None:
        raise ValueError(f"there is no support at node '{node}'; supports are at {list(truss.model.supports)}")
    if support["kind"] != "roller":
        raise ValueError(f"the support at '{node}' is a {support['kind']}: it holds its node, only a roller moves")

    # the direction along its ground, turned by the support's angle
    angle = np.radians(support.get("angle", 0))
    return _play_prescribed_motion(scene, truss, [(node, (np.cos(angle), np.sin(angle)), distance)], run_time)


def _play_prescribed_motion(scene, truss, drives, run_time):
    """Play a prescribed motion (prescribed_motion) and leave the truss at its end.

    Parameters
    ----------
    scene, truss, run_time
        As in play_move_node.
    drives
        As for prescribed_motion.

    Returns
    -------
    How far each node moved: {node name: (dx, dy)} (only those that moved).
    """
    show_changes(scene, truss)
    model = truss.model
    path = prescribed_motion(model, drives)

    # first made smaller if the motion would leave the screen; it keeps that size after, as
    # the move stays
    play_room_for_motion(scene, truss, path)

    # a copy of what is on screen moves; the truss itself stays as it is
    moving, place = moving_copy(truss)
    progress = ValueTracker(0)

    def points():
        # between two computed positions; they are close, so the members keep their length
        s = progress.get_value() * (len(path) - 1)
        i = min(int(s), len(path) - 2)
        f = s - i
        return {name: (x + f * (path[i + 1][name][0] - x), y + f * (path[i + 1][name][1] - y))
                for name, (x, y) in path[i].items()}

    moving.add_updater(lambda mobject: place(points()))
    place(points())

    # remove the truss with all its parts, or loose pieces would stay on screen
    scene.remove(*truss.get_family())
    scene.add(moving)
    scene.play(progress.animate.set_value(1), run_time=run_time)
    moving.clear_updaters()

    # the truss itself takes the new positions: the model moves and the truss is drawn again
    # there (it looks like the copy, so the swap is not seen)
    moves = {}
    for name, (x, y) in path[-1].items():
        x0, y0 = path[0][name]
        if np.hypot(x - x0, y - y0) > 1e-9:
            model.move_node(name, x - x0, y - y0)
            moves[name] = (x - x0, y - y0)

    truss._redraw()

    # a roller that rolled has a long ground; it shrinks back before the swap instead of
    # jumping
    grounds = [(symbol.submobjects[-1], truss.support_symbols[name].submobjects[-1])
               for name, symbol in moving.supports.items()
               if name in moves and model.supports.get(name, {}).get("kind") == "roller"
               and name in truss.support_symbols]
    tidy_up = [Transform(long, short.copy()) for long, short in grounds]

    # the redrawn truss puts its names on their best spots now (e.g. a removed load freed
    # one); the copy's names glide there too, so they do not jump at the swap
    tidy_up += [label.animate.move_to(truss.node_names[name].get_center())
                for name, label in moving.names.items()
                if name in truss.node_names
                and np.linalg.norm(label.get_center() - truss.node_names[name].get_center()) > 1e-3]
    if tidy_up:
        scene.play(*tidy_up, run_time=0.5)

    scene.remove(moving)
    scene.add(truss)
    return moves


def play_mechanism(scene, truss, distance=None, run_time=3):
    """Let a mechanism move the way its load drives it, then go back.

    Every member keeps its length. Only the path is shown, not the speed.

    Parameters
    ----------
    scene
        The scene to play in.
    truss
        The truss, on screen (after play_system).
    distance
        How far the joint that moves the most travels, in metres; None =
        a quarter of the truss's size.
    run_time
        Seconds for the motion (going back takes half of it).

    Raises
    ------
    RuntimeError
        If the truss is not on screen or cannot move.
    """
    show_changes(scene, truss)
    motion = move_mechanism(truss.model, distance)
    require(motion["kind"] != "rigid", "the truss cannot move, it is not a mechanism: play_determinacy picks "
                                       "the right animation")

    moved = play_room_on_right(scene, truss)
    n = motion["degrees_of_freedom"]
    freedom = "1 degree of freedom" if n == 1 else f"{n} degrees of freedom"

    # the count m + r against 2k and the verdict, at the top beside the truss
    m, r, k = count_determinacy(truss.model)
    sign = "=" if m + r == 2 * k else ("<" if m + r < 2 * k else ">")
    panel = VGroup(MathTex(rf"m + r = {m} + {r} = {m + r} {sign} 2k = {2 * k}"),
                   MathTex(rf"\Rightarrow \text{{mechanism: {freedom}}}"))
    panel.arrange(DOWN, aligned_edge=LEFT).scale(EQUATION_SCALE)
    place_at_top(truss, panel)
    scene.play(FadeIn(panel))

    # the motion (or the arrows of a tiny one) and back; the truss itself does not change
    play_mechanism_motion(scene, truss, motion, run_time)
    scene.play(FadeOut(panel))

    # the truss goes back to where it was, if it moved for the panel
    if moved:
        play_full_screen(scene, truss)

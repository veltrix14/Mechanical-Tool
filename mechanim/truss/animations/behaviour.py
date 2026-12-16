"""How a truss behaves, animated for any truss: a failing member, a changing load.

Call them after play_system. Each works on a statically determinate truss, or
on one with one member too many. The maths is in maths/forces.py.
"""

import numpy as np

from manim import *
from ...loads import PointLoadArrow
from ..maths.stability import classify, equilibrium_matrix, move_mechanism
from ..maths.forces import member_forces, node_displacements, without_member
from .helpers import (require, show_changes, play_view, play_room_on_right, play_full_screen,
                      moving_copy, live_reactions, names_off_reactions, force_legend, live_member_forces,
                      force_label, set_force_value, on_screen_shift, play_mechanism_motion)
from ...style import *


# ---- a member fails ----

def play_member_failure(scene, truss, member, run_time=3):
    """Let one member fail and show what the truss does without it.

    Shown on the real truss (bars, supports), where it is on screen, with no text. If
    the truss is still rigid, the member that takes over the most flashes; if it can
    move, it collapses and comes back. At the end the member is back.

    Parameters
    ----------
    scene
        The scene to play in.
    truss
        The truss, on screen (after play_system).
    member
        The failing member, as its index or its two nodes, e.g. ("L1", "U2").
    run_time
        Seconds for the collapse (going back takes half of it).

    Raises
    ------
    RuntimeError
        If the truss is not on screen or cannot carry its load, or the
        truss without the member has more than one member too many.

    Examples
    --------
    play_member_failure(self, truss, ("L1", "U2"))
    """
    show_changes(scene, truss)
    model = truss.model
    if not isinstance(member, (int, np.integer)):
        member = model.member_index(*member)

    members = len(model.members)
    try:
        before = member_forces(model)
    except ValueError as error:
        raise RuntimeError(f"the failure cannot be shown: {error}")

    reduced = without_member(model, member)
    kind = classify(reduced)
    after = None
    if not kind["mechanisms"]:
        try:
            # back to the old member order; the failed member carries nothing
            after = np.insert(member_forces(reduced)[:members - 1], member, 0.0)
        except ValueError as error:
            raise RuntimeError(f"the failure cannot be shown: {error}")

    # ---- the real truss, where it is: no text, so no room is made for any ----
    # text on the members goes first (the numbers of a summary, force labels): the failure
    # is shown without text
    texts = [text for text in [*truss.member_numbers.values(), *truss.member_labels.values()]
             if text in truss.submobjects]
    if texts:
        scene.play(*[text.animate.set_opacity(0) for text in texts])
        truss.remove(*texts)

    # the real view also brings back the supports in place of any reaction arrows
    if not truss.shows_bars():
        play_view(scene, truss, "real")

    scene.wait()

    # ---- the member fails: it turns red, then fades out completely and slowly ----
    bar, line = truss.member_bars[member], truss.member_lines[member]

    # only its colours are kept to bring it back: the truss can change size in between (to
    # fit a collapse on screen), and the bar is moved with it
    fill, stroke = bar.get_fill_color(), bar.get_stroke_color()
    scene.play(bar.animate.set_fill(PURE_RED).set_stroke(PURE_RED), run_time=0.6)

    # its line under the bar goes too, or it would show through
    scene.play(bar.animate.set_fill(opacity=0).set_stroke(opacity=0), line.animate.set_stroke(opacity=0),
               run_time=1.5, rate_func=smooth)

    if after is not None:
        # ---- still rigid: the member that takes over the most force flashes ----
        growth = np.abs(after) - np.abs(before[:members])
        growth[member] = -np.inf
        most = int(np.argmax(growth))
        if growth[most] > 1e-9:
            scene.play(Indicate(truss.member_bars[most], color=YELLOW))

        scene.wait(2)
    else:
        # ---- a mechanism now: it collapses, falling faster and faster, and comes back ----
        play_mechanism_motion(scene, truss, move_mechanism(reduced), run_time,
                              rate_func=rate_functions.ease_in_quad, hidden_member=member)

    # ---- the member is back: it fades in slowly, already in its grey (not from red) ----
    bar.set_fill(fill, opacity=0).set_stroke(stroke, opacity=0)
    scene.play(bar.animate.set_fill(opacity=1).set_stroke(opacity=1), run_time=1.5, rate_func=smooth)
    line.set_stroke(opacity=1)


# ---- a load that changes ----

def play_deformation(scene, truss, node, to, run_time=2, views="both"):
    """Change the load at one node step by step and show how the truss answers.

    views="real": the real truss deforms (drawn larger than it is). views="abstract":
    the member forces and reactions change. views="both": one after the other.
    The model is not changed.

    Parameters
    ----------
    scene
        The scene to play in.
    truss
        The truss, on screen (after play_system).
    node
        The node whose load changes, e.g. "C".
    to
        The loads (Fx, Fy) it goes through, in order, e.g. [(0, -20), (0, -40)];
        one load as (Fx, Fy). It starts at the model's load at the node (0 if none).
    run_time
        Seconds for each change.
    views
        "both" (first "real", then "abstract"), "real" or "abstract".

    Raises
    ------
    RuntimeError
        If the truss is not on screen, the node does not exist, a view is
        unknown, or the truss cannot carry the loads (see member_forces).

    Examples
    --------
    play_deformation(self, truss, "C", to=[(0, -20), (0, -40), (0, -5)])
    play_deformation(self, truss, "C", to=(0, -30), views="abstract")
    """
    show_changes(scene, truss)
    model = truss.model
    require(node in model.nodes, f"there is no node '{node}'")
    require(views in ("both", "real", "abstract"), f'views can be "both", "real" or "abstract", not "{views}"')
    views = ["real", "abstract"] if views == "both" else [views]
    targets = [to] if np.ndim(to) == 1 else list(to)
    start = model.loads.get(node, {"Fx": 0, "Fy": 0})
    start = (start["Fx"], start["Fy"])
    others = {name: (load["Fx"], load["Fy"]) for name, load in model.loads.items() if name != node}
    stops = [start, *[(float(Fx), float(Fy)) for Fx, Fy in targets], start]

    # the forces at each stop; in between they change evenly, as statics is linear
    def solve(load):
        loads = dict(others)
        if np.hypot(*load) > 0:
            loads[node] = load

        return member_forces(model, loads)
    try:
        solutions = [solve(load) for load in stops]
    except ValueError as error:
        raise RuntimeError(f"the load change cannot be shown: {error}")

    stage = ValueTracker(0)

    def now():
        s = stage.get_value()
        k = min(int(s), len(stops) - 2)
        f = s - k
        load = (1 - f) * np.array(stops[k]) + f * np.array(stops[k + 1])
        return load, (1 - f) * solutions[k] + f * solutions[k + 1]

    # one scale for the load and reaction arrows, so a bigger force is a longer arrow; the
    # starting load keeps the arrow length it has on the truss
    own = list(truss.load_arrows.get(node, {}).values())
    first = next((stop for stop in stops if np.hypot(*stop) > 1e-12), (0, 1))
    reference = max(abs(first[0]), abs(first[1]))
    if own and np.hypot(*start) > 1e-12:
        scale = max(arrow.shaft.get_length() for arrow in own) / reference
    else:
        scale = truss.symbol_scale / reference

    # smaller if the largest force (load, other load or reaction, at any stop) would be
    # longer than LONGEST_FORCE_ARROW: capping only that arrow would make it look as large
    # as a smaller force
    _, unknowns = equilibrium_matrix(model)
    reaction_columns = [column for column, (what, *_) in enumerate(unknowns) if what == "reaction"]
    largest = max([np.max(np.abs(stop)) for stop in stops]
                  + [max(abs(Fx), abs(Fy)) for Fx, Fy in others.values()]
                  + [np.max(np.abs(solution[reaction_columns])) for solution in solutions if reaction_columns])
    if largest > 1e-12:
        scale = min(scale, LONGEST_FORCE_ARROW / largest)

    for view in views:
        stage.set_value(0)
        if view == "real":
            _play_deformation_real(scene, truss, node, stops, others, solve, scale, run_time)
            continue
        # room on the right for the colour key; the arrows keep their size, as the load arrow
        # is the measure for every force
        moved = play_room_on_right(scene, truss, shrink_symbols=False)
        _play_deformation_abstract(scene, truss, node, stops, solutions, others, now, stage, scale, run_time)

        # the truss goes back to where it was, if it moved for the colour key
        if moved:
            play_full_screen(scene, truss)


def _play_deformation_real(scene, truss, node, stops, others, solve, scale, run_time):
    """The real truss deforms while the load at the node changes (play_deformation, "real").

    Members get longer or shorter by N L / EA; the movement is drawn larger than it is.

    Parameters
    ----------
    scene, truss, node, scale, run_time
        As in play_deformation.
    stops
        The loads (Fx, Fy) of play_deformation, the starting load first.
    others
        The other loads of the model, {node name: (Fx, Fy)}.
    solve
        A function returning the forces (member_forces) for a load (Fx, Fy) at
        the node, with the other loads of the model.
    """
    model = truss.model
    if not truss.shows_bars():
        play_view(scene, truss, "real")

    # from the unloaded truss: 0, the starting load, the loads given, then back to 0
    loads = [(0.0, 0.0)]
    for load in [*stops[:-1], (0.0, 0.0)]:
        if not np.allclose(load, loads[-1]):
            loads.append(tuple(float(part) for part in load))

    if len(loads) < 2:
        return

    # how far each node moves at each load; drawn so the largest movement is a quarter of
    # the truss, as the real one is tiny
    unloaded = node_displacements(model, solve((0.0, 0.0)))
    moves = []
    for load in loads:
        moved = node_displacements(model, solve(load))
        moves.append({name: (ux - unloaded[name][0], uy - unloaded[name][1]) for name, (ux, uy) in moved.items()})

    largest = max(np.hypot(*move) for moved in moves for move in moved.values())
    xs = [point["x"] for point in model.nodes.values()]
    ys = [point["y"] for point in model.nodes.values()]
    size = max(max(xs) - min(xs), max(ys) - min(ys))
    factor = 0.25 * size / largest if largest > 1e-12 else 0
    stage = ValueTracker(0)

    def between():
        # which two loads the animation is between, and how far along
        s = stage.get_value()
        k = min(int(s), len(loads) - 2)
        return k, s - k

    def load_now():
        k, f = between()
        return (1 - f) * np.array(loads[k]) + f * np.array(loads[k + 1])

    def points():
        k, f = between()
        result = {}
        for name, point in model.nodes.items():
            ux = (1 - f) * moves[k][name][0] + f * moves[k + 1][name][0]
            uy = (1 - f) * moves[k][name][1] + f * moves[k + 1][name][1]
            result[name] = (point["x"] + factor * ux, point["y"] + factor * uy)

        return result

    # ---- unloaded: the load arrows of the truss fade out; the other loads come back at once,
    # drawn to the same scale as the changing one ----
    own_loads = _shown_load_arrows(truss)
    for arrow in own_loads:
        arrow.save_state()

    # every load arrow, with the node it acts at
    owned = [(node, part) for part in _live_load(truss, node, loads, load_now, scale,
                                                 where=lambda: truss.point_position(*points()[node]))]
    for name, load in others.items():
        owned += [(name, part) for part in _live_load(truss, name, [load], lambda load=load: load, scale,
                                                      where=lambda name=name: truss.point_position(*points()[name]))]
    live_load = VGroup(*[part for name, part in owned if name == node])
    fixed_loads = VGroup(*[part for name, part in owned if name != node])

    # the node names move off the load arrows and labels, wherever they get to (seen from
    # their node, as the names move with it)
    def moved(name):
        return lambda: truss.point_position(*points()[name]) - truss.node_position(name)

    names_back = {name: label.get_center() for name, label in truss.node_names.items()}
    spots = _sweep([part for _, part in owned], stage, len(loads), moved_by=[moved(name) for name, _ in owned])
    name_moves = names_off_reactions(truss, spots, support_shown=True)

    # a load that is shown both ways turns into its copy (a cross-fade would show both
    # labels at once); the copies join the scene below, where their stand-ins are
    pairs = _load_pairs(truss, own_loads, owned)
    morphs, stand_ins = _morph(pairs)
    paired = [mobject for pair in pairs for mobject in pair]
    for arrow, _ in pairs:
        arrow.set_opacity(0)
    fading_out = [arrow for arrow in own_loads if not any(arrow is other for other in paired)]
    fading_in = [part for part in fixed_loads if not any(part is other for other in paired)]
    animations = [*[arrow.animate.set_opacity(0) for arrow in fading_out], *[FadeIn(part) for part in fading_in],
                  *morphs, *name_moves]
    if animations:
        scene.play(*animations)
    scene.remove(*stand_ins)

    # a copy of the truss moves (made now, so its load arrows are hidden and its names are
    # where they moved to); the arrows move with their nodes, the changing one grows with the load
    moving, place = moving_copy(truss)
    moving.add_updater(lambda mobject: place(points()))
    place(points())

    # remove the truss with all its parts, or loose pieces would stay on screen
    scene.remove(*truss.get_family())
    scene.add(moving, live_load, fixed_loads)

    # ---- the load changes: the truss deforms only while it does ----
    for k in range(1, len(loads)):
        scene.play(stage.animate.set_value(k), run_time=run_time)
        scene.wait()

    # the copy is back where the truss is, so swapping them is not seen; then its load is
    # back
    for mobject in [moving, *live_load.get_family(), *fixed_loads.get_family()]:
        mobject.clear_updaters()

    scene.remove(moving, live_load)
    scene.add(truss, fixed_loads)
    names_home = [label.animate.move_to(names_back[name]) for name, label in truss.node_names.items()
                  if np.linalg.norm(label.get_center() - names_back[name]) > 1e-3]

    # the other loads turn back into the truss's arrows, as they came
    back = [(part, arrow) for arrow, part in pairs if any(part is other for other in fixed_loads)]
    morphs, stand_ins = _morph([(part, arrow.saved_state) for part, arrow in back])
    scene.remove(*[part for part, _ in back])
    turned = [mobject for pair in back for mobject in pair]
    restoring = [arrow for arrow in own_loads if not any(arrow is other for other in turned)]
    fading_out = [part for part in fixed_loads if not any(part is other for other in turned)]
    animations = [*[Restore(arrow) for arrow in restoring], *[FadeOut(part) for part in fading_out],
                  *morphs, *names_home]
    if animations:
        scene.play(*animations)
    scene.remove(*stand_ins)
    for _, arrow in back:
        arrow.restore()


def _play_deformation_abstract(scene, truss, node, stops, solutions, others, now, stage, scale, run_time):
    """The model: member forces and reactions follow the load at the node (play_deformation, "abstract").

    Parameters
    ----------
    scene, truss, node, stops, solutions, now, stage, scale, run_time
        As in play_deformation.
    others
        The other loads of the model, {node name: (Fx, Fy)}.
    """
    model = truss.model
    A, unknowns = equilibrium_matrix(model)

    # ---- the model, the reactions instead of the supports ----
    if truss.shows_bars():
        play_view(scene, truss, "abstract", supports="keep")

    supports = [symbol for symbol in truss.support_symbols.values() if symbol in truss.submobjects]
    own_loads = _shown_load_arrows(truss)
    for mobject in [*supports, *own_loads]:
        mobject.save_state()

    # every load drawn to one scale: the changing one, and the others (they stay as they are)
    owned = [(node, part) for part in _live_load(truss, node, stops, lambda: now()[0], scale)]
    for name, load in others.items():
        owned += [(name, part) for part in _live_load(truss, name, [load], lambda load=load: load, scale)]
    live_load = VGroup(*[part for _, part in owned])

    # where the load labels go over the whole change; the reaction labels keep off them
    load_spots = _sweep(live_load, stage, len(stops))
    reactions = live_reactions(truss, A, unknowns, lambda: now()[1], scale=scale,
                               avoid=[label for _, label in load_spots])

    # the node names move off every arrow and label, wherever they get to during the change
    names_back = {name: label.get_center() for name, label in truss.node_names.items()}
    name_moves = names_off_reactions(truss, [*load_spots, *_sweep(reactions, stage, len(stops))])

    # a load shown both ways turns into its copy, as in the real view
    pairs = _load_pairs(truss, own_loads, owned)
    morphs, stand_ins = _morph(pairs)
    paired = [mobject for pair in pairs for mobject in pair]
    for arrow, _ in pairs:
        arrow.set_opacity(0)
    fading_out = [*supports, *[arrow for arrow in own_loads if not any(arrow is other for other in paired)]]
    fading_in = [part for part in live_load if not any(part is other for other in paired)]
    scene.play(*[mobject.animate.set_opacity(0) for mobject in fading_out], FadeIn(reactions),
               *[FadeIn(part) for part in fading_in], *morphs, *name_moves)
    scene.remove(*stand_ins)
    scene.add(*[part for _, part in pairs])
    truss.remove(*supports)
    for symbol in supports:
        symbol.restore()

    # ---- the member forces beside the members, the members in their colour ----
    old_colors = [line.get_color() for line in truss.member_lines]
    avoid = [*[label for _, label in reactions], *[part[1] for part in live_load]]
    numbers = VGroup(*live_member_forces(truss, lambda: now()[1], avoid=avoid).values())
    legend = force_legend()
    scene.play(FadeIn(numbers), FadeIn(legend))
    scene.wait()

    # ---- the changes: the load goes through its stops, every force follows ----
    for k in range(1, len(stops) - 1):
        scene.play(stage.animate.set_value(k), run_time=run_time)
        scene.wait()

    # back to the start
    scene.play(stage.animate.set_value(len(stops) - 1), run_time=run_time)

    # ---- the truss as before ----
    for mobject in [*numbers, *truss.member_lines, *reactions.get_family(), *live_load.get_family()]:
        mobject.clear_updaters()

    # the loads that are as at the start turn back into the truss's arrows
    back = [(part, arrow) for arrow, part in _load_pairs(truss, own_loads, owned)]
    morphs, stand_ins = _morph([(part, arrow.saved_state) for part, arrow in back])
    scene.remove(*[part for part, _ in back])
    turned = [mobject for pair in back for mobject in pair]
    restoring = [arrow for arrow in own_loads if not any(arrow is other for other in turned)]
    fading_out = [part for part in live_load if not any(part is other for other in turned)]
    scene.play(FadeOut(numbers, reactions, legend), *[FadeOut(part) for part in fading_out],
               *[Restore(arrow) for arrow in restoring], *morphs,
               *[line.animate.set_color(color) for line, color in zip(truss.member_lines, old_colors)],
               *[label.animate.move_to(names_back[name]) for name, label in truss.node_names.items()])
    scene.remove(*stand_ins)
    for _, arrow in back:
        arrow.restore()
    for symbol in supports:
        symbol.set_stroke(opacity=0)

    truss.show_supports()
    if supports:
        scene.play(*[symbol.animate.set_stroke(opacity=1) for symbol in supports])


def _shown_load_arrows(truss):
    """Return the load arrows of the truss that are on screen.

    Parameters
    ----------
    truss
        The truss.

    Returns
    -------
    A list of PointLoadArrow.
    """
    return [arrow for parts in truss.load_arrows.values() for arrow in parts.values() if arrow in truss.submobjects]


def _load_pairs(truss, own_loads, owned):
    """Pair the truss's load arrows with the live copies that show the same loads now.

    Only where a node has as many shown arrows as visible copies (e.g. not a load
    that is 0 now).

    Parameters
    ----------
    truss
        The truss on screen.
    own_loads
        The truss's load arrows on screen (_shown_load_arrows).
    owned
        (node name, VGroup(arrow, label)) of the live copies, e.g. from _live_load.

    Returns
    -------
    A list of (truss arrow, live copy).
    """
    pairs = []
    for name, arrows in truss.load_arrows.items():
        shown = [arrow for arrow in arrows.values() if any(arrow is other for other in own_loads)]
        copies = [part for node, part in owned if node == name
                  and max(piece.get_fill_opacity() for piece in part[1].family_members_with_points()) > 0]
        if shown and len(shown) == len(copies):
            pairs += zip(shown, copies)

    return pairs


def _morph(pairs):
    """Return animations that turn loads into others, done by stand-ins (copies).

    Arrow turns into arrow; the label (the same text and size) slides to its new
    spot; a label's background fades out (one coming back just appears with its
    load: it is black on black). The loads themselves do not change (they may
    have updaters): hide the first of each pair before playing, remove the
    stand-ins after it and show the second ones in their place.

    Parameters
    ----------
    pairs
        (from, to) loads: a truss's PointLoadArrow or a live VGroup(arrow, label).

    Returns
    -------
    (animations, stand-ins).
    """
    animations, stand_ins = [], []
    for start, end in pairs:
        start_arrow, start_label, start_box = _load_pieces(start)
        end_arrow, end_label, _ = _load_pieces(end)
        # the background first: drawn after the label it would cover it (a FadeIn would
        # be put on top anyway, so none is used)
        if start_box is not None:
            animations.append(FadeOut(start_box))
            stand_ins.append(start_box)
        # the label only slides: turning it into the other one would match its letters
        # to pieces the other hides
        animations += [Transform(start_arrow, end_arrow), start_label.animate.move_to(end_label)]
        stand_ins += [start_arrow, start_label]

    return animations, stand_ins


def _load_pieces(load):
    """Return a copy of a load in three pieces: (arrow, label, label background or None).

    Parameters
    ----------
    load
        A PointLoadArrow or a live VGroup(arrow, label).
    """
    copy = load.copy().clear_updaters()
    for piece in copy.get_family():
        piece.clear_updaters()
    # a live load is a plain VGroup(arrow, label); only a PointLoadArrow has a label_box
    if not hasattr(copy, "label_box"):
        return copy[0], copy[1], None

    # only its Arrow (shaft), built like a live one: turning a whole PointLoadArrow (with
    # its invisible tip point) into an Arrow would match the wrong pieces and slide the head
    return copy.shaft, copy.label, copy.label_box


def _sweep(parts, stage, count, moved_by=None):
    """Return copies of changing arrows and labels at every stop of a change, to place things around them.

    Parameters
    ----------
    parts
        (arrow, label) pairs with updaters, e.g. from _live_load or live_reactions.
    stage
        The ValueTracker of the change; it is set back to 0 at the end.
    count
        The number of stops (stage goes 0, 1, ..., count - 1).
    moved_by
        One function per part returning how far its node has moved now (on a
        deforming truss); the copies are shifted back by it, so they are where
        they are seen from the node, as the node names move with their nodes.
        None = the nodes do not move.

    Returns
    -------
    A list of (arrow, label) copies without updaters; arrow is None where it
    is hidden (a force of 0).
    """
    spots = []
    for k in range(count):
        stage.set_value(k)
        for index, (arrow, label) in enumerate(parts):
            arrow.update()
            label.update()
            # a hidden label (a load of 0) is in nobody's way
            if max(part.get_fill_opacity() for part in label.family_members_with_points()) == 0:
                continue
            back = -moved_by[index]() if moved_by is not None else np.zeros(3)
            shown = arrow.get_stroke_opacity() > 0
            spots.append((arrow.copy().clear_updaters().shift(back) if shown else None,
                          label.copy().clear_updaters().shift(back)))

    stage.set_value(0)
    for arrow, label in parts:
        arrow.update()
        label.update()

    return spots


def _live_load(truss, node, stops, load, scale, where=None):
    """Return the arrows of a changing load, which follow load() (its length, direction and value).

    Parameters
    ----------
    truss
        The truss on screen.
    node
        The node the load acts at.
    stops
        The loads (Fx, Fy) it goes through, for the names and the scale.
    load
        A function returning the load now as (Fx, Fy).
    scale
        Screen units per force unit (the same as for the reaction arrows).
    where
        A function returning the node's screen point now (e.g. on a deforming
        truss); None = where the node is drawn.

    Returns
    -------
    A VGroup of VGroup(arrow, label), one per part, with updaters.
    """
    has = [any(abs(stop[axis]) > 1e-12 for stop in stops) for axis in (0, 1)]
    names = ([f"F_{{{node},x}}", f"F_{{{node},y}}"] if all(has) else [f"F_{{{node}}}", f"F_{{{node}}}"])
    rest = truss.node_position(node)
    if where is None:
        where = lambda: rest

    def beyond_tail(value, axis, axis_direction, reserve):
        # a horizontal arrow's label goes beyond its tail if it fits there at the largest
        # load, else above the arrow (decided for the whole change, so it does not jump)
        if axis == 1:
            return True
        largest = max(abs(stop[axis]) for stop in stops)
        room = _room_to_edge(rest, -(np.sign(value) or 1) * axis_direction)
        return room - reserve >= min(max(0.15, scale * largest), LONGEST_FORCE_ARROW)

    def arrow_length(value, axis, axis_direction, reserve):
        # as long as the force, but it stops growing at a maximum length, and before it or
        # its label would leave the screen
        room = _room_to_edge(rest, -(np.sign(value) or 1) * axis_direction) - 0.25
        if beyond_tail(value, axis, axis_direction, reserve):
            room -= reserve - 0.25
        return min(max(0.15, scale * abs(value)), LONGEST_FORCE_ARROW, max(room, 0.15))

    def tail_at(length, value, axis):
        # the whole arrow moves with the node, so its length only shows the force, also
        # when the node moves along the arrow
        tail = where().copy()
        tail[axis] -= (np.sign(value) or 1) * length
        return tail

    # the arrowhead and line width of the truss's own load arrows (as PointLoadArrow,
    # shrunk with the truss), as parts of its length; Manim would size them by its own
    # rule, so turning a truss arrow into a live one would change its head
    reference = PointLoadArrow(color=LOAD_COLOR).shaft.scale(truss.symbol_scale, about_point=ORIGIN)
    arrow_style = dict(buff=0, color=LOAD_COLOR, tip_length=reference.get_tip().get_length(),
                       stroke_width=reference.get_stroke_width(),
                       max_tip_length_to_length_ratio=reference.get_tip().get_length() / reference.get_length(),
                       max_stroke_width_to_length_ratio=reference.get_stroke_width() / reference.get_length())

    parts = VGroup()
    for axis, axis_direction in [(0, RIGHT), (1, UP)]:
        if not has[axis]:
            continue
        arrow = Arrow(where() + LEFT, where(), **arrow_style)
        # the same label as on the truss (show_system), so nothing changes size between them
        label = force_label(abs(load()[axis]), truss.force_unit, name=names[axis]).set_color(LOAD_COLOR)
        # the label needs room beyond the tail: its whole width for a horizontal arrow, half
        # its height for a vertical one; the widest it gets has the largest value with two
        # decimals
        widest = force_label(max(abs(stop[axis]) for stop in stops) + 0.55, truss.force_unit, name=names[axis])
        reserve = widest.width + 0.25 if axis == 0 else widest.height / 2 + 0.3

        def update_arrow(mobject, axis=axis, axis_direction=axis_direction, reserve=reserve):
            value = load()[axis]
            if abs(value) < 1e-9:
                mobject.set_opacity(0)
                return

            # pointing the way the load acts, ending at the node (as the truss draws loads)
            tail = tail_at(arrow_length(value, axis, axis_direction, reserve), value, axis)
            mobject.become(Arrow(tail, where(), **arrow_style))

        def update_label(mobject, axis=axis, axis_direction=axis_direction, reserve=reserve):
            value = load()[axis]
            set_force_value(mobject, abs(value))

            # the label goes beside the arrow's tail, away from the node (beyond the tail of
            # a horizontal arrow, or above it where that has no room), and never too close
            # to the node when the load is small
            reach = max(arrow_length(value, axis, axis_direction, reserve), 0.6 * truss.symbol_scale)
            tail = tail_at(reach, value, axis)
            if axis == 1:
                mobject.next_to(tail, RIGHT, buff=0.12)
            elif beyond_tail(value, axis, axis_direction, reserve):
                mobject.next_to(tail, -(np.sign(value) or 1) * RIGHT, buff=0.12)
            else:
                # above the arrow, starting just past the node (as the truss puts it), so it
                # keeps off the joint and the members there
                outward = -(np.sign(value) or 1) * RIGHT
                mobject.next_to((tail + where()) / 2, UP, buff=0.12)
                mobject.align_to(where() + 0.15 * outward, LEFT if outward[0] > 0 else RIGHT)
                mobject.shift(on_screen_shift(mobject))

            # no load, no arrow, and no label
            mobject.set_opacity(0 if abs(value) < 1e-9 else 1)

        arrow.add_updater(update_arrow)
        label.add_updater(update_label)
        update_arrow(arrow)
        update_label(label)
        parts.add(VGroup(arrow, label))

    return parts


def _room_to_edge(point, direction):
    """Return how far one can go from a point in a direction before leaving the screen.

    Parameters
    ----------
    point
        The screen point.
    direction
        A unit vector.

    Returns
    -------
    The distance (screen units).
    """
    distances = []
    for axis, half in [(0, config.frame_width / 2), (1, config.frame_height / 2)]:
        if abs(direction[axis]) > 1e-9:
            edge = half if direction[axis] > 0 else -half
            distances.append((edge - point[axis]) / direction[axis])

    return min(distances) if distances else np.inf

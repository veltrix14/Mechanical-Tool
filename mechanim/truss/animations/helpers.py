"""The building blocks every truss animation uses.

A new animation imports its tools from here, never from another animation file.
"""

import re

import numpy as np

from manim import *
from ...supports import RollerSupport
from ..maths.common import support_reactions
from ..maths.joints import find_zero_force_members
from ..drawing.labels import boxes_overlap, line_crosses, on_screen_shift, force_label, set_force_value
from ..drawing.equations import break_lines
from ...style import *

RIGHT_LIMIT = config.frame_width / 2 - 0.3

def require(condition, message):
    """Stop with a clear message if a play_ function is called in the wrong order.

    Parameters
    ----------
    condition
        What must be true.
    message
        What to do instead, e.g. "call play_system first".

    Raises
    ------
    RuntimeError
        If condition is false.
    """
    if not condition:
        raise RuntimeError(message)


def show_changes(scene, truss):
    """Check that the truss is on screen, and show what was added to it or taken out since.

    What truss.remove_... took out fades out, what truss.add_... put in fades in.

    Parameters
    ----------
    scene
        The scene to play in.
    truss
        The truss.

    Raises
    ------
    RuntimeError
        If the truss is not on screen.
    """
    require(is_on_screen(scene, truss), "call play_system first: the truss is not on screen yet")
    if not (truss.removed_parts or truss.added_parts or truss.name_moves or truss.load_moves):
        return

    # a new member's line appears only after its bar has faded in; earlier it would show
    # through the bar
    under_bars = {line for line, bar in zip(truss.member_lines, truss.member_bars)
                  if line in truss.added_parts and bar in truss.added_parts}

    # faded rather than removed: removing would break the truss apart on screen
    fade_out = [part.animate.set_opacity(0) for part in truss.removed_parts]
    fade_in = [Restore(part, rate_func=lambda t: float(t >= 1)) if part in under_bars else Restore(part)
               for part in truss.added_parts]

    # loads that move to a new place, and node names that step aside for them
    moves = [*[Transform(old, new.saved_state.copy()) for old, new in truss.load_moves],
             *[truss.node_names[name].animate.move_to(spot) for name, spot in truss.name_moves.items()]]
    if moves:
        # first move things out of the way, then fade in the new parts
        scene.play(*fade_out, *moves)
        for old, new in truss.load_moves:
            truss.remove(old)
            new.restore()
        if fade_in:
            scene.play(*fade_in)
    else:
        scene.play(*fade_out, *fade_in)

    truss.remove(*truss.removed_parts)
    truss.removed_parts = []
    truss.added_parts = []
    truss.name_moves = {}
    truss.load_moves = []


def is_on_screen(scene, truss):
    """Check whether the truss is on the stage (after play_system).

    Parameters
    ----------
    scene
        The scene.
    truss
        The truss.

    Returns
    -------
    True if its node dots are on the stage.
    """
    on_stage = scene.get_mobject_family_members()
    return any(dot in on_stage for dot in truss.node_dots.values())


# ---- layout: text at the top right, beside the truss ----

def place_at_top(truss, mobject, room_share=1):
    """Put text at the top of the column at the top right, shrunk if it does not fit.

    Parameters
    ----------
    truss
        The truss on screen.
    mobject
        The text or list, at its largest size.
    room_share
        The part of the column's height it may take, e.g. 0.65 to keep
        room below it for an equation.

    Returns
    -------
    The factor it was shrunk by (1 if it fits), to shrink later text the same.
    """
    left_edge = top_panel_left_edge(truss)
    room_width = RIGHT_LIMIT - left_edge

    # the lowest the column may reach: also above the names of the nodes below it
    bottom = LIST_AREA_BOTTOM
    for name in truss.node_names.values():
        if name.get_right()[0] > left_edge:
            bottom = max(bottom, name.get_top()[1] + 0.1)

    room_height = (config.frame_height / 2 - MED_LARGE_BUFF - bottom) * room_share
    fit = min(1, room_width / mobject.width, room_height / mobject.height)
    mobject.scale(fit)
    mobject.to_edge(UP, buff=MED_LARGE_BUFF).align_to(RIGHT * left_edge, LEFT)
    return fit


def list_room(truss):
    """Return how wide a list at the top right may be, and how low it may reach.

    The room of the layout the lists get (truss.lists_layout): beside the
    truss, or above it over the whole width.

    Parameters
    ----------
    truss
        The truss.

    Returns
    -------
    (width, bottom): the width in screen units, and the screen y the lists
    stay above.
    """
    if truss.layout == "right":
        return RIGHT_LIMIT - top_panel_left_edge(truss), -config.frame_height / 2 + MED_LARGE_BUFF
    if truss.layout == "full" and truss.lists_layout() == "right":
        return RIGHT_LIMIT - TRUSS_PANEL_LEFT, -config.frame_height / 2 + MED_LARGE_BUFF

    # above the truss, and above its arrows and labels too, which reach above its top nodes;
    # with room for the list's dark panel, which reaches 0.2 beyond the list
    if truss.layout == "top":
        return 2 * RIGHT_LIMIT, max(LIST_AREA_BOTTOM, truss.get_top()[1]) + 0.35

    return 2 * RIGHT_LIMIT, LIST_AREA_BOTTOM + 0.2


def fitting_equation(title, symbols, values, width):
    """Return an equation that fits the width, broken over lines as on paper if it is too wide.

    The text keeps its size (EQUATION_SCALE); the symbols and the values
    break at the same terms, so the one can turn into the other.

    Parameters
    ----------
    title
        The start of the equation, e.g. the sum F_x, as LaTeX.
    symbols, values
        The equation with symbols and with the values put in, as LaTeX.
    width
        The room in screen units, e.g. from list_room.

    Returns
    -------
    (symbols, values) as MathTex, not yet scaled.
    """
    count = len(re.split(r"(?= [+-] )", symbols))
    per_line = None
    while True:
        pair = [MathTex(title + "&" + break_lines(latex, per_line)) for latex in (symbols, values)]
        if max(part.width for part in pair) * EQUATION_SCALE <= width or (per_line or count) <= 1:
            return pair

        per_line = (per_line or count) - 1


def place_equations(truss, mobject, below=None):
    """Put an equation list at the top right (or under another list), on the screen.

    It must fit in the room beside the truss (list_room): a list too wide
    slides left, over the whole width when the lists are above the truss;
    only if it still does not fit is it made smaller.

    Parameters
    ----------
    truss
        The truss on screen.
    mobject
        The list, already at EQUATION_SCALE.
    below
        A list it goes under (same left edge), or None for the top of the column.
    """
    width, bottom = list_room(truss)
    top = config.frame_height / 2 - MED_LARGE_BUFF if below is None else below.get_bottom()[1] - PANEL_GAP
    fit = min(1, width / mobject.width, max(top - bottom, 0.5) / mobject.height)
    if fit < 1:
        mobject.scale(fit)
    if below is None:
        mobject.to_edge(UP, buff=MED_LARGE_BUFF)
        left_edge = top_panel_left_edge(truss)
    else:
        mobject.next_to(below, DOWN, buff=PANEL_GAP)
        left_edge = below.get_left()[0]

    mobject.align_to(RIGHT * min(left_edge, RIGHT_LIMIT - mobject.width), LEFT)


def equation_backdrop(mobject):
    """Return a dark panel for behind an equation list: the truss under it only shows faintly.

    Add it to the scene before the list, so it lies between the truss and the text.

    Parameters
    ----------
    mobject
        The list, where it will be shown (with every row it gets later).

    Returns
    -------
    The panel (not yet on the scene).
    """
    return BackgroundRectangle(mobject, fill_opacity=EQUATION_BACKDROP_OPACITY, buff=0.2)


def place_below(mobject, above, gap=PANEL_GAP):
    """Put text under the text above it in the column, at the same left edge.

    Parameters
    ----------
    mobject
        The text to place.
    above
        The text it goes under.
    gap
        PANEL_GAP between separate texts, PANEL_GAP_SMALL for a note that
        belongs to the text above.
    """
    mobject.next_to(above, DOWN, aligned_edge=LEFT, buff=gap)

    # too wide for the room on the right: shrink it about its left edge, so it stays
    # in the column
    if mobject.get_right()[0] > RIGHT_LIMIT:
        mobject.scale((RIGHT_LIMIT - mobject.get_left()[0]) / mobject.width, about_edge=LEFT)


def top_panel_left_edge(truss):
    """Return the left edge of a list in the top right (force list, zero-force list).

    Normally TRUSS_PANEL_LEFT, further right if an arrow, a label or a name of the truss
    reaches into the lists' area: above LIST_AREA_BOTTOM when the lists are above the
    truss, at any height when they are beside it.

    Parameters
    ----------
    truss
        The truss on screen.

    Returns
    -------
    The screen x of the list's left edge.
    """
    arrows = [*truss.all_load_arrows(), *truss.all_reaction_arrows(), *truss._all_free_body_arrows()]
    parts = [*[arrow.shaft for arrow in arrows], *[arrow.label for arrow in arrows if arrow.label is not None],
             *truss.node_names.values()]
    parts = [part for part in parts if part in truss.get_family()]

    # the parts that reach into the lists' area, and how far right
    lowest = -config.frame_height / 2 if truss.layout == "right" else LIST_AREA_BOTTOM
    reaching = [part.get_right()[0] for part in parts if part.get_top()[1] > lowest]
    if not reaching:
        return TRUSS_PANEL_LEFT

    left_edge = max(TRUSS_PANEL_LEFT, max(reaching) + 0.3)

    # above the truss, a list with too little room stays where it was (it lies above the
    # truss anyway); beside it, the list must not lie on it
    if truss.layout != "right" and config.frame_width / 2 - left_edge - 0.3 < 3.5:
        return TRUSS_PANEL_LEFT

    return left_edge


def play_room_for_list(scene, truss, mobject, below=None):
    """Put an equation list at the top right; the first list makes room for all lists.

    Makes room with play_make_room_for_equations, then places the list. Call it before
    anything extra (a cut, unknown arrows) is drawn on the truss, as only the
    truss moves.

    Parameters
    ----------
    scene
        The scene to play in.
    truss
        The truss on screen.
    mobject
        The list, already at EQUATION_SCALE, with every row it gets later.
    below
        As in place_equations.

    Returns
    -------
    True if the truss moved to make room: the caller moves it back with
    play_full_screen once its list is gone.
    """
    moved = play_make_room_for_equations(scene, truss)
    place_equations(truss, mobject, below)
    return moved


def play_make_room_for_equations(scene, truss):
    """Move the truss once, so equation lists fit beside it or above it.

    The truss goes where it stays biggest (truss.make_room_for_lists): below
    the lists or beside them. Every play_ function with a list then finds the
    room ready and leaves the truss there, until play_full_screen.

    Parameters
    ----------
    scene
        The scene to play in.
    truss
        The truss on screen.

    Returns
    -------
    True if the truss moved, False if the room was there already.

    Examples
    --------
    play_make_room_for_equations(self, truss)
    play_determinacy(self, truss)
    play_reaction(self, truss, show_steps=True)
    play_full_screen(self, truss)
    """
    if truss.layout != "full":
        return False

    _play_move(scene, truss, truss.make_room_for_lists())
    return True


def play_room_on_right(scene, truss, shrink_symbols=True):
    """Move the truss to the left (once), so the right side is free (table, count, notes).

    Plays truss.make_room_on_right and moves the labels to free spots.

    Parameters
    ----------
    scene
        The scene to play in.
    truss
        The truss on screen.
    shrink_symbols
        False keeps arrows, supports and names at their size (e.g.
        when an arrow's length shows the size of its force).

    Returns
    -------
    True if the truss filled the screen before: the caller moves it back with
    play_full_screen once its text is gone. False if room was made already
    (then it stays, as the user or a whole solution wants it there).

    Examples
    --------
    play_room_on_right(self, truss)
    play_summary(self, truss)
    """
    if truss.has_room_on_right:
        return False

    # from the lists' room above the truss it only moves on to the right; it is not
    # moved back later, as the room was made before
    was_full = truss.layout == "full"
    _play_move(scene, truss, truss.make_room_on_right(shrink_symbols=shrink_symbols))
    return was_full


def play_full_screen(scene, truss):
    """Move the truss back to the middle of the screen, at full size.

    The end of play_make_room_for_equations or play_room_on_right. Each play_ function
    that makes room itself moves the truss back on its own; call this after
    you made the room yourself. Does nothing if the truss fills the screen.

    Parameters
    ----------
    scene
        The scene to play in.
    truss
        The truss on screen.

    Examples
    --------
    play_full_screen(self, truss)
    """
    if truss.layout == "full":
        return

    _play_move(scene, truss, truss.make_full_screen())


def play_room_for_motion(scene, truss, positions):
    """Shrink (and move) the truss first if a motion would leave the screen.

    The motion is known before it plays, so every place its nodes pass
    through is fitted in. With no positions, the truss goes back to its usual
    size and place, e.g. after a motion that came back.

    Parameters
    ----------
    scene
        The scene to play in.
    truss
        The truss on screen.
    positions
        The steps of the motion, each {node name: (x, y)} in m; [] to go back.
    """
    points = [point for step in positions for point in step.values()]
    animations = truss.make_room_for_motion(points)
    if animations:
        _play_move(scene, truss, animations)


def _play_move(scene, truss, animations):
    """Play the truss moving to a new place, then its labels moving to free spots.

    Parameters
    ----------
    scene
        The scene to play in.
    truss
        The truss on screen.
    animations
        The move, from truss.make_room_on_right, make_room_for_lists or
        make_full_screen.
    """
    scene.play(*animations)
    label_moves = truss.move_labels_to_free_spots()
    if label_moves:
        scene.play(*label_moves)


def force_legend():
    """Return the colour key of the member forces, bottom right: tension, compression, zero.

    Shown wherever the members are coloured by their force, so the colours
    never have to be guessed (play_summary has its own, built up step by step).

    Returns
    -------
    A VGroup of rows, each VGroup(a short line in the colour, its meaning).
    """
    rows = VGroup()
    for colour, meaning in [(TENSION_COLOR, "tension"), (COMPRESSION_COLOR, "compression"),
                            (ZERO_FORCE_COLOR, "zero force")]:
        sample = Line(ORIGIN, RIGHT * 0.45, color=colour, stroke_width=6)
        rows.add(VGroup(sample, Tex(meaning)).arrange(RIGHT, buff=0.2))

    rows.arrange(DOWN, aligned_edge=LEFT, buff=0.15).scale(PANEL_TEXT_SCALE)
    rows.to_corner(DR, buff=0.4)
    return rows



# ---- the view: abstract model or real truss ----

def play_view(scene, truss, view, supports="arrows", run_time=1.5):
    """Change to the abstract model or to the real truss, animated.

    Bars shrink into lines and joints into dots, or the other way round. Adds
    the truss to the scene if it is not there yet; plays nothing if the truss
    already looks like that. truss.show_view does the same at once.

    Parameters
    ----------
    scene
        The scene to play in (self inside construct).
    truss
        The truss.
    view
        "abstract" or "real".
    supports
        Only for "abstract": "arrows" puts the named reaction arrows in place
        of the supports (the free-body diagram), "keep" keeps the supports,
        "hide" fades them out (e.g. before play_reaction shows the values).
        The real view always shows the supports.
    run_time
        How long the change takes (s).

    Raises
    ------
    RuntimeError
        For an unknown view or supports.

    Examples
    --------
    play_view(self, truss, "abstract")
    play_view(self, truss, "abstract", supports="keep")
    play_view(self, truss, "real")
    """
    require(view in ("abstract", "real"), f'view can be "abstract" or "real", not "{view}"')
    require(supports in ("arrows", "keep", "hide"), f'supports can be "arrows", "keep" or "hide", not "{supports}"')
    if is_on_screen(scene, truss):
        show_changes(scene, truss)

    # an earlier fade may have broken the truss into loose parts on screen; put it back
    # as one piece
    scene.remove(*truss.get_family())
    scene.add(truss)

    # set the end look at once, to see which parts leave and which come
    old = list(truss.submobjects)
    if view == "real" or supports == "arrows":
        truss.show_view(view)
    else:
        truss.show_view("real")
        truss.show_as_model()
        if supports == "hide":
            truss.remove(*truss.support_symbols.values())
        truss.view = "abstract"

    new = list(truss.submobjects)
    leaving = [part for part in old if not any(part is other for other in new)]
    coming = [part for part in new if not any(part is other for other in old)]

    bars = {id(bar): index for index, bar in enumerate(truss.member_bars)}
    rings = {id(ring): name for name, ring in truss.node_rings.items()}

    def thin_bar(bar):
        # a bar shrinks to a line of the same shape and fades while it does, so the line
        # under it shows through and nothing is left to jump away at the end
        line = truss.member_lines[bars[id(bar)]]
        return truss._make_bar(line.get_start(), line.get_end(), width=0.03).set_opacity(0)

    def full_bar(bar):
        line = truss.member_lines[bars[id(bar)]]
        return truss._make_bar(line.get_start(), line.get_end())

    def small_ring(ring):
        # a ring shrinks to the size of its dot and fades, like a bar
        dot = truss.node_dots[rings[id(ring)]]
        return truss._make_ring(dot.get_center()).scale(dot.width / (2 * TRUSS_RING_RADIUS)).set_opacity(0)

    def full_ring(ring):
        return truss._make_ring(truss.node_dots[rings[id(ring)]].get_center())

    animations = []
    for part in leaving:
        if id(part) in bars:
            animations.append(Transform(part, thin_bar(part)))
        elif id(part) in rings:
            animations.append(Transform(part, small_ring(part)))
        else:
            # faded, not removed, which would break the truss apart again
            part.save_state()
            animations.append(part.animate.set_opacity(0))

    for part in coming:
        if id(part) in bars:
            part.become(thin_bar(part))
            animations.append(Transform(part, full_bar(part)))
        elif id(part) in rings:
            part.become(small_ring(part))
            animations.append(Transform(part, full_ring(part)))
        else:
            part.save_state()
            part.set_opacity(0)
            animations.append(Restore(part))

    if not animations:
        return

    # the drawing order stays as it was (a leaving part right after the part it followed),
    # with the coming parts at their new places: a new order would show in the first frame
    leaving_ids = {id(part) for part in leaving}
    after = {}
    first = []
    previous = None
    for part in old:
        if id(part) in leaving_ids:
            (first if previous is None else after.setdefault(id(previous), [])).append(part)
        else:
            previous = part

    order = list(first)
    for part in new:
        order.append(part)
        order.extend(after.get(id(part), []))
    truss.remove(*truss.submobjects)
    truss.add(*order)
    scene.play(*animations, run_time=run_time)
    truss.remove(*leaving)

    # the leaving parts get their look back (hidden), for the next change
    for part in leaving:
        if id(part) in bars:
            part.become(full_bar(part))
        elif id(part) in rings:
            part.become(full_ring(part))
        else:
            part.restore()


# ---- zero-force members: taken out before the joints, marked in the summary ----

def zero_force_list(truss):
    """Return the zero-force members as found by find_zero_force_members.

    Taken from the solution if there is one, else found from the model and its
    support reactions.

    Parameters
    ----------
    truss
        The truss.

    Returns
    -------
    The list of {"member", "node", "rule"} dicts.
    """
    if truss.solution is not None and "zero_force_members" in truss.solution:
        return truss.solution["zero_force_members"]

    return find_zero_force_members(truss.model, support_reactions(truss.model))


def removed_members(truss):
    """Return the zero-force members, which are taken out before the joints.

    Parameters
    ----------
    truss
        The truss.

    Returns
    -------
    The set of their member indices (empty if there are none).
    """
    return {zero["member"] for zero in zero_force_list(truss)}


# ---- live values: numbers and arrows that follow changing forces ----

def live_reactions(truss, A, unknowns, values, scale=None, avoid=()):
    """Return the reaction arrows with their values, which follow values() as it changes.

    With a scale, each arrow is as long as its force. Clear the updaters when done.

    Parameters
    ----------
    truss
        The truss on screen.
    A, unknowns
        From equilibrium_matrix.
    values
        A function returning one value per column (members first).
    scale
        Screen units per force unit, e.g. the one the loads are drawn with;
        None = every arrow has the same length.
    avoid
        Labels the reaction labels must not lie on, e.g. the load labels.

    Returns
    -------
    A VGroup of VGroup(arrow, label), one per reaction, with updaters.
    """
    model = truss.model
    names = list(model.nodes)
    middle_x = np.mean([truss.node_position(name)[0] for name in names])
    length = 1.0 * truss.symbol_scale
    reactions = VGroup()

    for column, (what, *about) in enumerate(unknowns):
        if what != "reaction":
            continue
        node = about[0]
        row = 2 * names.index(node)
        direction = np.array([A[row, column], A[row + 1, column], 0.0])
        point = truss.node_position(node)
        outer = LEFT if point[0] < middle_x else RIGHT
        support_side = rotate_vector(DOWN, np.radians(truss.model.supports[node]["angle"]))

        # the side the arrow lies on, and the name of the reaction
        if abs(direction[1]) < 1e-9:
            side, symbol = outer, f"{node}_x"
        elif abs(direction[0]) < 1e-9:
            side, symbol = (UP if support_side[1] > 0.5 else DOWN), f"{node}_y"
        else:
            side, symbol = (direction if np.dot(direction, support_side) > 0 else -direction), node
        far = point + length * side

        def far_end(column=column, point=point, side=side):
            # where the arrow's outer end is now: a fixed length, or as long as the force
            if scale is None:
                return point + length * side

            return point + min(max(0.15, scale * abs(values()[column])), LONGEST_FORCE_ARROW) * side

        arrow = Arrow(point, far, buff=0, color=REACTION_COLOR)
        # the same label as on the truss (show_reactions), so nothing changes size between them
        label = force_label(abs(values()[column]), truss.force_unit, name=symbol).set_color(REACTION_COLOR)
        number = label[-1]
        horizontal = abs(direction[1]) < 1e-9
        # beside or beyond the arrow is decided once, so the label does not jump when its
        # value gets longer or shorter; beyond if beside does not fit or lies on another
        # label (checked with a copy beside the arrow where it is closest to the node, as
        # for a small force)
        shortest = point + 0.6 * truss.symbol_scale * side
        probe = label.copy().next_to((point + shortest) / 2, outer, buff=0.15)
        below = not horizontal and (not _fits_beside(label, point, far, outer)
                                    or any(boxes_overlap(probe, other) for other in avoid))
        _place_reaction_label(label, point, far, outer, side, horizontal, below)

        def update_arrow(mobject, column=column, point=point, far_end=far_end, direction=direction, side=side):
            value = values()[column]
            if abs(value) < 1e-6:
                mobject.set_opacity(0)
                return

            # an arrow pointing outward starts at the joint; one pointing inward ends there
            outward = np.dot(np.sign(value) * direction, side) > 0
            far = far_end()
            start, end = (point, far) if outward else (far, point)
            mobject.become(Arrow(start, end, buff=0, color=REACTION_COLOR))

        def update_number(mobject, column=column, label=label):
            set_force_value(label, abs(values()[column]))

        def update_label(mobject, far_end=far_end, point=point, side=side, horizontal=horizontal, outer=outer,
                         below=below):
            # the label moves with the arrow's end, but never too close to the node, where
            # it would lie on the node, its name and the members
            reach = max(np.linalg.norm(far_end() - point), 0.6 * truss.symbol_scale)
            _place_reaction_label(mobject, point, point + reach * side, outer, side, horizontal, below)

        arrow.add_updater(update_arrow)
        number.add_updater(update_number)
        update_arrow(arrow)
        update_number(number)
        if scale is not None:
            label.add_updater(update_label)
            update_label(label)
        reactions.add(VGroup(arrow, label))

    return reactions


def _place_reaction_label(label, point, far, outer, side, horizontal, below):
    """Put a reaction label (one line) at its arrow, outside the truss.

    Parameters
    ----------
    label
        The label.
    point
        The node the arrow is at.
    far
        The arrow's outer end.
    outer
        LEFT or RIGHT, the side away from the truss.
    side
        The direction from the node to the arrow's outer end.
    horizontal
        True for a horizontal arrow.
    below
        For a vertical arrow, True puts the label beyond its end (_fits_beside).
    """
    if horizontal:
        label.next_to(far, UP, buff=0.18).align_to(point + 0.15 * outer, -outer)
    elif below:
        label.next_to(far, side, buff=0.1)
    else:
        label.next_to((point + far) / 2, outer, buff=0.15)

    label.shift(on_screen_shift(label))


def _fits_beside(label, point, far, outer):
    """Check whether a label fits beside a vertical arrow on the outer side, with room to grow.

    Parameters
    ----------
    label
        The label (its value may still get a few digits longer).
    point, far
        The node and the arrow's outer end.
    outer
        LEFT or RIGHT.

    Returns
    -------
    True if it stays on the screen there, also with about three more digits.
    """
    probe = label.copy().next_to((point + far) / 2, outer, buff=0.15)
    room_to_grow = 0.5
    edge = probe.get_left()[0] - room_to_grow if outer[0] < 0 else probe.get_right()[0] + room_to_grow
    return abs(edge) < config.frame_width / 2 - 0.1


def names_off_reactions(truss, reactions, support_shown=False):
    """Return animations that move node names off the reaction arrows and their labels.

    Also for other arrows at the nodes, e.g. the degrees of freedom (pass each
    arrow as (arrow, arrow)).

    Parameters
    ----------
    truss
        The truss on screen.
    reactions
        From live_reactions: (arrow, label) pairs; arrow may be None (only the
        label is in the way).
    support_shown
        False when the arrows replace the supports (their side is free
        then); True keeps the names off the support's side.

    Returns
    -------
    A list of animations (empty if no name is in the way).
    """
    shafts = [Line(arrow.get_start(), arrow.get_end()) for arrow, _ in reactions if arrow is not None]
    labels = [label for _, label in reactions]
    moves = []
    for node, name in truss.node_names.items():
        in_the_way = (any(line_crosses(shaft, name) for shaft in shafts)
                      or any(boxes_overlap(name, label) for label in labels))
        if not in_the_way:
            continue
        spot = name.copy()
        point = truss.node_position(node)
        # with reaction arrows the support is gone, so its side is free
        sides = truss.free_sides_at_node(node, support_shown=support_shown)
        # the name's own old place is no obstacle for its new one
        all_names = truss.node_names
        truss.node_names = {other: label for other, label in all_names.items() if other != node}
        truss.place_on_best_spot(spot, [(point, side) for side in sides],
                                 shafts, labels, buff=0.6 * TRUSS_BAR_WIDTH + 0.05)
        truss.node_names = all_names
        moves.append(name.animate.move_to(spot.get_center()))

    return moves


def live_member_forces(truss, values, members=None, avoid=(), skip_line=None):
    """Return the member forces as numbers beside the members, which follow values() as it changes.

    The numbers and lines get updaters: clear them when the animation is done.

    Parameters
    ----------
    truss
        The truss on screen.
    values
        A function returning the member forces now (members first), e.g.
        lambda: N0 + X.get_value() * N1.
    members
        The members that get a number, as indices; None = all.
    avoid
        Labels the numbers must not lie on, e.g. the reaction labels.
    skip_line
        A member whose line keeps its colour (e.g. the one that fails), or None.

    Returns
    -------
    {member index: number}, not yet on the scene; VGroup(*result.values()) fades them in.

    Examples
    --------
    numbers = live_member_forces(truss, lambda: N0 + X.get_value() * N1)
    scene.play(FadeIn(VGroup(*numbers.values())))
    """
    if members is None:
        members = range(len(truss.member_lines))

    numbers = {}
    for i in members:
        # the same label as on the truss (show_member_forces), so nothing changes size
        number = force_label(values()[i], truss.force_unit, sign=True)

        # beside its member: try spots along the line (middle first) on both sides and
        # take the first free one, else the one with the fewest conflicts; checked with a
        # larger copy, so it keeps some room to the other members
        line = truss.member_lines[i]
        side = rotate_vector(line.get_unit_vector(), PI / 2)
        other_lines = [other for k, other in enumerate(truss.member_lines) if k != i]
        placed = [*numbers.values(), *avoid, *truss.node_names.values()]
        spots = [(proportion, spot_side) for proportion in [0.5, 0.35, 0.65, 0.25, 0.75, 0.2, 0.8]
                 for spot_side in [side, -side]]
        best, fewest = spots[0], None
        for proportion, spot_side in spots:
            number.next_to(line.point_from_proportion(proportion), np.round(spot_side, 6), buff=0.12)
            probe = number.copy().scale(1.6)
            conflicts = (sum(line_crosses(other, probe) for other in other_lines)
                         + sum(boxes_overlap(probe, dot) for dot in truss.node_dots.values())
                         + 2 * sum(boxes_overlap(number, other) for other in placed)
                         + 5 * (np.linalg.norm(on_screen_shift(number)) > 0))
            if fewest is None or conflicts < fewest:
                best, fewest = (proportion, spot_side), conflicts
            if conflicts == 0:
                break
        number.next_to(line.point_from_proportion(best[0]), np.round(best[1], 6), buff=0.12)
        numbers[i] = number

        def update(mobject, i=i):
            value = values()[i]
            centre = mobject.get_center()
            set_force_value(mobject, value).move_to(centre).set_color(truss.member_color(value))
        number.add_updater(update)
        # shorten the number before it fades in; changing it during the fade breaks the
        # animation
        update(number)

    # the lines take the colour of their force; an updater on each line itself, as Manim
    # only redraws in every frame what has an updater (skip_line keeps its colour)
    for i, line in enumerate(truss.member_lines):
        if i != skip_line:
            line.add_updater(lambda mobject, i=i: mobject.set_color(truss.member_color(values()[i])))

    return numbers


# ---- motion ----

def moving_copy(truss):
    """Copy what the truss shows (members, supports, joints, loads), and a function that moves it.

    Parameters
    ----------
    truss
        The truss on screen.

    Returns
    -------
    (copy, place): copy is a VGroup, its supports also in copy.supports
    ({node name: symbol}, e.g. to shrink a long ground afterwards) and its node
    names in copy.names ({node name: label});
    place({node name: (x, y)}) puts it at those model positions (metres): the
    members between the joints, supports and load arrows with their joints.
    """
    bars = truss.shows_bars()
    members = [(bar if bars else line).copy() for bar, line in zip(truss.member_bars, truss.member_lines)]
    joints = {name: (truss.node_rings[name] if bars else dot).copy() for name, dot in truss.node_dots.items()}

    # only what is on screen (no supports once they became reaction arrows)
    supports = {name: symbol.copy() for name, symbol in truss.support_symbols.items()
                if symbol in truss.submobjects}
    loads = [(name, arrow.copy()) for name, parts in truss.load_arrows.items() for arrow in parts.values()
             if arrow in truss.submobjects]

    # the node names keep their place beside their node
    names = {name: (label.copy(), label.get_center() - truss.node_position(name))
             for name, label in truss.node_names.items() if label in truss.submobjects}

    # the same drawing order as in the truss: supports and joints over the members, loads on
    # top
    copy = VGroup(*members, *supports.values(), *joints.values(), *[arrow for _, arrow in loads],
                  *[label for label, _ in names.values()])
    copy.supports = supports
    copy.names = {name: label for name, (label, _) in names.items()}

    # a roller's ground as it was, to make it longer while the roller rolls
    grounds = {name: (symbol.submobjects[-1].copy(), symbol.get_anchor())
               for name, symbol in supports.items() if isinstance(symbol, RollerSupport)}

    def place(points):
        screen = {name: truss.point_position(x, y) for name, (x, y) in points.items()}
        for member, piece in zip(truss.model.members, members):
            start, end = screen[member["start"]], screen[member["end"]]
            if bars:
                piece.become(truss._make_bar(start, end))
            else:
                piece.put_start_and_end_on(start, end)

        for name, joint in joints.items():
            joint.move_to(screen[name])
        for name, symbol in supports.items():
            symbol.shift(screen[name] - symbol.get_anchor())
            # a roller rolls along its ground: the ground stays and stretches to where the
            # roller is now
            if name in grounds:
                ground, start = grounds[name]
                symbol.submobjects[-1].become(_longer_ground(ground, screen[name] - start, symbol.size))

        for name, arrow in loads:
            # the end of the arrow at the node stays on it
            at_node = arrow.shaft.get_start() if getattr(arrow, "pulls", False) else arrow.get_tip()
            arrow.shift(screen[name] - at_node)

        for name, (label, offset) in names.items():
            label.move_to(screen[name] + offset)

    return copy, place


def play_mechanism_motion(scene, truss, motion, run_time, rate_func=smooth, hidden_member=None):
    """Show how a mechanism moves (motion from move_mechanism), then bring it back.

    Only a tiny motion possible: yellow arrows show where the joints would start to
    go. Otherwise a copy of the truss moves along the path, every member keeping its
    length, and back in half the time; the truss itself does not change.

    Parameters
    ----------
    scene
        The scene to play in.
    truss
        The truss on screen.
    motion
        From move_mechanism.
    run_time
        Seconds for the motion (going back takes half of it).
    rate_func
        How the motion speeds up, e.g. rate_functions.ease_in_quad for a collapse.
    hidden_member
        The index of a member left out of the copy (a failed one), or None.
    """
    # ---- only a tiny motion is possible: arrows show where the joints would start to go ----
    if motion["kind"] == "infinitesimal":
        arrows = VGroup()
        for node, (dx, dy) in motion["start_direction"].items():
            if np.hypot(dx, dy) > 1e-6:
                point = truss.node_position(node)
                arrows.add(Arrow(point, point + 0.8 * np.array([dx, dy, 0]), buff=0, color=YELLOW))

        scene.play(*[GrowArrow(arrow) for arrow in arrows])
        scene.wait(2)
        scene.play(FadeOut(arrows))
        return

    # ---- the motion: a copy moves, the truss itself stays as it is ----
    # first made smaller if the motion would leave the screen; the copy is made after it, at
    # the new size
    positions = motion["positions"]
    play_room_for_motion(scene, truss, positions)
    moving, place = moving_copy(truss)

    def follow(mobject, alpha):
        # between two computed positions; they are close, so the members keep their length
        s = alpha * (len(positions) - 1)
        i = min(int(s), max(len(positions) - 2, 0))
        f = s - i
        later = positions[min(i + 1, len(positions) - 1)]
        place({node: (x + f * (later[node][0] - x), y + f * (later[node][1] - y))
               for node, (x, y) in positions[i].items()})
        # placing draws every member again, so the left-out one is hidden each time
        if hidden_member is not None:
            mobject.submobjects[hidden_member].set_opacity(0)

    follow(moving, 0)

    # remove the truss with all its parts, or loose pieces would stay on screen
    scene.remove(*truss.get_family())
    scene.add(moving)
    if len(positions) > 1:
        scene.play(UpdateFromAlphaFunc(moving, follow), run_time=run_time, rate_func=rate_func)

    scene.wait(1.5)

    if len(positions) > 1:
        scene.play(UpdateFromAlphaFunc(moving, lambda mobject, alpha: follow(mobject, 1 - alpha)),
                   run_time=run_time / 2, rate_func=smooth)

    # the copy is back where the truss is, so the swap is not seen
    scene.remove(moving)
    scene.add(truss)

    # the motion came back, so the truss can be its usual size again
    play_room_for_motion(scene, truss, [])


def _longer_ground(ground, roll, size):
    """Return a roller's ground made longer by how far the roller rolled.

    The hatch strokes keep their places (the same spacing as Support.make_ground),
    so only new strokes appear at the end that grows.

    Parameters
    ----------
    ground
        The ground as it was, VGroup(line, hatches), as on screen (moved, turned, scaled).
    roll
        How far the roller moved on the screen (only the part along the ground counts).
    size
        The support's size (sets the stroke length and spacing in make_ground).

    Returns
    -------
    A new VGroup(line, hatches).
    """
    line = ground[0]
    start, end = line.get_start(), line.get_end()
    length = np.linalg.norm(end - start)
    along = (end - start) / length
    up = rotate_vector(along, PI / 2)

    # the symbol may be scaled with the truss, so the strokes are scaled too
    scale = length / size
    h, spacing = 0.12 * size * scale, 0.2 * size * scale

    travel = np.dot(roll, along)
    low, high = min(0, travel), max(length, length + travel)
    style = dict(color=line.get_color(), stroke_width=line.get_stroke_width())

    hatches = VGroup()

    # the strokes keep their old spacing; new ones are added where the ground grew
    first = h + spacing * np.ceil(low / spacing)
    for x in np.arange(first, high, spacing):
        top = start + x * along
        hatches.add(Line(top, top - h * along - h * up, **style))

    return VGroup(Line(start + low * along, start + high * along, **style), hatches)

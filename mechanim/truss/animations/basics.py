"""The parts of a truss animation that both methods share.

play_system, play_reaction, play_determinacy and play_summary: the method of
joints and the method of sections both start and end with these.
"""

import math
import numpy as np

from manim import *
from ..maths.common import is_zero
from ..maths.stability import count_determinacy, classify
from ..drawing.labels import boxes_overlap, line_crosses, place_on_line
from ..drawing.equations import reaction_equations, load_parts
from .helpers import (require, show_changes, is_on_screen, play_view, place_equations, equation_backdrop,
                      play_room_for_list, play_full_screen, list_room, fitting_equation, removed_members)
from ...style import *


def play_system(scene, truss):
    """Let the real truss appear: bars and joints together, then supports and loads.

    Called again after truss.add_... or truss.remove_..., it fades in what was added
    and fades out what was removed.

    Parameters
    ----------
    scene
        The scene to play in.
    truss
        The truss, not yet added to the scene, or on screen after truss.add_... / remove_....

    Raises
    ------
    RuntimeError
        If the truss is already on screen and nothing was added or removed.

    Examples
    --------
    play_system(self, truss)
    truss.remove_member("A", "B")
    play_system(self, truss)        # A-B fades out
    """
    if is_on_screen(scene, truss):
        require(truss.removed_parts or truss.added_parts,
                "the truss is already on screen: play_system lets it appear, so call it once, first, "
                "and do not add the truss to the scene yourself (again only after truss.add_... "
                "or truss.remove_...)")
        # fade out what was removed and fade in what was added, in one go
        show_changes(scene, truss)
        return

    # all bars and joints at once, so the truss appears as one piece; the joints are drawn
    # on top, and it takes 3 s so the viewer can follow
    draw_members = [Create(bar) for bar in truss.member_bars]
    scene.play(*draw_members, FadeIn(*truss.node_rings.values()), run_time=3, rate_func=smooth)

    # the supports must lie behind the joints from the start, so they are put at the back
    # while invisible and then faded in
    supports = list(truss.support_symbols.values())
    if supports:
        for support in supports:
            support.set_stroke(opacity=0)
        scene.add(*supports)
        scene.bring_to_back(*supports)
        scene.play(*[support.animate.set_stroke(opacity=1) for support in supports])

    if truss.node_names:
        scene.play(*[Write(name) for name in truss.node_names.values()])

    if truss.load_arrows:
        scene.play(FadeIn(*truss.all_load_arrows()))

    # the angles the exercise gives: first the arc, then its name and size
    if truss.angle_marks:
        scene.play(*[Create(mark[0]) for mark in truss.angle_marks],
                   *[Write(mark[1]) for mark in truss.angle_marks])

    scene.wait()

    # so parts added to the truss later (like reaction arrows) are shown too
    scene.add(truss)


# ---- reactions (free-body diagram) ----

# the error when the truss is not statically determinate
NOT_DETERMINATE = ("play_reaction needs a statically determinate truss: this one is not "
                   "(play_determinacy shows why)")


def play_reaction(scene, truss, show_steps=False):
    """Free-body diagram, from the real truss to the model, and the support reactions.

    With show_steps=True the reactions are first calculated on screen, as by hand.

    Parameters
    ----------
    scene
        The scene to play in.
    truss
        The truss, already on screen (after play_system).
    show_steps
        True shows how the reactions are calculated (equations, lever
        arms); False (default) only shows the results.

    Raises
    ------
    RuntimeError
        If the truss is not on screen.
    ValueError
        If the truss is not statically determinate (use play_determinacy).

    Examples
    --------
    play_reaction(self, truss)                    # only the values
    play_reaction(self, truss, show_steps=True)   # the whole calculation
    """
    show_changes(scene, truss)

    # statics alone cannot find the reactions of a truss that can move or has a support too
    # many: say what to do instead
    if classify(truss.model)["kind"] != "determinate":
        raise ValueError(NOT_DETERMINATE)

    if truss.shows_bars():
        play_view(scene, truss, "abstract", supports="hide")
    else:
        # already the model: only fade out the supports still shown
        on_stage = scene.get_mobject_family_members()
        shown_supports = [support for support in truss.support_symbols.values() if support in on_stage]
        if shown_supports:
            scene.play(*[FadeOut(support) for support in shown_supports])

    # the list of the equations; if it would lie on the truss, the truss moves left now,
    # before the reaction arrows are made
    if show_steps:
        reaction_list = _reaction_list(truss)
        moved = play_room_for_list(scene, truss, reaction_list[2])

    # make the reaction arrows and their labels; they only appear in the next animation
    truss.show_reactions()

    if show_steps:
        _play_reaction_equations(scene, truss, reaction_list)

        # the truss goes back to where it was, if it moved for the list; the arrows go with it
        if moved:
            play_full_screen(scene, truss)
        return

    arrows = truss.all_reaction_arrows()
    if arrows:
        scene.play(LaggedStart(*[FadeIn(arrow) for arrow in arrows], lag_ratio=0.5))

    scene.wait()


# ---- determinacy ----

def play_determinacy(scene, truss):
    """Calculate whether the truss is statically determinate, and show the result.

    Only shows the verdict (determinate, underdeterminate or indeterminate); to show
    a mechanism moving, call play_mechanism.

    Parameters
    ----------
    scene
        The scene to play in.
    truss
        The truss, on screen (after play_system).

    Raises
    ------
    RuntimeError
        If the truss is not on screen.

    Examples
    --------
    play_system(self, truss)
    play_determinacy(self, truss)
    """
    show_changes(scene, truss)
    _play_determinacy_count(scene, truss)


def _play_determinacy_count(scene, truss):
    """Show the counting m + r = 2k and the verdict, top right.

    Parameters
    ----------
    scene
        The scene to play in.
    truss
        The truss on screen.
    """
    num_of_members, num_of_support_reactions, num_of_nodes = count_determinacy(truss.model)

    # the sign between m + r and 2k
    total = num_of_members + num_of_support_reactions
    sign = "=" if total == 2 * num_of_nodes else ("<" if total < 2 * num_of_nodes else ">")

    # kept as separate pieces, so m, r and k (and their numbers) can light up alone
    formula = MathTex("m", "+", "r", "=", "2", "k")
    numbers = MathTex(str(num_of_members), "+", str(num_of_support_reactions),
                      sign, r"2 \cdot", str(num_of_nodes))

    # the verdict from the full test, which also finds a part that can move when the count
    # looks fine
    kind = classify(truss.model)["kind"]
    if kind == "determinate":
        verdict = r"\text{statically determinate}"
    elif kind == "mechanism":
        verdict = r"\text{underdeterminate: it can move}"
    elif kind == "indeterminate":
        verdict = r"\text{statically indeterminate}"
    else:
        verdict = r"\text{one part can move, another has a member to spare}"

    conclusion = MathTex(r"\Rightarrow " + verdict)

    # place all three rows together at the top right, so the longest one still fits
    texts = VGroup(formula, numbers, conclusion).arrange(DOWN, aligned_edge=LEFT).scale(EQUATION_SCALE)
    moved = play_room_for_list(scene, truss, texts)
    backdrop = equation_backdrop(texts)

    scene.play(FadeIn(backdrop), FadeIn(formula))

    # r lights up the reaction arrows if they are shown (only the arrow, not its label); a
    # reaction of 0 has no arrow, so its label lights up; with no arrows, the supports
    shown_reactions = [arrow for arrow in [*truss.all_reaction_arrows(), *truss._all_free_body_arrows()]
                       if arrow in truss.submobjects]
    if shown_reactions:
        reaction_shafts = [arrow.shaft if arrow.shows_arrow else arrow.label for arrow in shown_reactions]
    else:
        reaction_shafts = [symbol for symbol in truss.support_symbols.values() if symbol in truss.submobjects]

    # members and nodes as they are on screen: bars and rings, or lines and dots
    letters_and_parts = [
        (formula[0], truss.members(), DETERMINACY_COLORS["m"]),
        (formula[2], reaction_shafts, DETERMINACY_COLORS["r"]),
        (formula[5], truss.nodes(), DETERMINACY_COLORS["k"]),
    ]

    for letter, parts, colour in letters_and_parts:
        highlights = [Indicate(letter, color=colour)]
        for part in parts:
            highlights.append(Indicate(part, color=colour))
        scene.play(*highlights)
        scene.wait(0.5)

    # the numbers, each lit up in the colour of its letter
    scene.play(FadeIn(numbers))
    scene.play(*[Indicate(numbers[index], color=DETERMINACY_COLORS[letter])
                 for index, letter in [(0, "m"), (2, "r"), (5, "k")]])

    scene.play(FadeIn(conclusion))
    scene.wait(2)

    # clear the screen for the next part
    # the panel fades on its own: in one FadeOut with the text it would be drawn on top of it
    scene.play(FadeOut(backdrop), FadeOut(texts))

    # the truss goes back to where it was, if it moved for the count
    if moved:
        play_full_screen(scene, truss)


# ---- reaction equations and lever arms (play_reaction) ----

def _reaction_list(truss):
    """Build the list of the reaction equations, top right; nothing is played.

    Parameters
    ----------
    truss
        The truss.

    Returns
    -------
    (title, rows, everything): rows is a list of (symbol_row, value_row,
    result_row, name), everything the whole list, at EQUATION_SCALE and placed.
    """
    title = Tex("Support reactions")
    width = list_room(truss)[0]
    rows = []
    for sum_title, symbols, values, name, value in reaction_equations(truss):
        prefix = r"\textstyle" + sum_title + r":\quad "
        symbol_row, value_row = fitting_equation(prefix, symbols, values, width)
        result_row = MathTex(r"\Rightarrow\ " + name + " = " + truss.format_force(value))
        rows.append((symbol_row, value_row, result_row, name))

    # laid out like the force list of a joint: top right, one equation per line with its
    # result behind it, or under it if there is no room beside it
    wider = [max(row[0], row[1], key=lambda mobject: mobject.width) for row in rows]
    lines = []
    for row, wide in zip(rows, wider):
        if (wide.width + 0.5 + row[2].width) * EQUATION_SCALE <= width:
            lines.append(VGroup(wide, row[2]).arrange(RIGHT, buff=0.5))
        else:
            line = VGroup(wide, row[2]).arrange(DOWN, buff=0.15, aligned_edge=LEFT)
            row[2].shift(RIGHT * 0.5)
            lines.append(line)

    VGroup(title, *lines).arrange(DOWN, aligned_edge=LEFT)
    for (symbol_row, value_row, _, _), wide in zip(rows, wider):
        symbol_row.move_to(wide, aligned_edge=LEFT)
        value_row.move_to(wide, aligned_edge=LEFT)

    everything = VGroup(title, *[part for row in rows for part in row[:3]])
    everything.scale(EQUATION_SCALE)
    place_equations(truss, everything)
    return title, rows, everything


def _play_reaction_equations(scene, truss, reaction_list):
    """Calculate the support reactions on screen, from unknown arrows to known ones.

    Each reaction starts as an arrow in its positive direction with "?"; a negative
    result turns the arrow round.

    Parameters
    ----------
    scene
        The scene to play in.
    truss
        The truss, on screen, after show_reactions.
    reaction_list
        The list from _reaction_list.
    """
    title, rows, everything = reaction_list

    # the arrow of each reaction and its positive direction
    arrow_of = {}
    positive = {}
    for node_name, arrows_at_node in truss.reaction_arrows.items():
        angle = math.radians(truss.model.supports[node_name].get("angle", 0))
        names = {"Rx": f"{node_name}_x", "Ry": f"{node_name}_y", "R": node_name}
        directions = {"Rx": RIGHT, "Ry": UP, "R": np.array([-math.sin(angle), math.cos(angle), 0])}
        for component, arrow in arrows_at_node.items():
            arrow_of[names[component]] = arrow
            positive[names[component]] = directions[component]

    # first each reaction shows as an unknown arrow with "?"; the real arrows stay hidden
    # until their value is known
    unknown = {}
    for name, arrow in arrow_of.items():
        start, end = arrow.shaft.get_start(), arrow.shaft.get_end()
        # in the same place as the real arrow, but always pointing the positive way; also
        # for a reaction of 0, which has no real arrow
        if np.dot(end - start, positive[name]) < 0:
            start, end = end, start
        shaft = Arrow(start, end, buff=0, color=REACTION_COLOR)
        # the same size as every other text on the truss
        label = MathTex(f"{name} = ?", color=REACTION_COLOR).scale(TRUSS_LABEL_SCALE)
        label.move_to(arrow.label, aligned_edge=LEFT)
        box = BackgroundRectangle(label, fill_opacity=1, buff=0.05)
        # what the unknown arrow turns into: the real arrow
        target_shaft = arrow.shaft.copy()
        target_label = VGroup(arrow.label_box.copy(), arrow.label.copy())
        unknown[name] = (shaft, VGroup(box, label), target_shaft, target_label)

    for arrow in arrow_of.values():
        arrow.save_state()
        arrow.set_opacity(0)

    if unknown:
        scene.play(*[GrowArrow(shaft) for shaft, _, _, _ in unknown.values()],
                   *[FadeIn(label) for _, label, _, _ in unknown.values()])

    # placed again: the reaction arrows are there now, and a label may reach into the list
    place_equations(truss, everything)
    backdrop = equation_backdrop(everything)

    scene.play(FadeIn(backdrop), FadeIn(title))
    for index, (symbol_row, value_row, result_row, name) in enumerate(rows):
        scene.play(FadeIn(symbol_row))
        # the first equation (the moment) also draws its lever arms on the truss
        arms = _lever_arm_drawings(truss) if index == 0 else VGroup()
        if len(arms):
            scene.play(Create(arms))
        # then the same equation with the numbers put in
        if symbol_row.tex_string != value_row.tex_string:
            scene.wait(EQUATION_SYMBOLS_PAUSE)
            scene.play(Transform(symbol_row, value_row), run_time=EQUATION_VALUES_RUN_TIME)
        scene.play(FadeIn(result_row))
        if len(arms):
            scene.play(FadeOut(arms))
        if name in unknown:
            # the "?" turns into the value; a negative result turns the arrow round
            shaft, label, target_shaft, target_label = unknown[name]
            scene.play(Transform(shaft, target_shaft), Transform(label, target_label))
            # swap the unknown arrow for the real one, which looks the same
            scene.remove(shaft, label)
            arrow = arrow_of[name]
            arrow.restore()
            if arrow not in scene.get_mobject_family_members():
                scene.add(arrow)

    scene.wait()
    scene.play(FadeOut(backdrop), FadeOut(title, *[row[0] for row in rows], *[row[2] for row in rows]))


def _lever_arm_drawings(truss):
    """Draw the lever arms of the moment equation about the pin (reaction_equations).

    One dashed lever arm per force in the equation; a force through the pin has none.

    Parameters
    ----------
    truss
        The truss on screen.

    Returns
    -------
    A VGroup of one VGroup(arm, [extension], name) per lever arm; nothing is played.
    """
    model = truss.model
    pin = next(name for name, support in model.supports.items() if support["kind"] == "pin")
    roller = next(name for name, support in model.supports.items() if support["kind"] == "roller")
    pin_point = np.array([model.get_node(pin)["x"], model.get_node(pin)["y"]])

    # each force with a lever arm: its name, where it acts, and the direction it acts in
    forces = []
    for node_name, load in model.loads.items():
        point = (model.get_node(node_name)["x"], model.get_node(node_name)["y"])
        for _, part_x, part_y, name in load_parts(load["Fx"], load["Fy"], node_name):
            if not is_zero(part_y):
                forces.append((name, point, (0, 1)))
            if not is_zero(part_x):
                forces.append((name, point, (1, 0)))

    roller_angle = model.supports[roller].get("angle", 0)
    roller_name = f"{roller}_y" if roller_angle % 360 == 0 else roller
    forces.append((roller_name, (model.get_node(roller)["x"], model.get_node(roller)["y"]),
                   (-math.sin(math.radians(roller_angle)), math.cos(math.radians(roller_angle)))))

    # each lever arm on screen: from the pin to where it meets the force's line
    pin_screen = truss.node_position(pin)
    arms = []
    for arm_name, point, direction in forces:
        point, direction = np.array(point, dtype=float), np.array(direction, dtype=float)
        foot = point + direction * np.dot(pin_point - point, direction)
        if np.linalg.norm(foot - pin_point) > 1e-9:
            arms.append((arm_name, pin_screen, truss.point_position(*foot), truss.point_position(*point)))

    # lever arms in the same direction would lie on each other, so they are drawn beside the
    # truss like dimension lines, one row each, the shortest nearest
    groups = {}
    for arm in arms:
        key = tuple(np.round(normalize(arm[2] - arm[1]), 3))
        groups.setdefault(key, []).append(arm)

    load_arrows = truss.all_load_arrows()
    placed = [arrow.label for arrow in [*load_arrows, *truss.all_reaction_arrows()] if arrow.label is not None]

    # the lever arms drawn so far: a later name must not lie on them
    lines = []
    drawings = VGroup()
    for key, group in groups.items():
        group.sort(key=lambda arm: np.linalg.norm(arm[2] - arm[1]))
        side = rotate_vector(np.array(key, dtype=float), PI / 2)
        # use the side where the rows lie on fewer things
        options = [_dimension_rows(truss, group, side, load_arrows, placed, lines),
                   _dimension_rows(truss, group, -side, load_arrows, placed, lines)]
        rows, _, row_lines = min(options, key=lambda option: option[1])
        placed += [row[-1] for row in rows]
        lines += row_lines
        drawings.add(*rows)

    return drawings


def _dimension_rows(truss, arms, side, arrows, labels, lines):
    """Draw lever arms that point the same way in separate rows, so they do not lie on each other.

    Drawn from the pin, two lever arms in the same direction (e.g. of two vertical
    loads) would cover each other. Each one gets its own row beside the truss instead,
    like a dimension line: the shortest nearest the truss, each longer one a row further
    out, with its name on it.

    Parameters
    ----------
    truss
        The truss on screen.
    arms
        (name, pin, foot, force point) on screen, shortest first.
    side
        Unit vector to the side the rows go to.
    arrows
        Arrows the names must not lie on.
    labels
        Texts the lines and names must not lie on.
    lines
        Lines drawn before (plain Lines) the names must not lie on.

    Returns
    -------
    (rows, score, row_lines): one VGroup(line, extensions..., name) per arm, how bad
    this side is (what the rows lie on, counted heavily, then how far out they are),
    and the rows' lines as plain Lines, for the next rows to avoid.
    """
    rows = []
    row_lines = []
    conflicts = 0
    distance = 0
    for arm_name, pin, foot, point in arms:
        name = MathTex(f"a_{{{arm_name}}}", color=LEVER_ARM_COLOR).scale(TRUSS_LABEL_SCALE)

        def blocked(distance_out):
            # the row and its name must not lie on a text (such as a load's label)
            start, end = pin + side * distance_out, foot + side * distance_out
            name.next_to((start + end) / 2, np.round(side, 6), buff=0.08)
            line = Line(start, end)
            texts = [*labels, *[row[-1] for row in rows]]
            return (any(line_crosses(line, text) for text in texts)
                    or any(boxes_overlap(name, text) for text in texts)
                    or any(boxes_overlap(name, arrow.shaft, gap=0.12) for arrow in arrows)
                    or any(line_crosses(other, name) for other in [*lines, *row_lines]))

        # move one row further out, and further until it lies on no text
        distance = distance + 0.35
        while blocked(distance) and distance < 3:
            distance += 0.15
        shift = side * distance
        start, end = pin + shift, foot + shift
        row = VGroup(DashedLine(start, end, color=LEVER_ARM_COLOR, dash_length=0.1))
        # thin lines from the pin and from the force to the dimension line, and the force's
        # line extended to meet it
        thin = dict(color=LEVER_ARM_COLOR, stroke_width=1.5, stroke_opacity=0.6)
        row.add(Line(pin, start, **thin), Line(foot, end, **thin))
        if np.linalg.norm(foot - point) > 1e-6:
            row.add(DashedLine(point, foot, dash_length=0.06, **thin))
        name.next_to((start + end) / 2, np.round(side, 6), buff=0.08)
        row.add(name)
        rows.append(row)
        row_lines.append(Line(start, end))
        conflicts += truss.text_conflicts(name, arrows, [*labels, *[r[-1] for r in rows[:-1]]])
        # checked as one line, because the dashes are separate pieces
        conflicts += sum(line_crosses(Line(start, end), label) for label in labels)

    return rows, 10 * conflicts + distance, row_lines

def play_summary(scene, truss):
    """The whole result on one screen, and only now tension and compression.

    Member numbers on the truss, a table of all forces on the right, then the
    colours for compression, tension and zero force. Needs play_room_on_right first.

    Parameters
    ----------
    scene
        The scene to play in.
    truss
        The solved truss, on the left of the screen (after make_room_on_right).

    Raises
    ------
    RuntimeError
        If the truss is not on screen, not solved, or has not made room
        on the right for the table.
    """
    show_changes(scene, truss)
    require(truss.solution is not None, "solve the truss first: truss.solve('method_of_joints')")
    require(truss.has_room_on_right, "make room for the table first: play_room_on_right(self, truss)")

    # the force of every member
    forces = truss.solution["member_forces"]

    # ---- member numbers on the truss, so the table rows can be found there ----
    # a number must not lie on a load or reaction arrow or its label
    obstacles = []
    for arrow in [*truss.all_load_arrows(), *truss.all_reaction_arrows()]:
        obstacles.extend(arrow.submobjects)

    member_numbers = {}
    for member_index, line in enumerate(truss.member_lines):
        # the same size as the labels next to it
        number = MathTex(str(truss.member_number(member_index))).scale(TRUSS_LABEL_SCALE)
        place_on_line(number, line, obstacles)
        # a black box behind the number, so the member line does not run through it
        box = BackgroundRectangle(number, fill_opacity=1, buff=0.05)
        member_numbers[member_index] = VGroup(box, number)

    # ---- table: one row per member, white until its group gets its colour ----
    title = Tex("Member forces")
    rows = VGroup()
    row_of_member = {}

    # the members of each colour group, in the order they get their colour
    compression_members = []
    tension_members = []
    zero_force_members = []

    for member_index, N in forces.items():
        row = MathTex(fr"N_{{{truss.member_number(member_index)}}} = " + truss.format_force(N))
        rows.add(row)
        row_of_member[member_index] = row
        if is_zero(N):
            zero_force_members.append(member_index)
        elif N < 0:
            compression_members.append(member_index)
        else:
            tension_members.append(member_index)

    # long tables go in two columns, so they stay readable
    if len(rows) > 8:
        rows.arrange_in_grid(cols=2, col_alignments="ll", flow_order="dr", buff=(0.6, 0.25))
    else:
        rows.arrange(DOWN, aligned_edge=LEFT)

    # ---- legend: a short line in each colour with its meaning ----
    groups = [(COMPRESSION_COLOR, "compression", compression_members),
              (TENSION_COLOR, "tension", tension_members),
              (ZERO_FORCE_COLOR, "zero-force member", zero_force_members)]

    # only groups that have members
    groups = [group for group in groups if group[2]]

    legend = VGroup()
    for color, meaning, members in groups:
        sample = Line(ORIGIN, RIGHT * 0.5, color=color, stroke_width=6)
        legend.add(VGroup(sample, Tex(meaning)).arrange(RIGHT))

    legend.arrange(DOWN, aligned_edge=LEFT)

    column = VGroup(title, rows, legend)

    # at the place of the joints' force list, but never on the truss; made smaller if it
    # does not fit
    column.arrange(DOWN, aligned_edge=LEFT, buff=0.4).scale(PANEL_TEXT_SCALE)
    left_edge = max(TRUSS_PANEL_LEFT, truss.get_right()[0] + 0.3)
    room_width = config.frame_width / 2 - left_edge - 0.3
    room_height = config.frame_height - 0.6
    if column.width > room_width:
        column.scale_to_fit_width(room_width)
    if column.height > room_height:
        column.scale_to_fit_height(room_height)

    # centred in height, with its left edge on the line
    column.move_to(ORIGIN).align_to(RIGHT * left_edge, LEFT)

    # ---- play: numbers, white table, then the colours group by group ----
    # the zero-force members were faded before the joints; now they come back
    removed_lines = [truss.member_lines[index] for index in removed_members(truss)]
    if removed_lines:
        scene.play(*[line.animate.set_opacity(1) for line in removed_lines])

    # part of the truss, so they move with it and later play_ functions can take them away;
    # added unseen and then faded in
    truss.member_numbers = member_numbers
    for member_number in member_numbers.values():
        truss.add(member_number.set_opacity(0))
    scene.play(LaggedStart(*[member_number.animate.set_opacity(1) for member_number in member_numbers.values()],
                           lag_ratio=0.1))
    scene.play(FadeIn(title))
    scene.play(LaggedStart(*[FadeIn(row) for row in rows], lag_ratio=0.2))
    scene.wait()

    # one group at a time: its legend entry appears, and its members and rows take the
    # colour
    for entry, (color, meaning, members) in zip(legend, groups):
        colouring = [FadeIn(entry)]
        for index in members:
            colouring.append(truss.member_lines[index].animate.set_color(color))
            colouring.append(row_of_member[index].animate.set_color(color))
        scene.play(*colouring)

        # the zero-force members already have their colour: they flash, so they are seen;
        # the legend and their rows already name them
        if meaning == "zero-force member" and members:
            scene.play(*[Indicate(truss.member_lines[index], color=color) for index in members])
        scene.wait(0.5)

    scene.wait(2)

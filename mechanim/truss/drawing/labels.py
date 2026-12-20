"""Label placement: where a text on the truss goes so it lies on nothing.

A label must not lie on a member, node, arrow or another label, and must stay on screen.
"""

import numpy as np

from manim import *
from ...loads import PointLoadArrow
from ...style import (TRUSS_LABEL_SCALE, TRUSS_BAR_WIDTH, FORCE_LABEL_NAME_GAP, FORCE_LABEL_DIGIT_GAP,
                      FORCE_LABEL_UNIT_GAP)
from ..maths.common import is_zero, short_places


def force_label(value, unit, name=None, sign=False):
    """Return a force label like "F_B = 10 N" or "+7.07 N": the one look of every force on the truss.

    Fixed and changing forces (loads, reactions, members) all use it, so a
    label looks the same in every animation and can change its value
    (set_force_value). Numbers as number_text: at most 2 decimals, 0 as "0".

    Parameters
    ----------
    value
        The force.
    unit
        The force unit, e.g. "N".
    name
        LaTeX of the force's name, e.g. "F_{B}"; None = only the number.
    sign
        True writes "+" for a positive force (member forces).

    Returns
    -------
    A VGroup: (name with "=", number) or (number,), at TRUSS_LABEL_SCALE, white.

    Examples
    --------
    label = force_label(10, "N", name="F_{B}").set_color(LOAD_COLOR)
    """
    number = DecimalNumber(0, include_sign=sign, unit=rf"\mathrm{{{unit}}}",
                           digit_buff_per_font_unit=FORCE_LABEL_DIGIT_GAP,
                           unit_buff_per_font_unit=FORCE_LABEL_UNIT_GAP)
    number.signed = sign
    parts = [MathTex(f"{name} =")] if name is not None else []
    label = VGroup(*parts, number).scale(TRUSS_LABEL_SCALE)
    return set_force_value(label, value)


def set_force_value(label, value):
    """Set the number of a force_label to a value; the label keeps its look and colour.

    Parameters
    ----------
    label
        From force_label.
    value
        The new force.

    Returns
    -------
    The label, for chaining.
    """
    number = label[-1]
    color = number.get_color()
    value = 0 if is_zero(value) else value
    # no "+" on a zero, as in number_text
    number.include_sign = number.signed and value != 0
    number.num_decimal_places = short_places(value)
    number.set_value(value).set_color(color)

    if len(label) > 1:
        # after "=" with the gap LaTeX leaves, on the same baseline as the name
        name = label[0]
        number.next_to(name, RIGHT, buff=FORCE_LABEL_NAME_GAP * number.font_size)
        number.align_to(name[0][0], DOWN)

    return label


class TrussLabels:
    """The label placement of Truss (a mixin: Truss inherits these methods).

    Uses the truss's member_lines, node_dots, load_arrows and reaction
    arrows, so it only works as part of a Truss.
    """

    def place_on_best_spot(self, text, spots, arrows=(), others=(), buff=MED_SMALL_BUFF):
        """Put a text next to the first free spot, else next to the least crowded one.

        Parameters
        ----------
        text
            The label or name to place.
        spots
            (point, side) pairs in the order to try, e.g. (middle of an arrow, UP).
        arrows
            Arrows or lines it must not touch.
        others
            Texts or other mobjects it must not touch.
        buff
            The gap between the text and the point.

        Returns
        -------
        The conflicts at the chosen spot; 0 = it found a free one.
        """
        best_spot, fewest = spots[0], None
        for point, side in spots:
            # rounded, so tiny rounding errors do not push the text to the wrong side
            text.next_to(point, np.round(side, 6), buff=buff)
            conflicts = self.text_conflicts(text, arrows, others)
            if conflicts == 0:
                return 0
            if fewest is None or conflicts < fewest:
                best_spot, fewest = (point, side), conflicts

        text.next_to(best_spot[0], np.round(best_spot[1], 6), buff=buff)
        return fewest

    def free_sides_at_node(self, node_name, support_shown=True):
        """Return the 8 directions around a node, best first, for a text next to it.

        Best is away from the members at the node (outside the truss);
        directions into the node's own support symbol are left out.

        Parameters
        ----------
        node_name
            The node.
        support_shown
            False keeps the directions into the support too (e.g. while
            reaction arrows are shown instead).

        Returns
        -------
        A list of unit vectors.
        """
        point = self.node_position(node_name)

        # away from the members: opposite to where they point from the node on average
        away = np.zeros(3)
        for member in self.model.members:
            if node_name in (member["start"], member["end"]):
                other = member["end"] if member["start"] == node_name else member["start"]
                away -= normalize(self.node_position(other) - point)

        if np.linalg.norm(away) < 1e-6:
            away = UP

        sides = [rotate_vector(RIGHT, k * PI / 4) for k in range(8)]
        if support_shown and node_name in self.support_symbols:
            ground = rotate_vector(DOWN, np.radians(self.model.supports[node_name]["angle"]))
            sides = [side for side in sides if np.dot(side, ground) < 0.1]
            # a pin's horizontal reaction arrow lies on the outer side
            if self.model.supports[node_name]["kind"] == "pin":
                middle_x = np.mean([node["x"] for node in self.model.nodes.values()])
                outer = LEFT if self.model.get_node(node_name)["x"] < middle_x else RIGHT
                sides = [side for side in sides if np.dot(side, outer) < 0.9]

        sides.sort(key=lambda side: -np.dot(side, normalize(away)))
        return sides

    def _place_node_name(self, node_name):
        """Return the node's name (e.g. "A"), next to the node on a free side.

        Parameters
        ----------
        node_name
            The node.

        Returns
        -------
        A MathTex, placed but not added to anything.
        """
        name = MathTex(node_name).scale(TRUSS_LABEL_SCALE * 1.2)
        point = self.node_position(node_name)
        sides = self.free_sides_at_node(node_name)
        arrows = self.all_load_arrows()

        # the other supports; its own is skipped, as its symbol touches every spot beside
        # the node
        others = [*[symbol for name, symbol in self.support_symbols.items() if name != node_name],
                  *self.angle_labels(),
                  # load labels are left out, as they are placed later and avoid the names
                  # the arrow heads at the nodes too
                  *[arrow.shaft.tip for arrow in arrows if getattr(arrow.shaft, "tip", None) is not None]]

        # clear of the bar and its ring, not only of the line; each side close to the node
        # first, then a bit further out
        spots = [(point + extra * side, side) for side in sides for extra in (0, 0.2)]
        self.place_on_best_spot(name, spots, arrows, others, buff=0.6 * TRUSS_BAR_WIDTH + 0.05)
        return name

    def _place_name_beside_load(self, node_name, name):
        """Find spots for a node's name and its load labels together, both free if they can be.

        For a new load in the way of the name: placed one after the other, the
        first could take the only free spot (e.g. the name above the node, the
        label then pushed onto the support).

        Parameters
        ----------
        node_name
            The node with the new load.
        name
            Its name (it is moved; put it back if it should only move later).

        Returns
        -------
        The name's new centre; the load labels are on their spots.
        """
        point = self.node_position(node_name)
        arrows = list(self.load_arrows[node_name].values())
        shown_supports = [support for support in self.support_symbols.values() if support in self.submobjects]
        # as for the name alone: its own support is left out, it touches every spot by the node
        name_others = [*[symbol for other, symbol in self.support_symbols.items() if other != node_name],
                       *self.angle_labels()]

        # each spot of the name, a little further out too; the labels take their best spots
        # around it
        best = None
        for side in self.free_sides_at_node(node_name):
            for extra in (0, 0.2, 0.4):
                name.next_to(point + extra * side, np.round(side, 6), buff=0.6 * TRUSS_BAR_WIDTH + 0.05)
                self.node_names[node_name] = name
                self._place_load_labels(nodes=[node_name])
                conflicts = self.text_conflicts(name, self.all_load_arrows(),
                                                [*name_others, *[arrow.label for arrow in arrows]])
                conflicts += sum(self._label_conflicts(arrow, [], shown_supports) for arrow in arrows)
                if best is None or conflicts < best[0]:
                    best = (conflicts, name.get_center())
                if conflicts == 0:
                    return best[1]

        # none is free: the least crowded, with the labels placed around it again
        name.move_to(best[1])
        self._place_load_labels(nodes=[node_name])
        return best[1]

    def _place_load_labels(self, nodes=None):
        """Put each load label on a free spot (see _place_label).

        Parameters
        ----------
        nodes
            Only the loads at these nodes (e.g. one just added, so the others
            stay where they are on screen); None = all.
        """
        shown_supports = [support for support in self.support_symbols.values() if support in self.submobjects]
        all_arrows = [*self.all_load_arrows(), *self.all_reaction_arrows()]

        for node_name, parts in self.load_arrows.items():
            if nodes is not None and node_name not in nodes:
                continue
            for arrow in parts.values():
                others = [other for other in all_arrows if other is not arrow]
                # the other load labels, including the other part's label at this node
                other_labels = [other.label for other in self.all_load_arrows() if other is not arrow]
                other_labels += list(self.member_labels.values()) + self.angle_labels()
                beside = arrow.beside_direction()
                preferred = [(arrow.shaft.get_center(), beside), (arrow.shaft.get_center(), -beside)]
                self._place_label(arrow, self.node_position(node_name), preferred, others,
                                  shown_supports, other_labels)

    def _place_reaction_labels(self, reaction_arrows=None):
        """Put each reaction label on a free spot (see _place_label).

        Parameters
        ----------
        reaction_arrows
            {node name: {component: arrow}}; None = reaction_arrows (e.g.
            free_body_arrows for the abstract view).
        """
        if reaction_arrows is None:
            reaction_arrows = self.reaction_arrows

        all_arrows = [*self.all_load_arrows(),
                      *[arrow for arrows_at_node in reaction_arrows.values() for arrow in arrows_at_node.values()]]

        # the member labels too, if they are already shown
        placed_labels = [arrow.label for arrow in self.all_load_arrows()] + list(self.member_labels.values())
        placed_labels += self.angle_labels()

        for node_name, arrows_at_node in reaction_arrows.items():
            node_point = self.node_position(node_name)
            for component, arrow in arrows_at_node.items():
                if component == "Rx":
                    preferred = [(arrow.shaft.get_center(), UP)]
                else:
                    free_end = self._free_end(arrow, node_point)
                    preferred = [(free_end, free_end - node_point)]
                others = [other for other in all_arrows if other is not arrow]
                self._place_label(arrow, node_point, preferred, others, other_labels=placed_labels)
                placed_labels.append(arrow.label)

    def move_labels_to_free_spots(self):
        """Find a free spot for every load and reaction label again; returns the animations.

        Use it after the truss moved (e.g. make_room_on_right).

        Returns
        -------
        The list of animations (empty if no label has to move).
        """
        arrows = [arrow for arrow in [*self.all_load_arrows(), *self.all_reaction_arrows()]
                  if arrow.label is not None]
        old_centres = [arrow.label.get_center() for arrow in arrows]

        self._place_load_labels()
        self._place_reaction_labels()

        animations = []
        for arrow, old_centre in zip(arrows, old_centres):
            shift = arrow.label.get_center() - old_centre

            # a hidden arrow's label just takes its new spot: animating it would make it appear
            if np.linalg.norm(shift) < 1e-3 or arrow not in self.submobjects:
                continue

            parts = [arrow.label] + ([arrow.label_box] if arrow.label_box is not None else [])

            # to the other side of its arrow: a slide would run over the arrow and the node's
            # name, so it fades out where it was and fades in on its new spot (the box first,
            # so its copy is drawn under the text's copy and does not hide it)
            if line_crosses(Line(old_centre, arrow.label.get_center()), arrow.shaft):
                for part in reversed(parts):
                    animations += [FadeOut(part.copy().shift(-shift)), FadeIn(part)]
                continue

            # put it back where it is on screen, then slide it to the new spot
            for part in parts:
                part.shift(-shift)
                animations.append(part.animate.shift(shift))

        return animations

    def label_moves_at_joint(self, node_name, extra_arrows, extra_mobjects):
        """Find free spots for the load / reaction labels while a joint is solved.

        Parameters
        ----------
        node_name
            The joint.
        extra_arrows
            The force arrows drawn at the joint.
        extra_mobjects
            The force names drawn at the joint.

        Returns
        -------
        A list of (mobject, shift) pairs: play mobject.animate.shift(shift) to
        move a label away and mobject.animate.shift(-shift) to bring it back.
        Nothing is moved on screen here.
        """
        all_arrows = [*self.all_load_arrows(), *self.all_reaction_arrows()]

        # every arrow with a label, and its node: loads first, then reactions
        labelled = [(name, arrow) for name, parts in self.load_arrows.items() for arrow in parts.values()]
        for name, arrows_at_node in self.reaction_arrows.items():
            labelled += [(name, arrow) for arrow in arrows_at_node.values()]

        labelled = [(name, arrow) for name, arrow in labelled if arrow.label is not None]

        moves = []
        for owner, arrow in labelled:
            others = [other for other in all_arrows if other is not arrow]
            other_labels = [other.label for other in others if other.label is not None] + self.angle_labels()
            obstacles_arrows = [*others, *extra_arrows]
            touched_by_joint = (any(line_crosses(shaft, arrow.label) for shaft in extra_arrows)
                                or any(boxes_overlap(arrow.label, name) for name in extra_mobjects))
            if owner == node_name:
                # a label at this joint moves if it lies on anything
                needs_move = self.text_conflicts(arrow.label, [arrow.shaft, *obstacles_arrows],
                                                 [*extra_mobjects, *other_labels]) > 0
            else:
                # a label elsewhere only moves out of the joint's way
                needs_move = touched_by_joint
            if not needs_move:
                continue
            old_centre = arrow.label.get_center()
            was_on = [boxes_overlap(arrow.label, mobject) for mobject in extra_mobjects]
            self._place_label(arrow, self.node_position(owner), [], obstacles_arrows, extra_mobjects, other_labels)
            shift = arrow.label.get_center() - old_centre

            # never onto the list or a force name it was not on before: with only such spots
            # left, it stays
            now_on = [boxes_overlap(arrow.label, mobject) for mobject in extra_mobjects]
            if any(now and not before for now, before in zip(now_on, was_on)):
                arrow.label.shift(-shift)
                if arrow.label_box is not None:
                    arrow.label_box.shift(-shift)
                continue

            # put it back where it is on screen; the animation moves it
            parts = [arrow.label] + ([arrow.label_box] if arrow.label_box is not None else [])
            for part in parts:
                part.shift(-shift)
                if np.linalg.norm(shift) > 1e-3:
                    moves.append((part, shift))

        return moves

    def _place_label(self, arrow, node_point, preferred, other_arrows, other_mobjects=(), other_labels=None):
        """Put an arrow's label on the first free spot, else on the least crowded one.

        Parameters
        ----------
        arrow
            The PointLoadArrow whose label is placed.
        node_point
            The joint the arrow belongs to.
        preferred
            (point, direction) pairs to try first, e.g. (middle, UP).
        other_arrows
            Arrows the label must not touch.
        other_mobjects
            More things to avoid, e.g. support symbols.
        other_labels
            Labels it must not touch; None = the labels of other_arrows.
        """
        if other_labels is None:
            other_labels = [other.label for other in other_arrows if other.label is not None]
        if arrow.label is None:
            return

        free_end = self._free_end(arrow, node_point)
        start, end = arrow.shaft.get_start(), arrow.shaft.get_end()
        joint_end = start if free_end is end else end

        # beside the middle and the free end first; beside the joint end only as a last
        # choice
        spots = list(preferred)
        for anchor in [arrow.shaft.get_center(), free_end, joint_end]:
            for direction in [UP, RIGHT, DOWN, LEFT]:
                spots.append((anchor, direction))

        # last, the corners at the free end
        for direction in [UR, DR, UL, DL]:
            spots.append((free_end, direction))

        best_spot, fewest = spots[0], None
        for point, direction in spots:
            self._put_label_on_screen(arrow, point, direction)
            conflicts = self._label_conflicts(arrow, other_arrows, [*other_mobjects, *other_labels])
            if conflicts == 0:
                return
            if fewest is None or conflicts < fewest:
                best_spot, fewest = (point, direction), conflicts

        self._put_label_on_screen(arrow, *best_spot)

    def _put_label_on_screen(self, arrow, point, direction):
        """Put an arrow's label next to point, pushed back onto the screen if it sticks out.

        Near the edge of the screen (e.g. a horizontal reaction at the outer
        joint) the label would be cut off; pushed in, it still sits by its arrow.

        Parameters
        ----------
        arrow
            The PointLoadArrow.
        point
            Where the label goes next to.
        direction
            On which side (UP, RIGHT, ...).
        """
        arrow.put_label_next_to(point, direction)
        shift = on_screen_shift(arrow.label)
        if np.linalg.norm(shift) > 0:
            arrow.label.shift(shift)
            if arrow.label_box is not None:
                arrow.label_box.shift(shift)

    def _label_conflicts(self, arrow, other_arrows, other_mobjects=()):
        """Count what an arrow's label lies on: members, nodes, arrows, other things, the screen edge.

        Parameters
        ----------
        arrow
            The PointLoadArrow whose label is checked.
        other_arrows
            Other arrows (only their shafts count here).
        other_mobjects
            More things to avoid, e.g. support symbols and other labels.

        Returns
        -------
        The number of conflicts; 0 = a free spot. Leaving the screen counts 5,
        so a label is rather put on a member than cut off.
        """
        # its own arrow too: the label must sit beside it, not on it
        return self.text_conflicts(arrow.label, [arrow.shaft, *other_arrows], other_mobjects)

    def text_conflicts(self, text, arrows=(), others=()):
        """Count what a text lies on: members, nodes, arrows, other mobjects, the screen edge.

        The one rule for every text placed on the truss (load and reaction
        labels, force names at a joint), so they all avoid the same things.

        Parameters
        ----------
        text
            The label or name to check.
        arrows
            Arrows it must not touch (a PointLoadArrow counts with its shaft).
        others
            More things it must not touch, e.g. other labels or supports.

        Returns
        -------
        The number of conflicts; 0 = a free spot. Lying on another text counts 2
        (a line through a text is easier to read than two texts on each other),
        leaving the screen counts 5, so a text is rather put on a member than cut off.
        """
        conflicts = 0

        # clear of the bar, not only the line: a text right next to the line would lie half
        # on the bar
        conflicts += sum(line_crosses(line, text, gap=0.6 * TRUSS_BAR_WIDTH + 0.05) for line in self.member_lines)
        conflicts += sum(boxes_overlap(text, dot) for dot in self.node_dots.values())

        # the node names count as texts too (if they exist yet)
        conflicts += 2 * sum(boxes_overlap(text, name) for name in getattr(self, "node_names", {}).values()
                             if name is not text)
        conflicts += 2 * sum(boxes_overlap(text, mobject) for mobject in others)

        for arrow in arrows:
            # for a load arrow, only its line counts (its label is checked separately)
            shaft = arrow.shaft if isinstance(arrow, PointLoadArrow) else arrow
            conflicts += line_crosses(shaft, text)

        if np.linalg.norm(on_screen_shift(text)) > 0:
            conflicts += 5

        return conflicts

    def _free_end(self, arrow, node_point):
        """Return the end of an arrow that is not at its joint.

        Parameters
        ----------
        arrow
            A PointLoadArrow at the joint.
        node_point
            The joint.

        Returns
        -------
        The screen point of the free end (tail or tip).
        """
        start, end = arrow.shaft.get_start(), arrow.shaft.get_end()
        if np.linalg.norm(start - node_point) > np.linalg.norm(end - node_point):
            return start

        return end


def boxes_overlap(a, b, gap=0.05):
    """Check whether the bounding boxes of two mobjects overlap (with a small gap).

    Parameters
    ----------
    a, b
        The two mobjects.
    gap
        How close they may come.

    Returns
    -------
    True if the boxes overlap.
    """
    return (a.get_left()[0] < b.get_right()[0] + gap and b.get_left()[0] < a.get_right()[0] + gap
            and a.get_bottom()[1] < b.get_top()[1] + gap and b.get_bottom()[1] < a.get_top()[1] + gap)


def on_screen_shift(mobject, edge=0.1):
    """Return how far a mobject must move to lie fully on the screen.

    Parameters
    ----------
    mobject
        E.g. a label.
    edge
        The space it keeps from the screen's border.

    Returns
    -------
    The shift [x, y, 0]; zero if it is already on the screen.
    """
    half_width = config.frame_width / 2 - edge
    half_height = config.frame_height / 2 - edge
    shift = np.zeros(3)

    if mobject.get_left()[0] < -half_width:
        shift[0] = -half_width - mobject.get_left()[0]
    elif mobject.get_right()[0] > half_width:
        shift[0] = half_width - mobject.get_right()[0]

    if mobject.get_bottom()[1] < -half_height:
        shift[1] = -half_height - mobject.get_bottom()[1]
    elif mobject.get_top()[1] > half_height:
        shift[1] = half_height - mobject.get_top()[1]

    return shift


def line_crosses(line, mobject, gap=0.05):
    """Check whether a line runs through the bounding box of a mobject.

    The box of a sloped line is much bigger than the line, so points along
    the line are checked instead.

    Parameters
    ----------
    line
        The Line.
    mobject
        E.g. a label.
    gap
        How close the line may come.

    Returns
    -------
    True if a point of the line lies in the box.
    """
    left, right = mobject.get_left()[0] - gap, mobject.get_right()[0] + gap
    bottom, top = mobject.get_bottom()[1] - gap, mobject.get_top()[1] + gap

    for proportion in np.linspace(0, 1, 40):
        x, y, _ = line.point_from_proportion(proportion)
        if left < x < right and bottom < y < top:
            return True

    return False


def place_on_line(label, line, obstacles):
    """Put label on line, at the middle if it is free, else a bit towards an end.

    Tries the middle first, then spots further and further from it, then
    spots beside the line (both sides); keeps the middle if none is free.

    Parameters
    ----------
    label
        The mobject to place (e.g. a member number).
    line
        The member line it belongs to.
    obstacles
        Mobjects it must not overlap (arrows, labels).
    """
    proportions = [0.5, 0.35, 0.65, 0.25, 0.75, 0.2, 0.8]
    side = rotate_vector(line.get_unit_vector(), PI / 2) * 0.25

    # on the line first; beside it only if the whole line is taken
    spots = [line.point_from_proportion(p) for p in proportions]
    spots += [line.point_from_proportion(p) + offset for p in [0.5, 0.35, 0.65] for offset in [side, -side]]

    for spot in spots:
        label.move_to(spot)
        if not any(boxes_overlap(label, obstacle) for obstacle in obstacles):
            return

    label.move_to(line.get_center())

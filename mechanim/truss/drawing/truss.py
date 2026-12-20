"""Truss: draws a TrussModel and shows its reactions and member forces.

Usual use in a Scene's construct:

    truss = Truss(model, force_unit="kN")
    play_method_of_joints(self, truss)
"""

# TODO (optional): show the load parts Fx and Fy as separate arrows


import math
import numpy as np

from manim import *
from ...supports import PinSupport, RollerSupport
from ...loads import PointLoadArrow
from ..maths.common import is_zero, support_reactions, number_text
from ..maths.joints import solve_method_of_joints
from ..maths.sections import solve_method_of_sections
from .labels import TrussLabels, on_screen_shift, line_crosses, force_label
from .equations import format_angle, load_parts
from .sections import TrussSectionCut
from ...style import *


class Truss(TrussLabels, TrussSectionCut, VGroup):
    """A TrussModel drawn on screen: first as a real truss (bars and joints),
    then as the model (lines and dots) for the free-body diagram.

    Parameters
    ----------
    model
        The truss to draw.
    origin
        Screen point of the model's (0, 0); None = fit the truss into the
        whole screen.
    scale
        Scene units per metre; None = fit, as for origin.
    force_unit
        Unit of the forces in the model (e.g. "N" or "kN"); only used
        for the labels, the numbers are not converted.
    first_member_number
        The number shown for the first member (index 0); the
        others follow in the order they were added. 1 (the default) counts like
        most exercise sheets (N_1, N_2, ...); 0 shows the index. Only for what is
        shown; in the code members keep their index.
    show_node_names
        True writes each node's name (A, B, ...) next to it.

    Attributes
    ----------
    origin
        Screen point of the model's (0, 0).
    units_per_metre
        Screen units per metre (the scale argument, or the fitted one).
    member_lines
        List of member Lines, same index as model.members.
    member_bars
        List of bars (real look of the members), same index; drawn over
        the lines until show_as_model.
    node_dots
        {node name: Dot}
    node_rings
        {node name: node ring}, drawn over the node dots until
        show_as_model.
    node_names
        {node name: MathTex of the name}; empty if show_node_names is False.
    member_labels
        {member index: force label}, only members that have a label;
        filled by show_member_forces.
    member_numbers
        {member index: VGroup(box, number)}, the member numbers shown by
        play_summary; empty before.
    support_symbols
        {node name: support symbol}, only supported nodes.
    load_arrows
        {node name: {part: load arrow}}, only loaded nodes; part is "F" for a
        load along x or y, "Fx" and "Fy" for one with both parts (load_parts);
        all_load_arrows gives them in one list.
    reaction_arrows
        {node name: {"Rx": arrow, "Ry": arrow}}, filled by
        show_reactions; only components that are not zero. A turned roller has
        one arrow along its reaction instead: {"R": arrow}.
    free_body_arrows
        {node name: {"Rx": arrow, "Ry": arrow}} (or {"R": arrow}), the
        reactions of the abstract view (show_view): their names only, pointing the
        positive way; filled the first time the abstract view is shown.
    angle_marks
        [VGroup(arc, label)], one per model.angles (TrussModel.add_angle).
    view
        "real" or "abstract", the look set by show_view / play_view (starts "real").
    solution
        The solver result ("member_forces", "reactions", "method", "steps"), filled by
        solve; None until then.
    layout
        Where the truss is drawn: "full" (the whole screen, at the start),
        "top" (below the lists at the top) or "right" (left of the lists and
        the summary table on the right); see make_room_for_lists and
        make_full_screen.
    has_room_on_right
        True in the "right" layout (the summary table needs it).

    Examples
    --------
    model = TrussModel()
    ...   # add_node, add_member, add_support, add_load
    truss = Truss(model, force_unit="kN")
    play_method_of_joints(self, truss)
    """

    def __init__(self, model, origin=None, scale=None, force_unit="N", first_member_number=1,
                 show_node_names=True, **kwargs):
        super().__init__(**kwargs)
        self.model = model

        # set before the load arrows below, as their labels use it
        self.force_unit = force_unit
        self.first_member_number = first_member_number

        # the whole screen while no list is shown; the first list moves it once
        # (make_room_for_lists)
        self.layout = "full"

        # the user's values win; only what is left out is fitted to the screen
        fit_origin, fit_scale = self._fit_to_screen(scale)

        # True if the user placed the truss: then make_room_for_points leaves it alone
        self.own_layout = origin is not None or scale is not None

        # points that must stay on screen besides the nodes
        self.extra_points = []

        # the cut of the method of sections while it is on screen
        self.cut_parts = None

        # "real" (bars, joints, supports) or "abstract" (lines, dots, reactions)
        self.view = "real"

        if origin is None:
            origin = fit_origin
        if scale is None:
            scale = fit_scale

        self.origin = origin

        # not called "scale", as Manim already uses that name for a method
        self.units_per_metre = scale
        self.member_lines = []
        self.member_bars = []
        self.member_labels = {}
        self.member_numbers = {}
        self.node_dots = {}
        self.node_rings = {}
        self.node_names = {}
        self.support_symbols = {}
        self.load_arrows = {}
        self.reaction_arrows = {}
        self.free_body_arrows = {}
        self.solution = None

        # how much the arrows and labels were shrunk; other text on the truss uses it to
        # match
        self.symbol_scale = 1

        # parts removed or added, waiting for the next play_system to fade them out or in
        self.removed_parts = []
        self.added_parts = []

        # node names that step aside for a new load arrow at the next play_system
        self.name_moves = {}

        # load arrows that slide to a new place at the next play_system
        self.load_moves = []

        # the supports first, so a member running past a support is drawn over it
        for node_name in self.model.supports:
            self.support_symbols[node_name] = self._make_support(node_name)
            self.add(self.support_symbols[node_name])

        # then the members, so dots and arrows are drawn on top; the lines hide under the
        # bars until the free-body diagram
        for index in range(len(self.model.members)):
            line, bar = self._make_member(index)
            self.member_lines.append(line)
            self.member_bars.append(bar)

        self.add(*self.member_lines, *self.member_bars)

        for node_name in self.model.nodes:

            screen_point_node = self.node_position(node_name)
            joint = Dot(screen_point_node)
            self.add(joint)
            self.node_dots[node_name] = joint

        # a ring over each dot, like the bolt that holds the bars together, drawn on top of
        # the bars
        for node_name, dot in self.node_dots.items():
            ring = self._make_ring(dot.get_center())
            self.add(ring)
            self.node_rings[node_name] = ring

        for node_name in self.model.loads:
            self.load_arrows[node_name] = self._make_load(node_name)
            self.add(*self.load_arrows[node_name].values())

        # the angles marked in the model, such as those given in an exercise
        self.angle_marks = []
        for angle in self.model.angles:
            mark = self.angle_mark(angle["node"], *angle["members"], name=angle["name"])
            self.add(mark)
            self.angle_marks.append(mark)

        # the node names before the load labels: a name has only a few spots, a load label
        # can move along its arrow
        if show_node_names:
            for node_name in self.model.nodes:
                name = self._place_node_name(node_name)
                self.add(name)
                self.node_names[node_name] = name

        # only now, so the labels can avoid everything else
        self._place_load_labels()

    # ---- the user's methods ----

    def solve(self, method, cut_members=None, part_nodes=None):
        """Solve the truss and store the result in solution; draws nothing.

        Parameters
        ----------
        method
            "method_of_joints" or "method_of_sections".
        cut_members
            Only for the method of sections: the 3 cut members, each as
            its index (e.g. 4) or as its two nodes (e.g. ("L1", "L2")).
        part_nodes
            Only for the method of sections: the nodes of the piece we keep.

        Raises
        ------
        ValueError
            For any other method, or a member that does not exist.

        Examples
        --------
        truss.solve("method_of_joints")
        truss.solve("method_of_sections", [("L1", "L2"), ("U1", "L2"), ("U1", "U2")],
                    ["L0", "L1", "U1"])
        """
        if method == "method_of_joints":
            result = solve_method_of_joints(self.model)

        elif method == "method_of_sections":
            result = solve_method_of_sections(self.model, self._member_indices(cut_members), part_nodes)

        else:
            raise ValueError(f"method must be 'method_of_joints' or 'method_of_sections', got '{method}'")

        self.solution = result

    def show_member_forces(self, method="method_of_joints", cut_members=None, part_nodes=None):
        """Colour the members by their force N and label them, e.g. +9237.67 N.

        For a still picture. Solves first if needed. Works only once.

        Parameters
        ----------
        method
            Only used if not solved yet: "method_of_joints" labels every
            member; "method_of_sections" only the 3 cut members (needs
            cut_members and part_nodes), the others stay grey.
        cut_members
            As in solve.
        part_nodes
            As in solve.

        Raises
        ------
        ValueError
            For any other method.

        Examples
        --------
        truss.show_member_forces()
        truss.show_member_forces("method_of_sections", [1, 4, 11], ["L0", "L1", "U1"])
        """

        # already shown: stop before solving, so the solution keeps matching the screen
        if self.member_labels:
            return

        if self.solution is None:
            self.solve(method, cut_members, part_nodes)

        # the colours are on the lines, so hide the bars
        self.show_as_model()

        # all members (joints) or only the 3 cut ones (sections): colour each line by its
        # force and put a label on a free spot, avoiding the labels placed before it
        for member_index, N in self.solution["member_forces"].items():
            line = self.member_lines[member_index]
            line.set_color(self.member_color(N))
            label = self._member_label(line, N, list(self.member_labels.values()))
            self.add(label)
            self.member_labels[member_index] = label

    def show_reactions(self):
        """Replace the support symbols by reaction arrows (free-body diagram).

        The bars also become lines: the free-body diagram is the model.
        """
        self.show_as_model()

        if self.reaction_arrows:
            for support in self.support_symbols.values():
                self.remove(support)
            self.add(*self.all_reaction_arrows())
            return

        supported_node_reaction_forces = support_reactions(self.model)

        for node_name, reaction_forces in supported_node_reaction_forces.items():

            self.reaction_arrows[node_name] = {}
            Rx = reaction_forces["Rx"]
            Ry = reaction_forces["Ry"]
            node_point = self.node_position(node_name)

            # the side the support symbol was drawn on; the arrows stay on that side
            support_side = rotate_vector(DOWN, np.radians(self.model.supports[node_name]["angle"]))

            # a turned roller pushes in one direction only, so it gets one arrow
            # a reaction of 0 still shows its label, so every reaction counted in m + r = 2k
            # is on screen
            support = self.model.supports[node_name]
            if support["kind"] == "roller" and support.get("angle", 0) % 360 != 0:
                R = math.hypot(Rx, Ry)
                label_R = force_label(R, self.force_unit, name=node_name)
                # a reaction of 0 has no direction: use the way a push from the support
                # would point
                direction = -support_side if is_zero(R) else np.array([Rx, Ry, 0]) / R
                self.reaction_arrows[node_name]["R"] = self._reaction_arrow(
                    node_point, direction, support_side, label_R, show_arrow=not is_zero(R))
                continue

            # the arrow starts at the joint and points out, so it never lies on a member; it
            # shows the direction, so the label only shows the size. A roller has no
            # horizontal reaction.
            if support["kind"] != "roller":
                length_Rx = 1
                if is_zero(Rx):
                    x_middle = np.mean([node["x"] for node in self.model.nodes.values()])
                    direction_Rx = LEFT if self.model.get_node(node_name)["x"] < x_middle else RIGHT
                else:
                    direction_Rx = np.sign(Rx) * RIGHT
                label_Rx = force_label(abs(Rx), self.force_unit, name=f"{node_name}_x")
                arrow_Rx = PointLoadArrow(point = node_point + length_Rx * direction_Rx, length = length_Rx,
                                          angle = self._arrow_angle(direction_Rx[0], 0), color=REACTION_COLOR,
                                          label=label_Rx, label_background=True,
                                          label_side="beside", show_arrow=not is_zero(Rx))
                # as small as the loads and supports, if the truss was shrunk; the text keeps
                # its size
                self._move_arrow(arrow_Rx, ORIGIN, self.symbol_scale, node_point, animate=False)
                self.add(arrow_Rx)
                self.reaction_arrows[node_name]["Rx"] = arrow_Rx

            # above or below the joint, on the side of the support; a reaction of 0 points
            # up
            side_Ry = UP if support_side[1] > 0.5 else DOWN
            label_Ry = force_label(abs(Ry), self.force_unit, name=f"{node_name}_y")
            direction_Ry = (-1 if Ry < 0 and not is_zero(Ry) else 1) * UP
            self.reaction_arrows[node_name]["Ry"] = self._reaction_arrow(
                node_point, direction_Ry, side_Ry, label_Ry, show_arrow=not is_zero(Ry))

        for support in self.support_symbols.values():
            self.remove(support)

        self._place_reaction_labels()

    def _reaction_arrow(self, node_point, direction, side, label, show_arrow=True):
        """Make a reaction arrow on the support's side of the joint and add it.

        Parameters
        ----------
        node_point
            Screen point of the joint.
        direction
            Unit vector of the force.
        side
            Unit vector towards the support's side.
        label
            The label: a force_label, or LaTeX of only the name (free-body diagram).
        show_arrow
            False for a reaction of 0: only the label is seen.

        Returns
        -------
        The arrow (a PointLoadArrow), added to the truss.
        """
        points_away = np.dot(direction, side) > 0
        tip = node_point + (direction if points_away else 0)

        arrow = PointLoadArrow(point=tip, angle=self._arrow_angle(direction[0], direction[1]),
                               color=REACTION_COLOR, label=label,
                               label_scale=TRUSS_LABEL_SCALE, label_background=True,
                               show_arrow=show_arrow)
        # as small as the loads and supports, if the truss was shrunk; the text keeps its size
        self._move_arrow(arrow, ORIGIN, self.symbol_scale, node_point, animate=False)
        self.add(arrow)
        return arrow

    def show_supports(self):
        """Replace the reaction arrows by the support symbols again."""

        self.remove(*self.all_reaction_arrows(), *self._all_free_body_arrows())

        # put the support symbols back behind the members and dots, as at the start
        for support in self.support_symbols.values():
            self.add_to_back(support)

    def show_as_model(self):
        """Show the members as lines and the joints as dots (the mechanical model).

        Removes the bars and node rings that lie over them. Calling it again
        does nothing.
        """
        self.remove(*self.member_bars, *self.node_rings.values())

    def show_as_bars(self):
        """Show the real truss again: bars over the lines, node rings over the dots.

        The node rings and the load arrows are put back on top of the bars, so the
        bars never hide them; the supports stay behind.
        """
        # angle marks and member labels too, if shown, or the bars would hide them
        shown_marks = [mark for mark in [*self.angle_marks, *self.member_labels.values(), *self.member_numbers.values()]
                       if mark in self.submobjects]
        on_top = [*self.node_rings.values(), *self.all_load_arrows(), *shown_marks,
                  *self.node_names.values()]

        # remove and add again in drawing order: bars first, then everything on top
        self.remove(*self.member_bars, *on_top)
        self.add(*self.member_bars, *on_top)

    def show_view(self, view):
        """Show the truss as the abstract model or as the real truss, at once.

        For a still picture; play_view animates the change.

        Parameters
        ----------
        view
            "abstract" or "real".

        Raises
        ------
        ValueError
            For any other view.

        Examples
        --------
        truss.show_view("abstract")
        self.add(truss)
        """
        if view not in ("abstract", "real"):
            raise ValueError(f"view must be 'abstract' or 'real', got '{view}'")
        if view == "abstract":
            self.show_free_body()
        else:
            self.show_supports()
            self.show_as_bars()

        self.view = view

    def show_free_body(self):
        """Show the free-body diagram: lines, dots, and each reaction as an arrow with its name.

        The reactions are not calculated, so it works for every truss.
        """
        self.show_as_model()
        self.remove(*self.support_symbols.values(), *self.all_reaction_arrows())
        if not self.free_body_arrows:
            self._make_free_body_arrows()

        self.add(*self._all_free_body_arrows())

    def _make_free_body_arrows(self):
        """Make the arrows of the free-body diagram (show_free_body) and place their labels."""
        middle_x = np.mean([self.node_position(name)[0] for name in self.model.nodes])
        for node_name, support in self.model.supports.items():
            node_point = self.node_position(node_name)
            support_side = rotate_vector(DOWN, np.radians(self.model.supports[node_name]["angle"]))
            arrows = {}

            # a turned roller pushes in one direction only: one arrow, named after its node
            angle = support.get("angle", 0)
            if support["kind"] == "roller" and angle % 360 != 0:
                direction = np.array([-math.sin(math.radians(angle)), math.cos(math.radians(angle)), 0])
                if np.dot(direction, support_side) > 0:
                    direction = -direction
                arrows["R"] = self._reaction_arrow(node_point, direction, support_side, node_name)
            else:
                # x on the outer side of the truss, never on a member, pointing right
                if support["kind"] != "roller":
                    left = node_point[0] < middle_x
                    tip = node_point if left else node_point + RIGHT
                    arrows["Rx"] = PointLoadArrow(point=tip, angle=self._arrow_angle(1, 0), color=REACTION_COLOR,
                                                  label=f"{node_name}_x", label_scale=TRUSS_LABEL_SCALE,
                                                  label_background=True)
                    self._move_arrow(arrows["Rx"], ORIGIN, self.symbol_scale, node_point, animate=False)
                    self.add(arrows["Rx"])
                # y on the support's side, pointing up
                side_y = UP if support_side[1] > 0.5 else DOWN
                arrows["Ry"] = self._reaction_arrow(node_point, UP, side_y, f"{node_name}_y")
            self.free_body_arrows[node_name] = arrows

        self._place_reaction_labels(self.free_body_arrows)

    def _all_free_body_arrows(self):
        """Return the arrows of the free-body diagram in one list."""
        return [arrow for arrows in self.free_body_arrows.values() for arrow in arrows.values()]

    def make_room_on_right(self, shrink_symbols=True):
        """Move the truss left, so the right of the screen is free; returns the animations.

        In a scene, play_room_on_right(self, truss) is simpler.

        Parameters
        ----------
        shrink_symbols
            False keeps arrows, supports and names at their size (e.g.
            when an arrow's length shows the size of its force).

        Returns
        -------
        The list of animations, for scene.play(*...).

        Examples
        --------
        scene.play(*truss.make_room_on_right())
        """
        origin, scale = self._fit_to_screen(layout="right", extra_points=self.extra_points)
        self.layout = "right"
        return self._move_nodes(origin, scale, animate=True, shrink_symbols=shrink_symbols)

    @property
    def has_room_on_right(self):
        """True in the "right" layout: the right of the screen is free (play_summary needs it)."""
        return self.layout == "right"

    def lists_layout(self):
        """Return where the lists go, so the truss stays as big as it can: "top" or "right".

        A wide, flat truss stays bigger below the lists, a tall one beside them.

        Returns
        -------
        "top" or "right".
        """
        _, top_scale = self._fit_to_screen(layout="top", extra_points=self.extra_points)
        _, right_scale = self._fit_to_screen(layout="right", extra_points=self.extra_points)
        return "top" if top_scale >= right_scale else "right"

    def make_room_for_lists(self):
        """Move the truss so the lists fit beside it (lists_layout); returns the animations.

        In a scene the lists do it themselves, the first time one would lie on
        the truss (play_room_for_list).

        Returns
        -------
        The list of animations, for scene.play(*...).
        """
        if self.lists_layout() == "right":
            return self.make_room_on_right()

        origin, scale = self._fit_to_screen(layout="top", extra_points=self.extra_points)
        self.layout = "top"
        return self._move_nodes(origin, scale, animate=True)

    def make_full_screen(self):
        """Move the truss back to the middle, as big as the screen allows; returns the animations.

        The opposite of make_room_on_right and make_room_for_lists. In a scene,
        play_full_screen(self, truss) is simpler.

        Returns
        -------
        The list of animations, for scene.play(*...).
        """
        origin, scale = self._fit_to_screen(layout="full", extra_points=self.extra_points)
        self.layout = "full"
        return self._move_nodes(origin, scale, animate=True)

    def make_room_for_motion(self, points=()):
        """Fit the truss so these model points stay on screen too; returns the animations.

        For a motion: the points are every place its nodes pass through, so
        nothing leaves the screen while it moves. Without points the truss goes
        back to its usual size and place for its layout. Nothing moves (an
        empty list) if it is there already.

        Parameters
        ----------
        points
            Model points (x, y) in m.

        Returns
        -------
        The list of animations, for scene.play(*...); empty if nothing moves.

        Examples
        --------
        scene.play(*truss.make_room_for_motion([(0.5, 0.7), (0.4, 0.8)]))
        """
        origin, scale = self._fit_to_screen(layout=self.layout, extra_points=[*self.extra_points, *points])
        if np.allclose(origin, self.origin) and np.isclose(scale, self.units_per_metre):
            return []

        return self._move_nodes(origin, scale, animate=True)

    def make_room_for_points(self, points):
        """Fit the truss again so these model points are on the screen too, at once.

        Use it before the truss is on screen. Does nothing if you gave origin or scale.

        Parameters
        ----------
        points
            Model points (x, y) in m, e.g. [(3.0, 3.0), (6.0, 0.0)].

        Examples
        --------
        truss.make_room_for_points([(3.0, 3.0)])
        """
        self.extra_points = [tuple(point) for point in points]
        if self.own_layout:
            return

        origin, scale = self._fit_to_screen(layout=self.layout, extra_points=self.extra_points)
        self._move_nodes(origin, scale, animate=False)

        # the load labels look for a free spot again on the new layout
        self._place_load_labels()

    def _move_nodes(self, origin, scale, animate, shrink_symbols=True):
        """Move the truss to a new origin and scale: the nodes move, everything follows.

        Parameters
        ----------
        origin
            The new screen point of the model's (0, 0).
        scale
            The new screen units per metre.
        animate
            True returns animations for scene.play; False moves everything at once.
        shrink_symbols
            False keeps arrows, supports and names at their size.

        Returns
        -------
        The list of animations (empty if animate is False).
        """
        old_points = {name: self.node_position(name) for name in self.model.nodes}
        old_scale = self.units_per_metre

        # the new origin and scale, so node positions are right from now on
        self.origin, self.units_per_metre = origin, scale
        new_points = {name: self.node_position(name) for name in self.model.nodes}

        # how far each node moves
        shifts = {name: new_points[name] - old_points[name] for name in self.model.nodes}

        # the symbols follow the truss's size both ways, so many small shrinks do not add
        # up; never above full size nor below SMALLEST_SYMBOL_SCALE. symbol_scale is the
        # step from the size they have now.
        if shrink_symbols:
            new_size = min(1, max(self.symbol_scale * self.units_per_metre / old_scale, SMALLEST_SYMBOL_SCALE))
            symbol_scale = new_size / self.symbol_scale
            self.symbol_scale = new_size
        else:
            symbol_scale = 1

        animations = []

        def shown(mobject):
            # only animate what is on screen; animating a hidden part would make it appear
            return animate and mobject in self.submobjects

        def move(mobject):
            # the same code either animates the change or makes it at once
            return mobject.animate if shown(mobject) else mobject

        def keep(mobject, animation):
            if shown(mobject):
                animations.append(animation)

        for member, line, bar in zip(self.model.members, self.member_lines, self.member_bars):
            start = new_points[member["start"]]
            end = new_points[member["end"]]
            keep(line, move(line).put_start_and_end_on(start, end))
            # the new bar keeps the old one's look (its colour, or faded out as a failed member)
            keep(bar, move(bar).become(self._make_bar(start, end).match_style(bar)))

        for name, dot in self.node_dots.items():
            ring = self.node_rings[name]
            keep(dot, move(dot).move_to(new_points[name]))
            keep(ring, move(ring).move_to(new_points[name]))
            if name in self.node_names:
                keep(self.node_names[name], move(self.node_names[name]).shift(shifts[name]))

        # scaled around the node, so the arrow still starts or ends at its joint; hidden
        # arrows (e.g. the reactions while the supports are shown) move at once
        for name, parts in self.load_arrows.items():
            for arrow in parts.values():
                animations += self._move_arrow(arrow, shifts[name], symbol_scale, new_points[name], shown(arrow))

        for arrows in [self.reaction_arrows, self.free_body_arrows]:
            for name, arrows_at_node in arrows.items():
                for arrow in arrows_at_node.values():
                    animations += self._move_arrow(arrow, shifts[name], symbol_scale, new_points[name],
                                                   shown(arrow))

        # hidden support symbols move at once, so they are in the right place when shown
        # again
        for name, support in self.support_symbols.items():
            keep(support, move(support).shift(shifts[name]).scale(symbol_scale, about_point=new_points[name]))

        # an angle mark stays at its node and its arc shrinks like the arrows; its text keeps
        # its size
        for angle, mark in zip(self.model.angles, self.angle_marks):
            animations += self._move_angle_mark(mark, shifts[angle["node"]], symbol_scale,
                                                new_points[angle["node"]], shown(mark))

        # member labels and numbers move with the middle of their member
        for member_index, label in [*self.member_labels.items(), *self.member_numbers.items()]:
            member = self.model.members[member_index]
            middle_shift = (shifts[member["start"]] + shifts[member["end"]]) / 2
            keep(label, move(label).shift(middle_shift))

        return animations

    def angle_labels(self):
        """Return the labels of the angle marks, for other labels to avoid.

        Returns
        -------
        A list of MathTex (empty if no angle is marked).
        """
        return [mark[1] for mark in self.angle_marks]

    # ---- symbols to draw yourself: each returns a mobject, the truss does not add it ----

    def angle_mark(self, node_name, member_a, member_b, name=None):
        r"""Return the mark of the angle between two members at a node: an arc and its label.

        For an angle that is always shown, use TrussModel.add_angle instead.

        Parameters
        ----------
        node_name
            The node where the two members meet.
        member_a, member_b
            The two members, each as its index or its two nodes.
        name
            The angle's name in LaTeX, e.g. r"\alpha"; None shows only the size.

        Returns
        -------
        VGroup(arc, label).

        Raises
        ------
        ValueError
            If a member does not end at the node.

        Examples
        --------
        mark = truss.angle_mark("C", ("C", "E"), ("C", "A"), r"\alpha")
        self.play(Create(mark[0]), Write(mark[1]))
        """
        members = self._member_indices([member_a, member_b])
        for index in members:
            if node_name not in (self.model.members[index]["start"], self.model.members[index]["end"]):
                raise ValueError(f"member {index} does not end at node '{node_name}'")

        node_point = self.node_position(node_name)

        # the direction of each member, seen from the node
        directions = []
        lengths = []
        for index in members:
            member = self.model.members[index]
            other = member["end"] if member["start"] == node_name else member["start"]
            along = self.node_position(other) - node_point
            lengths.append(np.linalg.norm(along))
            directions.append(math.atan2(along[1], along[0]))

        # from the first member counter-clockwise to the second; if that is more than half a
        # turn, measure the other way
        start = directions[0]
        sweep = (directions[1] - directions[0]) % TAU
        if sweep > PI:
            start, sweep = directions[1], TAU - sweep

        # at most a third of the shorter member long, so it stays near the node
        radius = min(ANGLE_RADIUS * self.symbol_scale, min(lengths) / 3)
        arc = Arc(radius=radius, start_angle=start, angle=sweep, arc_center=node_point,
                  color=ANGLE_COLOR, stroke_width=2)

        # the angle written the same way as in the equations
        size = format_angle(math.degrees(sweep))
        text = size if name is None else f"{name} = {size}"
        label = MathTex(text, color=ANGLE_COLOR).scale(TRUSS_LABEL_SCALE)

        # along the middle of the angle, further out until it lies on nothing
        middle = np.array([math.cos(start + sweep / 2), math.sin(start + sweep / 2), 0])
        arrows = self.all_load_arrows()
        best_distance, fewest = radius, None
        for factor in [1, 1.5, 2, 2.5, 3, 3.5]:
            label.next_to(node_point + factor * radius * middle, np.round(middle, 6), buff=0.08)
            conflicts = self.text_conflicts(label, arrows)
            if conflicts == 0:
                best_distance = factor * radius
                break
            if fewest is None or conflicts < fewest:
                best_distance, fewest = factor * radius, conflicts

        label.next_to(node_point + best_distance * middle, np.round(middle, 6), buff=0.08)

        return VGroup(arc, label)

    def highlight_joint(self, node_name):
        """Return a circle around a node, e.g. the joint being solved.

        Parameters
        ----------
        node_name
            The node.

        Returns
        -------
        The circle (JOINT_HIGHLIGHT_COLOR, colour-blind safe).

        Examples
        --------
        circle = truss.highlight_joint("L1")
        self.play(Create(circle))
        """
        return Circle(radius=JOINT_HIGHLIGHT_RADIUS, color=JOINT_HIGHLIGHT_COLOR).move_to(self.node_position(node_name))

    def _move_angle_mark(self, mark, shift, scale, about_point, animate=True):
        """Move an angle mark with its node and shrink its arc; returns the animations.

        The text keeps its size and goes where its centre would go if it shrank.

        Parameters
        ----------
        mark
            VGroup(arc, label), from angle_marks.
        shift
            How far its node moves.
        scale
            How much the arc shrinks (about the node).
        about_point
            The node's new position.
        animate
            True returns animations; False moves it at once.

        Returns
        -------
        The list of animations (empty if animate is False).
        """
        arc, label = mark
        centre = label.get_center() + shift
        label_move = shift + (centre - about_point) * (scale - 1)
        arc_moved = (arc.animate if animate else arc).shift(shift).scale(scale, about_point=about_point)
        label_moved = (label.animate if animate else label).shift(label_move)
        return [arc_moved, label_moved] if animate else []

    def _move_arrow(self, arrow, shift, scale, about_point, animate=True):
        """Move and shrink an arrow with its joint; returns the animations.

        The label (and its box) is moved on its own and keeps its size (text
        never shrinks): if it would end up off the screen, it is pushed back on
        during the same move, not afterwards.

        Parameters
        ----------
        arrow
            A PointLoadArrow.
        shift
            How far its joint moves.
        scale
            How much it shrinks (about its joint).
        about_point
            The joint's new position.
        animate
            True returns animations; False moves it at once.

        Returns
        -------
        The list of animations (empty if animate is False).
        """
        label_parts = [part for part in [arrow.label, arrow.label_box] if part is not None]
        others = [part for part in arrow.submobjects if all(part is not label for label in label_parts)]

        # the label keeps its size, so it moves with the middle of the shaft it was placed
        # beside and keeps its gap to the arrow (moving its own centre closer to the joint
        # would slide the full-size label onto the shorter arrow and the node's name); it
        # moves further if it would stick out of the screen
        move = np.zeros(3)
        if arrow.label is not None:
            shaft_middle = arrow.shaft.get_center() + shift
            move = shift + (shaft_middle - about_point) * (scale - 1)
            move = move + on_screen_shift(arrow.label.copy().shift(move))

        animations = []
        for part in others:
            moved = (part.animate if animate else part).shift(shift).scale(scale, about_point=about_point)
            if animate:
                animations.append(moved)

        for part in label_parts:
            moved = (part.animate if animate else part).shift(move)
            if animate:
                animations.append(moved)

        return animations

    # ---- the parts of the truss, for your own animations ----
    # Each returns the truss's own drawing as it is on screen now, ready for any Manim
    # animation, for example:
    #     self.play(Indicate(truss.node("B")))
    #     self.play(truss.member("A", "B").animate.set_color(RED))

    def shows_bars(self):
        """Check whether the truss shows its real look (bars, rings), not the model (lines, dots).

        Returns
        -------
        True in the real view, False after play_view(..., "abstract") or show_as_model.
        """
        return any(bar in self.submobjects for bar in self.member_bars)

    def members(self):
        """Return all members, as one group.

        Returns
        -------
        A VGroup of their bars (real view) or lines (model view), in the order they
        were added.

        Examples
        --------
        self.play(Indicate(truss.members()))
        """
        return VGroup(*(self.member_bars if self.shows_bars() else self.member_lines))

    def member(self, start, end):
        """Return the member between two nodes.

        Parameters
        ----------
        start, end
            The names of its two nodes, in either order, e.g. "A", "B".

        Returns
        -------
        Its bar (real view) or line (model view).

        Raises
        ------
        ValueError
            If no member joins these two nodes.

        Examples
        --------
        self.play(truss.member("A", "B").animate.set_color(RED))
        """
        index = self.model.member_index(start, end)
        return (self.member_bars if self.shows_bars() else self.member_lines)[index]

    def nodes(self):
        """Return all nodes, as one group.

        Returns
        -------
        A VGroup of their rings (real view) or dots (model view).

        Examples
        --------
        self.play(Indicate(truss.nodes()))
        """
        drawings = self.node_rings if self.shows_bars() else self.node_dots
        return VGroup(*[drawings[name] for name in self.model.nodes])

    def node(self, name):
        """Return one node.

        Parameters
        ----------
        name
            The node's name, e.g. "B".

        Returns
        -------
        Its ring (real view) or dot (model view).

        Raises
        ------
        ValueError
            If the truss has no node of that name.

        Examples
        --------
        self.play(Indicate(truss.node("B")))
        """
        if name not in self.model.nodes:
            raise ValueError(f"there is no node '{name}'; the nodes are {list(self.model.nodes)}")

        return (self.node_rings if self.shows_bars() else self.node_dots)[name]

    def supports(self):
        """Return all supports, as one group.

        Returns
        -------
        A VGroup of the support symbols.

        Examples
        --------
        self.play(Indicate(truss.supports()))
        """
        return VGroup(*self.support_symbols.values())

    def support(self, name):
        """Return the support at one node.

        Parameters
        ----------
        name
            The node's name, e.g. "A".

        Returns
        -------
        Its support symbol (pin or roller).

        Raises
        ------
        ValueError
            If there is no support at that node.

        Examples
        --------
        self.play(Indicate(truss.support("A")))
        """
        if name not in self.support_symbols:
            raise ValueError(f"there is no support at node '{name}'; supports are at {list(self.support_symbols)}")

        return self.support_symbols[name]

    def loads(self):
        """Return all load arrows, as one group.

        Returns
        -------
        A VGroup of the arrows (a load with an x and a y part has two); empty if
        the truss has no load.

        Examples
        --------
        self.play(FadeOut(truss.loads()))
        """
        return VGroup(*self.all_load_arrows())

    def load(self, name):
        """Return the load at one node.

        Parameters
        ----------
        name
            The node's name, e.g. "E".

        Returns
        -------
        A VGroup of its arrows (two if the load has an x and a y part).

        Raises
        ------
        ValueError
            If there is no load at that node.

        Examples
        --------
        self.play(Indicate(truss.load("E")))
        """
        if name not in self.load_arrows:
            raise ValueError(f"there is no load at node '{name}'; loads are at {list(self.load_arrows)}")

        return VGroup(*self.load_arrows[name].values())

    def remove_member(self, start, end):
        """Take the member between two nodes out of the truss.

        It fades out at the next play_system. The model you built the truss from changes too.

        Parameters
        ----------
        start, end
            Names of the member's two nodes, in either order, e.g. "A", "C".

        Raises
        ------
        ValueError
            If there is no member between the two nodes.

        Examples
        --------
        truss.remove_member("A", "C")
        play_system(self, truss)        # A-C fades out
        play_determinacy(self, truss)
        """
        index = self.model.member_index(start, end)

        # the angle marks at this member go with it
        gone = [mark for angle, mark in zip(self.model.angles, self.angle_marks) if index in angle["members"]]
        self.model.remove_member(start, end)

        bar, line = self.member_bars.pop(index), self.member_lines.pop(index)
        self.angle_marks = [mark for mark in self.angle_marks if mark not in gone]
        self._fade_at_next_play_system([bar, line, *gone])

        # the member forces were for the truss with the member; the reactions stay
        self._forget_forces(reactions=False)

        # a load at either end may now fit better on the other side of its node
        for node_name in (start, end):
            if node_name in self.load_arrows:
                self._show_new_load(node_name, old=self.load_arrows[node_name])

    def remove_load(self, name):
        """Take the load at a node out of the truss.

        It fades out at the next play_system. The model you built the truss from changes too.

        Parameters
        ----------
        name
            The node's name, e.g. "C".

        Raises
        ------
        ValueError
            If there is no load at that node.

        Examples
        --------
        truss.remove_load("C")
        play_system(self, truss)        # the load at C fades out
        """
        self.model.remove_load(name)
        self._fade_at_next_play_system(list(self.load_arrows.pop(name).values()))
        self._forget_forces(reactions=True)

    def remove_support(self, name):
        """Take the support at a node out of the truss; the node stays.

        It fades out at the next play_system. The model you built the truss from changes too.

        Parameters
        ----------
        name
            The node's name, e.g. "B".

        Raises
        ------
        ValueError
            If there is no support at that node.

        Examples
        --------
        truss.remove_support("B")
        play_system(self, truss)        # the support at B fades out
        play_determinacy(self, truss)
        """
        self.model.remove_support(name)

        # the support, and its named arrows of the abstract view
        self._fade_at_next_play_system([self.support_symbols.pop(name),
                                        *self.free_body_arrows.pop(name, {}).values()])
        self._forget_forces(reactions=True)

    def add_node(self, name, x, y):
        """Add a node at (x, y): to the model and the drawing.

        It fades in at the next play_system, together with the members added to
        it (add_member). The truss keeps its size and place on screen, so a node
        far outside the truss can lie off screen.

        Parameters
        ----------
        name
            Unique node name, e.g. "D".
        x, y
            Coordinates (m), x right and y up positive, as in TrussModel.add_node.

        Raises
        ------
        ValueError
            As TrussModel.add_node (the name already exists).

        Examples
        --------
        truss.add_node("D", 3, 1.5)
        truss.add_member("B", "D")
        truss.add_member("C", "D")
        play_system(self, truss)        # D and its two members fade in
        play_determinacy(self, truss)
        """
        real_view = self.shows_bars() or not self.member_bars
        self.model.add_node(name, x, y)

        # a dot (model view) and a ring over it (real view), as for the nodes drawn at the
        # start; the ring is only shown in the real view, like a new member's bar
        dot = Dot(self.node_position(name))
        ring = self._make_ring(dot.get_center())
        self.node_dots[name] = dot
        self.node_rings[name] = ring
        shown = [dot, ring] if real_view else [dot]
        self.add(*shown)
        self._fade_in_at_next_play_system(shown)

        # its name, if the truss shows node names
        if self.node_names:
            self._show_new_node_name(name)

        # the forces shown were for the truss without it
        self._forget_forces(reactions=False)

    def _show_new_node_name(self, node_name):
        """Place the name of a node added with add_node, and fade it in at the next play_system.

        Called again by add_member while the name is still waiting: the name was placed
        before the node had members, so it is placed again away from the new one.

        Parameters
        ----------
        node_name
            The new node.
        """
        # the name placed before, not shown yet, gives way to the new one
        waiting = self.node_names.get(node_name)
        if waiting is not None:
            self.added_parts.remove(waiting)
            self.remove(waiting)

        name = self._place_node_name(node_name)
        self.node_names[node_name] = name
        self.add(name)
        self._fade_in_at_next_play_system([name])

    def add_member(self, start, end, EA=None):
        """Add a member between two nodes: to the model and the drawing.

        It fades in at the next play_system. The member force labels shown go
        (they were for the truss without it).

        Parameters
        ----------
        start, end
            Names of the two nodes, e.g. "A", "B".
        EA
            How stiff it is (see TrussModel.add_member); None = like the others.

        Returns
        -------
        The new member's index.

        Raises
        ------
        ValueError
            As TrussModel.add_member (a node does not exist, the member exists, ...).

        Examples
        --------
        truss.add_member(start="A", end="B")
        play_system(self, truss)        # A-B fades in
        """
        real_view = self.shows_bars() or not self.member_bars
        index = self.model.add_member(start, end, EA)
        line, bar = self._make_member(index)
        self.member_lines.append(line)
        self.member_bars.append(bar)

        # under everything else, like the other members
        shown = [line, bar] if real_view else [line]
        self.add_to_back(*shown)
        self._fade_in_at_next_play_system(shown)
        self._forget_forces(reactions=False)

        # a load at either end may now lie on the new member, so it is drawn again and
        # slides to its new place
        for node_name in (start, end):
            if node_name in self.load_arrows:
                self._show_new_load(node_name, old=self.load_arrows[node_name])

        # a node added with add_node whose name is not shown yet: its name was placed
        # without this member, so it is placed again, clear of it
        for node_name in (start, end):
            if self.node_names.get(node_name) in self.added_parts:
                self._show_new_node_name(node_name)

        return index

    def add_support(self, name, kind, angle=0):
        """Add a support at a node: to the model and the drawing.

        It fades in at the next play_system. The forces shown go (they were for
        the supports as they were).

        Parameters
        ----------
        name
            The node's name, e.g. "B".
        kind
            "pin" or "roller".
        angle
            How far it is turned (see TrussModel.add_support).

        Raises
        ------
        ValueError
            As TrussModel.add_support (the node has a support, two supports, ...).

        Examples
        --------
        truss.add_support(name="B", kind="roller")
        play_system(self, truss)        # the roller at B fades in
        """
        self.model.add_support(name, kind, angle)
        symbol = self._make_support(name)
        self.support_symbols[name] = symbol

        # behind the members, like the other supports
        self.add_to_back(symbol)
        self._fade_in_at_next_play_system([symbol])
        self._forget_forces(reactions=True)

    def add_load(self, name, Fx=0, Fy=0):
        """Add a load at a node: to the model and the drawing.

        It fades in at the next play_system. The forces shown go (they were for
        the loads as they were).

        Parameters
        ----------
        name
            The node's name, e.g. "C".
        Fx, Fy
            Its components, x right and y up (Fy=-10 is 10 down).

        Raises
        ------
        ValueError
            As TrussModel.add_load (the node has a load, both parts 0, ...).

        Examples
        --------
        truss.add_load(name="C", Fy=-10)
        play_system(self, truss)        # the load at C fades in
        """
        self.model.add_load(name, Fx, Fy)
        self._show_new_load(name)
        self._forget_forces(reactions=True)

    def _show_new_load(self, node_name, old=None):
        """Draw the load at a node (new or drawn again) and get it ready for the next play_system.

        Parameters
        ----------
        node_name
            The node with the load.
        old
            {part: arrow} of the load as it is drawn now, or None for a new load.
        """
        old = old or {}
        self.load_arrows[node_name] = self._make_load(node_name)
        arrows = list(self.load_arrows[node_name].values())
        self.add(*arrows)

        name = self.node_names.get(node_name)
        if name is not None and any(line_crosses(arrow.shaft, name) for arrow in arrows):
            # the name is in the way: it and the label look for spots together; it stays
            # where it is on screen until the animation moves it
            here = name.get_center()
            self.name_moves[node_name] = self._place_name_beside_load(node_name, name)
            name.move_to(here)
        else:
            self._place_load_labels(nodes=[node_name])

        for part, arrow in self.load_arrows[node_name].items():
            before = old.get(part)
            # drawn again before the last one was shown: that one goes, and the one on
            # screen slides
            waiting = next((pair for pair in self.load_moves if pair[1] is before), None)
            if waiting is not None:
                self.load_moves.remove(waiting)
                self.remove(before)
                before = waiting[0]
            elif before is not None and before in self.added_parts:
                self.added_parts.remove(before)
                self.remove(before)
                before = None
            if before is None:
                self._fade_in_at_next_play_system([arrow])
            else:
                # hidden until the old arrow has slid to it
                arrow.save_state()
                arrow.set_opacity(0)
                self.load_moves.append((before, arrow))

        self._fade_at_next_play_system([arrow for part, arrow in old.items()
                                        if part not in self.load_arrows[node_name]])

    def _fade_in_at_next_play_system(self, parts):
        """Keep parts that were added hidden until the next play_system fades them in.

        Parameters
        ----------
        parts
            Drawings already put into the truss.
        """
        for part in parts:
            part.save_state()
            part.set_opacity(0)

        self.added_parts += parts

    def _fade_at_next_play_system(self, parts):
        """Keep parts that were taken out drawn until the next play_system fades them out.

        Parameters
        ----------
        parts
            Drawings of the truss (those not shown are left out).
        """
        self.removed_parts += [part for part in parts if part in self.submobjects]

    def _forget_forces(self, reactions):
        """Let the forces shown go (at the next play_system): they were for the truss as it was.

        Parameters
        ----------
        reactions
            True for the reaction arrows too (a load or support changed).
        """
        gone = list(self.member_labels.values())
        self.member_labels = {}
        if reactions:
            gone += self.all_reaction_arrows()
            self.reaction_arrows = {}

        self.solution = None
        self._fade_at_next_play_system(gone)

    def _redraw(self):
        """Draw the truss again from its model (e.g. after a node moved), as it is shown now.
        """
        model_view = not self.shows_bars()
        supports_shown = any(symbol in self.submobjects for symbol in self.support_symbols.values())

        # where it is now (it may have moved), and the settings about its place
        kept = (self.own_layout, self.layout, self.extra_points)
        symbol_scale = self.symbol_scale
        self.__init__(self.model, origin=self.origin, scale=self.units_per_metre, force_unit=self.force_unit,
                      first_member_number=self.first_member_number, show_node_names=bool(self.node_names))
        self.own_layout, self.layout, self.extra_points = kept

        # supports, arrows and angle marks as small as before, so they do not jump in size
        self.symbol_scale = symbol_scale
        for name, support in self.support_symbols.items():
            support.scale(symbol_scale, about_point=self.node_position(name))
        for name, parts in self.load_arrows.items():
            for arrow in parts.values():
                self._move_arrow(arrow, ORIGIN, symbol_scale, self.node_position(name), animate=False)
        for angle, mark in zip(self.model.angles, self.angle_marks):
            self._move_angle_mark(mark, ORIGIN, symbol_scale, self.node_position(angle["node"]), animate=False)
        self._place_load_labels()
        if model_view:
            self.show_as_model()
        if not supports_shown:
            self.remove(*self.support_symbols.values())

    # ---- helpers, also used by the animations ----

    def node_position(self, node_name):
        """Return where a node is on screen: origin + scale * (x, y).

        Parameters
        ----------
        node_name
            Name of the node.

        Returns
        -------
        The screen point [x, y, 0].
        """
        node = self.model.get_node(node_name)
        return self.point_position(node["x"], node["y"])

    def point_position(self, x, y):
        """Return where any model point (x, y) is on screen, e.g. a Ritter point.

        Parameters
        ----------
        x, y
            The point in the model's coordinates (m).

        Returns
        -------
        The screen point [x, y, 0].
        """
        return self.origin + np.array([x * self.units_per_metre, y * self.units_per_metre, 0])

    def member_number(self, member_index):
        """Return the number shown for a member (its index + first_member_number).

        Parameters
        ----------
        member_index
            The member's index in model.members.

        Returns
        -------
        The number to show, e.g. 1 for index 0 when first_member_number is 1.
        """
        return member_index + self.first_member_number

    def all_load_arrows(self):
        """Return all load arrows in one list (both parts of a load with an x and a y part).

        Returns
        -------
        The arrows; empty if the truss has no load.
        """
        arrows = []
        for parts in self.load_arrows.values():
            arrows.extend(parts.values())

        return arrows

    def all_reaction_arrows(self):
        """Return all reaction arrows in one list (Rx and Ry of every support).

        Returns
        -------
        The arrows; empty before show_reactions.
        """
        arrows = []
        for arrows_at_node in self.reaction_arrows.values():
            arrows.extend(arrows_at_node.values())

        return arrows

    def format_force(self, F, sign=True):
        r"""Return a force as LaTeX with 2 decimals and the truss's force_unit.

        The one place where force labels are formatted, so all of them
        (members, loads, reactions, force list) look the same.

        Parameters
        ----------
        F
            The force, in force_unit (the numbers are not converted).
        sign
            True writes the sign (member forces: + tension, - compression);
            False for loads and reactions, where the arrow shows the direction.

        Returns
        -------
        The LaTeX string for MathTex.

        Examples
        --------
        >>> truss = Truss(model, force_unit="kN")
        >>> truss.format_force(18)
        '+18\\,\\mathrm{kN}'
        >>> truss.format_force(7.0711)
        '+7.07\\,\\mathrm{kN}'
        >>> truss.format_force(-1e-12)
        '0\\,\\mathrm{kN}'
        """
        # at most 2 decimals, without trailing zeros
        return number_text(0 if is_zero(F) else F, sign=sign) + r"\,\mathrm{" + self.force_unit + "}"

    def member_color(self, N):
        """Return the colour of a member force: tension, compression or zero.

        Parameters
        ----------
        N
            The member force, positive = tension.

        Returns
        -------
        TENSION_COLOR, COMPRESSION_COLOR or ZERO_FORCE_COLOR (see style.py).
        """
        if is_zero(N):
            return ZERO_FORCE_COLOR

        elif N < 0:
            return COMPRESSION_COLOR

        else:
            return TENSION_COLOR

    # ---- internal ----

    def _member_label(self, line, N, other_labels=()):
        """Return the force label of one member, placed on a free spot but not added to anything.

        Parameters
        ----------
        line
            The member's line (from member_lines).
        N
            The member force (in force_unit), positive = tension.
        other_labels
            Labels it must not touch, e.g. the member labels placed before.

        Returns
        -------
        A force_label like +750 N, in the member's colour.
        """
        label = force_label(N, self.force_unit, sign=True).set_color(self.member_color(N))

        # beside the member, so the label does not cover the line
        side = rotate_vector(line.get_unit_vector(), PI / 2)

        # the centre of the nodes only, as arrows and labels would shift it
        truss_centre = np.mean([dot.get_center() for dot in self.node_dots.values()], axis=0)
        outward = line.get_center() - truss_centre
        if np.dot(side, outward) < 0:
            side = -side

        # what it must not touch: all load and reaction arrows and their labels
        arrows = [*self.all_load_arrows(), *self.all_reaction_arrows()]
        others = [*[arrow.label for arrow in arrows if arrow.label is not None], *other_labels]

        spots = [(line.point_from_proportion(proportion), spot_side)
                 for proportion in [0.5, 0.35, 0.65, 0.25, 0.75] for spot_side in [side, -side]]
        self.place_on_best_spot(label, spots, arrows, others)
        return label

    def _member_indices(self, members):
        """Turn members given as indices or as node pairs into indices.

        Parameters
        ----------
        members
            List of member indices (e.g. 4) or node pairs (e.g. ("L1", "L2"));
            None stays None.

        Returns
        -------
        The list of indices.
        """
        if members is None:
            return None

        indices = []
        for member in members:
            if isinstance(member, (tuple, list)):
                indices.append(self.model.member_index(*member))
            else:
                indices.append(member)

        return indices

    def _arrow_angle(self, Fx, Fy):
        """Return the angle for a PointLoadArrow so it points along the force.

        A PointLoadArrow points down at angle 0, so a quarter turn
        is added: arctan2(Fy, Fx) + pi/2.

        Parameters
        ----------
        Fx, Fy
            Force components (any unit), x right and y up positive.

        Returns
        -------
        The angle (rad).

        Examples
        --------
        >>> truss._arrow_angle(0, -1)   # straight down
        0.0
        >>> truss._arrow_angle(1, 0)    # to the right
        1.5707963267948966
        """
        return np.arctan2(Fy, Fx) + np.pi/2

    def _make_member(self, index):
        """Draw one member of the model: its line (model view) and its bar (real view).

        Parameters
        ----------
        index
            The member's index in model.members.

        Returns
        -------
        (line, bar), not yet part of the truss.
        """
        member = self.model.members[index]
        line = Line(self.node_position(member["start"]), self.node_position(member["end"]))
        line.set_color(GREY)
        return line, self._make_bar(line.get_start(), line.get_end())

    def _make_support(self, node_name):
        """Draw the support of the model at a node, turned as in the model.

        Parameters
        ----------
        node_name
            The node with the support.

        Returns
        -------
        The support symbol (pin or roller), not yet part of the truss.
        """
        support = self.model.supports[node_name]

        support_class = {"pin": PinSupport, "roller": RollerSupport}[support["kind"]]
        point = self.node_position(node_name)
        # as small as the other supports, if the truss was shrunk
        return support_class(point, angle=np.radians(support["angle"])).scale(self.symbol_scale, about_point=point)

    def _make_load(self, node_name):
        """Draw the load of the model at a node.

        Parameters
        ----------
        node_name
            The node with the load.

        Returns
        -------
        {part: arrow}, not yet part of the truss.
        """
        load = self.model.loads[node_name]
        point = self.node_position(node_name)
        arrows = {}
        for part, Fx, Fy, name in load_parts(load["Fx"], load["Fy"], node_name):
            # the arrow shows the direction, so the label only shows the size
            label = force_label(math.hypot(Fx, Fy), self.force_unit, name=name)
            direction = np.array([Fx, Fy, 0]) / math.hypot(Fx, Fy)
            # usually the arrow pushes on the node; where that would put it inside the
            # truss, it pulls outward from the node instead
            pulls = self._between_members(node_name, -direction)
            arrow = PointLoadArrow(point=point + direction if pulls else point, angle=self._arrow_angle(Fx, Fy),
                                   color=LOAD_COLOR, label=label,
                                   label_background=True, label_side="beside")
            # as small as the other arrows, if the truss was shrunk; the text keeps its size
            self._move_arrow(arrow, ORIGIN, self.symbol_scale, point, animate=False)
            # which end of the arrow is at the node, so moving copies keep that end on it
            arrow.pulls = pulls
            arrows[part] = arrow

        return arrows

    def _between_members(self, node_name, direction):
        """Check whether a direction from a node points into the truss: between or along its members.

        Parameters
        ----------
        node_name
            The node.
        direction
            A screen direction from the node.

        Returns
        -------
        True if it points into the truss.
        """
        point = self.node_position(node_name)
        angles = []
        for member in self.model.members:
            if node_name in (member["start"], member["end"]):
                other = member["end"] if member["start"] == node_name else member["start"]
                towards = self.node_position(other) - point
                angles.append(math.atan2(towards[1], towards[0]) % (2 * math.pi))

        aim = math.atan2(direction[1], direction[0]) % (2 * math.pi)

        # along a member, within a few degrees
        if any(min(abs(aim - angle), 2 * math.pi - abs(aim - angle)) < math.radians(5) for angle in angles):
            return True
        if len(angles) < 2:
            return False

        angles.sort()
        for first, second in zip(angles, angles[1:] + [angles[0] + 2 * math.pi]):
            # the gap from one member to the next (counter-clockwise), if less than half a
            # turn
            if second - first < math.pi - 1e-9:
                if first + 1e-9 < aim < second - 1e-9 or first + 1e-9 < aim + 2 * math.pi < second - 1e-9:
                    return True

        return False

    def _make_bar(self, start, end, width=TRUSS_BAR_WIDTH):
        """Return a bar from start to end: a rectangle with a semicircle at each end.

        The centres of the semicircles lie on start and end, so the bars of a
        node overlap there, as in a real truss.

        Parameters
        ----------
        start, end
            Screen points of the two nodes.
        width
            How thick the bar is; a very thin one is where a bar shrinks to
            in play_view.

        Returns
        -------
        The bar (a RoundedRectangle), not added to anything.
        """
        length = np.linalg.norm(end - start)

        # corners rounded by half the height, so the ends are full half circles
        bar = RoundedRectangle(width=length + width, height=width, corner_radius=width / 2)
        bar.set_fill(GREY_D, opacity=1).set_stroke(GREY_B, width=2)

        # built flat at the centre, then turned and moved, like the supports
        bar.rotate(angle_of_vector(end - start))
        bar.move_to((start + end) / 2)

        return bar

    def _make_ring(self, point):
        """Return a node ring at point: white ring, black inside, like a bolt.

        Parameters
        ----------
        point
            Screen point of the node.

        Returns
        -------
        The ring (a Circle), not added to anything.
        """
        ring = Circle(radius=TRUSS_RING_RADIUS, color=WHITE, stroke_width=2)
        ring.set_fill(BLACK, opacity=1).move_to(point)

        return ring

    def _fit_to_screen(self, scale=None, layout="full", extra_points=()):
        """Return the origin and scale that fit the truss into the screen.

        The truss is made as big as possible and centred, with a margin for
        supports and arrows. Nothing is drawn or changed here.

        Parameters
        ----------
        scale
            Scene units per metre to use; None = make the truss as big as fits.
        layout
            "full" = the whole screen; "top" = the whole width, below
            LIST_AREA_BOTTOM (the lists go above it); "right" = only the part
            left of TRUSS_PANEL_LEFT, so the right stays free for the lists
            and the summary table (see make_room_on_right).
        extra_points
            Model points (x, y) that must fit in too, e.g. Ritter points.

        Returns
        -------
        (origin, scale): origin is the screen point of the model's (0, 0),
        scale is the screen units per metre (see node_position).
        """

        # x and y of all nodes and extra points, in metres
        node_xs = []
        node_ys = []

        for node in self.model.nodes.values():
            node_xs.append(node["x"])
            node_ys.append(node["y"])

        for x, y in extra_points:
            node_xs.append(x)
            node_ys.append(y)

        # size of the truss in metres
        x_min = min(node_xs)
        x_max = max(node_xs)
        y_min = min(node_ys)
        y_max = max(node_ys)

        width = x_max - x_min
        height = y_max - y_min

        x_mid = x_min + width / 2
        y_mid = y_min + height / 2

        # the area where the truss is drawn
        margin = 1.5 # room for supports, arrows and labels around the nodes

        # a pin at the far left or right gets a horizontal arrow with its label above it,
        # which needs more room
        left_margin = margin
        right_margin_full = margin
        for name, support in self.model.supports.items():
            if support["kind"] != "pin":
                continue
            if self.model.get_node(name)["x"] == x_min:
                left_margin = 2.1
            if self.model.get_node(name)["x"] == x_max:
                right_margin_full = 2.1

        left_edge = -config.frame_width / 2 + left_margin

        # a bit more room below, for the reaction arrows and labels under the supports
        bottom = -config.frame_height / 2 + margin + 0.3

        if layout == "right":
            # less room on the right, where usually only the roller's vertical arrow sticks
            # out
            right_margin = 1.0
            right_edge = TRUSS_PANEL_LEFT - right_margin
            top = config.frame_height / 2 - margin
        elif layout == "top":
            # the whole width, but below the lists at the top
            right_edge = config.frame_width / 2 - right_margin_full
            top = LIST_AREA_BOTTOM - 0.2
        else:
            right_edge = config.frame_width / 2 - right_margin_full
            top = config.frame_height / 2 - margin

        box_width = right_edge - left_edge
        box_height = top - bottom

        box_x_mid = left_edge + box_width / 2
        box_y_mid = bottom + box_height / 2

        if scale is None:
            if height == 0:
                scale = box_width / width
            else:
                scale = min(box_width / width, box_height / height)

        origin = np.array([box_x_mid - scale * x_mid, box_y_mid - scale * y_mid, 0])

        return origin, scale

"""The cut of the method of sections on screen: the cut line, the cut forces, the Ritter point.

Only drawing: each method returns mobjects and plays nothing. The animation of the
method is in animations/sections.py.
"""

import numpy as np

from manim import *
from ..maths.sections import ritter_point
from ...style import *


class TrussSectionCut:
    """Drawing the cut of the method of sections (a mixin: Truss inherits these methods).

    Called as truss.section_cut(...), truss.cut_forces(...), truss.ritter_point(...).
    """

    def section_cut(self, cut_members):
        """Return the section cut: a dashed line through the middles of the cut members.

        Only the drawing: the truss is not changed.

        Parameters
        ----------
        cut_members
            The members to cut, each as its index or its two nodes.

        Returns
        -------
        The dashed line (DashedVMobject) with three more attributes:
        members (the indices), cut_points ({member index: screen point where it
        is cut}) and path (the same line undashed, e.g. for checking labels).

        Raises
        ------
        ValueError
            If no member is given.

        Examples
        --------
        cut = truss.section_cut([("L1", "L2"), ("U1", "L2"), ("U1", "U2")])
        self.play(Create(cut))
        """
        members = self._member_indices(cut_members)
        if not members:
            raise ValueError("give at least one member to cut")

        cut_points = {}
        for index in members:
            member = self.model.members[index]
            cut_points[index] = (self.node_position(member["start"]) + self.node_position(member["end"])) / 2

        path = self._make_cut_path(list(cut_points.values()))
        cut = DashedVMobject(path, num_dashes=25)
        cut.members = members
        cut.cut_points = cut_points
        cut.path = path
        return cut

    def cut_forces(self, cut, part_nodes):
        """Return the unknown forces at a section cut: one arrow with its name N_i per member.

        Each arrow points away from the piece we keep (tension assumed).

        Parameters
        ----------
        cut
            The cut from section_cut.
        part_nodes
            The nodes of the piece we keep, e.g. ["L0", "L1", "U1"].

        Returns
        -------
        VGroup of all arrows and names, with two more attributes: arrows and
        names ({member index: Arrow / MathTex}), to animate them one by one.

        Raises
        ------
        ValueError
            If a cut member does not have exactly one node in part_nodes.

        Examples
        --------
        forces = truss.cut_forces(cut, ["L0", "L1", "U1"])
        self.play(*[GrowArrow(arrow) for arrow in forces.arrows.values()],
                  *[Write(name) for name in forces.names.values()])
        """
        cuts = self._cut_geometry(cut.members, part_nodes)
        arrows = {index: Arrow(geometry["cut_point"], geometry["cut_point"] + 0.8 * geometry["direction"],
                               buff=0, color=WHITE)
                  for index, geometry in cuts.items()}
        names = self._place_force_names(cuts, arrows, cut.path)

        forces = VGroup(*arrows.values(), *names.values())
        forces.arrows = arrows
        forces.names = names
        return forces

    def ritter_point(self, member_a, member_b, name="R", avoid_lines=(), avoid_texts=()):
        """Return the Ritter point of two members: where their lines cross, with dashed helper lines.

        The point may lie outside the truss; make_room_for_points keeps it on screen.

        Parameters
        ----------
        member_a, member_b
            The two members whose forces should drop out, each as
            its index or its two nodes.
        name
            The point's name in LaTeX.
        avoid_lines
            Optional lines or arrows the name must not lie on, e.g.
            the cut's path and the force arrows (load and reaction arrows are
            avoided anyway).
        avoid_texts
            Optional texts the name must not lie on, e.g. the force names.

        Returns
        -------
        VGroup(helper lines..., dot, name) with more attributes: point (screen
        point), model_point ((x, y) in m), dot, label, helper_lines (VGroup of the
        dashed lines, may be empty) and helper_paths (the same lines undashed).

        Raises
        ------
        ValueError
            If the two members are parallel (their lines never cross).

        Examples
        --------
        ritter = truss.ritter_point(("L1", "L2"), ("U1", "L2"))
        self.play(Create(ritter.helper_lines), FadeIn(ritter.dot), Write(ritter.label))
        """
        index_a, index_b = self._member_indices([member_a, member_b])

        # the Ritter point from the maths, not from this drawing method
        model_point = ritter_point(self.model, index_a, index_b)
        if model_point is None:
            raise ValueError(f"members {index_a} and {index_b} are parallel: their lines never cross")

        point = self.point_position(*model_point)

        helper_lines = VGroup()
        helper_paths = []
        for index in (index_a, index_b):
            member = self.model.members[index]
            middle = (self.node_position(member["start"]) + self.node_position(member["end"])) / 2
            # no helper line if the point is already at the member's middle
            if np.linalg.norm(point - middle) > 0.05:
                helper_paths.append(Line(middle, point))
                helper_lines.add(DashedLine(middle, point, color=RITTER_COLOR, dash_length=0.12))

        dot = Dot(point, color=RITTER_COLOR)
        label = MathTex(name, color=RITTER_COLOR).scale(TRUSS_LABEL_SCALE * 1.3)
        # the name next to the point, on the first free side: clear of the truss's arrows
        # and labels, the helper lines and what the caller wants kept free
        truss_arrows = [*self.all_load_arrows(), *self.all_reaction_arrows()]
        truss_labels = [arrow.label for arrow in truss_arrows if arrow.label is not None]
        spots = [(point, side) for side in [UR, UL, DR, DL, UP, RIGHT, DOWN, LEFT]]
        self.place_on_best_spot(label, spots, [*truss_arrows, *avoid_lines, *helper_paths],
                                [*truss_labels, *avoid_texts], buff=0.1)

        ritter = VGroup(*helper_lines, dot, label)
        ritter.point = point
        ritter.model_point = model_point
        ritter.dot = dot
        ritter.label = label
        ritter.helper_lines = helper_lines
        ritter.helper_paths = helper_paths
        return ritter

    def _cut_geometry(self, cut_members, part_nodes):
        """Return where each cut member is cut, and which way its force points.

        Parameters
        ----------
        cut_members
            The indices of the cut members.
        part_nodes
            The nodes of the piece we keep.

        Returns
        -------
        {member index: {"inside": node name in our piece, "inside_point": its screen
        point, "cut_point": the middle of the member, "direction": unit vector from
        our piece outwards}}.

        Raises
        ------
        ValueError
            If a member does not have exactly one node in part_nodes.
        """
        cuts = {}
        for index in cut_members:
            member = self.model.members[index]
            start_inside, end_inside = member["start"] in part_nodes, member["end"] in part_nodes
            if start_inside == end_inside:
                raise ValueError(f"member {index} ({member['start']}-{member['end']}) must have exactly "
                                 f"one node in part_nodes to be cut")
            if start_inside:
                inside, outside = member["start"], member["end"]
            else:
                inside, outside = member["end"], member["start"]
            inside_point = self.node_position(inside)
            outside_point = self.node_position(outside)
            direction = outside_point - inside_point
            cuts[index] = {"inside": inside, "inside_point": inside_point,
                           "cut_point": (inside_point + outside_point) / 2,
                           "direction": direction / np.linalg.norm(direction)}

        return cuts

    def _make_cut_path(self, cut_points):
        """Return a smooth line through the cut points, a bit longer at both ends.

        The points are sorted along the direction they spread most, so the line
        goes through them in order, whatever way the cut runs.

        Parameters
        ----------
        cut_points
            The screen points where the members are cut.

        Returns
        -------
        The curve (VMobject); section_cut draws it dashed.
        """
        points = np.array(cut_points)
        centre = points.mean(axis=0)

        # the direction the points spread out along the most
        _, _, directions = np.linalg.svd((points - centre)[:, :2])
        along = np.array([directions[0][0], directions[0][1], 0])

        ordered = sorted(points, key=lambda point: np.dot(point - centre, along))
        path = [ordered[0] - 0.6 * along, *ordered, ordered[-1] + 0.6 * along]

        return VMobject().set_points_smoothly(path).set_stroke(CUT_COLOR, width=4)

    def _place_force_names(self, cuts, arrows, cut_path):
        """Put the name N_i of each force at the cut on a free spot beside its arrow.

        Parameters
        ----------
        cuts
            From _cut_geometry.
        arrows
            {member index: the force arrow at the cut}.
        cut_path
            The cut line (undashed); a name must not lie on it.

        Returns
        -------
        {member index: the name (MathTex)}.
        """
        truss_arrows = [*self.all_load_arrows(), *self.all_reaction_arrows()]

        # the load and reaction values count as text too: a name must not lie on them
        truss_labels = [arrow.label for arrow in truss_arrows if arrow.label is not None]
        names = {}

        for index, cut in cuts.items():
            name = MathTex(fr"N_{{{self.member_number(index)}}}").scale(TRUSS_LABEL_SCALE)
            arrow = arrows[index]
            side = rotate_vector(cut["direction"], PI / 2)

            # beside the middle, beside the tip, beyond the tip; the first free spot wins,
            # else the least crowded one
            spots = [(arrow.get_center(), side), (arrow.get_center(), -side),
                     (arrow.get_end(), side), (arrow.get_end(), -side), (arrow.get_end(), cut["direction"])]
            # the cut line counts too: the name must not lie on it
            self.place_on_best_spot(name, spots, [*arrows.values(), *truss_arrows, cut_path],
                                    [*names.values(), *truss_labels])
            names[index] = name

        return names

"""Truss: draws a TrussModel and shows its reactions and member forces.

The numbers come from the solvers: reactions from truss_joints_solver.py,
member forces from the method of joints or the method of sections.
"""
# TODO: colour-blind friendly palette (in style.py)
# TODO (optional): show the load components Fx and Fy as separate arrows

import numpy as np
import math

from manim import *
from .supports import *
from .loads import *
from .truss_joints_solver import *
from .truss_sections_solver import *

class Truss(VGroup):
    """A TrussModel drawn as grey members, node dots, supports and load arrows.

    Example:
        truss = Truss(model, origin=LEFT * 4 + DOWN * 1.5, unit=1.0)
        self.add(truss)

    Args:
        model: the TrussModel to draw.
        origin: screen point of the model's (0, 0).
        unit: scene units per metre.

    Attributes:
        members: list of member Lines, same index as model.members.
        members_label: force labels, filled by show_member_forces.
        node_dots: {node name: Dot}
        node_supports_truss: {node name: support symbol}, only supported nodes.
        node_arrow: {node name: load arrow}, only loaded nodes.
        reaction_arrow: {node name: {"Rx": arrow, "Ry": arrow}}, filled by
            show_reaction_forces; only components that are not zero.
    """

    def __init__(self, model, origin = ORIGIN, unit = 1.0, **kwargs):
        super().__init__(**kwargs)
        self.model = model
        self.origin = origin
        self.unit = unit
        self.members = []
        self.members_label=[]
        self.node_dots = {}
        self.node_supports_truss = {}
        self.node_arrow = {}
        self.reaction_arrow = {}

        # order matters: members first, so supports, dots and arrows are drawn on top
        for member in self.model.members:

            start_point = self.get_screen_point(member["start_name"])
            end_point = self.get_screen_point(member["end_name"])

            line = Line(start_point, end_point)
            line.set_color(GREY)
            self.add(line)
            self.members.append(line)

        support_class = {"pin": PinSupport, "roller": RollerSupport}

        for node_name, support in self.model.supports.items():

             kind = support["kind"]
             screen_point = self.get_screen_point(node_name)
             support_truss = support_class[kind](screen_point)

             self.add(support_truss)
             self.node_supports_truss[node_name] = support_truss

        for node_name in self.model.nodes:

            screen_point_node = self.get_screen_point(node_name)

            joint = Dot(screen_point_node)
            self.add(joint)
            self.node_dots[node_name] = joint

        for  node_name, load in self.model.loads.items():

            Fx = load["Fx"]
            Fy = load["Fy"]

            F = math.hypot(Fx,Fy)
            angle = self.get_arrow_angle(Fx, Fy)

            screen_point = self.get_screen_point(node_name)

            # the arrow shows the direction, so the label only shows the size
            label = str(abs(F)) + r"\,\text{N}"

            arrow = PointLoadArrow(point = screen_point, angle = angle, label = label)
            self.add(arrow)

            self.node_arrow[node_name] = arrow

    def get_screen_point(self, node_name):
        """Screen point [x, y, 0] of a node: origin + unit * (x, y)."""
        node = self.model.get_node(node_name)
        screen_point = self.origin + np.array([node["x"] * self.unit, node["y"]* self.unit , 0])

        return screen_point

    def get_arrow_angle(self, Fx, Fy):
        """Angle (rad) for a PointLoadArrow so it points along the force (Fx, Fy).

        A PointLoadArrow points down at angle 0, so a quarter turn is added:
        arctan2(Fy, Fx) + pi/2. Example: (0, -F) -> 0, (F, 0) -> pi/2.
        """
        return np.arctan2(Fy, Fx) + np.pi/2


    def show_reaction_forces(self):
        """Replace the support symbols by yellow reaction arrows (free-body diagram).

        One arrow with a label like "A_y = 8000 N" per reaction component that
        is not zero. The arrows are created once; later calls (e.g. after
        show_supports) add the same arrows back.
        """
        if self.reaction_arrow:
            for support in self.node_supports_truss.values():
                self.remove(support)

            for arrows in self.reaction_arrow.values():
                for arrow in arrows.values():
                    self.add(arrow)
            return

        supported_node_reaction_forces = solve(self.model)["reactions"]

        for node_name, reaction_forces in supported_node_reaction_forces.items():

            self.reaction_arrow[node_name] = {}
            Rx = reaction_forces["Rx"]
            Ry = reaction_forces["Ry"]

            # smaller values are rounding noise (e.g. 1e-12), not a real reaction
            if abs(Rx) >= 10e-6:

                point_Rx = self.get_screen_point(node_name)
                angle_Rx = self.get_arrow_angle(Rx, 0)
                # the arrow shows the sign, so the label only shows the size
                label_Rx = f"{node_name}_x = {abs(Rx):g}" + r"\,\text{N}"
                arrow_Rx = PointLoadArrow(point = point_Rx, length = 1, angle = angle_Rx, label = label_Rx, color=YELLOW)
                self.add(arrow_Rx)
                self.reaction_arrow[node_name]["Rx"] = arrow_Rx

            if abs(Ry) >= 10e-6:

                point_Ry = self.get_screen_point(node_name)
                angle_Ry = self.get_arrow_angle(0, Ry)
                label_Ry = f"{node_name}_y = {abs(Ry):g}" + r"\,\text{N}"
                arrow_Ry = PointLoadArrow(point = point_Ry, length = 1, angle = angle_Ry, label = label_Ry, color=YELLOW)
                self.add(arrow_Ry)
                self.reaction_arrow[node_name]["Ry"] = arrow_Ry

        for support in self.node_supports_truss.values():
            self.remove(support)

    def add_label_and_color(self,member, N):
        """Colour each member line by its force and put a label on it.

        member: member lines (from self.members); N: their forces, same order.
        Red = tension, blue = compression, grey = zero. Labels go to members_label.
        """

        for member_truss, force_truss in zip(member ,N):

            color_label = None

            if abs(force_truss) < 10e-6:


                force_truss = 0 # so the label shows "+0.00", not "-0.00"
                member_truss.set_color(GREY)
                color_label = GREY


            elif force_truss < 0:
                member_truss.set_color(BLUE)
                color_label = BLUE

            else:
                member_truss.set_color(RED)
                color_label = RED


            label = MathTex(f"{force_truss:+.2f}\\,\\mathrm{{N}}").set_color(color_label)
            label.move_to(member_truss.get_center())
            self.add(label)
            self.members_label.append(label)

    def show_member_forces(self, truss_method, cut_members = None, part_nodes = None):
        """Colour the members by their force N and label them, e.g. "+9237.67 N".

        truss_method:
            "method_of_joints": every member gets a colour and a label.
            "method_of_section": only the 3 cut members (needs cut_members and
                part_nodes); the others stay grey.

        Example:
            truss.show_member_forces("method_of_joints")
            truss.show_member_forces("method_of_section", [1, 4, 11], ["L0", "L1", "U1"])

        Works only once (a second call does nothing). Raises ValueError for any
        other truss_method.
        """

        N_truss =[]

        if self.members_label:
            return

        if truss_method == "method_of_joints":
            solve_truss = solve(self.model)
            N_truss = solve_truss["N"]
            self.add_label_and_color(self.members, N_truss)

        elif truss_method == "method_of_section":

            solve_truss = solve_method_of_section(self.model, cut_members, part_nodes)

            # only the cut members, keyed by member index, e.g. {1: 18000, 4: -18000, 11: 5657}
            N_with_index = solve_truss["N"]

            member_line = []

            for index, N in N_with_index.items():

                N_truss.append(N)
                member_line.append(self.members[index])

            self.add_label_and_color(member_line, N_truss)

        else:
            raise ValueError(f"truss_method must be 'method_of_joints' or 'method_of_section', got '{truss_method}'")



    def show_supports(self):
        """Replace the reaction arrows by the support symbols again."""

        for arrows in self.reaction_arrow.values():
            for arrow in arrows.values():
                self.remove(arrow)

        # put the support symbols back (they were only removed, not deleted);
        # add_to_back draws them behind the members and node dots, as at the start
        for support in self.node_supports_truss.values():
            self.add_to_back(support)









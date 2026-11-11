"""Drawing of a truss in Manim.

The truss itself (nodes, members, supports, loads) is stored in a
TrussModel (truss_model.py), in metres and newtons, without Manim. The
Truss class here only draws that model; the forces come from
truss_solver.py.
"""
# TODO: I have to work on color, especially i must use a color pallet thats suites for colorblind people

import numpy as np
import math

from manim import *
from .supports import *
from .loads import *
from .truss_solver import *

class Truss(VGroup):
    """A TrussModel drawn as Manim objects: members, nodes, supports and loads.

    Example:
        truss = Truss(model, origin=LEFT * 4 + DOWN * 1.5, unit=1.0)
        self.add(truss)

    Args:
        model: the TrussModel to draw.
        origin: screen point of the model's (0, 0).
        unit: scene units per metre. 

    Attributes:
        model: the TrussModel that is drawn.
        members: each beam in a truss sysytem is a member with two nodes.
        node_dots: stores the drawing of each node.
        node_supports_truss: stores drawing of nodes, only for the node that has support.
        node_arrow: stores the drawn external loads, only for nodes that carry a load.
    """

    def __init__(self, model, origin = ORIGIN, unit = 1.0, **kwargs):
        super().__init__(**kwargs)
        self.model = model
        self.origin = origin
        self.unit = unit
        self.members = []
        self.members_label=[]
        self.node_dots = {}
        self.node_supports_truss = {} # to store nodes that has support
        self.node_arrow = {} # stores external force acting on the truss system
        self.reaction_arrow = {} # stores the arrow of the reaction forces of the supports

        # Drawing members abstract
        for member in self.model.members:

            start_point = self.get_screen_point(member["start_name"])
            end_point = self.get_screen_point(member["end_name"])

            line = Line(start_point, end_point)
            line.set_color(GREY)
            self.add(line)
            self.members.append(line)

        # Drawing Supports
        support_class = {"pin": PinSupport, "roller": RollerSupport}
        
        for node_name, support in self.model.supports.items():
        
             kind = support["kind"]
             screen_point = self.get_screen_point(node_name)
             support_truss = support_class[kind](screen_point)

             self.add(support_truss)
             self.node_supports_truss[node_name] = support_truss

        # Drawing nodes
        for node_name in self.model.nodes:
                
            screen_point_node = self.get_screen_point(node_name)
                
            joint = Dot(screen_point_node)
            self.add(joint)
            self.node_dots[node_name] = joint

        # Drawing Loads

        for  node_name, load in self.model.loads.items():

            Fx = load["Fx"]
            Fy = load["Fy"]

            F = math.hypot(Fx,Fy)
            angle = self.get_arrow_angle(Fx, Fy)

            screen_point = self.get_screen_point(node_name)

            label = str(abs(F)) + r"\,\text{N}"

            arrow = PointLoadArrow(point = screen_point, angle = angle, label = label)
            self.add(arrow)

            self.node_arrow[node_name] = arrow    

    def get_screen_point(self, node_name):
        """Screen position of a node: origin + unit * (x, y, 0).

        Args:
            node_name: name of the node in the model, e.g. "C".

        Returns:
            The point as a NumPy array [x, y, 0] in scene units.

        Raises:
            ValueError: if the model has no node with this name.
        """
        node = self.model.get_node(node_name)
        screen_point = self.origin + np.array([node["x"] * self.unit, node["y"]* self.unit , 0])

        return screen_point

    def get_arrow_angle(self, Fx, Fy):
        """Rotation angle for a PointLoadArrow so it points along (Fx, Fy).

        np.arctan2(Fy, Fx) is the direction of the force, measured
        counter-clockwise from the positive x axis (right = 0, up = pi/2,
        left = pi, down = -pi/2). A PointLoadArrow points down when its
        angle is 0, so a quarter turn (pi/2) is added:

            rotation = force direction - (down) = arctan2(Fy, Fx) + pi/2

        Examples:
            (0, -F) down  -> 0       (no rotation)
            (F, 0)  right -> pi/2
            (0, F)  up    -> pi
            (-F, 0) left  -> 3*pi/2  (same as -pi/2)

        Args:
            Fx: x component of the force (N), positive to the right.
            Fy: y component of the force (N), positive upwards.

        Returns:
            The angle in radians, to pass as `angle` to PointLoadArrow.
        """
        return np.arctan2(Fy, Fx) + np.pi/2

    
    def show_external_forces(self):

        if self.reaction_arrow:
            for support in self.node_supports_truss.values():
                self.remove(support)

            # add the stored arrows back (e.g. after show_supports removed them);
            # reaction_arrow is nested: {node name: {"Rx": arrow, "Ry": arrow}}
            for arrows in self.reaction_arrow.values():
                for arrow in arrows.values():
                    self.add(arrow)
            return
        
        supported_node = solve(self.model)["reactions"]
        
        for node_name, reaction_forces in supported_node.items():

            self.reaction_arrow[node_name] = {}
            Rx = reaction_forces["Rx"]
            Ry = reaction_forces["Ry"]

            if abs(Rx) >= 10e-6: 
                
                point_Rx = self.get_screen_point(node_name)
                angle_Rx = self.get_arrow_angle(Rx, 0)
                # label like "A_x = 8000 N": node name, direction, size (the arrow shows the sign)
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

    
    def show_member_forces(self):

        if self.members_label:
            return 

        solve_truss = solve(self.model)
                
        N = solve_truss["N"]
        
        for member_truss, force_truss in zip(self.members ,N):

            # Creating label for each member and displying their forces
            color_label = None

            if abs(force_truss) < 10e-6:

                
                force_truss = 0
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

    def show_supports(self):

        for arrows in self.reaction_arrow.values():
            for arrow in arrows.values():
                self.remove(arrow)

        # put the support symbols back (they were only removed, not deleted);
        # add_to_back draws them behind the members and node dots, as at the start
        for support in self.node_supports_truss.values():
            self.add_to_back(support)


        






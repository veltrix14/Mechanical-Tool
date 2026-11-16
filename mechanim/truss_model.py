"""A plane truss as plain numbers (m, N): nodes, members, supports, loads.

No Manim here: the solvers read this model, and truss.py draws it.
"""
# TODO: rigid joints (frame elements), besides "pinned"

import math

class TrussModel:
    """A plane truss, built with add_node, add_member, add_support and add_load.

    Nodes are referred to by name, members by their index (order added).

    Attributes:
        nodes: {name: {"x": m, "y": m, "type": "pinned"}}
        members: [{"start_name": ..., "end_name": ...}, ...]
        supports: {name: {"kind": "pin" or "roller", "fix_x": bool, "fix_y": bool}}
        loads: {name: {"Fx": N, "Fy": N}}, only the loads you add, no reactions
    """

    def __init__(self):
        """Create an empty truss with no nodes, members, supports or loads."""

        self.supports = {}
        self.loads = {}
        self.members = []
        self.nodes = {}

    def add_node(self, name, x, y, joint_type = "pinned"):
        """Add a node at (x, y) in m; the name must be unique.

        joint_type: only "pinned" for now.
        """

        if name in self.nodes:
            raise ValueError(f"There exists already a node with the name {name}")

        if not(joint_type == "pinned"):
            raise ValueError("For now only the pinned type is allowed")

        
        self.nodes[name] = { "x": x,
                            "y": y,
                            "type": joint_type
                                   }

    def get_node(self, name):
        """The node's dict {"x", "y", "type"}; ValueError if it does not exist."""
        if name not in self.nodes:
            raise ValueError(f"No node with the name {name} exists")
        
        return self.nodes[name]

    def add_member(self, start_name, end_name):
        """Add a member between two existing nodes and return its index (0, 1, ...).

        Start and end only fix the member's direction (see member_direction).
        Raises ValueError if both nodes are at the same point or the member
        already exists (in either direction).
        """
        member = {}
        start = self.get_node(start_name)
        end = self.get_node(end_name)

        if start["x"] == end ["x"] and start["y"] == end["y"]:
            raise ValueError("A member needs two different nodes")

        # A-B and B-A are the same member
        for member_info in self.members:
            if (member_info["start_name"] == start_name and member_info["end_name"] == end_name and member_info["start_name"] == start_name and member_info["end_name"] == end_name) or (member_info["start_name"] == end_name and member_info["end_name"] == start_name and member_info["start_name"] == end_name and member_info["end_name"] == start_name):
                raise ValueError(f"a member between '{start_name}' and '{end_name}' already exists")

        member = {
                "start_name": start_name,
                "end_name": end_name
                  }
        self.members.append(member)

        return len(self.members)-1

    def get_delta_x_and_y(self, member_index):
        """(delta_x, delta_y) in m, from the member's start node to its end node."""
        member = self.members[member_index]
        start = self.get_node(member["start_name"])
        end = self.get_node(member["end_name"])

        delta_x = end["x"] - start["x"]
        delta_y = end["y"] - start["y"]

        return delta_x, delta_y

    def get_member_length(self, member_index):
        """Length of the member (m), from the coordinates of its two nodes."""
        delta_x, delta_y = self.get_delta_x_and_y(member_index)

        return math.hypot(delta_x, delta_y)

    def member_direction(self, member_index):
        """(cos, sin) of the member, pointing from its start node to its end node."""
        delta_x, delta_y = self.get_delta_x_and_y(member_index)
        length = self.get_member_length(member_index)

        return delta_x / length, delta_y / length

    def add_support(self, name, kind):
        """Add a "pin" (blocks x and y) or "roller" (blocks y) at an existing node.

        At most two supports, one per node, and never two rollers.
        """
        self.get_node(name) # raises if the node does not exist

        if not(kind == "pin") and not(kind == "roller"):
            raise ValueError(f"support kind '{kind}' is not supported, expected 'pin' or 'roller'")

        if name in self.supports:
            raise ValueError(f"node '{name}' already has a support")

        if len(self.supports) == 2:
            raise ValueError("the truss already has two supports, no more are allowed")

        # two rollers could not hold the truss in x
        count = 0
        for node in self.supports:
            
            if self.supports[node]["kind"] == "roller":
                count +=1

        if kind == "roller" and count >= 1:
            raise ValueError("two rollers are not allowed, at least one support must be a pin")

        fix_x = kind == "pin" # only a pin blocks x
        fix_y = True # pin and roller both block y

        self.supports[name] = {"kind" : kind, "fix_x": fix_x, "fix_y": fix_y}

    def add_load(self, name, Fx = 0, Fy=0):
        """Add a point load at an existing node.

        Args:
            name: node name, e.g. "D".
            Fx, Fy: load components (N), x right and y up positive.
                Example: model.add_load("D", Fy=-8000) is 8 kN downwards.

        Raises:
            ValueError: if the node does not exist, already has a load, or
                both Fx and Fy are 0.
        """
        self.get_node(name) # raises if the node does not exist

        if name in self.loads:
            raise ValueError(f"The node {name} already has a load")

        if Fx == 0 and Fy == 0:
            raise ValueError("A load needs a non-zeo Fx or Fy")

        self.loads[name] = {
            "Fx": Fx, 
            "Fy": Fy
            }



"""Truss model in physical units, without drawing it.

Stores the nodes, members, supports and loads of a plane truss as plain
numbers (m, N). The solver works on this model, and the drawing classes in
truss.py turn it into Manim objects, so no Manim is imported here.

"""
#TODO: Add rigid type

import math

class TrussModel:
    """A plane truss as numbers: nodes, members, supports and loads.

    Build it step by step with add_node and add_member. Nodes are referred to
    by name, members by their index (the order in which they were added).

    Attributes:
        nodes: dictionary {name: {"x": x, "y": y, "type": joint_type}},
            one entry per node, in the order the nodes were added.
        members: list of dictionaries, one per member, each with
            "start_name", "end_name", "E" and "A".
        supports: list of supports (not used yet).
        load: list of loads (not used yet).
    """

    def __init__(self):
        """Create an empty truss with no nodes, members, supports or loads."""

        self.supports = {}
        self.loads = {}
        self.members = []
        self.nodes = {}

    def add_node(self, name, x, y, joint_type = "pinned"):
        """Add a node (joint) to the truss.

        Args:
            name: unique name of the node, e.g. "A".
            x: x coordinate of the node (m).
            y: y coordinate of the node (m).
            joint_type: how the members are connected at this node.
                Only "pinned" is supported for now.

        """

        # Checking if the name of a defined node already exists
        if name in self.nodes:
            raise ValueError(f"There exists already a node with the name {name}")

        # Checking the joint type: !!!For now only pinned is allowed the rest (rigid) will be added later on!!!
        if not(joint_type == "pinned"):
            raise ValueError("For now only the pinned type is allowed")

        
        self.nodes[name] = { "x": x,
                            "y": y,
                            "type": joint_type
                                   }

    def get_node(self, name):
        """Look up a node by its name.

        Args:
            name: name of the node, e.g. "A".

        Returns:
            The node's dictionary {"x": x, "y": y, "type": joint_type}.
        """
        if name not in self.nodes:
            raise ValueError(f"No node with the name {name} exists")
        
        return self.nodes[name]

    def add_member(self, start_name, end_name, E = 210e9, A = 1e-3):
        """Add a member (bar) between two existing nodes and return its index.

        The defaults describe a steel bar with a 10 cm² cross-section.

        Args:
            start_name: name of the node where the member starts.
            end_name: name of the node where the member ends.
            E: Young's modulus of the material (N/m²). Default: steel, 210e9.
            A: cross-section area of the bar (m²). Default: 1e-3 (10 cm²).

        Returns:
            The index of the new member in `members` (0 for the first one).
        """
        member = {}
        start = self.get_node(start_name)
        end = self.get_node(end_name)

        # Checking if the start and end nodes are different
        if start["x"] == end ["x"] and start["y"] == end["y"]:
            raise ValueError("A member needs two different nodes")

        # Checking for duplicates member values

        for member_info in self.members:
            if (member_info["start_name"] == start_name and member_info["end_name"] == end_name and member_info["start_name"] == start_name and member_info["end_name"] == end_name) or (member_info["start_name"] == end_name and member_info["end_name"] == start_name and member_info["start_name"] == end_name and member_info["end_name"] == start_name):
                raise ValueError(f"a member between '{start_name}' and '{end_name}' already exists")

        member = {
                "start_name": start_name, 
                "end_name": end_name, 
                "E": E, 
                "A": A
                  }
        self.members.append(member)

        return len(self.members)-1

    def get_delta_x_and_y(self, member_index):
        """Coordinate differences from the start node to the end node of a member.

        Args:
            member_index: index of the member in `members`.

        Returns:
            (delta_x, delta_y) in m, both measured as end minus start.
        """
        member = self.members[member_index]
        start = self.get_node(member["start_name"])
        end = self.get_node(member["end_name"])

        delta_x = end["x"] - start["x"]
        delta_y = end["y"] - start["y"]

        return delta_x, delta_y

    def get_member_length(self, member_index):
        """Length of a member, computed from the coordinates of its two nodes.

        Args:
            member_index: index of the member in `members`.

        Returns:
            The length of the member (m).
        """
        delta_x, delta_y = self.get_delta_x_and_y(member_index)

        return math.hypot(delta_x, delta_y)

    def member_direction(self, member_index):
        """Direction of a member, from its start node towards its end node.

        Args:
            member_index: index of the member in `members`.

        Returns:
            (cos, sin) of the member's angle to the x axis.
        """
        delta_x, delta_y = self.get_delta_x_and_y(member_index)
        length = self.get_member_length(member_index)

        return delta_x / length, delta_y / length

    def add_support(self, name, kind):
        """Add a support at an existing node.

        A pin blocks the node in x and y, a roller (on horizontal ground)
        blocks it only in y. The truss can have at most two supports, and
        at least one of them must be a pin.

        Args:
            name: name of the node that gets the support, e.g. "A".
            kind: "pin" or "roller".
        """
        self.get_node(name) # Checking if the node exists or not

        # Checking if the kind of support is correct
        if not(kind == "pin") and not(kind == "roller"):
            raise ValueError(f"support kind '{kind}' is not supported, expected 'pin' or 'roller'")

        # Checking one support per node
        if name in self.supports:
            raise ValueError(f"node '{name}' already has a support")

        # Checking if it has maximum two supports
        if len(self.supports) == 2:
            raise ValueError("the truss already has two supports, no more are allowed")

        # No two rollers
        count = 0
        for node in self.supports:
            
            if self.supports[node]["kind"] == "roller":
                count +=1

        # the new support is a roller and there is already one
        if kind == "roller" and count >= 1:
            raise ValueError("two rollers are not allowed, at least one support must be a pin")

        fix_x = kind == "pin" # only a pin blocks x
        fix_y = True # it is true for both the case

        self.supports[name] = {"kind" : kind, "fix_x": fix_x, "fix_y": fix_y}

    def add_load(self, name, Fx = 0, Fy=0):

        # Checking if the node exists
        self.get_node(name)

        if name in self.loads:
            raise ValueError(f"The node {name} already has a load")

        if Fx == 0 and Fy == 0:
            raise ValueError("A load needs a non-zeo Fx or Fy")

        self.loads[name] = {
            "Fx": Fx, 
            "Fy": Fy
            }



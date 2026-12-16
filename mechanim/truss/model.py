"""A plane truss as plain numbers (m and a force unit): nodes, members, supports, loads.

No Manim here: the solvers read this model, and drawing/truss.py draws it.
"""

# TODO: rigid joints (frame elements), besides "pin"

import math


class TrussModel:
    """A plane truss, built with add_node, add_member,
    add_support and add_load.

    Nodes are referred to by name, members by their index (order added).

    Attributes
    ----------
    nodes
        {name: {"x": m, "y": m, "kind": "pin"}}
    members
        [{"start": node name, "end": node name}, ...]; the position in the list
        is the member index.
    supports
        {name: {"kind": "pin" or "roller", "fix_x": bool, "fix_y": bool,
        "angle": degrees}}; fix_x / fix_y count the reactions (a roller has one,
        whatever its angle).
    loads
        {name: {"Fx": N, "Fy": N}}; only the loads you add, no reactions.
    angles
        [{"node": name, "members": (index, index), "name": LaTeX or None}, ...];
        angles to mark on the drawing (add_angle), e.g. the ones an exercise gives.

    Examples
    --------
    A triangle with a pin, a roller and one load:
        model = TrussModel()
        model.add_node("A", 0, 0)
        model.add_node("B", 4, 0)
        model.add_node("C", 2, 2)
        model.add_member("A", "B")
        model.add_member("B", "C")
        model.add_member("A", "C")
        model.add_support("A", "pin")
        model.add_support("B", "roller")
        model.add_load("C", Fx=500, Fy=-1000)
    """

    def __init__(self):

        self.supports = {}
        self.loads = {}
        self.members = []
        self.nodes = {}
        self.angles = []

    def add_node(self, name, x, y, kind="pin"):
        """Add a node at (x, y); the name must be unique.

        Parameters
        ----------
        name
            Unique node name, e.g. "A".
        x, y
            Coordinates (m), x right and y up positive.
        kind
            Only "pin" for now (the members can turn around the joint,
            like at a pin support).

        Raises
        ------
        ValueError
            If the name already exists or kind is not "pin".
        """

        if name in self.nodes:
            raise ValueError(f"There exists already a node with the name {name}")

        if not(kind == "pin"):
            raise ValueError("For now only the joint type 'pin' is allowed")

        self.nodes[name] = { "x": x,
                            "y": y,
                            "kind": kind
                                   }

    def add_node_from(self, name, from_node, length, angle, relative_to=None):
        """Add a node at a distance and angle from an existing node.

        Parameters
        ----------
        name
            Unique name of the new node.
        from_node
            The existing node it is measured from.
        length
            The distance between the two nodes (m), e.g. the member's length.
        angle
            Direction in degrees, counter-clockwise positive (negative =
            clockwise); measured from the horizontal (to the right), or from
            relative_to if given.
        relative_to
            Optional direction the angle is measured from, as two
            existing nodes (start, end), e.g. ("B", "A") = from B towards A.

        Raises
        ------
        ValueError
            If the name exists, a node does not exist, or length is not positive.

        Examples
        --------
        model.add_node("A", 0, 0)
        model.add_node_from("B", "A", length=4, angle=0)                    # B = (4, 0)
        model.add_node_from("C", "B", length=2, angle=-60, relative_to=("B", "A"))
        # C: 2 m from B, 60 deg clockwise from the direction B -> A, i.e. up and to the left
        """
        start = self.get_node(from_node)
        if length <= 0:
            raise ValueError(f"length must be positive, got {length}")

        direction = math.radians(self._absolute_angle(angle, relative_to))

        # rounded, so a tiny leftover like cos(90°) does not end up in a coordinate
        x = round(start["x"] + length * math.cos(direction), 12)
        y = round(start["y"] + length * math.sin(direction), 12)
        self.add_node(name, x, y)

    def add_node_at_intersection(self, name, line_a, line_b):
        """Add the third corner of a triangle from the angles at the other two.

        The angles are inside the triangle; negative angles put the node on the other side.

        Parameters
        ----------
        name
            Unique name of the new node.
        line_a, line_b
            Each (node, angle): a node of the base and the angle there
            (degrees); both angles positive (or both negative), together less
            than 180 deg.

        Raises
        ------
        ValueError
            If the name exists, a node does not exist, the two nodes are at
            the same place, or the angles give no triangle (one is 0, their
            signs differ, or together they are 180 deg or more).

        Examples
        --------
        model.add_node("A", 0, 0)
        model.add_node("B", 4, 0)
        model.add_node_at_intersection("C", ("A", 30), ("B", 60))   # C = (3, 1.732)
        """
        (node_a, angle_a), (node_b, angle_b) = line_a, line_b
        if angle_a == 0 or angle_b == 0 or (angle_a > 0) != (angle_b > 0) or abs(angle_a) + abs(angle_b) >= 180:
            raise ValueError(f"the angles {angle_a} and {angle_b} give no triangle: both must be positive "
                             "(or both negative), and together less than 180 deg")

        # each angle measured from the base, both towards the same side
        points = []
        directions = []
        for node, base, angle in ((node_a, (node_a, node_b), angle_a), (node_b, (node_b, node_a), -angle_b)):
            point = self.get_node(node)
            direction = math.radians(self._absolute_angle(angle, base))
            points.append((point["x"], point["y"]))
            directions.append((math.cos(direction), math.sin(direction)))

        # where the two lines cross; if they are parallel, they never do
        (xa, ya), (xb, yb) = points
        (ca, sa), (cb, sb) = directions
        cross = ca * sb - sa * cb
        if abs(cross) < 1e-9:
            raise ValueError(f"the lines from {line_a[0]} and {line_b[0]} are parallel: they never meet")

        t = ((xb - xa) * sb - (yb - ya) * cb) / cross
        self.add_node(name, round(xa + t * ca, 12), round(ya + t * sa, 12))

    def _absolute_angle(self, angle, relative_to):
        """Return an angle measured from the horizontal.

        Parameters
        ----------
        angle
            Degrees, counter-clockwise positive.
        relative_to
            None (angle is already from the horizontal) or two node
            names (start, end): angle is measured from the direction start -> end.

        Returns
        -------
        The angle in degrees from the horizontal.

        Raises
        ------
        ValueError
            If a node does not exist or both nodes are at the same place.
        """
        if relative_to is None:
            return angle

        start, end = (self.get_node(node) for node in relative_to)
        dx, dy = end["x"] - start["x"], end["y"] - start["y"]
        if dx == 0 and dy == 0:
            raise ValueError(f"relative_to {relative_to}: the two nodes are at the same place, "
                             "so they give no direction")

        return math.degrees(math.atan2(dy, dx)) + angle

    def get_node(self, name):
        """Return a node's data.

        Parameters
        ----------
        name
            Node name.

        Returns
        -------
        {"x": m, "y": m, "kind": "pin"}

        Raises
        ------
        ValueError
            If the node does not exist.
        """
        if name not in self.nodes:
            raise ValueError(f"No node with the name {name} exists")

        return self.nodes[name]

    def move_node(self, name, dx=0, dy=0):
        """Move a node by (dx, dy); the members, its support and its load stay at it.

        Parameters
        ----------
        name
            The node's name, e.g. "C".
        dx, dy
            How far it moves, in the units of the coordinates (y up), e.g. dy=-0.2.

        Raises
        ------
        ValueError
            If the node does not exist.

        Examples
        --------
        >>> model.move_node("C", dy=-0.2)
        """
        node = self.get_node(name)
        node["x"] += dx
        node["y"] += dy

    def add_member(self, start, end, EA=None):
        """Add a member between two existing nodes and return its index.

        Start and end only fix the member's direction (see
        member_direction).

        Parameters
        ----------
        start, end
            Names of the two nodes.
        EA
            How stiff the member is (E * A, force unit). Only a statically
            indeterminate truss needs it, and only the ratios count; None = the
            same as all others (member_stiffness gives 1).

        Returns
        -------
        The new member's index (0, 1, ...).

        Raises
        ------
        ValueError
            If a node does not exist, both nodes are at the same point,
            the member already exists (in either direction), or EA is not positive.
        """
        if EA is not None and EA <= 0:
            raise ValueError("EA must be positive")

        member = {}
        start_node = self.get_node(start)
        end_node = self.get_node(end)

        if start_node["x"] == end_node["x"] and start_node["y"] == end_node["y"]:
            raise ValueError("A member needs two different nodes")

        # A-B and B-A are the same member
        for member_info in self.members:
            if (member_info["start"] == start and member_info["end"] == end and member_info["start"] == start and member_info["end"] == end) or (member_info["start"] == end and member_info["end"] == start and member_info["start"] == end and member_info["end"] == start):
                raise ValueError(f"a member between '{start}' and '{end}' already exists")

        member = {
                "start": start,
                "end": end
                  }

        # only stored when given, as a determinate truss does not need it
        if EA is not None:
            member["EA"] = EA

        self.members.append(member)

        return len(self.members)-1

    def member_stiffness(self, member_index):
        """Return how stiff a member is (EA); 1 if it was not given.

        Parameters
        ----------
        member_index
            Index of the member.

        Returns
        -------
        EA (force unit).
        """
        return self.members[member_index].get("EA", 1.0)

    def member_index(self, start, end):
        """Return the index of the member between two nodes, in either direction.

        So members can be named by their nodes instead of counting the
        add_member calls.

        Parameters
        ----------
        start, end
            Names of the two nodes.

        Returns
        -------
        The member's index.

        Raises
        ------
        ValueError
            If there is no member between the two nodes.

        Examples
        --------
        >>> model.member_index("L1", "L2")
        1
        >>> model.member_index("L2", "L1")   # same member
        1
        """
        for index, member in enumerate(self.members):
            if {member["start"], member["end"]} == {start, end}:
                return index

        raise ValueError(f"there is no member between '{start}' and '{end}'")

    def remove_member(self, start, end):
        """Take the member between two nodes out of the truss.

        The members after it move one index down; a marked angle at that member
        (add_angle) goes too. The nodes, supports and loads stay.

        Parameters
        ----------
        start, end
            Names of the two nodes, in either order, e.g. "A", "C".

        Raises
        ------
        ValueError
            If there is no member between the two nodes.

        Examples
        --------
        >>> model.remove_member("A", "C")
        """
        index = self.member_index(start, end)
        self.members.pop(index)

        # angles refer to members by number: those at this member go, the others are
        # renumbered
        kept = []
        for angle in self.angles:
            if index in angle["members"]:
                continue
            angle["members"] = tuple(other - (other > index) for other in angle["members"])
            kept.append(angle)

        self.angles = kept

    def remove_load(self, name):
        """Take the load at a node out of the truss (both its parts, x and y).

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
        >>> model.remove_load("C")
        """
        if name not in self.loads:
            raise ValueError(f"there is no load at node '{name}'; loads are at {list(self.loads)}")

        del self.loads[name]

    def remove_support(self, name):
        """Take the support at a node out of the truss; the node itself stays.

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
        >>> model.remove_support("B")
        """
        if name not in self.supports:
            raise ValueError(f"there is no support at node '{name}'; supports are at {list(self.supports)}")

        del self.supports[name]

    def member_delta(self, member_index):
        """Return the member's extent from its start node to its end node.

        Parameters
        ----------
        member_index
            Index of the member.

        Returns
        -------
        (delta_x, delta_y) in m.
        """
        member = self.members[member_index]
        start = self.get_node(member["start"])
        end = self.get_node(member["end"])

        delta_x = end["x"] - start["x"]
        delta_y = end["y"] - start["y"]

        return delta_x, delta_y

    def member_length(self, member_index):
        """Return the length of a member, from the coordinates of its two nodes.

        Parameters
        ----------
        member_index
            Index of the member.

        Returns
        -------
        Length (m).
        """
        delta_x, delta_y = self.member_delta(member_index)

        return math.hypot(delta_x, delta_y)

    def member_direction(self, member_index):
        """Return the member's direction, from its start node to its end node.

        Parameters
        ----------
        member_index
            Index of the member.

        Returns
        -------
        (cos, sin) of the member's angle.
        """
        delta_x, delta_y = self.member_delta(member_index)
        length = self.member_length(member_index)

        return delta_x / length, delta_y / length

    def add_support(self, name, kind, angle=0):
        """Add a support at an existing node.

        At most two supports, one per node, and never two rollers.

        Parameters
        ----------
        name
            Node name.
        kind
            "pin" (blocks x and y) or "roller" (blocks the direction
            perpendicular to its ground).
        angle
            How far the support is turned (degrees, counterclockwise); 0 = on
            the floor, 90 = on a wall to the right of the node, -90 = on a wall to
            the left. A roller's reaction turns with it: at 0 it pushes upwards,
            at 90 to the left.

        Examples
        --------
        model.add_support("A", "pin")
        model.add_support("B", "roller", angle=60)   # roller on a sloped wall

        Raises
        ------
        ValueError
            If the node does not exist, kind is unknown, the node already
            has a support, there are already two supports, or this would be a second
            roller.
        """
        self.get_node(name) # fails if the node does not exist

        if not(kind == "pin") and not(kind == "roller"):
            raise ValueError(f"support kind '{kind}' is not supported, expected 'pin' or 'roller'")

        if name in self.supports:
            raise ValueError(f"node '{name}' already has a support")

        if len(self.supports) == 2:
            raise ValueError("the truss already has two supports, no more are allowed")

        # two rollers could not hold the truss sideways
        count = 0
        for node in self.supports:

            if self.supports[node]["kind"] == "roller":
                count +=1

        if kind == "roller" and count >= 1:
            raise ValueError("two rollers are not allowed, at least one support must be a pin")

        fix_x = kind == "pin" # only a pin blocks x
        fix_y = True # pin and roller both block y

        self.supports[name] = {"kind" : kind, "fix_x": fix_x, "fix_y": fix_y, "angle": angle}

    def add_angle(self, node, member_a, member_b, name=None):
        r"""Mark the angle between two members at a node, e.g. one an exercise gives.

        Only for the drawing: the solvers do not need it.

        Parameters
        ----------
        node
            The node where the two members meet, e.g. "C".
        member_a, member_b
            The two members, each as its two nodes (e.g. ("C", "E"))
            or its index.
        name
            The angle's name in LaTeX, e.g. r"\alpha"; None shows only the size.

        Raises
        ------
        ValueError
            If a member does not exist or does not end at node.

        Examples
        --------
        model.add_angle("C", ("C", "E"), ("C", "A"), r"\alpha")   # alpha = 30 deg
        """
        self.get_node(node)  # fails if the node does not exist

        indices = []
        for member in [member_a, member_b]:
            index = member if isinstance(member, int) else self.member_index(*member)
            if node not in (self.members[index]["start"], self.members[index]["end"]):
                raise ValueError(f"member {index} does not end at node '{node}'")
            indices.append(index)

        self.angles.append({"node": node, "members": tuple(indices), "name": name})

    def add_load(self, name, Fx=0, Fy=0):
        """Add a point load at an existing node.

        Fx and Fy are components (a downward load has negative Fy), unlike
        Beam.add_point_load.

        Parameters
        ----------
        name
            Node name, e.g. "D".
        Fx, Fy
            Load components, x right and y up positive.

        Raises
        ------
        ValueError
            If the node does not exist, already has a load, or both Fx and
            Fy are 0.

        Examples
        --------
        8 kN downwards at D:
            model.add_load("D", Fy=-8000)
        """
        self.get_node(name) # fails if the node does not exist

        if name in self.loads:
            raise ValueError(f"The node {name} already has a load")

        if Fx == 0 and Fy == 0:
            raise ValueError("A load needs a non-zero Fx or Fy")

        self.loads[name] = {
            "Fx": Fx,
            "Fy": Fy
            }

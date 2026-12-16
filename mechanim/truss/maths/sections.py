"""Method of sections (Ritter): forces in the 3 members of one cut.

Statically determinate trusses with one pin and one roller. No Manim.
N positive = tension.
"""


import numpy as np
from .common import support_reactions, member_direction_from_node


def check_cut(model, cut_members_index_list, part_nodes):
    """Check that the user's cut is a real cut through exactly 3 members.

    A member is really cut if one node is in part_nodes and the other is not.

    Parameters
    ----------
    model
        The truss.
    cut_members_index_list
        The members the cut line goes through, e.g. [4, 11, 1].
    part_nodes
        The nodes of the piece we keep, e.g. ["L0", "L1", "U1"].

    Raises
    ------
    ValueError
        If there are not exactly 3 cut members, or the list and the real cut
        do not match (a listed member is not cut, or a cut member is missing in the
        list).
    """

    # one piece gives 3 equations, so the cut must go through exactly 3 members
    if len(cut_members_index_list) != 3:
        raise ValueError(f"the method of sections needs exactly 3 cut members, got {len(cut_members_index_list)}")

    for index, member in enumerate(model.members):

        start_inside = member["start"] in part_nodes # whether the start node is in our piece
        end_inside = member["end"] in part_nodes
        if index in cut_members_index_list:
            if start_inside == end_inside:
                raise ValueError(f"member {index} is in cut_members but is not cut")

        else:
            if start_inside != end_inside:
                raise ValueError(f"member {index} is cut but missing in cut_members")


# Ritter point

def ritter_point(model, member_a_index, member_b_index):
    """Return the point where the lines of two members cross (the Ritter point).

    The point can lie outside the truss.

    Parameters
    ----------
    model
        The truss.
    member_a_index, member_b_index
        Indices of the two members.

    Returns
    -------
    (x, y) in m, or None if the two members are parallel (their lines never cross).

    Examples
    --------
    Pratt truss:
        >>> ritter_point(model, 4, 11)
        (3.0, 3.0)
    """

    # every point on a member's line is its start node plus some distance along it

    # member a: its start node and its direction
    start_node_name_member_a = model.members[member_a_index]["start"]
    cos_member_a, sin_member_a = model.member_direction(member_a_index)

    # member b: its start node and its direction
    start_node_name_member_b = model.members[member_b_index]["start"]
    cos_member_b, sin_member_b = model.member_direction(member_b_index)

    rp_x = 0 # Ritter point x
    rp_y = 0 # Ritter point y

    # The lines cross where walking along each from its start node reaches the same point.
    # That gives two equations (x and y) for the two distances walked.
    direction = np.array([[cos_member_a, -cos_member_b], [sin_member_a, -sin_member_b]])

    # if the members are parallel, the lines never cross
    if abs(np.linalg.det(direction)) < 1e-9:

        return None

    else:

        x_member_a_start_node = model.get_node(start_node_name_member_a)["x"]
        y_member_a_start_node = model.get_node(start_node_name_member_a)["y"]
        x_member_b_start_node = model.get_node(start_node_name_member_b)["x"]
        y_member_b_start_node = model.get_node(start_node_name_member_b)["y"]

        # the right side of the two equations: from member a's start to member b's start
        position = np.array([x_member_b_start_node - x_member_a_start_node, y_member_b_start_node - y_member_a_start_node])

        # solve the two equations for the two distances
        distance_along = np.linalg.solve(direction, position)

        # how far to walk along member a (negative means backwards)
        distance_along_a = distance_along[0]

        # walk that far along member a, in x and in y
        rp_x = x_member_a_start_node + distance_along_a * cos_member_a
        rp_y = y_member_a_start_node + distance_along_a * sin_member_a

        # plain Python numbers instead of numpy numbers
        return float(rp_x), float(rp_y)


def member_force_from_moment(model, member_index, point, part_nodes, reactions):
    """Return the force N of one cut member, from the moment about its Ritter point.

    Moments counter-clockwise positive.

    Parameters
    ----------
    model
        The truss.
    member_index
        Index of the cut member to find.
    point
        Its Ritter point (x, y), see ritter_point.
    part_nodes
        The nodes of the piece we keep.
    reactions
        Support reactions, as returned by support_reactions.

    Returns
    -------
    N, positive = tension.

    Examples
    --------
    Pratt truss, member 1, point (3, 3): the known moment is -54000, so
    N = 18000.
    """
    rp_x, rp_y = point  # Ritter point

    # moment of the known forces on our piece
    known_moment_external_loads = 0
    known_moment_supports = 0

    for node_name in part_nodes:

        x_node = model.get_node(node_name)["x"]
        y_node = model.get_node(node_name)["y"]

        # load at this node
        if node_name in model.loads:

            Fx = model.loads[node_name]["Fx"]
            Fy = model.loads[node_name]["Fy"]
            known_moment_external_loads += (x_node - rp_x) * Fy - (y_node - rp_y) * Fx

        # reaction at this node (if it is a support)
        if node_name in reactions:

            Rx = reactions[node_name]["Rx"]
            Ry = reactions[node_name]["Ry"]
            known_moment_supports += (x_node - rp_x) * Ry - (y_node - rp_y) * Rx

    known_moment = known_moment_supports + known_moment_external_loads

    # the unknown member force
    unknown_member = model.members[member_index]

    # the member force acts at the member's node inside our piece
    if unknown_member["start"] in part_nodes:
        inside_node = unknown_member["start"]
    else:
        inside_node = unknown_member["end"]

    x_inside = model.get_node(inside_node)["x"]
    y_inside = model.get_node(inside_node)["y"]

    # direction from the inside node outwards (tension assumed)
    cos_unknown, sin_unknown = member_direction_from_node(model, member_index, inside_node)

    # the lever arm: the moment of a force of 1 along the member
    lever = (x_inside - rp_x) * sin_unknown - (y_inside - rp_y) * cos_unknown

    # the known moment plus the member force times its lever arm is zero
    N = -known_moment / lever

    return float(N)

def member_force_from_force_sum(model, member_index, parallel_index, part_nodes, reactions):
    """Return the force N of one cut member when the other two cut members are parallel.

    Parameters
    ----------
    model
        The truss.
    member_index
        Index of the cut member to find.
    parallel_index
        Index of one of the two parallel members.
    part_nodes
        The nodes of the piece we keep.
    reactions
        Support reactions, as returned by support_reactions.

    Returns
    -------
    N, positive = tension.

    Examples
    --------
    Pratt truss, member 11, members 4 and 1 horizontal: perpendicular = up,
    so it is the sum of Fy, and N = 5657.
    """

    cos_parallel, sin_parallel = model.member_direction(parallel_index)

    # the direction to add the forces in: across the parallel members, so they drop out;
    # that is y for horizontal members, x for vertical ones, else a sloped direction
    perp_x = -sin_parallel
    perp_y = cos_parallel

    perp_load = 0
    perp_reactions = 0

    for node_name in part_nodes:

        if node_name in model.loads:

            load = model.loads[node_name]
            Fx = load["Fx"]
            Fy = load["Fy"]
            perp_load += Fx * perp_x + Fy * perp_y
        if node_name in reactions:

            Rx = reactions[node_name]["Rx"]
            Ry = reactions[node_name]["Ry"]
            perp_reactions += Rx*perp_x + Ry* perp_y

    # everything known in the equation
    known_perp = perp_load + perp_reactions

    # the unknown member: it acts at its node inside our piece
    unknown_member = model.members[member_index]

    if unknown_member["start"] in part_nodes:
        inside_node = unknown_member["start"]
    else:
        inside_node = unknown_member["end"]

    # direction from the inside node outwards (tension assumed)
    cos_unknown, sin_unknown = member_direction_from_node(model, member_index, inside_node)

    # how much of the member force points in the direction we add up in
    factor = cos_unknown * perp_x + sin_unknown * perp_y

    N = -known_perp / factor

    return float(N)


def solve_method_of_sections(model, cut_members, part_nodes):
    """Solve one cut with the method of sections: N of the 3 cut members.

    For each cut member: take the other two, find their Ritter point, then
    take the moment about it, or a force sum if the other two are parallel.

    Parameters
    ----------
    model
        The truss.
    cut_members
        Indices of the 3 cut members.
    part_nodes
        The nodes of the piece we keep.

    Returns
    -------
    {"member_forces": {member index: N}, "reactions": ..., "method": "method_of_sections",
    "steps": [...], "cut_members": [...], "part_nodes": [...]}; only the 3 cut members
    get an N, positive = tension. See the module docstring for the shape.

    Raises
    ------
    ValueError
        If the cut is not valid (see check_cut) or the supports are not one
        pin + one roller.
    """
    check_cut(model, cut_members, part_nodes)
    reactions = support_reactions(model)

    N = {}
    steps = [] # for the animation

    for i_list, index_member in enumerate(cut_members):

        other_index = cut_members[:i_list] + cut_members[i_list+1:]
        other_index_1 = other_index[0]
        other_index_2 = other_index[1]
        point = ritter_point(model, other_index_1, other_index_2)

        # the other two cross: take the moment about their crossing point
        if point is not None:
            equation = "moment"
            moment_member_index = member_force_from_moment(model, index_member, point, part_nodes, reactions)
            N[index_member] = moment_member_index

        # the other two are parallel: add up the forces across them
        else:
            equation = "force sum"
            force_sum = member_force_from_force_sum(model = model, member_index = index_member, parallel_index = other_index_1, part_nodes = part_nodes, reactions = reactions)
            N[index_member] = force_sum
        steps.append({"member": index_member, "ritter_point": point, "equation": equation, "force": N[index_member]})

    # also return the cut itself, so the animation knows the members and the piece
    return {"member_forces": N, "reactions": reactions, "method": "method_of_sections", "steps": steps,
            "cut_members": list(cut_members), "part_nodes": list(part_nodes)}

"""Method of sections (Ritter): forces in the 3 members of one cut.

Cut the truss through exactly 3 members and keep one piece. Each N comes from
one equation: the moment about its Ritter point (where the lines of the other
two cut members cross), or a force sum if the other two are parallel.
Only for statically determinate trusses with one pin and one roller.
Sign convention: N positive = tension, negative = compression.
"""

import numpy as np
from .truss_joints_solver import support_reactions
from .truss_joints_solver import direction_member_node

def check_cut(model, cut_members_index_list, part_nodes):
    """Check that the user's cut is a real cut through exactly 3 members.

    cut_members_index_list: the members the cut line goes through, e.g. [4, 11, 1].
    part_nodes: the nodes of the piece we keep, e.g. ["L0", "L1", "U1"].

    A member is really cut if one node is in part_nodes and the other is not.
    Raises a ValueError if there are not exactly 3 cut members, or if the list
    and the real cut do not match (a listed member is not cut, or a cut
    member is missing in the list).
    """

    # one part gives 3 equations, and each cut member needs "the other two" -> exactly 3
    if len(cut_members_index_list) != 3:
        raise ValueError(f"the method of sections needs exactly 3 cut members, got {len(cut_members_index_list)}")

    for index, member in enumerate(model.members):

        start_inside = member["start_name"] in part_nodes # True / False
        end_inside = member["end_name"] in part_nodes

        if index in cut_members_index_list:
            if start_inside == end_inside:
                raise ValueError(f"member {index} is in cut_members but is not cut")

        else:
            if start_inside != end_inside:
                raise ValueError(f"member {index} is cut but missing in cut_members")

def ritter_point(model, member_a_index, member_b_index):
    """Point where the lines of two members cross (the Ritter point).

    The lines are the members extended endlessly in both directions, so the
    point can also lie outside the truss. Returns (x, y), or None if the two
    members are parallel (their lines never cross).

    In the method of sections, pass the two cut members that should drop out
    of the moment equation; the third cut member is the one you want to find.
    Example (Pratt truss): ritter_point(model, 4, 11) -> (3, 3)
    """

    # every point on a member's line = start node + distance * direction

    # member a: its start node and its direction (cos, sin)
    start_node_name_member_a = model.members[member_a_index]["start_name"]
    cos_member_a, sin_member_a = model.member_direction(member_a_index)

    # member b: its start node and its direction (cos, sin)
    start_node_name_member_b = model.members[member_b_index]["start_name"]
    cos_member_b, sin_member_b = model.member_direction(member_b_index)

    rp_x = 0 # Ritter point x
    rp_y = 0 # Ritter point y

    # The lines cross where both give the same point:
    #   start_a + t * direction_a = start_b + s * direction_b
    # (t, s = distance along member a / b from its start node)
    # Unknowns t and s to the left:
    #   x:  cos_a * t - cos_b * s = x_b - x_a
    #   y:  sin_a * t - sin_b * s = y_b - y_a
    # "direction" holds the numbers in front of t and s
    direction = np.array([[cos_member_a, -cos_member_b], [sin_member_a, -sin_member_b]])

    # determinant 0 = the members are parallel, the lines never cross
    # (abs and a small tolerance because of rounding errors)
    if abs(np.linalg.det(direction)) < 1e-9:

        return None

    else:

        x_member_a_start_node = model.get_node(start_node_name_member_a)["x"]
        y_member_a_start_node = model.get_node(start_node_name_member_a)["y"]

        x_member_b_start_node = model.get_node(start_node_name_member_b)["x"]
        y_member_b_start_node = model.get_node(start_node_name_member_b)["y"]

        # right side of the two equations: x_b - x_a and y_b - y_a
        position = np.array([x_member_b_start_node - x_member_a_start_node, y_member_b_start_node - y_member_a_start_node])

        # solve the 2 equations -> [t, s]
        distance_along = np.linalg.solve(direction, position)

        # t = how far to walk along member a (can be negative = backwards)
        distance_along_a = distance_along[0]

        # walk t along member a: split the distance into its x part (cos) and y part (sin)
        rp_x = x_member_a_start_node + distance_along_a * cos_member_a
        rp_y = y_member_a_start_node + distance_along_a * sin_member_a

        # float(): plain Python numbers instead of numpy numbers
        return float(rp_x), float(rp_y)

def member_force_from_moment(model, member_index, point, part_nodes, reactions):
    """Force N of one cut member from the moment about its Ritter point.

    The other two cut members pass through the point, so only the known forces
    on our piece (loads and reactions in part_nodes) and N are left:
    known moment + N * lever = 0. Moments counter-clockwise positive.

    Example (Pratt truss, member 1, point (3, 3)): known moment -54000, N = 18000
    """
    rp_x, rp_y = point  # Ritter point

    # moment of the known forces on our piece (only nodes in part_nodes count)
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

        # reaction at this node (only if it is a support)
        if node_name in reactions:

            Rx = reactions[node_name]["Rx"]
            Ry = reactions[node_name]["Ry"]

            known_moment_supports += (x_node - rp_x) * Ry - (y_node - rp_y) * Rx

    known_moment = known_moment_supports + known_moment_external_loads

    # the unknown member force

    unknown_member = model.members[member_index]

    # the member force acts at the member's node that is inside our piece
    if unknown_member["start_name"] in part_nodes:
        inside_node = unknown_member["start_name"]
    else:
        inside_node = unknown_member["end_name"]

    x_inside = model.get_node(inside_node)["x"]
    y_inside = model.get_node(inside_node)["y"]

    # direction from the inside node towards the outside (tension assumed)
    cos_unknown, sin_unknown = direction_member_node(model, member_index, inside_node)

    # lever = moment of a force of size 1 along the member ("moment per newton")
    lever = (x_inside - rp_x) * sin_unknown - (y_inside - rp_y) * cos_unknown

    # known_moment + N * lever = 0
    N = -known_moment / lever

    return float(N)

def member_force_from_force_sum(model, member_index, parallel_index, part_nodes, reactions):
    """Force N of one cut member when the other two cut members are parallel.

    There is no Ritter point then. Instead: sum of forces perpendicular to the
    two parallel members. They have no part in that direction, so only N of
    this member is left.

    parallel_index: index of one of the two parallel members.
    Example (Pratt truss, member 11, members 4 and 1 horizontal):
        perpendicular = up, so it is sum Fy -> N = 5657
    """

    cos_parallel, sin_parallel = model.member_direction(parallel_index)

    # perp_x and perp_y pick ONE force sum (the one where the parallel members drop out):
    #   perp_x = 0, perp_y = 1  ->  sum of forces in y  (parallel members horizontal)
    #   perp_x = 1, perp_y = 0  ->  sum of forces in x  (parallel members vertical;
    #                                                    can also come out as -1, 0: same sum)
    #   anything else           ->  sum along a tilted direction (parallel members sloped)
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

    # everything known in the equation (Pratt, member 11: 14000 - 10000 = 4000)
    known_perp = perp_load + perp_reactions

    # the unknown member: it acts at its node inside our piece
    unknown_member = model.members[member_index]

    if unknown_member["start_name"] in part_nodes:
        inside_node = unknown_member["start_name"]
    else:
        inside_node = unknown_member["end_name"]

    # direction from the inside node towards the outside (tension assumed)
    cos_unknown, sin_unknown = direction_member_node(model, member_index, inside_node)

    # factor: N * factor = the part of N in the direction we sum in
    #   sum Fx = 0  ->  factor = cos of the member, N * factor = x part of N
    #   sum Fy = 0  ->  factor = sin of the member, N * factor = y part of N
    # Pratt, member 11 (sum Fy): factor = -0.707, N * factor = 5657 * (-0.707) = -4000 (4000 N down)
    factor = cos_unknown * perp_x + sin_unknown * perp_y

    N = -known_perp / factor

    return float(N)


def solve_method_of_section(model, cut_members, part_nodes):
    """Solve one cut with the method of sections: N of the 3 cut members.

    For each cut member: take the other two, find their Ritter point, then
    moment about it or a force sum if the other two are parallel.

    Returns {"N": {member index: N}, "reactions": ..., "steps": [...]}.
    Only the 3 cut members get an N. N positive = tension, negative = compression.
    Example (Pratt truss, cut [1, 4, 11], piece ["L0", "L1", "U1"]):
        N = {1: 18000, 4: -18000, 11: 5657}
        steps = [{"member": 1, "ritter_point": (3, 3), "equation": "moment", "N": 18000}, ...]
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

        # the other two cross -> moment about their crossing point
        if point is not None:
            equation = "moment"
            moment_member_index = member_force_from_moment(model, index_member, point, part_nodes, reactions)
            N[index_member] = moment_member_index

        # the other two are parallel -> force sum perpendicular to them
        else:
            equation = "force sum"
            force_sum = member_force_from_force_sum(model = model, member_index = index_member, parallel_index = other_index_1, part_nodes = part_nodes, reactions = reactions)
            N[index_member] = force_sum

        steps.append({"member": index_member, "ritter_point": point, "equation": equation, "N": N[index_member]})

    return {"N": N, "reactions": reactions, "steps": steps}
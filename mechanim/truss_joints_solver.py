"""Method of joints: member forces and reactions of a TrussModel.

Equilibrium only (no material), for statically determinate trusses with one
pin and one roller. For teaching, it also records the order in which the
joints were solved, for the step-by-step animation.

Sign convention: x positive to the right, y positive upwards,
N positive = tension, N negative = compression.

solve(model) returns:
    {"N": [...], "reactions": {name: {"Rx": ..., "Ry": ...}}, "steps": [...]}
"steps" is the order of the joints, e.g.
    [{"node": "A", "found": {0: 0, 2: 0}}, {"node": "B", "found": {1: -12}}]
"""

import numpy as np

from .truss_model import *

def check_statically_determinate(model):
    """True if members + support reactions == 2 * nodes, otherwise False.

    A pin gives 2 reactions, a roller gives 1.
    Example: triangle with pin + roller -> 3 + 3 == 2 * 3 -> True
    """
    number_of_members = len(model.members)
    number_of_nodes = len(model.nodes)

    # one reaction for every blocked direction
    number_of_support_reactions = 0

    for support_info in model.supports.values():

        if support_info["fix_x"]:
            number_of_support_reactions += 1

        if support_info["fix_y"]:
            number_of_support_reactions += 1

    return number_of_members + number_of_support_reactions == 2 * number_of_nodes

def support_reactions(model):
    """Support reactions of the whole truss (one pin + one roller only).

    Moment about the pin gives the roller Ry, then sum Fy gives the pin Ry
    and sum Fx gives the pin Rx.
    Example: {"A": {"Rx": 0, "Ry": 0}, "B": {"Rx": 0, "Ry": 12}}
    """
    count_pin = 0
    count_roller = 0
    pin_node_name = ""
    roller_node_name = ""

    # find the pin and the roller
    for name, support_info in model.supports.items():

        kind = support_info["kind"]

        if kind == "pin":
            pin_node_name = name
            count_pin += 1

        if kind == "roller":
            roller_node_name = name
            count_roller += 1

    if count_pin != 1 or count_roller != 1:
        raise ValueError(
            f"only one pin + one roller are supported for now, "
            f"found {count_pin} pin(s) and {count_roller} roller(s)"
        )

    total_Fx = 0
    total_Fy = 0

    # model.loads holds only the applied loads, the reactions are what we look for
    for loads in model.loads.values():

        total_Fx += loads["Fx"]
        total_Fy += loads["Fy"]

    # position of the pin and the roller (m)
    x_pin = model.get_node(pin_node_name)["x"]
    y_pin = model.get_node(pin_node_name)["y"]
    x_roller = model.get_node(roller_node_name)["x"]

    # roller right above or below the pin: the truss can rotate, and we would divide by 0
    if x_roller == x_pin:
        raise ValueError(
            f"roller {roller_node_name} is vertically above or below pin {pin_node_name}: "
            f"the truss can rotate about the pin"
        )

    # moment of all loads about the pin
    moment_at_pin_support = 0

    for name, loads in model.loads.items():

        x = model.get_node(name)["x"]
        y = model.get_node(name)["y"]

        Fx = loads["Fx"]
        Fy = loads["Fy"]

        moment_at_pin_support += Fy * (x - x_pin) - Fx * (y - y_pin)

    # moment of loads + moment of roller = 0
    R_y_roller = -moment_at_pin_support / (x_roller - x_pin)

    # sum Fy = 0 and sum Fx = 0
    R_y_pin = -total_Fy - R_y_roller
    R_x_pin = -total_Fx

    return {
        pin_node_name: {"Rx": R_x_pin, "Ry": R_y_pin},
        roller_node_name: {"Rx": 0, "Ry": R_y_roller},  # a roller has no Rx
    }

def members_attached_to_a_node(model, node_name): # TODO: shorter name, e.g. members_at_node
    """Indices of the members that start or end at a node.

    Example (triangle, members 0: A-B, 1: B-C, 2: A-C): "A" -> [0, 2]
    """
    model.get_node(node_name) # error if the node does not exist

    list_of_members_indices = []

    for index, member in enumerate(model.members):

        if member["start_name"] == node_name or member["end_name"] == node_name:
            list_of_members_indices.append(index)

    return list_of_members_indices

def direction_member_node(model, member_index, node_name):
    """(cos, sin) of the member, pointing from this node to its other node.

    Tension pulls the joint that way, so N > 0 means tension at both ends.
    Example: member A-C seen from A -> (0.8, 0.6), seen from C -> (-0.8, -0.6)
    """

    member = model.members[member_index]
    if member["start_name"] == node_name:
        cos, sin = model.member_direction(member_index)

    elif member["end_name"] == node_name:
        cos_end, sin_end = model.member_direction(member_index)
        cos = -cos_end
        sin = -sin_end

    else:
        raise ValueError(f"Node {node_name} is not attached to member index {member_index}")

    return cos, sin

def solve_joint(model, node_name, known_N, reactions):
    """Cut one joint free and find its 1 or 2 unknown member forces.

    known_N: member forces found so far, {member index: N} (only read).
    Returns only the new ones, e.g. {1: -12}.
    """
    # split the members at this joint into known and unknown
    known_members = []
    unknown_members = []

    for member_index in members_attached_to_a_node(model, node_name):

        if member_index in known_N:
            known_members.append(member_index)
        else:
            unknown_members.append(member_index)

    if not (1 <= len(unknown_members) <= 2):
        raise ValueError(
            f"joint {node_name} has {len(unknown_members)} unknown member forces, "
            f"solve_joint needs 1 or 2"
        )

    # add up all known forces at this joint
    known_x = 0
    known_y = 0

    # load
    if node_name in model.loads:
        known_x += model.loads[node_name]["Fx"]
        known_y += model.loads[node_name]["Fy"]

    # reaction
    if node_name in reactions:
        known_x += reactions[node_name]["Rx"]
        known_y += reactions[node_name]["Ry"]

    # members we already know
    for member_index in known_members:
        cos, sin = direction_member_node(model, member_index, node_name)
        known_x += known_N[member_index] * cos
        known_y += known_N[member_index] * sin

    # solve:  cos1*N1 + cos2*N2 = -known_x
    #         sin1*N1 + sin2*N2 = -known_y
    new_N = {}

    if len(unknown_members) == 2:

        index_1, index_2 = unknown_members
        cos_1, sin_1 = direction_member_node(model, index_1, node_name)
        cos_2, sin_2 = direction_member_node(model, index_2, node_name)

        coefficients = np.array([[cos_1, cos_2],
                                 [sin_1, sin_2]])
        right_side = np.array([-known_x, -known_y])

        # both members on one line: cannot be solved
        if abs(np.linalg.det(coefficients)) < 1e-9:
            raise ValueError(
                f"the two unknown members at joint {node_name} lie on one line, "
                f"the joint cannot be solved on its own"
            )

        N_1, N_2 = np.linalg.solve(coefficients, right_side)
        new_N[index_1] = float(N_1)
        new_N[index_2] = float(N_2)

    else:  # one unknown

        index_1 = unknown_members[0]
        cos_1, sin_1 = direction_member_node(model, index_1, node_name)

        # divide by the bigger one, never by 0
        if abs(cos_1) >= abs(sin_1):
            new_N[index_1] = -known_x / cos_1
        else:
            new_N[index_1] = -known_y / sin_1

    return new_N

def find_next_joint(model, known_N):
    """First node with 1 or 2 unknown member forces, or None if there is none."""
    for node_name in model.nodes:

        number_of_unknowns = 0
        for member_index in members_attached_to_a_node(model, node_name):
            if member_index not in known_N:
                number_of_unknowns += 1

        if 1 <= number_of_unknowns <= 2:
            return node_name

    return None

def solve(model):
    """Solve the truss joint by joint.

    Returns {"N": member forces, "reactions": ..., "steps": order of the joints}.
    N positive = tension, negative = compression. Raises ValueError if the
    truss is not statically determinate or the method gets stuck.
    """
    if not check_statically_determinate(model):
        raise ValueError(
            "the truss is not statically determinate "
            "(members + support reactions != 2 * nodes), the method of joints cannot solve it"
        )

    reactions = support_reactions(model)

    known_N = {}   # starts empty, fills up joint by joint
    steps = []     # which joint, which forces (for the animation)

    while len(known_N) < len(model.members):

        node_name = find_next_joint(model, known_N)

        # nothing solvable left: stop, otherwise the loop runs forever
        if node_name is None:
            raise ValueError(
                "method of joints is stuck: no joint with 1 or 2 unknown "
                "member forces left"
            )

        new_N = solve_joint(model, node_name, known_N, reactions)

        known_N.update(new_N)
        steps.append({"node": node_name, "found": new_N})

    # dictionary -> list in member order
    N = np.array([known_N[index] for index in range(len(model.members))])

    return {
        "N": N,
        "reactions": reactions,
        "steps": steps,
    }

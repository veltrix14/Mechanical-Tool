"""Method of joints: member forces and reactions of a TrussModel.

Statically determinate trusses with one pin and one roller. No Manim.
x right, y up positive; N positive = tension.
"""


import numpy as np

from .common import is_zero, member_direction_from_node, members_at_node, support_reactions
from .stability import is_statically_determinate


def solve_joint(model, node_name, known_N, reactions):
    """Cut one joint free and find its 1 or 2 unknown member forces.

    Parameters
    ----------
    model
        The truss.
    node_name
        The joint to solve.
    known_N
        Member forces found so far, {member index: N} (only read).
    reactions
        Support reactions, as returned by support_reactions.

    Returns
    -------
    Only the new forces, e.g. {1: -12}.

    Raises
    ------
    ValueError
        If the joint has not 1 or 2 unknowns, or its two unknown members lie
        on one line.
    """
    # split the members at this joint into known and unknown
    known_members = []
    unknown_members = []

    for member_index in members_at_node(model, node_name):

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
        cos, sin = member_direction_from_node(model, member_index, node_name)
        known_x += known_N[member_index] * cos
        known_y += known_N[member_index] * sin

    # solve two equations (x and y) for the two unknown member forces
    new_N = {}

    if len(unknown_members) == 2:

        index_1, index_2 = unknown_members
        cos_1, sin_1 = member_direction_from_node(model, index_1, node_name)
        cos_2, sin_2 = member_direction_from_node(model, index_2, node_name)
        coefficients = np.array([[cos_1, cos_2],
                                 [sin_1, sin_2]])
        right_side = np.array([-known_x, -known_y])

        # both members on one line: their forces cannot be told apart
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
        cos_1, sin_1 = member_direction_from_node(model, index_1, node_name)

        # divide by the bigger of the two, never by 0
        if abs(cos_1) >= abs(sin_1):
            new_N[index_1] = -known_x / cos_1
        else:
            new_N[index_1] = -known_y / sin_1

    return new_N

def find_next_joint(model, known_N):
    """Return the first node with 1 or 2 unknown member forces that can be solved.

    Parameters
    ----------
    model
        The truss.
    known_N
        Member forces found so far, {member index: N}.

    Returns
    -------
    The node name, or None if there is none.
    """
    for node_name in model.nodes:

        unknown_members = []
        for member_index in members_at_node(model, node_name):
            if member_index not in known_N:
                unknown_members.append(member_index)
        if len(unknown_members) == 1:
            return node_name
        if len(unknown_members) == 2 and not _in_line(model, node_name, *unknown_members):
            return node_name

    return None


def _in_line(model, node_name, member_a, member_b):
    """Check whether two members at a node lie on one line.

    Parameters
    ----------
    model
        The truss.
    node_name
        The node both members meet at.
    member_a, member_b
        The two member indices.

    Returns
    -------
    True if they are parallel (cross product of their directions about 0).
    """
    cos_a, sin_a = member_direction_from_node(model, member_a, node_name)
    cos_b, sin_b = member_direction_from_node(model, member_b, node_name)

    return is_zero(cos_a * sin_b - sin_a * cos_b)


def find_zero_force_members(model, reactions):
    """Find the zero-force members with the joint rules, before the joints are solved.

    Rules: "two members", "third member", "force along member", "last member".
    The support reactions are known by then, so at a support they count as an
    outside force like a load; a support whose reaction is 0 is an unloaded joint.

    Parameters
    ----------
    model
        The truss.
    reactions
        The support reactions, from support_reactions.

    Returns
    -------
    A list in the order found, one dict per member:
    {"member": index, "node": joint where the rule applies, "rule": "two members",
    "third member" or "last member"}.

    Examples
    --------
    Pratt truss: U2 and L3 have three members, two of them on one line:
        >>> find_zero_force_members(pratt, support_reactions(pratt))
        [{'member': 9, 'node': 'U2', 'rule': 'third member'},
         {'member': 10, 'node': 'L3', 'rule': 'third member'}]
    """
    found = []
    zero_members = set()

    changed = True
    while changed:
        changed = False
        for node_name in model.nodes:

            # the members still carrying something
            members = [index for index in members_at_node(model, node_name) if index not in zero_members]
            new_zero = []

            # the outside force at the joint: its load and its support reaction together
            load = model.loads.get(node_name, {"Fx": 0, "Fy": 0})
            reaction = reactions.get(node_name, {"Rx": 0, "Ry": 0})
            force = (load["Fx"] + reaction["Rx"], load["Fy"] + reaction["Ry"])

            # a force on the joint: the members must balance it, so only the rule for a
            # force along one of two members works here; with no force (also a support
            # whose reaction is 0) the rules of an unloaded joint below apply
            if not is_zero(np.hypot(*force)):
                # the force lies on one member's line: the other member carries nothing
                if len(members) == 2 and not _in_line(model, node_name, *members):
                    for along, other in [(members[0], members[1]), (members[1], members[0])]:
                        cos_m, sin_m = member_direction_from_node(model, along, node_name)
                        if is_zero((cos_m * force[1] - sin_m * force[0]) / np.hypot(*force)):
                            new_zero = [(other, "force along member")]

            elif len(members) == 1:
                new_zero = [(members[0], "last member")]

            elif len(members) == 2 and not _in_line(model, node_name, *members):
                new_zero = [(members[0], "two members"), (members[1], "two members")]

            elif len(members) == 3:
                for index in members:
                    others = [other for other in members if other != index]
                    if _in_line(model, node_name, *others) and not _in_line(model, node_name, index, others[0]):
                        new_zero = [(index, "third member")]
            for index, rule in new_zero:
                zero_members.add(index)
                found.append({"member": index, "node": node_name, "rule": rule})
                changed = True

    return found

def solve_method_of_joints(model):
    """Solve the truss joint by joint.

    Parameters
    ----------
    model
        The truss.

    Returns
    -------
    {"member_forces": {member index: N}, "reactions": ..., "method": "method_of_joints",
    "steps": [...], "zero_force_members": [...]}; N has every member, in
    member order, positive = tension, negative = compression (same shape as
    the method of sections, which only has the 3 cut members). The
    zero-force members are found first (find_zero_force_members) and never
    appear in "steps". See the module docstring for the shape of "steps".

    Raises
    ------
    ValueError
        If the truss is not statically determinate or the method gets stuck.
    """
    if not is_statically_determinate(model):
        raise ValueError(
            "the truss is not statically determinate "
            "(members + support reactions != 2 * nodes), the method of joints cannot solve it"
        )

    reactions = support_reactions(model)

    # like on paper: the zero-force members are found first, so the joints only solve the
    # members that carry load
    zero_force_members = find_zero_force_members(model, reactions)

    known_N = {zero["member"]: 0.0 for zero in zero_force_members}   # fills up joint by joint
    steps = []     # which joint, which forces (for the animation)

    while len(known_N) < len(model.members):

        node_name = find_next_joint(model, known_N)

        # nothing solvable left: stop, or the loop would run forever
        if node_name is None:
            raise ValueError(
                "method of joints is stuck: no joint with 1 or 2 unknown "
                "member forces left"
            )
        new_N = solve_joint(model, node_name, known_N, reactions)
        known_N.update(new_N)
        steps.append({"node": node_name, "solved_forces": new_N})

    # sorted into member order
    N = {index: known_N[index] for index in range(len(model.members))}

    return {
        "member_forces": N,
        "reactions": reactions,
        "method": "method_of_joints",
        "steps": steps,
        "zero_force_members": zero_force_members,
    }

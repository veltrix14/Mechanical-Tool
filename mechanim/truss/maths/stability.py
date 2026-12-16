"""Stability: can the truss move, and does equilibrium alone give its forces?

Built on the equilibrium matrix A (all joint equations at once). No Manim.
N > 0 = tension.
"""

import math
import numpy as np
from .common import member_direction_from_node


def count_determinacy(model):
    """Count members, support reactions and nodes of the truss.

    A pin gives 2 reactions, a roller gives 1.

    Parameters
    ----------
    model
        The truss.

    Returns
    -------
    (members, support reactions, nodes)

    Examples
    --------
    >>> count_determinacy(triangle_with_pin_and_roller)
    (3, 3, 3)
    """
    num_of_members = len(model.members)
    num_of_nodes = len(model.nodes)

    # one reaction for every blocked direction
    num_of_support_reactions = 0

    for support_info in model.supports.values():

        if support_info["fix_x"]:
            num_of_support_reactions += 1
        if support_info["fix_y"]:
            num_of_support_reactions += 1

    return num_of_members, num_of_support_reactions, num_of_nodes


def is_statically_determinate(model):
    """Check whether members + support reactions == 2 * nodes.

    Parameters
    ----------
    model
        The truss.

    Returns
    -------
    True if statically determinate, otherwise False.

    Examples
    --------
    Triangle with pin + roller: 3 + 3 == 2 * 3:
        >>> is_statically_determinate(triangle_with_pin_and_roller)
        True
    """
    num_of_members, num_of_support_reactions, num_of_nodes = count_determinacy(model)

    return num_of_members + num_of_support_reactions == 2 * num_of_nodes


def equilibrium_matrix(model):
    """Build the equilibrium matrix A of the truss.

    Rows: sum F_x, sum F_y per node. Columns: member forces, then support reactions.

    Parameters
    ----------
    model
        The truss.

    Returns
    -------
    (A, unknowns): A as a numpy array; unknowns names each column, e.g.
    ("member", 2) or ("reaction", "A", "Rx").
    """
    node_names = list(model.nodes)
    row_of = {name: 2 * i for i, name in enumerate(node_names)}

    unknowns = [("member", index) for index in range(len(model.members))]
    reaction_directions = []
    for name, support in model.supports.items():
        if support["kind"] == "pin":
            unknowns += [("reaction", name, "Rx"), ("reaction", name, "Ry")]
            reaction_directions += [(name, (1, 0)), (name, (0, 1))]
        else:
            # a roller pushes straight off its ground (straight up on flat ground)
            angle = math.radians(support.get("angle", 0))
            unknowns.append(("reaction", name, "R"))
            reaction_directions.append((name, (-math.sin(angle), math.cos(angle))))

    A = np.zeros((2 * len(node_names), len(unknowns)))

    # a member in tension pulls each of its nodes towards the other
    for index, member in enumerate(model.members):
        for node_name in (member["start"], member["end"]):
            cos, sin = member_direction_from_node(model, index, node_name)
            A[row_of[node_name], index] = cos
            A[row_of[node_name] + 1, index] = sin

    column = len(model.members)
    for name, (x, y) in reaction_directions:
        A[row_of[name], column] = x
        A[row_of[name] + 1, column] = y
        column += 1

    return A, unknowns


def load_vector(model):
    """Return the loads as one column, in the row order of equilibrium_matrix.

    Parameters
    ----------
    model
        The truss.

    Returns
    -------
    A numpy array: Fx, Fy of each node (0 where there is no load).
    """
    loads = []
    for name in model.nodes:
        load = model.loads.get(name, {"Fx": 0, "Fy": 0})
        loads += [load["Fx"], load["Fy"]]

    return np.array(loads, dtype=float)


def classify(model):
    """Find out whether the truss is a mechanism, determinate or indeterminate.

    Unlike the count m + r = 2k this also finds a truss whose count is right
    but where one part can still move (and another part has a member too many).

    Parameters
    ----------
    model
        The truss.

    Returns
    -------
    {"equations": 2k, "unknowns": m + r, "mechanisms": number of independent ways
    it can move, "self_stress_states": number of independent self-balancing force
    sets, "kind": "mechanism", "determinate", "indeterminate" or "mechanism and
    indeterminate"}.
    """
    A, unknowns = equilibrium_matrix(model)
    rank = np.linalg.matrix_rank(A)
    mechanisms = A.shape[0] - rank
    self_stresses = A.shape[1] - rank

    if mechanisms and self_stresses:
        kind = "mechanism and indeterminate"
    elif mechanisms:
        kind = "mechanism"
    elif self_stresses:
        kind = "indeterminate"
    else:
        kind = "determinate"

    return {"equations": A.shape[0], "unknowns": A.shape[1], "mechanisms": mechanisms,
            "self_stress_states": self_stresses, "kind": kind}


def self_stress_states(model):
    """Return the member forces that balance on their own (no load, no reactions needed).

    Adding any amount of one of them to a solution gives another solution:
    the reason an indeterminate truss cannot be solved with equilibrium alone.

    Parameters
    ----------
    model
        The truss.

    Returns
    -------
    A list of numpy arrays, one per state, in the column order of
    equilibrium_matrix (members first, then reactions); each scaled so its
    largest entry is 1. Empty for a determinate truss.
    """
    A, unknowns = equilibrium_matrix(model)
    rank = np.linalg.matrix_rank(A)

    # the ways the truss can move without stretching any member
    _, _, vt = np.linalg.svd(A)
    states = []
    for vector in vt[rank:]:
        largest = vector[np.argmax(np.abs(vector))]
        states.append(vector / largest)

    return states


# ---- the motion of a mechanism ----

def _node_positions(model):
    """Return the node coordinates as one column: x, y of each node, in the order of model.nodes."""
    return np.array([value for name in model.nodes
                     for value in (model.get_node(name)["x"], model.get_node(name)["y"])], dtype=float)


def _constraints(model, positions, start):
    """Return what the members and supports allow, at the node positions given.

    Parameters
    ----------
    model
        The truss.
    positions
        X, y of each node (as from _node_positions).
    start
        The positions the lengths and supports are measured from.

    Returns
    -------
    (g, J): g is 0 where nothing is violated; J holds its derivatives (one row
    per constraint, one column per node coordinate).
    """
    row_of = {name: 2 * i for i, name in enumerate(model.nodes)}
    g = []
    J = []

    for member in model.members:
        i, j = row_of[member["start"]], row_of[member["end"]]
        d = positions[j:j + 2] - positions[i:i + 2]
        length = np.linalg.norm(start[j:j + 2] - start[i:i + 2])
        g.append((d @ d - length ** 2) / (2 * length))
        row = np.zeros(len(positions))
        row[i:i + 2] = -d / length
        row[j:j + 2] = d / length
        J.append(row)

    # the same reaction directions as in the equilibrium matrix: a pin blocks x and y, a
    # roller the direction off its ground
    for name, support in model.supports.items():
        i = row_of[name]
        if support["kind"] == "pin":
            blocked = [(1, 0), (0, 1)]
        else:
            angle = math.radians(support.get("angle", 0))
            blocked = [(-math.sin(angle), math.cos(angle))]
        for direction in blocked:
            direction = np.array(direction, dtype=float)
            g.append(direction @ (positions[i:i + 2] - start[i:i + 2]))
            row = np.zeros(len(positions))
            row[i:i + 2] = direction
            J.append(row)

    return np.array(g), np.array(J)


def _free_directions(J):
    """Return the directions the nodes can move in without breaking any constraint (to first order).

    Parameters
    ----------
    J
        The derivatives from _constraints.

    Returns
    -------
    A list of orthonormal numpy arrays (one per degree of freedom); empty if
    the truss cannot move.
    """
    _, s, vt = np.linalg.svd(J)
    tolerance = 1e-9 * max(1.0, s[0] if len(s) else 1.0)
    rank = int(np.sum(s > tolerance))
    return list(vt[rank:])


def _largest_node_move(vector):
    """Return how far the node that moves the most moves, for x, y of each node in one column."""
    return max(np.hypot(vector[0::2], vector[1::2]))


def _as_nodes(model, vector):
    """Return {node name: (x, y)} for a column with x, y of each node."""
    return {name: (float(vector[2 * i]), float(vector[2 * i + 1])) for i, name in enumerate(model.nodes)}


def mechanism_modes(model):
    """Return the ways the truss can start to move without any member changing length.

    Members keep their length, pins stay put, rollers stay on their ground.
    One entry per degree of freedom that is left; none if the truss is rigid.

    Parameters
    ----------
    model
        The truss.

    Returns
    -------
    A list of {node name: (dx, dy)}, each scaled so the node that moves the most
    moves by 1; empty if the truss cannot move.

    Examples
    --------
    A square of four members, pin at A, roller at B: one mode, the top two
    nodes move sideways together (it sways into a parallelogram).
    """
    start = _node_positions(model)
    _, J = _constraints(model, start, start)
    return [_as_nodes(model, mode / _largest_node_move(mode)) for mode in _free_directions(J)]


def prescribed_motion(model, drives, steps=30):
    """Move a mechanism the way you prescribe, every member keeping its exact length.

    Pins stay and rollers stay on their ground.

    Parameters
    ----------
    model
        The truss.
    drives
        What is prescribed: (node name, (x, y) direction, how far) each,
        e.g. [("C", (0, 1), -0.1)] for C 0.1 down.
    steps
        How many positions the motion is cut into.

    Returns
    -------
    A list of {node name: (x, y)}, from the truss as given to the end.

    Raises
    ------
    ValueError
        If the truss cannot move that way: it is rigid, or the motion
        asked for goes against the member lengths or the supports.

    Examples
    --------
    >>> path = prescribed_motion(model, [("C", (0, 1), -0.1)])
    >>> path[-1]["B"]     # where the roller B has rolled to
    """
    start = _node_positions(model)
    size = max(np.ptp(start[0::2]), np.ptp(start[1::2]), 1e-9)
    row_of = {name: 2 * i for i, name in enumerate(model.nodes)}
    for name, _, _ in drives:
        model.get_node(name)

    directions = [np.array(direction, dtype=float) / np.linalg.norm(direction) for _, direction, _ in drives]

    _, J = _constraints(model, start, start)
    if not _free_directions(J):
        raise ValueError("the truss cannot move: every node is held by its members and supports")

    path = [_as_nodes(model, start)]
    positions = start.copy()
    for k in range(1, steps + 1):
        share = k / steps
        trial = positions.copy()
        for _ in range(50):
            g, J = _constraints(model, trial, start)
            # the prescribed motions as extra conditions, met when each node has moved as
            # far as asked
            rows, values = [], []
            for (name, _, amount), direction in zip(drives, directions):
                i = row_of[name]
                values.append(direction @ (trial[i:i + 2] - start[i:i + 2]) - share * amount)
                row = np.zeros(len(trial))
                row[i:i + 2] = direction
                rows.append(row)
            G = np.concatenate([g, values])
            if np.max(np.abs(G)) < 1e-10 * size:
                break
            # the smallest correction that meets all of them, so the other nodes move as
            # little as possible
            trial = trial - np.linalg.lstsq(np.vstack([J, rows]), G, rcond=None)[0]
        else:
            raise ValueError("the truss cannot move that way: the motion asked for would change a member's "
                             "length or leave a support (prescribe less, e.g. only dx or only dy)")
        positions = trial
        path.append(_as_nodes(model, positions))

    return path


def move_mechanism(model, distance=None, steps=60):
    """Follow the motion of a mechanism, keeping every member at its exact length.

    It starts the way the loads drive it, and stops after distance or when the
    motion locks.

    Parameters
    ----------
    model
        The truss.
    distance
        How far the node that moves the most travels, in metres; None =
        a quarter of the truss's size.
    steps
        How many positions the motion is cut into.

    Returns
    -------
    {"kind": "rigid", "mechanism" or "infinitesimal", "degrees_of_freedom": n,
    "load_drives": True if the loads drive the motion, "start_direction":
    {node name: (dx, dy)} or None, "positions": [{node name: (x, y)}, ...]
    (the first one is the truss as given), "stopped_because": "distance",
    "locked", "ground" or None}.
    """
    start = _node_positions(model)
    _, J = _constraints(model, start, start)
    free = _free_directions(J)
    result = {"kind": "rigid", "degrees_of_freedom": len(free), "load_drives": False,
              "start_direction": None, "positions": [_as_nodes(model, start)], "stopped_because": None}
    if not free:
        return result

    size = max(np.ptp(start[0::2]), np.ptp(start[1::2]), 1e-9)
    if distance is None:
        distance = size / 4

    # the part of the load that pushes along the free directions
    loads = load_vector(model)
    direction = sum((mode @ loads) * mode for mode in free)
    result["load_drives"] = bool(np.linalg.norm(direction) > 1e-9 * max(1.0, np.linalg.norm(loads)))
    if not result["load_drives"]:
        direction = free[0]

    direction = direction / _largest_node_move(direction)
    result["start_direction"] = _as_nodes(model, direction)

    # the ground is the lowest support; a node above it must not go below it
    supported = [name for name in model.supports]
    ground = min(model.get_node(name)["y"] for name in supported) if supported else None
    above_ground = [i for i, name in enumerate(model.nodes)
                    if name not in model.supports and ground is not None and start[2 * i + 1] > ground + 1e-9]

    step = distance / steps
    positions = start.copy()
    while _largest_node_move(positions - start) < distance - 1e-9:
        # a step along the free direction, then back onto the member lengths
        trial = positions + step * direction
        for _ in range(50):
            g, J = _constraints(model, trial, start)
            if np.max(np.abs(g)) < 1e-12 * size:
                break
            trial = trial - np.linalg.lstsq(J, g, rcond=None)[0]
        else:
            result["stopped_because"] = "locked"
            break

        # it came almost back to where it was, so the step could not be kept
        if _largest_node_move(trial - positions) < 0.2 * step:
            result["stopped_because"] = "locked"
            break
        if any(trial[2 * i + 1] < ground - 1e-9 for i in above_ground):
            result["stopped_because"] = "ground"
            break

        # the free direction here, as close as possible to the one it moved in
        free = _free_directions(J)
        if not free:
            result["stopped_because"] = "locked"
            break
        moved = trial - positions
        direction = sum((mode @ moved) * mode for mode in free)
        if np.linalg.norm(direction) < 1e-12:
            result["stopped_because"] = "locked"
            break
        direction = direction / _largest_node_move(direction)
        positions = trial
        result["positions"].append(_as_nodes(model, positions))
    else:
        result["stopped_because"] = "distance"

    # stuck at the very first step, although the maths shows a free direction
    if len(result["positions"]) == 1 and result["stopped_because"] == "locked":
        result["kind"] = "infinitesimal"
    else:
        result["kind"] = "mechanism"

    return result

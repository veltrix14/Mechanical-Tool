"""The member forces of any truss that can carry its load, and how it deforms.

No Manim. N > 0 = tension.
"""

import copy
import numpy as np
from .stability import equilibrium_matrix, load_vector, classify, self_stress_states


# ---- the real forces of an indeterminate truss: the force method ----
# Statics leaves one force open. Cut one member and call its force X:
#   - with the load and X = 0 we get the forces N0
#   - with no load and X = 1 we get the forces N1
#   - every X gives a solution: N0 + X times N1
# The real member is not cut, so the gap at the cut must close: the gap the load opens plus
# X times the gap X = 1 opens is zero, which gives the real X.

def force_method(model, redundant=None):
    """Find the real forces of a truss with one unknown too many (degree 1).

    Parameters
    ----------
    model
        The truss; members may have EA (add_member), else all are equally stiff.
    redundant
        Index of the member to cut, its force is X; None = picked by itself
        (a member the self-balancing set loads the most, the last one added on a tie).

    Returns
    -------
    {"redundant": index, "unknowns": names of the columns (equilibrium_matrix),
    "N0": forces with X = 0, "N1": forces of X = 1 without load, "delta10",
    "delta11", "X": the real X}; N0 and N1 are numpy arrays, members first, then
    the reactions. The real forces are N0 + X * N1.

    Raises
    ------
    ValueError
        If the degree is not 1, the load cannot be carried, or the member
        cannot be cut (without it the truss would move).

    Examples
    --------
    Square with both diagonals, all EA equal, P at the top left:
        >>> result = force_method(model)
        >>> result["N0"] + result["X"] * result["N1"]   # diagonals +-P/sqrt(2)
    """
    states = self_stress_states(model)
    if len(states) != 1:
        raise ValueError(f"the force method here needs exactly one unknown too many, "
                         f"not {len(states)}")

    A, unknowns = equilibrium_matrix(model)
    state = states[0]
    members = len(model.members)

    if redundant is None:
        sizes = np.abs(state[:members])
        redundant = max(i for i in range(members) if sizes[i] > sizes.max() - 1e-9)

    if abs(state[redundant]) < 1e-9:
        raise ValueError(f"member {redundant} cannot be cut: without it the truss would move")

    N1 = state / state[redundant]

    # with the load: the same equations without the cut member
    loads = load_vector(model)
    rest = np.delete(A, redundant, axis=1)
    solution = np.linalg.lstsq(rest, -loads, rcond=None)[0]
    if np.max(np.abs(rest @ solution + loads), initial=0) > 1e-9 * max(1.0, np.max(np.abs(loads))):
        raise ValueError("the load cannot be carried: the truss can move")

    N0 = np.insert(solution, redundant, 0.0)

    flexibility = np.array([model.member_length(i) / model.member_stiffness(i) for i in range(members)])
    delta10 = float(np.sum(N0[:members] * N1[:members] * flexibility))
    delta11 = float(np.sum(N1[:members] ** 2 * flexibility))

    return {"redundant": redundant, "unknowns": unknowns, "N0": N0, "N1": N1,
            "delta10": delta10, "delta11": delta11, "X": -delta10 / delta11}


def node_displacements(model, values, cut=None):
    """Return how far each node moves when the members carry these forces.

    Linear (small movements): draw them scaled up.

    Parameters
    ----------
    model
        The truss.
    values
        One value per column of equilibrium_matrix (members first).
    cut
        Index of a member that is cut (it does not hold its nodes), or None.

    Returns
    -------
    {node name: (ux, uy)}, in the length unit of the model per force unit / EA.
    """
    A, unknowns = equilibrium_matrix(model)
    members = len(model.members)
    stretch = [values[i] * model.member_length(i) / model.member_stiffness(i) for i in range(members)]

    # how much longer each member gets when the nodes move; a support allows no movement
    # along its reaction
    rows, right = [], []
    for i in range(members):
        if i != cut:
            rows.append(-A[:, i])
            right.append(stretch[i])

    for column in range(members, len(unknowns)):
        rows.append(A[:, column])
        right.append(0.0)

    u = np.linalg.lstsq(np.array(rows), np.array(right), rcond=None)[0]
    return {name: (u[2 * k], u[2 * k + 1]) for k, name in enumerate(model.nodes)}


# ---- the forces of any truss that can carry its load ----

def member_forces(model, loads=None):
    """Return the member forces and reactions of a truss under its loads (or the loads given).

    Statically determinate, or with one unknown too many (force method).

    Parameters
    ----------
    model
        The truss.
    loads
        {node name: (Fx, Fy)} to use instead of model.loads, e.g. one load
        moving across the truss; None = the model's loads.

    Returns
    -------
    A numpy array, one value per column of equilibrium_matrix (members first,
    then the reactions); N > 0 = tension.

    Raises
    ------
    ValueError
        If the truss can move, or has more than one unknown too many.

    Examples
    --------
    >>> member_forces(model)[:len(model.members)]     # the member forces
    """
    if loads is not None:
        model = copy.deepcopy(model)
        model.loads = {name: {"Fx": Fx, "Fy": Fy} for name, (Fx, Fy) in loads.items()}

    kind = classify(model)
    if kind["mechanisms"]:
        raise ValueError("the truss can move (a mechanism): it has no member forces that carry the load")
    if kind["self_stress_states"] == 0:
        A, _ = equilibrium_matrix(model)
        return np.linalg.lstsq(A, -load_vector(model), rcond=None)[0]

    result = force_method(model)
    return result["N0"] + result["X"] * result["N1"]


def without_member(model, member):
    """Return a copy of the truss without one member (e.g. one that fails).

    Parameters
    ----------
    model
        The truss.
    member
        The index of the member to take away.

    Returns
    -------
    A new TrussModel; the members after it move one index down, and marked
    angles at that member are left out.
    """
    # on a copy, so the model itself stays as it is
    reduced = copy.deepcopy(model)
    taken = reduced.members[member]
    reduced.remove_member(taken["start"], taken["end"])
    return reduced

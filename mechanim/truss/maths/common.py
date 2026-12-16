"""Statics every truss solver needs: the zero rule, member directions, support reactions.

No Manim. x right, y up positive; N positive = tension.
"""

import numpy as np


def is_zero(value):
    """Check whether a force (or factor) is zero, apart from rounding noise.

    Parameters
    ----------
    value
        The number to check.

    Returns
    -------
    True if abs(value) < 1e-6.

    Examples
    --------
    >>> is_zero(-1e-12)
    True
    >>> is_zero(0.5)
    False
    """
    return abs(value) < 1e-6


def number_text(value, sign=False):
    """Write a number short: at most 2 decimals, without trailing zeros.

    The one rule for every number on screen (forces, lever arms, factors), so
    10 is "10", not "10.00", and 7.0711 is "7.07".

    Parameters
    ----------
    value
        The number.
    sign
        True writes "+" for a positive number (member forces: + tension).

    Returns
    -------
    The text, e.g. "10", "7.07", "0.5", "+5", "-12.5"; 0 (also rounding noise) is "0".

    Examples
    --------
    >>> number_text(10.0), number_text(-7.0711), number_text(5, sign=True)
    ('10', '-7.07', '+5')
    """
    text = f"{value:+.2f}" if sign else f"{value:.2f}"
    text = text.rstrip("0").rstrip(".")

    # a tiny rounding leftover would show as "-0"
    if text in ("-0", "+0", "0"):
        return "0"

    return text


def short_places(value):
    """Return how many decimals a value needs, at most 2 (10 -> 0, 7.5 -> 1, 7.0711 -> 2).

    The same rule as number_text, for a number that changes on screen.

    Parameters
    ----------
    value
        The value.

    Returns
    -------
    0, 1 or 2.

    Examples
    --------
    >>> short_places(10.0), short_places(7.5), short_places(7.0711)
    (0, 1, 2)
    """
    rounded = round(value, 2)
    return next(places for places in (0, 1, 2)
                if abs(rounded * 10 ** places - round(rounded * 10 ** places)) < 1e-6)


def support_reactions(model):
    """Return the support reactions of the whole truss (one pin + one roller only).

    Solved as by hand: moment about the pin, then the sums of Fx and Fy.

    Parameters
    ----------
    model
        The truss.

    Returns
    -------
    {node name: {"Rx": N, "Ry": N}}; a roller on the floor has "Rx": 0.

    Raises
    ------
    ValueError
        If the supports are not exactly one pin + one roller, or the
        roller's reaction passes through the pin (the truss could rotate about it).

    Examples
    --------
    >>> support_reactions(triangle)
    {"A": {"Rx": 0, "Ry": 0}, "B": {"Rx": 0, "Ry": 12}}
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

    # the model holds only the applied loads; the reactions are what we look for
    for loads in model.loads.values():

        total_Fx += loads["Fx"]
        total_Fy += loads["Fy"]

    # position of the pin and the roller (m)
    x_pin = model.get_node(pin_node_name)["x"]
    y_pin = model.get_node(pin_node_name)["y"]
    x_roller = model.get_node(roller_node_name)["x"]
    y_roller = model.get_node(roller_node_name)["y"]

    # the roller pushes straight off its ground, turned with it
    angle = np.radians(model.supports[roller_node_name].get("angle", 0))
    n_x, n_y = -np.sin(angle), np.cos(angle)

    # the lever arm of the roller's force about the pin
    lever = (x_roller - x_pin) * n_y - (y_roller - y_pin) * n_x

    # if the roller's force passes through the pin, the truss can rotate and there is no
    # solution
    if is_zero(lever):
        raise ValueError(
            f"the reaction of roller {roller_node_name} passes through pin {pin_node_name}: "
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

    # the moments of the loads and of the roller add up to zero
    R_roller = -moment_at_pin_support / lever

    # the roller's x and y parts; tiny rounding leftovers become exactly 0
    R_x_roller = 0 if is_zero(R_roller * n_x) else R_roller * n_x
    R_y_roller = 0 if is_zero(R_roller * n_y) else R_roller * n_y

    # the forces in x and in y add up to zero
    R_x_pin = -total_Fx - R_x_roller
    R_y_pin = -total_Fy - R_y_roller

    return {
        pin_node_name: {"Rx": R_x_pin, "Ry": R_y_pin},
        roller_node_name: {"Rx": R_x_roller, "Ry": R_y_roller},
    }


def members_at_node(model, node_name):
    """Return the indices of the members that start or end at a node.

    Parameters
    ----------
    model
        The truss.
    node_name
        Name of the node.

    Returns
    -------
    Member indices, in member order.

    Raises
    ------
    ValueError
        If the node does not exist.

    Examples
    --------
    Triangle with members 0: A-B, 1: B-C, 2: A-C:
        >>> members_at_node(triangle, "A")
        [0, 2]
    """
    model.get_node(node_name) # fails if the node does not exist

    list_of_members_indices = []

    for index, member in enumerate(model.members):

        if member["start"] == node_name or member["end"] == node_name:
            list_of_members_indices.append(index)

    return list_of_members_indices

def member_direction_from_node(model, member_index, node_name):
    """Return the member's direction, pointing from this node to its other node.

    Tension pulls the joint that way, so N > 0 means tension at both ends.

    Parameters
    ----------
    model
        The truss.
    member_index
        Index of the member.
    node_name
        One of the member's two nodes.

    Returns
    -------
    (cos, sin), pointing away from node_name.

    Raises
    ------
    ValueError
        If the node is not on the member.

    Examples
    --------
    Member A-C, seen from either end:
        >>> member_direction_from_node(triangle, 2, "A")
        (0.8, 0.6)
        >>> member_direction_from_node(triangle, 2, "C")
        (-0.8, -0.6)
    """

    member = model.members[member_index]
    if member["start"] == node_name:
        cos, sin = model.member_direction(member_index)

    elif member["end"] == node_name:
        cos_end, sin_end = model.member_direction(member_index)
        cos = -cos_end
        sin = -sin_end

    else:
        raise ValueError(f"Node {node_name} is not attached to member index {member_index}")

    return cos, sin

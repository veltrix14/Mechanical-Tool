"""Equation text: the terms and the LaTeX of the equilibrium equations.

A term is a pair (factor text, symbol), e.g. ("cos 30°", "N_2"). Nothing is played here.
"""

import math
import re

from ..maths.common import is_zero, support_reactions, number_text


# the unit of the lever arms: the model's lengths are in metres
LENGTH_UNIT = "m"


def with_unit(number, unit):
    r"""Write a number with its unit, as the labels on the truss show it.

    Parameters
    ----------
    number
        The number as text, e.g. "10".
    unit
        The unit, e.g. "N" or "m"; None writes the number alone.

    Returns
    -------
    E.g. r"10\,\mathrm{N}".
    """
    if unit is None:
        return number

    return f"{number}\\,\\mathrm{{{unit}}}"


def value_text(value, unit=None):
    """Write a known value to put into an equation: short (number_text), a negative one in parentheses.

    Parameters
    ----------
    value
        The value, e.g. a member force found at an earlier joint.
    unit
        Its unit, e.g. the truss's force_unit; None writes the number alone.

    Returns
    -------
    E.g. "5", or "(-7.07)", so "- N_2" becomes "- (-7.07)", not "- -7.07".
    """
    if value < 0 and not is_zero(value):
        return f"({with_unit(number_text(value), unit)})"

    return with_unit(number_text(abs(value)), unit)


def direction_terms(x, y, symbol, value):
    """Return the x and y terms of something along the direction (x, y), e.g. a member.

    Parameters
    ----------
    x, y
        The direction (cos, sin).
    symbol
        Its name, e.g. "N_{2}".
    value
        Its value as text (value_text), or None if it is unknown.

    Returns
    -------
    (x_term, y_term), each (factor, symbol, value) for format_equation; a
    sloped direction with cos / sin of its angle in both rows.
    """
    sloped = angle_terms(x, y, symbol)
    if not sloped:
        return (x, symbol, value), (y, symbol, value)

    numbers = angle_terms(x, y, value) if value is not None else (None, None)
    return tuple((term[0], term[1], number[1] if number else None) for term, number in zip(sloped, numbers))


def external_force_terms(Fx, Fy, symbol, unit=None):
    r"""Return the x and y terms of a known force with a name, e.g. a load F_C.

    The symbol stands for the force's size (as its label shows it), the
    sign for its direction; a sloped force gets cos / sin of its angle.

    Parameters
    ----------
    Fx, Fy
        The force's components.
    symbol
        Its name, e.g. "F_{C}" or "A_x".
    unit
        The unit of its value, e.g. the truss's force_unit; None writes the
        number alone.

    Returns
    -------
    (x_term, y_term), each (factor, symbol, value) for format_equation; a
    direction the force has no part in gets factor 0 (left out).

    Examples
    --------
    >>> external_force_terms(-10, 0, "F_{C}")
    ((-1, 'F_{C}', '10.00'), (0, 'F_{C}', '0.00'))
    """
    sloped = angle_terms(Fx, Fy, symbol)
    if sloped:
        numbers = angle_terms(Fx, Fy, with_unit(number_text(math.hypot(Fx, Fy)), unit))
        return tuple((term[0], term[1], number[1]) for term, number in zip(sloped, numbers))

    return ((_sign(Fx), symbol, with_unit(number_text(abs(Fx)), unit)),
            (_sign(Fy), symbol, with_unit(number_text(abs(Fy)), unit)))


def load_parts(Fx, Fy, node_name):
    """Return how a load is drawn and named: as its two parts if it has both, else as one force.

    Parameters
    ----------
    Fx, Fy
        The load's components.
    node_name
        The node it acts at.

    Returns
    -------
    A list of (component, Fx part, Fy part, name): ("Fx", Fx, 0, "F_{C,x}") and
    ("Fy", 0, Fy, "F_{C,y}"), or one ("F", Fx, Fy, "F_{C}").

    Examples
    --------
    >>> load_parts(10, -5, "C")
    [('Fx', 10, 0, 'F_{C,x}'), ('Fy', 0, -5, 'F_{C,y}')]
    """
    if not is_zero(Fx) and not is_zero(Fy):
        return [("Fx", Fx, 0, f"F_{{{node_name},x}}"), ("Fy", 0, Fy, f"F_{{{node_name},y}}")]

    return [("F", Fx, Fy, f"F_{{{node_name}}}")]


def load_terms(Fx, Fy, node_name, unit=None):
    """Return the x and y terms of a load, named as load_parts (F_{C,x}, F_{C,y}, or F_C).

    Parameters
    ----------
    Fx, Fy
        The load's components.
    node_name
        The node it acts at.
    unit
        The unit of its value, e.g. the truss's force_unit; None writes the
        number alone.

    Returns
    -------
    (x_term, y_term), each (factor, symbol, value) for format_equation; a
    direction the load has no part in gets factor 0 (left out).

    Examples
    --------
    >>> load_terms(10, -5, "C")
    ((1, 'F_{C,x}', '10.00'), (-1, 'F_{C,y}', '5.00'))
    """
    x_term = y_term = (0, f"F_{{{node_name}}}", "0.00")
    for _, part_x, part_y, name in load_parts(Fx, Fy, node_name):
        if not is_zero(part_x):
            x_term = (_sign(part_x), name, with_unit(number_text(abs(part_x)), unit))
        if not is_zero(part_y):
            y_term = (_sign(part_y), name, with_unit(number_text(abs(part_y)), unit))

    return x_term, y_term


def _sign(value):
    """Return +1, -1, or 0 for a value that is 0 apart from rounding noise."""
    if is_zero(value):
        return 0

    return 1 if value > 0 else -1


def known_external_terms(model, reactions, node_name, unit=None):
    """Return the x and y terms of the load and the support reaction at a node.

    Parameters
    ----------
    model
        The truss model.
    reactions
        The solver's reactions.
    node_name
        The node.
    unit
        The unit of the values, e.g. the truss's force_unit; None writes the
        numbers alone.

    Returns
    -------
    (x_terms, y_terms), lists of (factor, symbol, value); empty if the node has
    neither a load nor a support.
    """
    x_terms = []
    y_terms = []
    if node_name in model.loads:
        load = model.loads[node_name]
        x_term, y_term = load_terms(load["Fx"], load["Fy"], node_name, unit)
        x_terms.append(x_term)
        y_terms.append(y_term)

    if node_name in reactions:
        support = model.supports[node_name]
        Rx, Ry = reactions[node_name]["Rx"], reactions[node_name]["Ry"]
        if support["kind"] == "roller" and support.get("angle", 0) % 360 != 0:
            x_term, y_term = external_force_terms(Rx, Ry, node_name, unit)
        else:
            x_term = external_force_terms(Rx, 0, f"{node_name}_x", unit)[0]
            y_term = external_force_terms(0, Ry, f"{node_name}_y", unit)[1]
        x_terms.append(x_term)
        y_terms.append(y_term)

    return x_terms, y_terms


def angle_terms(x, y, text):
    r"""Write a sloped direction's x and y parts as text times cos / sin of its angle.

    The one rule for members and known forces: the angle is the one to the
    horizontal (between 0° and 90°), the sign says the direction.

    Parameters
    ----------
    x, y
        The x and y part (e.g. a member's cos and sin, or a force's Fx and Fy).
    text
        What is multiplied, e.g. "N_{1}" or "1.00".

    Returns
    -------
    ((+1 or -1, text + r"\cdot\cos ..."), (+1 or -1, text + r"\cdot\sin ...")), or
    None if the direction is along x or y (then a plain number is clearer).

    Examples
    --------
    >>> angle_terms(0.866, -0.5, "N_{1}")
    ((1, 'N_{1}\\cdot\\cos 30^\\circ'), (-1, 'N_{1}\\cdot\\sin 30^\\circ'))
    """
    if is_zero(x) or is_zero(y):
        return None

    angle = format_angle(math.degrees(math.atan2(abs(y), abs(x))))
    x_term = (1 if x > 0 else -1, f"{text}\\cdot\\cos {angle}")
    y_term = (1 if y > 0 else -1, f"{text}\\cdot\\sin {angle}")
    return x_term, y_term


def format_angle(degrees):
    r"""Write an angle in degrees as LaTeX: whole degrees without decimals.

    Parameters
    ----------
    degrees
        The angle.

    Returns
    -------
    E.g. "30^\circ", or "26.6^\circ" if it is not a whole number.
    """
    if abs(degrees - round(degrees)) < 0.05:
        return f"{round(degrees)}^\\circ"

    return f"{degrees:.1f}^\\circ"


def format_equation(terms, values=False):
    r"""Write the terms of one equilibrium equation as LaTeX, ending in = 0.

    Terms with factor 0 are left out and a factor of 1 is not written.

    Parameters
    ----------
    terms
        (factor, name) or (factor, symbol, value): name / symbol is None for a
        plain number (the factor itself); value is the text put in for a known
        force with values=True, None for an unknown one.
    values
        False writes the symbols, True the values of the known forces.

    Returns
    -------
    The equation as a LaTeX string for MathTex.

    Examples
    --------
    >>> format_equation([(1.0, "N_{0}"), (0.7071, "N_{2}"), (-500, None)])
    'N_{0} + 0.71\\,N_{2} - 500.00 = 0'
    >>> terms = [(1, "N_{1}", None), (-1, "F_{C}", "10.00")]
    >>> format_equation(terms), format_equation(terms, values=True)
    ('N_{1} - F_{C} = 0', 'N_{1} - 10.00 = 0')
    >>> format_equation([(0.0, "N_{8}"), (0.0, "N_{11}")])
    '0 = 0'
    """
    parts = []

    for term in terms:
        factor, name = term[0], term[1]
        value = term[2] if len(term) > 2 else None

        # nothing to add: a factor of zero (or a tiny rounding leftover)
        if is_zero(factor):
            continue

        # write the sign separately, then only the size, so it never reads "+ -500"
        if not parts:
            sign = "-" if factor < 0 else ""
        else:
            sign = " - " if factor < 0 else " + "
        size = abs(factor)
        shown = value if values and value is not None else name
        if shown is None:
            text = number_text(size)
        elif is_zero(size - 1):
            text = shown
        else:
            text = f"{number_text(size)}\\,{shown}"
        parts.append(sign + text)

    # no force in this direction at all: write "0 = 0", as " = 0" alone looks broken
    if not parts:
        return "0 = 0"

    return "".join(parts) + " = 0"


def break_lines(equation, per_line):
    r"""Break an equation over several lines, as on paper: a new line after every few terms.

    The terms are the parts between " + " and " - " (with spaces), as
    format_equation and reaction_equations write them.

    Parameters
    ----------
    equation
        The equation as LaTeX.
    per_line
        How many terms go on one line; None keeps it on one line.

    Returns
    -------
    The equation as LaTeX; put "&" after its title in the MathTex, so the
    lines line up.

    Examples
    --------
    >>> print(break_lines("N_{1} + N_{2} - F_{C} = 0", 2))
    N_{1} + N_{2} \\ &\quad {}- F_{C} = 0
    """
    if not per_line:
        return equation

    # split before each sign, so every part keeps its own sign
    parts = re.split(r"(?= [+-] )", equation)
    for index in range(per_line, len(parts), per_line):
        # the empty {} keeps the sign a plus or minus between terms, not the sign of a number
        parts[index] = r" \\ &\quad {}" + parts[index].lstrip()

    return "".join(parts)



def format_moment_equation(terms, values=False, units=False):
    r"""Write the terms of a moment equation as LaTeX: force times lever arm, ending in = 0.

    Parameters
    ----------
    terms
        (sign, symbol, value, arm, arm_name) for each term: sign +1 or -1
        (counter-clockwise positive), symbol e.g. "F_{C}" or r"F_{C}\cdot\sin 30^\circ",
        value the text put in for it (None for the unknown force), arm the lever arm
        and arm_name what its symbol a_... is named after, e.g. "F_{C}".
    values
        False writes the symbols, True the values.
    units
        True writes the lever arms with their unit (LENGTH_UNIT).

    Returns
    -------
    The equation as a LaTeX string for MathTex.

    Examples
    --------
    >>> terms = [(-1, "F_{C}", "10.00", 0.5, "F_{C}"), (1, "B_y", None, 1.0, "B_y")]
    >>> format_moment_equation(terms)
    '-F_{C}\\cdot a_{F_{C}} + B_y\\cdot a_{B_y} = 0'
    >>> format_moment_equation(terms, values=True)
    '-10.00\\cdot 0.50 + B_y\\cdot 1.00 = 0'
    """
    parts = []
    for sign, symbol, value, arm, arm_name in terms:
        if not parts:
            sign_text = "-" if sign < 0 else ""
        else:
            sign_text = " - " if sign < 0 else " + "
        if values:
            # the unknown force stays a symbol; its lever arm becomes a number too
            shown = value if value is not None else symbol
            text = f"{shown}\\cdot {with_unit(number_text(arm), LENGTH_UNIT if units else None)}"
        else:
            text = f"{symbol}\\cdot a_{{{arm_name}}}"
        parts.append(sign_text + text)

    return "".join(parts) + " = 0"


def moment_terms(known_forces, point):
    """Return the moment terms of known forces about a point (format_moment_equation).

    Parameters
    ----------
    known_forces
        (x, y, Fx, Fy, x_term, y_term) for each force: where it acts,
        its components, and its terms from external_force_terms.
    point
        (x, y) the moments are taken about.

    Returns
    -------
    A list of (sign, symbol, value, arm, arm_name); a component with lever arm 0 is
    left out. The lever arm is named after the force (a_{F_{C}}); the two parts of a
    sloped force have different lever arms, so they get x and y (a_{F_{C},x}).
    """
    terms = []
    for x, y, Fx, Fy, x_term, y_term in known_forces:
        # the moment of each force part about the point; counter-clockwise is positive
        for moment, arm, term, part in [(Fy * (x - point[0]), x - point[0], y_term, "y"),
                                        (-Fx * (y - point[1]), y - point[1], x_term, "x")]:
            if not is_zero(moment):
                # a sloped force's name is the part before its cos or sin
                name = term[1].split("\\cdot")[0]
                arm_name = f"{name},{part}" if "\\cdot" in term[1] else name
                terms.append((1 if moment > 0 else -1, term[1], term[2], abs(arm), arm_name))

    return terms


def reaction_equations(truss):
    r"""Return the three equations that give the support reactions, in the order they are solved.

    Moment about the pin first, then the sums of Fx and Fy, as by hand.

    Parameters
    ----------
    truss
        The truss (it does not need to be solved).

    Returns
    -------
    A list of three (title, symbols, values, name, value): title e.g. r"\sum M_{A}",
    symbols and values the equation as LaTeX (ending in = 0), name the reaction it
    gives (e.g. "B_y", or "B" for a turned roller) and value its result with sign.

    Examples
    --------
    Pin A (0, 0), roller B (1, 0), load F_C: Fx = 10 at C (0.5, 0.5):
        [(r"\sum M_{A}", r"-F_{C}\cdot 0.50 + B_y = 0", r"-10.00\cdot 0.50 + B_y = 0", "B_y", 5.0),
         (r"\sum F_x", "A_x + F_{C} = 0", "A_x + 10.00 = 0", "A_x", -10.0),
         (r"\sum F_y", "A_y + B_y = 0", "A_y + 5.00 = 0", "A_y", -5.0)]
    """
    model = truss.model
    unit = truss.force_unit
    reactions = support_reactions(model)
    pin = next(name for name, support in model.supports.items() if support["kind"] == "pin")
    roller = next(name for name, support in model.supports.items() if support["kind"] == "roller")

    x_pin, y_pin = model.get_node(pin)["x"], model.get_node(pin)["y"]
    x_roller, y_roller = model.get_node(roller)["x"], model.get_node(roller)["y"]

    # the roller pushes straight off its ground; named like its arrow: B_y on flat ground,
    # only B when it is turned
    roller_angle = model.supports[roller].get("angle", 0)
    n_x, n_y = -math.sin(math.radians(roller_angle)), math.cos(math.radians(roller_angle))
    roller_name = f"{roller}_y" if roller_angle % 360 == 0 else roller
    R = reactions[roller]["Rx"] * n_x + reactions[roller]["Ry"] * n_y

    # the loads, each named after its node (a load with two parts gets both)
    loads = []
    for node_name, load in model.loads.items():
        node = model.get_node(node_name)
        x_term, y_term = load_terms(load["Fx"], load["Fy"], node_name, unit)
        loads.append((node["x"], node["y"], load["Fx"], load["Fy"], x_term, y_term))

    # 1. moment about the pin: each load part times its lever arm, then the roller
    terms = moment_terms(loads, (x_pin, y_pin))
    lever = (x_roller - x_pin) * n_y - (y_roller - y_pin) * n_x
    terms.append((1 if lever > 0 else -1, roller_name, None, abs(lever), roller_name))

    # 2. and 3. the force sums: the pin's reaction is unknown, the roller's is known now (in
    # brackets if negative)
    x_terms = [(1, f"{pin}_x", None)] + [load[4] for load in loads]
    y_terms = [(1, f"{pin}_y", None)] + [load[5] for load in loads]
    roller_x, roller_y = direction_terms(n_x, n_y, roller_name, value_text(R, unit))
    x_terms.append(roller_x)
    y_terms.append(roller_y)

    return [(rf"\sum M_{{{pin}}}", format_moment_equation(terms), format_moment_equation(terms, values=True, units=True),
             roller_name, R),
            (r"\sum F_x", format_equation(x_terms), format_equation(x_terms, values=True),
             f"{pin}_x", reactions[pin]["Rx"]),
            (r"\sum F_y", format_equation(y_terms), format_equation(y_terms, values=True),
             f"{pin}_y", reactions[pin]["Ry"])]

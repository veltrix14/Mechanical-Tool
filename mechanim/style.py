"""Default colours and sizes for the whole library.

Keep every colour/size constant here so the look can be changed in one place.
"""

# TODO: colours for structure (supports, ground), beam and diagrams.
# TODO: hatch spacing / hatch length for the ground symbol.

from manim import RED, BLUE, YELLOW, WHITE


# Member force colours, the same everywhere. Zero-force members are light pink, so they
# stand out from the grey lines of the model.

TENSION_COLOR = RED
COMPRESSION_COLOR = BLUE
ZERO_FORCE_COLOR = "#FF99CC"

# A member just solved at a joint: a neutral colour that only says "known now".

SOLVED_MEMBER_COLOR = WHITE

# How much the zero-force members are faded once they are taken out of the
# calculation (0 = gone, 1 = fully visible).

REMOVED_MEMBER_OPACITY = 0.15

# Support reactions (arrows and their labels).

REACTION_COLOR = YELLOW

# External loads: violet, easy to tell from the yellow reactions and from the pink of
# zero-force members.

LOAD_COLOR = "#B388FF"

# Determinacy check m + r = 2k: each letter lights up with what it counts, in colour-blind
# safe colours (Okabe-Ito).

DETERMINACY_COLORS = {
    "m": "#56B4E9",   # members, sky blue
    "r": "#F0E442",   # reactions, yellow
    "k": "#D55E00",   # nodes, vermillion
}

# Degrees of freedom: a direction a node can still move in is a dashed arrow; one that a
# support or a member takes away changes colour before it goes.

FREEDOM_COLOR = "#58A6FF"
BLOCKED_COLOR = "#FF5C5C"

# Size of all text on a truss (labels, forces, names, member numbers), so it always matches.
# Text never shrinks with the truss (only arrows and supports do), so a label keeps its size
# from one animation to the next.

# 0.75: still readable from the back of a lecture hall.

TRUSS_LABEL_SCALE = 0.75

# The gaps in a force label like "F_B = 10 N", per unit of font size, as LaTeX sets them
# (measured), so a label whose number changes looks like a fixed one: after "=", between
# the digits, and before the unit.

FORCE_LABEL_NAME_GAP = 0.0044
FORCE_LABEL_DIGIT_GAP = 0.00125
FORCE_LABEL_UNIT_GAP = 0.00124

# Size of all text in the lists next to the truss: the same as on the truss. A list only
# gets smaller if it does not fit at all.

PANEL_TEXT_SCALE = TRUSS_LABEL_SCALE

# Size of every equation on screen, a little smaller than the labels. Equations are never
# shrunk to fit: a wide list moves left, onto a dark panel.

EQUATION_SCALE = 0.8 * PANEL_TEXT_SCALE
EQUATION_BACKDROP_OPACITY = 0.85

# An equation is shown first with symbols, then with numbers: how long the symbols stay, and
# how long the change takes (s).

EQUATION_SYMBOLS_PAUSE = 2
EQUATION_VALUES_RUN_TIME = 2

# Left edge of the panel on the right (summary table, force list); the truss stays left of
# it.

TRUSS_PANEL_LEFT = 1.5

# Lowest point of the lists at the top, when the lists go above the truss: the truss stays
# below it, so a list never lies on the truss.

LIST_AREA_BOTTOM = 0.0

# Gaps between texts at the top right: small for a note that belongs to the text above,
# normal between separate texts.

PANEL_GAP = 0.35
PANEL_GAP_SMALL = 0.15

# The circle around the joint being solved: orange, the one colour-blind safe colour not
# used for anything else.

JOINT_HIGHLIGHT_COLOR = "#E69F00"
JOINT_HIGHLIGHT_RADIUS = 0.3

# Angles given in an exercise: thin arcs in the colour of unsolved members, so they do not
# look like forces.

ANGLE_COLOR = WHITE
ANGLE_RADIUS = 0.5

# Method of sections: the dashed cut line, the Ritter point, and how faint the piece we do
# not keep is.

CUT_COLOR = WHITE
RITTER_COLOR = "#56B4E9"

# Lever arms in a moment equation: bluish green, a colour not used for anything else.

LEVER_ARM_COLOR = "#009E73"
CUT_AWAY_OPACITY = 0.15

# Arrows drawn as long as their force stop growing at this length, so they stay on the
# screen; the label still shows the value.

LONGEST_FORCE_ARROW = 2.5

# When the truss shrinks to make room, arrows, supports and their labels shrink with it,
# but never below this part of their full size, so they stay readable.

SMALLEST_SYMBOL_SCALE = 0.75

# The real truss: members as bars with round ends, nodes as rings like bolts. Sizes in
# screen units.

TRUSS_BAR_WIDTH = 0.24
TRUSS_RING_RADIUS = 0.07

"""Load symbols: point load arrow and uniform load.

They only draw; the numbers belong in beam/maths/analysis.py or truss/maths/.
"""


from manim import *


class PointLoadArrow(VGroup):
    r"""Arrow symbol for a point load, with an optional label.

    The arrow is drawn pointing down with its tip at ORIGIN, then rotated
    by angle about the tip and moved so the tip lands on point.

    Parameters
    ----------
    point
        Where the tip of the arrow goes (where the load acts).
    length
        Length of the arrow (scene units).
    angle
        Rotation about the tip (rad); 0 points straight down.
    color
        Colour of the arrow and label.
    label
        Optional LaTeX string, e.g. r"F = 20\,\text{N}", or a ready mobject
        (e.g. the truss's force_label), used as it is and coloured.
    label_scale
        Size of a string label (1.0 = normal MathTex size); the truss
        passes TRUSS_LABEL_SCALE so all its labels match.
    label_background
        True puts a black box behind the label, so a member or
        line behind it does not run through the text.
    label_side
        "tail" puts the label at the tail, away from the tip;
        "beside" puts it next to the middle of the arrow (see beside_direction).
    show_arrow
        False draws only the label, e.g. for a support reaction of 0: the
        arrow is still there for placing the label, but invisible.

    Attributes
    ----------
    tip
        Invisible point that stays on the arrow's tip when it moves; see get_tip.
    shaft
        The Arrow itself (the line with its tip); with show_arrow=False an
        invisible line (width 0, so fading it in again does not show it).
    shows_arrow
        Show_arrow, as given.
    label
        The label (MathTex), or None.
    label_box
        The black box behind the label, or None.
    """

    def __init__(self, point=ORIGIN, length=1.0, angle=0, color=WHITE, label=None, label_scale=1.0,
                 label_background=False, label_side="tail", show_arrow=True, **kwargs):

        super().__init__(**kwargs)

        # an invisible point that moves with the arrow, so its tip can be found later
        self.tip = VectorizedPoint(ORIGIN)
        self.add(self.tip)

        if show_arrow:
            arrow = Arrow(start=UP * length, end=ORIGIN, buff=0, color=color)
        else:
            # an invisible line in the same place; width 0 instead of see-through, because a
            # later fade-in would make it visible again
            arrow = Line(UP * length, ORIGIN, color=color, stroke_width=0)

        self.add(arrow)
        self.shaft = arrow
        self.shows_arrow = show_arrow
        self.label = None
        self.label_box = None

        # as for the supports: build it at the centre, turn it, then move it
        self.rotate(angle=angle, about_point = ORIGIN)
        self.shift(point)

        # the label is added after turning, so the text stays upright
        if label is not None:
            if isinstance(label, Mobject):
                self.label = label.set_color(color)
            else:
                self.label = MathTex(label, color=color).scale(label_scale)
            if label_side == "beside":
                self.label.next_to(arrow.get_center(), self.beside_direction())
            else:
                # the label goes at the tail, on the side away from the tip; the direction
                # is rounded, because tiny rounding errors would push the label to the wrong
                # side
                label_direction = np.round(rotate_vector(UP, angle), 6)
                self.label.next_to(arrow.get_start(), label_direction)

            # added before the label, so the label is drawn on top of it
            if label_background:
                self.label_box = BackgroundRectangle(self.label, fill_opacity=1, buff=0.05)
                self.add(self.label_box)
            self.add(self.label)

    def get_tip(self):
        """Return the current position of the arrow's tip (where the load acts).

        Returns
        -------
        The tip [x, y, 0], also after the arrow was moved.
        """
        return self.tip.get_center()

    def beside_direction(self):
        """Return the side where a "beside" label goes: UP or RIGHT.

        Above a horizontal arrow, right of a vertical one; a sloped arrow
        counts as the one it is closer to.

        Returns
        -------
        UP if the arrow is more horizontal than vertical, else RIGHT.
        """
        direction = self.shaft.get_unit_vector()
        if abs(direction[0]) >= abs(direction[1]):
            return UP

        return RIGHT

    def put_label_next_to(self, point, direction):
        """Move the label (and its box) next to point, on the side direction.

        Parameters
        ----------
        point
            E.g. the middle or one end of the arrow.
        direction
            E.g. UP; rounded, so rounding noise (-1e-16) is not read as a side.
        """
        if self.label is None:
            return

        self.label.next_to(point, np.round(direction, 6))
        if self.label_box is not None:
            self.label_box.move_to(self.label)

class UniformLoad(VGroup):
    r"""Symbol for a uniform load: a row of arrows joined by a line on top.

    The arrows stay perpendicular to the line from start to end, so it also works on a sloped beam.

    Parameters
    ----------
    start
        Where the first arrow's tip goes.
    end
        Where the last arrow's tip goes.
    length
        Length of each arrow (scene units).
    n_arrows
        Number of arrows, including both ends.
    label
        Optional LaTeX string, e.g. r"w = 4\,\text{N/m}".
    color
        Colour of the arrows, line and label.
    """

    def __init__(self, start=LEFT, end=RIGHT, length=0.6, n_arrows=7, label=None, color=WHITE, **kwargs):

        super().__init__(**kwargs)

        # turn start and end into arrays, so plain lists work too
        start = np.array(start, dtype=float)
        end = np.array(end, dtype=float)

        width = np.linalg.norm(end - start)
        angle = angle_of_vector(end - start)

        # build it lying flat first, then turn it to its real direction
        arrows = VGroup()
        for x in np.linspace(0, width, n_arrows):
            arrows.add(PointLoadArrow(point=RIGHT*x, length=length, color=color))

        self.add(arrows)

        top_line = Line(UP * length, end=RIGHT*width + UP*length, color=color)
        self.add(top_line)

        self.rotate(angle, about_point=ORIGIN)
        self.shift(start)

        if label is not None:
            label_text = MathTex(label, color=color)
            label_text.next_to(arrows, UP)
            self.add(label_text)

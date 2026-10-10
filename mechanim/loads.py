"""Load symbols. They only draw; the numbers belong in analysis.py."""

from manim import *

class PointLoadArrow(VGroup):
    """Arrow symbol for a point load, with an optional label above it.

    The arrow is drawn pointing down with its tip at ORIGIN, then rotated
    by `angle` about the tip and moved so the tip lands on `point`.

    Args:
        point: where the tip of the arrow goes (where the load acts).
        length: length of the arrow (scene units).
        angle: rotation about the tip in radians; 0 points straight down.
        color: colour of the arrow and label.
        label: optional LaTeX string, e.g. r"F = 20\\,\\text{N}".

    Attributes:
        tip: invisible point that stays on the arrow's tip when it moves.
    """

    def __init__(self, point=ORIGIN, length=1.0, angle=0, color=WHITE, label=None, **kwargs):

        super().__init__(**kwargs)

        # invisible point that marks the tip
        self.tip = VectorizedPoint(ORIGIN)
        self.add(self.tip)

        # arrow pointing down, tip at ORIGIN
        arrow = Arrow(start=UP * length, end=ORIGIN, buff=0, color=color)
        self.add(arrow)

        # rotate and move, same as support
        self.rotate(angle=angle, about_point = ORIGIN)
        self.shift(point)

        # label added after rotating so the text stays upright;
        # placed at the tail, on the side facing away from the tip
        if label is not None:
            label_text = MathTex(label, color=color)
            label_text.next_to(arrow.get_start(), rotate_vector(UP, angle))
            self.add(label_text)

    def get_tip(self):
        """Current position of the arrow's tip (where the load acts)."""
        return self.tip.get_center()

class UniformLoad(VGroup):
    """Symbol for a uniform load: a row of arrows joined by a line on top.

    The arrow tips lie on the straight line from `start` to `end`, evenly
    spaced and including both ends. The load is drawn flat from ORIGIN,
    then rotated to the direction of end - start and moved to `start`,
    so it also works on a sloped beam (arrows stay perpendicular to it).

    Args:
        start: where the first arrow's tip goes.
        end: where the last arrow's tip goes.
        length: length of each arrow (scene units).
        n_arrows: number of arrows, including both ends.
        label: optional LaTeX string, e.g. r"w = 4\\,\\text{N/m}".
        color: colour of the arrows, line and label.
    """

    def __init__(self, start=LEFT, end=RIGHT, length=0.6, n_arrows=7,
                 label=None, color=WHITE, **kwargs):

        super().__init__(**kwargs)

        # turn start/end into numpy arrays, so lists like [1, 0, 0] also work
        start = np.array(start, dtype=float)
        end = np.array(end, dtype=float)

        width = np.linalg.norm(end - start)      # distance from start to end
        angle = angle_of_vector(end - start)     # direction from start to end

        # a row of arrows, tips along the x-axis from 0 to width
        arrows = VGroup()
        for x in np.linspace(0, width, n_arrows):
            arrows.add(PointLoadArrow(point=RIGHT*x, length=length, color=color))
        self.add(arrows)

        # a line joining the tops of the arrows
        top_line = Line(UP * length, end=RIGHT*width + UP*length, color=color)
        self.add(top_line)

        # rotate and move, same as PointLoadArrow
        self.rotate(angle, about_point=ORIGIN)
        self.shift(start)

        # optional label above the line
        if label is not None:
            label_text = MathTex(label, color=color)
            label_text.next_to(arrows, UP)
            self.add(label_text)
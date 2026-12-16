"""Support symbols: pin, roller and fixed wall.

Each symbol is drawn around its connection point, rotated by angle and moved to point.
"""


from manim import *


class Support(VGroup):
    """Base class of all support symbols; subclasses only implement build.

    Parameters
    ----------
    point
        Screen point where the support connects to the structure.
    angle
        Rotation (rad) from the upright symbol, counter-clockwise positive.
    size
        Scale of the symbol (1.0 = default size).
    color
        Colour of all lines.

    Attributes
    ----------
    kind
        "pin", "roller" or "fixed"; set by each subclass.
    anchor
        Invisible point on the connection point; see get_anchor.
    """

    kind = None  # "pin", "roller" or "fixed", set by each subclass

    def __init__(self, point=ORIGIN, angle=0, size=1.0, color=WHITE, **kwargs):

        super().__init__(**kwargs)

        self.size = size

        # an invisible point that moves with the symbol, so the connection point can be
        # found after it is turned or moved
        self.anchor = VectorizedPoint(ORIGIN)
        self.add(self.anchor)
        self.build(size, color)
        self.rotate(angle = angle, about_point= ORIGIN)
        self.shift(point)

    def get_anchor(self):
        """Return the screen point where the support connects to the structure.

        Returns
        -------
        The connection point [x, y, 0], also after the symbol was moved.
        """
        return self.anchor.get_center()

    def make_ground(self, width=1.0, color=WHITE):
        """Draw a ground symbol: a horizontal line centred at ORIGIN, hatched below.

        Parameters
        ----------
        width
            Length of the ground line (scene units).
        color
            Colour of the line and the hatching.

        Returns
        -------
        The line and the hatch strokes.
        """

        line = Line(LEFT*width/2, RIGHT*width/2, color = color)

        line_left_x_coor = line.get_left()[0]
        line_right_x_coor = line.get_right()[0]

        hatches = VGroup()
        h = self.size * 0.12 # length of one hatch stroke

        # start one stroke length in, so the first slanted stroke stays under the line
        for x in np.arange(h + line_left_x_coor,line_right_x_coor, self.size * 0.2):
            hatch = Line(
                        start=[x ,0 , 0],
                        end=[x - h , -h, 0]
                        ,color = color)
            hatches.add(hatch)

        return VGroup(line, hatches)

    def build(self, size, color):
        """Draw the symbol with its connection point at ORIGIN.

        Each subclass implements this.

        Parameters
        ----------
        size
            Scale of the symbol.
        color
            Colour of all lines.

        Raises
        ------
        NotImplementedError
            If called on Support itself.
        """
        raise NotImplementedError


class PinSupport(Support):
    """Pin support: a triangle on hatched ground; blocks x and y."""

    kind = "pin"

    def build(self, size, color):

        # the tip of the triangle sits at the centre, with the pin circle on it
        triangle = Triangle(color = color).scale(0.4 * size)
        triangle.move_to(ORIGIN, aligned_edge=UP)

        pin = Circle(radius = 0.08 * size, color = color)

        ground = self.make_ground(width = 1.0 * size, color = color)
        ground.next_to(triangle, DOWN, buff=0)

        self.add(triangle, pin, ground)


class RollerSupport(Support):
    """Roller support: like the pin, but on two wheels; blocks only y."""

    kind = "roller"

    def build(self, size, color):

        triangle = Triangle(color = color).scale(0.4 * size)
        triangle.move_to(ORIGIN, aligned_edge=UP)

        pin = Circle(radius = 0.08 * size, color = color)

        circle_1 = Circle(radius = 0.06 * size, color=color)
        circle_2 = Circle(radius = 0.06 * size, color=color)

        wheels = VGroup(circle_1, circle_2)

        circle_1.next_to(triangle, DOWN, buff = 0).shift(LEFT*0.2*size)
        circle_2.next_to(triangle, DOWN, buff = 0).shift(RIGHT*0.2*size)

        ground = self.make_ground(width = 1.0 * size, color = color)
        ground.next_to(wheels, DOWN, buff=0)

        self.add(triangle, pin, circle_1, circle_2,ground)


class FixedSupport(Support):
    """Fixed support (wall): a vertical ground line; blocks x, y and rotation.

    At angle=0 the hatching is on the right; use angle=PI for a wall at a beam's left end.
    """

    kind = "fixed"

    def build(self, size, color):

        # the ground symbol turned upright becomes a wall
        wall = self.make_ground(width= size, color=color)
        wall.rotate(PI/2, about_point = ORIGIN)

        self.add(wall)

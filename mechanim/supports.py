"""Support symbols (pin, roller, fixed wall, ...).

Design idea: draw every support around its connection point at ORIGIN,
then rotate and move it so the connection point lands on `point`.
"""
# TODO: Support(VGroup) base class
#       - arguments: point, angle, size, color
#       - an invisible anchor that moves with the group
#       - a `kind` attribute ("pin" / "roller" / "fixed") for the analysis
#       - a build() method that subclasses implement
#       - get_anchor() returning the current connection point
#       - make_ground(width, color): hatched ground line drawn at the origin,
#         shared by all subclasses
#
# TODO: PinSupport(Support)     - triangle + pin + hatched ground
# TODO: RollerSupport(Support)  - triangle + pin + wheels + hatched ground
# TODO: FixedSupport(Support)   - clamped wall with hatching

from manim import *

class Support(VGroup):

    kind = None # What kind of support are you using? (pinned, roller, fixed for example)

    def __init__(self, point = ORIGIN, angle = 0, size=1.0, color=WHITE, **kwargs):

        super().__init__(**kwargs)

        self.anchor = VectorizedPoint(ORIGIN) # creates invisible point at the origin (0,0)
        self.add(self.anchor)
        self.build(size, color)
        self.rotate(angle = angle, about_point= ORIGIN)
        self.shift(point)

    def get_anchor(self):
        return self.anchor.get_center()

    def make_ground(self, width = 1.0, color = WHITE):

        line = Line(LEFT*width/2, RIGHT*width/2, color = color)

        # Accessing left and right coordinate of the line
        line_left_x_coor = line.get_left()[0]
        line_right_x_coor = line.get_right()[0]

        hatches = VGroup()
        h = 0.12 # how long each hatch stroke is
        for x in np.arange(line_left_x_coor,line_right_x_coor,0.2):
            hatch = Line(
                        start=[x ,0 , 0],
                        end=[x - h , -h, 0]
                        ,color = color)
            hatches.add(hatch)

        return VGroup(line, hatches)


    def build(self, size, color):
        raise NotImplementedError



class PinSupport(Support):
    kind = "pin"

    def build(self, size, color):

        # triangle with its top point at ORIGIN
        triangle = Triangle(color = color).scale(0.4 * size)
        triangle.move_to(ORIGIN, aligned_edge=UP)

        # the pin: a small circle at ORIGIN
        pin = Circle(radius = 0.08 * size, color = color)

        # the ground, placed right under the triangle
        ground = self.make_ground(width = 1.0 * size, color = color)
        ground.next_to(triangle, DOWN, buff=0)

        # put all three pieces into the support
        self.add(triangle, pin, ground)

class RollerSupport(Support):
    kind = "roller"

    # Very similar to pinnedsupport 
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
    kind = "fixed"

    def build(self, size, color):
        # a ground line, stood up on its end to make wall

        wall = self.make_ground(width=1.0 * size, color=color)
        wall.rotate(PI/2, about_point = ORIGIN)

        self.add(wall)
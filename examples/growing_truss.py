"""A simple truss that grows step by step and stays statically determinate.

Start with a triangle, then add one new node with two new members at a time.
Each step adds 2 members and 1 node, so m + r = 2k stays true.

Render:
    .mechanics_tool\\Scripts\\python.exe -m manim -pql examples\\growing_truss.py GrowingTruss
"""

from manim import *
from mechanim import *


class GrowingTruss(Scene):
    def construct(self):

        # the first triangle
        model = TrussModel()
        model.add_node(name="A", x=0, y=0)
        model.add_node(name="B", x=2, y=0)
        model.add_node(name="C", x=1, y=1.5)

        model.add_member(start="A", end="B")
        model.add_member(start="B", end="C")
        model.add_member(start="A", end="C")

        model.add_support(name="A", kind="pin")
        model.add_support(name="B", kind="roller")

        truss = Truss(model)

        # the triangle appears in the middle of the screen
        play_system(self, truss)

        # make room for the m + r = 2k list once, so the truss does not move at every count
        #play_make_room_for_equations(self, truss)

        # triangle: 3 + 3 = 2 * 3
        play_determinacy(self, truss)

        # before it grows: make the truss smaller, so the next nodes fit (up to x = 4, y = 3)
        self.play(*truss.make_room_for_motion([(4, 3)]))

        # step by step, with a count after each step; every new node makes a new
        # triangle with two nodes that are already connected

        # D, to the side: 5 + 3 = 2 * 4
        truss.add_node(name="D", x=3, y=1.5)
        truss.add_member(start="B", end="D")
        truss.add_member(start="C", end="D")
        play_system(self, truss)
        play_determinacy(self, truss)

        # E, up: 7 + 3 = 2 * 5
        truss.add_node(name="E", x=2, y=3)
        truss.add_member(start="C", end="E")
        truss.add_member(start="D", end="E")
        play_system(self, truss)
        play_determinacy(self, truss)

        # F, to the side: 9 + 3 = 2 * 6
        truss.add_node(name="F", x=4, y=3)
        truss.add_member(start="D", end="F")
        truss.add_member(start="E", end="F")
        play_system(self, truss)
        play_determinacy(self, truss)

        # fast forward: make the truss smaller (up to x = 5, y = 7.5), add many nodes,
        # count only once at the end
        self.play(*truss.make_room_for_motion([(5, 7.5)]))

        # G, up
        truss.add_node(name="G", x=3, y=4.5)
        truss.add_member(start="E", end="G")
        truss.add_member(start="F", end="G")
        play_system(self, truss)

        # H, to the left
        truss.add_node(name="H", x=1, y=4.5)
        truss.add_member(start="E", end="H")
        truss.add_member(start="G", end="H")
        play_system(self, truss)

        # I, up
        truss.add_node(name="I", x=2, y=6)
        truss.add_member(start="H", end="I")
        truss.add_member(start="G", end="I")
        play_system(self, truss)

        # J, to the right
        truss.add_node(name="J", x=4, y=6)
        truss.add_member(start="G", end="J")
        truss.add_member(start="I", end="J")
        play_system(self, truss)

        # K, up
        truss.add_node(name="K", x=3, y=7.5)
        truss.add_member(start="I", end="K")
        truss.add_member(start="J", end="K")
        play_system(self, truss)

        # L, to the side
        truss.add_node(name="L", x=5, y=4.5)
        truss.add_member(start="F", end="L")
        truss.add_member(start="G", end="L")
        play_system(self, truss)

        # the whole truss: 21 + 3 = 2 * 12, still statically determinate
        play_determinacy(self, truss)
        self.wait()

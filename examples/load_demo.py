"""Example scenes for the load symbols in mechanim/loads.py.

Run from the project folder:
    manim -pql examples/load_demo.py LoadTest
    manim -pql examples/load_demo.py UniformLoadTest
"""
from manim import *
from mechanim.loads import PointLoadArrow, UniformLoad

class LoadTest(Scene):
    """Point loads: tip position, arrow length and label.

    The yellow dot marks ORIGIN. The first arrow's tip should touch it,
    the second is twice as long with its tip at the same height, and the
    third carries a label above it.
    """
    def construct(self):
        # 1. create the objects
        dot = Dot(ORIGIN, color=YELLOW)
        load_1 = PointLoadArrow(point=ORIGIN)
        load_2 = PointLoadArrow(point=RIGHT * 3, length=2)
        load_3 = PointLoadArrow(point=LEFT * 3, length=1.5, label=r"F = 20\,\text{N}")

        # 2. animate them (self.play makes a video, self.add only a picture)
        self.play(FadeIn(dot))
        self.play(Create(load_1))
        self.play(Create(load_2), Create(load_3))
        self.wait()

class UniformLoadTest(Scene):
    """A uniform load sitting on top of a beam.

    The arrow tips should touch the top edge of the beam, with the first
    and last arrows exactly at the beam's corners.
    """
    def construct(self):
        # 1. create the objects
        beam = Rectangle(width=6, height=0.2)
        load = UniformLoad(start=beam.get_corner(UL), end=beam.get_corner(UR),
                           label=r"w = 4\,\text{N/m}")

        # 2. animate them
        self.play(Create(beam))
        self.play(Create(load))
        self.wait()

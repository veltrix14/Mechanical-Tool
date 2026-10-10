"""Example scenes for the Beam class in mechanim/beam.py.

Run from the project folder:
    manim -pql examples/beam_demo.py BeamTest
"""
from manim import *
from mechanim.beam import Beam

class BeamTest(Scene):
    """A 10 m beam with dots at positions given in metres.

    Red should sit on the left end (middle), yellow on the top edge at
    midspan, and green on the bottom-right corner.
    """
    def construct(self):
        beam = Beam(length=10)
        self.play(Create(beam))
        self.play(
            FadeIn(Dot(beam.point_at(0), color=RED)),        # left end, middle
            FadeIn(Dot(beam.top_at(5), color=YELLOW)),       # midspan, top edge
            FadeIn(Dot(beam.bottom_at(10), color=GREEN)),    # right end, bottom edge
        )
        self.wait()

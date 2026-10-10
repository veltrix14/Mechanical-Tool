from manim import *
from mechanim import *

class BeamWithSupports(Scene):
    def construct(self):
        beam = Beam()
        beam.add_support(PinSupport, position=0)
        beam.add_support(RollerSupport, position=10)
        beam.add_point_load(position=3, load= 10, label = "F")
        self.play(Create(beam), run_time = 4)
        self.wait()

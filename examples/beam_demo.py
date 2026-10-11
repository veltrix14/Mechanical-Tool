from manim import *
from mechanim import *

class BeamWithSupports(Scene):
    def construct(self):
        beam = Beam(length=10, thickness=1)
        beam.add_support(PinSupport, position=0)
        beam.add_support(RollerSupport, position=10)
        beam.add_point_load(position=3, load= 10, label = "F")
        beam.reactions_simply_supported()
        self.play(Create(beam), run_time = 4)
        self.wait()
